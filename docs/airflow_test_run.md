# Airflow test runs (10 Dec 2026)

Run on a team laptop with Docker Desktop, using the launchers in `airflow/`.

## Holiday test

`3_holiday_test.bat` with `run_date = 2025-12-25`: `is_trading_day` logged *"2025-12-25 is a US market holiday (Christmas Day) - skipping the run"*, downstream tasks were skipped and the run finished as success.

## Full scheduled run

```
Airflow end-to-end run - p11_stock_indicators, run_date 2026-12-09 (scheduled__2026-12-08T23:00:00+00:00)

is_trading_day: SUCCESS  (start 20261210T192202, end 20261210T192202 UTC)
extract_prices: SUCCESS  (start 20261210T192207, end 20261210T192435 UTC)
spark_and_load: SUCCESS  (start 20261210T192439, end 20261210T193025 UTC)
dbt_build: SUCCESS  (start 20261210T193029, end 20261210T193116 UTC)

SUMMARY run_date=2026-12-09 ok=50 failed=0 rows=300 failed_tickers=-
Started pipeline pl_daily run_id=a522f898-3b51-4c80-9246-60141d514f41
pipeline pl_daily status=Succeeded
19:31:13  Done. PASS=27 WARN=0 ERROR=0 SKIP=0 TOTAL=27
```
