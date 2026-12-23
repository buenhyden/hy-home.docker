---
title: "Drive Briefing Rounds Plan"
version: 0.1.1
type: sdlc/plan
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-24"
layer: specs
artifact_id: "SPEC-0007-PLAN-0001"
parent_ids:
- "SPEC-0007"
created: "2026-12-24"
---

# Drive Briefing Rounds Plan

## Overview

### Outcome

This Plan delivers [SPEC-0007](spec.md) in two work units: the source with its
tests, and the operation that the owner starts.

### Constraints

Facts, read on 2026-12-24: the business tracker has a log tab with a total row at
its end. The two news trackers have no log tab yet, so their rounds start only
after the owner adds one. The general mail flow and its account budget are live.

Authority: on 2026-12-24 @buenhyden ordered the Spec and the implementation up to
the point before the commit. The later approval of W2 is recorded in the
[Task](01.tasks/tsk-0001-drive-briefing-rounds.md#package-approval).

SPEC-0005 keeps the Hermes source in this repository unchanged until its removal;
this Plan does not touch that folder.

## Dependencies

### Prerequisites

None for W1. W2 needs a service account with viewer access to each tracker, a log
tab in both news trackers whose row is written last, and the chats.

### Shared Resources

- The general mail ledger and its account budget. No change to its schema.
- The Telegram channel switch and chat table of the research mail ledger. Drive
  rounds are not put into its delivery ledger, because the research flows derive
  their cursor from it.
- The workflow backup script.

## Work Breakdown

### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Flows, ledger, tests, backup redaction and README | None | SPEC-0007-TSK-0001 | `infra/07-workflow/n8n/workloads/drive-briefing/`, `infra/07-workflow/n8n/backup/`, the gate contract, RUN-0053 | AC-0001, AC-0002, AC-0003, AC-0004 | CHK-0001, CHK-0002, CHK-0003 |
| W2 | The flows run on the host | W1 | SPEC-0007-TSK-0001 | The running n8n and its database, by the owner | AC-0001, AC-0002, AC-0003, AC-0004 | CHK-0004 |

### Dependency Edges

W1 merges first. W2 follows the workload README. To roll back, deactivate both
flows; the ledger can stay, and it prevents a repeated send later.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Flow contract and logic | Unit tests | No outside service | W1 | Test result |
| CHK-0002 | Ledger rules | A throwaway PostgreSQL | No real database | W1 | Test result |
| CHK-0003 | The backup leaves the ID out | Unit test | Publishes nothing | W1 | Test result |
| CHK-0004 | Real rounds and alerts | The running n8n | One host | W2 | Observation rows |

### Evidence Plan

The author runs CHK-0001 to CHK-0003 before the commit, and the hosted gate repeats
CHK-0001 and CHK-0003. The flows send data to outside services, so an independent
review reads the change before the merge.

## Promotion Map

### Durable Owners

The workload README owns the interface and the owner steps, and RUN-0053 the open
conditions.

### Consumer Updates

W1 updates both. SPEC-0007-TSK-0001 records the Promotion Receipt.
