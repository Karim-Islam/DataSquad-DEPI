-- Sector view (guide stretch goal): average daily return per sector and an equal-weight
-- sector index that starts at 100 on the first day.
with s as (
    select d.sector, f.trade_date, avg(f.ret) as avg_ret, count(*) as tickers
    from {{ ref('fct_indicators') }} f
    join {{ ref('dim_ticker') }} d on d.ticker = f.ticker
    group by d.sector, f.trade_date
)
select
    sector,
    trade_date,
    tickers,
    round(avg_ret * 100, 3) as avg_change_pct,
    round(100 * exp(sum(log(1 + coalesce(avg_ret, 0)))
          over (partition by sector order by trade_date rows unbounded preceding)), 2) as sector_index
from s
