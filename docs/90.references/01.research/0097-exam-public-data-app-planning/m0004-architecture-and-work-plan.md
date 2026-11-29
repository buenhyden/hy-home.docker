---
title: "Exam App Architecture and Work Plan"
version: 0.1.0
type: reference/research
status: draft
owner: '@buenhyden'
document_scope:
  subject: Exam App Architecture and Work Plan
  layer: reference
updated: '2026-11-29'
layer: references
artifact_id: RES-0097-m0004
parent_ids:
- RES-0097
created: '2026-11-29'
---

# Exam App Architecture and Work Plan

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the research payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Question and Scope

##### Question

D13-T04: which domain model, interfaces, ingestion pipeline, budget and
operations design does the exam app need, how does it use this
repository's shared infrastructure contracts, and which follow-up work items
let another implementer start without guessing?

##### Scope

Read on 2026-11-29: AD-0031, the
[project registration contract](../../../../infra/09-platform-ops/project-registration/README.md)
and its `schema.json` field list, the infra service folders for identity
(`infra/02-auth/keycloak`, `oauth2-proxy`), data (`infra/04-data/dev-db`,
`seaweedfs`, `qdrant`), observability (`infra/06-observability`) and
workflow (`infra/07-workflow/airflow`, `n8n`), and
[RES-0097-m0001](m0001-scope-and-requirements.md) to
[RES-0097-m0003](m0003-daily-learning-flow.md). Out of scope: choosing the
product's language or framework (Project-Template is neutral), creating any
resource, and writing a registration document (the contract forbids it
before a project ID and scope are approved).

#### Sources

##### Primary Sources

- [AD-0031 Home Development Host](../../../02.architecture/01.descriptions/0031-home-development-host.md):
  the product owns API/UI, migrations, adapters, workflows, fixtures, E2E
  and application Compose; infrastructure owns engines, shared ingress and
  identity, observability, backup and bounded resource registration.
- [Project registration contract](../../../../infra/09-platform-ops/project-registration/README.md):
  fields `project_id`, `environment`, `infra_ref`, `template_ref`,
  `project_ref`, `endpoints`, `allowed_networks`, `db`, `valkey`, `s3`,
  `oidc`, `search`, `telemetry`, `backup_restore`, `secret_refs`, `quota`,
  `approval`, `verification`; dev-pg accepts only `development`; S3
  prefixes start with `project_id/`; secrets are names only.
- [Development database policy](../../../05.operations/02.policies/05.databases-and-storage/0100-development-database.md).
- [RES-0097-m0002](m0002-official-source-register.md) for the source and
  data contract.

##### Versions and Dates

| Source ID | Source | Version | Checked At | Finding | Application | Limits |
| --- | --- | --- | --- | --- | --- | --- |
| RES-0097-m0004-S1 | AD-0031 | `main` d83df8fe0 | 2026-11-29 | Product and infrastructure ownership split | Every work item names its owner side | Describes the HOME host only |
| RES-0097-m0004-S2 | project-registration README and schema | `main` d83df8fe0 | 2026-11-29 | Registration fields and boundary rules | Work item D13-W03 | Passing it grants no resource, secret or route |
| RES-0097-m0004-S3 | infra service folders | `main` d83df8fe0 | 2026-11-29 | Keycloak, oauth2-proxy, dev-db, SeaweedFS, Qdrant, Prometheus, Grafana, Loki, Tempo, Alloy, Airflow and n8n exist | Candidate shared services | Folder presence is not capacity, approval or runtime health |
| RES-0097-m0004-S4 | RES-0097-m0002 | this pack | 2026-11-29 | Source register and data contract | Ingestion design | Inherits the m0002 limits |

#### Analysis

##### Findings

###### Domain model

| Area | Entities |
| --- | --- |
| Exam catalogue | `exam`, `exam_rule` (dated subject and question-count rules), `subject`, `exam_subject` (booklet), `series` |
| Content | `question`, `asset`, `duplicate_group`, `answer` (versioned, `provisional`/`final`/`corrected`), `answer_change`, `law_ref` (law ID, MST, enforcement date, article), `explanation` (`official` or `generated`, review state) |
| Sources | `source`, `source_release` (`data_version`, checked-at, licence), `ingestion_run`, `quarantine_item`, `excluded_item` |
| Learner | `user`, `profile` (exam target), `diagnosis`, `study_plan`, `plan_item`, `recommendation` (reason, evidence, answer version, law ref), `attempt`, `review_schedule`, `mock_exam`, `consent`, `notification` |
| Integration | `outbox_event` (regrade, recompute, notify), `audit_log` |

Learner tables are owned per user; every read filters by the signed-in
user. Content tables are read-only to learners and writable only by the
operator role through the publish step.

###### Interfaces

A backend for the frontend (BFF) serves the screens of m0003; the domain
API behind it is the only writer.

| Interface | Purpose | Contract rules |
| --- | --- | --- |
| `GET /today` | F3 plan with reasons | Paged; returns `data_version` |
| `POST /attempts` | F5 answer | Idempotency key per attempt; returns the answer key version used |
| `GET /reviews/due`, `POST /reviews/{id}` | F6 | Due date in the user's time zone |
| `POST /mock-exams`, `PATCH /mock-exams/{id}` | F7 start, resume, submit | The server keeps the remaining time; the timer is adjustable |
| `POST /recommendations/{id}/reject` | F3 rejection with reason | The reason is stored and used in the next plan |
| `GET /progress` | F8 | Own records only |
| `POST /me/export`, `DELETE /me` | S10 | Confirmed; deletion removes learner rows |
| Operator `POST /releases/{id}/publish` | Publish a checked release | Allowed only after the quality plan passes |

Errors use one shape (code, message, retryable flag). Authentication is
OIDC; learner and operator are separate roles; another user's record
returns not-found.

###### Ingestion

1. Adapter per source: SRC-01 file adapter (CSV/JSON and ZIP), SRC-05 law
   API adapter (key by secret reference), and SRC-02, SRC-03 and SRC-06 as
   operator-entered references with links.
2. Stages: raw (unchanged download with checksum) → quarantine (parsed,
   quality plan running) → published (new `data_version`). Raw files stay
   private; only published rows reach learners.
3. Keys and idempotency: source + release version + item key; reprocessing
   the same release changes nothing.
4. Checkpoints and retries: per file and per law call; failures retry with
   backoff and stop after a set count, leaving the release in quarantine.
5. Backfill: law references are fetched once for each exam's date and
   cached by MST; a backfill run resumes from its checkpoint.
6. Change propagation: a published answer change writes an `outbox_event`
   that regrades attempts, recomputes reviews, recommendations and
   statistics, and notifies affected users once.
7. Removal: a source or rights withdrawal unpublishes the affected items in
   a new `data_version`; learner history keeps the item ID and shows that the
   item was withdrawn.

###### Shared infrastructure use (planned, not requested)

| Need | Candidate in this repository | Registration field |
| --- | --- | --- |
| Sign-in | Keycloak OIDC client | `oidc` |
| Relational data | dev-db PostgreSQL (development only) | `db` |
| Cache and queue keys | Valkey with an ACL prefix | `valkey` |
| Raw files and assets | SeaweedFS S3 bucket prefix `<project_id>/` | `s3` |
| Metrics, logs, traces | Alloy into Prometheus, Loki and Tempo with `service.name` | `telemetry` |
| Backups and restore | Owner-named backup and restore | `backup_restore` |
| Search (later) | Qdrant or OpenSearch collection | `search` |

The current dev-pg contract does not cover a production environment; that
needs its own approved contract.

###### Budget and operations

Call, storage and compute budgets are not set: the law API limits were not
read (OPEN-06) and the real file sizes are unknown (m0002). Before the first
publish the product sets a law-call budget, a storage cap for raw and
published releases, and alerts on ingestion failure, quarantine age,
publish failure and outbox backlog. Backup covers learner data and
published releases; raw files can be downloaded again and are kept only for
comparison. Service shutdown exports learner data on request, then deletes
learner rows, buckets and the registration.

###### Follow-up work items

Every output below is a PLANNED_OUTPUT in the future product workspace
unless the owner column names this repository.

| ID | Requirement | Official basis | Current evidence | Where to change (how to find it) | Work | Normal / reject / restore check | Depends on | Owner | Done when |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D13-W01 | EXT-01 | none | Template metadata (m0001 S3) | New repository from Project-Template `main` | Create the product workspace after OPEN-09 | Repository exists from the template / refused without an owner and licence decision / delete the empty repository | OPEN-09 | Product owner | Repository URL and template SHA recorded |
| D13-W02 | EXT-01, EXT-02 | m0002 | This pack | Product `docs/01.requirements/` (template path) | Requirement Package from m0001 to m0003 | Every FR traces to this pack / an FR without a source is rejected / revert the package | D13-W01 | Product owner | Package approved |
| D13-W03 | AD-0031 | none | Registration contract | This repository, `infra/09-platform-ops/project-registration/` (README) | Registration document for the named project | Validator passes / unknown field and secret value refused / remove the document | D13-W01, project ID | Infrastructure owner (this repository) | Approved registration and Task |
| D13-W04 | EXT-02 | SRC-01 | m0002 data contract | Product ingestion module (named in its Spec) | SRC-01 file adapter with raw, quarantine and publish | A release publishes / broken keys, bad booklet mapping and figure errors are quarantined / a rerun is idempotent and a bad release is unpublished | D13-W02, D13-W03, OPEN-01, OPEN-02 | Product owner | Quality plan report for one release |
| D13-W05 | EXT-02 | SRC-02, SRC-05 | m0002 answer and law rules | Product domain and law adapter | Answer versions, regrading outbox, law links by exam date | A final answer grades / a provisional answer never grades a mock exam / regrading after a correction is idempotent | D13-W04, OPEN-06 | Product owner | Scenario S7 passes |
| D13-W06 | EXT-02 | SRC-07 | m0003 F1 to F9, S1 to S10 | Product BFF and UI | Daily flow, review ladder, mock exam, progress | F1 to F9 journey / S2 to S5 refusals and errors / S6 resume and S10 export and deletion | D13-W05, OPEN-04, OPEN-07 | Product owner | End-to-end journey and WCAG 2.2 AA checks pass |
| D13-W07 | EXT-02 | none | Budget section above | Product operations docs and alert rules | Budgets, alerts, backup and restore, shutdown | Alerts fire on an injected failure / over-budget calls stop / learner data restores into an isolated target | D13-W03, D13-W04 | Product owner with the infrastructure owner | Restore evidence recorded |
| D13-W08 | EXT-02 | none | m0002 generated-content rule | Product content review flow | Optional generated explanations with labels and review | A reviewed item shows the label / an unreviewed item is never published / a reviewed item can be withdrawn | D13-W06 | Product owner | Review log for the first batch |

##### Alternatives

- Running ingestion in this repository's Airflow or n8n: possible later, but
  AD-0031 gives adapters and workflows to the product; the MVP keeps them in
  the product and may register a workflow later through its own Task.
- One service without a BFF: simpler, and acceptable while the product has
  one client; the BFF is kept as a code boundary, not as a separate
  deployment.

#### Application and Limits

##### Design Implications

- The product's first Spec takes D13-W04 to D13-W06 as its work units and
  the m0003 scenarios as its acceptance.
- D13-W03 is the only item in this repository; it starts only after a
  named project and scope are approved.

##### Unverified Conditions

- Capacity, quotas and runtime health of the shared services were not
  checked; none was requested.
- No production environment contract exists for external projects.
- Budgets are not set (OPEN-06 and unknown file sizes).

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
