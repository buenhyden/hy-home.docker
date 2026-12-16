---
title: "OpenBao Native TLS Trust Task"
version: 0.2.0
type: sdlc/task
status: ready
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-17"
layer: specs
artifact_id: "SPEC-0003-TSK-0001"
parent_ids:
- "SPEC-0003-PLAN-0001"
created: "2026-12-17"
---

# OpenBao Native TLS Trust Task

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

This Task executes and records the work units W1 to W9 of
[SPEC-0003-PLAN-0001](../plan.md) for the criteria AC-0001 to AC-0010 of
[SPEC-0003](../spec.md). It is the only place execution state and evidence for
the package are written.

##### Inputs and Authority

###### Package Approval
<!-- core-payload-level:4 -->

Source: user. @buenhyden approved SPEC-0003 and SPEC-0003-PLAN-0001 on
2026-12-17 ("진행 승인"), after the package merged in PR #1743, so both
parents are `approved` and this Task became `ready`. The same answer approved
starting W1 and W2. The approval covers the package, not any live window: W7
and W8 each need their own window approval.

###### Work Start
<!-- core-payload-level:4 -->

None yet. No work unit has started.

#### Execution Log

##### Work Performed

None yet.

###### Lifecycle Events
<!-- core-payload-level:4 -->

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0003 | draft | approved | #package-approval |
| SPEC-0003-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0003-TSK-0001 | draft | ready | #package-approval |

##### Blockers and Decisions

Source: user, 2026-12-17 ("결정 1.A, 결정 2.A"). Decision 1: Gatus keeps the
merged trust file for the OpenBao endpoint. Decision 2: the root-expiry metric
is written by the existing backup metric write.

Source: user, 2026-12-17 ("결정 1. A, 결정 2. A, 결정 3. A"). D-H1 = A:
`start-server.sh` keeps its existence-only check, the look-ahead lives in
host preflight and the alerts, and PROD-ADR-0024 is amended in place. D-H2 = A:
this Spec owns every REQ-0003 verification item that no SPEC-0001 criterion
owns. D-URG = A: a rotation-only window before 2026-12-31 (the server
certificate expires 2027-01-10), the full battery window later.

No owner decision is open.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001 | W1 | automated | Issuance script against a throwaway root | - | - | - | NOT_RUN | This Task | true | - |
| E02 | AC-0002 | W2 | automated | Host preflight at the 30 and 180 day thresholds, staged material | - | - | - | NOT_RUN | This Task | true | - |
| E03 | AC-0003 | W3 | automated | Start check stays existence-only; ADR amended | - | - | - | NOT_RUN | This Task | true | - |
| E04 | AC-0004 | W4 | automated | Alert rules, absence rule and root writer | - | - | - | NOT_RUN | This Task | true | - |
| E05 | AC-0005 | W5 | review | Merged trust file kept; both Gatus configs in parity | - | - | - | NOT_RUN | This Task | true | - |
| E06 | AC-0006 | W6 | review | Tampered-HMAC procedure on a copy | - | - | - | NOT_RUN | This Task | true | - |
| E07 | AC-0007 | W7 | observation | Rotation window, staged preflight, stack health | - | - | - | NOT_RUN | This Task | true | - |
| E08 | AC-0008 | W8 | observation | Three paths, IP-SAN probe, REQ-0003 items, fresh restore | - | - | - | NOT_RUN | This Task | true | - |
| E09 | AC-0009 | W8 | observation | Tampered-HMAC check | - | - | - | NOT_RUN | This Task | true | - |
| E10 | AC-0010 | W9 | review | POL-0085 and RUN-0105 against the Promotion Map | - | - | - | NOT_RUN | This Task | true | - |
| E11 | AC-0010 | W9 | automated | Document metadata check-changed; revision origin/main 0747cf8 plus uncommitted worktree docs/spec-0003 | Repository scripts | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | This Task; documentation only, no runtime condition | false | - |
| E12 | AC-0010 | W9 | automated | Document corpus lifecycle; revision origin/main 0747cf8 plus uncommitted worktree docs/spec-0003 | Repository scripts | `python scripts/validation/check-document-corpus-lifecycle.py` | 0 | PASS | This Task; documentation only, no runtime condition | false | - |
| E13 | AC-0010 | W9 | automated | Document links; revision origin/main 0747cf8 plus uncommitted worktree docs/spec-0003 | Repository scripts | `python scripts/validation/check-document-links.py --mode all` | 0 | PASS | This Task; documentation only, no runtime condition | false | - |
| E14 | AC-0010 | W9 | automated | markdownlint on the changed documents; revision origin/main 0747cf8 plus uncommitted worktree docs/spec-0003 | Repository scripts | `npx --no-install markdownlint-cli2 on the README and the package files` | 0 | PASS | This Task; documentation only, no runtime condition | false | - |
| E15 | AC-0010 | W9 | automated | Spec package and registry tests; revision origin/main 0747cf8 plus uncommitted worktree docs/spec-0003 | Repository scripts | `python -m unittest tests.lib.document_governance.test_spec_packages tests.lib.document_governance.test_registry` | 0 | PASS | This Task; documentation only, no runtime condition | false | - |

##### Resolution Links

None: no row resolves an earlier failure.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0002 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0003 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0004 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0005 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0006 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0007 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0008 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0009 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0010 | undecided | pending | - | - | - | @buenhyden | - |

##### Remaining Conditions

All criteria wait for the owner's decision; AC-0007 to AC-0009 wait for approved windows.

#### Handoff

##### Promotion Receipt

None yet. The durable targets are POL-0085 and RUN-0105.

##### Next Owner

The implementer: W1 and W2 in one reviewed change. @buenhyden: approve the
rotation window (W7) before 2026-12-31.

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
