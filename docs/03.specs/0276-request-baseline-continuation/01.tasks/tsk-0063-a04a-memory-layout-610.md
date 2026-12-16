---
title: "A04A Memory Layout Task for Package 6.1.0"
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

Run on 2026-12-14 22:51-23:00 KST with the owner's approval of the exact targets (`.workspace-memory/{memory,capacity}.sqlite3`, `.workspace-capture/{capture,analysis,forecast}.sqlite3`, `dispatch/`, `degraded.log`, `analysis-status.json`), request id `a04a-610`. An independent online backup of the five databases (integrity ok) was taken first, outside the repository. The analysis timer was stopped; `plan`, `prepare` (generation 0 to 1), `convert`, `verify`, `install`, `verify-only`, `cleanup` and `activate` ran; the timer was reinstalled for `.workspace-memory`. The first `verify-only` failed (`VERIFY_MISMATCH`): its representative promotion used the first real pending candidate, whose source event list alone exceeds the 16 KiB per-record metadata limit. The tool now uses the candidate with the fewest source events (RED on the earlier code), and `verify-only --resume` passed. While the store was fenced, three capture events of running sessions were refused and logged to `logs/degraded.log`; no tool call was blocked.

###### Closing 2026-12-16

Source: user

On 2026-12-16 the user directed, ahead of P17, that the Stage 03 items that can legitimately be closed are closed; the owner, @buenhyden, accepted the outstanding criteria on 2026-12-15 ("모두 수용"). Every criterion this Task decides is accepted, every Plan pair it holds has a PASS row and no required non-PASS row is unresolved, so it is completed. The open items under Remaining Conditions stay with the owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0063 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0063 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0063 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- The owner approved the live move for the exact targets on 2026-12-14.
- Follow-up outside this Task: `session_analysis` cannot promote a candidate whose source event references exceed the memory per-record metadata limit (one current pending candidate); its promotion request needs bounded event references.
- No question was asked in this change.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0073 | W72 | automated | Synthetic stores | unittest | `unittest tests.lib.ops.test_memory_layout` (17) | 0 | PASS | Both layouts; partial switch, alias, stale generation, fence mid-transaction, old-generation retry refused; 8 RED on the code before the fixes | true | - |
| E02 | AC-0073 | W72 | automated | Synthetic legacy workspaces | unittest | `unittest tests.validation.test_memory_layout_migrate` (23) | 0 | PASS | Full prepare to activate with digest, row, cursor and expiry equality; refusals leave sources unchanged; crash between steps loses nothing; conversion and collision RED when disabled | true | - |
| E03 | AC-0073 | W72 | automated | Rebased branch | unittest, script manifest, agent governance contract, document metadata | every `tests/lib/ops` and `tests/lib/hooks` module; `test_session_analysis`, `test_observe`, `test_task_forecast`, `test_work_dispatch`, `test_script_manifest`, `test_surface_ownership`, `test_agent_governance_ci_routing`; `check-script-manifest.py`; `check-agent-governance-contract.py`; `check-document-metadata.py --mode check-changed` | 0 | PASS | All OK (1 skip); manifest PASS; contract 0 failures; 0 metadata violations | true | - |
| E04 | AC-0073 | W72 | observation | Live workspace stores | `memory_layout_migrate.py` (request a04a-610) | `plan`, `prepare`, `convert`, `verify`, `install`, `verify-only --resume`, `cleanup`, `activate`; `session_analysis.py install-timer` | 0 | PASS | verify: all 8 sources equal (rows, key and row digests, cursors, TTL, review and outbox states); verify-only: read, write, hook, incremental capture and review-promote observed, normal writer, late Stop, old generation and outbox retry refused; identity active generation 1 contract 2.0.0; legacy root refused WRITE_FENCED; 14 memory ids and 22 revisions equal the pre-move backup; timer on `.workspace-memory` | true | - |
| E05 | AC-0073 | W72 | automated | Synthetic oversized candidate | unittest | `unittest tests.validation.test_memory_layout_migrate` (24) | 0 | PASS | New counterexample fails on the earlier tool with MEMORY_CAPACITY_EXCEEDED and passes with the fewest-events candidate | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-12-15 ("b5 수용").

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0073 | accept | accepted | E01,E02,E03,E04,E05 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Owner acceptance: given on 2026-12-15 ("b5 수용").

#### Handoff

##### Promotion Receipt

The stores run in the canonical layout (generation 1, active).

##### Next Owner

AC-0073 is accepted; then A05-PARALLEL-ROLES.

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
