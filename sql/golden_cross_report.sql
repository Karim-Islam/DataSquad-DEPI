-- Phase 5 - Golden-cross signal report, reproducible from SQL alone.
-- A golden cross = yesterday MA20 was below MA50 and today MA20 is at or above MA50.
-- Warm-up rows (first 49 per ticker) are excluded because MA50 is not reliable there.
WITH s AS (
    SELECT  f.ticker, f.trade_date, f.[close], f.ma20, f.ma50, f.is_warm,
            LAG(f.ma20)    OVER (PARTITION BY f.ticker ORDER BY f.trade_date) AS prev_ma20,
            LAG(f.ma50)    OVER (PARTITION BY f.ticker ORDER BY f.trade_date) AS prev_ma50,
            LAG(f.is_warm) OVER (PARTITION BY f.ticker ORDER BY f.trade_date) AS prev_warm
    FROM marts.fct_indicators f
)
SELECT  s.ticker, d.company, d.sector, s.trade_date,
        ROUND(s.[close], 2) AS [close],
        ROUND(s.ma20, 2)    AS ma20,
        ROUND(s.ma50, 2)    AS ma50
FROM s
JOIN marts.dim_ticker d ON d.ticker = s.ticker
WHERE s.is_warm = 1 AND s.prev_warm = 1
  AND s.prev_ma20 < s.prev_ma50
  AND s.ma20 >= s.ma50
ORDER BY s.trade_date DESC, s.ticker;
