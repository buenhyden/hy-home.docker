---
title: "Vault Export Relay"
version: 0.1.7
type: sdlc/spec
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-29"
layer: specs
artifact_id: "SPEC-0008"
parent_ids:
- "REQ-0008"
created: "2026-12-25"
---

# Vault Export Relay

## Overview

### Goal

Finished reports are Google Docs, and the round log of each tracker names them. A
receiver app on the owner's Windows host writes them into the vault. This Spec carries
the reports from Drive to the Blog-data Gateway, where the app takes them, in support of
[REQ-0008](../../01.requirements/0008-workflow.md) FR-0003.

### Consumers

- The receiver app, which reads the waiting reports from the Gateway.
- @buenhyden, who is told when a report cannot be passed on.

## Scope

### In Scope

1. An n8n flow that submits new and changed reports to the Gateway, from the round
   ledger that the briefings of SPEC-0007 already keep.
2. One shared flow that tells the errors of n8n in the chat for missing rounds.
3. Two routes for the receiver app: read what waits, acknowledge one report.
4. The change of the alert for a stopped receiver.

### Out of Scope

- The Gateway code, the note format and the receiver app. The
  blog-data repository and the app's own repository hold them (blog-data SPEC-0185).
- A signature. The owner decided that reports are not signed.
- Any write to a vault, or a folder of a vault mounted here.
- The email and Telegram briefings of SPEC-0007.

## Behavior Contract

### Inputs and Outputs

Input: the tab `회차 로그` of each tracker, with `회차 키` and `보고서 URL`. The briefing
flow reads it in the same run as the trackers and stores one report for each key in its
ledger, from 2026-12-24 on. The key is `<name>-<YYYYMMDD>-<HHMM>-<slot>`,
with `-rN` for a repeat. A repeat adds to its round and does not replace the first report
(owner decision of 2026-12-25), so both are sent. A repeat is not briefed again. A second round of one slot on a day keeps a report of its own. A tracker without
the tab, and a row without the address of a Google document,
wait.

A report is sent only when it passes these checks. The row has the six columns, a key that
ends in `am`, `pm`, `night` or `adhoc`, a known slot, a span `[from, to) KST` and the
address of a Google document that no other key names. The first line of the document names
the key. The folder of the document is visible to the service account, and none of the visible
folders above it is called `_archive`: the Gateway and the receiver app cannot see a
folder. An archive therefore has to lie inside a shared folder. A key that leaves the round
log takes its undelivered report along. The next briefing
email tells each report that failed a check, and how many reports the vault took, the
Gateway held and the way refused since the last email. The same line, which goes to
Telegram too, tells how many notes the last
daily backup of the vault left out or why it failed, and that no backup ran for 26 hours.
The receiver sends the three values with the signal of its runs. The outcome is a number,
because a metric holds no text: 0 ok, 1 notes stalled, 2 tool missing, 3 push failed,
4 error. Any other number is told as an unknown value.

The relay runs in the windows of the briefing flow, three minutes after it, and takes
at most 40 rounds in one run: first those that wait, then those
that failed or were held in the last 30 days and all of the last seven days, the one looked at longest ago
first. A delivered report is among them, because its document can be corrected without a
new row in the tracker. It leaves after a look that came later than its seven days. A
look that Google or the Gateway did not answer does not count, for up to 30 days. Nobody is
told when a delivered report ends that way. After that the owner sets the report back in the ledger. One list of the shared folders is read first. The relay reads the time of
change of the document, and only when that is new it takes the text as
Markdown and its SHA-256. The same hash as the last one with a final answer ends the
way; only that last one counts, so a text that goes back to an earlier one is sent
again. Otherwise it submits `run_id`, `bundle`, `doc_id`, `doc_modified`, `source_url`,
`sha256` and `content` to `POST /v1/drive-exports` on the internal network. The field `result`
of the answer is `accepted`, `duplicate`, `superseded` or `held`. All but `superseded`
are final. That one means that the Gateway took a newer document of the round before,
so the vault does not get the one that the tracker names: it counts as a refusal,
is told, and is sent again when the document changes. Only a connection that failed is tried again at once, up to three times.

A report that is sent again changes nothing in the briefing of its round: no email and
no Telegram message goes out.

The numbers follow the quota of the Drive API, read on 2026-12-25: 325,000 units a
minute for one user, and 200 units for an export. Forty reports with two calls each stay
below 16,000 units even if both calls cost as much as an export. About ten rounds a day make some 70 in a
week, so each is looked at in every second run.

What depends on the Gateway is in three nodes, `Check Text`, `Submit` and
`Read Answer`. Another queue in its place changes these only.

Google is read with a credential of its own, whose only scope is reading.

The app reads `GET /v1/drive-exports` and sends `POST /v1/drive-exports/{id}/acks` over
HTTPS. Both routes admit the address of the one Windows host only. The submission has
no route from outside.

### Failure Behavior

- A report that fails a check is refused. A row is read again when it changes, a document
  when it changes, and a folder in every run. Without the list of folders the run ends.
- A document that cannot be read or is empty is tried again in the next runs and fails
  after the seventh time in a row; it is still tried, and ends the failure when it can
  be read. A 500 of the Gateway counts the same way. A report over 1 MiB or refused by the Gateway, as
  with a 400, fails at once. None of them counts as sent, and none stops the others. A
  failed report is looked at again when its document changes.
- Drive or a Gateway that gives no answer or another error ends the run. The report
  waits and does not use up its tries.
- A failed report, and one that waits for more than an hour, fails one run a day until
  it is solved or 30 days old, so other alerts on failed runs stay quiet.
- The shared alert shows only messages of our own form, because others can hold private
  text, and tells the same error once an hour.
- A key or an address of another form in the round log fails the run of the briefing
  after the briefings went out.
- A missing round leaves nothing to wait for. The alert for missing rounds therefore
  stays as it is; only the alert for a stopped receiver depends on waiting reports.

## Acceptance Criteria

### Criteria

- **AC-0001**: Each new content of each report that passes the checks reaches the Gateway,
  also after a failed run, and one with a final answer is not sent again.
- **AC-0002**: Each report that needs a person or waits too long is told by Telegram
  once a day until it is solved or 30 days old, with no more than its run ID and the reason.
- **AC-0003**: The two routes of the app admit one address, and the submission cannot
  be reached from outside.
- **AC-0004**: A receiver that does not run raises an alert only while reports wait.
- **AC-0005**: No document ID, address, token or credential is in this repository or in
  the workflow backup.
- **AC-0006**: A report from an archive, from an unknown folder, without its key in the
  first line or from a row of another form never reaches the Gateway, and the next briefing
  email tells it. A key that cannot be read fails the briefing run instead.
- **AC-0007**: A backup of the vault that left notes out, failed or did not run for 26 hours
  is told in the first briefing after the next look of the relay. Without any signal of a
  backup nothing is told.

### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Flow contract, selection, answers and alert rules | Unit tests with synthetic data, and the ledger in a throwaway PostgreSQL | No Google, Gateway or Telegram | The flows change | Test result |
| CHK-0002 | Routes and producers | The Traefik file and the producer map | No running service | The routes change | Test result |
| CHK-0003 | The alert for a stopped receiver | `promtool` cases | No real Prometheus | The alert changes | Test result |
| CHK-0004 | Real reports | The running n8n and Gateway | One host | After the activation | Observation rows |
