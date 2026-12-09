# Data dictionary - Project 11 Stock Market Indicators

Grain of every fact table: **one row per ticker per trading day**. Key: `price_key = ticker|trade_date`.

## Bronze - `raw/prices/<run_date>/<ticker>.csv` (ADLS)

| Column | Type | Meaning |
| --- | --- | --- |
| ticker | text | Stock symbol, e.g. AAPL |
| trade_date | date | Trading day (exchange calendar date) |
| open, high, low, close | number | Daily prices in USD as reported by Yahoo Finance (not adjusted) |
| adj_close | number | Close adjusted for splits and dividends |
| volume | integer | Shares traded |
| extracted_at | text (UTC) | When the extractor downloaded the row. The newest version of a ticker+date wins in Silver |

`raw/prices/corrections/` holds rows written by `tools/simulate_correction.py` for the correction demo.

## Silver - `curated/indicators/*.parquet` and `raw.indicators`

All windows are **row based** (`PARTITION BY ticker ORDER BY trade_date`), so "20 days" means 20 trading days.

| Column | Formula |
| --- | --- |
| ret | close / previous close - 1 (null on a ticker's first day) |
| ma20 | average close over the current and previous 19 rows |
| ma50 | average close over the current and previous 49 rows |
| vol20 | sample standard deviation of `ret` over the current and previous 19 rows |
| rsi14 | 100 - 100 / (1 + avg gain / avg loss), gains and losses = positive / negative close changes over the last 14 rows (simple-average RSI, not Wilder smoothing). 100 when there were no losses |
| rn | row number per ticker (1 = first trading day in the data) |
| is_warm | true when rn >= 50; before that MA50 rests on fewer than 50 days and is excluded from signals |

## Gold - schema `marts` (built by dbt)

| Table | Distribution | Columns |
| --- | --- | --- |
| dim_ticker | REPLICATE | ticker, company, sector |
| fact_prices | HASH(ticker), columnstore | price_key, ticker, trade_date, open, high, low, close, adj_close, volume, extracted_at, dbt_loaded_at |
| fct_indicators | HASH(ticker), columnstore | price_key, ticker, trade_date, close, ret, ma20, ma50, vol20, rsi14, row_num, is_warm, dbt_loaded_at |

`dbt_loaded_at` = when dbt last wrote the row. After an incremental run only the lookback window (7 calendar days back from the latest trade date, inclusive: usually 5-6 trading days, 6 in the 9 Dec 2026 demo) has a new timestamp.

## Reporting - schema `reporting` (dbt views, rounded for display)

| View | Used by | Notes |
| --- | --- | --- |
| vw_golden_cross | Signals table | Yesterday ma20 < ma50 and today ma20 >= ma50, warm rows only |
| vw_latest_price | KPI cards | Latest day per ticker; trend Bullish/Bearish; rsi_zone Overbought (>=70) / Oversold (<=30) / Neutral |
| vw_daily_ohlc | Candlestick / price chart | OHLC, volume, ma20, ma50, rsi14 |
| vw_daily_change | Red/green columns | change_pct = ret x 100; is_up = 1 when ret >= 0 |
| vw_volatility_map | Treemap | avg_close_1y (last 252 rows), vol20_pct, annual_vol_pct = vol20 x sqrt(252) x 100, relative_volatility = min-max scaled 0-1 across tickers |
| vw_sector_daily | Sector chart | avg_change_pct per sector and day; sector_index = equal-weight index starting at 100 |
