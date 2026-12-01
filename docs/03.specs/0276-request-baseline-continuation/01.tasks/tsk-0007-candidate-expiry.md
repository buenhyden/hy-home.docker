---
title: "Candidate Expiry Task"
version: "0.1.0"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-01"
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

On 2026-12-01 the user asked, in this chat, to run `prompts/docker/C04-MEMORY-SESSIONS.md` of package 3.2.0 (finding D-03) through merge. Work ran on branch `fix/c04-candidate-expiry` from `main` `6f685e827`; brief c04-expiry revision 1 bound the changed files. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Defect (D-03): `session_analysis.expire` kept a decided candidate while its promotion was pending, and kept a Task-linked candidate without an effect up to 90 days, so the outbox and a Task link stretched the 30-day decision limit; `decide`, `promote`, `link` and `effect` did not apply the expiry themselves, so a retry could still promote an expired candidate.
- Repair: one expiry, 90 days after creation or 30 days after the decision, whichever comes first, with no exception; the outbox row is removed with its candidate. `decide`, `promote` (and therefore every retry), `link` and `effect` apply the expiry inside their own transaction before acting. ENVIRONMENT-CONSTRAINTS R146 states the rule and names its check.
- Kept: the memory CAS and native round trip, the capture cursor and scheduler, captured content at 30 days and metadata at 90, and the separate memory, capture and analysis stores; nothing is reassigned to the Wiki databases.
- Not changed here: observing a Task effect after the 30-day decision limit now needs the effect recorded within that limit; a longer content-free aggregate was not added.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0007 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0007 | ready | in-progress | #work-performed |

##### Blockers and Decisions

- The test that kept a linked candidate for 90 days encoded the behaviour this request removes; it was replaced by the 38-day counterexample.
- The D04A store-open checks (existing-open versus explicit init before any schema change) were not reworked here; the analysis store already creates its schema only through `connect`, and no real store was opened by the tests.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0008 | W7 | automated | New counterexamples before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_session_analysis` | 1 | FAIL | Witnessed RED: the linked candidate decided 38 days ago with a pending promotion stayed; the 120-day retry case already passed and is kept as a guard | true | - |
| E02 | AC-0008 | W7 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_session_analysis` | 0 | PASS | 31 tests OK | true | E01 |
| E03 | AC-0008 | W7 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_session_analysis tests.validation.test_observe tests.lib.hooks.test_agent_memory` | 0 | PASS | 79 tests OK | true | - |

##### Resolution Links

E02 resolves E01.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0008 | accept | pending | E02,E03 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

Owner acceptance. The next daily analysis run applies the expiry to the real store; it is not observed here.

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
