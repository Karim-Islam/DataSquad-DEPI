-- Red/green column chart: daily % change with an up/down flag for conditional colour.
select
    f.ticker,
    d.sector,
    f.trade_date,
    round(f.ret * 100, 2)                  as change_pct,
    case when f.ret >= 0 then 1 else 0 end as is_up
from {{ ref('fct_indicators') }} f
join {{ ref('dim_ticker') }} d on d.ticker = f.ticker
where f.ret is not null
