---
title: "Vault Export Relay Plan"
version: 0.1.0
type: sdlc/plan
status: draft
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-25"
layer: specs
artifact_id: "SPEC-0008-PLAN-0001"
parent_ids:
- "SPEC-0008"
created: "2026-12-25"
---

# Vault Export Relay Plan

## Overview

### Outcome

This Plan delivers [SPEC-0008](spec.md) in three work units: the source, the start on
the host, and the alerts with the handover to the receiver app.

### Constraints

Facts, read on 2026-12-25: the running Gateway image has none of the three routes and
refuses a setting with an unknown scope. The contract is a draft in the blog-data
repository, and its decision is not accepted yet. The present Windows receiver still
sends the run signal.

## Dependencies

### Prerequisites

- W1: none.
- W2: an accepted decision and a tagged commit of blog-data; the export script; the
  Drive API switched on; the export folder shared with the service account as a viewer.
- W3: that image, and the installed app. Its metrics are
  `blog_ingestion_drive_exports` and `blog_ingestion_drive_export_oldest_age_seconds`,
  both with `state="waiting"` or `state="held"`, and they are 0 when nothing waits.

### Shared Resources

- The Gateway also takes the mail. Its new database schema cannot be opened by the old
  image, so a backup comes first and the mail is checked afterwards.
- The Telegram channel switch and the chat `drive-missing` of the briefings.

## Work Breakdown

### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Flows, setting table, routes, tests and README | None | SPEC-0008-TSK-0001 | `infra/07-workflow/n8n/workloads/vault-export-relay/`, `infra/07-workflow/n8n/workloads/blog-gateway/`, `infra/01-gateway/traefik/dynamic/`, the gate contract, RUN-0053 | AC-0001, AC-0002, AC-0003, AC-0005 | CHK-0001, CHK-0002 |
| W2 | New image, scopes and tokens; the relay runs | W1 | SPEC-0008-TSK-0001 | The Compose image pin, and the running Gateway and n8n by the owner | AC-0001, AC-0002, AC-0003 | CHK-0004 |
| W3 | Receiver alerts tied to waiting reports, then the handover | W2 | SPEC-0008-TSK-0001 | `infra/06-observability/prometheus/`, RUN-0040 | AC-0004 | CHK-0003, CHK-0004 |

### Dependency Edges

W1 can merge before the image: the two routes then lead to a 404 of the Gateway, and
the flows stay inactive. In W2 the order is backup, image, scopes, tokens, alert flow,
relay. The planned scopes move to `gateway_route_producers` only when the new image
runs; the present one would not start with them, and the mail would stop too. W3 comes before the app writes its first real note, and the present receiver
stops before that note, because only one receiver may send the run signal.

To roll back, deactivate the relay. The image goes back only together with the backup
from before the change.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Flow contract and logic | Unit tests | No outside service | W1 | Test result |
| CHK-0002 | Routes and producers | Unit tests | No running service | W1 | Test result |
| CHK-0003 | The alert rules | `promtool` | No real Prometheus | W3 | Test result |
| CHK-0004 | Real reports and alerts | The running services | One host | W2, W3 | Observation rows |

### Evidence Plan

The author runs CHK-0001 and CHK-0002 before the commit, and the hosted gate repeats
them. W1 opens routes and passes on private text, so an independent review reads the
change before the merge.

## Promotion Map

### Durable Owners

The workload README owns the relay and the owner steps, the Gateway README the
producers and routes, and RUN-0053 the open conditions.

### Consumer Updates

W1 updates all three. SPEC-0008-TSK-0001 records the Promotion Receipt.
