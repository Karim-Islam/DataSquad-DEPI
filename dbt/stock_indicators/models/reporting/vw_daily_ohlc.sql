-- Candlestick / price chart: OHLC with the moving averages and RSI.
select
    p.ticker,
    d.sector,
    p.trade_date,
    round(p.[open], 2)  as [open],
    round(p.high, 2)    as high,
    round(p.low, 2)     as low,
    round(p.[close], 2) as [close],
    p.volume,
    round(i.ma20, 2)    as ma20,
    round(i.ma50, 2)    as ma50,
    round(i.rsi14, 1)   as rsi14,
    i.is_warm
from {{ ref('fact_prices') }} p
join {{ ref('fct_indicators') }} i on i.price_key = p.price_key
join {{ ref('dim_ticker') }} d on d.ticker = p.ticker
