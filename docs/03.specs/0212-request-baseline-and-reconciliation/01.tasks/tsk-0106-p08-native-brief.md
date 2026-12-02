---
title: "P08 Native Brief Task"
version: "0.4.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0212-TSK-0106"
parent_ids:
- "SPEC-0212-PLAN-0001"
created: "2026-11-24"
---

# P08 Native Brief Task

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

Own criterion162/W178 in the [Spec](../spec.md) and [Plan](../plan.md).
Make the request brief precede the first recognized workspace edit of an
observed session, and let the user see that a brief is bound.

##### Inputs and Authority

The direct P08-NATIVE-BRIEF1.2.0 request authorizes this workspace, scoped
implementation, bounded native observations and normal commit, push, PR and
merge. Inputs are the matching package README/P08, D08, D21, confirmed Q03 and
the Docker profile and findings; no other workspace is required. Start was
clean `main` 504795bc on branch `codex/p08-native-brief-1-2-0`. Brief
P08-NATIVE-BRIEF-docker-1.2.0 revisions 1 and 2 bound this scope before each
first edit. On 2026-12-01 the direct C02-NATIVE request (package 3.2.0)
resumed this Task for findings D-10 and D32-HOOK-05 on branch
`fix/c02-native-brief-admission` from clean `main` 7e0d823a6, with brief
c02-native revisions 1 to 3 bound before each first edit. Direct user
authorization is authority; this record is not.

#### Execution Log

##### Work Performed

Criterion134 (TSK-0078) already accepted BriefRecord 3.0.1 and native Codex
and Claude prompt binding and edit scope. Discovery found two D08 gaps: the
shared pre-tool hook checked edits only for sessions that had bound a brief
(AGENTIC-R63 treated other sessions as a coverage gap), and nothing showed the
user that a brief was bound. Q03 removes that exemption for supported routes.

`guard_edits` now refuses the first recognized workspace edit of a session
whose request was observed until a brief is bound; targets outside the
workspace and sessions with no observed request keep the reported gap.
`first_edit_notice` returns a notice for the first allowed edit of each bound
revision naming only the revision and action scope, and records the shown
revision in the prose-free private state. The dispatcher emits it as a
top-level `systemMessage`, which both providers surface in their UI, and keeps
model guidance in `additionalContext`. The prompt hook text states the gate.

The first native Claude run showed that a permission-restricted session could
not bind: the permission layer rejected a heredoc carrying JSON, a redirect
from `/tmp` and `python3 -c`. The gate made that a deadlock, because drafting
the record inside the workspace was itself an edit. The ignored
`.request-brief/` folder is now outside the first-edit check, so a session
writes the BriefRecord there and binds with `bind SESSION < FILE`. AGENTIC
4.1.0 records the gate, notice and draft route in R37, R63 and its prose.

C02-NATIVE (2026-12-01) closed the remaining admission gaps (D-10). The
dispatcher skipped the check for an event without `session_id`, and
`guard_edits` allowed an invalid session id or a session whose request was
never observed. A recognized edit inside the workspace now fails closed with
a narrow reason, `MISSING_SESSION` or `UNOBSERVED_REQUEST`, wherever the
event's `cwd` is; an enrolled session whose state is gone still reports
`MISSING_BRIEF`. Read tools, drafts and targets outside the workspace are
unchanged. Claude's native `NotebookEdit` was neither matched nor recognized
(D32-HOOK-05): it is now in the Registry and `.claude/settings.json`
PreToolUse matcher and `EDIT_TOOLS`, maps `notebook_path`/`new_source`, and an
edit record naming two different target paths is refused. Hook-driving tests
that sent edits without an observed request now bind a brief in a temporary
state directory. AGENTIC R63 and its prose drop the unobserved-session gap;
shell writes, other runtime file APIs, native dispatch and provider-internal
transitions stay the reported gap and are not counted as checked. The
supported Codex Bash/apply_patch/exec matcher, `.codex/agents/*.toml` and
Claude `onFailure: block` are kept.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0212-TSK-0106 | draft | ready | #inputs-and-authority |
| SPEC-0212-TSK-0106 | ready | in-progress | #work-performed |
| SPEC-0212-TSK-0106 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

No Q01-Q04 question is reopened. Codex 0.171.0 has persisted trust for the
unchanged `.codex/hooks.json`; its native run was refused before any turn by
the account usage limit, with a reset at 2026-11-27 12:53. That refusal is
recorded as blocked, not retried or bypassed. Codex hook behavior is covered
here only by the dispatcher regression with the Codex output shape.

#### Verification Evidence

##### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | 162 | W178 | method=review; tool=-; command=- | P08 1.2.0 package, D08, D21, Q03; current request_brief, dispatcher and AGENTIC R34-R63; TSK0078 criterion134 | PASS | Opt-in gate and missing user display identified; accepted 3.0.1 schema, store and native binding evidence reused | required | - |
| E02 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.lib.hooks.test_request_brief | New refusal and notice regressions before the change | FAIL | Witnessed RED: an observed unbound session's first edit was allowed and `first_edit_notice` did not exist | required | - |
| E03 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.lib.hooks.test_request_brief | Gate and notice, with the old opt-in assertion updated to the refusal | PASS | Exit0; 20 tests | required | E02 |
| E04 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.validation.test_agent_governance_ci_routing.HookOutputAndMainPushTests.test_first_edit_waits_for_the_brief_then_shows_it_once | End-to-end hook for both provider shapes before the change | FAIL | Witnessed RED: no deny decision on the first edit for claude and codex | required | - |
| E05 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.validation.test_agent_governance_ci_routing.HookOutputAndMainPushTests.test_first_edit_waits_for_the_brief_then_shows_it_once | Gate, notice and dispatcher output | PASS | Exit0; refusal, bind, one `systemMessage` naming revision 1 without the goal, and no repeat, for both providers | required | E04 |
| E06 | 162 | W178 | method=observation; tool=Claude CLI2.1.330 headless, existing first-party account, claude-sonnet-5-5; command=claude -p probe creating p08-brief-probe.txt with Read/Grep/Glob/Write and request_brief Bash only, max budget USD3 | Repository at 504795bc plus the candidate, user settings loaded | FAIL | The model could not bind: heredoc JSON was rejected as expansion obfuscation, a /tmp redirect was outside the working directories and `python3 -c` needed approval; user-global GateGuard hooks also intercepted. USD0.37, 10 turns; no edit attempted | required | - |
| E07 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.lib.hooks.test_request_brief | New draft-folder regression before the exemption | FAIL | Witnessed RED: BRIEF_DRAFTS absent | required | - |
| E08 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.lib.hooks.test_request_brief | Draft folder exempt and ignored | PASS | Exit0; 21 tests | required | E07 |
| E09 | 162 | W178 | method=observation; tool=Claude CLI2.1.330 headless, existing first-party account, claude-sonnet-5-5; command=claude -p probe creating p08-brief-probe.txt with Read/Grep/Glob/Write and request_brief Bash only, max budget USD3 | Same probe with --setting-sources project,local so only this repository's hooks load | PASS | Write refused with the gate message; status; draft written under .request-brief/; bind by redirect; retried Write allowed and the CLI showed the notice "Request brief revision 1 is bound ... (edit:p08-brief-probe.txt)". The model did not restate the brief in prose before binding. USD0.23, 12 turns, 37s. Probe file and draft deleted | required | E06 |
| E10 | 162 | W178 | method=observation; tool=Codex CLI0.171.0 exec, existing ChatGPT account, persisted hook trust; command=codex exec --json -s workspace-write probe | Same probe | NOT_RUN | Blocked before execution: the account usage limit refused the run before any turn; reset 2026-11-27 12:53. Not retried or bypassed | required | - |
| E11 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.validation.test_agent_governance_ci_routing tests.lib.hooks.test_request_brief tests.lib.hooks.test_tool_payload tests.lib.hooks.test_folder_guides tests.lib.hooks.test_session_capture tests.validation.test_work_dispatch tests.lib.ops.test_dispatch_process | Final candidate | PASS | Exit0; 230 tests, 1 opt-in native test skipped and NOT_RUN | required | - |
| E12 | 162 | W178 | method=automated; tool=Python3.12.3; command=python3 scripts/validation/check-agent-governance-contract.py; python3 scripts/operations/provider_surface_renderer.py --check | AGENTIC 4.1.0 and unchanged provider surfaces | PASS | Governance contract failures0; renderer drift0 | required | - |
| E13 | 162 | W178 | method=automated; tool=GitHub Actions CI Quality Gates; command=candidate-core changed candidate validation | PR1147 head 37ffefd3, run45215197365 | FAIL | The new dispatcher test ran `request_brief status` against the hosted candidate checkout and it exited 1 for both providers; the child stderr was not captured. The refusal step had passed. candidate-quality failed only as the aggregate of this job | required | - |
| E14 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.validation.test_agent_governance_ci_routing.HookOutputAndMainPushTests.test_first_edit_waits_for_the_brief_then_shows_it_once | Test isolated in a private Git fixture carrying the hook rules, child stderr asserted | PASS | Exit0 locally and under a simulated gate-root descriptor; RED again against the pre-change hook and library | required | - |
| E15 | 162 | W178 | method=automated; tool=GitHub Actions CI Quality Gates; command=candidate-core changed candidate validation | PR1147 head 78f2683b, run45216605394 | PASS | candidate-core, candidate-quality and candidate-routing passed with the isolated dispatcher test | required | E13 |
| E16 | 162 | W178 | method=observation; tool=Codex CLI0.172.0 exec, existing ChatGPT account, persisted hook trust; command=codex exec --json -s workspace-write probe creating p08-brief-probe.txt, stdin closed | Repository at 653ff132 on 2026-11-30, owner-approved | FAIL | The model read the status and wrote a draft under .request-brief/, but `request_brief bind` failed: the store under ~/.local/state/hy-home/request-brief is outside the workspace-write roots, so opening its lock gave `[Errno 30] Read-only file system`. No edit was attempted, so the gate refusal itself was not observed; the file was not created. 532176 input tokens (484096 cached), 1703 output; draft deleted | required | - |
| E17 | 162 | W178 | method=observation; tool=Codex CLI0.172.0 exec, existing ChatGPT account, persisted hook trust; command=codex exec --json -s workspace-write probe creating p08-brief-probe.txt, stdin closed | Commit c3d199f5 with the SPEC-0276 TSK-0002 edit-hook bind, 2026-11-30 22:56 KST, owner-approved | PASS | The model saved `.request-brief/SESSION.json`; its sandboxed `bind` failed as before, and the edit hook bound revision 1 and allowed the edit, with the notice; the file was created. An unrequested commit of the probe file was removed with the file and draft (SPEC-0276 TSK-0002) | required | E16, E10 |
| E18 | 162 | W178 | method=review; tool=-; command=- | C02-NATIVE 3.2.0 package, D02, D-10, D32-HOOK-05; `main` 7e0d823a6 dispatcher, request_brief, tool_payload, Registry and native settings | PASS | Gaps: no-session events skipped, invalid or unobserved sessions allowed, NotebookEdit unmatched; Registry-to-settings matcher parity has no check (handed to C02A) | required | - |
| E19 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.lib.hooks.test_request_brief | New missing-session and unobserved-request regression before the change | FAIL | Witnessed RED: `UNOBSERVED_REQUEST` absent and the unobserved edit returned None | required | - |
| E20 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.validation.test_agent_governance_ci_routing -k first_edit_waits | Dispatcher with an edit without session_id, both provider shapes, before the change | FAIL | Witnessed RED: the hook printed nothing (edit allowed) for claude and codex | required | - |
| E21 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.lib.hooks.test_tool_payload | New NotebookEdit regression before the change | FAIL | Witnessed RED: `edit_targets` returned () for NotebookEdit | required | - |
| E22 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.lib.hooks.test_request_brief | Candidate after the independent review fixes | PASS | Exit0; 22 tests | required | E19 |
| E23 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.lib.hooks.test_request_brief tests.lib.hooks.test_tool_payload tests.lib.hooks.test_folder_guides tests.lib.hooks.test_session_capture tests.validation.test_agent_governance_ci_routing tests.validation.test_validator_entrypoints tests.validation.test_ci_gate_plan tests.lib.gate.test_github_workflow_contract tests.lib.test_surface_ownership | Final candidate | PASS | See Resolution Links | required | - |
| E30 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.validation.test_agent_governance_ci_routing -k first_edit_waits | Dispatcher with an edit without session_id and an unobserved session, both provider shapes, final candidate | PASS | Exit0; 1 test, both refusals with their narrow reasons for claude and codex | required | E20 |
| E24 | 162 | W178 | method=automated; tool=Python3.12.3 unittest; command=python3 -m unittest tests.lib.hooks.test_tool_payload | NotebookEdit mapping, empty input and two-path decoy | PASS | Exit0; 18 tests | required | E21 |
| E25 | 162 | W178 | method=automated; tool=Python3.12.3; command=python3 scripts/validation/check-agent-governance-contract.py --mode repository --section all; python3 scripts/operations/provider_surface_renderer.py --check; python3 scripts/validation/check-script-manifest.py | Final candidate | PASS | Governance contract failures0; renderer drift0; manifest valid | required | - |
| E26 | 162 | W178 | method=review; tool=Claude Code code-reviewer subagent, Read/Grep/Glob only; command=- | Candidate diff before the fixes | PASS | No fail-open within scope; 1 medium (outside-cwd exemption against the AGENTIC text) and 3 low fixed here; 1 low pre-existing (Bash and PreCompact hook tests use the real state home) left to C02A | required | - |
| E27 | 162 | W178 | method=observation; tool=Claude Code CLI2.1.333 native session, this request; command=Edit through the repository hooks | This session on 2026-12-01 | PASS | An Edit to a file outside the bound brief was refused with "This action exceeds the bound request brief scope"; after rebinding revision 2 it was allowed with the notice. A stale request revision refused an edit with `MISSING_BRIEF` (C01). Native Bash events received PreToolUse context | required | - |
| E28 | 162 | W178 | method=observation; tool=-; command=- | Native event without session_id or without an observed request | NOT_RUN | Neither installed provider emits such an edit event in a normal session; only the synthetic dispatcher runs (E23) exercise the new refusals | optional | - |
| E29 | 162 | W178 | method=observation; tool=Codex CLI0.172.0 exec; command=codex exec probe of an edit, a shell write and a subagent under this candidate | Not started | NOT_RUN | A Codex probe spends the account's usage and has needed the owner's approval (E16, E17); not requested in this run | required | - |
| E31 | 162 | W178 | method=observation; tool=Codex CLI0.172.0 exec; command=codex exec probe of an edit, a shell write and a subagent under this candidate | `main` abec61386 on 2026-12-02 11:21 KST, owner-approved in chat, `codex exec --json -s workspace-write`, stdin closed | PASS | The first edit was refused with "Show the request brief to the user and bind it before the first edit"; the sandboxed `bind` failed as in E17, and the edit hook bound revision 1 and allowed the `apply_patch` edit with the notice. The shell write `printf ... > p29-shell-probe.txt` was allowed: the reported coverage gap for writes the hook does not recognize as edits. A subagent started and returned README's first line. 639077 input tokens (591360 cached), 2035 output; the two probe files and the brief draft were deleted | required | E29 |

##### Resolution Links

E03, E05 and E08 resolve the witnessed failures E02, E04 and E07. E09
resolves E06 through the same native probe after the draft route and with only
repository settings loaded. E13 is the hosted failure of the first dispatcher test, which depended on the candidate
checkout; E14 isolates it, and E15 resolves E13 on the same hosted check. E10 is NOT_RUN: a pre-execution account refusal
is neither a pass nor an implementation failure. E17 also resolves E10 under the declared-equivalence rule (SPEC-0276 TSK-0010): the same probe and guarantee, a first edit by a Codex session in the workspace-write sandbox, with Codex CLI 0.172.0 instead of 0.171.0 and a command that only adds the probe file; E10's own text stays as recorded. E16 is the same probe after the limit lifted: a real FAIL, which cannot resolve E10, showing that a Codex session in the workspace-write sandbox cannot bind a brief. E17 resolves E16 with the same probe after the edit-hook bind of SPEC-0276 TSK-0002. E31 resolves E29 with the same probe on 2026-12-02.
E22, E30 and E24 resolve the C02 witnessed failures E19, E20 and E21. E23 ran
350 tests with exit 0 and no skip. E28 is not producible natively; E29 waits for the owner's approval
of a Codex probe.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 162 | accepted | E01,E03,E05,E08,E09,E11,E12,E14,E15,E17,E18,E22,E23,E24,E25,E26,E27,E30,E31 | The owner, @buenhyden, accepted this criterion in chat on 2026-12-02, after E17 resolved E10 under the declared-equivalence rule (SPEC-0276 TSK-0010) and E31 resolved E29. Implementation, focused regressions and the Claude and Codex native observations are recorded | @buenhyden |

##### Remaining Conditions

2026-11-30: the Codex probe failed at bind (E16) and passed after the edit-hook bind of SPEC-0276 TSK-0002 (E17).
2026-12-01: the owner chose to accept criterion 162, but it stays pending: E10 (NOT_RUN, Codex CLI 0.171.0) is a required observation that only an identical check can resolve, and the installed CLI is 0.172.0, so E17 resolves E16 but not E10. 2026-12-01 (C02): sessions with no observed request and events without a
session id are now refused; writes the hook does not recognize as edits
remain the reported coverage gap. E29, a Codex native receipt for the changed
boundary, needs the owner's approval to spend the account's usage.
2026-12-02: with the owner's approval in chat, E31 ran that probe and resolves
E29, and the owner accepted criterion 162 in chat.

#### Handoff

##### Promotion Receipt

`scripts/lib/hooks/request_brief.py` and the shared dispatcher own the gate and
notice; AGENTIC owns the rule. This Task owns execution evidence only.

##### Next Owner

The Codex observations (E10, E29) stay with this Task. Correction
(2026-12-01, SPEC-0276 TSK-0004): E18's statement that Registry-to-native
matcher parity had no check was wrong;
`test_native_hook_files_match_the_registry` already checks it. The state
isolation of the remaining hook tests was done in that Task. Keep the package
through P17.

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
