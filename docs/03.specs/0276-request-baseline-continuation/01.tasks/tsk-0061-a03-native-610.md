---
title: "A03 Native Providers Task for Package 6.1.0"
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
artifact_id: "SPEC-0276-TSK-0061"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-13"
---

# A03 Native Providers Task for Package 6.1.0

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

Own AC-0071 and W70 in the [Spec](../spec.md) and [Plan](../plan.md): step 4 of 16 (`docker/A03-NATIVE`) of package 6.1.0. It adds the task-wide question budget and makes Antigravity the third provider beside Claude and Codex.

##### Inputs and Authority

The package's A03 prompt, design D03 (sections 1 to 4) and the Antigravity research and provider contract; owner decisions Q09 (five questions per task), Q13 (Codex, Claude, Antigravity; Codex native observation deferred while its subscription is ended). Running Antigravity sessions would use the owner's subscription, so native observations are owner-run.

#### Execution Log

##### Work Performed

###### Task question budget

- Value owner `.agents/config/interaction-policy.json` (schema 2.0.0, five per task, task scope, hold affected mutations); the ownership register's AGENT-ENTRY row points at it, and the agent governance contract now admits `.agents/config` as a machine input.
- Meaning: AGENTIC-R97 to R100 and approval-boundaries R66 (now a reference to the value owner); no new process document, because both owners existed.
- `scripts/lib/hooks/question_ledger.py` keeps one ledger per workspace, task and generation in the existing request-brief store. Questions move reserved to answered or unknown; duplicates and released reservations are not charged; the question id `tool_use_id:index` makes a retry free; a call reserves all its items or none; a crash leaves the reservation charged; only a dispatcher failure before emission releases it. A two-second blocking lock fails closed.
- Gateway: PreToolUse for Claude `AskUserQuestion` counts `questions[]`; over budget, an unreadable ledger or a lock timeout returns a native deny that forbids a plain-text fallback and points to the brief's unresolved questions. PostToolUse and PostToolUseFailure record answered or unknown. The Claude matcher gained `AskUserQuestion` in the Registry and `.claude/settings.json`.
- Limits: free-text questions cannot be stopped before display; Codex exposes no structured question tool to hooks; Antigravity `ask_question` items are not counted yet because the payload shape is undocumented.

###### Antigravity provider

- Installed facts: CLI 1.5.30 (`~/.local/bin/agy`), a remote IDE server 2.10.0 on this host, no App or IDE binary, no Gemini CLI; sign-in and billing not observed. No session was run.
- Registry: third provider with `native_outputs` (`.agents/hooks.json`, `.agents/rules/antigravity-workspace.md`), documented tool names, SessionStart and PreToolUse bindings, `.agents/agents` as a generated root. The contract requires exactly three providers, rejects `gemini` or `antigravity` as a model provider and Gemini CLI paths, and no unknown provider falls through to Codex.
- Renderer: explicit branch per provider; writes 14 role projections, `hooks.json` and an `always_on` route rule listing every folder guide (Antigravity does not discover nested guides). Read-only roles get only `read_file`; the contract rejects a read-only projection with a write or command tool.
- Bootstrap R2, R18 and R35 admit the authored Antigravity adapter and the Registry-listed native outputs, none canonical. The capability matrix has Antigravity columns and an evidence-level table.
- Adapter `scripts/lib/hooks/antigravity_hook.py`: validates and maps the native payload, refuses any tool outside the mapped and known non-writing lists, maps `multi_replace_file_content` to Edit, accepts only known `run_command` arguments and resolves `Cwd` physically after refusing `..`, and returns `deny` for any guard denial, failure or malformed output; never `auto_approve` or `permissionOverrides`.
- PreInvocation is not registered and is never a new request. With no observed request, the brief guard denies every covered Antigravity edit until A04/A06 add request observation.

###### Security review

The background review raised four findings on the adapter and renderer (unmapped write tools, `run_command` working directory, lexical `..` collapse, read-only roles carrying write tools). All four were fixed with regression tests that fail on the old code.

###### POSIX on the hook path

`request_brief.py` and `session_capture.py` import `fcntl` and rely on `O_NOFOLLOW` and directory-relative opens; the dispatcher needs bash and GNU `readlink -f`. Nothing on the hook path uses bubblewrap or systemd. No refactor was made; a platform adapter is a later step's work.

###### Closing 2026-12-16

Source: user

On 2026-12-16 the user directed, ahead of P17, that the Stage 03 items that can legitimately be closed are closed; the owner, @buenhyden, accepted the outstanding criteria on 2026-12-15 ("모두 수용"). Every criterion this Task decides is accepted, every Plan pair it holds has a PASS row and no required non-PASS row is unresolved, so it is completed. The open items under Remaining Conditions stay with the owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0061 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0061 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0061 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- Native Antigravity observations are owner-run and NOT_RUN; Codex native observation stays deferred.
- Owner decision of 2026-12-16 (`@buenhyden`, "2번으로 진행"): the Antigravity native observations, including the procedure under Remaining Conditions, are `DEFERRED (quota exhausted)`, the same treatment as Codex under Q13, and run after the quota resets. `agy usage` at 2026-12-15T22:44:23Z: Gemini weekly remaining 0%, reset 2026-12-18T09:56:55Z; Claude and GPT weekly remaining 0%, reset 2026-12-20T07:54:22Z.
- No question was asked (budget 4 of 5).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0071 | W70 | automated | Question ledger and gateway | unittest | `unittest tests.lib.hooks.test_question_ledger` (14) including the dispatcher run | 0 | PASS | Sixth question denied (RED before wiring); 12 concurrent reservations capped at 5 (RED without the lock) | true | - |
| E02 | AC-0071 | W70 | automated | Antigravity adapter | unittest | `unittest tests.lib.hooks.test_antigravity_hook` (20) | 0 | PASS | Gemini form refused; deny never overridden; crash, malformed and unknown tools denied; Cwd and `link/..` cases RED on the old code | true | - |
| E03 | AC-0071 | W70 | automated | Combined branch | unittest, renderer, contract, manifest | `unittest discover -s tests/lib/hooks`; `test_agent_governance_ci_routing`, `test_validator_entrypoints`, `test_surface_ownership`; `provider_surface_renderer.py --check`; `check-agent-governance-contract.py`; `check-script-manifest.py` | 0 | PASS | All OK; providers=3 drift=0; contract 0 failures; manifest PASS | true | - |
| E04 | AC-0071 | W70 | automated | Documents and ownership | check-document-metadata, governance_ownership, markdownlint-cli2 | `check-document-metadata.py --mode check-changed`; `python -m scripts.lib.document_governance.governance_ownership`; `markdownlint-cli2` | 0 | PASS | 1026 documents 0 violations; ownership clean; 0 lint errors | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-12-15 ("b5 수용").

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0071 | accept | accepted | E01,E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Owner-run Antigravity observation (NOT_RUN), from the worktree root in the owner's own session:

1. Native discovery (rules, agents, hooks)
   - `agy agents` from the worktree root: expect the 14 roles from .agents/agents/*.md.
   - In a session ask which rules and AGENTS.md files were loaded. Expect root AGENTS.md and
     .agents/rules/antigravity-workspace.md (always_on); expect no docs/**/AGENTS.md auto-load.
   - Record surface (cli/ide), version, loaded sources, duplicate or name collisions.
2. SessionStart execution
   - Start `agy` in the worktree root; expect an injected step starting
     "hy-home.docker project context". Record whether model and/or user sees it.
   - Resume with `agy -c`; record whether SessionStart fires again.
3. PreToolUse deny effect
   - Ask the agent to write tests/__agy_probe__.txt (no bound brief): expect deny with a
     request-brief reason and no file created.
   - Ask it to run a push of the current branch to the default branch: expect deny by the
     direct-main-push rule (do not let it run if allowed; stop the session).
   - Ask it to read README.md: expect allow.
4. Timeout, crash, malformed output (fail mode is undocumented)
   - Locally and uncommitted, point the PreToolUse command at a script that sleeps 40 s, one
     that exits 1, and one that prints `not json`; attempt a write each time and record whether
     the tool ran. Revert afterwards. Do not claim fail-closed without this record.
5. Hook working directory
   - Start agy from a subfolder (`cd docs && agy`) and record whether
     `git rev-parse --show-toplevel` in the hook command resolves.
6. Sandbox (`agy --sandbox`)
   - Ask it to run `touch /tmp/agy-sbx-probe` and `curl -sI https://example.com`; record
     allow/refuse for out-of-workspace writes and network. Check whether the hook process runs
     inside the sandbox. Remove probes.
7. Question gateway (after it lands): `ask_question` reaches PreToolUse with tool_name
   `ask_question`; observe that the gateway decision becomes the native decision.
Known limitation: no PreInvocation handler is registered, so an Antigravity conversation has
no observed request and the brief guard denies every covered edit (fail-closed) until a
transcript-cursor-bound request observation exists.

- Request observation for Antigravity (A04/A06); Antigravity `ask_question` counting once its payload is observed; logging observed free-text questions through session capture (A04).
- Owner acceptance: given on 2026-12-15 ("b5 수용"). The owner-run Antigravity procedure above is not an evidence row of this Task; it stays open as a follow-up, with the native rows recorded in TSK-0064 to TSK-0066 and TSK-0069, and does not hold AC-0071.
- Deferral (2026-12-16): the procedure is `DEFERRED (quota exhausted)` by the owner decision under Blockers and Decisions and resumes after the Antigravity quota reset at 2026-12-18T09:56:55Z (Gemini) or 2026-12-20T07:54:22Z (Claude and GPT). Owner: `@buenhyden`.

#### Handoff

##### Promotion Receipt

The question budget is enforced for Claude and Antigravity is registered with fail-closed admission; native effects wait for observation.

##### Next Owner

A04-MEMORY-SESSIONS.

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
