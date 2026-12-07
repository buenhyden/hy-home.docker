---
title: "D-CI v12 Python Interpreter Task"
version: "0.4.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-08"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0035"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-04"
---

# D-CI v12 Python Interpreter Task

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

Own AC-0036 and W35 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-04 (KST) the user asked, in this chat, to run `prompts/docker/01_D-CI.md` of the workspace task prompt package v12, limited to that prompt, through commit, push, PR and merge. The user chose to merge D-FIRE stage 1 (#1456, merged at `c39be17e1`) first and start D-CI from that `main` ("#1456 병합 후 D-CI"), and, when the v12 D-FIRE prompt arrived during this work, to finish D-CI before it ("D-CI 마무리 후 D-FIRE"). Work runs on branch `feat/d-ci-v12`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Scope and difference (D-CI-T01)

Five workflows exist; Python runs in five jobs. `candidate-core`, `candidate-documents` and `main-security` set up 3.14.8 and resolve, re-permission, hash and pass the executable as `TRUSTED_PYTHON_PATH`. `candidate-routing` ran `/usr/bin/python3 -ES` with no setup, and the release job ran `python3` from the runner's PATH. `greetings`, `pr-labeler` and `stale` run no Python. Outside the workflows, the only non-evidence 3.14.8 references were these pins; older Task evidence keeps its value. `ci_gate_evidence.local_toolchain_mismatch` already reads the one `ci-quality.yml` pin and requires memfd sealing and the locked packages locally. No file overlaps with D-FIRE stage 1, which was merged first.

###### Target (D-CI-T02)

CPython 3.14.10 was released on 2026-10-25, and the `actions/python-versions` build `3.14.10-40336797752` was published on 2026-10-26 for Ubuntu 22.04, 24.04 and 26.04 on x64 and arm64, so the seven-day wait is met. 3.15.2 is the latest stable release and stays a later candidate: a minor-line change needs its own dependency and gate verification. `ci-quality.yml` stays the single authority: no `.python-version`, no version file, no range, no free-threaded variant.

###### Implementation (D-CI-T03)

- The three `ci-quality.yml` pins move to `3.14.10`.
- `candidate-routing` gains the same pinned `actions/setup-python` step and runs `"$python_path" -ES` after resolving `type -P python3`, removing group and other write permission; the absolute Git path, merge-parent check and prepared plan are unchanged.
- The release job sets up the same pin and runs `release.py` by its resolved path; `release.py`'s children are `git` and `gh`, not Python.
- `github_workflow_contract.py`: the routing projection is checkout, the candidate-core Python setup step and the audited route step; a new rule over every workflow requires each job that runs Python to set up one exact `X.Y.Z` with no other input before its first Python step, refuses a Python run by name, and refuses two different pins across workflows. The action registry lists the release workflow as a `setup-python` consumer.

###### Lock and build (D-CI-T04)

The controller lock has one marker (`python_full_version < '3.13'`), which evaluates the same on 3.14.8 and 3.14.10, so the lock is unchanged and not regenerated. The installed uv 0.13.1 has no 3.14.10 download; the official hosted build was downloaded to the session scratch directory, but running it locally was refused by the session's permission classifier, so a local install is NOT_RUN. The hosted `candidate-core` and `candidate-documents` jobs installed the lock with `--require-hashes` on 3.14.10 (E06).

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0035 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0035 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0035 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- 2026-12-04: the owner chose to merge D-FIRE stage 1 first and to finish D-CI before the v12 D-FIRE prompt.
- Runtime containers (Python 3.15.2), Airflow (3.13), labs (3.12), package `requires-python` and the Ruff `py311` target keep their own owners; the Wiki W-CI is handed off, not run here.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0036 | W35 | observation | `actions/python-versions` manifest and releases, 2026-12-04 | GitHub REST API | Read the 3.14.10 entry and release date | 0 | PASS | 3.14.10 stable, Ubuntu 22.04/24.04/26.04 x64 and arm64, published 2026-10-26 | true | - |
| E02 | AC-0036 | W35 | automated | New tests on `c39be17e1` workflows | Python 3.12 (.venv) unittest | `python -m unittest -k python_job_runs -k pin_drift -k routing_runs tests.lib.gate.test_github_workflow_contract` | 1 | FAIL | Witnessed RED: all five Python jobs, four drift cases and the routing case fail before the change | true | - |
| E03 | AC-0036 | W35 | automated | Branch with the change | Python 3.12 (.venv) unittest | `python -m unittest -k python_job_runs -k pin_drift -k routing_runs tests.lib.gate.test_github_workflow_contract` | 0 | PASS | The three new tests pass | true | E02 |
| E05 | AC-0036 | W35 | automated | Branch with the change | Python 3.12 (.venv) unittest; `check-github-workflow-contract.py` | `python -m unittest tests.lib.gate.test_github_workflow_contract tests.lib.gate.test_ci_gate_evidence tests.validation.test_p09_ci_routing`; `python scripts/validation/check-github-workflow-contract.py` | 0 | PASS | 98 tests; workflows=5, jobs=10, actions=9 with no finding | true | - |
| E06 | AC-0036 | W35 | automated | PR #1457 head `66e8639b9` | GitHub Actions `CI Quality Gates` run 47264908970 (jobs 144813225316, 144813225355, 144813055977) | `candidate-core`, `candidate-documents`, `candidate-routing`, `candidate-quality` | 0 | PASS | `Successfully set up CPython (3.14.10)`; `TRUSTED_PYTHON_VERSION: Python 3.14.10`; the controller lock installed 36 packages with `--require-hashes` in both candidate jobs; routing selected on 3.14.10 | true | - |
| E04 | AC-0036 | W35 | automated | Official 3.14.10 build | uv pip with `--require-hashes` | Install the controller lock locally | - | NOT_RUN | Running the downloaded interpreter was refused by the session permission classifier; uv 0.13.1 has no 3.14.10 | false | - |
| E07 | AC-0036 | W35 | observation | `main` `5d4c89dea` push, 2026-12-05 01:00Z | GitHub Actions `CI Quality Gates` run 47458427214, job 145477653779 (`main-security`) | Read the job log | 0 | PASS | `main-security` ran on `main` after the merge: runner image `ubuntu-26.04`, `Successfully set up CPython (3.14.10)`, `TRUSTED_PYTHON_VERSION: Python 3.14.10`, and `uv pip install --python <trusted path> --require-hashes -r scripts/requirements-controller.lock` installed 36 packages into `/opt/hostedtoolcache/Python/3.14.10/x64`; the four candidate jobs were skipped on push as designed | true | - |
| E08 | AC-0036 | W35 | observation | `actions/python-versions` manifest and releases, 2026-12-05 | GitHub REST API | Recheck the 3.14 line and the newest stable | 0 | PASS | 3.14.10 is still the newest 3.14 patch (release 2026-10-26); its Linux builds cover Ubuntu 22.04, 24.04 and 26.04 x64 and arm64. The newest stable is 3.15.2; adopting a new minor needs the dependency, check and policy review the Spec keeps open, so the pin stays 3.14.10 | true | - |
| E09 | AC-0036 | W35 | automated | `main` `5d4c89dea` | Python 3.12 (.venv); `check-github-workflow-contract.py`; unittest | `python scripts/validation/check-github-workflow-contract.py`; `python -m unittest tests.lib.gate.test_github_workflow_contract tests.lib.gate.test_ci_gate_evidence tests.validation.test_p09_ci_routing` | 0 | PASS | Contract PASS (workflows=5, jobs=10, actions=9) and 98 tests OK. All five Python jobs pin `3.14.10`; `candidate-routing` sets it up and runs `"$python_path" -ES` as `_ROUTE_STEP` requires; the release job resolves the interpreter with `readlink -f` after its own setup. The uv and setup-python caches are disabled (`enable-cache: false`, `package-manager-cache: false`), so no other interpreter's environment is restored. No regression found, so no workflow file changes | true | - |
| E10 | AC-0036 | W35 | automated | `main` `5d4c89dea` | Python 3.12.3 (.venv), not 3.14.10 | `python scripts/operations/release.py validate` (the read-only subcommand) | 0 | PASS | `PASS: main changelog format`. `publish` was not run: it creates a tag and draft and needs separate release authority | true | - |
| E11 | AC-0036 | W35 | observation | `actions/python-versions` manifest and CPython tags, 2026-12-07 | GitHub REST API | Recheck the 3.14 line and the newest stable for v15 D-CI-T02 | 0 | PASS | 3.14.10 is still the newest stable 3.14 patch (newest CPython tag `v3.14.10`); its Linux x64 builds cover Ubuntu 22.04, 24.04 and 26.04. The newest stable overall is 3.15.2. The v15 requirement (CURRENT_REQUIREMENTS row 61) asks for exactly 3.14.10 and not to go below a higher accepted baseline, so the pin stays 3.14.10 | true | - |
| E12 | AC-0036 | W35 | automated | `main` `904b4af73` | Python 3.12.3 (.venv), not 3.14.10; `check-github-workflow-contract.py`; unittest; `release.py validate` | `python scripts/validation/check-github-workflow-contract.py`; `python -m unittest tests.lib.gate.test_github_workflow_contract tests.lib.gate.test_ci_gate_evidence tests.validation.test_p09_ci_routing`; `python scripts/operations/release.py validate` | 0 | PASS | Contract PASS (workflows=5, jobs=10, actions=9), 98 tests OK, `PASS: main changelog format`. `git diff 5d4c89dea origin/main -- .github/workflows .github/actions` is empty and `scripts/requirements-controller.lock` is unchanged (SHA-256 `6999f558e4bda4ef4fe4c7d80a05229f72e469a7fd86ce6b5300badcf99baabe`), so the five `3.14.10` pins, the `-ES`/`_ROUTE_STEP` routing contract and the disabled caches checked in E09 still hold. `publish` was not run | true | - |
| E13 | AC-0036 | W35 | observation | GitHub Actions `CI Quality Gates`: `main` push run 47833299822 (`904b4af73`) and pull request run 47832569030 (#1536) | Job logs | Read the setup and trusted-path lines of each Python job | 0 | PASS | `main-security` (job 146677532920): `Successfully set up CPython (3.14.10)`, trusted path `/opt/hostedtoolcache/Python/3.14.10/x64/bin/python3.14`, `uv pip install --require-hashes` into the 3.14.10 environment. `candidate-routing` (146674980745), `candidate-core` (146675141088) and `candidate-documents` (146675141026): CPython 3.14.10; core and documents report `TRUSTED_PYTHON_VERSION: Python 3.14.10`. `candidate-quality` only aggregates the three candidate jobs and runs no Python. `publish-release.yml` has no run, so the release job's runtime interpreter is still unobserved | true | - |

##### Resolution Links

E04 (local lock install on 3.14.10) stays NOT_RUN. E07 shows the same lock installed with `--require-hashes` into 3.14.10 on the hosted `ubuntu-26.04` runner, a different platform and method, so it is linked here rather than as a formal resolution.

E03 resolves E02 with the same suite after the change.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0036 | accept | accepted | E01,E03,E05,E06,E07,E08,E09,E10,E11,E12,E13 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- `main-security` on `main` with 3.14.10 is observed (E07); this condition is closed.
- The release workflow's `publish` path is not run; it follows the owner's release procedure and is verified only statically and by the read-only `validate` subcommand (E09, E10).
- The local 3.14.10 lock install (E04) is not run; the hosted run (E07) covers Ubuntu x64 only.
- W-CI for the Wiki repository is handed off below; it is not run here.
- 2026-12-06: the owner accepted AC-0036 in this chat ("D-CI AC-0036 수용") with two known limits kept visible: the local 3.14.10 lock install (E04) stays NOT_RUN and the release `publish` path is not executed (E10 ran only `validate`).
- 2026-12-07 (v15 D-CI): rechecked on `main` `904b4af73` without changes (E11–E13). 3.14.10 is still the newest 3.14 patch and the required exact version; no workflow or lock changed since E09; the latest hosted runs used 3.14.10 in all four Python jobs that ran. The two accepted limits are unchanged: E04 NOT_RUN and the release `publish` path not run (no `publish-release.yml` run exists).
- 2026-12-08 (v15 D-CI T05, T06 review): AC-0036 is accepted and no work unit of this Task is open, so the Task closes. T05: the accepted limits stay visible and are not acceptance gaps: E04 (local 3.14.10 lock install) NOT_RUN, covered on Ubuntu x64 by the hosted install (E07); the release `publish` path is run only by its owner's release procedure. T06: the Wiki W-CI contract is in the handoff below; no source change was needed.

#### Handoff

##### Promotion Receipt

The 3.14.10 pins, the routing and release setup steps, the interpreter rule in the workflow contract and its tests.

##### Next Owner

The Task is completed with AC-0036 accepted. @buenhyden for any release publication; the Wiki owner for W-CI.

The Wiki W-CI prompt takes this contract from Docker:

- Target: exact CPython `3.14.10`, the general (not free-threaded) build, through `actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97`; no ranges such as `3.x` or `>=3.14`.
- Every job that runs Python sets it up before the first Python call and runs the resolved absolute interpreter; a job never falls back to the runner's default `python3`.
- Locks install with `--require-hashes` into that interpreter; caches are off or keyed by interpreter patch, OS, architecture and lock digest.
- Docker evidence: PR #1457 run 47264908970 (candidate jobs, E06) and `main` run 47458427214 (`main-security`, E07), both `Successfully set up CPython (3.14.10)` on `ubuntu-26.04`.
- 3.15.2 is the newest stable but not adopted here (E08); the Wiki follows the same target unless its own owner decides otherwise.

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
