---
title: "Process Standards Plan"
version: 0.1.0
type: sdlc/plan
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: specs
artifact_id: "SPEC-0011-PLAN-0001"
parent_ids:
- "SPEC-0011"
created: "2026-12-31"
---

# Process Standards Plan

## Overview

### Outcome

This Plan delivers [SPEC-0011](spec.md) in two work units, one pull request each.

### Constraints

Facts: `docs/02.architecture` holds no design document, so nothing is promoted before its
removal. The checker refuses `design.md` today. A Registry, schema or template change
needs an authorizing Spec and a test that fails first. The audit fixes that need no
standard are already merged.

Assumption: an identity space without a profile is accepted by the Registry checks. W2
proves it with a test before it removes a profile.

Authority: this Plan is approved. It grants no commit, push, merge or removal.

## Dependencies

### Prerequisites

The owner approves the Spec, this Plan and the requirement text, and decides the open
points in the Task.

### Shared Resources

`registry.json`, the documentation protocol and the SDLC are touched by both units. W2
starts after W1 is merged.

## Work Breakdown

### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Requirement text, design kind, flow statements, six answers, Design answers, this design in its own file | None | SPEC-0011-TSK-0001 | `docs/README.md`, `docs/01.requirements/`, `docs/00.workspace/`, one line each in the guides of `docs/02.architecture/`, `docs/99.templates/`, `docs/03.specs/`, `docs/05.operations/` guides, `.agents/`, `scripts/lib/`, `tests/` | AC-0001, AC-0002 | CHK-0001, CHK-0002 |
| W2 | Stage 02 and what depends on it removed | W1 | SPEC-0011-TSK-0001 | `docs/`, `labs/`, `.agents/` and the generated rule, `scripts/`, `tests/`, `.github/`, `README.md`; not the shared contract | AC-0003 | CHK-0003 |

### Dependency Edges

W1 leaves the folder in place and says that no new document enters it, so `main` states
one flow after each merge. In W1 the checker and its failing test come before the
documents that need them. W2 merges right after W1. Roll back W2 by reverting it; roll
back W1 only after W2 is reverted. Neither unit changes a host or a remote setting.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | A non-author answers the six questions of AC-0001 | The merged W1 tree | One reader | W1 | Review record |
| CHK-0002 | `test_spec_packages` and `test_registry`, failing case first | Checker tests | Not the quality of a design | W1 | Test result |
| CHK-0003 | `check-document-links.py --mode all`, `check-document-metadata.py --mode check-changed`, `check-document-corpus-lifecycle.py`, the affected test modules and a `git grep` for Stage 02 | Tracked tree | No runtime | W1, W2 | Commands and exit codes |

### Evidence Plan

The author runs the unit's checks before the commit, and the hosted gates repeat them. A
reviewer who did not write a unit reads it before the merge. A failed required check or a
missing approval stops the unit.

## Promotion Map

### Durable Owners

| Meaning | Owner |
| --- | --- |
| Design placement with its reason and rejected choices (DEC-0001 to DEC-0003), Design answer, promotion, and the answers to F4, F5, F6 and F11 | `docs/00.workspace/03.process/0003-documentation-protocol.md` |
| Flow, approval of a design, and the answers to F1 and F3 | `docs/00.workspace/03.process/0006-sdlc.md` |
| Design parent and package-to-package citation | `docs/00.workspace/03.process/0001-document-relations.md` |
| Current structure of the document lifecycle | `docs/00.workspace/02.architecture/01.descriptions/0002-document-lifecycle-governance.md` |

### Consumer Updates

W1 and W2 update the consumers in the Spec table. A reviewer who did not write it
compares the design with the new owners before the package completes. SPEC-0011-TSK-0001
records the Promotion Receipt.
