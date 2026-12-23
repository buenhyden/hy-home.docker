---
title: "n8n Workflow Backup Plan"
version: 0.1.0
type: sdlc/plan
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-23"
layer: specs
artifact_id: "SPEC-0006-PLAN-0001"
parent_ids:
- "SPEC-0006"
created: "2026-12-23"
---

# n8n Workflow Backup Plan

## Overview

### Outcome

This Plan delivers [SPEC-0006](spec.md) in three work units: the source, the
install by the owner, and the cleanup of the old repository content.

### Constraints

Facts: `buenhyden/hy-home.n8n` is private, has no deploy key and holds workflows
of April 2026, among them unused templates that back up workflows and credentials.
The host already has `gitleaks` and a metrics folder that Prometheus reads.

Authority: on 2026-12-23 @buenhyden chose this repository as the target and
asked for the Spec and the implementation. The deploy key, the units and the
restore are the owner's steps.

## Dependencies

### Prerequisites

None for the source. The install needs the owner's GitHub login and `sudo`.

### Shared Resources

- The alert rule file and the metrics folder, which other jobs also use. The
  script writes one file of its own.
- `live/` in the private repository. Only the script writes there.

## Work Breakdown

### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Script, units, alerts, tests, policy and runbook | None | SPEC-0006-TSK-0001 | `infra/07-workflow/n8n/backup/`, the alert rules, the gate contract, POL-0053, RUN-0053 | AC-0002, AC-0003 | CHK-0001, CHK-0002 |
| W2 | The timer runs and one restore is done | W1 | SPEC-0006-TSK-0001 | Host units and the deploy key, by the owner | AC-0001, AC-0003, AC-0004 | CHK-0003, CHK-0004 |
| W3 | The unused backup templates are gone from the private repository | W1 | SPEC-0006-TSK-0001 | `buenhyden/hy-home.n8n` | AC-0002 | CHK-0003 |

### Dependency Edges

W1 merges first. W2 follows RUN-0053. W3 is a pull request in the private
repository. To roll back, disable the timer, delete the deploy key and revert the
pull request; the committed history can stay.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | The rules of the script | Unit tests | No real n8n | W1 | Test result |
| CHK-0002 | It reads the real n8n | A run against a local remote | Publishes nothing | W1 | Counts |
| CHK-0003 | Installed operation | Timer, journal, repository, alerts | One host | W2, W3 | Observation rows |
| CHK-0004 | Restore | One workflow | One workflow | W2 | Owner observation |

### Evidence Plan

The author runs CHK-0001 and CHK-0002 before the pull request, and the hosted
gate repeats CHK-0001. The change sends data to an outside service, so an
independent review with a security focus reads it before the merge.

## Promotion Map

### Durable Owners

POL-0053 R73 to R75 own the rules, RUN-0053 the procedure, and the n8n README
the interface.

### Consumer Updates

W1 updates all three. SPEC-0006-TSK-0001 records the Promotion Receipt.
