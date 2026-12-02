---
title: "Observation States Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0012"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# Observation States Task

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

Own AC-0013 and W12 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/docker/C09-OBSERVABILITY.md` of package 3.2.0 (design D09) through merge. Work runs on branch `feat/c09-observe-states` from `main` `6cbbe4f87` under brief c09-observe. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Kept: the P30, P50 and P80 forecast fixed before the start, the active and elapsed split, censored outcomes and the read-only report (selected regressions in E03).
- Found: the report read only shell dispatch runs, while native runs are written to the dispatcher's state folder; scheduled units showed journal counts without the timer's next run; expiry and the promotion outbox were not shown; the forecast section showed no sample state.
- Changed `scripts/operations/observe.py`: native runs are read from the dispatcher's state folder and counted as provider `native` with cost unmeasured; each watched unit shows its timer's last trigger and next run and the service's last result, and a missing next run is a failure; analysis runs are counted by trigger; `expiry` shows candidates past the 90-day or 30-day limit, captured text past expiry and the outbox by state, and a backlog is a failure; `forecast` shows the completed sample and `insufficient sample` below 20. Whether a backup run came from its timer or by hand is listed as unmeasured.
- Deadline rules: ENVIRONMENT-CONSTRAINTS R155 already forbids using a forecast as a deadline, and no rule was found that shortens required work to a fixed completion time; R174 now keeps runtime timeouts, retries, queue and capacity limits and loop guards apart from forecasts.
- SPEC-0212 TSK-0114 rows 148 and 162 to 166 were refreshed from current observations (its E13); no acceptance changed.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0012 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0012 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0012 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Criterion 162: TSK-0106 E17 now resolves E10, so only the owner's acceptance record remains; this Task does not record it.
- No native dispatch run sits in the default state folder yet (earlier native runs used a scratch state folder), so the native count is zero by observation, not a success.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0013 | W12 | automated | New observe tests before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_observe` | 1 | FAIL | Witnessed RED: 5 errors (no native folder, timer, expiry, sample or trigger state) | true | - |
| E02 | AC-0013 | W12 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_observe` | 0 | PASS | All observe tests pass with the five new states | true | E01 |
| E03 | AC-0013 | W12 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_observe tests.validation.test_task_forecast` | 0 | PASS | 39 tests OK; forecast quantiles, monotonicity, censoring and sample labels unchanged | true | - |
| E04 | AC-0013 | W12 | observation | This host's stores, journals and units, 2026-12-02 | Python 3.12, systemd 255 | `python scripts/operations/observe.py report` | 0 | PASS | Backup and analysis timers with last trigger, next run and `success`; analysis triggers `scheduled` 1; expiry backlog 0, outbox 3 promoted; forecast 7 completed, `insufficient sample`; one capture gap | true | - |
| E05 | AC-0013 | W12 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation; lifecycle, links and governance contract also checked | true | - |

##### Resolution Links

E02 resolves E01 with the same check.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0013 | accept | accepted | E02,E03,E04,E05 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-02. Owner acceptance.

#### Handoff

##### Promotion Receipt

ENVIRONMENT-CONSTRAINTS R161 and R174, the session observability guide's observe report section, and the SPEC-0212 TSK-0114 ledger refresh.

##### Next Owner

@buenhyden. The next input for this workspace is C10-PRODUCT; it is not executed automatically.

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
