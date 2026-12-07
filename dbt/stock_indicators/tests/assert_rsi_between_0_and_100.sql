-- Fails if any RSI value is outside 0-100.
select price_key, rsi14
from {{ ref('fct_indicators') }}
where rsi14 < 0 or rsi14 > 100
