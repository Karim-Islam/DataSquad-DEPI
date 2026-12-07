-- Staging: rename and set types only. No rounding, no business logic.
select
    cast(ticker as varchar(10))                                         as ticker,
    trade_date,
    cast(ticker as varchar(10)) + '|' + convert(varchar(10), trade_date, 23) as price_key,
    [open],
    high,
    low,
    [close],
    adj_close,
    volume,
    ret,
    ma20,
    ma50,
    vol20,
    rsi14,
    rn                                                                   as row_num,
    is_warm,
    try_convert(datetime2, extracted_at, 120)                           as extracted_at
from {{ source('raw', 'indicators') }}
