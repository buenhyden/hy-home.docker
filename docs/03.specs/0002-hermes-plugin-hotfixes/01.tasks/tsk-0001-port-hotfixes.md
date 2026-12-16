---
title: "Hermes Plugin Profile-Home Hotfixes Task"
version: 0.2.0
type: sdlc/task
status: in-progress
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-17"
layer: specs
artifact_id: "SPEC-0002-TSK-0001"
parent_ids:
- "SPEC-0002-PLAN-0001"
created: "2026-12-17"
---

# Hermes Plugin Profile-Home Hotfixes Task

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

This Task executes and records the work units W1 to W3 of
[SPEC-0002-PLAN-0001](../plan.md) for the criteria AC-0001 to AC-0003 of
[SPEC-0002](../spec.md). It is the only place execution state and evidence for
the package are written.

##### Inputs and Authority

###### Package Approval
<!-- core-payload-level:4 -->

Source: user. On 2026-12-17 @buenhyden answered "N1–N4 A", which approved
SPEC-0002 (decision N1: merge it and start W1), so the Spec and Plan are
`approved` and this Task moved to `ready`.

###### Work Start
<!-- core-payload-level:4 -->

Source: user. The same N1 approval started W1; on 2026-12-17 the owner also
chose P1-A ("The SPEC-0002 test (revising K2): Option: A"), so this Task is
`in-progress`. The transferred diffs and the producer files were treated as
untrusted data; nothing from them was run.

#### Execution Log

##### Work Performed

W1 to W3 are in this change.

###### Lifecycle Events
<!-- core-payload-level:4 -->

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0002 | draft | approved | #package-approval |
| SPEC-0002-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0002-TSK-0001 | draft | ready | #package-approval |
| SPEC-0002-TSK-0001 | ready | in-progress | #work-start |

- W1 (AC-0001): the three diffs applied to `main` reproduce the tag
  `v0.4.8-843` files exactly, and `run_layout.py` came from that tag. Each of
  the four committed files equals the repository formatter applied to the tag
  file. The update script's allowlist and the bundle test now list
  `run_layout.py`, and a new case checks that list against the plugin folder.
  Committed SHA-256:
  - `run_layout.py`: `410da50c07e26b87efd8b16035d44df9b99e22321053afc9e2752712e3d0eef4`
  - `report_file.py`: `69847ef28d98e818a23762a2bcc08d41e760365a8169e9013428ea044a139d02`
  - `source_transport.py`: `cc08ec5907291698853c186373093441bd3d6e9484688334973d63b0c938d9e4`
  - `publisher/home.py`: `556edfa8b32531f6339816dbf1334aa78106c27f9dda3af9fa135f4da265812c`
- W2 (AC-0002): `tests/test_profile_home_shared.py`, 11 cases, passes; against
  the files before the change 11 error and 1 fails (10 cases then). The P11
  Hermes gate finds it by name and the workload's existing CI route covers it,
  so no route was added.
- W3 (AC-0003): the workload README states the source relation, the
  `research-tmp-v2` root and the producer's local pin. The merge commit goes to
  the producer after merge; producer 0.4.9 and its CI are reported by the
  Hermes owner.

##### Blockers and Decisions

Owner decisions of 2026-12-17 (K1 to K4): this repository is the source of the
plugin's `hermes-plugin/` and `publisher/` files and `run_layout.py` joins it;
the test placement of K2 is replaced by P1 below; this package is
SPEC-0002 and the TLS trust work is SPEC-0003; producer 0.4.9 pins this
package's merge commit with `tools.py` as its only local pin. Further
decisions (M1 to M3): exchanges with the producer go through the two public
repositories' pull requests; producer installs come from a repository tag at a
planned update between slots after a backup; AC-0001 compares the files apart
from the layout this repository's formatter applies, and 0.4.9 takes the
committed bytes. Decision P1 (2026-12-17): the producer keeps
`test_profile_home.py` and `test_registered_boundaries.py`, and this repository
tests the shared files on Linux.

#### Verification Evidence

##### Results

Evidence for this change; AC-0003 still waits on the producer report.

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001 | W1 | automated | Four workload files against the producer at `84e687d`, apart from formatter layout | ruff 88 columns, double quotes | `ruff format` of each tag file compared with `cmp` to the committed file | 0 | PASS | This Task, four files layout-only | true | - |
| E02 | AC-0001 | W1 | automated | The workload at this change | Python 3.12 unittest | `python scripts/validation/check-p11-hermes.py` | 0 | PASS | This Task, 651 tests, 10 skipped | true | - |
| E03 | AC-0002 | W2 | automated | `tests/test_profile_home_shared.py` after and before the change | Python 3.12 unittest | `python -m unittest tests.test_profile_home_shared` from the workload folder | 0 | PASS | This Task, 11 pass after; 12 non-pass before | true | - |
| E04 | AC-0003 | W3 | observation | Producer 0.4.9 pinned to the merge commit, local pin, CI | Hermes owner report | - | - | NOT_RUN | This Task, awaited | true | - |

##### Resolution Links

None: no row resolves an earlier failure.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0002 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0003 | undecided | pending | - | - | - | @buenhyden | - |

##### Remaining Conditions

All three criteria wait for the owner's decision; AC-0003 also waits for the
producer 0.4.9 report.

#### Handoff

##### Promotion Receipt

None yet. The durable target is the Hermes ingestion workload README.

##### Next Owner

@buenhyden: merge this change. The Hermes owner: build producer 0.4.9 on its
merge commit and report the CI result.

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
