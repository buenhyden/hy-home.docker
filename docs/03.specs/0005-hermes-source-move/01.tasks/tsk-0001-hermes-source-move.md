---
title: "Hermes Source Move Task"
version: 0.1.4
type: sdlc/task
status: in-progress
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-23"
layer: specs
artifact_id: "SPEC-0005-TSK-0001"
parent_ids:
- "SPEC-0005-PLAN-0001"
created: "2026-12-23"
---

# Hermes Source Move Task

## Scope

### Objective and Parent

This Task executes W1 to W7 of [SPEC-0005-PLAN-0001](../plan.md).

### Inputs and Authority

Source: user. On 2026-12-23 @buenhyden asked for a plan to separate the Hermes
collection code, and for a plan of a complete move if it proved identical to the
plugin repository. The request covers the comparison and this draft. It does not
approve the Spec, the Plan or any change in the plugin repository or on a server.

#### Owner Decisions

Source: user. On 2026-12-23 @buenhyden answered "D1~D4를 권하는 대로 정하고": the
plugin repository becomes the source (D1), the Attester moves to it (D2), the
Publisher moves unchanged for now (D3) and the observation lasts 24 hours (D4).
D1 replaces the decision of 2026-12-17 once its architecture decision is
accepted. Later that day the owner answered "D5를 권하는 대로 정해 기록하고": the
prompt there is replaced with the newer version here and its license is stated
again (D5). The third answer that day, "모두 MIT로 통일하기", puts the Attester, the
Publisher and the prompt under MIT (D6) and orders PROD-ADR-0026 accepted. None of
the answers approves the Spec and Plan or any change on a server or in the plugin
repository.

#### Package Approval

Source: user. On 2026-12-23 @buenhyden was told that the approval opens the work in
the plugin repository, a Spec there, the replacement of its ADR-0030 and the pull
request that moves the files, and that a tag, the Attester install and the removal
here are asked for separately. The answer was "SPEC-0005의 Spec과 Plan을 승인 상태로
바꾸는 PR". It covers the Spec, the Plan and those pull requests. It covers no merge,
tag, install or deletion.

## Execution Log

### Work Performed

- W1, comparison: read on 2026-12-23. The repositories are not identical, so the
  Plan moves the code in steps instead of deleting it here. The Plan gives the
  reason for each of the 11 differences and names the files of each group.
- Review of the first draft, 2026-12-23: an independent read-only reviewer found that
  the Attester installer would break between the move and the removal, and that
  tests, gates and decisions of the other repository were missing. The Plan
  now pins and changes the installer in its own unit before the install.
- W2: PROD-ADR-0026 records D1, D2 and D6. It merged as `proposed` and the owner
  ordered it `accepted` on 2026-12-23.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0005 | draft | approved | #package-approval |
| SPEC-0005-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0005-TSK-0001 | draft | ready | #package-approval |
| SPEC-0005-TSK-0001 | ready | in-progress | #work-performed |

- W3, first step: pull request 55 of the plugin repository merged on 2026-12-23 as
  `0388b4d`. It proposes the matching decision, ADR-0031, and plans the move as
  SPEC-0079. No code moved.
- The handover moment: the owner approved on 2026-12-23 that the source changes hands
  for all files when the move merges there, and that the validator and the contract
  fixtures are licensed under MIT too. The order was "위 1~3을 승인하는 것으로 기록해".
  PROD-ADR-0026 states both now.

### Blockers and Decisions

- W3 waits for the plugin repository to accept the change under its own rules.
- On 2026-12-23 the facts of the Plan were read again: the plugin repository has one
  later commit, `7b86687`, which touches no moved file, and the workload here still
  has 114 files. Three of them changed text about a Blog-data branch.

## Verification Evidence

### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001 | W1 | observation | `d7bc39f` here and `0dff017` in `buenhyden/hermes-producer-plugin` | Git blob hashes and file names | - | - | PASS | This Task: 114 files, 15 identical, 11 different, 88 absent; every file is in one group that the Plan names | true | - |

### Resolution Links

None: no row resolves an earlier failure.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0002 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0003 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0004 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0005 | undecided | pending | - | - | - | @buenhyden | - |

### Remaining Conditions

Every work unit after W2.

## Handoff

### Promotion Receipt

None yet. The Plan's Promotion Map names the durable owners.

### Next Owner

The writer of W3, in the plugin repository.
