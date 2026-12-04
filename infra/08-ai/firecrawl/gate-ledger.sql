-- firecrawl-gate receipt ledger (SPEC-0276 TSK-0034 T03, POL-0113).
-- Runs as the superuser: on a new data volume from docker-entrypoint-initdb.d,
-- and on an existing one through RUN-0113. Idempotent. The role password is
-- read on the server from the mounted secret and never passes through argv.
\set ON_ERROR_STOP on

DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'firecrawl_gate') THEN
    CREATE ROLE firecrawl_gate LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT
      CONNECTION LIMIT 8;
  END IF;
END
$$;
SELECT format('ALTER ROLE firecrawl_gate PASSWORD %L',
              btrim(pg_read_file('/run/secrets/firecrawl_gate_db_password'), E' \r\n'))
\gexec

CREATE SCHEMA IF NOT EXISTS firecrawl_gate AUTHORIZATION firecrawl_gate;
REVOKE ALL ON SCHEMA firecrawl_gate FROM PUBLIC;
-- The gate role sees only its own schema: none of NuQ's queue tables.
REVOKE ALL ON SCHEMA public FROM firecrawl_gate;

CREATE TABLE IF NOT EXISTS firecrawl_gate.receipts (
  consumer_id     text        NOT NULL CHECK (consumer_id ~ '^[a-z0-9][a-z0-9-]{0,31}$'),
  idem_key        text        NOT NULL CHECK (idem_key ~ '^[A-Za-z0-9._:-]{8,128}$'),
  request_sha256  text        NOT NULL CHECK (request_sha256 ~ '^[0-9a-f]{64}$'),
  state           text        NOT NULL
    CHECK (state IN ('ACCEPTED', 'SUBMITTED', 'REJECTED', 'UNKNOWN_OUTCOME')),
  upstream_job_id text,
  created_at      timestamptz NOT NULL DEFAULT now(),
  updated_at      timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (consumer_id, idem_key)
);
CREATE TABLE IF NOT EXISTS firecrawl_gate.jobs (
  upstream_job_id text        PRIMARY KEY,
  consumer_id     text        NOT NULL,
  created_at      timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE firecrawl_gate.receipts OWNER TO firecrawl_gate;
ALTER TABLE firecrawl_gate.jobs OWNER TO firecrawl_gate;
