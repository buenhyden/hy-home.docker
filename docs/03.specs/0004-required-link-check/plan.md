---
title: "Required Link Check Plan"
version: 0.1.0
type: sdlc/plan
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-23"
layer: specs
artifact_id: "SPEC-0004-PLAN-0001"
parent_ids:
- "SPEC-0004"
created: "2026-12-23"
---

# Required Link Check Plan

## Overview

### Outcome

This Plan delivers [SPEC-0004](spec.md) in two work units: the gate change and
the policies that describe it.

### Constraints

Facts: the changed scope of the link check includes the documents that link to
a changed path. A hosted job's time limit must cover the sum of its leaf limits,
so the link leaf gets 5 minutes instead of 15 and the job limit stays.

Authority: @buenhyden approved the plan on 2026-12-23, naming the move of the
link check to a required check and the change of VALIDATION-ROUTING-R36. No
remote setting changes.

## Dependencies

### Prerequisites

The required context `candidate-quality` and the `candidate-documents` job.

### Shared Resources

`.github/workflow-contract.yml` and `0004-validation-routing.md`. One writer
changes both, W1 before W2.

## Work Breakdown

### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | One hosted link gate selected by every change | None | SPEC-0004-TSK-0001 | `.github/workflow-contract.yml`, `scripts/validation/ci_gate_runner.py`, `scripts/lib/gate/ci_gate_contract.py`, `scripts/lib/document_governance/links.py`, their tests | AC-0001, AC-0002 | CHK-0001, CHK-0002, CHK-0003 |
| W2 | Policies and guides that state the new place | W1 | SPEC-0004-TSK-0001 | `docs/00.workspace/`, `docs/99.templates/01.contracts/reference-adoption.json`, `.agents/knowledge/verification-surface-map.md`, RUN-0004, `README.md`, `scripts/README.md`, `tests/README.md` | AC-0003 | CHK-0002 |

### Dependency Edges

W1 changes the tests first, then the contract. W2 follows the result of W1. To
roll back, revert the pull request; the gate returns to the local lane with its
policy text.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Broken links are found | Staged breakage in a separate checkout | Local run | W1 | Exit code and finding |
| CHK-0002 | Contract, selection and document statements agree | Gate, metadata and link checks | Models the hosted plan | W1, W2 | Test and check results |
| CHK-0003 | The hosted job ran the gate | The pull request | One observed run | Before acceptance | Workflow run |

### Evidence Plan

The author runs CHK-0001 and CHK-0002 before the push. The pull request
produces CHK-0003. The change is high-risk because it alters a required check,
so an independent reviewer reads the final diff. A failed check stops the work.

## Promotion Map

### Durable Owners

[Validation routing](../../00.workspace/04.quality/0004-validation-routing.md)
owns where the link check runs, and the workflow contract owns its selection.

### Consumer Updates

W2 updates the policies that name the gate. SPEC-0004-TSK-0001 records the
Promotion Receipt.
