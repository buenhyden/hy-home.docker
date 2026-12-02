---
title: "Candidate Expiry Task"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0007"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-01"
---

# Candidate Expiry Task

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

Own AC-0008 and W7 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-01 the user asked, in this chat, to run `prompts/docker/C04-MEMORY-SESSIONS.md` of package 3.2.0 (finding D-03) through merge. Work ran on branch `fix/c04-candidate-expiry` from `main` `6f685e827`; brief c04-expiry revision 1 bound the changed files. The owner then chose, in this chat on 2026-12-01, to finish the D04A store-open checks in C04 and to leave F3 to C10 and acceptance to C12; that work ran on branch `fix/c04-store-purpose` from `main` `12d440522` under brief c04-purpose revisions 1 and 3; revision 2 was refused as stale, and the Plan W7 scope edit ran before revision 3 bound it. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Defect (D-03): `session_analysis.expire` kept a decided candidate while its promotion was pending, and kept a Task-linked candidate without an effect up to 90 days, so the outbox and a Task link stretched the 30-day decision limit; `decide`, `promote`, `link` and `effect` did not apply the expiry themselves, so a retry could still promote an expired candidate.
- Repair: one expiry, 90 days after creation or 30 days after the decision, whichever comes first, with no exception; the outbox row is removed with its candidate. `decide`, `promote` (and therefore every retry), `link` and `effect` apply the expiry inside their own transaction before acting. ENVIRONMENT-CONSTRAINTS R146 states the rule and names its check.
- Kept: the memory CAS and native round trip, the capture cursor and scheduler, captured content at 30 days and metadata at 90, and the separate memory, capture and analysis stores; nothing is reassigned to the Wiki databases.
- D04A defect: `session_capture.connect`, `session_analysis.connect` and `agent_memory.connect` set pragmas and created their tables inside any existing SQLite file at their path, so a database of another purpose (a Wiki table in the synthetic case) gained capture, analysis or memory tables.
- D04A repair: `session_capture.refuse_foreign` opens an existing non-empty file read-only and refuses it with `STORE_PURPOSE_MISMATCH` when it holds a table the store does not own, before any pragma, DDL or migration; all three openers call it, and memory maps it to `MEMORY_UNAVAILABLE` (exit 2), not to the busy exit, so it is not retried. A new or empty file still initialises as before.
- Not changed here: observing a Task effect after the 30-day decision limit now needs the effect recorded within that limit; a longer content-free aggregate was not added.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0007 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0007 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0007 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The test that kept a linked candidate for 90 days encoded the behaviour this request removes; it was replaced by the 38-day counterexample.
- D04A limits: the store-open guard checks purpose by table set only. A missing file is still created by the same `connect` rather than by a separate init command, workspace identity stays with the existing per-checkout path resolution, and backup, restore and ATTACH paths were not found in these three modules. F3 (wiki-consumer negative cases) belongs to C10.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0008 | W7 | automated | New counterexamples before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_session_analysis` | 1 | FAIL | Witnessed RED: the linked candidate decided 38 days ago with a pending promotion stayed; the 120-day retry case already passed and is kept as a guard | true | - |
| E02 | AC-0008 | W7 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_session_analysis` | 0 | PASS | 31 tests OK | true | E01 |
| E03 | AC-0008 | W7 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_session_analysis tests.validation.test_observe tests.lib.hooks.test_agent_memory` | 0 | PASS | 79 tests OK | true | - |
| E04 | AC-0008 | W7 | automated | Foreign-database counterexamples before the D04A change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.hooks.test_session_capture tests.validation.test_session_analysis tests.lib.hooks.test_agent_memory` | 1 | FAIL | Witnessed RED: all three openers accepted a synthetic Wiki database and added their tables | true | - |
| E05 | AC-0008 | W7 | automated | Candidate on `fix/c04-store-purpose` | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.hooks.test_session_capture tests.validation.test_session_analysis tests.lib.hooks.test_agent_memory` | 0 | PASS | All three refuse with STORE_PURPOSE_MISMATCH and the database digest is unchanged; with the observe suite 109 tests OK | true | E04 |
| E06 | AC-0008 | W7 | observation | This host's capture, analysis and memory stores, 2026-12-01 | Read-only `refuse_foreign` over each store | `python -c 'refuse_foreign(...)'` | 0 | PASS | The three real stores hold only their own tables and are accepted; no store was written | true | - |

##### Resolution Links

E02 resolves E01. E05 resolves E04.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0008 | accept | accepted | E02,E03,E05,E06 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-02. Owner acceptance. The next daily analysis run applies the expiry to the real store; it is not observed here.

#### Handoff

##### Promotion Receipt

`scripts/operations/session_analysis.py` owns the expiry; ENVIRONMENT-CONSTRAINTS R146 owns the rule.

##### Next Owner

@buenhyden for acceptance. The next input for this workspace is C05-DOCUMENT-OWNERSHIP; it is not executed automatically.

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
