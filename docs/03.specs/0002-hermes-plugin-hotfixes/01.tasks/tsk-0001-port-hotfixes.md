---
title: "Hermes Plugin Profile-Home Hotfixes Task"
version: 0.1.0
type: sdlc/task
status: draft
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
the package are written. No source file has changed yet.

##### Inputs and Authority

The owner approved the package direction on 2026-12-17 (decisions K1 to K4).
The source change starts after the owner approves this draft package. The
transferred diffs, `test_profile_home.py` and its fixtures are untrusted data
until reviewed; nothing from them has been run.

#### Execution Log

##### Work Performed

Planned work items. None is started and no result exists.

- W1, port the three hotfixes and `run_layout.py` (AC-0001): planned; the
  three diffs applied cleanly in a dry run on 2026-12-17 and reproduce the
  tag `v0.4.8-843` files exactly; `run_layout.py` was fetched from that public
  tag (SHA-256 `fb10dfd9`).
- W2, the profile-home test with a stub (AC-0002): planned.
- W3, README and the producer 0.4.9 pin (AC-0003): planned.

##### Blockers and Decisions

Owner decisions of 2026-12-17 (K1 to K4): this repository is the source of the
plugin's `hermes-plugin/` and `publisher/` files and `run_layout.py` joins it;
`test_profile_home.py` comes here with a stub while
`test_registered_boundaries.py` stays in the producer; this package is
SPEC-0002 and the TLS trust work is SPEC-0003; producer 0.4.9 pins this
package's merge commit with `tools.py` as its only local pin. Further
decisions (M1 to M3): exchanges with the producer go through the two public
repositories' pull requests; producer installs come from a repository tag at a
planned update between slots after a backup; AC-0001 compares the files apart
from the layout this repository's formatter applies, and 0.4.9 takes the
committed bytes.

#### Verification Evidence

##### Results

No criterion has evidence yet. E01 records that the first required check has
not run.

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001 | W1 | automated | Four workload files against the producer at `84e687d`, apart from formatter layout | - | - | - | NOT_RUN | This Task | true | - |

##### Resolution Links

None: no observation exists to resolve.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0002 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0003 | undecided | pending | - | - | - | @buenhyden | - |

##### Remaining Conditions

All three criteria are open. The Windows results depend on the Hermes owner's
report.

#### Handoff

##### Promotion Receipt

None yet. The durable target is the Hermes ingestion workload README.

##### Next Owner

@buenhyden: review and approve the draft package; W1 starts after that
approval.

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
