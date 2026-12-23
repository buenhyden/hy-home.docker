---
title: "Hermes Source Move Plan"
version: 0.1.0
type: sdlc/plan
status: draft
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-23"
layer: specs
artifact_id: "SPEC-0005-PLAN-0001"
parent_ids:
- "SPEC-0005"
created: "2026-12-23"
---

# Hermes Source Move Plan

## Overview

### Outcome

This Plan moves the Hermes source of [SPEC-0005](spec.md) to
`buenhyden/hermes-producer-plugin` in six work units. The new copy is proven and
installed before anything is removed here.

### Constraints

Facts read on 2026-12-23, at `d7bc39f` here and `0dff017` there:

- The plugin repository pins `f71c6a7` in `source-lock.json`: 12 product files,
  8 shared modules and the prompt. Its `tools.py` differs on purpose: it adds
  the profile-home checks of server B, 33 lines added and 3 removed.
- Its prompt is one change behind. `9f142c8` here matched the prompt to the
  dropped-items contract on 2026-12-22, after the pin.
- The plugin needs 11 `publisher` modules, and the Attester imports eight of
  them as well. Two repositories for them would keep a pinned copy alive.
- The Attester starts through `publisher/cli.py`, which imports the Publisher
  modules too, so `install.py` ships them in the Attester release. The Publisher
  cannot be removed before that entry point is split.
- The Attester on server A runs release `e2349ab`. That commit is not in the
  history of this repository since the reset of 2026-12-16, so its source cannot
  be read back from Git.
- The Publisher was never installed on server A and is off.
- The plugin repository is public, as this one is.

Destination of the 114 files:

- **A, plugin, 33 files**: `hermes-plugin/`, the prompt, `home`,
  `secret_file`, `source_collection`, the Windows tests and seven Linux tests. They
  move.
- **B, shared, 10 files**: eight modules and two tests. They move.
- **C, Attester and Publisher, 38 files**: the other modules, the installer, the
  Python project files and their tests. They move if decision D2 says so.
- **D, host configuration, 23 files**: the workflow, Gateway settings, systemd
  units, the Attester install script, the route and end-to-end tests and the
  README. They stay.
- **E, old Linux plugin update, 3 files**: two scripts and their test. Hermes no
  longer runs on Linux, so they are removed.
- **F, Blog-data contract fixtures, 7 files**: both sides read them. They stay
  here and are copied there, each copy bound to the Blog-data commit by hash.

Owner decisions this Plan waits for:

- **D1**: the plugin repository becomes the source. This replaces the decision
  of 2026-12-17 that this repository is the source.
- **D2**: where the Attester goes. Recommended: the same repository, as a second
  component with its own release, because it shares eight modules with the
  plugin. The alternative is a new repository, which needs a third place for
  those modules.
- **D3**: whether the unused Publisher moves. Recommended: move it unchanged with
  the Attester, and split the entry point and remove it later as a separate
  change in the plugin repository, so that this move changes no behavior.
- **D4**: the length of the observation in AC-0003. Proposed: 24 hours.

Authority: none is given by this draft. The Attester install needs root on
server A and is run by the owner.

## Dependencies

### Prerequisites

- The four decisions, and an accepted architecture decision that records D1 and D2.
- The plugin repository accepts the change under its own rules, with its own
  Spec and required checks.
- No open change to the workload in either repository while W3 copies it.

### Shared Resources

- The workload folder here: one writer, and no change between W3 and W6 except a
  fix that is applied in both places and recorded.
- `/opt/hermes-attester` and its timer on server A, used by W5 only.

## Work Breakdown

### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Every file has a destination and every difference a reason | None | SPEC-0005-TSK-0001 | This package | AC-0001 | CHK-0001 |
| W2 | Decisions D1 to D4 recorded, D1 and D2 in an architecture decision | W1 | SPEC-0005-TSK-0001 | `docs/02.architecture/02.decisions/`, this package | AC-0001 | CHK-0001 |
| W3 | Groups A, B and C live in the plugin repository, which no longer reads this one | W2 | SPEC-0005-TSK-0001 | The plugin repository | AC-0002 | CHK-0002 |
| W4 | A tag there with a plugin bundle and an Attester archive | W3 | SPEC-0005-TSK-0001 | The plugin repository | AC-0002 | CHK-0001, CHK-0002 |
| W5 | The Attester runs from that tag | W4 | SPEC-0005-TSK-0001 | Server A, by the owner | AC-0003, AC-0005 | CHK-0003 |
| W6 | The moved files are gone here and one pin names the tag | W5 | SPEC-0005-TSK-0001 | The workload, its gates, tests and documents | AC-0001, AC-0004 | CHK-0001, CHK-0004 |

### Dependency Edges

- **W3** copies from one commit, names it in the commit message, brings the
  newer prompt, keeps the local `tools.py` as the source, folds the
  `winfs` patch into the module, and replaces the workload path that `install.py`
  expects in the release archive. `test_dispatch.py`, `test_evidence.py`,
  `test_staging.py` and `test_research_report_plugin.py` read files of this
  repository; each is split so that the route part stays here.
- **W4** compares the new bundle with the 20 installed files of tag `v0.4.11`
  and lists each difference with its reason. Server B is updated by its own
  procedure and is not a condition of this move.
- **W5** installs beside the present release, switches the `current` link and
  keeps the old release. Roll back by switching the link again.
- **W6** changes `check-p03-hermes.py`, `check-p11-hermes.py`, their tests, the
  path rules in the workflow contract, the `product-hermes-publisher` version
  entry, RUN-0053, the workload READMEs and PROD-ADR-0020's source link. Until it
  merges, a revert there restores the present state.

A stop in W3 or W4 changes nothing on a host. After W6, a rollback restores the
files from Git and the pin from the previous commit.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | One destination and one copy for each file | Git trees of both repositories | Bytes only | W1, W4, W6 | Counts and hashes |
| CHK-0002 | The moved code works there | Hosted Linux and Windows jobs | No live submission | W3, W4 | Workflow runs |
| CHK-0003 | The Attester works from the tag | Timer, metrics, release path | One host and the agreed time | W5 | Observation rows |
| CHK-0004 | This repository is consistent | Hosted gates | No install proof | W6 | Pull request run |

### Evidence Plan

Each repository runs its own checks on its own pull request. The Attester change
touches a signing boundary, so W3 and W6 each get an independent review and a
security review. W5 is observed on the host; the owner runs every privileged
step. A failed check stops the work before the next unit.

## Promotion Map

### Durable Owners

The architecture decision of W2 owns where the source lives. The plugin
repository owns the code and its releases. RUN-0053 owns the Attester install,
and the workload README owns the pin and what stays here.

### Consumer Updates

W6 updates the gates, the runbook and the READMEs together. SPEC-0005-TSK-0001
records the Promotion Receipt after acceptance.
