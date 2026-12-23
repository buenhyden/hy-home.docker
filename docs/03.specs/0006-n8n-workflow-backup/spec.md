---
title: "n8n Workflow Backup"
version: 0.1.0
type: sdlc/spec
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-23"
layer: specs
artifact_id: "SPEC-0006"
parent_ids:
- "REQ-0008"
created: "2026-12-23"
---

# n8n Workflow Backup

## Overview

### Goal

A change made in the n8n editor leaves no history and can differ from the source
in this repository without anybody noticing. On 2026-12-23, 13 of the 14
workflows had a source here and three of those ran different code. The nightly
database backup restores n8n as a whole, but it shows no change. This
Spec adds a daily, reviewable copy of the workflow definitions, in support of
[REQ-0008](../../01.requirements/0008-workflow.md) FR-0003.

### Consumers

- @buenhyden, who reads the history and restores a workflow.
- [RUN-0053](../../05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md)
  and [POL-0053](../../05.operations/02.policies/08.workflows-and-automation/0053-n8n.md).
- Prometheus, through the alert rules for a failed, stale or drifted state.

## Scope

### In Scope

1. A host script and timer that commit changed definitions to the private
   repository `buenhyden/hy-home.n8n`.
2. A secret check before anything is published.
3. A comparison of the running workflows with their sources here.
4. The install and restore procedure.

### Out of Scope

- Credential values, execution data and binary data. The database backup and
  the encryption key own their recovery.
- Google Drive. The owner chose the repository; R2 already holds the off-site copy.
- Automatic import. A difference is reported and never repaired by the script.
- Running n8n's own source control feature, which needs a paid license.

## Behavior Contract

### Inputs and Outputs

Input: the export of the running n8n, taken through a file because its standard
output mixes in log lines and was cut off in a trial. Output: one
`live/<id>.json` for each workflow, with the definition only: no run state,
pinned test data, owner or version counter. One commit holds what changed, and
an unchanged export makes no commit. Files outside `live/` are not touched.

### Failure Behavior

- An export that fails, is empty or cannot be parsed, a scanner that is missing
  or fails, a source that cannot be read and a fixed value in a secret-like
  field each stop the run. Nothing is committed, and the message names the step
  and the node but no value.
- The secret check reads names, known forms and randomness. It prevents mistakes
  and does not prove that no secret is there. Credential names, webhook paths and
  notes are part of the definition and are stored.
- The loss of more than half of the stored workflows stops the run until the
  owner allows it for one run.
- A failed push is repeated by the next run, which starts from the remote state.
- The temporary folder in the container is removed after success, failure and a
  stop signal, and a folder that a killed run left is removed by the next run.
- A failed run keeps the last counts, so it does not clear an open alert.

## Acceptance Criteria

### Criteria

- **AC-0001**: The installed timer commits a changed workflow to the private
  repository, and an unchanged n8n makes no commit.
- **AC-0002**: No credential value from the n8n store, run state, pinned data or
  owner detail reaches the repository, and a workflow with a fixed secret in a
  form the check knows stops the run.
- **AC-0003**: A failed run, a missing run and a difference from the source each
  raise an alert.
- **AC-0004**: The owner restores one workflow from a commit, inactive, by the
  runbook.

### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | The rules of the script | Unit tests with a fake Docker and a local remote | No real n8n | The script changes | Test result |
| CHK-0002 | The script reads the real n8n | One run against a local throwaway remote | Publishes nothing | Before the pull request | Counts |
| CHK-0003 | Installed operation and alerts | Timer, journal, repository and Prometheus | One host | After the install | Observation rows |
| CHK-0004 | Restore | One workflow and one commit | One workflow | After the install | Owner observation |
