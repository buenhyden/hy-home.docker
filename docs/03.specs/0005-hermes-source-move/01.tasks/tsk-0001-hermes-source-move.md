---
title: "Hermes Source Move Task"
version: 0.1.0
type: sdlc/task
status: draft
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

This Task will execute W1 to W7 of [SPEC-0005-PLAN-0001](../plan.md).

### Inputs and Authority

Source: user. On 2026-12-23 @buenhyden asked for a plan to separate the Hermes
collection code, and for a plan of a complete move if it proved identical to the
plugin repository. The request covers the comparison and this draft. It does not
approve the Spec, the Plan or any change in the plugin repository or on a server.

## Execution Log

### Work Performed

- W1, comparison: read on 2026-12-23. The repositories are not identical, so the
  Plan moves the code in steps instead of deleting it here. The Plan gives the
  reason for each of the 11 differences and names the files of each group.
- Review of the first draft, 2026-12-23: an independent read-only reviewer found that
  the Attester installer would break between the move and the removal, and that
  tests, gates and decisions of the other repository were missing. The Plan
  now pins and changes the installer in its own unit before the install.

### Blockers and Decisions

W2 waits for the owner's decisions D1 to D5 in the Plan.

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

The five owner decisions, the approval of the Spec and Plan, and every work unit
after W1.

## Handoff

### Promotion Receipt

None yet. The Plan's Promotion Map names the durable owners.

### Next Owner

@buenhyden, to decide D1 to D5 and to approve or change this draft.
