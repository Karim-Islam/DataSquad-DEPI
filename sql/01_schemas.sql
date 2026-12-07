-- Phase 3 - run once in the Dedicated SQL pool (Synapse Studio > Develop > SQL script,
-- "Connect to" = your Dedicated pool).
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'raw')       EXEC('CREATE SCHEMA raw');
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'staging')   EXEC('CREATE SCHEMA staging');
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'marts')     EXEC('CREATE SCHEMA marts');
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'reporting') EXEC('CREATE SCHEMA reporting');
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'audit')     EXEC('CREATE SCHEMA audit');
