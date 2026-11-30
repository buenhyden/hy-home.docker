---
title: "Codex Request Brief Bind Task"
version: "0.1.1"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-30"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0002"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-11-30"
---

# Codex Request Brief Bind Task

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

Own AC-0003 and W2 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

The owner-approved Codex probe of 2026-11-30 failed at bind (SPEC-0212 TSK-0106 E16). The user then chose, in this chat, to have the edit hook bind the draft. Work ran on branch `fix/codex-brief-bind` from `main` `a7e44668b`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Cause: `codex exec -s workspace-write` makes everything outside the workspace read-only, and the private brief store is `~/.local/state/hy-home/request-brief`. `status` opens its lock read-only and works; `bind` opens it for writing and failed with `[Errno 30] Read-only file system`, so a Codex session could never bind and never pass the first-edit gate.
- Repair: `guard_edits`, which the PreToolUse hook runs outside the sandbox, first binds `.request-brief/SESSION.json` when that draft exists. It uses the same validation as `bind` (the shared `_bind`), refuses a symlinked or non-regular draft or an invalid record with its reason, and leaves a draft whose revision is not newer than the bound one. The store location, permissions and BriefRecord schema are unchanged. The refusal and prompt notices name the route, and AGENTIC-R51 (AGENTIC 4.2.0) and the Codex adapter state it.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0002 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0002 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0002 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- In the passing probe the model also made a second turn after its answer, committed the probe file on the working branch (`2d49cb2`, local, never pushed) and reported it. The request said to do nothing else; the Codex Stop hook's closing reminder asks the model to continue, which is the likely trigger. The commit was removed and the file and draft deleted. This is recorded as a residual for the Stop reminder, not changed here.
- The CLI `bind` inside the sandbox still fails, by design; the model's draft name decides whether the hook binds it.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0003 | W2 | automated | New draft-bind test before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.hooks.test_request_brief.RequestBriefTests.test_the_edit_hook_binds_a_session_draft_a_sandbox_cannot_bind` | 1 | FAIL | Witnessed RED: the guard returned the generic first-edit refusal and never bound the draft | true | - |
| E02 | AC-0003 | W2 | automated | Commit `c3d199f5a` | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.hooks.test_request_brief.RequestBriefTests.test_the_edit_hook_binds_a_session_draft_a_sandbox_cannot_bind` | 0 | PASS | Invalid draft refused with its reason, valid draft bound once, a newer revision rebinds, a symlinked draft refused | true | E01 |
| E03 | AC-0003 | W2 | automated | Commit `c3d199f5a` | Python 3.12 (.venv) unittest, ruff | `python -m unittest tests.validation.test_agent_governance_ci_routing tests.lib.hooks.test_request_brief tests.lib.hooks.test_tool_payload tests.lib.hooks.test_folder_guides tests.lib.hooks.test_session_capture tests.validation.test_work_dispatch tests.lib.ops.test_dispatch_process` | 0 | PASS | 261 tests, 1 opt-in native test skipped and NOT_RUN; ruff clean | true | - |
| E04 | AC-0003 | W2 | automated | Commit `c3d199f5a` | Python 3 | `check-agent-governance-contract.py`; `provider_surface_renderer.py --check` | 0 | PASS | Governance contract failures 0; renderer drift 0 | true | - |
| E05 | AC-0003 | W2 | observation | Commit `c3d199f5a`, 2026-11-30 22:56 KST, owner-approved | Codex CLI 0.172.0 exec, existing ChatGPT account | The TSK-0106 E16 probe prompt, unchanged, with `-s workspace-write` and stdin closed | 0 | PASS | The model wrote `.request-brief/SESSION.json`; its CLI `bind` failed as expected; the edit hook bound revision 1 (`edit:p08-brief-probe.txt`, notice shown) and the file was created. 1002677 input tokens (952448 cached), 2042 output. Probe file, its unrequested commit and the draft removed | true | - |

##### Resolution Links

E02 resolves the witnessed failure E01. SPEC-0212 TSK-0106 E17 records E05 against the failed probe.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-01.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0003 | accept | accepted | E02,E03,E04,E05 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None for AC-0003.

#### Handoff

##### Promotion Receipt

`scripts/lib/hooks/request_brief.py`, AGENTIC-R51 and the Codex adapter hold the route.

##### Next Owner

None; AC-0003 is accepted and this Task is completed.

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
