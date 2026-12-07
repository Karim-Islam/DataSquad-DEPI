-- Fails if Gold has a different number of rows than the landing table.
select g.n as gold_rows, r.n as raw_rows
from (select count_big(*) as n from {{ ref('fact_prices') }}) g
cross join (select count_big(*) as n from {{ source('raw', 'indicators') }}) r
where g.n <> r.n
