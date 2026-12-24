---
title: "Hermes Source Move Plan"
version: 0.1.4
type: sdlc/plan
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-24"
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
`buenhyden/hermes-producer-plugin` in seven work units. The new copy is proven,
pinned here and installed before anything is removed here.

### Constraints

Facts read on 2026-12-23, at `d7bc39f` here and `0dff017` there:

- The plugin repository pins `f71c6a7` in `source-lock.json`: 12 product files,
  8 shared modules and the prompt. Its `tools.py` differs on purpose: it adds
  the profile-home checks of server B, 33 lines added and 3 removed.
- Its prompt is one change behind. `9f142c8` here matched the prompt to the
  dropped-items contract on 2026-12-22, after the pin.
- The nine changed Windows test files there are the later versions: they use that
  repository's bundle builder and add cases.
- The plugin needs 11 `publisher` modules. The Attester release ships five of
  them too: `private_records`, `_private_records_posix`, `gateway_receipt`,
  `source_check` and `source_fetch`. Two repositories for them would keep a pinned
  copy alive.
- The Attester starts through `publisher/cli.py`, which imports the Publisher
  modules too, so `install.py` ships them in the Attester release. The Publisher
  cannot be removed before that entry point is split.
- The Attester on server A runs release `e2349ab`. That commit is not in the
  history of this repository since the reset of 2026-12-16. The release directory
  still holds its own source and a hash manifest. The installer also leaves its
  archive in `/root`; whether that one is still there was not checked.
- `install-attester.sh` takes `install.py` and the two systemd units from one
  archive of `origin/main` here. After the move they come from two repositories.
- The Publisher was never installed on server A and is off.
- The plugin repository is public, as this one is.

Destination of the 114 files:

- **A, plugin, 33 files, move**: `hermes-plugin/`, the prompt, `home`,
  `secret_file`, `source_collection`, `tests/windows/` and the Linux tests
  `test_plugin_bundle`, `test_profile_home_shared`,
  `test_research_report_plugin`, `test_source_transport`,
  `test_webhook_transport`, `test_secret_file` and `test_source_collection`. For
  the Windows tests the versions there are kept.
- **B, shared, 10 files, move**: `_private_records_nt`, `_private_records_posix`,
  `acl_policy`, `gateway_receipt`, `private_records`, `source_check`,
  `source_fetch`, `winfs`, and the tests of `source_check` and `source_fetch`.
- **C, Attester and Publisher, 38 files, move if D2 says so**: the other
  `publisher/` files, `install.py`, `pyproject.toml`, `requirements.lock`,
  `install-check.sh`, `tests/producer.py` and the tests not named elsewhere.
- **D, host side, 24 files, stay until W7**: both READMEs of the workload and its tests,
  `workflow.json`, `gateway-metrics.json`, `route-producers.json`, the two
  systemd units, `install-attester.sh`, `gateway-image.sh`, the three `e2e-*.sh`
  scripts and their two harnesses, `traefik_template.py`, the email consumer model
  and its test, and the tests of the deploy scripts, deploy units,
  export route, ingress route, route producers and workflow.
- **E, old Linux plugin update, 2 files, removed**: `update-hermes-plugin.sh` and
  `update-cron-prompts.sh`. Hermes no longer runs on Linux.
- **F, contract fixtures, 7 files, move**: `synthetic-report.json` is also read by
  tests that stay, so a copy with its hash remains here.

Files that cross the line and need work of their own:

- `test_dispatch` and `test_research_report_plugin` compare the workflow
  `executionTimeout` with the client timeouts. The pin here records the client
  timeouts of the tag, and the workflow test here checks against it.
- `test_research_report_plugin` also ran the research alert rules of this repository
  with promtool. Those rules and their fixture are gone since the research ended on
  2026-12-24; the check of the plugin's own metric text moves.
- `test_deploy_scripts` holds three sets. The Attester install tests stay; they read
  the environment names in `source_fetch.py`, so the pin records those names too.
  The prompt contract tests move with the prompt. The tests of the update
  scripts are removed with group E.
- `test_plugin_bundle` reads the update script of group E, `test_release_roles` a
  systemd unit and `install-check.sh` the workload path. Each is adapted there.
- `test_evidence` and `test_staging` read `scripts/validation/check-hermes-candidate.py`,
  whose hash `candidates.py` fixes. The validator is copied there with that hash,
  and removed here only if nothing else uses it.
- The two end-to-end harnesses and `e2e-upgrade.sh` import moved modules. No
  gate runs them, and W7 removes them with the path they test.

Owner decisions. @buenhyden took D1 to D6 as recommended on 2026-12-23
([record](01.tasks/tsk-0001-hermes-source-move.md#owner-decisions)):

- **D1**: the plugin repository becomes the source. This replaces the decision
  of 2026-12-17 here, and the proposed ADR-0030 there, which rejects a local copy of
  the shared files.
- **D2**: the Attester goes to the same repository, as a second component with its
  own release, because it ships five modules the plugin also needs. A new
  repository would need a third place for those modules.
- **D3**: the unused Publisher moves unchanged with the Attester. The entry point is
  split and the Publisher removed later, as a separate change in the plugin
  repository, so that this move changes no behavior.
- **D4**: the observation in AC-0003 lasts 24 hours.
- **D5**: the prompt there is kept unchanged and outside the MIT license by a
  decision of 2026-12-17. It is replaced with the newer version here, and
  its license is stated again.
- **D6**: the Attester, the Publisher and the prompt are licensed under MIT, as the
  plugin files and the shared modules are.

Authority: the approval of this Plan covers the pull requests of W3, W5 and W7. A
merge, a tag, the install of W6 and the removal of W7 each need the owner at that
time. On 2026-12-24 the owner ended the submissions and ordered the plan and the
implementation of the cleanup, which widens W7. The Attester install needs root on
server A and is run by the owner.

## Dependencies

### Prerequisites

- The accepted architecture decision that records D1, D2 and D6.
- The plugin repository accepts the change under its own rules, with its own
  Spec. It changes ADR-0030, `REUSE.toml`, `prepare_ci_shared.py`, which requires
  this repository as the source, and its workflow, which runs the producer tests
  only on Windows today and needs a Linux job.
- No open change to the workload in either repository while W3 copies it.
- The owner keeps a copy of the present release directory off its disk before W6.

### Shared Resources

- The workload folder here: one writer, and no change between W3 and W7 except a
  fix that is applied in both places and recorded.
- `/opt/hermes-attester` and its timer on server A, used by W6 only.

## Work Breakdown

### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Every file has a destination and every difference a reason | None | SPEC-0005-TSK-0001 | This package | AC-0001 | CHK-0001 |
| W2 | Decisions D1 to D6 recorded, D1, D2 and D6 in an architecture decision | W1 | SPEC-0005-TSK-0001 | `docs/02.architecture/02.decisions/`, this package | AC-0001 | CHK-0001 |
| W3 | Groups A, B, C and F live in the plugin repository, which no longer reads this one | W2 | SPEC-0005-TSK-0001 | The plugin repository | AC-0002 | CHK-0002 |
| W4 | A tag there with a plugin bundle and an Attester archive | W3 | SPEC-0005-TSK-0001 | The plugin repository | AC-0002 | CHK-0001, CHK-0002 |
| W5 | One pin here names the tag, commit and hash, and the installer uses it | W4 | SPEC-0005-TSK-0001 | The pin, `install-attester.sh`, its tests, RUN-0053 | AC-0004, AC-0005 | CHK-0004 |
| W6 | The Attester runs from that tag | W5 | SPEC-0005-TSK-0001 | Server A, by the owner | AC-0003, AC-0005 | CHK-0003 |
| W7 | The submission and signing path is gone here and every consumer follows | W6 | SPEC-0005-TSK-0001 | The workload, its gates, tests and documents | AC-0001, AC-0004 | CHK-0001, CHK-0004 |

### Dependency Edges

- **W3** copies from one commit, names it in the commit message, brings the
  newer prompt, keeps the local `tools.py` and Windows tests as the source, folds
  the `winfs` patch into the module, and replaces the workload path that
  `install.py` expects in the release archive.
- **W4** compares the new bundle with the 20 installed files of tag `v0.4.11`
  and lists each difference with its reason. Server B is updated by its own
  procedure and is not a condition of this move.
- **W5** changes `install-attester.sh` to fetch the pinned tag, check the archive
  hash before it runs anything as root, and take the units from this repository.
  From its merge on, a repeated install can no longer bring back the code here.
- **W6** installs beside the present release, switches the `current` link and
  keeps the old release. Roll back by hand: switch the link, restore the units if
  they changed, reload systemd and start the timer.
- **W7** removes the path in one pull request, because the gates, the routes and the
  code depend on each other. Removed: the workload folder, the two Hermes gates and
  the candidate validator with their tests, the webhook route and the three signing
  routes, the Attester alerts and the alert of unsigned reports, the research
  dashboard, the backup mount of the Attester state, the product version entry and
  the webhook address check. Kept: the producer map, the metrics address and the image
  build of the Gateway move to `workloads/blog-gateway/`, because mail still uses the
  Gateway. The Export routes and the receiver alerts stay until the receiver on
  Windows is replaced. The owner stops the Attester right before the merge, and the
  steps on the server are in RUN-0053. The two research delivery flows and the
  exclusion of the webhook path in the n8n router follow as separate changes; the
  exclusion goes only after the webhook flow is deleted in n8n. The path rules of the
  six removed scripts and tests stay in the workflow contract for this change, because
  the gate selection refuses a changed path without a rule, and go with the next one.

A stop in W3 or W4 changes nothing here or on a host. After W5 a revert
restores the old installer. After W7 a rollback restores the files from Git.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | One destination and one copy for each file | Git trees of both repositories | Bytes only | W1, W4, W7 | Counts and hashes |
| CHK-0002 | The moved code works there | Hosted Linux and Windows jobs | No live submission | W3, W4 | Workflow runs |
| CHK-0003 | The Attester works from the tag | Timer, metrics, release path | One host and the agreed time | W6 | Observation rows |
| CHK-0004 | This repository is consistent | Hosted gates | No install proof | W5, W7 | Pull request run |

### Evidence Plan

Each repository runs its own checks on its own pull request. The Attester change
touches a signing boundary, so W3, W5 and W7 each get an independent review and a
security review. W6 is observed on the host; the owner runs every privileged
step. A failed check stops the work before the next unit.

## Promotion Map

### Durable Owners

The architecture decision of W2 owns where the source lives. The plugin
repository owns the code and its releases. RUN-0053 owns the end of the path on the
server, and the README of `workloads/blog-gateway/` owns the settings of the Gateway.

### Consumer Updates

W7 updates the gates, the policy, the runbook and the READMEs together. SPEC-0005-TSK-0001
records the Promotion Receipt after acceptance.
