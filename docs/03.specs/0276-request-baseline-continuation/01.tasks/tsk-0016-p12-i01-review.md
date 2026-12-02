---
title: "P12-I01 Feature Re-review Task"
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
artifact_id: "SPEC-0276-TSK-0016"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# P12-I01 Feature Re-review Task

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

Own AC-0017 and W16 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/hy-home.docker/P12-I01.md` of the LLM Wiki prompt package 6.5.0 through merge. The package audited `main` `b5b828dc7`; this re-review runs on `main` `a5449d977` on branch `docs/p12-i01-v65-review` under brief p12-i01-v65. The earlier P12-I01 record is SPEC-0274 TSK-0008 (completed), which this Task re-judges without editing. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Accepted Feature Re-review

Fields of the package's `P12-I01-accepted-feature-review` map to the columns below and to the evidence rows; no same-data baseline exists for any candidate improvement, so `baseline_value` and `candidate_value` stay empty and no gain is claimed. Rollback is reverting this Task's delivery commit; no product file was written.

| Feature | Source acceptance | Current evidence (2026-12-02) | Change since SPEC-0274 TSK-0008 | Disposition | Owner and resume condition |
| --- | --- | --- | --- | --- | --- |
| Consumer contract and checker | SPEC-0274 AC-0001 to AC-0005; AC-0039 (source registry, LOCAL-D03) | Contract 0 violations; private readiness `READY` with the supplied listing (E01, E02) | The four-source limit is fixed by the versioned registry; workspace-store and foreign-database allocations are now refused; the private source was rebound on 2026-12-02 | REUSE_ACCEPTED | Registry binding stays PLANNED_OUTPUT with the Wiki owner (P12-T02); no change here |
| dev-pg manifest and Qdrant provisioner | AC-0006 to AC-0011; AC-0039 (LOCAL-D05 to D07) | Wiki suites pass (E01) | Payload index types, the alias switch and the fresh-restore switch were fixed; the alias lock is single-host | REUSE_ACCEPTED | Cross-host lease and fencing are not provided and stay with the Wiki owner; live allocation waits for the Wiki app |
| n8n wiki-dispatch and runner | AC-0012 to AC-0016; AC-0040 (LOCAL-D02) | Isolated API-stub and runner runs passed (SPEC-0276 TSK-0013 E04) | Retry-After and HTTP-date fixed; a runner of another release is accepted by n8n at run time, and the static same-release pin holds that rule | REUSE_ACCEPTED; the release finding NO_CHANGE | P12-T03; sender intent across runs and the Wiki job API wait for the app |
| Access contract and OpenBao policies | AC-0017 to AC-0021; AC-0041 (LOCAL-D01, D04) | Wiki suites pass (E01) | Out-of-namespace path and reversed span refused | REUSE_ACCEPTED | P12-T04; credentials are issued only after the Wiki app |
| Wiki operations, alerts and restore drill | AC-0022 to AC-0026; AC-0042 | Wiki suites pass (E01) | None | REUSE_ACCEPTED | Product restore and RPO/RTO stay with AC-0034 |
| HOME daily backup | RUN-0021 | Last run `success` 2026-12-01 18:51 UTC, next run set (E03) | None | NO_CHANGE | A green run protects the listed state paths only: no memory export and no Wiki data, which does not exist yet; the 30 locked R2 copies are removed after 2026-12-10 under RUN-0021 section 8.5.1 |
| Docker agent memory and its ledger | ENVIRONMENT-CONSTRAINTS R97 (1 GiB ledger); C04 purpose guards | 22 revisions, 11,408 body bytes; purpose guards refuse foreign stores (E03; SPEC-0276 TSK-0015 E01) | None | NO_CHANGE | Kept apart from the Template limits and from any Wiki store |
| Folder guide delivery through Codex `exec` | SPEC-0264 criteria 1 to 10 (package removed) | A native Codex 0.172.0 run on 2026-12-02 reached the shared dispatcher and its edit gate (SPEC-0212 TSK-0106 E31) | Not reproduced | REUSE_ACCEPTED | None |
| Attester queue fairness | SPEC-0212 TSK-0050 criterion 101 not-required, handed to the blog-data provider | `attester.py` unchanged since 2026-11-03 (E04) | Not newly reproduced | NO_CHANGE | blog-data provider |
| Template shared SQLite memory | Project-Template | Outside this repository | - | NOT_VERIFIED | P11 owner in Project-Template |

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-I01-01, -04 | PASS | Valid acceptances are reused; nothing is re-implemented |
| AC-P12-I01-02, -06 | PASS | No same-baseline measurement; no improvement adopted or claimed |
| AC-P12-I01-03 | PASS | No new gap needs an implementation here; the runner-release finding is held by the existing static pin |
| AC-P12-I01-05 | NOT_RUN | No Wiki data exists to back up or restore |
| AC-P12-I01-07 | PASS | The backup row states what a green run does not protect |
| AC-P12-I01-08 | PASS | No external source drove a re-implementation; earlier passes are not copied as new acceptance |
| AC-P12-I01-09 | PASS | The Docker 1 GiB ledger and the Template limits stay separate; no memory store is reassigned to Wiki data |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0016 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0016 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0016 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Remaining, unchanged: the real Wiki integration (SPEC-0274 AC-0032 to AC-0034), the registry binding, live allocation, cross-host fencing, sender intent across runs, and the R2 removal after 2026-12-10. The next consumer is P12-L01.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0017 | W16 | automated | `main` a5449d977 | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract tests.validation.test_wiki_access tests.validation.test_wiki_dispatch tests.validation.test_wiki_operations tests.validation.test_wiki_shared_resources` | 0 | PASS | 68 tests OK, 10 opt-in isolated cases skipped (NOT_RUN here; their 2026-12-02 runs are SPEC-0276 TSK-0013 E04) | true | - |
| E02 | AC-0017 | W16 | observation | The untracked private input | `check-wiki-consumer.py --private-readiness --listing` | `python scripts/validation/check-wiki-consumer.py --private-readiness` | 0 | PASS | `READY` | true | - |
| E03 | AC-0017 | W16 | observation | This host, 2026-12-02 | systemd 255; Python 3.12 | `systemctl show hyhome-backup.service`; `python scripts/operations/agent_memory.py usage` | 0 | PASS | Backup `success` at 2026-12-01 18:51 UTC with the next run set; memory 22 revisions and 11,408 body bytes | true | - |
| E04 | AC-0017 | W16 | observation | `main` a5449d977 | git | `git log -1 -- infra/07-workflow/n8n/workloads/hermes-blog-ingestion/publisher/attester.py` | 0 | PASS | Last change `4b1cd14cc` on 2026-11-03 | true | - |
| E05 | AC-0017 | W16 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation; links and lifecycle also checked | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0017 | accept | accepted | E01,E02,E03,E04,E05 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-03, within the evidence above; the items this record leaves NOT_RUN, blocked or with another owner stay open with those owners. Owner acceptance. The product conditions above stay with their owners and are not settled by this re-review.

#### Handoff

##### Promotion Receipt

None: no durable rule changed.

##### Next Owner

@buenhyden. The next package input is P12-L01; it is not executed automatically.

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
