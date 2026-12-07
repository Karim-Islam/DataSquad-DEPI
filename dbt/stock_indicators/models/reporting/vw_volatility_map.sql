-- Treemap: size = average price over the last year, colour = relative volatility (0 = calmest,
-- 1 = most volatile of the 50 tickers on the latest day).
with ranked as (
    select f.ticker, f.trade_date, f.[close], f.vol20,
           row_number() over (partition by f.ticker order by f.trade_date desc) as r
    from {{ ref('fct_indicators') }} f
),
latest as (select ticker, trade_date, vol20 from ranked where r = 1),
avg_price as (select ticker, avg([close]) as avg_close_1y from ranked where r <= 252 group by ticker)
select
    l.ticker,
    d.company,
    d.sector,
    l.trade_date                            as last_trade_date,
    round(a.avg_close_1y, 2)                as avg_close_1y,
    round(l.vol20 * 100, 2)                 as vol20_pct,
    round(l.vol20 * sqrt(252.0) * 100, 2)   as annual_vol_pct,
    round((l.vol20 - min(l.vol20) over ())
          / nullif(max(l.vol20) over () - min(l.vol20) over (), 0), 3) as relative_volatility
from latest l
join avg_price a on a.ticker = l.ticker
join {{ ref('dim_ticker') }} d on d.ticker = l.ticker
