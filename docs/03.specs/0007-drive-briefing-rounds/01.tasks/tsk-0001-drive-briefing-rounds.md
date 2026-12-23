---
title: "Drive Briefing Rounds Task"
version: 0.1.0
type: sdlc/task
status: draft
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-24"
layer: specs
artifact_id: "SPEC-0007-TSK-0001"
parent_ids:
- "SPEC-0007-PLAN-0001"
created: "2026-12-24"
---

# Drive Briefing Rounds Task

## Scope

### Objective and Parent

This Task executes W1 and W2 of [SPEC-0007-PLAN-0001](../plan.md).

### Inputs and Authority

Source: user. On 2026-12-24 @buenhyden fixed the design (the trigger only as a
signal, a service account with viewer access, backfills recorded only, the morning
round of the business tracker watched, three job IDs, this folder) and ordered the
Spec and the implementation up to the point before the commit. Handing rounds to
the Gateway is on hold. After the report the user
ordered the commit and the pull request. No merge, import or activation is covered.

## Execution Log

### Work Performed

- W1: the flows, the ledger, the tests, the README and the registrations are
  written. The column names were compared with the four trackers by reading their
  first rows; the two news trackers have no log tab yet.
- W1: the workflow backup now replaces the spreadsheet ID of a Sheets node with the
  placeholder of the source, so the ID is not published and is no difference.
- W1, review: an independent review found no blocker and seven defects to fix, among
  them one impossible date or a cut emoji that would stop every tracker, a month
  tab failure that nobody would see, and an alert that was never repeated. All are
  fixed with tests. Reading the installed n8n 3.5.6 showed one more: its Sheets
  trigger takes no tab name, so the owner picks the tab after the import.
- W1, re-check: nine of the ten findings were closed. The open one (an old row with a
  bad date fails every run) and three small new ones are fixed with tests; only the
  author checked these last fixes.
- W1: the overlap test passed without the row lock at first. It was sharpened and
  now fails on a copy of the ledger without the lock.

### Blockers and Decisions

- The email goes through the general mail ledger and not through the research
  delivery ledger, because the research flows derive their cursor from the latter.
- The Google credential of n8n also asks for write scopes. Viewer access on each
  sheet is what keeps the flows read-only.

## Verification Evidence

### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001, AC-0002, AC-0003, AC-0004 | W1 | automated | The flows of this change | Python 3.12.3 unittest, Node.js | `python3 -m unittest tests.validation.test_n8n_drive_briefing` | 0 | PASS | This Task: 26 tests with synthetic rows; the five ledger tests are skipped here and belong to E02 | true | - |
| E02 | AC-0001, AC-0002, AC-0003 | W1 | automated | The ledger of this change | PostgreSQL 18.7 container without a network | `HYHOME_INTEGRATION=1 python3 -m unittest tests.validation.test_n8n_drive_briefing.LedgerSql` | 0 | PASS | This Task: 5 tests, run in one reused container with a clean schema for each test, because the disk of the host was saturated | true | - |
| E03 | AC-0004 | W1 | automated | The backup script of this change | Python 3.12.3 unittest | `python3 -m unittest tests.validation.test_n8n_workflow_backup` | 0 | PASS | This Task: 29 tests | true | - |
| E04 | AC-0001, AC-0002, AC-0003, AC-0004 | W2 | observation | Real rounds in the running n8n | Owner-run | - | - | NOT_RUN | Waits for the import by the owner | true | - |

### Resolution Links

E04 is open. No run in a real n8n engine has happened: the import, the Google
read and the Telegram send are first seen in W2.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0002 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0003 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0004 | undecided | pending | - | - | - | @buenhyden | - |

### Remaining Conditions

The approval of this package, W2, and the owner's acceptance.

## Handoff

### Promotion Receipt

Pending. The interface and the owner steps are already in the workload README, and
the open conditions in RUN-0053.

### Next Owner

@buenhyden, for the approval of the package and the steps of W2.
