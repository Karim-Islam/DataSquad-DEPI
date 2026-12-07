-- Indicators per ticker and trading day (computed by Spark with row-based windows).
-- Same lookback pattern as fact_prices.
{{ config(
    materialized='incremental',
    unique_key='price_key',
    incremental_strategy=var('incremental_strategy'),
    dist='HASH(ticker)',
    index='CLUSTERED COLUMNSTORE INDEX'
) }}

select
    price_key,
    ticker,
    trade_date,
    [close],
    ret,
    ma20,
    ma50,
    vol20,
    rsi14,
    row_num,
    is_warm,
    sysutcdatetime() as dbt_loaded_at
from {{ ref('stg_indicators') }}

{% if is_incremental() %}
where trade_date >= (
    select dateadd(day, -{{ var('lookback_days') }}, max(trade_date)) from {{ this }}
)
{% endif %}
