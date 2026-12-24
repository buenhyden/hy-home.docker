---
title: "Hermes Source Move"
version: 0.1.2
type: sdlc/spec
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-24"
layer: specs
artifact_id: "SPEC-0005"
parent_ids:
- "REQ-0018"
created: "2026-12-23"
---

# Hermes Source Move

## Overview

### Goal

The Hermes collection code in `infra/07-workflow/n8n/workloads/hermes-blog-ingestion`
is a Python program that is installed on two servers. It is not container configuration,
and part of it is also kept in the `buenhyden/hermes-producer-plugin` repository.
This Spec gives that code one home, the plugin repository, and leaves here only
what this host runs or routes. It follows the move of the research agent to
server B that [REQ-0018](../../01.requirements/0018-home-development-host.md)
records, and keeps the report contract of PROD-ADR-0020 unchanged.

On 2026-12-24 the owner ended the research submissions and decided that later reports
are not signed. The last step therefore removes the whole submission and signing
path here, not only the copy of its code.

A comparison on 2026-12-23 found that the two repositories are not the same.
Of the 114 files here, 15 are identical there, 11 exist there with
different content and 88 are absent. Eight absent modules are fetched from a
pinned commit of this repository when the plugin bundle is built. A plain
deletion here would therefore lose the Attester and break that build.

### Consumers

- @buenhyden, who owns both repositories and judges each criterion.
- The plugin on server B, installed from a tag of the plugin repository.
- The Attester on server A, until the owner stops it.
- The gates, guides and runbooks here that name the workload path.

## Scope

### In Scope

1. The plugin, its prompt and its tests.
2. The modules the plugin and the Attester share.
3. The Attester and the unused Publisher, with their installer and tests.
4. The pin, gates and documents here that must follow the move.
5. After the end of the submissions: the n8n workflow, the webhook and signing
   routes, the systemd units, the alert rules and the installer of this path.

### Out of Scope

- The Gateway for mail, its settings and the routes of its operator and receiver.
  They stay here, because this host runs them.
- The Gateway image and its contracts, which Blog-data owns.
- Any change to what the plugin submits or what the Attester signs.
- Signing keys, tokens and accounts. No value moves and none is reissued.
- The installation on server B, which the owner runs.
- Authority. This Spec approves no install, release, deletion or remote setting.

## Behavior Contract

### Inputs and Outputs

Precondition: the owner has made the decisions the [Plan](plan.md#constraints)
lists. Input: one commit of this repository, named in the Task, from which every
moved file is copied, except the files whose version in the plugin repository
the Plan keeps. Output: the plugin repository holds the only source of
the moved files and publishes a tag. This repository records that tag, its commit
and the archive hash in one place before the Attester is installed from it, and
the installer refuses an archive that does not match.

Invariants: a file has one authoritative copy at every step; the previous
Attester release stays on the host until the new one is accepted; reports keep
being submitted and signed under the present contracts until the owner ends the
submissions, which happened on 2026-12-24.

### Failure Behavior

- A moved test that fails in the plugin repository stops the move before
  anything is removed here.
- An Attester run that fails after the switch stops the timer. The owner then
  returns to the previous release by hand: the link, the units if they changed,
  and the timer. The Gateway keeps unsigned reports waiting, so a short stop
  delays them and loses none.
- A plugin difference that nobody can explain stops the move and goes to
  @buenhyden.

## Acceptance Criteria

### Criteria

- **AC-0001**: Every file of the workload has exactly one destination, and after
  the move no moved source file exists in both repositories. A fixture that the
  Plan keeps as a hash-bound copy, and a test file it splits, are not a second
  copy.
- **AC-0002**: At one tag of the plugin repository the moved tests pass on Linux
  and Windows, and the bundle builds without reading this repository.
- **AC-0003**: The Attester on server A runs from a release built from that tag
  and its scheduled runs succeed for the time decision D4 sets, with the Gateway
  accepting its signatures and the age of the oldest unattested report staying
  below the alert limit.
- **AC-0004**: This repository holds no file, gate, route, alert rule or document that
  needs the moved code. Its gates pass, its documents name the new source, and the
  mail path through the Gateway works as before.
- **AC-0005**: Until the owner deletes the files on the server, the path can be
  returned from Git and the installed release without a rebuild.

### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | One destination and one copy for each file | Git trees of both repositories | Compares bytes, not behavior | Before the copy and after the removal | File counts and hashes |
| CHK-0002 | The moved code works in its new repository | Hosted Linux and Windows jobs at the tag | No real submission or signature | AC-0002 | Workflow runs |
| CHK-0003 | The Attester works from the new release | Timer results, Gateway metrics and the release path | One host and the time D4 sets | AC-0003, AC-0005 | Observation rows |
| CHK-0004 | This repository is consistent without the files | Hosted gates and document checks | Does not prove an install | AC-0004 | Pull request run |
