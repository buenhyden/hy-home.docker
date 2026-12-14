---
title: "A04A Memory Layout Task for Package 6.1.0"
version: "0.1.0"
type: "sdlc/task"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-13"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0063"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-13"
---

# A04A Memory Layout Task for Package 6.1.0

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

Own AC-0073 and W72 in the [Spec](../spec.md) and [Plan](../plan.md): step 6 of 16 (`docker/A04A-MEMORY-LAYOUT`) of package 6.1.0. It moves the agent stores to the shared D16 layout in two stages: stage P (code, contract and tests, no runtime change) and stage L (the owner-approved live move).

##### Inputs and Authority

The package's A04A prompt, design D16 and the shared memory contract blueprint; A04 (#1682) store gates, capture identity and state control. Real stores were never read or copied during stage P.

#### Execution Log

##### Work Performed

###### Stage P: contract, resolver and fence

- `.agents/config/shared-memory-contract.json` (contract 2.0.0: canonical root `.workspace-memory`, `memory.sqlite3` workspace-memory, `sessions.sqlite3` session-capture, `analysis.sqlite3` session-analysis, `identity.json`, the D16 states) and `.agents/config/workspace-runtime-profile.json` (`runtime/` stores, logs, locks, verification token variable, legacy layout 1.0.0, logical core mapping). Both are admitted machine inputs; the ownership register adds MEMORY-LAYOUT.
- `scripts/lib/ops/memory_layout.py` resolves every store path; only an installed canonical identity switches the layout, so merging changes no runtime path. No fallback: the legacy root after the switch, a partial switch and a linked identity are refused. Every consumer (memory, capture, analysis, forecast, dispatch, capacity, observe) uses it.
- Every write carries the generation of its admission; the `Admitted` connection rechecks the identity before each commit and rolls back when refused; runtime stores are stamped and an unmarked one is refused; an outbox retry keeps its admission; capacity passes the fence.

###### Stage P: migration tool

`scripts/operations/memory_layout_migrate.py` runs `plan`, `prepare`, `convert`, `verify`, `install`, `verify-only`, `cleanup`, `activate` and `rollback`, each with one JSON receipt. Copies use the SQLite backup API (WAL content included); conversion keeps ids, revisions, cursors, expiry and review states and binds pending promotions to the new generation; verify compares rows, key and row digests, cursors, expiry, review and outbox states. Crash safety: the cleanup marker is saved before the first removal and rollback then only resumes verify-only; the memory move records its intent before the rename and rollback restores from the filesystem; only the moved original is made read-only; activate checks installed stores are writable. Foreign purpose, other workspace, alias, hot journal and target collision are refused with sources unchanged.

###### Security review

Nine findings from the background review (six on the resolver and consumers, three on the tool) were fixed with counterexample tests that fail on the earlier code.

###### Stage L (live move)

Not run in this change. The owner-approved procedure stops the analysis timer, runs the nine steps against the five legacy stores with stop points after `prepare`, `verify` and `install`, reinstalls the timer for the canonical paths and checks the next capture lands in `sessions.sqlite3`.

##### Blockers and Decisions

- The live move needs the owner's approval for the exact targets; until then the stores stay in the legacy layout and the code keeps using it.
- No question was asked in this change.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0073 | W72 | automated | Synthetic stores | unittest | `unittest tests.lib.ops.test_memory_layout` (17) | 0 | PASS | Both layouts; partial switch, alias, stale generation, fence mid-transaction, old-generation retry refused; 8 RED on the code before the fixes | true | - |
| E02 | AC-0073 | W72 | automated | Synthetic legacy workspaces | unittest | `unittest tests.validation.test_memory_layout_migrate` (23) | 0 | PASS | Full prepare to activate with digest, row, cursor and expiry equality; refusals leave sources unchanged; crash between steps loses nothing; conversion and collision RED when disabled | true | - |
| E03 | AC-0073 | W72 | automated | Rebased branch | unittest, script manifest, agent governance contract, document metadata | every `tests/lib/ops` and `tests/lib/hooks` module; `test_session_analysis`, `test_observe`, `test_task_forecast`, `test_work_dispatch`, `test_script_manifest`, `test_surface_ownership`, `test_agent_governance_ci_routing`; `check-script-manifest.py`; `check-agent-governance-contract.py`; `check-document-metadata.py --mode check-changed` | 0 | PASS | All OK (1 skip); manifest PASS; contract 0 failures; 0 metadata violations | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0073 | accept | pending | E01,E02,E03 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

- Stage L: the owner-approved live move and its receipts.
- Owner acceptance.

#### Handoff

##### Promotion Receipt

The layout, fence and migration tool are ready; the stores stay in the legacy layout until stage L.

##### Next Owner

Stage L (owner approval), then A05-PARALLEL-ROLES.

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
