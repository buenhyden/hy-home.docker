---
title: "Hermes Stored Report Retry Task"
version: "0.2.0"
type: "sdlc/task"
status: "cancelled"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0204-TSK-0026"
parent_ids:
- "SPEC-0204-PLAN-0001"
created: "2026-11-29"
cancellation:
  reason: "Superseded on 2026-12-02: its remaining work was carried forward by the later accepted owners named in each criterion row"
  authorization_ref: "#owner-decision-2026-12-02"
  criteria_disposition:
  - criterion: 27
    withdrawal_ref: "#owner-decision-2026-12-02"
---

# Hermes Stored Report Retry Task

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

Own criterion 27/W87 in the [Spec](../spec.md) and [Plan](../plan.md): stop
`HermesResearchBlocked` firing when a research run retries a `source_quality`
refusal with the stored report path the plugin handed back.

##### Inputs and Authority

On 2026-11-29 the user asked in this chat to review and handle
`HermesResearchBlocked`, pasting Hermes's own delivery check. Work ran in the
primary checkout from `main` `be770aa98`; brief `hermes-retry-stored-report` bound
the changed files. Installing the plugin stays with the Hermes workspace
(RUN-0053). Direct user authorization is authority; this record is not.

#### Execution Log

##### Work Performed

###### Changes

| Area | Change |
| --- | --- |
| Defect | The 2026-11-29 07:00 `devops-daily-brief` run first submitted its `mktemp -d` file and got `source_quality` for one item. The result carries `report.report_path`, the plugin's stored copy, and the prompt and tool description both say to retry "with the same report_path". The agent passed the stored path; `_read_report` refused it (`report_path_not_allowed`), so no Gateway submission happened and the alert fired. The run's email failure is separate: Google OAuth `invalid_grant`, reported by Hermes |
| Fix | When `_read_report` refuses a path, `_submit` reads `report.md` from this execution's own store only if the path is exactly `research-report-store/<job_id>-<execution_id>/report.md`. Those are the bytes it already stored, so the existing byte-for-byte store check still applies; any other path is refused as before. Plugin 0.4.6 |
| Test | `test_source_quality_retry_may_name_this_runs_stored_report`: retry with `report.report_path` succeeds with the same stored files, and another execution's store path stays `report_path_not_allowed` |

###### Owner decision 2026-12-02

Source: user

In this chat the owner cancelled this Task as superseded: its remaining work was carried forward by the later accepted owners named in each criterion row, so its pending criteria are not-required here. Accepted criteria and all evidence stay as recorded.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0204-TSK-0026 | draft | ready | #inputs-and-authority |
| SPEC-0204-TSK-0026 | ready | in-progress | #work-performed |
| SPEC-0204-TSK-0026 | in-progress | cancelled | #owner-decision-2026-12-02 |

##### Blockers and Decisions

The cron prompts are left unchanged: the plugin now accepts both readings of
"the same report_path", so no `update-cron-prompts.sh` run is needed. Gmail
delivery needs the owner to re-authorize Google OAuth in Hermes; that is
outside this criterion.

#### Verification Evidence

##### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | 27 | W87 | method=automated; tool=Python3; command=python3 -m unittest discover -s infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests -p test_research_report_plugin.py -k test_source_quality_retry_may_name_this_runs_stored_report | Test before the fix, `be770aa98` | FAIL | `report_path_not_allowed` for the stored path, as live | required | - |
| E02 | 27 | W87 | method=automated; tool=Python3; command=python3 -m unittest discover -s infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests -p test_research_report_plugin.py -k test_source_quality_retry_may_name_this_runs_stored_report | With the fix | PASS | OK | required | E01 |
| E03 | 27 | W87 | method=automated; tool=Python3; command=python3 -m unittest discover -s infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests | With the fix | PASS | 505 tests OK | required | - |
| E04 | 27 | W87 | method=automated; tool=Python3; command=python3 scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main | Branch | PASS | violations=0 | required | - |
| E05 | 27 | W87 | method=observation; tool=Hermes, Prometheus; command=bash infra/07-workflow/n8n/workloads/hermes-blog-ingestion/deploy/update-hermes-plugin.sh, then the next research run's hermes_research_blocked_total{blocked_reason="report_path_not_allowed"} | Installed plugin after merge | NOT_RUN | Owner runs the update script; the next research run shows whether a retry still blocks | required | - |

##### Resolution Links

E02 resolves E01.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 27 | not-required | E01,E02,E03,E04,E05 | Superseded by SPEC-0276 TSK-0003 (AC-0004); installing plugin 0.4.6 stays the RUN-0053 deploy step; owner decision 2026-12-02 | @buenhyden |

##### Remaining Conditions

E05: install plugin 0.4.6 and observe a research run.

#### Handoff

##### Promotion Receipt

The workload README records the 0.4.6 retry behaviour.

##### Next Owner

@buenhyden runs `update-hermes-plugin.sh` after merge and decides criterion 27.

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
