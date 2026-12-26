---
title: "Hermes Source Move Task"
version: 0.1.11
type: sdlc/task
status: completed
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-26"
layer: specs
artifact_id: "SPEC-0005-TSK-0001"
parent_ids:
- "SPEC-0005-PLAN-0001"
created: "2026-12-23"
---

# Hermes Source Move Task

## Scope

### Objective and Parent

This Task executes W1 to W7 of [SPEC-0005-PLAN-0001](../plan.md).

### Inputs and Authority

Source: user. On 2026-12-23 @buenhyden asked for a plan to separate the Hermes
collection code, and for a plan of a complete move if it proved identical to the
plugin repository. The request covers the comparison and this draft. It does not
approve the Spec, the Plan or any change in the plugin repository or on a server.

#### Owner Decisions

Source: user. On 2026-12-23 @buenhyden answered "D1~D4를 권하는 대로 정하고": the
plugin repository becomes the source (D1), the Attester moves to it (D2), the
Publisher moves unchanged for now (D3) and the observation lasts 24 hours (D4).
D1 replaces the decision of 2026-12-17 once its architecture decision is
accepted. Later that day the owner answered "D5를 권하는 대로 정해 기록하고": the
prompt there is replaced with the newer version here and its license is stated
again (D5). The third answer that day, "모두 MIT로 통일하기", puts the Attester, the
Publisher and the prompt under MIT (D6) and orders PROD-ADR-0026 accepted. None of
the answers approves the Spec and Plan or any change on a server or in the plugin
repository.

#### Package Approval

Source: user. On 2026-12-23 @buenhyden was told that the approval opens the work in
the plugin repository, a Spec there, the replacement of its ADR-0030 and the pull
request that moves the files, and that a tag, the Attester install and the removal
here are asked for separately. The answer was "SPEC-0005의 Spec과 Plan을 승인 상태로
바꾸는 PR". It covers the Spec, the Plan and those pull requests. It covers no merge,
tag, install or deletion.

## Execution Log

### Work Performed

- W1, comparison: read on 2026-12-23. The repositories are not identical, so the
  Plan moves the code in steps instead of deleting it here. The Plan gives the
  reason for each of the 11 differences and names the files of each group.
- Review of the first draft, 2026-12-23: an independent read-only reviewer found that
  the Attester installer would break between the move and the removal, and that
  tests, gates and decisions of the other repository were missing. The Plan
  now pins and changes the installer in its own unit before the install.
- W2: PROD-ADR-0026 records D1, D2 and D6. It merged as `proposed` and the owner
  ordered it `accepted` on 2026-12-23.
- W7: pull request 1828 merged on 2026-12-24 as `0729e88`. Steps 1 to 3 of RUN-0053 are
  done: the owner stopped the timer of the Attester, the checkout was updated and
  Prometheus read the rules again. The webhook and the signing route answer 404, and the
  three alerts of the path are gone. On 2026-12-25 the timer is still off.
  On 2026-12-26 the owner completed Steps 4 (disabled `HermesBlogIngest`; deferred
  workflow and credential deletion stays in RUN-0053) and 5 (`blog-ingestion`
  `config.json` backed up as `config.json.bak-20261226-step5`, five obsolete `hermes`
  credentials and the `export` signer section removed, `route_producers` aligned to
  `gateway_route_producers`, container recreated healthy with `/v1/summary` 401,
  Prometheus `up=1`, and `research_mail.gmail_ingest` 0 `unknown`). Step 6 host file
  removal remains in RUN-0053 after the 7-day wait (after 2026-12-31).

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0005 | draft | approved | #package-approval |
| SPEC-0005-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0005-TSK-0001 | draft | ready | #package-approval |
| SPEC-0005-TSK-0001 | ready | in-progress | #work-performed |
| SPEC-0005-TSK-0001 | in-progress | completed | #acceptance-decision |

- W3, first step: pull request 55 of the plugin repository merged on 2026-12-23 as
  `0388b4d`. It proposes the matching decision, ADR-0031, and plans the move as
  SPEC-0079. No code moved.
- The handover moment: the owner approved on 2026-12-23 that the source changes hands
  for all files when the move merges there, and that the validator and the contract
  fixtures are licensed under MIT too. The order was "위 1~3을 승인하는 것으로 기록해".
  PROD-ADR-0026 states both now.
- W3: pull requests 56 (`984aea3`) and 57 (`5cd007d`) of the plugin repository moved
  its requirement to review and then accepted it with ADR-0031. Pull request 61 merged on 2026-12-23 as `ce698a0`.
  It took the files from `8de84e1`. The source changed hands with that merge, and the
  copy here is frozen: a defect is fixed in both places until W7 removes it.
- After W3: `_charset` in `source_check.py` let a page name any text encoding, and
  `punycode` takes quadratic time. The same limit to web encodings goes into both
  repositories. The workload README names the new source. The installed Attester keeps
  its present code until W6, and the plugin on server B until its next tag. Source: user, 2026-12-23: the order was to work on the
  changes in both repositories and to stop and report before the commit.
- W3, after the move: pull request 1820 here merged on 2026-12-23 as `a5b04b1`, and
  pull request 63 there as `cb498a3`.
- W4: the plugin repository published `v0.5.0` from commit `8cbbcc4` on 2026-12-24
  after its Windows and Linux suites passed on that commit. Against the installed
  tag `v0.4.11` the bundle differs in `plugin.yaml` (version), `source_check.py`
  (web encodings) and `winfs.py` (the former patch is part of the module).
- W5: `install-attester.sh` downloads the Attester archive of that release and keeps
  it only if its SHA-256 and its commit equal the values in the script. The program
  code of this repository is no longer installed. The systemd units still come from
  merged `origin/main`. The release to return to is
  `e2349ab82abc659f96f84bbe4e1c84e06214533a`. Source: user, 2026-12-24: the order was to change the
  installer with the pinned commit and SHA-256 and to stop before the commit.
- W5: pull request 1821 merged on 2026-12-24 as `19a9151`.
- W6, install: the owner ran the installer on server A. The release `8cbbcc4` of `v0.5.0`
  is current since 2026-12-24 00:48 KST. The observation of 24 hours (D4) ends on
  2026-12-25 00:48 KST.
- W6, interim reading at 08:53 KST: 96 of 97 runs succeeded. The run of 02:13:40 failed
  after 31 seconds with `operation_rejected`, and the next one succeeded. Its cause is
  not confirmed; the same error appeared 10 times between 2026-12-20 and the
  install, so it is not new with this release. Two real reports were signed, received at
  06:49 and 07:13 KST and attested within five minutes, and both were delivered by email
  and Telegram. The third research job had not delivered a report by then.
- The owner ended the three Hermes research jobs on 2026-12-24 and ordered their four
  alerts removed. The frozen copy here loses the promtool cases of those alerts and the
  test part that ran them. The plugin repository never took over that part, so no fix
  is due there. No new report follows, so the W6 observation rests on the two reports
  that were signed before.

- W6, reading at 21:47 KST on 2026-12-24, after 21 of 24 hours: 237 runs succeeded and
  15 failed, the last one at 15:14. All 15 hit the connection limit of 30 seconds. For
  seven of them the proxy log was read: the request had arrived, and the Gateway did not
  answer in time while the disk of the host was saturated. The same failure is recorded
  before the install. No report stayed unsigned.
- W7, source: user, 2026-12-24: after the decision that later reports are not signed, the
  owner ordered "hy-home.docker 정리에 대해 계획을 작성하고 구현". The Plan now removes the
  whole path. The order covers the change in this repository. The merge and the steps on
  the server are asked for separately.
- W7, prepared on 2026-12-24 in a separate copy: the workload, its two gates, the
  routes, the alerts and the installer are removed, and the settings that mail needs moved
  to `workloads/blog-gateway/`. The Gateway refuses an empty producer list, so the new
  producer map leaves out the rights that nobody holds.

### Blockers and Decisions

- The Gateway store was read on 2026-12-24: no `hermes` report waits for a signature
  apart from two quarantined ones, and every Export that is not held is acknowledged.
- The checks that compared the client timeouts with the n8n and proxy limits had no
  subject any more and went with the client.
- On 2026-12-23 the facts of the Plan were read again: the plugin repository has one
  later commit, `7b86687`, which touches no moved file, and the workload here still
  has 114 files. Three of them changed text about a Blog-data branch.

## Verification Evidence

### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001 | W1 | observation | `d7bc39f` here and `0dff017` in `buenhyden/hermes-producer-plugin` | Git blob hashes and file names | - | - | PASS | This Task: 114 files, 15 identical, 11 different, 88 absent; every file is in one group that the Plan names | true | - |
| E02 | AC-0002 | W3 | observation | `a4b6da0`, merged as `ce698a0`, in `buenhyden/hermes-producer-plugin` | Hosted Linux and Windows jobs of pull request 61 | - | - | PASS | `windows-producer`, `windows-portability` and `linux-attester` passed | true | - |
| E03 | AC-0002 | W3 | automated | `8de84e1` with the encoding limit | Linux, Python 3.12, PyYAML, blog-data at `main` | `python -B -m unittest discover -s .` in `tests/` of the workload | 0 | PASS | 654 tests, 5 skipped. The new test failed before the limit. An earlier run had 3 import errors from a missing module and one timing failure under load | true | - |
| E04 | AC-0002 | W4 | observation | Release `v0.5.0` of `buenhyden/hermes-producer-plugin` | GitHub release, workflow run 51364680754 | - | - | PASS | The three assets match `SHA256SUMS`, and a rebuild from the tag gives the same bytes | true | - |
| E05 | AC-0004 | W5 | observation | The release installed on server A, `e2349ab`, and `v0.5.0` | Comparison of the installed files | - | - | PASS | 16 of 21 files are equal. `source_check.py` has the encoding limit; `attester.py`, `candidates.py`, `cli.py` and `outbox.py` differ in comments only. The locked packages are the same | true | - |
| E06 | AC-0004 | W5 | automated | `a5b04b1` with the changed installer, uncommitted | Linux, Python 3.12, PyYAML, blog-data at `main` | `python -B -m unittest discover -s .` in `tests/` of the workload | 0 | PASS | 662 tests, 5 skipped. The tests of the pin failed before the change. The function that fetches the release also accepted the published `v0.5.0` archive. The script itself has not run | true | - |
| E07 | AC-0004 | W5 | review | The installer before its last corrections | Independent security reviewer, read-only | review | - | PASS | No critical or high finding, three medium and six low. The author corrected them afterwards; nobody else has read the corrections | true | - |
| E08 | AC-0003 | W6 | observation | Release `8cbbcc4` on server A, 2026-12-24 00:48 to 21:47 KST | systemd journal and the Gateway store | - | - | NOT_RUN | Interim: 237 of 252 runs succeeded until 21:47 KST and 2 reports were attested. The owner judges the result | true | - |
| E09 | AC-0001, AC-0004 | W7 | automated | The removal, uncommitted, on `b6ae74d` | Linux, Python 3.12, the installed promtool | the gate contract, compose baseline, metadata, supply-chain, route, observability and document suites, and `promtool test rules` on the remaining cases | 0 | PASS | The pull request of W7. 25 compose cases were skipped here and run hosted | true | - |
| E10 | AC-0004 | W7 | review | The removal before its last corrections | Independent code reviewer and security reviewer, both read-only | review | - | PASS | One blocker, a hash ledger that was not rewritten, one medium, a restart that could strand mail, and ten low. All were corrected afterwards; nobody else has read the corrections | true | - |
| E11 | AC-0001 | W2 | observation | PROD-ADR-0026 accepted on 2026-12-23 | GitHub PR and repository document | - | 0 | PASS | `docs/02.architecture/02.decisions/0026-hermes-source-home.md` (`status: accepted`) records D1, D2 and D6 | true | - |
| E12 | AC-0005 | W5 | observation | Pinned installer PR 1821 (`19a9151`), 2026-12-24 | Repository commit and release directory layout | - | 0 | PASS | `install-attester.sh` installs `v0.5.0` beside previous release `e2349ab` without removing it so rollback needs no rebuild | true | - |
| E13 | AC-0003, AC-0005 | W6 | observation | Owner judgement of W6 observation (`8cbbcc4` on server A, 2026-12-24) and host rollback state, 2026-12-26 | systemd journal, Gateway store, host `/opt/hermes-attester` | - | 0 | PASS | Owner accepted W6: 237/252 runs succeeded and 2 real reports were attested and delivered before research ended 2026-12-24; 15 timeouts matched pre-install host HDD saturation with 0 unsigned reports; `/opt/hermes-attester/current -> releases/8cbbcc4fda227ccec63e883d49e728d64992d698` stays intact until Step 6 deletion after 2026-12-31 | true | E08 |
| E14 | AC-0001, AC-0004 | W7 | observation | W7 merge (`0729e88`, PR 1828) and RUN-0053 Steps 1–5 live verification, 2026-12-24 to 2026-12-26 | Traefik, Prometheus, n8n, `blog-ingestion`, `mng-pg` | - | 0 | PASS | Webhook/signing routes return 404, 3 Hermes alerts removed, `HermesBlogIngest` disabled, `blog-ingestion` `config.json` reduced to 5 credentials with `export` removed and `route_producers` aligned to `gateway_route_producers` (`/v1/summary` 401, container `healthy`, Prometheus `up=1`, `research_mail.gmail_ingest` 21 `persisted` / 0 `unknown`) | true | - |

### Resolution Links

E13 resolves E08: on 2026-12-26 @buenhyden accepted W6 based on the two real reports attested and delivered before Hermes research ended on 2026-12-24, the pre-existing host HDD timeout cause of the 15 timeouts, and the zero unsigned reports remaining.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | accept | accepted | E01, E09, E11, E14 | Owner accepted, 2026-12-26 | @buenhyden | @buenhyden | - |
| AC-0002 | accept | accepted | E02, E03, E04 | Owner accepted, 2026-12-26 | @buenhyden | @buenhyden | - |
| AC-0003 | accept | accepted | E13 | Owner accepted W6 observation, 2026-12-26 | @buenhyden | @buenhyden | - |
| AC-0004 | accept | accepted | E05, E06, E07, E09, E10, E14 | Owner accepted, 2026-12-26 | @buenhyden | @buenhyden | - |
| AC-0005 | accept | accepted | E12, E13 | Owner accepted (Git rollback and `/opt/hermes-attester` intact until Step 6 after 2026-12-31), 2026-12-26 | @buenhyden | @buenhyden | - |

### Remaining Conditions

None. Deferred Step 4 workflow/credential deletion and Step 6 host file removal after the 7-day wait (after 2026-12-31) are tracked in [RUN-0053](../../../05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md#hermes-제출서명-경로-종료).

## Handoff

### Promotion Receipt

- AC-0001 to AC-0005 (W1–W7): PROD-ADR-0026 (`docs/02.architecture/02.decisions/0026-hermes-source-home.md`) (`accepted`, D1/D2/D6 source home), `buenhyden/hermes-producer-plugin` (`v0.5.0`, `8cbbcc4`, moved plugin and Attester source), [RUN-0053](../../../05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md#hermes-제출서명-경로-종료) (host shutdown steps including deferred Step 4 deletion and Step 6 removal after 2026-12-31), and [Blog-data Gateway README](../../../../infra/07-workflow/n8n/workloads/blog-gateway/README.md) (surviving mail Gateway settings and producer map) hold the durable owners named by the Promotion Map.

### Next Owner

@buenhyden, for the separately approved retirement of the package.
