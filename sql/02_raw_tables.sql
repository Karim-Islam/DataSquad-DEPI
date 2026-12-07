-- Phase 3 - landing tables. ROUND_ROBIN + HEAP = fastest for a table that is truncated and
-- reloaded every run. The star-schema tables (HASH / REPLICATE) are built by dbt in Phase 4.

IF OBJECT_ID('raw.indicators') IS NOT NULL DROP TABLE raw.indicators;
CREATE TABLE raw.indicators
(
    ticker        VARCHAR(10)  NOT NULL,
    trade_date    DATE         NOT NULL,
    [open]        FLOAT        NULL,
    high          FLOAT        NULL,
    low           FLOAT        NULL,
    [close]       FLOAT        NULL,
    adj_close     FLOAT        NULL,
    volume        BIGINT       NULL,
    ret           FLOAT        NULL,
    ma20          FLOAT        NULL,
    ma50          FLOAT        NULL,
    vol20         FLOAT        NULL,
    rsi14         FLOAT        NULL,
    rn            INT          NULL,
    is_warm       BIT          NULL,
    extracted_at  VARCHAR(19)  NULL
)
WITH (DISTRIBUTION = ROUND_ROBIN, HEAP);

IF OBJECT_ID('raw.tickers') IS NOT NULL DROP TABLE raw.tickers;
CREATE TABLE raw.tickers
(
    ticker   VARCHAR(10)  NOT NULL,
    company  VARCHAR(100) NULL,
    sector   VARCHAR(50)  NULL
)
WITH (DISTRIBUTION = ROUND_ROBIN, HEAP);

IF OBJECT_ID('audit.load_log') IS NULL
CREATE TABLE audit.load_log
(
    loaded_at   DATETIME2     NOT NULL,
    table_name  VARCHAR(100)  NOT NULL,
    row_count   BIGINT        NOT NULL,
    note        VARCHAR(200)  NULL
)
WITH (DISTRIBUTION = ROUND_ROBIN, HEAP);
