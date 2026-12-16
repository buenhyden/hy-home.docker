---
title: "Service Metrics Exposure Task"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0204-TSK-0034"
parent_ids:
- "SPEC-0204-PLAN-0001"
created: "2026-12-03"
---

# Service Metrics Exposure Task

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

Own criterion 35 and W95 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to add the Grafana dashboards the Docker services need including metric exposure, and then answered "PR D 진행" to the proposal to enable metrics on n8n-worker, kafbat-ui and mailpit, add scrape jobs and dashboards, skip pushgateway, and recreate those three services after merge. Work runs on branch `feat/service-metrics-exposure` from `main`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Each listener has no authentication of its own, so it follows SPEC-0267: a new internal, isolated network per service (10.250.51.0/24, .52 and .53, the next unused subnets above `searxng_ingress_net`), the service on fixed `.2` with a `-metrics` alias, the listener bound to that address, and Prometheus as the only other member.
- Kafbat UI: `MANAGEMENT_SERVER_PORT=8081`, `MANAGEMENT_SERVER_ADDRESS=10.250.51.2`; the healthcheck uses that address. Kafbat's auth whitelist always permits `/actuator/health/**` and `/actuator/prometheus`. Before this change the public route served `/actuator/prometheus` without login on the main port.
- Mailpit: `MP_ENABLE_PROMETHEUS=10.250.52.2:9090`, a listener apart from the UI port. Its metric names were read from Mailpit v1.34.0 `internal/prometheus/metrics.go`.
- n8n worker: `N8N_METRICS`, `QUEUE_HEALTH_CHECK_ACTIVE` and `N8N_WORKER_SERVER_ADDRESS=10.250.53.2` (the setting exists in the image's `@n8n/config` though the documentation does not list it). Before this change nothing listened on the worker's 5678.
- Prometheus gains the three networks and the `n8n-worker`, `kafbat-ui` (`/actuator/prometheus`, static `application="kafbat-ui"`) and `mailpit` jobs; `TARGET_ALIASES` maps the aliases for the expected-target rules.
- Dashboards: `Infrastructure/kafbat-ui-jvm` from grafana.com 4701 revision 10, JVM (Micrometer), whose metric names all appear in Kafbat's actuator output; `Applications/mailpit` and `Applications/n8n-worker` are local.
- The interface policy peers, the service inventory (re-rendered), the network architecture table, the service READMEs and the SEC01 ledger follow.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0204-TSK-0034 | draft | ready | #inputs-and-authority |
| SPEC-0204-TSK-0034 | ready | in-progress | #work-performed |
| SPEC-0204-TSK-0034 | in-progress | completed | #owner-decision-2026-12-16 |

###### Owner decision 2026-12-16

Source: user

On 2026-12-16 (about 09:45 KST) the owner, @buenhyden, answered the P17 decisions with "D1 A, D2 A, D3 A, D4 as recommended, D5 as recommended, D6 accept"; D4 leaves criterion 35 to be closed with the owner's T2 output. Around 09:40 KST the owner signed in to Grafana and reported that the `Infrastructure/kafbat-ui-jvm`, `Applications/mailpit` and `Applications/n8n-worker` dashboards show data. Every container of E04's check started after the merge it waited for (PR #1441, `7b96bbb0a`, 2026-12-03 04:21:29Z), and Prometheus scraped the three targets up at 00:51Z, so E09 completes E04's check and resolves it; the owner's D4 decision accepts criterion 35.

##### Blockers and Decisions

- Pushgateway keeps no job: nothing pushes to it.
- Live apply recreates `kafbat-ui`, `mailpit` and `n8n-worker`; Prometheus must also be recreated to join the three networks, which the owner approves separately.
- The Compose changes were made before the listener tests, so only the alias and scrape-target assertions were witnessed RED (E01); the binding assertions passed when first run.

#### Verification Evidence

##### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | 35 | W95 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_p02_service_contracts | Branch with the new listener rows, before the scrape jobs and aliases | FAIL | Witnessed RED: 7 failures, the consumers did not name the `-metrics` aliases and `TARGET_ALIASES` did not match | required | - |
| E02 | 35 | W95 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_p02_service_contracts | Branch after the change | PASS | 45 tests OK, with `tests.lib.ops.test_compose_observation` 55 OK; `test_compose_baseline_gates` passes including the scrape network and dashboard contract tests; `promtool check config` passes | required | E01 |
| E03 | 35 | W95 | method=automated; tool=repository checks; command=validate-docker-compose.sh; check-interface-policy.py; check-operations-catalog.py; ledger_rebind | Branch | PASS | Compose valid; interface policy 0 violations; operations catalog PASS; ledger re-bound | required | - |
| E04 | 35 | W95 | method=observation; tool=docker compose, Prometheus, Grafana; command=after merge: recreate the three services and Prometheus, read the targets and open the dashboards | Live HOME | NOT_RUN | Waits for the merge and the recreate | required | - |
| E05 | 35 | W95 | method=observation; tool=docker compose, wget in each container; command=up -d --no-deps --force-recreate kafbat-ui, mailpit, n8n-worker from `main` `7b96bbb0a`; GET each bound listener and the old paths | Live HOME, 2026-12-03 | PASS | All three healthy; `10.250.51.2:8081/actuator/prometheus`, `10.250.52.2:9090/metrics` and `10.250.53.2:5678/metrics` and `/healthz` answer; `/actuator/prometheus` on Kafbat's 8080 and `/metrics` on Mailpit's UI port return 404. The worker server came up after the broker healthcheck passed, so the first probe was refused | required | - |
| E06 | 35 | W95 | method=observation; tool=docker compose, Prometheus API; command=up -d --no-deps --force-recreate prometheus; read targets and alerts | Live HOME, 2026-12-03 04:27 UTC; plain recreate without the compose-start overlay | FAIL | The three new targets were up, but the plain recreate replaced the plan-rendered config (overlay `2b24dde2…`, 2026-11-27): targets lost `expected_state` and `ObservationSamplesStale` fired for about 20 jobs | required | - |
| E07 | 35 | W95 | method=observation; tool=docker compose, Prometheus API; command=up -d --no-deps --force-recreate prometheus; read targets and alerts | Live HOME, 2026-12-03 04:32 to 04:37 UTC; recreate with `-f` the previous overlay (owner's choice), read 4 minutes after start | PASS | Restored: 33 of 33 targets carry `expected_state`, no alert active, only the intentionally off `flower` down. The previous rendered config has no `kafbat-ui`, `mailpit` or `n8n-worker` job, so they are not scraped until the next HOME start through `compose-start.py` (plan and `up --plan`), which also re-runs the one-shot jobs | required | E06 |
| E08 | 35 | W95 | method=observation; tool=Prometheus HTTP API v3.16.0, docker inspect; command=GET /api/v1/targets?state=active and /api/v1/alerts; container StartedAt | Live HOME, 2026-12-16 08:12 KST (23:12 UTC); read only, nothing recreated | PASS | `kafbat-ui` (`kafbat-ui-metrics:8081/actuator/prometheus`), `mailpit` (`mailpit-metrics:9090/metrics`) and `n8n-worker` (`n8n-worker-metrics:5678/metrics`) health up with no lastError and `up` 1, carrying `expected_state`; no alert on these jobs. Started: prometheus and kafbat-ui 2026-12-10, mailpit 2026-12-07, n8n-worker 2026-12-15. Grafana `/api/health` answers 13.4.0, but `/api/search` returns 401 without credentials, so no dashboard was opened | optional | - |
| E09 | 35 | W95 | method=observation; tool=docker compose, Prometheus, Grafana; command=after merge: recreate the three services and Prometheus, read the targets and open the dashboards | Live HOME, 2026-12-16; read only, nothing recreated by this Task; merge `7b96bbb0a` (PR #1441) at 2026-12-03 04:21:29Z | PASS | `docker inspect` StartedAt (restart count 0 each): prometheus 2026-12-10T00:50:26Z, kafbat-ui 2026-12-10T00:54:03Z, mailpit 2026-12-07T23:36:28Z, n8n-worker 2026-12-16T00:31:40Z, all after the merge. Prometheus 3.16.0 `/api/v1/targets?state=active` at 00:52Z: `kafbat-ui` (`kafbat-ui-metrics:8081/actuator/prometheus`), `mailpit` (`mailpit-metrics:9090/metrics`) and `n8n-worker` (`n8n-worker-metrics:5678/metrics`) up, empty lastError, last scrape 00:51Z. Grafana, owner signed in about 09:40 KST (00:40Z): `Infrastructure/kafbat-ui-jvm`, `Applications/mailpit` and `Applications/n8n-worker` "3 dashboards show data" | required | E04 |

##### Resolution Links

E02 resolves E01 and E07 resolves E06 with the same check. E08 is an optional supporting read and resolves nothing; E04 stayed open because the dashboards were not opened. E09 resolves E04 with the same check on 2026-12-16: the services and Prometheus run from containers started after the merge, the targets are up and the owner opened the three dashboards.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 35 | accepted | E02,E03,E05,E07,E08,E09 | Accepted by the owner on 2026-12-16 (D4) after E09 resolved E04 (#owner-decision-2026-12-16) | @buenhyden |

##### Remaining Conditions

The scrape jobs are rendered and up (E08). E04 still needs the Grafana dashboard readback, then owner acceptance.

2026-12-16: none remain. E09 resolves E04 and the owner accepted criterion 35 (#owner-decision-2026-12-16).

#### Handoff

##### Promotion Receipt

The Grafana, Kafka, Mailpit, n8n and Prometheus READMEs and the network architecture description.

##### Next Owner

None since 2026-12-16: criterion 35 is accepted and this Task is completed.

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
