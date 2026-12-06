-- Windows operator read-only login for mng-pg (SPEC-0276 TSK-0040, D-WDB).
--
-- DBeaver on Windows .22 reaches mng-pg through its SSH tunnel to the
-- loopback port. win_ops_reader reads every operations database except
-- keycloak through pg_read_all_data, holds CONNECT only where listed, and
-- every session is read-only. The job also takes CONNECT and TEMP back from
-- PUBLIC on the databases that still had them; owners and explicit grantees
-- (grafana_reader, dbt, debezium) keep theirs. Each run sets the password
-- from the secret. It also takes TEMP (not CONNECT) back from PUBLIC on
-- postgres. Rollback: GRANT CONNECT, TEMP ON DATABASE <db> TO PUBLIC;
-- GRANT TEMP ON DATABASE postgres TO PUBLIC;
-- ALTER ROLE win_ops_reader NOLOGIN. Run only through run-feature-provision.sh.
\set ON_ERROR_STOP on
\getenv reader_secret WIN_OPS_READER_PASSWORD
\if :{?reader_secret} \else \echo 'windows reader: WIN_OPS_READER_PASSWORD is not set' \\ SELECT 'missing reader secret'::int; \endif

-- Keep the password-bearing statement out of the server log even if it fails.
SET log_statement = 'none';
SET log_min_error_statement = panic;

SELECT length(:'reader_secret') BETWEEN 16 AND 512 AS secret_ok \gset
\if :secret_ok \else \echo 'windows reader: the secret must be 16-512 characters' \\ SELECT 'invalid reader secret'::int; \endif

SELECT pg_advisory_lock(hashtext('mng-pg:windows-reader'));

-- Only databases that exist here; a missing one is skipped, not an error.
SELECT format('REVOKE CONNECT, TEMPORARY ON DATABASE %I FROM PUBLIC', datname)
FROM pg_catalog.pg_database
WHERE datname IN ('airflow', 'app_db', 'keycloak', 'n8n', 'sonarqube')
\gexec

-- postgres keeps PUBLIC CONNECT (DBeaver's default database and the
-- mng_pg_monitor exporter) but loses PUBLIC TEMP: a READ WRITE transaction
-- overrides the read-only default, and only superusers used temp there.
SELECT format('REVOKE TEMPORARY ON DATABASE %I FROM PUBLIC', datname)
FROM pg_catalog.pg_database
WHERE datname IN ('postgres')
\gexec

SELECT NOT EXISTS (
         SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'win_ops_reader'
       ) AS create_role
\gset
\if :create_role
BEGIN;
CREATE ROLE win_ops_reader NOLOGIN;
COMMENT ON ROLE win_ops_reader IS 'mng-pg:windows:reader';
COMMIT;
\endif

-- Only the role this job created carries the marker; another login is never
-- altered.
SELECT EXISTS (
         SELECT 1 FROM pg_catalog.pg_roles r
         WHERE r.rolname = 'win_ops_reader'
           AND NOT (r.rolsuper OR r.rolcreatedb OR r.rolcreaterole
                    OR r.rolreplication OR r.rolbypassrls)
           AND pg_catalog.shobj_description(r.oid, 'pg_authid') = 'mng-pg:windows:reader'
       ) AS role_ok
\gset
\if :role_ok \else \echo 'windows reader: win_ops_reader exists without this job''s marker' \\ SELECT 'role ownership mismatch'::int; \endif

SELECT format(
  'ALTER ROLE win_ops_reader WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 10 PASSWORD %L',
  :'reader_secret'
)
\gexec
\unset reader_secret
ALTER ROLE win_ops_reader SET default_transaction_read_only = on;
ALTER ROLE win_ops_reader SET statement_timeout = '60s';
GRANT pg_read_all_data TO win_ops_reader;

SELECT format('GRANT CONNECT ON DATABASE %I TO win_ops_reader', datname)
FROM pg_catalog.pg_database
WHERE datname IN ('airflow', 'app_db', 'mlflow', 'n8n', 'pact_broker', 'sonarqube', 'superset')
\gexec

-- Fail instead of reporting a least-privilege role when keycloak is still
-- reachable or another membership was added by hand.
DO $verify$ BEGIN
  IF EXISTS (SELECT 1 FROM pg_database WHERE datname = 'keycloak'
             AND has_database_privilege('win_ops_reader', datname, 'CONNECT'))
     OR EXISTS (
       SELECT 1 FROM pg_auth_members m JOIN pg_roles g ON g.oid = m.roleid
       WHERE m.member = 'win_ops_reader'::regrole
         AND g.rolname <> 'pg_read_all_data')
     OR EXISTS (SELECT 1 FROM pg_database
                WHERE has_database_privilege('win_ops_reader', datname, 'CONNECT')
                  AND has_database_privilege('win_ops_reader', datname, 'TEMP')) THEN
    RAISE EXCEPTION 'windows reader holds access beyond its grants';
  END IF;
END $verify$;
