---
title: "D-WLAN Windows Service Access Task"
version: "0.5.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-05"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0038"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-05"
---

# D-WLAN Windows Service Access Task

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

Own AC-0041 and W40 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-05 (KST) the user asked, in this chat, to run `prompts/docker/03_D-WLAN.md` of the workspace task prompt package v13, limited to that prompt, through commit, push, PR and merge, without re-running merged work. User decisions Q13-HOST, Q13-LAN and Q13-DB-SCOPE of that package apply: Hermes runs on Windows .22, Windows uses the infrastructure services it needs through Traefik and similar routes, and Windows needs both dev-pg's project database and mng-pg's operations databases. The package names Windows .22 "A" and Linux .13 "B"; this repository names them the other way, so this record uses addresses. Work runs on branch `feat/d-wlan`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Inventory (D-WLAN-T01)

`main` `dcdd1ef6e` declares 93 root services, 39 Docker label routers, 7 file routers and 22 host publications (161 interfaces), the same set as the package's interface table: every interface ID matches in both directions. The package classes the rows as 93 internal peers, 42 LAN HTTPS routes, 20 restricted direct publications and 6 inactive optional routes, and its actions as internal peer (93), existing UI (13), restricted direct kept (9), existing app API (7), k8s guard kept (6), Hermes on Windows acceptance (5), protected operator (5), optional UI (5), UI with scoped API (3), old Hermes loopback (3), DB access required (2), Linux only (2), identity provider (2), gateway listener (2) and one each of static, deny, optional scoped API and UI only. No row asks for a new router or publication: every Windows use the package names is served by an existing route, so none is added (POL-0111-R6). The five Hermes rows and the three old Hermes loopbacks belong to the Hermes move (TSK-0036, HERMES-MOVE-H01) and D-CLIENT and are not repeated here.

###### Differences fixed (D-WLAN-T02, T04)

- Five LAN publications (Loki 3100, Tempo 3200, Alloy 4317 and 4318, mng-valkey 26379) still said "reachable until NET-W02-H02" and pointed to that handoff although it is done and the deny from Windows was observed (NET-W04-H02). They now state the active `HYHOME-LAN-GUARD`, with status `NO_CHANGE`. `check-interface-policy.py` now refuses a `b_access` that waits on a finished handoff.
- Alloy 4322 (k8s OTLP, added 2026-12-02 after the Windows deny check of 2026-11-30) said "reachable on the LAN". The guard plan has dropped it since SPEC-0204 TSK-0029, but no deny from Windows was observed, so it is handed to D-WLAN-H02; RUN-0111 now probes 4322 with the other five ports.
- dev-pg and mng-pg said Windows has no access and mng-pg that "no LAN DB access is required", which contradicts Q13-DB-SCOPE. Both are handed to D-WDB (D-WLAN-H01) with what was observed on Linux .13: only `127.0.0.1` publications (25433, 25432), `ssl` off, `scram-sha-256` for every non-loopback host, no LAN listener, databases `opsflow_dev` and `airflow`, `app_db`, `keycloak`, `mlflow`, `n8n`, `pact_broker`, `sonarqube`, `superset`. The checker accepts D-WDB as a handoff owner.
- POL-0111 stated 84 services, 37 label routers and 21 publications, kept the Hermes webhook A-only and limited handoffs to NET-W02 to W04; it now states the current counts, the Hermes webhook and OTLP on Windows with A admitted only until HERMES-MOVE-H01, the allowed handoff owners, flow FL-23 and the guard exception including 4322.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0038 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0038 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0038 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Windows-side checks (DNS answers, the served chain against the HOME root CA, the route-matched refusals of `b-acceptance.ps1` and the 4322 deny) need the owner on Windows .22 (D-WLAN-H02). Positive work with real credentials stays with each consumer's track (D-CLIENT for Hermes and OpenClaw, D-AGENT for agents, D-N8N for n8n).
- No Windows consumer is confirmed for the optional or raw services (Kafka, Neo4j Bolt, OpenSearch, Registry, Pact Broker, Mailpit, WireMock, Pyroscope, open-notebook API); they stay as they are until one is named.
- No live router, guard or database change was made.
- Owner decisions of 2026-12-05: OpenSearch and open-notebook left HOME (SPEC-0276 TSK-0039). The single-node OpenSearch and its Dashboards are retired, and open-notebook with SurrealDB is the `labs/open-notebook` LAB, so their interface rows left the ledger and neither is a Windows consumer question any more.
- Owner decisions of 2026-12-05: Neo4j stays in the root. Neo4j 5.26 community has a vector index, which makes it usable for RAG and GraphRAG with the running services (Ollama embeddings on .22, n8n and the planned Wiki worker). It has no consumer today and runs on `edge_net` only with no plugins, so a consumer's network, role and Bolt route are designed when one is named. WireMock was first to move to `labs/`; it stays in the root because the k6 quality runner needs it as its only target (SPEC-0276 TSK-0039).

###### Kafka design note (design only)

Kafka is considered for Windows .22 but is not opened. When a consumer and its topics are named (POL-0111-R6), the design is: a dedicated broker listener on 192.168.0.13; TLS with SASL/SCRAM and one SCRAM identity per client; an advertised listener that names that address; a LAN guard rule admitting only 192.168.0.22 to that port; per-topic ACLs for each client; and no catch-all route on 443. Nothing of this is implemented here.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0041 | W40 | observation | Package `WINDOWS_INTERFACE_ACCESS.csv` against the ledger at `dcdd1ef6e` | Python 3 csv and json | Join interface IDs and count classes and actions | 0 | PASS | 161 IDs on both sides, none missing either way; counts as recorded under Inventory | true | - |
| E02 | AC-0041 | W40 | automated | New ledger tests before the checker change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy` | 1 | FAIL | Witnessed RED: D-WDB was refused as a handoff owner and a `b_access` waiting on a finished handoff passed | true | - |
| E03 | AC-0041 | W40 | automated | Branch after the checker change, before the ledger fix | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy` | 1 | FAIL | The new rule found the repository ledger's five stale guard rows (`test_repository_ledger_matches_source`) | true | - |
| E04 | AC-0041 | W40 | automated | Branch with the ledger fixed | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy` | 0 | PASS | 12 tests OK, including the repository ledger | true | E02,E03 |
| E05 | AC-0041 | W40 | automated | Branch head | Python 3.12 (.venv) | `python scripts/validation/check-interface-policy.py`; `python -m unittest tests.validation.test_lan_access` | 0 | PASS | 93 services, 161 interfaces, 7 file routers, 22 host ports, 0 violations; LAN guard and DNS tests OK | true | - |
| E06 | AC-0041 | W40 | observation | Linux .13, 2026-12-05, `dev-pg` and `mng-pg` | docker port, psql read-only (`SHOW`, `pg_hba_file_rules`, `pg_database`), ss | Read the publication, TLS, host rules and databases | 0 | PASS | As recorded under Differences fixed; no value of a secret was read | true | - |
| E07 | AC-0041 | W40 | observation | Linux .13, 2026-12-05, `main` `dcdd1ef6e`, the 36 registered LAN host names | curl with `--resolve` to 192.168.0.13:443 and the system CA, no credentials | Request `/` and record status and TLS verification | 0 | PASS | 36 of 36 verify TLS; 200 (3), 302 or 307 SSO or login redirects (18), 401 (1) and 403 (1) route-matched refusals, 404 on seven API-only hosts with no `/` route and on six optional services that do not run (flower, neo4j, open-notebook, opensearch, opensearch-dashboard, pushgateway). This is Linux-side routing and TLS only; Windows DNS and trust are D-WLAN-H02 | true | - |
| E08 | AC-0041 | W40 | automated | New port-coverage test against `b-acceptance.ps1` before 4322 was added | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy` | 1 | FAIL | Witnessed RED: the guard drops 4322 but the Windows script did not probe it | true | - |
| E09 | AC-0041 | W40 | automated | Branch `feat/d-wlan-h02-script` with 4322 in the port list | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy` | 0 | PASS | 13 tests OK; every port in `lan-port-guard.sh` is probed from Windows | true | E08 |
| E10 | AC-0041 | W40 | observation | Windows .22, 2026-12-05, `main` `e0091c5d7`, run by the owner | PowerShell | `b-acceptance.ps1` | 0 | PASS | Owner-reported 70 PASS and 0 FAIL; the script probes every guard port including 4322 (E09). D-WLAN-H02 is done | true | - |

##### Resolution Links

E04 resolves E02 and E03 with the same suite after the ledger fix. E09 resolves E08 with the same suite after 4322 was added.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0041 | accept | accepted | E01,E04,E05,E06,E07,E09,E10 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- D-WLAN-H02 (owner on Windows .22): done; `b-acceptance.ps1` on `main` `e0091c5d7` reported 70 PASS and 0 FAIL (E10), and the ledger's 4322 row now records the observed deny.
- D-WLAN-H01 (D-WDB): the TLS route, roles and SQL acceptance for dev-pg and mng-pg (DB-A01, DB-A02).
- HERMES-MOVE-H01 and D-CLIENT: the Hermes webhook's A admission, the old Hermes loopbacks (8890, 4320, 11235) and the `CL-HERMES-A` client end with the Hermes cutover.
- 2026-12-05: the owner accepted AC-0041 in this chat ("AC-0041(D-WLAN)과 AC-0042(labs 이동) 수용"); the open items above move with their named owners.

#### Handoff

##### Promotion Receipt

The interface ledger rows and handoffs D-WLAN-H01 and H02, the checker's D-WDB owner and finished-handoff rules with tests, POL-0111 0.4.0 and RUN-0111 0.5.0.

##### Next Owner

D-WDB (`prompts/docker/04_D-WDB.md`) for D-WLAN-H01; D-CLIENT for HERMES-MOVE-H01 and the old Hermes loopbacks.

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
