---
title: "Required Link Check Task"
version: 0.1.1
type: sdlc/task
status: completed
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

#### Criterion Acceptance

Source: user. On 2026-12-23, after the merge and the passing checks on `main`,
@buenhyden was shown the three criteria and what the evidence does not show,
and answered to record all three as accepted. For AC-0001 that limit is: the
four kinds of broken link were observed locally with the command the gate
runs, and the hosted runs showed only documents without a broken link.

#### Task Completion

Source: user. On 2026-12-23 @buenhyden asked to record this Task as completed
and to merge that record once the required check passes. Every criterion is
accepted with PASS evidence, and E04 resolves the only failed observation.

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
| SPEC-0004-TSK-0001 | in-progress | completed | #task-completion |

### Blockers and Decisions

- The approved plan also shortened the two job limits to 20 minutes. This was
  dropped: a job limit must cover its leaf limits, so that a leaf that hangs
  ends with its own evidence. The leaf limits already bound a hang.
- The first hosted run failed in `candidate-core`: two test modules that pin
  the selected suites had not been updated. They now expect the link suite.
- An independent read-only review of `0a64d4a` found no blocker. Its five
  findings are fixed: two documents that still called the check local-only, a
  rule that named two gates, an accepted command for the removed gate, a deleted
  folder tree that did not select the documents linking to its root, and an
  untested routing output.

## Verification Evidence

### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001 | W1 | automated | `4b20113` with four staged breakages, one at a time: a missing target, a deleted Guide, a moved script and a renamed heading | Python 3.12.3 | `python3 scripts/validation/check-document-links.py --mode all --changed --base-ref HEAD --pending-exit-code 3` | 1 | PASS | This Task: each breakage was reported and exited 1, as the criterion expects | true | - |
| E02 | AC-0002 | W1 | automated | The gate contract of this change | Python 3.12.3 unittest | `python3 -m unittest tests.lib.gate.test_ci_gate_contract tests.validation.test_ci_gate_plan` | 0 | PASS | This Task; the changed tests failed before the contract change | true | - |
| E03 | AC-0001, AC-0002 | W1 | observation | Pull request 1804 at `0a64d4a` | GitHub Actions | `gh pr checks 1804` | 1 | FAIL | `candidate-documents` passed with the link gate; `candidate-core` failed on the two pinned test modules | true | - |
| E04 | AC-0001, AC-0002 | W1 | observation | Pull request 1804 at `2f8782d` | GitHub Actions | `gh pr checks 1804` | 0 | PASS | Run 51235868265: every required job passed, and the link gate read all documents | true | E03 |
| E05 | AC-0001, AC-0002 | W1 | automated | `2f8782d`, the review fixes | Python 3.12.3 unittest | `python3 -m unittest tests.lib.document_governance.test_links tests.lib.gate.test_ci_gate_contract tests.lib.gate.test_p03_workflow_contract` | 0 | PASS | This Task; the folder tree and accepted command tests failed before the fix | true | - |
| E06 | AC-0003 | W2 | review | `0a64d4a`, then the fixes at `2f8782d` | Independent read-only reviewer | - | - | PASS | No blocker; all five findings closed. The reviewer ran nothing | true | - |

### Resolution Links

E04 resolves E03 at the corrected head.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | accept | accepted | E01, E04, E05 | Owner accepted, 2026-12-23 | @buenhyden | @buenhyden | - |
| AC-0002 | accept | accepted | E02, E04, E05 | Owner accepted, 2026-12-23 | @buenhyden | @buenhyden | - |
| AC-0003 | accept | accepted | E06 | Owner accepted, 2026-12-23 | @buenhyden | @buenhyden | - |

### Remaining Conditions

None.

## Handoff

### Promotion Receipt

- AC-0001 and AC-0002 (W1): the
  [workflow contract](../../../../.github/workflow-contract.yml) selects the
  link gate for every change, and its contract and plan tests hold it there.
- AC-0003 (W2): [validation routing](../../../00.workspace/04.quality/0004-validation-routing.md)
  states where the link check runs (R36, R78).

Both reached `main` in pull request 1804, merge `988ad2d`. Nothing is left over.

### Next Owner

@buenhyden, for any later removal of the package, which needs its own approval.
