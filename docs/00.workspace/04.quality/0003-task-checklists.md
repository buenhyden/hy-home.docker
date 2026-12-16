---
title: "Task Checklists"
version: "3.0.0"
type: "governance/workspace-quality-standard"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-16"
artifact_id: "WS-QUA-0003"
---

# Task Checklists

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

#### Objective

Check scope, implementation evidence, and completion before changing repository state.

#### Authority

This policy is the canonical owner of the task checklists for editing, work, and completion under [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence).

#### Applies To

Approved repository edits, ongoing implementation, and completion evidence.

#### Exclusions

None: this document states no exclusion.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 품질 속성과 위험 등급

##### Rules

###### Requirements
<!-- core-payload-level:4 -->

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| TASK-CHECKLISTS-R1 | Before editing repository state | Required: confirm the approved objective, editable paths, protected surfaces and exclusions | none | none |
| TASK-CHECKLISTS-R2 | Before editing repository state | Required: load only the Requirement, Architecture, Spec, Plan, Task, policy and skill sources that currently own the changed subject, not every one for every task | none | none |
| TASK-CHECKLISTS-R3 | Before editing repository state | Required: bind high-risk policy, runtime, CI, template, secret, remote, model and provider changes to explicit approval, validation and recovery | none | none |
| TASK-CHECKLISTS-R4 | Before editing repository state | Required: define acceptance checks | none | none |
| TASK-CHECKLISTS-R5 | Before editing repository state | Required: inspect the shared worktree | none | none |
| TASK-CHECKLISTS-R6 | During work | Required: keep changes traceable to the approved Plan Task | none | none |
| TASK-CHECKLISTS-R7 | During work | Required: keep canonical sources separate from generated provider projections | none | none |
| TASK-CHECKLISTS-R8 | During work | Required: preserve secrets and private state | none | none |
| TASK-CHECKLISTS-R9 | Secrets and private state | Required: record metadata only | none | none |
| TASK-CHECKLISTS-R10 | During work | Required: update affected links | none | none |
| TASK-CHECKLISTS-R11 | During work | Required: eliminate conflicting active guidance | none | none |
| TASK-CHECKLISTS-R12 | During work | Required: record actual evidence in the Task | none | the Task |
| TASK-CHECKLISTS-R13 | During work | Forbidden: recording evidence in a second progress or handoff document | none | none |
| TASK-CHECKLISTS-R14 | Missing authority, destructive ambiguity or unexpected scope | Required: stop | none | none |
| TASK-CHECKLISTS-R15 | Always | Forbidden: restating Git, QA or cleanup policy in a checklist; the item links its owner | none | none |
| TASK-CHECKLISTS-R16 | Always | Forbidden: adding a separate approval ledger or a new mandatory report through a checklist | none | none |

###### Before Editing
<!-- core-payload-level:5 -->

- [ ] Confirm the approved objective, editable paths, protected surfaces, and exclusions.
- [ ] Load only the Requirement, Architecture, Spec, Plan, Task, policy, and skill
      sources that currently own the changed subject.
- [ ] Bind high-risk policy, runtime, CI, template, secret, remote, model, and
      provider changes to explicit approval, validation, and recovery.
- [ ] Define acceptance checks and inspect the shared worktree.

###### During Work
<!-- core-payload-level:5 -->

- [ ] Keep changes traceable to the approved Plan Task.
- [ ] Keep canonical sources separate from generated provider projections.
- [ ] Preserve secrets and private state; record metadata only.
- [ ] Update affected links and eliminate conflicting active guidance.
- [ ] Record actual evidence in the Task, not a second progress or handoff document.
- [ ] Stop on missing authority, destructive ambiguity, or unexpected scope.
- [ ] Link the owner of a Git, QA or cleanup rule instead of restating it, and
      add no separate approval ledger or new mandatory report.

#### 단계별 검증 매트릭스 (Commit · Push · PR · Merge)

##### Enforcement

###### Mechanisms
<!-- core-payload-level:4 -->

###### Before Completion
<!-- core-payload-level:5 -->

- [ ] Run the checks [Validation routing](0004-validation-routing.md) selects for the change unit and the Git stage; do not restate its rules or budgets here.
- [ ] Run focused tests and validators for each changed authority surface.
- [ ] For registered projections whose inputs changed, regenerate through the
      registered renderer and prove byte-for-byte freshness; do not write
      unaffected projections.
- [ ] Inspect `git diff --check`, status, and the exact task-owned diff.
- [ ] Record pass, fail, baseline debt, skipped checks, recovery, and review separately.
- [ ] Record final criterion acceptance before disposition. A Stage 03 package
      may wait once it is [ready for removal review](../03.process/0006-sdlc.md#sequence);
      cancelled criteria do not waive remaining Spec acceptance evidence, and
      closing a criterion follows the [SDLC](../03.process/0006-sdlc.md#sequence) decisions.
- [ ] Before removing a retired document, meet the
      [retirement preconditions](../03.process/0003-documentation-protocol.md#retirement-preconditions);
      delete a Stage 03 package only as the [SDLC](../03.process/0006-sdlc.md#sequence) allows.
- [ ] Distinguish the worktree, index, and commit a review examined, and report
      missing history or unsupported checkout conversion without claiming success.
- [ ] Commit as [Git workflow](../03.process/0004-git-workflow.md#1-commit-standards)
      sets, after the review findings are resolved.
- [ ] Clean up task-owned temporary output as
      [harness maintenance](../06.maintenance/0001-harness-maintenance.md#end-of-work-cleanup) sets.

###### Limits
<!-- core-payload-level:4 -->

No check, script or review is tied to any rule in Requirements.

- Before Editing (R1-R5): no check is named.
- During Work (R6-R14): no check is named.
- Checklist scope (R15-R16): no check is named.
- Rules stated under Enforcement (Mechanisms) are outside this table.

#### 실패 처리 및 예외 기준

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

No exception is granted here; a separately authorized operation follows [Approval boundaries](0001-approval-boundaries.md).

###### Approval and Review
<!-- core-payload-level:4 -->

None: no exception exists to approve.

##### Ownership

###### Owner
<!-- core-payload-level:4 -->

`@buenhyden` approves changes; `rules-engineer` reviews them ([approval boundaries](0001-approval-boundaries.md#authorization-source-and-records)).

###### Review Triggers
<!-- core-payload-level:4 -->

Changes land in place with Task evidence; related documents:

- [Agentic policy](../../../.agents/governance/agentic.md)
- [Approval boundaries](0001-approval-boundaries.md)
- [Git workflow](../03.process/0004-git-workflow.md)
- [Validation routing](0004-validation-routing.md)
- [Postflight checklist](../../../.agents/governance/postflight-checklist.md)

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
