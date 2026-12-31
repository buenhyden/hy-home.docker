---
title: "Drive Briefing Rounds"
version: 0.1.13
type: sdlc/spec
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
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
[REQ-0008](../../01.requirements/0008-workflow.md) FR-0006.

#### Design

None: this was built before the Design answer existed; its flows and its ledger are
contracted in this Spec.

### Consumers

- @buenhyden, who reads the briefings and the alerts.
- [RUN-0053](../../05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md),
  which follows the open owner steps.

## Scope

### In Scope

1. An n8n flow that finds new rounds in six trackers and sends each one by email
   and Telegram, headed as unchecked.
2. An n8n flow that reports a scheduled round without a row.
3. A ledger that keeps each round, its first snapshot and its delivery state.
4. The workflow backup leaves out the ID of a private spreadsheet.

### Out of Scope

- Storing the reports. A receiver of the Blog-data repository takes them from Drive.
- Turning off the Hermes research delivery.
- Judging every round from the common round log alone. Each tracker is read from the tabs
  it has. The common log adds a round of the jobs, the money and the business tracker on a
  day whose morning round their own log lacks at 09:00, and names the report for the
  report relay (`vault-export-relay`).
- Import, credentials and activation in the running n8n. They are owner steps.
- Any change to the spreadsheets.

## Behavior Contract

### Inputs and Outputs

Input: the tabs of each tracker, read as a service account that has viewer access.
Every ten minutes in the hours after the rounds, and at 23:05 and 23:15, the flow reads them
whole and asks the ledger what is
new. The business, the jobs and the money tracker have a log tab whose row is written
last. The two news trackers and the email tracker have
no log. Their rounds are the rows of the month tab that share a date and a slot.
The month tab is `2026-12` for that month and `01` to `12` from 2027-01-01 on. Each
tracker keeps one spreadsheet, so a tab is used again the next year; the dates of the
rows tell the years apart.
Such a round is written when its number of rows has rested for five minutes and
every row names the report. Without a report it is sent an hour after it was first
seen, and the text says so.

A round is a job, a date and a slot, and it exists once. In the jobs and the money
tracker the slot is the time in the report ID, because a day can have two morning
rounds; their items name the same ID. The jobs are `drive-world-news-briefing`,
`drive-it-news-briefing`, `drive-business-ideas-briefing`, `drive-email-dev`,
`drive-jobs-briefing` and `drive-money-briefing`. Custom-range, audit and total
rows are no round. An extra run of the business tracker is one: a key of the common round
log that ends in `-adhoc` and counts items starts its briefing, headed with that key. The
`T0` rows of its own log start nothing, because old backfills and audits have them too.

Output: one email through the general mail ledger and one Telegram message to the
chat of the job. The jobs and the money briefing each have a chat of their own. The
message is a summary: the numbers, the first five items with one sentence each, the other
titles behind a fold and the link of the report. The email holds every item and is a report: an overview of the round, what to read first,
and the items in groups with their summary, meaning, source and keywords. It goes out
as text and as a page made from the same text. Both start with a warning that nothing was checked, list whole
items only and say how many are left out. Above the items stands the link to the
analysis report of the round, except for the scheduled rounds of the business tracker. Its text is not read.
Where the log holds no address, the link comes from the common round log, and without
one the title is shown. The log of the jobs never holds one, so a round of the jobs
gives the common log one more run. Pay and price
columns of the jobs and the money tracker are not shown and not kept.

### Failure Behavior

- The rounds found at the first successful read are history. They, rounds whose rows
  are all marked as backfill and rounds older than yesterday are recorded and never
  sent. An empty round of a log tab is recorded too. An empty or a marked one
  gives way to later rows of the same round that are neither.
- A tab that cannot be read, or whose columns changed, fails the run after the
  other trackers are done. It is never taken for a day without rounds. So does a
  recent row with an impossible date or an unknown slot.
- A round whose rows are not there yet is tried again and closed after 26 hours.
- On the first day of a month a missing month tab means that the first round is
  awaited. From the second day it is a failed read. The run before 07:15 on the
  first day reads the last tab once more; rows of the last day that are written
  later are never read.
- A missing or renamed column that only the report uses leaves its line out and stops
  nothing. A page that cannot be made or grows too large gives way to the plain text.
- The first snapshot stays, because the business tracker overwrites its rows.
- A definite Telegram failure is repeated up to three times. An unclear result is
  never repeated, so a message can be lost but is not sent twice.
- While the Telegram channel is held or a chat is not enabled, nothing is claimed,
  and the email still goes out. A round older than 48 hours is not sent any more.
- An absence is told once, by Telegram, or by Slack when Telegram did not take it. It can
  come twice when the answer of Telegram is lost. An alert that failed or was held is tried again at the
  next check of the same day, and a failed or unclear send fails the run. An alert
  that is still held after the check at 20:00 is lost. Only the
  morning round is watched, except for the two news trackers. A row with a count
  of zero is no absence. The world news keep a run without items in a run log, which
  counts as such a row, and so do rows of the common round log that all say zero. For a
  tracker with a log tab the first `am` row of the day in the common log is enough, if it
  is neither a repeat nor marked as a backfill.
  A row with neither a count nor a report is not finished and proves nothing. When the
  common log is needed and cannot be read, the alert names the round and says that instead. The
  month tabs hold no such row, so the alert for them says
  that this can be the reason; only a tracker with a log tab gives `RUN_MISSING`.

## Acceptance Criteria

### Criteria

- **AC-0001**: A new round in a tracker gives exactly one email and one Telegram
  message, both headed as unchecked, also when runs overlap or repeat.
- **AC-0002**: History, backfills and empty rounds are recorded and never sent.
- **AC-0003**: A scheduled round without a row and an unreadable tracker each
  give one alert, by Telegram or else by Slack, at 10:00, 14:00 and 20:00
  KST, and for the jobs at 08:45 as well. A complete day gives none.
- **AC-0004**: No spreadsheet ID, address, token or credential is in this
  repository or in the workflow backup, and the flows can only read the sheets.

### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Flow contract, round detection, texts and absence rules | Unit tests with synthetic rows | No Google, Telegram or SMTP | The flows change | Test result |
| CHK-0002 | Ledger rules | A throwaway PostgreSQL without a network | No real database | The ledger changes | Test result |
| CHK-0003 | The backup leaves the ID out | Unit test with a local remote | Publishes nothing | The backup script changes | Test result |
| CHK-0004 | Real rounds and alerts | The running n8n after the owner's import | One host | After the activation | Observation rows |
