---
title: "Authority Parents and Criterion Acceptance"
version: "3.0.0"
type: "governance/workspace-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-16"
artifact_id: "WS-ADR-0005"
created: "2026-10-13"
---

# WS-ADR-0005: Authority Parents and Criterion Acceptance

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the architecture-decision payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 현재 맥락과 결정 동인

##### Context

###### Problem and Drivers
<!-- core-payload-level:4 -->

Lifecycle generation 5 records execution state twice: a Task's frontmatter
`status`, and Spec and Plan statuses that must project it as `in-progress`,
`blocked` or `completed`. WS-ADR-0003 decisions 1 to 3 make a `completed` Spec and
Plan the condition for a package to wait in Stage 03 and check completion
receipts built from per-row acceptance. At the time the Evidence
column held 275 `accepted` and 275 `pending` rows, and a `FAIL` row with
`pending` acceptance blocked nothing. The prompt v9 request (findings F03 and
F06) asks for one owner for execution state, acceptance and readiness.

One writer per fact; no status copied between documents. Acceptance decided
once per criterion. Readiness computed, never stored. Frozen records keep the
meaning of the generation that wrote them.

###### Sources
<!-- core-payload-level:5 -->

- [WS-AD-0002](../01.descriptions/0002-document-lifecycle-governance.md)
- [WS-ADR-0003](0003-package-disposition-wait-and-task-cancellation.md)
- [SDLC](../../03.process/0006-sdlc.md#sequence)

###### Decision Scope
<!-- core-payload-level:4 -->

This decision covers execution state, criterion acceptance, removal readiness, package waiting and Task cancellation for Spec, Plan and Task documents. It affects REQ-0017-FR-0009 and WS-AD-0002, and it owns the current meaning of WS-ADR-0003's waiting and cancellation rules.

#### 검토한 대안

##### Options

###### Considered Options
<!-- core-payload-level:4 -->

- Keep projected parent statuses and only relax the waiting rule: rejected;
  the duplicate execution state stays.
- Keep per-row acceptance and add an unresolved-`FAIL` check: rejected; a
  criterion would still carry several independent decisions.
- Defer the multi-item mode: rejected by the owner on 2026-10-13.

###### Trade-offs
<!-- core-payload-level:4 -->

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Keep projected parent statuses and only relax the waiting rule | The ADR records no benefit for this option. | The duplicate execution state stays. | Rejected; the duplicate execution state stays. |
| Keep per-row acceptance and add an unresolved-`FAIL` check | The ADR records no benefit for this option. | A criterion would still carry several independent decisions. | Rejected; a criterion would still carry several independent decisions. |
| Defer the multi-item mode | The ADR records no benefit for this option. | The ADR records no cost or risk for this option. | Rejected by the owner on 2026-10-13. |
| Authority-only Spec and Plan statuses, Task-owned execution state, one Criterion Acceptance row per criterion and derived readiness (chosen) | One writer per fact, acceptance decided once per criterion, and readiness computed rather than stored. | Lifecycle generation 6 adds a Registry migration and a Git-bound proof, and a branch still writing generation 5 Evidence must take the same rewrite. | Chosen from the owner's choice of these options to give one owner for execution state, acceptance and readiness (findings F03 and F06). |

Each rejected option is rejected for the reason stated in its entry above: projected parent statuses keep the duplicate execution state, per-row acceptance still carries several independent decisions per criterion, and deferring the multi-item mode was rejected by the owner on 2026-10-13.

#### 선택된 결정과 이유

##### Decision

###### Chosen Option
<!-- core-payload-level:4 -->

1. Spec and Plan statuses record authority only: `draft`, `in-review`,
   `approved`, `cancelled`. A Plan is never ahead of its Spec,
   and a Task or item runs only under an approved Spec and Plan.
2. A Task owns execution state: one frontmatter `status`, or, in a multi-item
   Task, one status per Execution Items row and no frontmatter `status`.
3. Evidence rows record observations and which earlier `FAIL` rows a `PASS`
   resolves. A criterion the Plan assigns to a current, non-cancelled Task has
   exactly one Criterion Acceptance row, in one such Task, recording
   `pending`, `accepted`, `rejected` or `not-required`; a criterion whose
   assigned Tasks are all historical or cancelled has none. `accepted` needs
   `PASS` evidence and no unresolved `FAIL`.
   A completed Task or item needs every criterion it decides for its work
   accepted or `not-required`.
4. A package is ready for removal review when its parents are `approved` (or
   validly `cancelled`), every Task or item is terminal, every criterion is
   accepted or `not-required`, and no `FAIL` is unresolved. Readiness is
   derived on read, never stored, and is not removal approval. An approved
   removal deletes the package and reserves its number
   ([WS-ADR-0007](0007-summarize-and-delete-retirement.md)); a finished or
   cancelled package is removed at P17 at the latest.
5. Waiting and cancellation, carried from WS-ADR-0003: a ready package with an
   approved Spec may wait in Stage 03; waiting is a derived label, not a
   status and not permission to resume execution, and a cancelled Spec keeps
   no member there. In an unfinished package, one with a Task or item that is
   not terminal, completed and validly cancelled Tasks may remain and a
   terminal Plan may not. A cancelled Task records a nonblank reason, its
   authorization reference and one disposition per assigned criterion: either
   a successor Task in the same package that exists, is not itself and is not
   cancelled, or a withdrawal reference. An empty list records that no
   criterion was assigned. Registry profile lifecycles decide member
   terminality, and templates do not seed approvals.
6. Acceptance and review are proportional to risk. A criterion is decided once,
   in its Task; a recorded decision is not re-approved row by row, and normal
   work does not replay old Git revisions to re-decide it. A protected or risky
   change takes the review that the
   [approval boundaries](../../04.quality/0001-approval-boundaries.md#authorization-source-and-records)
   require. The [SDLC](../../03.process/0006-sdlc.md#sequence) owns the procedure.

###### Authority and Effect
<!-- core-payload-level:4 -->

Decided by the owner, @buenhyden; status `accepted`. The Follow-up records that the owner accepted this decision on 2026-10-13. Effective from 2026-10-13.

###### Supersession
<!-- core-payload-level:5 -->

This decision owns the current meaning of
[WS-ADR-0003](0003-package-disposition-wait-and-task-cancellation.md): its
waiting, cancellation and terminality rules live in decision 5, and the P17
cutover kept WS-ADR-0003 as the record of the original decision. [WS-ADR-0007](0007-summarize-and-delete-retirement.md) replaced
the archive model, so a ready package is deleted once its removal is approved.

#### 긍정적·부정적 영향 및 후속 조치

##### Consequences

###### Impacts
<!-- core-payload-level:4 -->

Lifecycle generation 6 adds a Registry migration and a Git-bound proof. Active
Tasks were rewritten mechanically; terminal Tasks unchanged since the source
revision keep their generation's reader. A branch still writing generation 5
Evidence must take the same rewrite. REQ-0017-FR-0009 and WS-AD-0002 state the
new waiting rule.

###### Follow-up
<!-- core-payload-level:4 -->

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

On 2026-12-13, at the owner's direction, decision 4 was restated without the
archive wording and the retired `superseded` status, decision 5 took the live
waiting and cancellation meaning of WS-ADR-0003, and decision 6 records
risk-proportional acceptance.

Proposed on 2026-10-13 from the owner's choice of these options. Two Specs,
retired before the P17 cutover, implemented and verified it and later corrected
its reader and text; this record holds the decision. The owner accepted this
decision on 2026-10-13.

###### Compliance
<!-- core-payload-level:5 -->

A Spec retired before the P17 cutover proved each rule with passing and failing
fixtures, loaded every then-active package under generation 6 and kept generation
4 and 5 terminal Tasks byte-identical. The registered metadata suites now hold
these checks.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

Parent trace (formerly the `parent_ids` frontmatter): [WS-AD-0002 Document Lifecycle Governance Architecture](../01.descriptions/0002-document-lifecycle-governance.md).
The role payload retains the other owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
