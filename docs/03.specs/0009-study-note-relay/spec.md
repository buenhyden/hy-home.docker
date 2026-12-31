---
title: "Study Note Relay"
version: 0.1.7
type: sdlc/spec
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: specs
artifact_id: "SPEC-0009"
parent_ids:
- "REQ-0008"
created: "2026-12-29"
---

# Study Note Relay

## Overview

### Goal

Four study trackers in Google Drive name the finished study documents. The Blog-data
Gateway has a queue for them, and a receiver app on the owner's Windows host writes them
into the vault as notes. This Spec carries the documents from Drive to that queue, and three
personal reports to the queue of the reports, in support of [REQ-0008](../../01.requirements/0008-workflow.md) FR-0006.

#### Design

None: this was built before the Design answer existed; its flows and its ledger are
contracted in this Spec.

### Consumers

- The receiver app, which reads the waiting notes from the Gateway.
- @buenhyden, who is told when a note cannot be passed on.

## Scope

### In Scope

1. An n8n flow that reads the round log and the list of notes of each study tracker and
   submits new and changed documents to the Gateway.
2. A ledger of its own for the notes, with one switch for each tracker.
3. A second flow on the same ledger for the morning brief, the daily review and the weekly
   review (blog-data SPEC-0188).

### Out of Scope

- The tabs of the trackers, the prompts of the study jobs and the first line of the
  documents. The Drive owner holds them.
- The Gateway, the note format and the receiver app. The blog-data repository holds them
  (blog-data SPEC-0187).
- The reports of the report relay (`vault-export-relay`). Their flow, ledger and alert stay as they are.
- A briefing of study rounds or personal reports by email or Telegram.

## Behavior Contract

### Inputs and Outputs

Input: the tabs `회차 로그` and `노트 목록` of an enabled tracker, found by their names, and
their columns by their headings. The list has one row for each note, with `회차 키`,
`노트 키` and `노트 URL`. The study jobs write the documents first, then the list, then the
round log. A note is therefore taken only when its round is in the round log.

The round key is `<job>-<YYYYMMDD>-<HHMM>-<slot>` with `-rN` for a repeat, and the job is
`civil`, `english`, `ai` or `cs`. The note key is `<job>-<YYYYMMDD>-<session>`, for `civil`
with the subject, and with a kind when it has one. The subject `ALL` stands for a document on
several subjects and needs the kind `review`, `mock` or `exam`. Both follow the pattern of the
Gateway. Rounds before 2026-12-26 are left out, by the date of the round key. A round and a
note key together name one note, so a repeat with the same note key is a note of its own.

A note is sent only when it passes these checks. Its keys are valid and belong to the
tracker, and its address is a Google document that no other row of its round and no earlier
round names. The number in the round log equals the rows of the round in the list. The
folder of the document is known, and no folder above it is called `_archive`. The title
has 1 to 200 characters. The first line of the document is `run_id: <round key>`.

The flow runs every hour from 06:25 to 23:25 KST and takes at most 40 notes in one run:
first those that wait, then the failed and held ones of the last 30 days and all of the last
seven days, counted from the day a note was first seen. A note leaves after a look that came
later than its seven days. A look that Google or the Gateway did not answer does not count, for up
to 30 days. Nobody is told when a delivered note ends that way. The text is taken as Markdown only
when the document has changed, and it is sent only when its SHA-256 differs from the last
one with a final answer. A change of the title alone is not sent, except for a held note:
that one is read and sent in every run, because a new title can release it.

It submits `run_id`, `note_key`, `title`, `doc_id`, `doc_modified`, `sha256`, `source_url` and
`content` to `POST /v1/drive-notes` on the internal network. The answers mean the same as for
the reports: `accepted`, `duplicate` and `held` are final, `superseded` is a failure. A held
note is told, because its text is not in the vault and no other alert knows it.

#### Personal Reports

The owner approved the design on 2026-12-29: these reports go to the vault only. They
therefore stay out of the ledger of the briefings, from which each new round would be
mailed. Each of the three jobs has a tracker with the tab `회차 로그`. Only rows with exactly
one of these keys are taken, also with `-rN`:

| Job | Round key |
| --- | --- |
| `brief` | `brief-<YYYYMMDD>-0710-am` |
| `daily-review` | `daily-review-<YYYYMMDD>-2000-night` |
| `weekly-review` | `weekly-review-<YYYYMMDD>-2100-night` |

Every other row of the log is passed over and is no failure, also one with an old key. A
row with the number 0 and no address is a normal round without a document.

The flow runs in the windows of the report relay, so the three reports can go from 07:18,
20:08 and 23:08 on. It submits to `POST /v1/drive-exports` with the bundle
`R-Personal-Briefing`. The checks of the document, of the folder and of a document that two
rows name are those above; the title is neither read nor sent. The flow and the study flow
see none of each other's trackers, notes and problems.

### Failure Behavior

- A tracker that cannot be read says nothing about its notes: they stay as they are. It is
  told after the second failed run. A missing tab or column is told at once.
- A row that fails a check stops no other. It is told, and read again in every run.
- A row that is gone or has other keys takes its undelivered note along.
- A document whose title starts with `[예정]` waits without a failure and without a time limit.
- A round whose number in the round log differs from its rows in the list is told, and none
  of its notes is sent until the tracker is mended. A note that was delivered before stays in
  the vault, but its corrections wait too. Once the tracker is mended it is looked at once
  more, however old it is. The other contradictions below stop a delivered note the same way.
- A row whose round is not in the round log is held back, and told after the second run,
  because the round log is written last.
- Two rows of one round that name the same document are both held back and told. Of two rounds
  that name it, only the first row can be sent. The later one is held back also when the first
  fails its checks.
- Only a repeat, `-rN`, may name a note again. When another round does, or one round twice,
  neither row is sent and both are told.
- A key of another name, such as `eng-` or `csce-`, is never changed on the way. With 0 notes it
  is ignored, and with more it is told.
- Drive or a Gateway that gives no answer or another error ends the run, and the note waits.
  Waiting for more than 130 minutes is told.
- The same problem fails one run a day. The message holds the keys and the reason only,
  in the form that the shared error alert shows.

## Acceptance Criteria

### Criteria

- **AC-0001**: Each new content of each note that passes the checks reaches the Gateway, also
  after a failed run, and one with a final answer is not sent again.
- **AC-0002**: Each note that needs a person or waits too long, and each tracker that cannot be
  read, is told by Telegram once a day until it is solved or 30 days old.
- **AC-0003**: A note without its round in the round log, with a wrong key, from a round whose
  number differs, from an archive, from an unknown folder or without its round key in the first
  line never reaches the Gateway.
- **AC-0004**: No document ID, address, token or credential is in this repository or in the
  workflow backup.
- **AC-0005**: The relay of the reports sends and tells the same as before.
- **AC-0006**: Each personal report reaches the Gateway once with the one bundle, no other row
  of its log does, and no email or Telegram message holds more than its round key and a reason.

### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Flow contract, selection, checks and ledger | Unit tests with synthetic data, and the ledger in a throwaway PostgreSQL | No Google, Gateway or Telegram | The flow changes | Test result |
| CHK-0002 | The request fits the Gateway | The submission code of the pinned Gateway tag, database in memory | No running service | The request or the tag changes | Test result |
| CHK-0003 | Real notes | The running n8n and Gateway | One host | After the activation | Observation rows |
