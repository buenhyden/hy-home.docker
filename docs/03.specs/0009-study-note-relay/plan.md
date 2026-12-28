---
title: "Study Note Relay Plan"
version: 0.1.0
type: sdlc/plan
status: draft
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-29"
layer: specs
artifact_id: "SPEC-0009-PLAN-0001"
parent_ids:
- "SPEC-0009"
created: "2026-12-29"
---

# Study Note Relay Plan

## Overview

### Outcome

This Plan delivers [SPEC-0009](spec.md) in two work units: the source, and the start on
the host.

### Constraints

Facts, read on 2026-12-29: the Gateway runs the tag `ingestion-gateway-c67ef7102c`, which has
the queue, and it is empty. The three scopes of the producer `drive-export` cover the study
notes too, so no new token is needed. No study tracker has the tab `노트 목록` yet; blog-data
expects the tabs and the first line of the documents in January 2027.

The flow shares the generator and most nodes with the relay of the reports, but no table,
so a fault of one does not stop the other.

## Dependencies

### Prerequisites

- W1: none.
- W2: the tab `노트 목록` and the first line `run_id:` in Drive; the trackers and the folders with
  the documents shared with the service account as a viewer; the Google Sheets API switched
  on; the word of blog-data that the receiver is ready.

### Shared Resources

- The read-only Google credential, the `drive_submit` token and the error alert of SPEC-0008.
- The database `research_mail`, where the ledger is a schema of its own.

## Work Breakdown

### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | The flow, its ledger, tests and README | None | SPEC-0009-TSK-0001 | `infra/07-workflow/n8n/workloads/vault-export-relay/`, `tests/validation/`, the gate contract, RUN-0053 | AC-0001, AC-0002, AC-0003, AC-0004, AC-0005 | CHK-0001, CHK-0002 |
| W2 | The relay runs for the four trackers | W1 | SPEC-0009-TSK-0001 | The running n8n and its database, by the owner | AC-0001, AC-0002, AC-0003 | CHK-0003 |

### Dependency Edges

W1 can merge at any time, because nothing applies it. In W2 the order is ledger, flow,
trackers. One tracker is enabled first, and the others follow when its notes stand in the
vault.

To roll back, set `enabled` to false in `study_note.source`. The notes in the queue stay.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Flow contract and logic | Unit tests | No outside service | W1 | Test result |
| CHK-0002 | The request fits the Gateway | The code of the Gateway | No running service | W1 | Test result |
| CHK-0003 | Real notes and alerts | The running services | One host | W2 | Observation rows |

### Evidence Plan

The author runs CHK-0001 and CHK-0002 before the commit, and the hosted gate repeats
CHK-0001 without the database. The flow passes on private text, so an independent review
reads it before W2.

## Promotion Map

### Durable Owners

The workload README owns the relay and the owner steps, and RUN-0053 the open conditions.

### Consumer Updates

W1 updates both. SPEC-0009-TSK-0001 records the Promotion Receipt.
