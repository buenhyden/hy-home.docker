---
title: "Template Feedback Plan"
version: 0.1.0
type: sdlc/plan
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: specs
artifact_id: "SPEC-0010-PLAN-0001"
parent_ids:
- "SPEC-0010"
created: "2026-12-31"
---

# Template Feedback Plan

## Overview

### Outcome

This Plan delivers [SPEC-0010](spec.md) in two work units: the skill with its wiring, and the
first report.

### Constraints

The owner asked for the skill on 2026-12-31, to come after the architecture move and to stay
inside its own folder. The repository is public. Nothing private from the template enters it.

## Dependencies

### Prerequisites

- W1: none.
- W2: the merge of W1, the owner's `on --unnamed` in the main checkout of server A, and the
  right to register issues in the template's repository.

### Shared Resources

The session-start hook, the gate contract and the Provider Registry are shared with other
work. W1 changes them in one change.

## Work Breakdown

### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | The skill, its tests and its wiring | None | SPEC-0010-TSK-0001 | `.agents/`, the generated adapters, `scripts/`, `tests/`, `.github/workflow-contract.yml`, `.gitignore`, the harness maintenance guide, `docs/99.templates/registry.json`, `docs/03.specs/README.md`, this package | AC-0001, AC-0002 | CHK-0001, CHK-0002, CHK-0003 |
| W2 | The first report | W1 | SPEC-0010-TSK-0001 | The ignored local note; issues in the template's repository | AC-0003 | CHK-0004 |

### Dependency Edges

W1 merges first. It changes nothing on a host, and the reports stay undecided until the
owner switches them on. To roll back, the owner runs `off`, or W1 is reverted.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Script behavior | Skill tests | No real template | W1 | Test result |
| CHK-0002 | Session start | Hook test | No native delivery | W1 | Test result |
| CHK-0003 | Allow lists and contract | Tracked files | No runtime | W1 | Test result |
| CHK-0004 | Real report | One run | One computer | W2 | Observation row |

### Evidence Plan

The author runs CHK-0001 to CHK-0003 before the commit. The hosted gates repeat them on the
pull request. An independent review reads W1 before the merge. A required check that fails
stops the merge.

## Promotion Map

### Durable Owners

The skill folder owns the procedure and the project facts. The harness maintenance guide
names the skill.

### Consumer Updates

W1 updates both. SPEC-0010-TSK-0001 records the Promotion Receipt.
