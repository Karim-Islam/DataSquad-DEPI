select
    cast(ticker as varchar(10))  as ticker,
    company,
    sector
from {{ source('raw', 'tickers') }}
