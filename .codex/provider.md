---
title: "Codex Provider Adapter"
version: "2.2.0"
type: "governance/provider"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: codex provider adapter
  layer: provider
updated: "2026-11-30"
runtime: "codex"
---

# Codex Provider Adapter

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

Translate provider-neutral canonical governance into Codex native syntax.

#### Loading

Codex enters through root `AGENTS.md`, which explicitly instructs reading the
[bootstrap policy](../.agents/governance/bootstrap.md) and this authored adapter.
Load the active Spec Package and current Task when repository state changes.
Select a canonical role from `.agents/roles/`, read its `skill_ids`, and explicitly
read the selected `.agents/skills/<skill_id>/SKILL.md` before acting.
Codex merges `AGENTS.md` files from the repository root down to its working
directory only, so a session started at the root does not load a folder guide
below it. The shared PreToolUse dispatcher (`scripts/hooks/agent-event-hook.sh`,
through `scripts/lib/hooks/folder_guides.py`) adds the full content of the
nearest Git-tracked folder guide to the model context once per session, the
first time `apply_patch` touches a file below it, whether called directly or
from inside a code-mode `exec` call. For `exec` the shared payload parser
accepts only `tools.apply_patch(<one literal>)`, the form Codex emits, and
denies other `apply_patch` references, non-call uses of `tools`, escapes and a
few rare code-building words. It is a best-effort lexical check, not a
JavaScript parser or a sandbox: deliberately obfuscated code stays unseen, like
a shell write. It also adds a one-line
reminder naming that guide on each edit, and after a SessionStart `compact`
or `resume` an instruction to re-read it. A shell read does not trigger it.
The folder `CLAUDE.md` import shims are Claude's route; Codex does not read
them. The bootstrap step that requires reading that guide applies when the
hook does not run.

#### Native Controls

- `.codex/agents/*.toml` contains generated role adapters.
- `.agents/skills/<skill_id>/SKILL.md` is the authored native skill source.
  Its `name` and `description` support discovery; `metadata` preserves shared
  governance identity, ownership, lifecycle, and scope. Each skill's
  `agents/openai.yaml` sets `policy.allow_implicit_invocation: false`.
  Explicit canonical reads remain the loading fallback; discovery never grants
  tools, broader permissions, or implementation approval.
- `.agents/knowledge/` and `.agents/prompts/` are canonical categories read
  directly from the shared home, in the order the bootstrap policy sets. Codex
  has no generated projection of either, and their absence under `.codex/` is
  not a defect, for the same reason `.codex/skills/` is absent.
- The Provider Registry distinguishes canonical skill discovery from generated
  outputs. Codex has no generated skill projection and no `.codex/skills/` copy.
  Canonical `.agents/` is a real repository-owned source tree. Unknown entries
  are preserved and reported, never silently deleted or regenerated.
- This `provider.md` is an authored input; `.codex/README.md` is a generated
  pointer and never a renderer input. Canonical sources cannot be renderer output.
- `.codex/hooks.json` and existing repository-local configuration provide native
  mechanics only. `.codex/config.toml` only turns native memory off, as the
  [shared memory rule](../.agents/governance/environment-constraints.md#5-shared-agent-memory)
  requires, and Codex reads it only in a trusted project. It is authored, not
  rendered: the Registry's single `native_config_path` names the hook
  configuration the renderer projects, so it does not list this file.
- Provider/model selections, reasoning controls, and sandbox translations come
  only from the [Provider Registry](../.agents/governance/providers/registry.yaml).
- Generated files adapt syntax and cannot own shared policy, role intent,
  lifecycle, templates, model selection, or completion criteria.
- Native memory is off through `memories.generate_memories = false` and
  `memories.use_memories = false` in `.codex/config.toml`. Whether Codex
  honours `[memories]` in a trusted project has not been observed.

##### Selected read-only review parent

On installed codex-cli0.169.0, use a separate read-only parent for review;
a writable implementation parent does not become read-only by selecting the
generated reviewer role. The controller supplies an owned source snapshot as
`P06_REVIEW_SOURCE`, an owned result path as `P06_REVIEW_RESULT`, and the
bounded review request on stdin:

```bash
codex exec --ephemeral --sandbox read-only -c 'approval_policy="never"' \
  --disable apps --disable in_app_browser --disable skill_mcp_dependency_install \
  -c 'mcp_servers.chrome-devtools.enabled=false' \
  -c 'mcp_servers.hyhome_storybook.enabled=false' \
  -C "$P06_REVIEW_SOURCE" -o "$P06_REVIEW_RESULT" -
```

The two MCP names are the currently installed configuration, not a permanent
allowlist. The invocation overrides were accepted by `mcp list --json` with
both servers disabled, and `features list` showed the three features disabled.
Recheck any newly configured server before review; read-only shell mode alone
does not constrain a remote MCP or app action. These options do not change
user-global configuration or disable model authentication transport.

Ask the parent to use one fresh reviewer context with the canonical role,
actual requirements, diff and known limitations. Carry the same-version OS
source-write refusal and parent-to-reviewer permission inheritance only. The
secret-pattern hook refusal is a historical witness from its then-current
matcher; that matcher changed later. Focused current matcher regressions are
local evidence, not a new native observation of current command forms. These
results prove neither whole-home nor arbitrary-tool isolation. The writable-parent and
managed Desktop failures remain distinct. An actual native observation and
its scope belong to the current Task; flags and role text are not new PASS
results. Use the [workspace environment guide](../docs/00.workspace/05.environment/onboarding.md#independent-review-environment)
for the controlled inputs, finite budget and cleanup.

#### Limitations

- A nested launcher in the managed shell failed to create a Bubblewrap
  namespace. In a separately approved host launch, installed Codex CLI
  0.169.0 enforced read-only access through `codex sandbox`. The
  [approval boundaries](../docs/00.workspace/04.quality/approval-boundaries.md)
  govern the host launch and its scope.
- No `approval_policy` is tracked in `.codex/config.toml`, so Codex keeps its
  default approval mode. Edits inside the current request's scope are already
  authorized under approval boundaries; Claude's counterpart is
  `autoMode.allow: ["$defaults"]` in `.claude/settings.json`.

Select checks through the [shared verification matrix](../docs/00.workspace/04.quality/quality-standards.md#5-change-type-verification-matrix)
and [completion checklist](../docs/00.workspace/04.quality/task-checklists.md#before-completion).
The shared policy and approved Task determine scope; this adapter adds no gate.
The [shared output contract](../.agents/governance/output-style.md) keeps
`FAIL`, `BLOCKED`, `SKIPPED`, `NOT_RUN`, partial results, and required
approval visible; this adapter cannot present any of them as completion.
Static source structure and renderer parity do not prove live picker discovery,
skill invocation, trusted hook delivery, entitlement, or runtime acceptance.
Hook delivery also depends on user-global Codex state this adapter does not
own: project trust and hook enablement. Observed on 2026-10-13 with codex-cli
0.162.1, a dated observation the Stage 03 record holds:
`apply_patch` triggers PostToolUse and its `additionalContext` reaches the
model. A command run through `tools.exec_command` inside `exec`, or any other
runtime file API, is not parsed, so shell-command and edit policy do not see
it; that is an accepted residual. On 2026-11-16 the active managed desktop
session delivered the request brief observation and denied a literal
`apply_patch` nested in `exec` outside the registered scope. An in-scope Task
edit proceeded in the same session. This was a desktop observation. The
installed CLI version is recorded separately from the desktop runtime.
Direct `apply_patch`, other trust or enablement states, and the native
resume or compact path remain unobserved for this brief guard.
On 2026-11-30, `codex exec -s workspace-write` (CLI 0.172.0) could not run
`request_brief bind`: the private binding lies outside the sandbox's writable
roots. The model saves the BriefRecord as `.request-brief/SESSION.json`
instead, and the PreToolUse hook, outside the sandbox, binds it on the next
edit (AGENTIC-R51); the same probe then passed (SPEC-0276 TSK-0002).
The project role projects `sandbox_mode = "read-only"`. In the managed
desktop collaboration route, a session invoked as `code-reviewer` could
open a disposable `/tmp` file for writing through its normal shell tool.
The review left the file intact. The separate approved CLI shell test
allowed an ordinary read and refused write-open with `EROFS`. A disposable
profile extending `:read-only` and denying reads to a synthetic protected
directory also refused its file read with `EACCES`. The launcher used
`--include-managed-config`. These observations cover the tested CLI launch
and synthetic paths. The managed desktop reviewer remains a separate
execution route. On `codex exec` 0.169.0 with a `workspace-write` parent, a
spawned `code-reviewer` thread ran with the parent's sandbox and could open
a synthetic fixture for writing, so the role's `sandbox_mode` did not apply
there; a read-only review on that route needs a read-only parent.
Respect the active sandbox and approval boundary; do not mutate user-global or
ignored local configuration or install global skill copies.

#### Related Documents

- [Canonical governance](../.agents/README.md)
- <https://learn.chatgpt.com/docs/config-file/config-reference>
- <https://learn.chatgpt.com/docs/hooks>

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
