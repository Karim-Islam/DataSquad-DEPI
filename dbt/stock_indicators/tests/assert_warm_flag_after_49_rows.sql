-- Fails if a row before the 50th trading day is flagged warm, or a later one is not.
select price_key, row_num, is_warm
from {{ ref('fct_indicators') }}
where (row_num < 50 and is_warm = 1) or (row_num >= 50 and is_warm = 0)
