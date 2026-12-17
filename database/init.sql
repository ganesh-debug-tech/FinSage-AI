-- ===========================================================================
-- FinSage AI - role and database bootstrap
-- Run once as a PostgreSQL superuser (e.g. the `postgres` account):
--   psql -h localhost -U postgres -f database/init.sql
--
-- Change the password before using this in any shared/remote environment.
-- ===========================================================================

CREATE ROLE finsage WITH LOGIN PASSWORD 'finsage';

CREATE DATABASE finsage OWNER finsage;

-- Optional: dedicated schema permissions are unnecessary because the role
-- owns the database. Connect and apply the tables with:
--   psql -h localhost -U finsage -d finsage -f database/schema.sql
