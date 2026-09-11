-- Runs once, automatically, the first time the Postgres container's data
-- volume is initialized (docker-entrypoint-initdb.d convention). Enables
-- the pgvector extension before the backend's init_db() creates tables
-- that depend on the `vector` column type.
CREATE EXTENSION IF NOT EXISTS vector;
