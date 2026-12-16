---
title: "A09 Runners and Bots Task for Package 6.1.0"
version: "0.4.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0068"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-15"
---

# A09 Runners and Bots Task for Package 6.1.0

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the task payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Scope

##### Objective and Parent

Own AC-0078 and W77 in the [Spec](../spec.md) and [Plan](../plan.md): step 11 of 16 (`docker/A09-RUNNERS-BOTS`) of package 6.1.0. It puts the 7/14/0/trusted wait periods in one typed policy that Renovate and the manual release-age gate both apply, makes the gate count only from a verifiable upstream release time and artifact identity, checks the workflows and bots against the trust boundary, and documents the writer freeze a remote reset needs.

##### Inputs and Authority

The package's A09 prompt (sections 4-6), design D08 and the Renovate research; A08 (#1694, base `9303ced61`). PRs #1492, #1495, #1496, #1683, #1684 and #1685 were read with `gh pr view` / `gh pr list` only. No workflow was re-run, Renovate was not run against GitHub, the live Renovate container and timer were not touched, and branch protection was neither read nor changed.

#### Execution Log

##### Work Performed

###### One policy, two consumers

- `infra/09-platform-ops/renovate/release-age-policy.json` (new, the only new file) holds patch, minor and digest 7 days, major 14, security 0, trusted default 2 and allowed 1 to 3, and `trusted_entries` (empty: the owner has listed no trusted package). The gate refuses a policy that differs from these values (exit 2, `invalid_policy`).
- `scripts/lib/supply_chain/release_age_gate.py` reads it. A candidate needs `update_type` (`patch`, `minor`, `major`, `digest`), the replaced artifact `previous` (or `"first_adoption": true` with none), and an upstream `published_at`. The verified security path stays the exact R61 exception (advisory, service, target, digest, approver, window, single use), so a backport security fix is bound by its exact target, not by its update type. Labels, author names and free text are never read.
- `renovate.json5` adds one all-managers `matchUpdateTypes: ["major"]` rule with `minimumReleaseAge: "14 days"`. `renovate_findings` (run by `tests.lib.supply_chain.test_release_age_gate`, which CI already runs) rejects a different base or major age, a scoped or missing major rule, any automerge, a delay inside `vulnerabilityAlerts`, a release-age rule not in the policy, a missing trusted rule and an expired trusted entry.

###### Renovate version and supported fields

The pinned image is `renovate/renovate:44.264.1-full@sha256:65aafc5b…`; Context7 served the 44.232.1 documentation as the closest indexed release. Fields used: `minimumReleaseAge` (top level and in `packageRules`), `matchUpdateTypes`, `matchDatasources`, `matchPackageNames`, `matchSourceUrls` (trusted rules, none yet) and the existing `minimumReleaseAgeBehaviour: timestamp-optional`. All are current options. Documented behaviour: security updates bypass any `minimumReleaseAge`, `minimumReleaseAgeBuffer` (default 30 minutes) applies only together with `minimumReleaseAge`, vulnerability alerts ignore `schedule` and hourly limits, and `0 days` equals `null` since 42.19.5. So no buffer or age setting was added to `vulnerabilityAlerts`. Stated limit: the documentation does not say whether npm `--before` lock-file sync still applies to a security PR (Renovate retries without it on ETARGET); adoption is decided by the gate's 0-day exception path.

`timestamp-optional` stays (the existing tech-stack contract test requires it): an update without a release time may still open a PR, and the gate refuses its adoption as `unverified`. Digest-only updates and lock-file maintenance have no reliable Renovate release time; the gate requires the new artifact's own time and refuses one that reuses the previous artifact's.

###### Dependency PR conditions

PRs #1492 (n8n 3.4.4 bundle), #1495 (W1b) and #1496 (W2) are merged and were applied under their own conditions (not-before times, backup, owner approval at the merged SHA, off-peak windows) recorded in TSK-0042; the new default changes none of them. Open on 2026-12-15: #1683 (`renovate/github-actions`), #1684 (`renovate/nodemailer-10.x`) and #1685 (owner security branch for n8n 3.5.6). All show the owner as author because self-hosted Renovate uses the owner's token, so an actor name cannot tell Renovate from the owner; a major among them now waits 14 days before adoption.

###### Workflows

| Workflow | Event | Actor and trust | Runner | Permissions | Concurrency | Cache | Artifacts | Required context |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `ci-quality.yml` | `pull_request` to `main` (opened, synchronize, reopened); `push` to `main` | PR head untrusted, read-only token, no secret; fork PRs get no secret | `ubuntu-latest` | Workflow `contents: read`; `candidate-quality` none; `main-security` adds `security-events: write` | Per PR number or ref, cancel in progress | Setup caches disabled | `upload-artifact`, 14 days | `candidate-quality` |
| `pr-labeler.yml` | `pull_request` to `main` | Path labels only; no checkout | `ubuntu-latest` | `contents: read`, `pull-requests: write` | None (idempotent, 5 min) | - | - | - |
| `greetings.yml` | `pull_request` opened, `issues` opened | First-interaction comment only | `ubuntu-latest` | Per job: `issues` or `pull-requests: write` | None | - | - | - |
| `stale.yml` | `schedule` | Marks issues and PRs | `ubuntu-latest` | `issues`, `pull-requests: write` | None | - | - | - |
| `publish-release.yml` | `workflow_dispatch`, `main` only | Owner-dispatched tag publisher | `ubuntu-latest` | Job `contents: write` | Per version, no cancel | - | Release assets | - |

No workflow uses `pull_request_target` or `workflow_run`, so no untrusted PR gets a privileged token or a secret, and the bot PR candidate already cancels superseded runs. No workflow file was changed. Dependabot is absent and was not added. GitHub governance 2.4.0 records the actor finding, moves R129 onto the gate, and adds R131 (writer freeze before a reset), R132 (new-root required contexts only from the new head SHA; a job that never got a runner is `BLOCKED`, not `FAIL`) and R133 (ref deletion confirmed by re-reading `git ls-remote --refs origin`) with a freeze and resume table (section 4.2). The actual freeze, one-time exception and lineage binding are P17.

###### Closing 2026-12-16

Source: user

On 2026-12-16 the user directed, ahead of P17, that the Stage 03 items that can legitimately be closed are closed; the owner, @buenhyden, accepted the outstanding criteria on 2026-12-15 ("모두 수용"). Every criterion this Task decides is accepted, every Plan pair it holds has a PASS row and no required non-PASS row is unresolved, so it is completed. The open items under Remaining Conditions stay with the owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0068 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0068 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0068 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- The policy file lives beside the Renovate service because the design's `.github/dependency-policy.json` is outside this request's paths; no other policy owner was created.
- A trusted entry gives Renovate a shorter PR wait only through its exact rule; an expired entry fails the parity test until the entry and rule are removed together.
- The offline strict validator fails on the base and on this branch alike because the tracked config already needs a migration (see E09); it reported no error, and the migration is not part of this task.
- No question was asked in this change.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0078 | W77 | automated | New tests on the unchanged gate | unittest | `python3 -m unittest tests.lib.supply_chain.test_release_age_gate` | 1 | FAIL | RED: import error, no `POLICY_PATH`, `load_policy`, `renovate_findings` (scratchpad `a09/red.log`) | true | - |
| E02 | AC-0078 | W77 | automated | Commit `08c3e4afb` | unittest | same | 0 | PASS | GREEN: 27 tests | true | - |
| E03 | AC-0078 | W77 | automated | Review counterexamples on `08c3e4afb` | unittest | same | 1 | FAIL | RED: 7 failures, 12 errors (previous time not checked, source ignored, no previous required, no `now` in parity) (`a09/red-review.log`) | true | - |
| E04 | AC-0078 | W77 | automated | Commits `ee6354d1b` and `1ee91a016` (tracked parity at the real clock) | unittest | same | 0 | PASS | GREEN: 32 tests (`a09/green-review.log`) | true | E03 |
| E05 | AC-0078 | W77 | automated | This branch | unittest | `discover -s tests/lib/supply_chain`; `test_tech_stack_version_contract`, `test_sec01_version_contract`, `test_service_wiring_contracts`; `tests.lib.test_surface_ownership`, `tests.validation.test_script_manifest` | 0 | PASS | all OK | true | - |
| E06 | AC-0078 | W77 | automated | Changed Python | ruff | `ruff format --check`, `ruff check` | 0 | PASS | clean | true | - |
| E07 | AC-0078 | W77 | automated | This branch | manifest, contracts, catalog, supply chain | `check-script-manifest.py`; `check-agent-governance-contract.py`; `check-operations-catalog.py`; `check-supply-chain-policy.py --check` | 0 | PASS | all PASS | true | - |
| E08 | AC-0078 | W77 | automated | Changed documents | metadata, links, markdownlint | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode all --changed`; `markdownlint-cli2` | 0 | PASS | 0 violations, 0 link failures | true | - |
| E09 | AC-0078 | W77 | automated | `renovate.json5` on `origin/main` and on this branch | pinned image `65aafc5b…`, `--network none` | `renovate-config-validator --strict --no-global renovate.json5` | 1 | FAIL | Both "Config migration necessary" with no error; the only difference is the new major rule, so the failure predates this change | false | - |
| E10 | AC-0078 | W77 | automated | JSON inputs | python json | parse `renovate.json5` and `release-age-policy.json` | 0 | PASS | both parse | true | - |
| E11 | AC-0078 | W77 | observation | PRs #1492, #1495, #1496, #1683-#1685 | gh read-only | `gh pr view`, `gh pr list --state open` | 0 | PASS | three merged and applied under TSK-0042; three open, all authored as the owner | true | - |
| E12 | AC-0078 | W77 | review | `.github/workflows/*.yml` | YAML read | trigger, permission, runner and concurrency table above | 0 | PASS | no privileged trigger; no workflow change | true | - |
| E13 | AC-0078 | W77 | observation | PR #1696 final head `64dbec74a` | GitHub Actions | hosted `candidate-routing`, `candidate-core`, `candidate-documents`, `candidate-quality` | 0 | PASS | All required checks passed; merged as `0f48fc4c4` | true | - |
| E14 | AC-0078 | W77 | automated | `main` `586cc375d` (worktree `docs/evidence-cleanup`), 2026-12-15, with the gate merged (`0f48fc4c4`); resolves E01 | unittest, repository `.venv` Python 3.12.3 | `python3 -m unittest tests.lib.supply_chain.test_release_age_gate` | 0 | PASS | GREEN: 32 tests OK | true | E01 |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-12-15 ("b5 수용").

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0078 | accept | accepted | E01,E02,E03,E04,E05,E06,E07,E08,E10,E11,E12,E13,E14 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Hosted candidate on this change's PR: passed (E13).
- The pre-existing Renovate config migration (E09, optional, unresolved and therefore not cited by the decision) belongs to its own change.
- The live writer freeze, new-root run and ref read-back (R131-R133) are P17.
- Owner acceptance: given on 2026-12-15 ("b5 수용").

#### Handoff

##### Promotion Receipt

None: no runtime state changed.

##### Next Owner

AC-0078 is accepted; then A10-FORECAST-OBSERVABILITY.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
