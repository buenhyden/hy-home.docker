---
title: "Drive Briefing Rounds"
version: 0.1.2
type: sdlc/spec
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-24"
layer: specs
artifact_id: "SPEC-0007"
parent_ids:
- "REQ-0008"
created: "2026-12-24"
---

# Drive Briefing Rounds

## Overview

### Goal

Scheduled agents write their collected news and business ideas into spreadsheets
of the owner. Nobody is told when a round is finished, and a round that never ran
looks like a quiet day. This Spec sends a briefing for each new round and an alert
for a missing one, in support of
[REQ-0008](../../01.requirements/0008-workflow.md) FR-0003.

### Consumers

- @buenhyden, who reads the briefings and the alerts.
- [RUN-0053](../../05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md),
  which follows the open owner steps.

## Scope

### In Scope

1. An n8n flow that finds new rounds in four trackers and sends each one by email
   and Telegram, headed as unchecked.
2. An n8n flow that reports a scheduled round without a row.
3. A ledger that keeps each round, its first snapshot and its delivery state.
4. The workflow backup leaves out the ID of a private spreadsheet.

### Out of Scope

- Handing a round to the Blog-data Gateway, a second Attester and its key. The
  owner put this on hold; it needs a quote column that no tracker has.
- An alert for quarantined Gateway reports.
- Turning off the Hermes research delivery.
- Import, credentials and activation in the running n8n. They are owner steps.
- Any change to the spreadsheets.

## Behavior Contract

### Inputs and Outputs

Input: the tabs of each tracker, read as a service account that has viewer access.
Every ten minutes in the day the flow reads them whole and asks the ledger what is
new. The business tracker has a log tab whose row is written last, and a trigger on
it that is only a signal: it returns the last rows, which is a total row, and it
moves on even when the run fails. The two news trackers and the email tracker have
no log. Their rounds are the rows of the month tab that share a date and a slot.
Such a round is written when its number of rows has rested for five minutes and
every row names the report. Without a report it is sent an hour after it was first
seen, and the text says so.

A round is a job, a date and a slot, and it exists once. The jobs are
`drive-world-news-briefing`, `drive-it-news-briefing`,
`drive-business-ideas-briefing` and `drive-email-dev`. Custom-range, audit and total
rows are no round. The spreadsheet of a later year can be entered ahead.

Output: one email through the general mail ledger and one Telegram message to the
chat of the job. Both start with a warning that nothing was checked, list whole
items only and say how many are left out. Above the items stands the link to the
analysis report of the round, except for the business tracker. Its text is not read.

### Failure Behavior

- The rounds found at the first successful read are history. They, rounds whose rows
  are all marked as backfill and rounds older than yesterday are recorded and never
  sent. An empty round of the business log is recorded too. An empty or a marked one
  gives way to later rows of the same round that are neither.
- A tab that cannot be read, or whose columns changed, fails the run after the
  other trackers are done. It is never taken for a day without rounds. So does a
  recent row with an impossible date or an unknown slot.
- A round whose rows are not there yet is tried again and closed after 26 hours.
- Until the first round of a month there is no month tab, so the runs fail. Rows
  of the last day that are written after the last run of that day are never read.
- The first snapshot stays, because the business tracker overwrites its rows.
- A definite Telegram failure is repeated up to three times. An unclear result is
  never repeated, so a message can be lost but is not sent twice.
- While the Telegram channel is held or a chat is not enabled, nothing is claimed,
  and the email still goes out. A round older than 48 hours is not sent any more.
- An absence is told once. An alert that failed or was held is tried again at the
  next check of the same day, and a failed or unclear send fails the run. An alert
  that is still held after the check at 20:00 is lost. For the
  business and the email tracker only the morning round is watched. The trackers
  write no row for a round without items, so the alert says that this can be the
  reason.

## Acceptance Criteria

### Criteria

- **AC-0001**: A new round in a tracker gives exactly one email and one Telegram
  message, both headed as unchecked, also when runs overlap or repeat.
- **AC-0002**: History, backfills and empty rounds are recorded and never sent.
- **AC-0003**: A scheduled round without a row and an unreadable tracker each
  give one Telegram alert at 10:00, 14:00 or 20:00 KST, and a complete day gives
  none.
- **AC-0004**: No spreadsheet ID, address, token or credential is in this
  repository or in the workflow backup, and the flows can only read the sheets.

### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Flow contract, round detection, texts and absence rules | Unit tests with synthetic rows | No Google, Telegram or SMTP | The flows change | Test result |
| CHK-0002 | Ledger rules | A throwaway PostgreSQL without a network | No real database | The ledger changes | Test result |
| CHK-0003 | The backup leaves the ID out | Unit test with a local remote | Publishes nothing | The backup script changes | Test result |
| CHK-0004 | Real rounds and alerts | The running n8n after the owner's import | One host | After the activation | Observation rows |
