---
title: "Vault Export Relay Plan"
version: 0.1.5
type: sdlc/plan
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-26"
layer: specs
artifact_id: "SPEC-0008-PLAN-0001"
parent_ids:
- "SPEC-0008"
created: "2026-12-25"
---

# Vault Export Relay Plan

## Overview

### Outcome

This Plan delivers [SPEC-0008](spec.md) in four work units: the first source, its
change to the round ledger, the start on the host, and the alerts with the handover to
the receiver app.

### Constraints

Facts, read on 2026-12-25: the Gateway image that ran until 18:19 KST had none of the three
routes and refused a setting with an unknown scope. The decision PROD-ADR-0108 of blog-data is
accepted, but the owner then replaced the exported files by the documents themselves.
The tag `ingestion-gateway-02017c2d1f` still takes the earlier request, so it is not
used. The tag `ingestion-gateway-a864437219` takes the new one, but a repeat deletes the waiting
first report there. The tag `ingestion-gateway-a7be17e694` keeps both, so the relay needs it. Three trackers have the
round log so far: business, jobs and money. The present Windows receiver still
sends the run signal.

## Dependencies

### Prerequisites

- W1 and W4: none. W4 follows W7 of SPEC-0007, whose files it changes.
- W2: a tag of blog-data with B14 and B15; the Drive API switched on; the folders with
  the reports shared with the service account as a viewer; a read-only credential.
- W3: that image, and the installed app. Its metrics are
  `blog_ingestion_drive_exports` and `blog_ingestion_drive_export_oldest_age_seconds`,
  both with `state="waiting"` or `state="held"`, and they are 0 when nothing waits.

### Shared Resources

- The Gateway also takes the mail, so a backup comes first and the mail is checked
  afterwards. The database schema stays 7 in the tag that was read; it is read again in
  the next one.
- The ledger of the briefings. The relay has a table of its own there, and the briefing
  email takes the line about the vault from it.
- The Telegram channel switch and the chat `drive-missing` of the briefings.

## Work Breakdown

### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Flows, setting table, routes, tests and README | None | SPEC-0008-TSK-0001 | `infra/07-workflow/n8n/workloads/vault-export-relay/`, `infra/07-workflow/n8n/workloads/blog-gateway/`, `infra/01-gateway/traefik/dynamic/`, the gate contract, RUN-0053 | AC-0001, AC-0002, AC-0003, AC-0005 | CHK-0001, CHK-0002 |
| W4 | The relay reads the round ledger; the shared error alert; the absence times | W1 | SPEC-0008-TSK-0001 | `infra/07-workflow/n8n/workloads/vault-export-relay/`, `infra/07-workflow/n8n/workloads/error-alert/`, `infra/07-workflow/n8n/workloads/drive-briefing/`, the gate contract, RUN-0053 | AC-0001, AC-0002, AC-0005 | CHK-0001 |
| W5 | Each repeat is sent beside its round; the checks of row, folder and run ID; the vault line in the briefing email | W4 | SPEC-0008-TSK-0001 | `infra/07-workflow/n8n/workloads/vault-export-relay/`, `infra/07-workflow/n8n/workloads/drive-briefing/`, `tests/validation/` | AC-0001, AC-0002, AC-0006 | CHK-0001 |
| W6 | The three backup values of the receiver pass Alloy and stand in the vault line | W5 | SPEC-0008-TSK-0001 | `infra/06-observability/alloy/`, `infra/07-workflow/n8n/workloads/vault-export-relay/`, `infra/07-workflow/n8n/workloads/drive-briefing/`, `tests/validation/` | AC-0007 | CHK-0001 |
| W2 | New image, scopes and tokens; the relay runs | W5 | SPEC-0008-TSK-0001 | The Compose image pin, and the running Gateway and n8n by the owner | AC-0001, AC-0002, AC-0003 | CHK-0004 |
| W3 | Receiver alerts tied to waiting reports, then the handover | W2 | SPEC-0008-TSK-0001 | `infra/06-observability/prometheus/`, RUN-0040 | AC-0004 | CHK-0003, CHK-0004 |

### Dependency Edges

W1 can merge before the image: the two routes then lead to a 404 of the Gateway, and
the flows stay inactive. In W2 the order is backup, image, scopes, tokens, relay. The
ledger, the error alert and the two briefing flows go live before W2, in this order,
because the flows name the alert. The planned scopes move to `gateway_route_producers` only when the new image
runs; the present one would not start with them, and the mail would stop too. W3 comes before the app writes its first real note, and the present receiver
stops before that note, because only one receiver may send the run signal.

To roll back, switch the relay off in `drive_briefing.relay`. That comes before
any earlier image, because a repeat deletes a waiting first report there. The three scopes
and their tokens leave the setting only for an image from before `ingestion-gateway-a864437219`,
because it refuses them.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Flow contract and logic | Unit tests | No outside service | W1, W4, W5, W6 | Test result |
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
