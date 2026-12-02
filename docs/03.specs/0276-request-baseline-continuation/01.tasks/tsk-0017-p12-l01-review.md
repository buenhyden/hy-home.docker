---
title: "P12-L01 Retirement Re-review Task"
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
artifact_id: "SPEC-0276-TSK-0017"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# P12-L01 Retirement Re-review Task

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

Own AC-0018 and W17 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/hy-home.docker/P12-L01.md` of the LLM Wiki prompt package 6.5.0 through merge. The package audited `main` `b5b828dc7`; this re-review runs on `main` `7eec07d1e` on branch `docs/p12-l01-v65-review` under brief p12-l01-v65. The earlier P12-L01 record is SPEC-0274 TSK-0009 (completed), which this Task re-judges without editing. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Retirement Re-review

Fields of the package's `P12-L01-retirement-disposition` map to the columns below and to the evidence rows. No path was deleted or restored, so no restore source was needed (RS-GIT-RESTORE).

| Asset | Class and basis | Current consumers (2026-12-02) | Retention, replacement and window | Disposition | Owner and rollback |
| --- | --- | --- | --- | --- | --- |
| `WEBHOOK_URL` on the n8n main | Deprecated in the installed 2.49.7 (SPEC-0274 TSK-0009 E01, E02) | Compose sets `N8N_WEBHOOK_URL` only (E01) | Replaced on 2026-12-01 | REUSE_ACCEPTED | P12-T03; rollback is the earlier revert in TSK-0009 |
| `N8N_RUNNERS_MODE=internal` in the ingress E2E harness | Deprecated from n8n 3.0 (RS-N8N-RUNNER); not deprecated in the installed 2.49.7 | Only `e2e-ingress.sh`; the live main and worker use external runners at 2.49.7 (E01, E02) | Kept until a 3.x upgrade | NO_CHANGE | P12-T03 at the 3.x upgrade |
| `N8N_RUNNERS_ENABLED` | Deprecated from 2.0 | Not set anywhere (E01) | - | NO_CHANGE (absent) | - |
| Runner data volumes `n8n-task-runner-data`, `n8n-task-runner-worker-data` | Retired 2026-12-01 after the owner-approved recreate (TSK-0009 E16, E17) | No Compose, backup set or host volume names them; the n8n README keeps a dated retirement note (E01, E02) | Removed | REUSE_ACCEPTED; not repeated | - |
| Nginx leaf gateway and `nginx` profile | Retired by the owner on 2026-11-10 | None in `infra/`; Traefik is the only gateway | - | NO_CHANGE; not restored | - |
| `COMPOSE_FILE` overlays | Retired by POL-0078 R54 to R61 | `.env.example` sets the root file only | - | NO_CHANGE; not restored | - |
| `opsflow_notifier_db_net`, `opsflow_capture_net` | Current | `n8n-worker` declared and live on both, with no `dev_data_net` or `mail_net` (E01, E02) | Kept; the Wiki endpoint is a placeholder and adds no network | RETAIN | - |
| `opsflow_dev` and the shared agent memory | Current | Opsflow roles; the memory ledger; purpose guards refuse foreign stores | Not reassigned to the Wiki | NO_CHANGE | - |
| `blog-data-handoff` contract | Retired 2026-12-01 | None; the three kept schemas are consumer-manifest, source-artifact and job-outbox-handoff, and blog-data's `wiki-proposal/1` is consumed through WIKI-01-H04 | - | REUSE_ACCEPTED; not recreated | - |
| Older local n8n and runner images (2.43.6, 2.46.6, 2.48.7, the p05 fixtures and the SEC01 build) | Superseded on the host by 2.49.7 | Named by the security-updates ledgers and lookups and by opt-in native tests (E03) | Kept while those records and tests name them | RETAIN | Host image pruning is a separate owner-approved operation |
| Local `n8n-sandbox-service-runner-firecracker` image | Unused locally | No repository reference (E03); a string search alone does not prove no host consumer | - | UNKNOWN; not removed | Owner, with a host-level consumer check before any prune |

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-L01-01, -08 | PASS | Each row names its consumers, retention, replacement or rollback and evidence |
| AC-P12-L01-02, -09 | PASS | No retired item is restored; no namespace is reassigned; no failing test is deleted |
| AC-P12-L01-03, -04 | PASS | The firecracker image stays UNKNOWN instead of no-consumer on a string search |
| AC-P12-L01-05 | NOT_APPLICABLE | No deletion was planned, so no restore check was needed |
| AC-P12-L01-06 | NOT_APPLICABLE | No new retirement met its conditions in this run |
| AC-P12-L01-07 | PASS | The internal runner mode stays at 2.49.7, where it is not deprecated |
| AC-P12-L01-10 | PASS | The worker keeps its two dedicated networks and gains no `dev_data_net` or `mail_net` |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0017 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0017 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0017 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The locked R2 copies, the Qdrant generations, the memory stores and live service data are not temporary prompt material and stay with their owners. The next consumer is P12-T03.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0018 | W17 | observation | `main` 7eec07d1e | git grep, PyYAML | Repository search for the runner settings, volume names and the worker networks | 0 | PASS | `N8N_WEBHOOK_URL` only; internal mode only in `e2e-ingress.sh`; `N8N_RUNNERS_ENABLED` absent; the volume names only in the dated README note; the worker declares the two dedicated networks and neither `dev_data_net` nor `mail_net` | true | - |
| E02 | AC-0018 | W17 | observation | This host, 2026-12-02 | Docker | `docker inspect n8n-worker`; `docker volume ls`; `docker ps` | 0 | PASS | Live worker on the same seven networks; no runner data volume; n8n 2.49.7 and runners 2.49.7 running | true | - |
| E03 | AC-0018 | W17 | observation | `main` 7eec07d1e and the host image list | git grep, Docker | Repository search for each older local image tag | 0 | PASS | Older images named by security-updates records or opt-in tests; the firecracker image has no repository reference | true | - |
| E04 | AC-0018 | W17 | automated | `main` 7eec07d1e | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_p03_runner_isolation` | 0 | PASS | 11 tests OK, 1 opt-in skipped | true | - |
| E05 | AC-0018 | W17 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation; links and lifecycle also checked | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0018 | accept | accepted | E01,E02,E03,E04,E05 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-03, within the evidence above; the items this record leaves NOT_RUN, blocked or with another owner stay open with those owners. Owner acceptance. A host image prune, if wanted, is a separate owner-approved operation with its own consumer check.

#### Handoff

##### Promotion Receipt

None: no durable rule changed.

##### Next Owner

@buenhyden. The next package input is P12-T03; it is not executed automatically.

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
