---
title: "Drive Briefing Rounds Plan"
version: 0.1.9
type: sdlc/plan
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-25"
layer: specs
artifact_id: "SPEC-0007-PLAN-0001"
parent_ids:
- "SPEC-0007"
created: "2026-12-24"
---

# Drive Briefing Rounds Plan

## Overview

### Outcome

This Plan delivers [SPEC-0007](spec.md) in work units: the source with its
tests, the start of the business tracker, the reading of the month tabs, the
start of the other three trackers, the jobs and the money tracker, their start, the email as a
report, and its start.

### Constraints

Facts, read on 2026-12-24: the business tracker has a log tab with a total row at
its end. The two news trackers and the email tracker have none, but every row of
their month tabs names the date, the slot, the range and the report. The general mail flow and its account budget are live.

Authority: on 2026-12-24 @buenhyden ordered the Spec and the implementation up to
the point before the commit. The later approval of W2 is recorded in the
[Task](01.tasks/tsk-0001-drive-briefing-rounds.md#package-approval).

SPEC-0005 keeps the Hermes source in this repository unchanged until its removal;
this Plan does not touch that folder.

## Dependencies

### Prerequisites

None for W1, W3 and W5. W2, W4 and W6 need a service account with viewer access to each
tracker, its spreadsheet ID in the ledger, and the chats.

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
| W2 | The business tracker runs on the host | W1 | SPEC-0007-TSK-0001 | The running n8n and its database, by the owner | AC-0001, AC-0002, AC-0003, AC-0004 | CHK-0004 |
| W3 | Rounds from the month tabs, the report link, the email briefing and the spreadsheet of a year | W1 | SPEC-0007-TSK-0001 | The write scope of W1 without the backup | AC-0001, AC-0002, AC-0003, AC-0004 | CHK-0001, CHK-0002 |
| W4 | The other three trackers run on the host | W2, W3 | SPEC-0007-TSK-0001 | The running n8n and its database, by the owner | AC-0001, AC-0002, AC-0003, AC-0004 | CHK-0004 |
| W5 | The jobs and the money tracker, no trigger, the month start, and rounds without items | W3 | SPEC-0007-TSK-0001 | The write scope of W3 | AC-0001, AC-0002, AC-0003, AC-0004 | CHK-0001, CHK-0002 |
| W6 | W5 runs on the host, and the two trackers are switched on | W4, W5 | SPEC-0007-TSK-0001 | The running n8n and its database, by the owner | AC-0001, AC-0002, AC-0003, AC-0004 | CHK-0004 |
| W7 | The email as a report, with a page beside the text | W5 | SPEC-0007-TSK-0001 | The write scope of W3, `infra/07-workflow/n8n/workloads/general-mail/` and `infra/07-workflow/n8n/workloads/infra-status-mail/` | AC-0001, AC-0004 | CHK-0001 |
| W8 | W7 runs on the host | W6, W7 | SPEC-0007-TSK-0001 | The running n8n, by the owner | AC-0001 | CHK-0004 |
| W9 | A summary template for Telegram, a full template for the email, and an alert about emails that did not go out | W7 | SPEC-0007-TSK-0001 | The write scope of W7, `infra/07-workflow/n8n/workloads/error-alert/` and `infra/07-workflow/n8n/workloads/message_templates.py` | AC-0001, AC-0003, AC-0004 | CHK-0001, CHK-0002 |
| W10 | W9 runs on the host | W8, W9 | SPEC-0007-TSK-0001 | The running n8n and its database, by the owner | AC-0001, AC-0003 | CHK-0004 |
| W11 | The morning round comes from the common round log when the own log lacks it | W9 | SPEC-0007-TSK-0001 | `infra/07-workflow/n8n/workloads/drive-briefing/` | AC-0001, AC-0003 | CHK-0001, CHK-0002 |
| W12 | Slack takes an alert that Telegram did not take, and Prometheus tells a flow that does not run | W9 | SPEC-0007-TSK-0001 | The write scope of W9, `infra/06-observability/prometheus/config/alert_rules/` | AC-0003 | CHK-0001 |
| W13 | The month tabs are named `01` to `12` from 2027 on, in the same spreadsheet | W9 | SPEC-0007-TSK-0001 | `infra/07-workflow/n8n/workloads/drive-briefing/`, `tests/validation/` | AC-0001 | CHK-0002 |
| W14 | W11, W12 and W13 run on the host before 2027-01-01 | W10, W11, W12, W13 | SPEC-0007-TSK-0001 | The running n8n and its database, by the owner | AC-0001, AC-0003 | CHK-0004 |
| W15 | Both names of a slot are read, and an absence is checked at 10:00, 14:00 and 20:00, the jobs at 08:45 too | W11 | SPEC-0007-TSK-0001 | `infra/07-workflow/n8n/workloads/drive-briefing/`, `tests/validation/` | AC-0001, AC-0003 | CHK-0001 |
| W16 | W15 runs on the host before the trackers rename a slot | W14, W15 | SPEC-0007-TSK-0001 | The running n8n, by the owner | AC-0001, AC-0003 | CHK-0004 |
| W17 | An extra run of the business tracker is briefed once, headed with its key | W15 | SPEC-0007-TSK-0001 | `infra/07-workflow/n8n/workloads/drive-briefing/`, `tests/validation/` | AC-0001, AC-0002 | CHK-0001, CHK-0002 |
| W18 | W17 runs on the host, and the extra runs from before it stay unsent | W16, W17 | SPEC-0007-TSK-0001 | The running n8n and its database, by the owner | AC-0001, AC-0002 | CHK-0004 |

### Dependency Edges

W1 merges first. W2 follows the workload README. W3 merges before W4, and
W5 before W6. In W4 and W6 the ledger is applied before the flows, because the flow
that runs works with both. W6 should be done before 2026-12-31 for the month start. To roll back, deactivate both
flows; the ledger can stay, and it prevents a repeated send later.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Flow contract and logic | Unit tests | No outside service | W1, W3, W5, W7, W9, W11, W15, W17, W12 (with the rule cases of promtool) | Test result |
| CHK-0002 | Ledger rules | A throwaway PostgreSQL | No real database | W1, W3, W5, W9, W11, W13, W17 | Test result |
| CHK-0003 | The backup leaves the ID out | Unit test | Publishes nothing | W1 | Test result |
| CHK-0004 | Real rounds and alerts | The running n8n | One host | W2, W4, W6, W8, W10, W14, W16, W18 | Observation rows |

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
