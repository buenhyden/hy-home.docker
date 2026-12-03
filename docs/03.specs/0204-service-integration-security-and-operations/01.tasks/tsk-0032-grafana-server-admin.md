---
title: "Grafana Server Admin Mapping Task"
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
artifact_id: "SPEC-0204-TSK-0032"
parent_ids:
- "SPEC-0204-PLAN-0001"
created: "2026-12-03"
---

# Grafana Server Admin Mapping Task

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

Own criterion 33 and W93 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user reported, in this chat, that Connections > Add new connection > Update all for seven plugins (CloudWatch, Elasticsearch, Google Cloud Monitoring, InfluxDB, Prometheus, Tempo, Zipkin) fails with "Permissions needed: plugins:install", and asked to fix it and update. The user also asked to review Administration > General > Provisioning. Asked to choose, the owner picked "/admins → Server Admin" and "analysis only" for Provisioning. Work runs on branch `fix/grafana-server-admin` from `main`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Grafana's log shows `Access denied ... permissions="action:plugins:install"` for the SSO user (id 2). A read-only copy of `grafana.db` shows that user as organization Admin with `is_admin=0`; only the local `grafana_admin` is Server Admin.
- Cause: Grafana generic OAuth syncs Server Admin only when `allow_assign_grafana_admin` is true and `role_attribute_path` returns `GrafanaAdmin`. The Compose key `GF_AUTH_GENERIC_OAUTH_GRAFANA_ADMIN_ATTRIBUTE_PATH` is not a Grafana setting, so it had no effect (POL-0041 already noted it as unsupported).
- Change: `/admins` now returns `GrafanaAdmin`; the unsupported key is removed; POL-0041 R13 and its authentication text say so.
- Provisioning review: the live 13.3.2 instance serves `provisioning.grafana.app/v0alpha1` (401 without a session) and opened its repositories resource. Git Sync handles dashboards and folders only, cannot take over a UID an unmanaged dashboard already holds, needs a repository write token stored in Grafana, and its UI saves skip this repository's dashboard contract tests. POL-0041 R40 keeps repository dashboards on the file provider and names when to review again. No GitHub repository was created.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0204-TSK-0032 | draft | ready | #inputs-and-authority |
| SPEC-0204-TSK-0032 | ready | in-progress | #work-performed |
| SPEC-0204-TSK-0032 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Grafana applies the role at the next SSO login, so after the `grafana` recreate the owner signs out and in, and then runs Update all.
- Plugin versions installed from the catalog live in the `grafana-data` volume, not in the image; `GF_PLUGINS_PREINSTALL_AUTO_UPDATE` stays false.

#### Verification Evidence

##### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | 33 | W93 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_p02_service_contracts | Branch with the new assertion, before the change | FAIL | Witnessed RED: `/admins` returned `Admin` and the unsupported key was present | required | - |
| E02 | 33 | W93 | method=automated; tool=Python3 venv; command=python -m unittest tests.validation.test_p02_service_contracts | Branch after the change | PASS | 45 tests OK; `validate-docker-compose.sh` exit 0; the SEC01 ledger rebound and its version contract tests pass | required | E01 |
| E03 | 33 | W93 | method=observation; tool=docker compose, Grafana; command=after merge: recreate grafana, owner signs in again, read is_admin and run Update all | Live HOME | NOT_RUN | Waits for the merge, the recreate and the owner's login | required | - |
| E04 | 33 | W93 | method=observation; tool=docker compose, Grafana; command=after merge: recreate grafana, owner signs in again, read is_admin and run Update all | Live HOME, `main` `1645df092`, 2026-12-03 | PASS | After the owner signed in again, a read-only copy of `grafana.db` shows the SSO user with `is_admin=1`; the owner ran Update all; the seven plugins now report cloudwatch 12.11.5, elasticsearch 12.9.7, stackdriver 12.6.7, influxdb 13.2.0, prometheus 13.3.1, tempo 13.5.1, zipkin 12.4.13. "Could not find plugin definition" errors appeared only during the swap (02:30:49 to 02:30:51 UTC) and not after; `quotas.grafana.app` answers 501 to the admin UI, an unimplemented API that does not affect queries | required | E03 |

##### Resolution Links

E02 resolves E01 and E04 resolves E03 with the same check.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 33 | accepted | E01,E02,E03,E04 | Accepted by the owner | @buenhyden |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-03 ("accept criteria 32 and 33"). None remain.

#### Handoff

##### Promotion Receipt

POL-0041.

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
