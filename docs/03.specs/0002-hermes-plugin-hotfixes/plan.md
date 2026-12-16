---
title: "Hermes Plugin Profile-Home Hotfixes Plan"
version: 0.2.0
type: sdlc/plan
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-17"
layer: specs
artifact_id: "SPEC-0002-PLAN-0001"
parent_ids:
- "SPEC-0002"
created: "2026-12-17"
---

# Hermes Plugin Profile-Home Hotfixes Plan

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the plan payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Outcome

This Plan brings the three installed hotfixes and `run_layout.py` into the
`hermes-blog-ingestion` workload (W1), adds a Linux test of the shared
files' new behavior (W2), and records the source relation and the commit the
producer repository pins (W3), for the criteria of [SPEC-0002](spec.md).

##### Constraints

- The three diffs were produced against `main` at `0284cc8a` and applied
  cleanly in a dry run on 2026-12-17; the dependency
  `acl_policy.private_acl_problems(require_protected=)` already exists here.
- `tools.py` in the producer calls the new parameters and
  `home.windows_context_home`, so the three files land together in one change.
- This repository's `hermes-plugin/` has no `home.py`; the producer bundle
  places `publisher/home.py` beside the plugin modules. W1 confirms this with
  the bundle test before merging, and adds `run_layout.py` to the update
  script's allowlist and the bundle test, with a test that the list equals the
  plugin folder.
- This repository's commit checks run `ruff format` (88 columns, double
  quotes) and an end-of-file fix, which re-lay all four files without a logic
  change; the committed bytes therefore differ from the producer's, and
  producer 0.4.9 takes the committed bytes (owner decision 2026-12-17).
- The producer tag `v0.4.8-843` is public and serves the four files directly
  (their SHA-256 values match the transferred copies), so later exchanges go
  through the two repositories' pull requests, with no secret, internal
  address, user path or report content in them.
- The pin commit `ce993b1c` no longer exists here because P17 replaced the
  history with one new root; the producer pins the W1 to W3 merge commit.
- The transferred `hermes_constants.py` is a copy of a Hermes core module and
  is not committed; W2 stands in for the override getter in the test.
- This repository has no Windows CI job; Windows tests skip with a declared
  reason on Linux, and their Windows result comes from the producer
  repository's CI or the Windows host.

Owner decisions of 2026-12-17: this repository is the source of the
`hermes-plugin/` and `publisher/` files; `run_layout.py` joins it;
the test placement of K2 is replaced by P1 (the producer keeps
`test_profile_home.py` and `test_registered_boundaries.py`);
this package is SPEC-0002 and the TLS trust work is SPEC-0003; producer 0.4.9
pins this package's merge commit with `tools.py` as its only local pin.

#### Dependencies

##### Prerequisites

- The producer's `run_layout.py` at `84e687d`, delivered by the Hermes owner
  without secrets or user paths.
- The owner's approval of this package.

##### Shared Resources

- The `hermes-blog-ingestion` workload source and its tests.
- The producer repository, which pins the result.
- The Task [SPEC-0002-TSK-0001](01.tasks/tsk-0001-port-hotfixes.md), the only
  place evidence is written.

#### Work Breakdown

##### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | The three hotfixes and `run_layout.py` in the workload, each equal to the producer file at `84e687d` apart from formatter layout, with the existing suites passing | None | SPEC-0002-TSK-0001 | `publisher/home.py`, `hermes-plugin/source_transport.py`, `hermes-plugin/report_file.py`, `hermes-plugin/run_layout.py`, and the CI route for new files | AC-0001 | CHK-0001, CHK-0002 |
| W2 | A Linux test of the shared files' new behavior that fails without it | W1 | SPEC-0002-TSK-0001 | The workload's `tests/test_profile_home_shared.py` | AC-0002 | CHK-0003 |
| W3 | The README states the source relation and `research-tmp-v2`, and the producer pins the merge commit as 0.4.9 | W1, W2 | SPEC-0002-TSK-0001 | The workload README; producer evidence as a report | AC-0003 | CHK-0004 |

##### Dependency Edges

**W1: port the source files.**

- Apply the three diffs and add `run_layout.py` from the tag, run the
  repository formatter, confirm the diff against the producer files is layout
  only, and record each committed SHA-256.
- Run the workload's Linux test suites, including the plugin bundle test, and
  add a CI route for any new file the workflow contract requires.
- Stop: a diff that does not apply, a difference beyond layout, or a failing
  existing test returns the file to the Hermes owner for a fresh diff.

**W2: the shared-file test.**

- The received `test_profile_home.py` imports the installed layout, the
  producer's own `tools.py` and the Hermes core scope, so it stays in the
  producer (owner decision P1, 2026-12-17).
- Add `tests/test_profile_home_shared.py`, which loads `publisher/home.py` and
  `source_transport.py` directly, stands in for the core override with a
  namespace object, and runs on Linux; the P11 Hermes gate discovers it.
- Confirm it fails against the files before the change.

**W3: record and hand off.**

- Update the workload README: the source relation, `research-tmp-v2`, and the
  producer's local pin.
- After merge, send the merge commit to the Hermes owner, who rebuilds
  producer 0.4.9 on it with `tools.py` as the only local pin, runs its CI and
  `test_profile_home.py` on Windows, and reports the results.
- Stop: a producer CI failure returns to the Hermes owner; the tag waits for a
  passing CI.

#### Verification Plan

##### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | The four files equal the installed producer files apart from formatter layout | Producer files at `84e687d`, committed files, diff, SHA-256 | Not host runtime behavior | W1 | Layout-only diff and hash row |
| CHK-0002 | The workload's existing suites still pass | Workload test commands | Linux CI only | W1 | Test run row |
| CHK-0003 | The shared files' new behavior is tested here and the test fails without it | The test, the files before and after the change | Linux only; Windows-only report-file pinning is the producer CI's | W2 | Test result rows |
| CHK-0004 | The source relation and pin are recorded | README text, producer 0.4.9 report | Owner-attested for producer CI | W3 | Review and report rows |

##### Evidence Plan

Evidence goes to the Task with an honest result from the Registry result
domain. The Linux checks run in this repository's CI at the pull request; the
Windows results are reported by the Hermes owner and recorded as
`owner-attested`. Nothing in this package changes a host.

#### Promotion Map

##### Durable Owners

On acceptance, the source relation and the temporary directory name live in
the Hermes ingestion workload README, and the producer's pinned commit is
recorded there.

##### Consumer Updates

- The workload README: updated in W3, with the receipt in
  [SPEC-0002-TSK-0001](01.tasks/tsk-0001-port-hotfixes.md).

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
