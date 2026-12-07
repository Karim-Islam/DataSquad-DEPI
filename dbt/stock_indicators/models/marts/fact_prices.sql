-- Daily prices. Incremental with a lookback: every run re-processes the last
-- `lookback_days` and replaces those rows by key, so late corrections overwrite old values.
-- HASH(ticker): all rows of one stock sit on the same distribution.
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
    [open],
    high,
    low,
    [close],
    adj_close,
    volume,
    extracted_at,
    sysutcdatetime() as dbt_loaded_at     -- shows which rows the last run rewrote
from {{ ref('stg_indicators') }}

{% if is_incremental() %}
where trade_date >= (
    select dateadd(day, -{{ var('lookback_days') }}, max(trade_date)) from {{ this }}
)
{% endif %}
