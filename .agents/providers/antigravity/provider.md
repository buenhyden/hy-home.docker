---
title: "Antigravity Provider Adapter"
version: "1.3.5"
type: "governance/provider"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: antigravity provider adapter
  layer: provider
updated: "2026-12-22"
runtime: "antigravity"
---

# Antigravity Provider Adapter

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the provider payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

Translate provider-neutral canonical governance into Antigravity native
syntax. Antigravity is a separate product from Gemini CLI: a Gemini CLI
setting, event name or `.gemini/` path is never an Antigravity input, and a
model name that contains "gemini" never names the runtime provider. This file
sits under `.agents/providers/`, this repository's adapter location, which
Antigravity does not discover natively; it is read only through the bootstrap
load order.

#### Loading

Antigravity loads root `AGENTS.md`, which routes to the
[bootstrap policy](../../governance/bootstrap.md) and this authored adapter.
It loads `AGENTS.md` from the workspace folder up to the repository root and
never a folder `AGENTS.md` below the workspace folder. The generated
`always_on` rule `.agents/rules/antigravity-workspace.md` therefore lists every
tracked folder guide with the paths it covers; read the nearest one before
changing a file below it. Load the active Spec Package and current Task when
repository state changes, and read the selected canonical role and skill
before acting. Antigravity discovers `.agents/skills/<skill_id>/SKILL.md` in
place, so there is no skill projection.

#### Native Controls

- The renderer writes `.agents/hooks.json`, `.agents/rules/antigravity-workspace.md`
  and `.agents/agents/<agent_id>.md` from the
  [Provider Registry](../../governance/providers/registry.yaml) and the
  canonical roles. Each is a provider-owned output, never a canonical source;
  re-render, never hand-edit.
- `.agents/hooks.json` registers `SessionStart`, `PreInvocation`, `PreToolUse`,
  `PostToolUse` and `Stop`, all through `scripts/hooks/agent-event-hook.sh` with
  `HY_HOME_HOOK_PROVIDER=antigravity`. `scripts/lib/hooks/antigravity_hook.py`
  validates the native payload (`conversationId`, `cwd`, `toolCall.id`,
  `toolCall.name`, `toolCall.args`), maps it to the shared envelope, and turns
  the shared result into native output. `multi_replace_file_content` and
  `edit_file` with `Edits` map to the shared Edit envelope with every chunk,
  and single-chunk `edit_file` reads `Replacement` as well; only a fixed list
  of documented non-writing tools passes as is, and any other tool name is
  refused. `run_command`'s `Cwd` becomes the directory the push and path guards
  judge, and its documented metadata keys (`toolSummary`, `IsDaemon`,
  `NotificationTimeoutSeconds`, `SafeToAutoRun`, `WaitMsBeforeAsync`) are
  type-checked, `BypassSandbox` is accepted only as `false`, while any unrecognised argument or malformed `Cwd` is refused.
  `PreToolUse` returns `decision: deny` with a reason when any guard denies or
  cannot run; otherwise `allow`, which defers to the next hook and the native
  permission policy. The adapter never returns `auto_approve` or
  `permissionOverrides`. `SessionStart` returns the shared intake context as
  one `injectSteps` system message. `PostToolUse` (its `toolCall` and
  documented `error` only) and `Stop` feed session capture and answer `{}` on
  success and on any error; neither copies the `PreToolUse` deny and `Stop`
  never answers `continue`. A `Stop` ends one response, so it is never the sole
  evidence of task end or a writer drain.
- `PreInvocation` is registered and gated on `invocationNum == 0` with a
  non-empty, newly observed `lastUserInput` per session so follow-up model
  calls (`invocationNum >= 1`) and continuation wakeups do not rotate an active
  brief. Each new user turn maps to the shared `UserPromptSubmit` envelope for
  `request_brief.observe_request()` and translates `additionalContext` into
  `injectSteps` (or `terminationBehavior: terminate` on a size block).
  `PostInvocation` is not registered. The prompt digest behind "newly
  observed" only decides whether the brief guard starts a new request; it is
  not a stored identity. Session capture identifies an event by its transcript
  position, as the shared memory contract requires. Known limit: the payload
  cannot tell a continuation wakeup from the same text sent again, so an
  identical repeat keeps the current brief and is not captured as a new
  request. The brief grants no permission, so this widens no authority.
- A role projection names only documented native tools (`read_file`,
  `edit_file`, `write_file`, `run_command`) translated from the role's tool
  profile; a tool without a documented name is left out, and a role whose
  permission profile is not `workspace-write` gets no write or command tool,
  which the contract check enforces. It sets
  no `commandExecutionPolicy`, so the native default applies.
- Model: the Registry's `native_session_models` names the exact model of each
  work profile. Start a role with it:
  `agy --agent ROLE --model MODEL`, for example
  `agy --agent code-reviewer --model gemini-4-carbon-high`. An agent file says
  `model: inherit`, so the role runs that model, and a subagent is documented to
  inherit it (not observed here). The file cannot hold the ID itself: on 2026-12-22 CLI 1.6.1 dropped a probe agent for
  each of seven exact IDs or labels and kept only `inherit`, `flash` and `pro`, the
  values the [subagents page](https://antigravity.google/docs/subagents)
  documents. In the same probe the session model reached the hook payload as the
  exact ID given. `agy models` lists what the signed-in plan offers.
- Skills: Antigravity discovers `.agents/skills/<skill_id>/SKILL.md` one level
  deep by name and description and reads the body when it selects one. Every
  canonical skill sits at that depth, so no `.agents/skills.json` manifest is
  written; a deeper skill would need an exact entry there, never a wildcard
  or a `~` path. Selection is automatic by relevance, or manual by slash
  invocation. Antigravity has no native explicit-only switch, so the
  repository's explicit-invocation rule is internal policy here: the Claude
  `disable-model-invocation` key and the Codex `agents/openai.yaml` policy are
  never copied into a canonical `SKILL.md` (the contract check admits only
  `name`, `description` and `metadata`), and each description names the
  near-miss requests it must not take. A selected skill grants no tool or
  approval; the selected role, the brief guard and the native permission
  policy keep governing, and native delegation goes through
  `work_dispatch.py claim` to a projected `.agents/agents/` role. Personal
  skills under `~/.gemini/config/skills/` load in every workspace, and
  CLI-only folders (`~/.gemini/antigravity-cli/skills`, `~/.gemini/skills`)
  are not guaranteed in the App; a same-name personal or plugin skill is a
  conflict to resolve in its own settings, never by a repository wrapper of
  the same name.
- Native memory: no repository setting turns it off. The official settings page,
  read on 2026-12-22, places knowledge items in the local app data directory
  (`~/.gemini/antigravity-ide/`), and no documented off switch was found.
  Whether they reach a session here is unobserved. Leave those files in place
  and do not use them; the
  [shared memory rule](../../governance/environment-constraints.md#5-shared-agent-memory)
  owns the store.
- No `GEMINI.md` and no `.gemini/settings.json` exist; the contract rejects
  both as an unsupported provider surface.

#### Limitations

Installed on this host on 2026-12-13: Antigravity CLI 1.5.30 (1.6.1 on
2026-12-22) at `~/.local/bin/agy`, and a remote Antigravity IDE server 2.10.0 used from a
client machine. On 2026-12-22 `agy agents` listed all 14 projected roles.
The private session store holds hook events of 2026-12-18 to 2026-12-19, so
hook execution and capture were observed.
Discovery of the other generated files, role invocation, the deny effect, hook timeout, crash and malformed-output behaviour, and the
`--sandbox` terminal restriction are NOT_RUN, and so are native skill
discovery, one correct relevance selection and one near-miss non-selection.
The owner observes them in an Antigravity session opened on this checkout:
list the loaded skills and confirm each of the 24 names resolves to
`.agents/skills/<skill_id>/SKILL.md` with the file's SHA-256 and no personal
or plugin skill of the same name; ask a request that matches one description
(for example "plan the approved Spec into exact files and checks") and
record the selected skill; ask a near-miss (for example "split this Plan into
Task records") and record that `execution-plan-agent` was not selected;
record the surface, version, date and result in the current Task.
Until then the skill rows stay NOT_RUN; documentation and static
fixtures are not native observation. The hook command resolves the repository
with `git rev-parse --show-toplevel` because the hook process working
directory is not documented; inside, the dispatcher uses the checkout holding
the script, never the process working directory, and the payload `cwd` only
for what the tool itself touches. A first-edit brief notice, a `warn` rule
message, a folder-guide reminder and other advisory context have no native
`PreToolUse` field and are not shown; only a denial reaches the session. Select checks through the
[shared verification matrix](../../../docs/00.workspace/04.quality/0004-validation-routing.md#change-type-verification-matrix);
this adapter adds no gate and cannot present `NOT_RUN` as completion.

#### Related Documents

- [Capability matrix](../../governance/provider-capability-matrix.md)
- <https://antigravity.google/docs/hooks/>
- <https://antigravity.google/docs/rules/>
- <https://antigravity.google/docs/subagents/>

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
