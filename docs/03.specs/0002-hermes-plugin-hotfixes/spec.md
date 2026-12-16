---
title: "Hermes Plugin Profile-Home Hotfixes"
version: 0.2.0
type: sdlc/spec
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-17"
layer: specs
artifact_id: "SPEC-0002"
parent_ids:
- "REQ-0018"
- "PROD-ADR-0020"
created: "2026-12-17"
---

# Hermes Plugin Profile-Home Hotfixes

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the spec payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Goal

The research-report plugin installed on the Windows host (producer 0.4.8,
commit `84e687d`, tag `v0.4.8-843`) carries three hotfixes that this
repository's source does not: `publisher/home.py`,
`hermes-plugin/source_transport.py` and `hermes-plugin/report_file.py`, plus a
new `hermes-plugin/run_layout.py`. This repository is the source of the
plugin's `hermes-plugin/` and `publisher/` files (owner decision 2026-12-17),
so the installed code and its source diverge at the same version number.
This Spec brings the hotfixes into the source so that the producer repository
can pin a commit of this repository again with `tools.py` as its only local
pin.

The hotfixes keep a report and its source store inside the profile that
called them when one gateway process serves several profiles
([REQ-0018](../../01.requirements/0018-home-development-host.md) research
agent on the Windows host; PROD-ADR-0020 report source contract):

- `publisher/home.py` adds `windows_context_home()`, which reads the core
  loader's trusted override instead of the process `HERMES_HOME`, and
  rejects a relative, driveless or `..` path.
- `source_transport.py` passes the calling profile's home to the source
  collection child explicitly and refuses a mismatch as
  `profile_home_mismatch` before any child is created.
- `report_file.py` adds `require_private_root`, which pins every parent
  directory up to the temporary root, refuses a reparse point, and requires a
  protected private ACL on that root.

##### Consumers

- @buenhyden, who approves the change and judges the criteria.
- The Hermes owner on the Windows host, who rebuilds producer 0.4.9 on the
  pinned commit and reports its CI and install result.
- The Hermes ingestion workload README, which states the source relation.

#### Scope

##### In Scope

1. The three hotfixes and `run_layout.py` in this repository's
   `hermes-blog-ingestion` workload, as one change.
2. A test of the shared files' new behavior that runs on this repository's
   Linux CI; the producer's installed-layout test stays in the producer.
3. The README statement of the source relation and the `research-tmp-v2`
   temporary directory name.
4. The handoff to the producer repository: the commit to pin and the
   expected local pin.

##### Out of Scope

- Changes to the Hermes core (upstream issue #150687, PR #151626).
- `test_profile_home.py` and `test_registered_boundaries.py`, which exercise
  the producer's own `tools.py`, the Hermes core scope or an installed layout,
  and stay in the producer repository (owner decision P1, 2026-12-17).
- Installing 0.4.9 on the Windows host. The Hermes owner does it under their
  own procedure; this Spec records only the reported result.
- Any change to `tools.py` in this repository. The producer keeps its own
  `tools.py` as the one local pin.
- Authority. This Spec grants no deployment or host change.

#### Behavior Contract

##### Inputs and Outputs

Inputs: the producer diffs against this repository's `main` at `0284cc8a`
(three files, applied cleanly in a dry run on 2026-12-17), the producer's
`run_layout.py`, and the producer's `test_profile_home.py`, all treated as
untrusted data until reviewed.

Outputs: the four source files in this repository, equal to the installed
producer files once this repository's formatter has run (`ruff format` and
the end-of-file fix, layout only), a test that passes or skips with a declared
reason, a README that states the source relation, and a commit the producer
repository pins.

Compatibility: every new parameter defaults to the earlier behavior
(`owner_home=None`, `require_private_root=False`), and
`windows_context_home()` returns `None` off Windows, so this repository's own
callers and tests behave as before. The bundle gains `run_layout.py`, so the
update script's allowlist and the bundle test list it.

##### Failure Behavior

- A diff that no longer applies cleanly, or a resulting file whose SHA-256
  differs from the installed one, stops the change and returns to the Hermes
  owner for a fresh diff.
- A test copied with third-party code is not committed; the test here stands
  in for the core override getter.
- An undeclared test skip fails the repository gate, so a Windows-only test
  declares its skip on other platforms.

#### Acceptance Criteria

##### Criteria

- **AC-0001**: This repository's `publisher/home.py`,
  `hermes-plugin/source_transport.py`, `hermes-plugin/report_file.py` and the
  new `hermes-plugin/run_layout.py` equal the producer files at `84e687d`
  except for the layout this repository's formatter applies (`ruff format`
  and the end-of-file fix): the diff between the producer files and the
  committed files contains layout changes only, the committed SHA-256 of each
  file is recorded, and the workload's existing test suites pass unchanged.
  Producer 0.4.9 takes the committed bytes.
- **AC-0002**: A test in this repository covers the shared files' new
  behavior (the profile binding's validation in `publisher/home.py`, the
  owner-home mismatch refusal before any child is spawned in
  `source_transport.py`, and the unchanged behavior without an owner), runs
  on this repository's Linux CI, and fails against the files before the
  change; no copy of a Hermes core module is committed. The producer keeps
  `test_profile_home.py` in its own CI.
- **AC-0003**: The workload README states that this repository is the source
  of the `hermes-plugin/` and `publisher/` files, names `research-tmp-v2`, and
  names the merge commit the producer pins; the Hermes owner reports producer
  0.4.9 pinned to that commit with `tools.py` as the only local pin and its CI
  passing.

##### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | The four files equal the installed producer files apart from formatter layout | The producer files at `84e687d`, the committed files, their diff and SHA-256 | Not runtime behavior on the host | AC-0001 | Layout-only diff and hash row |
| CHK-0002 | The workload's existing suites still pass | The workload test commands | Linux CI only | AC-0001 | Test run row |
| CHK-0003 | The shared files' new behavior is tested here and the test fails without it | The test, the files before and after the change | Linux only; Windows-only report-file pinning is the producer CI's | AC-0002 | Test result rows |
| CHK-0004 | The source relation and pin are recorded | README text, producer 0.4.9 report | Owner-attested for the producer CI | AC-0003 | Review and report rows |

Each criterion is accepted only by the owner's decision in the current Task.
The static documentation checks do not prove any runtime condition.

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
