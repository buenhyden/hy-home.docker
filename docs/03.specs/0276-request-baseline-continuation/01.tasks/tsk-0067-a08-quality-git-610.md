---
title: "A08 Quality and Git Task for Package 6.1.0"
version: "0.5.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0067"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-15"
---

# A08 Quality and Git Task for Package 6.1.0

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

Own AC-0077 and W76 in the [Spec](../spec.md) and [Plan](../plan.md): step 10 of 16 (`docker/A08-QUALITY-GIT`) of package 6.1.0. It measures the current changed selector, narrows an image digest/pin update to its real consumers, makes local selection tell a first lineage state from a Git error, and keeps the PR ranges and the required aggregate as they are where they already hold.

##### Inputs and Authority

The package's A08 prompt (sections 4-6), design D07 and the Docker audit; A07 (#1693). Hosted facts were read only (`gh run view`, `gh api`): run 48330160880, job 148396390665 and PR 1528. No workflow was re-run and branch protection was not read or changed.

#### Execution Log

##### Work Performed

###### Measured cause of the over-selection

PR 1528 changed three files (`infra/04-data/neo4j/docker-compose.yml`, `infra/09-platform-ops/security-updates/update-ledger.json`, `infra/tech-stack.versions.json`). Replayed on main `e8721e2a1` in a disposable clone, the changed plan held 16 gates and 182 unittest modules (177 at the PR's own commit). Two contract edges caused it: the `operations` suite always expands `local.template-security-baseline`, whose children include the whole Compose-baseline (97 modules), wiki (5) and execution-environment (8) bundles, and the root rule for `infra/` adds the repository-integrity bundle (62), which carries the SMTP, OpenBao, session and dispatch regressions. Path rules alone cannot separate a digest bump from a service change in the same file.

###### Image-pin route (field level)

- `public_gate.image_pin_route` in `.github/workflow-contract.yml` names the `infra/` `docker-compose.yml` files, three pin manifests and the four optional bundles a pin-only change omits. `ci_gate_contract.py` refuses a route that omits a required root, an aggregate or its own pin leaf, or names a path the operations route does not own.
- `image_pin_change` in `ci_gate_runner.py` reads the same trusted ranges as the changed paths (local merge-base, index, worktree; PR `base...head` and `base..merge`; push before..HEAD). It applies only when every changed Compose line is an `image:` line of the same repository, no pin path is new or part of an initial tree, and no tracked file other than the changed paths and the manifests contains an old or new image reference or digest. Otherwise the broad route stays and `--explain` prints the reason.
- `leaf.image-pin-regressions` takes the image, ledger and tech-stack consumers out of the bundles (`test_infra_tier_layout`, `test_service_wiring_contracts`, `test_service_runtime_compatibility`, the three SEC01 version tests, `test_update_gates` and `test_tech_stack_version_contract`). It is a child of `local.template-security-baseline` beside the Compose bundle and a root of the tech-stack rules, so broad changes still run it and the full profile still reaches each module once.
- After the change, the same replay keeps supply-chain fixture and deterministic policy, Compose validation, template security, conftest, tech-stack drift and the pin leaf. After the review fix below, replayed in the pull-request context: before 18 gates and 182 unittest modules, after 15 gates and 19 modules; an n8n-style ledger-only change (`native_test` set to `PASS`) stays broad (19 gates, 182 modules, reason `no Compose image line changed`).

###### Review fix (PR #1694 held)

An independent and a security review of `23b156e04` found the route could skip required checks. Fixed in `image_pin_change`: the route needs at least one changed Compose `image:` line (a manifest-only change was narrowed without parsing anything); every added value must end in `@sha256:` and 64 lowercase hex, so digest removal, `:latest` and other floating tags keep the Compose-baseline floating-image check; removed and added image lines pair only inside one hunk with the same indentation and repository; a value containing `$` keeps the broad route. `tests/validation/test_workflow_version_bundle.py`, the only check of the n8n ledger invariants and the `build-inputs.json` hash binding of the n8n Compose file, moved from the Compose-baseline bundle into `leaf.image-pin-regressions` with its native rehearsal class kept optional, so a digest-only n8n bump still runs it and the full profile reaches it once. The contract guard comment now states that the listed optional leaves are dropped wherever reached, including under the operations template-security aggregate. `/tmp` filled up during this fix (the scratch clones count against it), so later replays and test runs used `TMPDIR=~/.cache/claude-a08-tmp`; nothing was deleted to make room.

###### Ranges, lineage and aggregate

- The ranges already matched the request: the local view combines every commit since the merge-base with `origin/main`, the index, the worktree and untracked files; the PR uses the cumulative merge-base diff plus the merge candidate; a missing push before-SHA fails closed and an all-zero one lists the initial tree. Existing tests cover staged, unstaged, untracked, rename, shallow and pre-commit index cases; new tests add several outgoing commits and a PR whose earlier commit changes a port.
- Gap fixed: with `origin/main` present but no common ancestor (a new parentless root), the local selector dropped committed work and could select nothing without saying so. `local_lineage` now separates `merge-base`, `unborn`, `no-origin` and `unrelated`; an unrelated root compares its whole HEAD tree, and an unverifiable HEAD, ref or merge-base fails closed. Without `origin/main` the working-tree view stays, and `--explain` names the base. Selection reads no tag, so a repository with no tags behaves the same.
- The `candidate-quality` aggregate already runs on every PR (`always()`, no path filter), accepts only a successful routing job and `true:success` or `false:skipped` per shard, and rejects failed, cancelled, unknown or missing outputs. Unchanged.
- The pre-push guard only refuses `main`; outgoing selection runs through `run-ci-gate.py --profile changed`. Git hooks remain bypassable by `--no-verify`; the hosted PR candidate is the authority.

###### Rules and checks

`validation-routing.md` 1.5.0 adds R152 (image-pin route) and R153 (local lineage) with their checks. No documentation rule became a new validator and no whole-repository scan was narrowed besides the route above.

###### Timing

| Sample | Queue | Setup | Check | Post | Source |
| --- | --- | --- | --- | --- | --- |
| Hosted run 48330160880 job 148396390665 (before) | 25 s (created 14:57:08, started 14:57:33) | 19 s (job setup to Compose CLI check) | 678 s (`Run changed candidate validation`) | 3 s | `gh api` job steps, read-only |
| Local outgoing, PR1528 replay, before | - | 0.77 s selection | NOT_RUN | - | `run-ci-gate.py --profile changed --explain` |
| Local outgoing, PR1528 replay, after | - | 0.53 s selection | 103.7 s pin leaf (`ci_gate_adapters.py run-unittest`, 8 modules) | - | same |
| Local staged commit (selector commit `23b156e04`, 10 files) | - | not separable | 3.34 s total for all pre-commit and commit-msg hooks | - | installed hooks on `git commit` |

###### Closing 2026-12-16

Source: user

On 2026-12-16 the user directed, ahead of P17, that the Stage 03 items that can legitimately be closed are closed; the owner, @buenhyden, accepted the outstanding criteria on 2026-12-15 ("모두 수용"). Every criterion this Task decides is accepted, every Plan pair it holds has a PASS row and no required non-PASS row is unresolved, so it is completed. The open items under Remaining Conditions stay with the owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0067 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0067 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0067 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- Hosted selection for this change was observed on its PR (E11, PASS).
- The route trusts a literal value search for consumers. A consumer that derives an image value without naming it needs its own route; this is recorded as a review limit in R152.
- Local replay of the before-change bundle execution was not run (hosted 678 seconds is the reference); only selection and the pin leaf were timed locally.
- No question was asked in this change.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0077 | W76 | observation | PR 1528, run 48330160880 | gh read-only | `gh api .../compare`, `gh api .../jobs/148396390665` | 0 | PASS | 3 changed files; check step 678 s | true | - |
| E02 | AC-0077 | W76 | automated | Disposable clone of main with the PR1528 change shape | one-off scratch script | changed plan before and after | 0 | PASS | before 16 gates, 182 modules; after 13 gates, 18 modules, `image-pin route applied` | true | - |
| E03 | AC-0077 | W76 | automated | Main code with the new tests | unittest | new lineage, pin and route tests on a main clone | 1 | FAIL | RED: 6 errors (no `image_pin_change`, `local_lineage`, `image_pin_route`); main returned `()` for a parentless root with a committed file | true | - |
| E04 | AC-0077 | W76 | automated | Branch `feat/a08-quality-git` | unittest | `discover -s tests/lib/gate` | 0 | PASS | 207 tests OK | true | - |
| E05 | AC-0077 | W76 | automated | Same | unittest | `test_ci_gate_execution_context`, `test_ci_gate_model`, `test_ci_gate_plan`, all `test_*ci_routing`, `test_surface_ownership`, `test_script_manifest` | 0 | PASS | 324 tests OK | true | - |
| E06 | AC-0077 | W76 | automated | Same | adapter | `ci_gate_adapters.py run-unittest` with the pin leaf modules | 0 | PASS | all modules OK, 103.7 s | true | - |
| E07 | AC-0077 | W76 | automated | Same | ruff, manifest, contracts, actionlint | `ruff format --check`, `ruff check`; `check-script-manifest.py`; `check-agent-governance-contract.py`; `check-github-workflow-contract.py`; `actionlint` | 0 | PASS | clean; the workflow file is unchanged | true | - |
| E08 | AC-0077 | W76 | automated | Changed documents | document metadata, markdownlint | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `markdownlint-cli2` | 0 | PASS | 0 violations | true | - |
| E09 | AC-0077 | W76 | automated | This branch | runner | `run-ci-gate.py --profile changed --explain` | 0 | PASS | broad route: `.github/workflow-contract.yml is not an image pin surface`; base `merge-base e8721e2a1` | true | - |
| E10 | AC-0077 | W76 | observation | This change's index | installed pre-commit hooks | `git commit` | 0 | PASS | commit `23b156e04`: every hook passed or had no input; 3.34 s wall | false | - |
| E11 | AC-0077 | W76 | observation | PR #1694 final head `2e7484112` | GitHub Actions | hosted `candidate-routing`, `candidate-core`, `candidate-documents`, `candidate-quality` | 0 | PASS | All required checks passed; merged as `9303ced61` | true | - |
| E12 | AC-0077 | W76 | automated | Commit `23b156e04` with the review counterexample tests | unittest | `-k image_pin tests.validation.test_ci_gate_plan` | 1 | FAIL | RED: 9 failures; manifest-only, digest removal, `:latest`, floating tag, re-indent, cross-hunk move and `$` cases narrowed, and the pin leaf lacked `test_workflow_version_bundle` | true | - |
| E13 | AC-0077 | W76 | automated | Review fix on `feat/a08-quality-git` | unittest, adapter, replay | the E04/E05 suites, `run-unittest test_workflow_version_bundle`, PR1528 and ledger-only replays | 0 | PASS | GREEN: see the review fix; replay 182 to 19 modules, ledger-only stays broad | true | - |
| E14 | AC-0077 | W76 | automated | `main` `586cc375d` (worktree `docs/evidence-cleanup`), 2026-12-15: the five tests `23b156e04` added (`CiGateRunnerContractTests.test_local_lineage_separates_first_states_from_errors`, `test_image_pin_change_requires_image_lines_and_closed_consumers`, `test_image_pin_route_keeps_pin_checks_and_drops_unrelated_bundles`, `test_full_profile_reaches_each_unittest_module_once`; `PublicSuiteRegistryTests.test_image_pin_route_only_omits_optional_leaf_bundles`); resolves E03 | unittest, repository `.venv` Python 3.12.3 | new lineage, pin and route tests on a main clone | 0 | PASS | GREEN: 5 tests OK on main with the A08 code merged (`9303ced61`) | true | E03 |
| E15 | AC-0077 | W76 | automated | `main` `586cc375d` (worktree `docs/evidence-cleanup`), 2026-12-15, with the review fix merged (`9303ced61`); resolves E12 | unittest, repository `.venv` Python 3.12.3 | `-k image_pin tests.validation.test_ci_gate_plan` | 0 | PASS | GREEN: 2 tests OK (the counterexamples run as subtests of `test_image_pin_change_requires_image_lines_and_closed_consumers`) | true | E12 |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-12-15 ("b5 수용").

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0077 | accept | accepted | E01,E02,E03,E04,E05,E06,E07,E08,E09,E10,E11,E12,E13,E14,E15 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None for AC-0077: the hosted checks passed (E11), E03 and E12 are resolved by E14 and E15, and the owner accepted it on 2026-12-15.

#### Handoff

##### Promotion Receipt

None: no runtime state changed.

##### Next Owner

AC-0077 is accepted; then A09-RUNNERS-BOTS. Pending for A09: runner allocation and queue classification (runner missing, billing, queue, install, check, upload) for hosted jobs.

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
