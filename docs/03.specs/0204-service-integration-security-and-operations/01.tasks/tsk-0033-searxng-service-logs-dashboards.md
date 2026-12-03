---
title: "SearXNG and Service Logs Dashboards Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-03"
layer: "specs"
artifact_id: "SPEC-0204-TSK-0033"
parent_ids:
- "SPEC-0204-PLAN-0001"
created: "2026-12-03"
---

# SearXNG and Service Logs Dashboards Task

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

Own criterion 34 and W94 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to add the Grafana dashboards the Docker services need, including metric exposure, and then to continue with this part ("PR C": SearXNG and a logs dashboard for services without metrics). Work runs on branch `feat/searxng-service-logs-dashboards` from `main`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- No upstream dashboard matches the SearXNG OpenMetrics names, so `Applications/searxng` is local. On the live series, reliability is a 0 to 100 percentage although typed as a counter, the request count is a running total read with `increase`, and response time and result count are per-engine averages.
- `Infrastructure/service-logs` is local: Loki `compose_project="hy-home-infra"` by `service_name`, with log volume, error-like lines (`error`, `fatal`, `panic`, `exception`, `traceback`), top-15 bars and a searchable log view. The Grafana README lists it under `loki` and every service without a scrape job.
- A first Loki label listing missed many running services because the label API defaults to the last hours; over seven days every running service has a stream. neo4j, surrealdb, open_notebook, wiremock, pact-broker and opensearch-dashboards have none because they are not running.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0204-TSK-0033 | draft | ready | #inputs-and-authority |
| SPEC-0204-TSK-0033 | ready | in-progress | #work-performed |
| SPEC-0204-TSK-0033 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Both dashboards sit in existing provider folders, so Grafana loads them after merge without a restart.
- Metric exposure for pushgateway, n8n-worker, kafbat-ui and mailpit is a separate change that recreates those services.

#### Verification Evidence

##### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | 34 | W94 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_compose_baseline_gates.ObservabilityDashboardContractTests | Branch | PASS | 5 tests OK | required | - |
| E02 | 34 | W94 | method=observation; tool=Prometheus API, Loki API; command=each panel query over the last 6 hours with all variables | Live HOME, 2026-12-03 | PASS | All 12 SearXNG and 5 service-logs queries return data (for example 19 engines with reliability, 34 services with log lines) | required | - |
| E03 | 34 | W94 | method=observation; tool=Grafana; command=after merge, open both dashboards | Live HOME | NOT_RUN | Waits for the merge | required | - |
| E04 | 34 | W94 | method=observation; tool=Grafana; command=after merge, open both dashboards | Live HOME, `main` after #1439, 2026-12-03 | PASS | Grafana loaded both files without a restart and logged no provisioning error; the owner saw data in Applications > SearXNG and Infrastructure > Service Logs | required | E03 |

##### Resolution Links

E04 resolves E03 with the same check.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 34 | accepted | E01,E02,E03,E04 | Accepted by the owner | @buenhyden |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-03 ("accept criterion 34"). None remain.

#### Handoff

##### Promotion Receipt

The Grafana README.

##### Next Owner

@buenhyden.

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
