---
title: "D-WDB Windows Database Access Task"
version: "0.5.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-08"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0040"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-05"
---

# D-WDB Windows Database Access Task

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the task payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Scope

##### Objective and Parent

Own AC-0043, AC-0044, W42 and W43 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-05 (KST) the user asked, in this chat, to run `prompts/docker/04_D-WDB.md` of the workspace task prompt package v13, limited to that prompt, through commit, push, PR and merge. User decisions Q13-LAN and Q13-DB-SCOPE require Windows .22 access to both dev-pg's project database and mng-pg's operations databases. In this chat the owner then decided: dev-pg read-only on `opsflow_dev`; mng-pg read-only on every operations database except keycloak; the clients are DBeaver (JDBC) and, later, Windows programs; DBeaver already reaches both servers over an SSH tunnel to the loopback ports as `postgres`, and the LAN route is for future Windows services; login creation is approved; PUBLIC CONNECT is revoked after the impact study (approved); the passwords live in repository secret files with catalog and public registry rows. Work runs on branch `feat/d-wdb-windows-db-readers`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Access contract (D-WDB-T01)

| Row | Cluster and database | Windows principal | Rights | Path |
| --- | --- | --- | --- | --- |
| DB-A01 | dev-pg `opsflow_dev`, schema `ops_flow` | `win_opsflow_reader`, no project role reused | CONNECT, USAGE, SELECT on tables and sequences, including tables `opsflow_owner` creates later; read-only sessions | DBeaver SSH tunnel to `127.0.0.1:25433` |
| DB-A02 | mng-pg airflow, app_db, mlflow, n8n, pact_broker, sonarqube, superset (not keycloak) | `win_ops_reader` | `pg_read_all_data`, CONNECT on those seven only; read-only sessions | DBeaver SSH tunnel to `127.0.0.1:25432` |
| DB-A03 | Hermes SQL | none | no SQL task is named, so not applicable; a human's rights are never promoted to a program | - |

Observed on Linux .13 (read-only): both servers publish only `127.0.0.1`, `ssl` is off, `pg_hba` is the image default (`scram-sha-256` for every non-loopback host). mng-pg granted CONNECT and TEMP to PUBLIC on airflow, app_db, keycloak, n8n and sonarqube; the real cross-database consumers already hold explicit grants (`grafana_reader` on airflow and n8n, `dbt` and `debezium` on app_db), live sessions connect only to their own database, the exporters use only the default database and pgBackRest connects as a superuser, so the revoke cuts no known consumer. Rollback: `GRANT CONNECT, TEMP ON DATABASE <db> TO PUBLIC`.

###### Logins and PUBLIC revoke (D-WDB-T03)

`mng-pg-windows-reader-provision` and `dev-pg-windows-reader-provision` are one-shot jobs selected only by profile `windows-db-readers` (POL-0078), so a normal start never needs their secrets; their dependency on the server is `required: false`. Both reuse `run-feature-provision.sh`, which passes the secret through the environment to `\getenv`, never argv. Each run marks and owns its role (as the monitor jobs do), sets LOGIN, CONNECTION LIMIT 3, `default_transaction_read_only`, `statement_timeout` 60 s and the password from `secrets/db/mng-pg/win_ops_reader_password.txt` or `secrets/db/dev-pg/win_opsflow_reader_password.txt` (catalog PG-043 and PG-042), and fails if the role holds more than its grants. The mng job also revokes CONNECT and TEMP from PUBLIC on the five databases.

###### Future LAN route (D-WDB-T02), designed and proven in isolation only

Traefik 3.8 TCP entryPoint on `192.168.0.13:15432`; routers `HostSNI(dev-pg.hy.home.arpa)` and `HostSNI(mng-pg.hy.home.arpa)` with `tls.passthrough` (Traefik answers the Postgres STARTTLS request, then routes on SNI; [Traefik TCP TLS](https://doc.traefik.io/traefik/reference/routing-configuration/tcp/tls/)); TCP `ipAllowList` 192.168.0.22/32; `HYHOME-LAN-GUARD` admitting only .22 on 15432; a dedicated internal network for Traefik and the two servers only; `ssl=on` with HOME-CA server certificates whose SAN is the FQDN; a managed `pg_hba` with `hostssl` and SCRAM for the Traefik peer and a `reject` for the rest of that network before the general rule; clients use `sslmode=verify-full` (libpq sends SNI by default; pgJDBC SNI is unverified). LAN DNS already answers every `*.hy.home.arpa` name with .13. Nothing is published until a Windows program and its own login are named (POL-0111-R6).

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0040 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0040 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0040 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The owner must create the two secret files and add PG-042 and PG-043 to the public registry before the secret suites pass and before the jobs can run.
- Applying the jobs changes live databases; it needs the owner's approval at the merged SHA.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0043 | W42 | observation | Linux .13, 2026-12-05, mng-pg and dev-pg | psql read-only (`pg_database` ACL, `pg_stat_activity`, `pg_hba_file_rules`, `SHOW ssl`), docker port | Read the databases, their ACLs, live sessions, TLS and host rules | 0 | PASS | As recorded under Access contract; no secret was read | true | - |
| E02 | AC-0043 | W42 | automated | New tests before the provision jobs existed | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_windows_db_readers` | 1 | FAIL | Witnessed RED: both job checks failed (the services did not exist); the first run also exposed a test bug (`n8n` missed by a letters-only pattern), fixed in the test | true | - |
| E03 | AC-0043 | W42 | automated | Branch with the jobs, root secrets and the dedicated profile | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_windows_db_readers` | 0 | PASS | 5 tests: the mng login reads seven databases and never keycloak, PUBLIC loses CONNECT on exactly five, `pg_read_all_data` only; the dev login reads only `ops_flow` with future tables; both are bounded, read-only and secret-fed; both jobs mount their secret on their data network without ports | true | E02 |
| E04 | AC-0043 | W42 | automated | Branch head | bash and Python 3.12 (.venv) | `bash scripts/validation/validate-docker-compose.sh`; `python scripts/validation/check-interface-policy.py`; `python scripts/validation/check-operations-catalog.py`; `python -m unittest tests.validation.test_compose_baseline_gates tests.validation.test_compose_overlay_register tests.validation.test_service_runtime_compatibility tests.lib.supply_chain.test_update_gates` | 0 | PASS | Every profile renders, `windows-db-readers` with two services; 0 interface violations; operations catalog PASS after the m0021 rows and Guide bindings; compose, overlay, runtime-compatibility and SEC01 update-gate suites OK after the update ledger gained both jobs (rows, census, added services on the hash re-bind, advisory review and 2026-11-30 round copied from the monitor-provision siblings on the same images, runtime NOT_OBSERVED; no new lookup) | true | - |
| E05 | AC-0043 | W42 | automated | Branch head before the owner's registry rows | Python 3.12 (.venv) on PATH | `python -m unittest tests.validation.test_secret_metadata_sync tests.validation.test_secret_catalog_contract tests.lib.ops.test_openbao_consumer_migration` | 1 | FAIL | PG-042 and PG-043 are in the catalog but not yet issued in the public registry (`catalog_public_source_drift`, unregistered paths) | true | - |
| E06 | AC-0043 | W42 | observation | Isolated fixture, 2026-12-05: network `wdb-iso-net`, `postgres:18.7-alpine` with a throwaway CA and a server certificate for `dev-pg.hy.home.arpa`, Traefik v3.8.0 (`00c9734983e7`) file-provider TCP router with HostSNI, passthrough and an allowlist for one client address; no host port, no live service | docker, openssl, psql 18 | Connect through Traefik with libpq | 0 | PASS | Allowed client with `verify-full` and the right CA: `ssl=t`, TLSv1.3 through STARTTLS; also with `sslnegotiation=direct`; wrong CA: certificate verify failed; IP host without SNI: no router, connection closed; non-allowlisted client: connection closed. All throwaway containers, networks and files removed. pgJDBC SNI NOT_RUN | true | - |
| E07 | AC-0043 | W42 | observation | Windows .22 DBeaver over SSH as `win_opsflow_reader` on dev-pg | DBeaver (JDBC) | `select current_database(), current_user` and a read of `ops_flow`; a write refused | - | NOT_RUN | Waits for the secret files, the registry rows and the approved apply (DB-A01) | true | - |
| E08 | AC-0043 | W42 | observation | Windows .22 DBeaver over SSH as `win_ops_reader` on mng-pg | DBeaver (JDBC) | Read an allowed database; keycloak and writes refused | - | NOT_RUN | Waits as E07 (DB-A02) | true | - |
| E09 | AC-0043 | W42 | observation | `main` `9452da9e1` (PR #1484 merged), after the owner ran both provisioning jobs | psql read-only (`pg_roles`, `pg_database` ACL, `pg_stat_activity`, privilege functions) | Read the reader roles, database ACLs, live sessions and effective privileges | 0 | PASS | Both readers LOGIN, not superuser, `default_transaction_read_only=on`, `statement_timeout=60s`; PUBLIC CONNECT and TEMP gone from airflow, app_db, keycloak, n8n and sonarqube; `win_ops_reader` CONNECT on the seven allowed databases only (none on keycloak), member of `pg_read_all_data` and not of `pg_write_all_data`, no CREATE or TEMP; `win_opsflow_reader` CONNECT on `opsflow_dev` only, USAGE but no CREATE on `ops_flow`, SELECT on all 9 relations and no write privilege on any; app sessions unchanged (airflow 7, keycloak 2, mlflow 2, n8n 3, exporter 1) and the Grafana, dbt and Debezium grants kept | true | - |
| E10 | AC-0043 | W42 | observation | Windows .22 DBeaver 26.3.0 over the owner's SSH tunnel to `127.0.0.1:25432`, login `win_ops_reader` | DBeaver (JDBC) | Read an allowed database; keycloak and writes refused | 0 | PASS | Connected and read; a write refused with `read-only transaction`; connecting to keycloak refused with `permission denied for database "keycloak"` (no CONNECT privilege). A first keycloak attempt hit `too many connections for role` because DBeaver opens three sessions per connection (Main 2, Metadata 1) and the limit was 3 | true | E08 |
| E11 | AC-0043 | W42 | observation | Windows .22 DBeaver 26.3.0 over SSH to `127.0.0.1:25433`, login `win_opsflow_reader`, database `opsflow_dev` | DBeaver (JDBC) | Connect to `opsflow_dev` | 0 | PASS | Connected after the connection's database was set to `opsflow_dev`; the default `postgres` database was refused for lack of CONNECT, as designed | true | - |
| E12 | AC-0043 | W42 | observation | Windows .22 DBeaver 26.3.0 over SSH as `win_opsflow_reader` on dev-pg, database `opsflow_dev` (connection and current database in E11), after E07 | DBeaver (JDBC) | `select current_database(), current_user` and a read of `ops_flow`; a write refused | 0 | PASS | `SELECT count(*) FROM information_schema.tables WHERE table_schema = 'ops_flow'` returned 9; `CREATE TABLE ops_flow.wdb_probe(x int)` was refused | true | E07 |
| E13 | AC-0043 | W42 | observation | `main` `99c0f505d` (PR #1485 merged), after the owner reran both jobs | psql read-only (`pg_roles`) | Read `rolconnlimit` of both readers | 0 | PASS | Job output REVOKE x5, GRANT x7 (mng) and ALTER DEFAULT PRIVILEGES x2 (dev), with one harmless NOTICE that `pg_read_all_data` membership already existed; `win_ops_reader` 10, `win_opsflow_reader` 5 | true | - |
| E14 | AC-0044 | W43 | automated | New test before the script existed | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_app_db_account` | 1 | FAIL | RED as intended: 5 of 6 failed because `scripts/operations/app-db-account.py` did not exist | true | - |
| E15 | AC-0044 | W43 | automated | Branch head with the script | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_app_db_account` | 0 | PASS | 6 tests OK: the dev plan passes `project.validate`, the next free PG IDs, registry lines with empty values, the Windows LAN checklist, invalid IDs refused, mng without a manifest, nothing written | true | E14 |
| E16 | AC-0044 | W43 | automated | Branch head | Python 3.12 (.venv), markdownlint-cli2, ruff | `python -m unittest tests.validation.test_app_db_account tests.lib.gate.test_github_workflow_contract tests.validation.test_dev_pg_provision tests.validation.test_windows_db_readers`; `check-script-manifest.py`; `check-github-workflow-contract.py`; `check-operations-catalog.py`; `check-document-links.py --mode all --changed` and `--mode direction --changed`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; markdownlint; ruff | 0 | PASS | 97 tests OK; manifest, workflow contract and operations catalog PASS; links no failure (pending dispositions only); metadata 0 violations; markdownlint and ruff clean | true | - |
| E17 | AC-0043 | W42 | automated | Branch `docs/searxng-split-evidence` head `31366651a`, after the owner issued PG-042 and PG-043 in the public registry (#1484) | Python 3.12 (.venv) on PATH | `python -m unittest tests.validation.test_secret_metadata_sync tests.validation.test_secret_catalog_contract tests.lib.ops.test_openbao_consumer_migration` | 0 | PASS | 104 tests OK | true | E05 |
| E18 | AC-0043 | W42 | automated | Branch `fix/doable-gaps-wdb-storage`, new asserts before the SQL change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_windows_db_readers` | 1 | FAIL | Witnessed RED: 3 failures (both logins lack the CONNECT-and-TEMP fail-closed check; mng-pg `postgres` keeps PUBLIC TEMP) | false | - |
| E19 | AC-0043 | W42 | automated | Same branch with the SQL change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_windows_db_readers` | 0 | PASS | 6 tests OK | false | E18 |
| E20 | AC-0043 | W42 | observation | Negative fixture 2026-12-06: `wdbfx-mng` and `wdbfx-dev` from the production images (`hy-home/mng-pg:18.7-pgbackrest2.60.1`, `hy-home/dev-pg:18.7-ts2.32.1-pgbackrest2.60.1-r1`, PostgreSQL 18.7), `--network none`, trust auth, fixture databases, a table, a sequence and a PUBLIC-EXECUTE `SECURITY DEFINER` insert function; passwords generated inside the containers; removed with their anonymous volumes | docker, psql 18 | Real `windows-reader.sql` files applied, then each reader ran the listed statements | 0 | PASS | As the readers: read OK; INSERT refused under the read-only default and, after `BEGIN READ WRITE`, refused by privilege; DDL refused; `CREATE TEMP TABLE` refused where TEMP is revoked; `nextval` refused; keycloak refused. Before the change, mng `postgres` (PUBLIC TEMP) allowed a temp table under READ WRITE; after it, refused while CONNECT stays. The new check failed the job closed on a fixture DB that still had PUBLIC TEMP (mlflow, dev `postgres`) and passed once the fixture matched production. Two reruns left identical grants (idempotent). After `ALTER ROLE … NOLOGIN` both logins were refused. A PUBLIC-EXECUTE `SECURITY DEFINER` write function is a bypass (row inserted) — see E21 | false | - |
| E21 | AC-0043 | W42 | observation | HOME 2026-12-06 ~04:00 UTC, read-only catalog queries as `postgres` | psql 18 (`docker exec … psql -At`) | `aclexplode(datacl)` per database; `pg_proc` with `prosecdef` and PUBLIC EXECUTE outside `pg_catalog`/`information_schema` in every database the readers reach; `has_database_privilege` for both readers; `pg_stat_activity` on mng `postgres` | 0 | PASS | PUBLIC CONNECT/TEMP: off on airflow, app_db, keycloak, mlflow, n8n, pact_broker, sonarqube, superset and dev `opsflow_dev`; on for mng `postgres` (CONNECT and TEMP) and dev `postgres` (TEMP only; no CONNECT). PUBLIC-EXECUTE `SECURITY DEFINER` functions: 0 in all nine reachable databases. Only reader pair with CONNECT and TEMP: mng `postgres`. Sessions there: `mng_pg_monitor` and `postgres` only; `temp_files` 0 | false | - |
| E22 | AC-0043 | W42 | observation | HOME `main` `65558d565`, 2026-12-06; owner-run RUN-0028 and RUN-0100 rotation | Owner shell; DBeaver over SSH | Owner regenerated both reader secret files (values not printed), then reran `docker compose --profile windows-db-readers run --rm mng-pg-windows-reader-provision` and `dev-pg-windows-reader-provision` | 0 | PASS | Owner report: both jobs exited 0, which also applied the TEMP revoke in `windows-reader.sql`; new DBeaver connections as `win_ops_reader` on `n8n` (mng-pg) and `win_opsflow_reader` on `opsflow_dev` (dev-pg) both ran their queries | false | - |
| E23 | AC-0043 | W42 | observation | HOME 2026-12-06 14:31 KST, after E22, read-only | Prometheus API, `pgbackrest info` in both clusters, psql catalog queries as `postgres`, docker CLI | `pg_up`; `pgbackrest info` per stanza; databases where each reader holds both CONNECT and TEMP; unhealthy containers; active `opsflow_*` sessions | 0 | PASS | `pg_up` mng 1 and dev 1; pgBackRest lists the latest full backups (mng `20261205-185947F`, dev `20261205-190122F`); databases where the reader has CONNECT and TEMP: none on mng-pg, none on dev-pg (the mng `postgres` PUBLIC TEMP revoke is live); no unhealthy containers; no active `opsflow_*` sessions at that moment, and the reader SQL does not touch the opsflow roles. Closes the owner rotation and regression condition | false | - |
| E24 | AC-0043 | W42 | observation | HOME 2026-12-08 ~01:1x KST, v15 D-WDB recheck, read-only transactions as `postgres` | psql 18 via `docker exec`; docker CLI | `show ssl`; published ports; role attributes, memberships and settings of both readers; databases where each reader holds CONNECT, CREATE or TEMP; `pg_database.datacl` of `postgres`, `template1`, `keycloak`; user tables in mng `postgres` and `template1` | 0 | PASS | Both clusters `ssl` off; publications only `127.0.0.1:25433` (dev-pg) and `127.0.0.1:25432` (mng-pg); images `hy-home/dev-pg:18.7-ts2.32.1-pgbackrest2.60.1-r1` and `hy-home/mng-pg:18.7-pgbackrest2.60.1`, both up since 2026-12-05T23:56Z. dev `win_opsflow_reader`: login, not superuser, limit 5, no memberships, no CREATEDB/CREATEROLE/REPLICATION/BYPASSRLS, settings `default_transaction_read_only=on; statement_timeout=60s`, CONNECT only `opsflow_dev` (and `template0`, which allows no connections); PUBLIC still has TEMP on `postgres` but the role has no CONNECT there; `template1` has no PUBLIC grant. mng `win_ops_reader`: login, not superuser, limit 10, member of `pg_read_all_data` only, same attributes and settings, CONNECT on the seven approved databases plus `postgres` and `template1` through PUBLIC (`=c/postgres`), not `keycloak` (`keycloak={keycloak=CTc/keycloak}`), no CREATE or TEMP anywhere; `postgres` and `template1` hold 0 user tables. Readers unchanged since E22/E23 and within the designed scope | true | - |
| E25 | AC-0043 | W42 | observation | Isolated fixture, 2026-12-08 ~01:00–01:08 KST: internal network `wdb-jdbc-net` (no host port), `postgres:18.7-alpine` with `ssl=on`, a throwaway CA and a server certificate with SAN `dev-pg.hy.home.arpa`; `traefik:v3.8.0` (digest `00c9734983e7…`, the HOME image) file-provider TCP router `HostSNI(dev-pg.hy.home.arpa)` with `tls.passthrough: true` on `:15432`; no live service | Compiled Java probe on `eclipse-temurin:21-jre-alpine`, pgJDBC 42.7.15 and 42.7.4 from Maven Central (SHA-1 verified), `--add-host dev-pg.hy.home.arpa:<Traefik IP>` | Connect through Traefik with pgJDBC and read `pg_stat_ssl` for the backend | 0 | PASS | 42.7.15 `sslmode=verify-full` with the right CA: ssl=true, TLSv1.3; 42.7.4 the same; 42.7.15 with `sslNegotiation=direct`: ssl=true, TLSv1.3; wrong CA: PKIX path building failed; IP host without SNI (`sslmode=require`): handshake terminated (no router); `sslmode=disable`: protocol error, session setup failed (no plaintext path). Closes E06's pgJDBC SNI NOT_RUN. Throwaway containers, network, Java images and files removed; one anonymous PostgreSQL data volume (created 01:00:47 KST) is left for the owner, since `docker volume rm` is owner-only. Production unchanged | true | - |

##### Resolution Links

E03 resolves E02 with the same suite after the jobs were added. E10 resolves E08 and E12 resolves E07 with the same Windows check after the apply. E17 resolves E05 with the same suites after the owner issued the registry rows. E15 resolves E14 with the same suite after the script was added. E19 resolves E18 with the same suite after the SQL change.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0043 | accept | accepted | E01,E03,E04,E06,E09,E10,E11,E12,E13,E17 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0044 | accept | accepted | E15,E16 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Done 2026-12-05: the owner created both secret files and the public registry rows (PG-042, PG-043), the PR merged as `9452da9e1`, and the owner ran both provisioning jobs (E09 to E11).
- DB-A01 (dev-pg) and DB-A02 (mng-pg) both pass on Windows: read allowed, writes refused, keycloak refused (E10, E12).
- Owner decision 2026-12-05: the connection limits are 10 (`win_ops_reader`) and 5 (`win_opsflow_reader`), since DBeaver opens three sessions per connection; applied (E13).
- The production LAN route stays unpublished until a Windows program and its login are named; pgJDBC SNI is now checked in isolation (E25), so no design item is open. App database accounts follow the onboarding procedure (D-WDB stage 2).
- D-WDB stage 2 (2026-12-06): the user asked for the account procedure, script and guide for apps still being designed, whose name, cluster, accounts and runtime are undecided. The script only plans; creating a real app's accounts is a later owner-approved PR plus the owner's secret files, registry rows and job run.
- 2026-12-06: the owner accepted AC-0043 and AC-0044 in this chat ("AC-0043, 0044, 0045, 0046, 0047 승인"); the open items above move with their named owners.
- TLS evidence under the owner's SSH decision: `pg_stat_ssl` does not apply. Both clusters run with `ssl=off` behind loopback publications, and DBeaver reaches them only through the owner's SSH tunnel, so the SSH transport encrypts the session. The PostgreSQL TLS checks (`verify-full`, wrong CA, no SNI, other source) were proven on the isolated route (E06) and run against production only when the LAN route opens for a named app.
- Idempotence: the owner's rerun of both jobs (E13) and two fixture reruns (E20) left identical grants.
- Owner-approved hardening (2026-12-06), source in this branch: mng `postgres` loses PUBLIC TEMP (CONNECT stays), and both jobs fail closed if a reader can connect to and create temp tables in any database (E18 to E21). Live apply is the owner's rerun of both jobs at the merged SHA, after which E21's pair check must show no CONNECT-and-TEMP pair.
- Residual: a PUBLIC-EXECUTE `SECURITY DEFINER` function that writes would let a reader write (E20); none exists today in the nine reachable databases (E21). A blanket EXECUTE revoke needs an impact study per database and is not part of this change; RUN-0028 and RUN-0100 carry the audit query.
- D-WLAN-H01 (the D-WLAN handoff to D-WDB, raised in TSK-0038, which is terminal) is closed in the interface ledger: DB-A01 and DB-A02 passed over the owner-chosen SSH tunnel (E10, E12; AC-0043 accepted) and the LAN TCP database route is deferred to named future apps. The same change brings the ledger's `searxng-api` budget text to the 2026-12-06 state (per-user Basic, 15/min global budget; TSK-0043 E06, E07); D-SEARX-H01 itself was closed by PR #1501. `check-interface-policy.py` reports 0 violations and `tests.validation.test_interface_policy` and `test_lan_access` pass.
- Owner-approved rotation (2026-12-06): done. The owner rotated both reader passwords and applied the TEMP revoke (E22); the read-only regression of exporters, pgBackRest, reader privileges and containers passed (E23).
- v15 D-WDB (2026-12-08): the v15 prompt names a LAN TLS route (dedicated .13 TCP entryPoint, exact SNI, .22-only allow, PostgreSQL TLS passthrough, `verify-full`, `pg_stat_ssl`) as its default. The owner decided in this chat (2026-12-08, "SSH 터널 유지 (권장)") to keep the 2026-12-05 SSH-tunnel decision for DB-A01 and DB-A02, so no route, certificate, publication or credential changed. The LAN TLS route stays designed and isolation-proven (E06) and opens only when a named Windows program and its login exist; `pg_stat_ssl` does not apply under SSH. The read-only recheck (E24) found both readers unchanged.
- Correction to the DB-A02 scope table: "CONNECT on those seven only" is narrower than the implemented design. The provisioning script keeps PUBLIC CONNECT on mng `postgres` (DBeaver's default database and the `mng_pg_monitor` exporter) and `template1` also keeps PUBLIC CONNECT, so the effective set is the seven approved databases plus `postgres` and `template1`, both holding no user tables, with `keycloak` refused (E24; E21 already counted nine reachable databases).
- Owner decision 2026-12-08 (~01:0x KST): keep the LAN TLS route deferred and close its one open item with the isolated pgJDBC SNI check ("보류 + pgJDBC SNI 격리 확인 (권장)"); done in E25. The route opens only for a named Windows program that cannot use the SSH tunnel, starting with dev-pg only; the mng-pg LAN route stays closed in principle and operator reads use the SSH tunnel. App database accounts: none needed yet (owner: "not yet"); when an app is named, run `scripts/operations/app-db-account.py plan` (dev-pg automated by the project engine; mng-pg manual SQL per GDE/RUN-0028 and GDE/RUN-0100).
- 2026-12-08 (v15 D-WDB T04 review): AC-0043 and AC-0044 are accepted and both required rows pass on Windows (DB-A01 E10, DB-A02 E12), so the Task closes. E07 and E08 stay NOT_RUN as written and are resolved by E12 and E10. `pg_stat_ssl` and the production TLS refusals do not apply under the owner's SSH-tunnel decision; they are proven on the isolated route (E06, E25) and run against production only when the LAN route opens for a named Windows program, which is a new Task. The residual SECURITY DEFINER audit stays with RUN-0028 and RUN-0100.

#### Handoff

##### Promotion Receipt

The two provision jobs and SQL, the `windows-db-readers` profile, root secrets PG-042 and PG-043, ledger and inventory rows, GDE-0028 and 0100 text, `test_windows_db_readers` and the LAN route design.

##### Next Owner

The Task is completed with AC-0043 and AC-0044 accepted. @buenhyden opens a new Task for the LAN TLS route when a named Windows program needs it, and for a named app's database accounts.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
