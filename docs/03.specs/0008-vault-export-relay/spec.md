---
title: "Vault Export Relay"
version: 0.1.0
type: sdlc/spec
status: draft
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-25"
layer: specs
artifact_id: "SPEC-0008"
parent_ids:
- "REQ-0008"
created: "2026-12-25"
---

# Vault Export Relay

## Overview

### Goal

A script in Google Drive exports finished reports as Markdown. A receiver app on the
owner's Windows host writes them into the vault. This Spec carries the exports from
Drive to the Blog-data Gateway, where the app takes them, in support of
[REQ-0008](../../01.requirements/0008-workflow.md) FR-0003.

### Consumers

- The receiver app, which reads the waiting reports from the Gateway.
- @buenhyden, who is told when a report cannot be passed on.

## Scope

### In Scope

1. An n8n flow that submits new and changed exports to the Gateway.
2. A flow that tells its failures once in the chat for missing rounds.
3. Two routes for the receiver app: read what waits, acknowledge one report.
4. The change of the alert for a stopped receiver.

### Out of Scope

- The export script, the Gateway code, the note format and the receiver app. The
  blog-data repository and the app's own repository hold them (blog-data SPEC-0185).
- A signature. The owner decided that reports are not signed.
- Any write to a vault, or a folder of a vault mounted here.
- The email and Telegram briefings of SPEC-0007.

## Behavior Contract

### Inputs and Outputs

Input: `_manifest.csv` with the columns `path`, `run_id`, `doc_id`, `doc_modified`,
`exported_at`, `sha256` and `export_file_id`, and the exported files. n8n reads both
as a service account with viewer access, and each file by its ID, never by its name.

At minute 5 and 35 the flow takes the rows whose `sha256` differs from the last one
that got a final answer, at most 40 in one run, and rows that failed before last. It
takes the hash of the text again and submits `path`, `run_id`, `doc_id`,
`doc_modified`, `sha256` and `content` to `POST /v1/drive-exports` on the internal
network, as strings and with a time zone in `doc_modified`. The field `result` of the
answer is `accepted`, `duplicate`, `superseded` or `held`, and all four are final. Only
a connection that failed is tried again at once, up to three times.

A row without `export_file_id` waits. A run ID of letters, digits and hyphens passes
whatever its form, so `-r2` and older ones do. The path in the manifest and the file
in Drive must both be named `<run_id>.md`. The flow computes no item ID.

The app reads `GET /v1/drive-exports` and sends `POST /v1/drive-exports/{id}/acks` over
HTTPS. Both routes admit the address of the one Windows host only. The submission has
no route from outside.

### Failure Behavior

- An unreadable, changed or suddenly empty manifest makes the flow forget nothing.
- A bad row, a wrong file name, a file over the limit and a report that the Gateway
  refuses, as with a 400, are told at once and do not stop the others. None of them
  counts as sent. A hash that does not fit and an unreadable file are
  told after three runs in a row, because the script may be writing.
- A Gateway that gives no answer, an error or an unknown state ends the run. It is
  told after two runs in a row, a refused token at once. The report concerned goes last in the next run, so one
  report that breaks the Gateway does not hold up the others.
- A problem is told once a day until it is solved, because the export may leave the
  archive after 30 days. It also fails one run a day only, so other alerts on failed
  runs stay quiet.
- The memory of the flow can be lost. The Gateway then answers `duplicate`.
- A missing round leaves nothing to wait for. The alert for missing rounds therefore
  stays as it is; only the alert for a stopped receiver depends on waiting reports.

## Acceptance Criteria

### Criteria

- **AC-0001**: Each new content of an export reaches the Gateway, also after a failed
  run, and a row with a final answer is not sent again.
- **AC-0002**: Each failure is told by Telegram once a day until it is solved and names no more than the run ID
  and the reason.
- **AC-0003**: The two routes of the app admit one address, and the submission cannot
  be reached from outside.
- **AC-0004**: A receiver that does not run raises an alert only while reports wait.
- **AC-0005**: No file ID, address, token or credential is in this repository or in
  the workflow backup.

### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Flow contract, selection, answers and alert rules | Unit tests with synthetic files | No Google, Gateway or Telegram | The flows change | Test result |
| CHK-0002 | Routes and producers | The Traefik file and the producer map | No running service | The routes change | Test result |
| CHK-0003 | The alert for a stopped receiver | `promtool` cases | No real Prometheus | The alert changes | Test result |
| CHK-0004 | Real reports | The running n8n and Gateway | One host | After the activation | Observation rows |
