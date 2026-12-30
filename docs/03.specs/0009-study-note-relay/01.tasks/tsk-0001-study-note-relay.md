---
title: "Study Note Relay Task"
version: 0.1.8
type: sdlc/task
status: in-progress
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-30"
layer: specs
artifact_id: "SPEC-0009-TSK-0001"
parent_ids:
- "SPEC-0009-PLAN-0001"
created: "2026-12-29"
---

# Study Note Relay Task

## Scope

### Objective and Parent

This Task executes W1 to W4 of [SPEC-0009-PLAN-0001](../plan.md).

### Inputs and Authority

Source: user. On 2026-12-29 @buenhyden ordered the draft of the Spec and the source of the
relay on a new branch, up to the point before the commit. A commit, a merge and any step on
the host are not covered. The contract is blog-data SPEC-0187, read at its `main` on that
day. blog-data asked to leave the relay off until it names the time.

#### Rules of blog-data

Source: user. On 2026-12-29 @buenhyden handed over eight requests of blog-data and ordered
four of them into the source, the tests and the Spec: a round with another number of notes is
not sent at all; two rows of one round with the same document are both held back; a held
note is sent again when only its title changed; only the four settled names are taken, and
another one is told when it stands for a note. The others were met already or concern the
reports.

blog-data then answered the open points. Corrections wait too while a round contradicts its
list, the first row of a document decides, and the relay stays off until the end of January
2027 or later. The source was compared with the Failure Behavior of SPEC-0187 at blog-data
`351e6dde47`, which also asked for two rules it lacked: a row without its round, and another
round that names a note again.

On the same day blog-data added the subject `ALL` to the keys, and the user passed the request on.

#### W3 Order

Source: user. On 2026-12-29 @buenhyden handed over the approval of the design of the personal
reports by blog-data and its answers: no email and no Telegram message of a new round, alerts
with the round key and the reason only, exactly three key forms, and 0 without an address as a
normal round. The start on the host waits for the word of blog-data.

#### Package Approval

Source: user. On 2026-12-30 @buenhyden approved the package follow-up ("1,2,3"),
promoting SPEC-0009 and SPEC-0009-PLAN-0001 from `draft` to `approved` and
advancing this Task to `in-progress` for ongoing W4 observation tracking. W2
study-note relay activation remains held until an independent review and
blog-data's go-ahead.

#### W4 Order

Source: user. On 2026-12-29 @buenhyden passed on the word of blog-data that its receiver and
the PC are ready, with the request to start the relay of the personal reports and to keep the
relay of the study notes off. The user shared the folders with the service account.

## Execution Log

### Work Performed

- W1: the flow, its ledger, the tests, the README and the runbook line are written. The
  generated flow of the reports did not change.
- W1, trial: requests of the flow for the four jobs, a repeat, a weekly summary and a
  correction went to the submission code of the pinned Gateway image, without a network and
  with a database in memory. All were accepted, the same text again was a duplicate, and a
  text with an address was held. The trial showed that nobody would be told of a held note,
  so the relay tells it now.

- W3: the flow of the personal reports, its tests and its text in the README are written. The
  ledger was not on the host yet, so it was renamed to `vault_note` and now serves both flows,
  each with its own trackers and its own memory of what was told. The generated flow of the
  reports did not change.

- W4: an independent review at `89f3165` had no blocking finding. The ledger `vault_note` and
  the flow `PersonalRelay001` went to the host on 2026-12-29 at 07:52 KST. The first run at
  07:58 accepted one report and held or failed none, and blog-data confirmed that
  `brief-20261229-0710-am` was written at 08:00. The two reviews are switched on as well. The
  first `daily-review` was accepted at 20:28:06 the same day, one run after its document was
  made at 20:18:16, and blog-data confirmed the note and its ACK at 20:30.
- W4 (2026-12-30 observation): read-only ledger check (`research_mail`: `vault_note.source`
  and `vault_note.note`, value-free metadata only) confirmed all three personal sources
  (`brief`, `daily-review`, `weekly-review`) remain enabled with no problem flag, and a second
  morning brief (`brief-20261230-0710-am`) was delivered (`export_state=done`,
  `answer=accepted` at 07:48 KST). No `weekly-review` row exists yet, so E07 remains `NOT_RUN`.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0009 | draft | approved | #package-approval |
| SPEC-0009-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0009-TSK-0001 | draft | ready | #package-approval |
| SPEC-0009-TSK-0001 | ready | in-progress | #work-performed |

### Blockers and Decisions

- W4 stays open until a real `weekly-review` arrives.
- Known gap of both relays, corrected in the source on 2026-12-29 by order of the user: a
  correction that met a Gateway outage around the seventh day could be lost without an alert.
  Both ledgers now keep such a document until a look is answered, for up to 30 days. They
  went to the host on 2026-12-29 at 12:06 KST, and the runs at 13:08 succeeded. An independent review of the first form, which set a delivered
  document back to waiting, found that a later archived one would fail; so its state stays.

- W2 waits for the shared folders, an independent review and the word of blog-data. blog-data
  reported on 2026-12-29 that all four trackers have the tab `노트 목록`, still without a row,
  and that the orders of the study jobs ask for the first line. No document shows it yet.
- One point of the contract was read in one way and waits for the answer of blog-data: the
  date of the round key decides what is older than 2026-12-26.

## Verification Evidence

### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001, AC-0002, AC-0003, AC-0004, AC-0005 | W1 | automated | The flows of this change | Python 3.14.11 unittest, Node.js 26.15.1 | `python3 -m unittest tests.validation.test_n8n_study_note_relay tests.validation.test_n8n_vault_export_relay` | 0 | PASS | This Task: the notes and the unchanged reports | true | - |
| E02 | AC-0001, AC-0002 | W1 | automated | The ledger of this change | PostgreSQL container without a network | `HYHOME_INTEGRATION=1 python3 -m unittest tests.validation.test_n8n_study_note_relay.LedgerSql` | 0 | PASS | This Task: 2 tests | true | - |
| E03 | AC-0001, AC-0003 | W1 | automated | Requests for the four jobs, a repeat, a correction and a private text | The image of the tag `ingestion-gateway-c67ef7102c` without a network, database in memory | A script outside the repository | 0 | PASS | This Task: work performed | true | - |
| E04 | AC-0001, AC-0002, AC-0003 | W2 | observation | Real notes in the running n8n and Gateway | Owner-run | - | - | NOT_RUN | Waits for the tabs and the word of blog-data | true | - |
| E05 | AC-0004, AC-0005, AC-0006 | W3 | automated | Both flows and the ledger | Python 3.14.11 unittest, Node.js 26.15.1, PostgreSQL container without a network | `HYHOME_INTEGRATION=1 python3 -m unittest tests.validation.test_n8n_study_note_relay` | 0 | PASS | This Task: also the separation of the two kinds | true | - |
| E06 | AC-0006 | W3 | automated | Requests for the three jobs, a repeat and a text with an address | The image of blog-data `351e6dde47` without a network, database in memory | A script outside the repository | 0 | PASS | This Task: four accepted, one held | true | - |
| E07 | AC-0006 | W4 | observation | One real `weekly-review` | The running n8n and Gateway | - | - | NOT_RUN | Waits for the first round | true | - |
| E08 | AC-0006 | W4 | observation | One real `brief` | The running n8n and Gateway | - | - | PASS | This Task: work performed, W4 | true | - |
| E09 | AC-0001 | W1 | automated | A correction of a delivered note whose seven days end during an outage | PostgreSQL container without a network | `HYHOME_INTEGRATION=1 python3 -m unittest tests.validation.test_n8n_study_note_relay` | 0 | PASS | This Task: the new test failed before the change | true | - |
| E10 | AC-0006 | W4 | observation | One real `daily-review` | The running n8n and Gateway | - | - | PASS | This Task: work performed, W4 | true | - |
| E11 | AC-0006 | W4 | observation | 2026-12-30 ledger check (`brief-20261230-0710-am` `done`/`accepted` at 07:48 KST; 0 `weekly-review` rows) | PostgreSQL (`research_mail`: `vault_note.source`, `vault_note.note`) | - | 0 | PASS | This Task, agent-read (value-free metadata): confirms ongoing `brief` delivery; E07 stays `NOT_RUN` for first `weekly-review` | false | - |

### Resolution Links

None.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0002 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0003 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0004 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0005 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0006 | undecided | pending | - | - | - | @buenhyden | - |

### Remaining Conditions

The first `weekly-review` for W4, an independent review before W2, and the
owner's acceptance.

## Handoff

### Promotion Receipt

Pending. The interface and the owner steps are already in the workload README, and
the open conditions in RUN-0053.

### Next Owner

@buenhyden, for the first `weekly-review` observation (W4), the prerequisites and independent review before W2 (after blog-data go-ahead), and criterion acceptance.
