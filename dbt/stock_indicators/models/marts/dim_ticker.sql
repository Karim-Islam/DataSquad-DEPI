-- 50 rows: REPLICATE puts a full copy on every node, so joins never move data.
{{ config(materialized='table', dist='REPLICATE', index='HEAP') }}

select ticker, company, sector
from {{ ref('stg_tickers') }}
