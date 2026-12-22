---
title: "Postflight Routing"
version: "2.1.2"
type: "governance/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Postflight Routing
  layer: agent
updated: "2026-12-22"
---

# Postflight Routing

## Purpose and Scope

### Objective

Route completion verification to the actual changed authority surface.

#### Authority

This policy is the canonical owner of completion verification routing for changed authority surfaces under [bootstrap precedence](bootstrap.md#authority-and-precedence).

### Applies To

Completion verification selected for the changed canonical and protected surfaces.

#### Exclusions

None: this document states no exclusion.

## Rules

### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POSTFLIGHT-CHECKLIST-R1 | Completion of a change | Required: record completion evidence in the co-located Stage 03 Task, or in the change description when no Spec applies | none | Task or change description |
| POSTFLIGHT-CHECKLIST-R2 | Completion of a change | Required: treat Git history as the recovery boundary for the change itself; take retired document content from the current owner that holds what is kept or from an explicit recovery artifact the Task names | none | none |
| POSTFLIGHT-CHECKLIST-R3 | Always | Forbidden: creating a second handoff or progress authority | none | none |
| POSTFLIGHT-CHECKLIST-R4 | Approved all-files gate | Required: leave direct pre-commit prohibition and every wrapper condition to [validation routing](../../docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary) | none | none |
| POSTFLIGHT-CHECKLIST-R5 | Approved all-files gate | Required: postflight records only the concise result and hook-managed fallout | none | none |

Completion evidence belongs in the co-located Stage 03 Task, or in the change
description when no Spec applies. Git history is the
recovery boundary for the change itself; retired document content comes from
the current owner that holds what is kept or from an explicit recovery artifact
the Task names. Do not create a second handoff or progress authority.

For an approved all-files gate, [validation routing](../../docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary)
owns direct pre-commit prohibition and every wrapper condition. Postflight
records only the concise result and hook-managed fallout; the controlled wrapper
reports exit 20 for unexpected paths. The completion checks follow
[task checklists](../../docs/00.workspace/04.quality/0003-task-checklists.md#before-completion),
and removing a retired document follows the
[retirement preconditions](../../docs/00.workspace/03.process/0003-documentation-protocol.md#retirement-preconditions).

### Exceptions

#### Exception Conditions

No exception is granted here; a separately authorized operation follows [Approval boundaries](../../docs/00.workspace/04.quality/0001-approval-boundaries.md).

#### Approval and Review

None: no exception exists to approve.

## Enforcement

### Mechanisms

`docs/00.workspace/04.quality/0003-task-checklists.md` is the completion authority. Apply only validators mapped
to the changed canonical source and protected surface. For provider projections,
run the agent governance contract and renderer check; write mode is used only through
the registered renderer.

### Limits

Postflight routes to other owners and ties no check to any rule in Requirements.

- Evidence placement and handoff authority (R1-R3): no check is named.
- All-files gate (R4-R5): no check is named.
- Rules stated under Enforcement (Mechanisms) are outside this table.

## Ownership

### Owner

`@buenhyden` approves changes; `rules-engineer` reviews them ([approval boundaries](../../docs/00.workspace/04.quality/0001-approval-boundaries.md#authorization-source-and-records)).

### Review Triggers

Changes land in place with Task evidence; related documents:

- [Task checklists](../../docs/00.workspace/04.quality/0003-task-checklists.md)
- [Validation routing](../../docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary)
- [Documentation protocol](../../docs/00.workspace/03.process/0003-documentation-protocol.md)
- [Provider registry](providers/registry.yaml)
