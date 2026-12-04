---
title: "D-CI v12 Python Interpreter Task"
version: "0.1.0"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-04"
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

##### Resolution Links

E03 resolves E02 with the same suite after the change.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0036 | accept | pending | E01,E03,E05,E06 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

- `main-security` runs only on `main` after the merge; its 3.14.10 run is observed then, not in the PR.
- The release workflow change is verified statically only; no release is published to test it.
- W-CI for the Wiki repository is handed off with the same target, the exact build and this contract; it is not run here.
- Owner acceptance of AC-0036 is pending.

#### Handoff

##### Promotion Receipt

The 3.14.10 pins, the routing and release setup steps, the interpreter rule in the workflow contract and its tests.

##### Next Owner

@buenhyden for acceptance; then the v12 D-FIRE prompt.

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
