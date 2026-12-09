# Project 11 - Stock Market Indicators (DEPI)

Daily pipeline that loads 2 years of prices for 50 US stocks, computes technical indicators with
Spark window functions, absorbs late price corrections with a dbt lookback, and shows
golden-cross signals in Power BI.

```
Yahoo Finance --Python (rate limit + retry)--> ADLS raw/prices/<date>/  (Bronze)
   --Synapse Spark (row windows)--> ADLS curated/indicators/ Parquet    (Silver)
   --COPY INTO--> Dedicated SQL pool raw.indicators
   --dbt incremental, 7-day lookback--> marts.fact_prices / marts.fct_indicators (Gold)
   --dbt views--> reporting.vw_* --> Power BI
Airflow (Docker): Mon-Fri 23:00 UTC, skips US market holidays, retries failed steps
```

## Repository layout

| Folder | What is inside | Phase |
| --- | --- | --- |
| `config/` | `tickers.csv` (50 tickers, sector), `us_market_holidays.csv` | 0 |
| `extract/` | `extract_prices.py` - rate-limited extract to Bronze | 1 |
| `spark/` | `nb_indicators.ipynb` (import into Synapse) and the same code as `.py` | 2 |
| `sql/` | schemas, landing tables, `COPY INTO` load, checks, golden-cross report, correction demo | 3, 5, 8 |
| `dbt/stock_indicators/` | dbt project: staging, marts (Gold), reporting views, tests | 4, 5 |
| `airflow/` | Dockerfile, docker-compose, DAG | 7 |
| `tools/` | `load_env.ps1`, `simulate_correction.py`, `make_holidays.py` | - |
| `docs/` | data dictionary, screenshots, Power BI file | 9 |

## Phase 0 - one-time setup

1. Azure (Builder B): resource group, Synapse workspace with its ADLS Gen2 account, containers `raw`
   and `curated`, Spark pool (Small, auto-pause 15 min), Dedicated SQL pool DW100c (**pause it when idle**).
2. Roles: every member = Synapse Administrator + Storage Blob Data Contributor. The **workspace
   managed identity** also needs Storage Blob Data Contributor on the storage account (for `COPY INTO`).
3. Service principal (for Airflow): Entra ID > App registrations > New; create a client secret;
   give it Storage Blob Data Contributor on the storage account and Synapse Administrator in Synapse Studio.
4. Laptop (PowerShell, from the repo root):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then fill in the values
az login                    # lets the scripts write to the data lake as you
. .\tools\load_env.ps1      # loads .env into this window
```

## Phase 1 - extract (Builder A)

```powershell
# quick test, one ticker, no upload
python extract\extract_prices.py --run-date 2026-12-04 --days-back 30 --tickers AAPL --local-only
# 2-year backfill of all 50 tickers into the lake (about 2-3 minutes)
python extract\extract_prices.py --run-date 2026-12-04 --years-back 2
```
Check: 50 files in `raw/prices/2026-12-04/`, about 500 rows each, `logs/extract_2026-12-04.log` ends with `failed=0`.
Also upload `config/tickers.csv` to `raw/reference/tickers.csv` (Synapse Studio > Data > Linked > raw > Upload).

## Phase 2 - Spark (Builder A)

Synapse Studio > Develop > + > Import > `spark/nb_indicators.ipynb`. Attach the Spark pool, set
`storage_account` in the first (parameters) cell, Run all. The notebook stops with an error if it
finds duplicate rows or an RSI outside 0-100.

## Phase 3 - warehouse load (Builder B)

Resume the Dedicated pool. In Synapse Studio > Develop > SQL script (connect to the Dedicated pool) run
`sql/01_schemas.sql`, `sql/02_raw_tables.sql`, then `sql/03_load.sql` (replace `<storage_account>` first)
and `sql/04_checks.sql`.

## Synapse pipeline `pl_daily` (used by Airflow)

Built and tested on 8 Dec 2026 (run time about 4.5 min). Two activities:
1. **Notebook** `nb_indicators` -> `nb_indicators`, Spark pool `sparkp11`.
2. **SQL pool stored procedure** `load_warehouse` (runs only if the notebook succeeds) -> SQL pool `sqlp11`,
   procedure `audit.usp_load_raw` = the same load as `sql/03_load.sql`, created by `sql/05_load_procedure.sql`.
   This activity needs no extra linked service.

One-time setup in the Dedicated pool (the pipeline runs as the workspace managed identity):
```sql
CREATE USER [gold234] FROM EXTERNAL PROVIDER;
EXEC sp_addrolemember 'db_owner', 'gold234';
-- then run sql/05_load_procedure.sql
```
Test: Integrate > pl_daily > Add trigger > Trigger now, then Monitor > Pipeline runs (status Succeeded).
If `03_load.sql` changes, drop and re-create the procedure (`DROP PROCEDURE audit.usp_load_raw;` then 05).

## Phase 4-5 - dbt (Builder B)

dbt uses its own environment to avoid version clashes:

```powershell
py -3.11 -m venv .dbt-venv
.\.dbt-venv\Scripts\Activate.ps1
pip install "dbt-core~=1.8.0" "dbt-fabric~=1.8.0" "dbt-synapse==1.8.5"   # pinned: dbt 2.x is not supported by dbt-synapse; needs ODBC Driver 18
. .\tools\load_env.ps1
cd dbt\stock_indicators
dbt debug --profiles-dir .       # must end with "All checks passed!"
dbt build --profiles-dir .       # run models + tests
dbt docs generate --profiles-dir . ; dbt docs serve --profiles-dir .   # lineage graph screenshot
```
First run builds everything; later runs re-process only the last 7 days (`lookback_days`).
Full rebuild if ever needed: `dbt build --full-refresh --profiles-dir .`

## Phase 6 - Power BI (Support D)

Get Data > Azure Synapse Analytics SQL > server `<workspace>.sql.azuresynapse.net`, database =
Dedicated pool name, **Import**, sign in with **Organizational account** (your DEPI email; Windows
credentials do not work). Load `reporting.vw_*` and `marts.dim_ticker`.
Save as `docs/dashboard.pbix`. After refresh the pool can be paused.

## Phase 7 - Airflow (Builder A)

Needs Docker Desktop (WSL2 backend on Windows) and a filled-in `.env` including the AZURE_* service principal.

```powershell
cd airflow
docker compose up -d --build                                            # first build takes ~5 min
docker compose exec airflow cat /opt/airflow/standalone_admin_password.txt   # user: admin
# open http://localhost:8080 and switch on p11_stock_indicators
docker compose exec airflow airflow dags test p11_stock_indicators -c '{\"run_date\": \"2025-12-25\"}'   # holiday -> skipped
```
The Dedicated pool must be running for `spark_and_load` and `dbt_build`.

## Phase 8 - late-correction demo

1. Run the BEFORE queries in `sql/demo_correction.sql` (note the `correction_date`).
2. `python tools\simulate_correction.py --ticker AAPL --date <correction_date> --delta 5`
3. Run `pl_daily`, then `dbt build --profiles-dir .` (or trigger the DAG).
4. Run the AFTER queries: close +5.00, ma20/rsi14 changed from that date on, total row count unchanged,
   `dbt_loaded_at` new only for the last 7 days.
5. After the demo: `python tools\simulate_correction.py --ticker AAPL --date <correction_date> --undo`

## Cost rules

Pause the Dedicated pool after every session (Synapse Studio > Manage > SQL pools > Pause).
Spark pool auto-pauses after 15 minutes. Power BI uses Import mode so it works with the pool paused.
