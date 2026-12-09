-- Phase 3/4 checks - run after each load and paste the results into the report.
SELECT COUNT_BIG(*) AS raw_rows, COUNT(DISTINCT ticker) AS tickers,
       MIN(trade_date) AS first_day, MAX(trade_date) AS last_day
FROM raw.indicators;

-- must return 0 rows
SELECT ticker, trade_date, COUNT(*) AS n
FROM raw.indicators GROUP BY ticker, trade_date HAVING COUNT(*) > 1;

SELECT TOP 10 * FROM audit.load_log ORDER BY loaded_at DESC;

-- after dbt (Phase 4): Gold should match raw. Remove the /* */ once dbt build has run;
-- before that these tables do not exist and the query fails with "Invalid object name".
/*
SELECT (SELECT COUNT_BIG(*) FROM marts.fact_prices)    AS fact_prices_rows,
       (SELECT COUNT_BIG(*) FROM marts.fct_indicators) AS fct_indicators_rows,
       (SELECT COUNT(*)     FROM marts.dim_ticker)     AS tickers;
*/
