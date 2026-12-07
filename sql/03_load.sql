-- Phase 3 - load Silver Parquet into the warehouse. Safe to re-run: TRUNCATE first, so the
-- row count never doubles. Replace <storage_account> once with your storage account name.
-- Prerequisite: the workspace managed identity has "Storage Blob Data Contributor" on the account.

TRUNCATE TABLE raw.indicators;

COPY INTO raw.indicators
FROM 'https://<storage_account>.dfs.core.windows.net/curated/indicators/*.parquet'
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
FROM 'https://<storage_account>.dfs.core.windows.net/raw/reference/tickers.csv'
WITH (
    FILE_TYPE  = 'CSV',
    FIRSTROW   = 2,
    CREDENTIAL = (IDENTITY = 'Managed Identity')
);

INSERT INTO audit.load_log (loaded_at, table_name, row_count, note)
SELECT SYSUTCDATETIME(), 'raw.tickers', COUNT_BIG(*), 'COPY INTO from raw/reference'
FROM raw.tickers;
