-- Phase 3 (pipeline version) - the same load as 03_load.sql, wrapped in a stored procedure so the
-- Synapse pipeline pl_daily can run it with a "SQL pool stored procedure" activity (no extra linked
-- service needed). Run this once in the Dedicated pool. Re-create it whenever 03_load.sql changes.
-- The pipeline runs as the workspace managed identity, which needs a user in the pool:
--     CREATE USER [gold234] FROM EXTERNAL PROVIDER;  EXEC sp_addrolemember 'db_owner', 'gold234';
CREATE PROCEDURE audit.usp_load_raw
AS
BEGIN
    TRUNCATE TABLE raw.indicators;

    COPY INTO raw.indicators
    FROM 'https://gold5432.dfs.core.windows.net/curated/indicators/*.parquet'
    WITH (
        FILE_TYPE  = 'PARQUET',
        CREDENTIAL = (IDENTITY = 'Managed Identity')
    );

    INSERT INTO audit.load_log (loaded_at, table_name, row_count, note)
    SELECT SYSUTCDATETIME(), 'raw.indicators', COUNT_BIG(*), 'COPY INTO from curated/indicators'
    FROM raw.indicators;

    -- Ticker reference list (upload config/tickers.csv to raw/reference/tickers.csv first)
    TRUNCATE TABLE raw.tickers;

    COPY INTO raw.tickers (ticker, company, sector)
    FROM 'https://gold5432.dfs.core.windows.net/raw/reference/tickers.csv'
    WITH (
        FILE_TYPE  = 'CSV',
        FIRSTROW   = 2,
        CREDENTIAL = (IDENTITY = 'Managed Identity')
    );

    INSERT INTO audit.load_log (loaded_at, table_name, row_count, note)
    SELECT SYSUTCDATETIME(), 'raw.tickers', COUNT_BIG(*), 'COPY INTO from raw/reference'
    FROM raw.tickers;
END;
