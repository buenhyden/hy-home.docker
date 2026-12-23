---
title: "Required Link Check Task"
version: 0.1.0
type: sdlc/task
status: in-progress
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-23"
layer: specs
artifact_id: "SPEC-0004-TSK-0001"
parent_ids:
- "SPEC-0004-PLAN-0001"
created: "2026-12-23"
---

# Required Link Check Task

## Scope

### Objective and Parent

This Task executes W1 and W2 of [SPEC-0004-PLAN-0001](../plan.md).

### Inputs and Authority

#### Package Approval

Source: user. On 2026-12-23 @buenhyden read the analysis and the plan and
answered that Phase 3 proceeds as planned, in three pull requests, including
the move of the link check to a required check (the change of
VALIDATION-ROUTING-R36). The answer covers this package, its branch and its
pull request. It covers no merge and no remote setting.

## Execution Log

### Work Performed

- W1: the gate and plan tests were changed first and failed, then the contract
  and the runner were changed.
- W2: the policies, the adoption record and the guides name the hosted gate.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0004 | draft | approved | #package-approval |
| SPEC-0004-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0004-TSK-0001 | draft | ready | #package-approval |
| SPEC-0004-TSK-0001 | ready | in-progress | #work-performed |

### Blockers and Decisions

- The approved plan also shortened the two job limits to 20 minutes. This was
  dropped: a job limit must cover its leaf limits, so that a leaf that hangs
  ends with its own evidence. The leaf limits already bound a hang.

## Verification Evidence

### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001 | W1 | automated | `4b20113` with four staged breakages, one at a time: a missing target, a deleted Guide, a moved script and a renamed heading | Python 3.12.3 | `python3 scripts/validation/check-document-links.py --mode all --changed --base-ref HEAD --pending-exit-code 3` | 1 | PASS | This Task: each breakage was reported and exited 1, as the criterion expects | true | - |
| E02 | AC-0002 | W1 | automated | The gate contract of this change | Python 3.12.3 unittest | `python3 -m unittest tests.lib.gate.test_ci_gate_contract tests.validation.test_ci_gate_plan` | 0 | PASS | This Task; the changed tests failed before the contract change | true | - |
| E03 | AC-0001, AC-0002 | W1 | observation | The pull request of this change | GitHub Actions | - | - | NOT_RUN | Recorded after the first hosted run | true | - |

### Resolution Links

E03 stays open until the hosted run is read.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0002 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0003 | undecided | pending | - | - | - | @buenhyden | - |

### Remaining Conditions

The hosted observation (E03) and the owner's acceptance of each criterion.

## Handoff

### Promotion Receipt

Pending. The durable meaning is already in
[validation routing](../../../00.workspace/04.quality/0004-validation-routing.md)
and the workflow contract in this change.

### Next Owner

@buenhyden, for the review of the pull request and the acceptance.
