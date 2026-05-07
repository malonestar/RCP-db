-- v1.5 migration: store a friendly source-name string per recipe.
-- Populated at ingest time from recipe-scrapers' .site_name(), with a fallback
-- lookup map for sites where it returns empty, with the bare domain as a final
-- fallback so the column is never null for new rows.
--
-- Existing rows are NOT auto-backfilled by this migration (PRAGMA only). Run
-- the backfill UPDATEs manually after deploy if you care about pre-v1.5 rows.

ALTER TABLE recipes ADD COLUMN source_name TEXT;
PRAGMA user_version = 2;
