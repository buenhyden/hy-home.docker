---
title: "Research Retry Report Path Task"
version: "0.1.3"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-01"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0003"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-01"
---

# Research Retry Report Path Task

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

Own AC-0004 and W3 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

Server B reported on 2026-12-01 that the 2026-11-29 DevOps report never arrived and asked whether the Gateway holds it; the user asked in this chat to review and proceed. Work ran on branch `fix/research-retry-report-path` from `main`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Finding: the Gateway holds no 2026-11-29 DevOps report (job `25674fbc0bf3`; reports exist for 11-28 and 11-30). The run wrote its report in a `mktemp -d` directory and submitted it; the Gateway refused it with `source_quality` (`name_not_found` on one item). The retry then passed the stored `report.report_path` returned by that result instead of its own file, and the plugin refused it with `report_path_not_allowed`, as its path guard requires. No further submission was made; Telegram was delivered, and email failed on a token refresh (HTTP 400).
- Cause: the instruction said to resubmit "with the same report_path", while the refused result also carries `report.report_path`.
- Hosted CI on this change ran the workload's export-route test, which had been failing unnoticed since 2026-11-29: the OpenClaw OTLP route added `OPENCLAW_OTLP_SOURCE_IP`, but the test's sample environment did not list it. The sample now does.
- Repair: the instruction now says to resubmit with the report_path passed in the first call, never `report.report_path` from the result. The live jobs take the text only through `deploy/update-cron-prompts.sh`, which changes the three research jobs and needs the owner's approval.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0003 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0003 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0003 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The owner approved the live update on 2026-12-01 and it was applied (E04).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0004 | W3 | automated | New prompt assertion before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.test_deploy_scripts` in the workload | 1 | FAIL | Witnessed RED: the prompt still said "the same report_path" | true | - |
| E02 | AC-0004 | W3 | automated | Changed prompt and expectations | Python 3.12 (.venv) unittest | `python -m unittest tests.test_deploy_scripts` in the workload | 0 | PASS | 16 tests OK | true | E01 |
| E03 | AC-0004 | W3 | automated | Sample environment with the OTLP variable | Python 3.12 (.venv) unittest | `python -m unittest test_export_route test_deploy_scripts` in the workload tests | 0 | PASS | 21 tests OK; the export-route failure of hosted run 46455197769 no longer occurs locally | true | - |
| E04 | AC-0004 | W3 | observation | Merged `main` 570003927, owner-approved 2026-12-01 | bash, Hermes CLI | `bash deploy/update-cron-prompts.sh` | 0 | PASS | The three research jobs updated with a `jobs.json` backup taken first; each prompt now names the first call's report_path | true | - |

##### Resolution Links

E02 resolves E01.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-12-01.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0004 | accept | accepted | E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None for AC-0004. The next source_quality retry in a scheduled run will be the first native observation of the instruction; it is outside this criterion.

#### Handoff

##### Promotion Receipt

`deploy/research-submission-prompt.txt` holds the instruction.

##### Next Owner

None; AC-0004 is accepted and this Task is completed.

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
