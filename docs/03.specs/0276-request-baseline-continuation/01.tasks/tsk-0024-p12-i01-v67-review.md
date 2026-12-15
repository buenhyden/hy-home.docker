---
title: "P12-I01 v6.7 Feature Re-review Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0024"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-03"
---

# P12-I01 v6.7 Feature Re-review Task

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

Own AC-0025 and W24 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to run a P13-I01 prompt of the LLM Wiki prompt package 6.7.0 in this workspace through merge. That prompt is for `hy-home.k8s`, and the owner chose in chat to run `prompts/hy-home.docker/P12-I01.md` instead. The package audited `main` `adb92faa3`; this re-review runs on `main` `16638b83d` on branch `docs/p12-i01-v67-review` under brief p12-i01-v67. The earlier records are SPEC-0274 TSK-0008 and this package's TSK-0016 (both completed), which this Task re-judges without editing. Direct user authorization is the authority; this record is not.

The installed brainstorming skill (superpowers 7.0.2) was read. Only one approach fits: the prompt makes the evaluation mandatory and an improvement conditional on a reproduced gap or a same-baseline measurement, and no gap was reproduced. So the design is a disposition table over the TSK-0016 rows, plus the consumer changes made since then. The owner asked that work not stop for approval, so the design is recorded here rather than in a separate document.

#### Execution Log

##### Work Performed

###### Accepted Feature Re-review

Fields of the package's `P12-I01-accepted-feature-review` map to the columns below and to the evidence rows. No candidate improvement has a same-data baseline, so `baseline_value` and `candidate_value` stay empty and no gain is claimed. `exact_write_set` is this Task, the Spec and the Plan. Rollback is reverting its delivery commit, and no product file was written. Changes since TSK-0016 (`a5449d977`) were found with `git log a5449d977..origin/main` on the Wiki, n8n, Qdrant, hook, attester, memory and Kafka paths (E05).

| Feature | Source acceptance | Current evidence (2026-12-03) | Change since TSK-0016 | Disposition | Owner and resume condition |
| --- | --- | --- | --- | --- | --- |
| Consumer contract and checker | SPEC-0274 AC-0001 to AC-0005, AC-0039; TSK-0016 | Contract 0 violations, 4 sources; private readiness `READY` against the supplied local listing (E01, E02) | None | REUSE_ACCEPTED | The registry binding stays PLANNED_OUTPUT with the Wiki owner (P12-T02) |
| dev-pg manifest, Qdrant provisioner and alias fence | AC-0006 to AC-0011, AC-0039; AC-0020 (TSK-0019) | Wiki suites pass (E01) | TSK-0008's LOCAL-D06 is now closed by TSK-0019: the switch takes a monotonic lease token and refuses a missing fence ledger before writing (`62ca191b4`, `f1f7b99b5`). The lock is held on the one host with the management key | REUSE_ACCEPTED | The Wiki owner's lease issuing, expiry and fence floor, and live allocation, wait for the Wiki app |
| n8n wiki-dispatch, intent store and runner | AC-0012 to AC-0016, AC-0040; AC-0021 (TSK-0020) | Wiki suites pass; `wiki dispatch: active=False violations=0` (E01) | Sender intent is stored before the first send and reconciled from `sending` (`661f82417`, `beecd2005`). `n8n-worker` gained a separate metrics network for Prometheus only (`d45e01c89`); the dispatch workflow, its binding and the runner are unchanged | REUSE_ACCEPTED; the metrics network NO_CHANGE | P12-T03. Creating, binding and activating the live Data Table waits for the Wiki job API |
| Access contract and OpenBao policies | AC-0017 to AC-0021, AC-0041 | `wiki access: violations=0` (E01) | None | REUSE_ACCEPTED | P12-T04; credentials are issued only after the Wiki app |
| Wiki operations, alerts and restore binding | AC-0022 to AC-0026, AC-0042; AC-0022 (TSK-0021) | Wiki suites pass (E01) | The intent store and fence ledger now have a backup class and a restore order (`234cdd857`) | REUSE_ACCEPTED | A real restore of issued resources, and RPO and RTO, stay with SPEC-0274 AC-0034 |
| Grafana dashboards and server-admin mapping | SPEC-0204 criteria 32 and 33, accepted (TSK-0031, TSK-0032) | Package final-drift review FD-D01 to FD-D04 | New since TSK-0016; reused only in their own scope | REUSE_ACCEPTED (Grafana only) | They do not accept the Wiki's own OTLP receiver, its three signals, or any Wiki role. Those stay with P12-T04 and the Wiki owner |
| Kafka for Wiki events | None; package D09 decides non-adoption (`eventing.kafka.enabled=false`) | Kafka Compose changed only for Kafbat UI metrics (`d45e01c89`); no Wiki topic, group or credential exists | New package decision | NOT_SELECTED | P12-T02 owns R114 if Kafka is ever selected; nothing is allocated here |
| HOME daily backup | RUN-0021 | `success` at 2026-12-03 03:56 KST, next run 2026-12-04 03:40 KST (E03) | None | NO_CHANGE | A green run protects only the listed state paths: no memory export and no Wiki data, which does not exist yet. Removing the locked R2 copies after 2026-12-10, with its receipt, stays a separate P17 item, not met by the date passing |
| Docker agent memory and its ledger | ENVIRONMENT-CONSTRAINTS R97 (1 GiB ledger) | 22 revisions, 11,408 body bytes, 937,426,944 bytes available (E03). TSK-0023 added the workspace refusal | Workspace refusal (D04A) | NO_CHANGE | Kept apart from the Template limits and from any Wiki store |
| Folder guide delivery through Codex `exec` | SPEC-0264 criteria 1 to 10; SPEC-0212 TSK-0106 E31 | Dispatcher last changed `48d76ba9f` (2026-12-01), before the 2026-12-02 native observation (E04) | Not reproduced | REUSE_ACCEPTED | None |
| Attester queue fairness | SPEC-0212 TSK-0050 criterion 101 not required; handed to the blog-data provider | `attester.py` last changed `4b1cd14cc` on 2026-11-03 (E04) | Not newly reproduced | NO_CHANGE | blog-data provider |
| Template shared SQLite memory | Project-Template | Outside this repository; not looked up before W00 | - | NOT_OBSERVED | P11 owner in Project-Template, after W00 |

The SPEC-0274 AC-0036 to AC-0042 and PR #1383 to #1385 acceptances are reused for their own guarantee and environment only. The private readiness `READY` and the completed implementations are not reopened as new open work.

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-I01-01, -04, R64-P12-I01-01 | PASS | Valid acceptances are reused. The gaps fixed by later Tasks are recorded as closed, and nothing is re-implemented |
| AC-P12-I01-02, -06 | PASS | No same-baseline measurement exists; no improvement is adopted or claimed |
| AC-P12-I01-03 | PASS | No new gap is reproduced. The open items keep their owners, and opsflow, shared memory, networks and credentials are untouched |
| AC-P12-I01-05 | NOT_RUN | No Wiki data exists to back up or restore |
| AC-P12-I01-07 | PASS | The backup row states what a green run does not protect |
| AC-P12-I01-08 | PASS | No external source drove a re-implementation, and earlier passes are not copied as new acceptance |
| AC-P12-I01-09 | PASS | The Docker 1 GiB ledger and the Template 1 GiB and 4 GiB limits stay separate, and no memory store is reassigned to Wiki data |
| R64-P12-I01-02 | Not judged here | Covered by R65-P12-T05-01 under P12-T05 |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0024 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0024 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0024 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The owner chose P12-I01 for this workspace because the named prompt targets `hy-home.k8s` (2026-12-03).
- Still open, with the same owners: the real Wiki integration (SPEC-0274 AC-0032 to AC-0034), the registry binding, live allocation and Data Table activation, issuing the Wiki lease and its fence floor, the Wiki OTLP receiver, product restore, and the R2 removal after 2026-12-10. The next package input is P12-L01; it does not run automatically.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0025 | W24 | automated | `main` 16638b83d | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract tests.validation.test_wiki_access tests.validation.test_wiki_dispatch tests.validation.test_wiki_operations tests.validation.test_wiki_shared_resources` | 0 | PASS | 82 tests run; 15 opt-in isolated cases skipped and NOT_RUN here. Consumer, access and dispatch report 0 violations | true | - |
| E02 | AC-0025 | W24 | observation | The untracked private input and listing | `check-wiki-consumer.py --private-readiness --listing` | `python scripts/validation/check-wiki-consumer.py --private-readiness --listing <private listing>` | 0 | PASS | `READY`; field names only, no value printed | true | - |
| E03 | AC-0025 | W24 | observation | This host, 2026-12-03 | systemd 255; Python 3.12 | `systemctl show hyhome-backup.service`; `systemctl list-timers hyhome-backup.timer`; `python scripts/operations/agent_memory.py usage` | 0 | PASS | Backup `success` at 03:56 KST, next run set; memory 22 revisions, 11,408 body bytes | true | - |
| E04 | AC-0025 | W24 | observation | `main` 16638b83d | git | `git log -1 -- <attester.py>`; `git log -1 -- scripts/lib/hooks/folder_guides.py scripts/hooks/agent-event-hook.sh` | 0 | PASS | Attester `4b1cd14cc` (2026-11-03); dispatcher `48d76ba9f` (2026-12-01) | true | - |
| E05 | AC-0025 | W24 | observation | `a5449d977..origin/main` | git | `git log --no-merges a5449d977..origin/main -- <Wiki, n8n, Qdrant, hook, attester, memory, Kafka paths>` | 0 | PASS | Six commits, each judged in the table | true | - |
| E06 | AC-0025 | W24 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 26 selected, 0 violations. An earlier run on the same candidate failed on a forbidden body subheading (exit 1); the heading was removed | true | - |
| E07 | AC-0025 | W24 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-corpus-lifecycle.py` | 0 | PASS | 0 violations | true | - |
| E08 | AC-0025 | W24 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-links.py --mode alignment`; `--mode commands` | 0 | PASS | 1,042 documents, 0 failures in both modes | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0025 | accept | accepted | E01,E02,E03,E04,E05,E06,E07,E08 | #remaining-conditions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

AC-0025 waits for the owner's acceptance. The open product items above stay with their owners and are not settled by this re-review.

2026-12-15: the owner, @buenhyden, accepted AC-0025 in chat on 2026-12-15 (accepted in chat on 2026-12-15); the open items above stay with their named owners. Every Work Unit assigned to this Task has PASS evidence and each criterion it decides is accepted, so the Task is completed.

#### Handoff

##### Promotion Receipt

None: no durable rule changed.

##### Next Owner

@buenhyden. The next package input is P12-L01; it does not run automatically.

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
