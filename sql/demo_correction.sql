-- Phase 8 - late-correction demo. Run the BEFORE block, apply the correction
-- (python tools/simulate_correction.py ...), run the pipeline once, then run the AFTER block.
DECLARE @ticker VARCHAR(10) = 'AAPL';

-- BEFORE and AFTER: the same two queries -----------------------------------------
SELECT TOP 6 f.ticker, f.trade_date,
       ROUND(f.[close], 2) AS [close], ROUND(f.ma20, 4) AS ma20, ROUND(f.rsi14, 2) AS rsi14
FROM marts.fct_indicators f
WHERE f.ticker = @ticker
ORDER BY f.trade_date DESC;

SELECT COUNT_BIG(*) AS total_rows FROM marts.fct_indicators;   -- must not change

-- Which date is "3 trading days ago"? (use it in simulate_correction.py)
SELECT trade_date AS correction_date FROM (
    SELECT trade_date, ROW_NUMBER() OVER (ORDER BY trade_date DESC) AS r
    FROM marts.fct_indicators WHERE ticker = @ticker) x
WHERE r = 4;
