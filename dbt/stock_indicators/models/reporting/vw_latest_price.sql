-- KPI cards: the latest trading day per ticker.
with ranked as (
    select f.*, row_number() over (partition by f.ticker order by f.trade_date desc) as r
    from {{ ref('fct_indicators') }} f
)
select
    x.ticker,
    d.company,
    d.sector,
    x.trade_date                as last_trade_date,
    round(x.[close], 2)         as [close],
    round(x.ret * 100, 2)       as change_pct,
    round(x.ma20, 2)            as ma20,
    round(x.ma50, 2)            as ma50,
    round(x.rsi14, 1)           as rsi14,
    case when x.ma20 >= x.ma50 then 'Bullish' else 'Bearish' end as trend,
    case when x.rsi14 >= 70 then 'Overbought'
         when x.rsi14 <= 30 then 'Oversold'
         else 'Neutral' end     as rsi_zone
from ranked x
join {{ ref('dim_ticker') }} d on d.ticker = x.ticker
where x.r = 1
