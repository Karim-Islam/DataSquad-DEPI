-- Golden cross: yesterday MA20 < MA50 and today MA20 >= MA50. Warm rows only.
with s as (
    select
        f.ticker, f.trade_date, f.[close], f.ma20, f.ma50, f.is_warm,
        lag(f.ma20)    over (partition by f.ticker order by f.trade_date) as prev_ma20,
        lag(f.ma50)    over (partition by f.ticker order by f.trade_date) as prev_ma50,
        lag(f.is_warm) over (partition by f.ticker order by f.trade_date) as prev_warm
    from {{ ref('fct_indicators') }} f
)
select
    s.ticker,
    d.company,
    d.sector,
    s.trade_date,
    round(s.[close], 2) as [close],
    round(s.ma20, 2)    as ma20,
    round(s.ma50, 2)    as ma50,
    'Golden cross'      as signal
from s
join {{ ref('dim_ticker') }} d on d.ticker = s.ticker
where s.is_warm = 1 and s.prev_warm = 1
  and s.prev_ma20 < s.prev_ma50
  and s.ma20 >= s.ma50
