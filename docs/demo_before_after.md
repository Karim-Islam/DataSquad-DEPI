# Phase 8 - late-correction demo (rehearsal, 9 Dec 2026)

Correction: AAPL close on **2026-12-01** + 5.00 (python tools/simulate_correction.py --ticker AAPL --date 2026-12-01 --delta 5)

## BEFORE (marts.fct_indicators, AAPL, last 6 trading days)

| trade_date | close | ma20 | rsi14 |
|---|---|---|---|
| 2026-12-04 | 345.87 | 351.1695 | 38.03 |
| 2026-12-03 | 346.85 | 351.0845 | 40.84 |
| 2026-12-02 | 350.95 | 351.2175 | 44.22 |
| 2026-12-01 | 351.19 | 350.2650 | 52.83 |
| 2026-11-30 | 354.00 | 349.6215 | 53.54 |
| 2026-11-27 | 358.54 | 349.1530 | 66.00 |

total_rows = 25100

## AFTER (pl_daily run 01:10, then dbt build: PASS=27)

| trade_date | close | ma20 | rsi14 | changed? |
|---|---|---|---|---|
| 2026-12-04 | 345.87 | 351.4195 | 39.13 | ma20 +0.25, rsi changed |
| 2026-12-03 | 346.85 | 351.3345 | 41.68 | ma20 +0.25, rsi changed |
| 2026-12-02 | 350.95 | 351.4675 | 44.79 | ma20 +0.25, rsi changed |
| 2026-12-01 | **356.19** | 350.5150 | 58.21 | **close +5.00**, ma20 +0.25, rsi changed |
| 2026-11-30 | 354.00 | 349.6215 | 53.54 | unchanged (before the correction) |
| 2026-11-27 | 358.54 | 349.1530 | 66.00 | unchanged |

total_rows = 25100 (unchanged - no duplicates)

Rows rewritten by the last dbt run (dbt_loaded_at): 2026-11-27 to 2026-12-04, 300 rows
= 6 trading days x 50 tickers = the 7-day lookback window only. Older history was not touched.

Why ma20 moves by exactly 0.25: the corrected day is one of 20 days in the average, so +5.00 / 20 = +0.25
on every day whose 20-day window contains 2026-12-01.

Afterwards: python tools/simulate_correction.py --ticker AAPL --date 2026-12-01 --undo, then pl_daily + dbt build.
