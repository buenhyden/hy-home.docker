---
title: "D13 Exam and Public Data App Planning Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-29"
layer: "specs"
artifact_id: "SPEC-0272-TSK-0001"
parent_ids:
- "SPEC-0272-PLAN-0001"
created: "2026-11-29"
---

# D13 Exam and Public Data App Planning Task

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

Own AC-0001 to AC-0003 and W1 to W5 in the [Spec](../spec.md) and [Plan](../plan.md):
prompt D13 of the v10 package (`_workspace/workspace_task_prompts_20261129_v10/`),
the exam and public-data app planning with its five work units D13-T01 to
D13-T05.

##### Inputs and Authority

On 2026-11-29 the user asked to run `prompts/active/D13_exam_public_data_planning.md`
in this workspace, limited to its scope, through commit, push, PR and merge,
without rerunning the completed D01 to D12 prompts. Work ran in the primary
checkout on branch `docs/d13-exam-public-data-planning` from `main`
`d83df8fe0`; brief `d13-exam-planning` bound the changed files. No prior D13
plan existed (SPEC-0212 TSK-0115 recorded D13 as held). SPEC-0212 holds the
128-Task maximum, so the owner chose this separate package on 2026-11-29.
After PR #1338 merged that day, the owner approved SPEC-0272 and its Plan in
this chat. Direct user authorization is the authority; this record
is not.

#### Execution Log

##### Work Performed

###### Changes

| Area | Change |
| --- | --- |
| Location decision | AD-0031 gives product requirements, code and adapters to the external Project-Template-derived workspace, so the planning is a Stage 90 research pack, [RES-0097](../../../90.references/01.research/0097-exam-public-data-app-planning/README.md), not a Stage 01 package here |
| D13-T01 | [m0001](../../../90.references/01.research/0097-exam-public-data-app-planning/m0001-scope-and-requirements.md): scope, users, 9th- and 7th-grade exam rules by year, terms, confirmed/assumed/open table (OPEN-01 to OPEN-10), requirement trace |
| D13-T02 | [m0002](../../../90.references/01.research/0097-exam-public-data-app-planning/m0002-official-source-register.md): national and local source register (SRC-01 to SRC-07, two blocked sites), SRC-01 data contract, quality plan, answer, law and generated-content rules, stop and recovery |
| D13-T03 | [m0003](../../../90.references/01.research/0097-exam-public-data-app-planning/m0003-daily-learning-flow.md): flow F1 to F9, recommendation contract, review ladder, scenarios S1 to S10, WCAG 2.2 AA acceptance, privacy and outcome definitions |
| D13-T04 | [m0004](../../../90.references/01.research/0097-exam-public-data-app-planning/m0004-architecture-and-work-plan.md): domain model, BFF and API, ingestion stages, shared infrastructure mapped to the registration contract, budget and operations, work items D13-W01 to D13-W08 |
| D13-T05 | [m0005](../../../90.references/01.research/0097-exam-public-data-app-planning/m0005-crosscheck-and-acceptance.md): requirement, source, work and acceptance cross-check and document lifecycle decisions |
| Registry and index | Research `high_water` 97 and `next_number` 98; RES-0097 in the research README |
| Spec and Plan | SPEC-0272 Spec, Plan and this Task, all `draft`; Registry `spec` space and the Stage 03 index |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0272 | draft | approved | #inputs-and-authority |
| SPEC-0272-PLAN-0001 | draft | approved | #inputs-and-authority |
| SPEC-0272-TSK-0001 | draft | ready | #inputs-and-authority |
| SPEC-0272-TSK-0001 | ready | in-progress | #work-performed |
| SPEC-0272-TSK-0001 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

Rights (OPEN-01 to OPEN-03), law API terms (OPEN-06) and the share page
content (OPEN-10) stay open with named owners in m0001; they block
publishing official data in the product, not this planning delivery. No
product repository, resource, secret, route or data download was created.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001,AC-0002 | W2 | observation | National and local official pages, 2026-11-29 | web fetch | open each page in RES-0097-m0002 Primary Sources | 0 | PASS | Facts marked C or NC in m0002; `www.gosi.kr` ended 2026-04-30; `gosi.seoul.go.kr` unreachable (TLS name mismatch) | true | - |
| E02 | AC-0001 | W1 | observation | Remote, 2026-11-29 | gh | `gh repo view buenhyden/Project-Template`; `gh api repos/buenhyden/Project-Template/commits/main` | 0 | PASS | Private template, default `main`, no licence, `main` ee4f409c | true | - |
| E03 | AC-0001 | W5 | automated | Branch before the Korean names became literals | Python 3 | `check-document-links.py --mode language` | 1 | FAIL | m0002 Hangul ratio 0.08 > 0.02 | true | - |
| E04 | AC-0001 | W5 | automated | Branch with a Task in SPEC-0212 | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main` | 1 | FAIL | SPEC-0212 exceeds the 128-Task maximum; new Task not in `draft` | true | - |
| E05 | AC-0001 | W5 | automated | Branch with SPEC-0272 | Python 3 | `check-document-links.py --mode language` | 0 | PASS | No violation | true | E03 |
| E06 | AC-0001 | W5 | automated | Branch with SPEC-0272 | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation | true | E04 |
| E07 | AC-0001,AC-0003 | W5 | automated | Branch with SPEC-0272 | Python 3 | `check-document-links.py --mode alignment`, `--mode commands`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation | true | - |
| E08 | AC-0001 | W3 | automated | `main` a6d79961a, RES-0097-m0003 | Python 3 | `check-document-metadata.py --mode check-active`; `check-document-links.py --mode language` | 0 | PASS | m0003 meets its profile, links and English prose | true | - |
| E09 | AC-0001 | W4 | automated | `main` a6d79961a, RES-0097-m0004 | Python 3 | `check-document-metadata.py --mode check-active`; `check-document-links.py --mode alignment` | 0 | PASS | m0004 meets its profile and links | true | - |

##### Resolution Links

E05 resolves E03; E06 resolves E04.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, approved SPEC-0272 and its Plan and accepted AC-0001 to
AC-0003 in chat on 2026-11-29 after PR #1338 merged (`a6d79961a`).

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | accept | accepted | E01,E02,E05,E06,E07,E08,E09 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0002 | accept | accepted | E01 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0003 | accept | accepted | E07 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None for this package. The open decisions OPEN-01 to OPEN-10 in RES-0097-m0001
belong to the future product workspace and do not block this planning
delivery.

#### Handoff

##### Promotion Receipt

None; RES-0097 is a planning input for the future product workspace, and
nothing is promoted to a current owner in this repository.

##### Next Owner

None; AC-0001 to AC-0003 are accepted and this Task is completed. The product
owner takes D13-W01 to D13-W08 in the future product workspace; this
repository's infrastructure owner takes D13-W03 once a project ID is
approved.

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
