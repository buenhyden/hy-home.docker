-- Windows operator read-only login for dev-pg (SPEC-0276 TSK-0040, D-WDB).
--
-- DBeaver on Windows .22 reaches dev-pg through its SSH tunnel to the
-- loopback port. win_opsflow_reader reads the ops_flow schema of
-- opsflow_dev, now and for tables its owner creates later, and every session
-- is read-only; it reuses no project role. Each run sets the password from
-- the secret. Rollback: ALTER ROLE win_opsflow_reader NOLOGIN. Run only
-- through run-feature-provision.sh.
\set ON_ERROR_STOP on
\getenv reader_secret WIN_OPSFLOW_READER_PASSWORD
\if :{?reader_secret} \else \echo 'windows reader: WIN_OPSFLOW_READER_PASSWORD is not set' \\ SELECT 'missing reader secret'::int; \endif

SET log_statement = 'none';
SET log_min_error_statement = panic;

SELECT length(:'reader_secret') BETWEEN 16 AND 512 AS secret_ok \gset
\if :secret_ok \else \echo 'windows reader: the secret must be 16-512 characters' \\ SELECT 'invalid reader secret'::int; \endif

SELECT EXISTS (SELECT 1 FROM pg_catalog.pg_database WHERE datname = 'opsflow_dev') AS db_ok \gset
\if :db_ok \else \echo 'windows reader: opsflow_dev is not provisioned' \\ SELECT 'missing opsflow_dev'::int; \endif

SELECT pg_advisory_lock(hashtext('dev-pg:windows-reader'));

SELECT NOT EXISTS (
         SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'win_opsflow_reader'
       ) AS create_role
\gset
\if :create_role
BEGIN;
CREATE ROLE win_opsflow_reader NOLOGIN;
COMMENT ON ROLE win_opsflow_reader IS 'dev-pg:windows:reader';
COMMIT;
\endif

SELECT EXISTS (
         SELECT 1 FROM pg_catalog.pg_roles r
         WHERE r.rolname = 'win_opsflow_reader'
           AND NOT (r.rolsuper OR r.rolcreatedb OR r.rolcreaterole
                    OR r.rolreplication OR r.rolbypassrls)
           AND pg_catalog.shobj_description(r.oid, 'pg_authid') = 'dev-pg:windows:reader'
       ) AS role_ok
\gset
\if :role_ok \else \echo 'windows reader: win_opsflow_reader exists without this job''s marker' \\ SELECT 'role ownership mismatch'::int; \endif

SELECT format(
  'ALTER ROLE win_opsflow_reader WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 5 PASSWORD %L',
  :'reader_secret'
)
\gexec
\unset reader_secret
ALTER ROLE win_opsflow_reader SET default_transaction_read_only = on;
ALTER ROLE win_opsflow_reader SET statement_timeout = '60s';
GRANT CONNECT ON DATABASE opsflow_dev TO win_opsflow_reader;

\connect opsflow_dev
GRANT USAGE ON SCHEMA ops_flow TO win_opsflow_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA ops_flow TO win_opsflow_reader;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA ops_flow TO win_opsflow_reader;
ALTER DEFAULT PRIVILEGES FOR ROLE opsflow_owner IN SCHEMA ops_flow
  GRANT SELECT ON TABLES TO win_opsflow_reader;
ALTER DEFAULT PRIVILEGES FOR ROLE opsflow_owner IN SCHEMA ops_flow
  GRANT SELECT ON SEQUENCES TO win_opsflow_reader;

DO $verify$ BEGIN
  IF EXISTS (SELECT 1 FROM pg_auth_members WHERE member = 'win_opsflow_reader'::regrole) THEN
    RAISE EXCEPTION 'windows reader holds role memberships';
  END IF;
  -- A READ WRITE transaction overrides the read-only default; temp tables
  -- must stay refused wherever the login can connect.
  IF EXISTS (SELECT 1 FROM pg_database
             WHERE has_database_privilege('win_opsflow_reader', datname, 'CONNECT')
               AND has_database_privilege('win_opsflow_reader', datname, 'TEMP')) THEN
    RAISE EXCEPTION 'windows reader can create temporary tables';
  END IF;
END $verify$;
