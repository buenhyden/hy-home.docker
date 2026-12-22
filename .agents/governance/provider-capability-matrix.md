---
title: "Provider Capability Matrix"
version: "2.5.5"
type: "governance/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Provider Capability Matrix
  layer: agent
updated: "2026-12-22"
---

# Provider Capability Matrix

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the policy payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose and Scope

##### Objective

Canonical agent governance supports exactly Claude, Codex and Antigravity.
Antigravity is not Gemini CLI, and a model name never names a runtime
provider. Capability
documentation separates provider support, repository adoption, and observed
runtime acceptance.

###### Authority
<!-- core-payload-level:4 -->

This policy is the canonical owner of the provider capability matrix and authority namespaces under [bootstrap precedence](bootstrap.md#authority-and-precedence).

##### Applies To

Canonical ownership, provider adapters, tracked configuration, and observed runtime capabilities.

###### Exclusions
<!-- core-payload-level:4 -->

None: this document states no exclusion.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| PROVIDER-CAPABILITY-MATRIX-R1 | `.agents/governance`, roles and skills | Required: own shared behavior, workflow, approval, role separation and reusable procedures | none | none |
| PROVIDER-CAPABILITY-MATRIX-R2 | `.agents/governance`, roles and skills | Forbidden: owning provider syntax or document profiles | none | none |
| PROVIDER-CAPABILITY-MATRIX-R3 | Stage 99 Registry | Required: own document paths, profiles, identifiers, lifecycle values and template mappings | none | none |
| PROVIDER-CAPABILITY-MATRIX-R4 | Stage 99 Registry | Forbidden: owning agent workflow or provider runtime translation | none | none |
| PROVIDER-CAPABILITY-MATRIX-R5 | Provider Registry | Required: own provider identities, projection routes, model/permission translations, semantic events and hook commands | none | none |
| PROVIDER-CAPABILITY-MATRIX-R6 | Provider Registry | Forbidden: owning shared workflow, retry, evidence or stop policy | none | none |
| PROVIDER-CAPABILITY-MATRIX-R7 | Authored native `provider.md` | Required: own provider loading and syntax differences | none | none |
| PROVIDER-CAPABILITY-MATRIX-R8 | Authored native `provider.md` | Forbidden: owning shared governance or model policy | none | none |
| PROVIDER-CAPABILITY-MATRIX-R9 | Generated native files and runtime controls | Required: hold provider configuration consuming the owners above | none | none |
| PROVIDER-CAPABILITY-MATRIX-R10 | Generated native files and runtime controls | Forbidden: holding independent shared authority | none | none |
| PROVIDER-CAPABILITY-MATRIX-R11 | Role intent | Required: owned by `.agents/roles/*.md`, adapted by `.claude/agents/*.md`, `.codex/agents/*.toml` and generated `.agents/agents/*.md` | none | none |
| PROVIDER-CAPABILITY-MATRIX-R12 | Procedures | Required: owned by `.agents/skills/*/SKILL.md`, adapted by thin generated `.claude/skills/*/SKILL.md` and Codex and Antigravity canonical native skill discovery and explicit reads | none | none |
| PROVIDER-CAPABILITY-MATRIX-R13 | Explicit invocation | Required: owned by skill-local control and shared approval, adapted by Claude `disable-model-invocation: true` and Codex `agents/openai.yaml` `policy.allow_implicit_invocation: false` | none | none |
| PROVIDER-CAPABILITY-MATRIX-R14 | Model and effort | Required: owned by the Provider Registry, adapted by native model and effort (Claude) and native model and reasoning (Codex); Antigravity agents inherit the session model the Registry names per work profile | none | none |
| PROVIDER-CAPABILITY-MATRIX-R15 | Permissions | Required: owned by the role plus the Provider Registry, adapted by Claude permission mode, Codex sandbox mode and the Antigravity documented tool-name list | none | none |
| PROVIDER-CAPABILITY-MATRIX-R16 | Semantic events | Required: owned by the Registry plus native hook config, adapted by the Claude, Codex and Antigravity adapters | none | none |
| PROVIDER-CAPABILITY-MATRIX-R17 | Native skill frontmatter | Required: use `name`, `description` and nested governance `metadata` | none | none |
| PROVIDER-CAPABILITY-MATRIX-R18 | Native skills | Required: folder, name and stable function identity agree | none | none |
| PROVIDER-CAPABILITY-MATRIX-R19 | Skill discovery | Forbidden: treating discovery as invocation or approval | none | none |
| PROVIDER-CAPABILITY-MATRIX-R20 | Skills | Forbidden: a skill adding tool grants or installers | none | none |
| PROVIDER-CAPABILITY-MATRIX-R21 | Always | Required: keep `.agents/` as the authored canonical source home, separate from generated native roots | none | none |
| PROVIDER-CAPABILITY-MATRIX-R22 | Unknown or unsafe entries | Required: fail closed | none | none |
| PROVIDER-CAPABILITY-MATRIX-R23 | Unknown or unsafe entries | Required: preserve them for review | none | none |
| PROVIDER-CAPABILITY-MATRIX-R24 | Canonical files | Forbidden: deleting or quarantining them as stale projections | none | none |

###### Authority Namespaces
<!-- core-payload-level:4 -->

| Namespace | Owns | Does not own |
| --- | --- | --- |
| `.agents/governance`, roles, and skills | shared behavior, workflow, approval, role separation, reusable procedures | provider syntax or document profiles |
| Stage 99 Registry | document paths, profiles, identifiers, lifecycle values, and template mappings | agent workflow or provider runtime translation |
| Provider Registry | provider identities, projection routes, model/permission translations, semantic events, and hook commands | shared workflow, retry, evidence, or stop policy |
| Authored native `provider.md` | provider loading and syntax differences | shared governance or model policy |
| Generated native files and runtime controls | provider configuration consuming the owners above | independent shared authority |

| Capability | Canonical owner | Claude adapter | Codex adapter | Antigravity adapter |
| --- | --- | --- | --- | --- |
| Role intent | `.agents/roles/*.md` | `.claude/agents/*.md` | `.codex/agents/*.toml` | generated `.agents/agents/*.md` |
| Procedures | `.agents/skills/*/SKILL.md` | thin generated `.claude/skills/*/SKILL.md` | canonical native skill discovery and explicit reads | canonical native skill discovery and explicit reads |
| Explicit invocation | skill-local control and shared approval | `disable-model-invocation: true` | `agents/openai.yaml`: `policy.allow_implicit_invocation: false` | no native control; discovery is not invocation |
| Model and effort | Provider Registry | native model and effort | native model and reasoning | `model: inherit`; the exact ID is given at launch with `--model` |
| Permissions | role plus Provider Registry | permission mode | sandbox mode | documented tool names only; a `read-only` role gets no write or command tool; native command policy default |
| Independent reviewer read-only enforcement (Claude and Codex only) | Workflow execution boundary and workspace environment guidance | Claude2.1.329 restricted CLI: an instrumented child actually received Write and outside-Read native policy refusals; the separate routine fresh CLI exposes only Read/Grep/Glob with no child, writer, shell or MCP tool. That routine removes capabilities; it made no write attempt and proves no OS write denial | the Codex0.169.0 actual read-only-parent child proof, recorded by a Spec task retired before the P17 cutover, is reusable for OS source-write refusal; writable-parent role overrides failed and remain failed | not configured; NOT_RUN |
| Semantic events | Registry plus native hook config | Claude adapter | Codex adapter | Antigravity adapter: SessionStart, PreInvocation, PreToolUse, PostToolUse and Stop |

###### Native Capability Status
<!-- core-payload-level:4 -->

Status words mean: supported, repository-configured and tracked; unsupported,
no repository adapter exists or the provider discards the result; unobserved,
configured but not directly observed in a runtime. Documentation or a policy
requirement is never a support claim, and no row copies shared policy.

| Capability | Claude | Codex | Antigravity |
| --- | --- | --- | --- |
| Native hook | supported for the SessionStart, PreToolUse, PostToolUse, Stop, PreCompact, UserPromptSubmit and PostToolUseFailure bindings in `.claude/settings.json`; SessionEnd output is discarded, so a SessionEnd reminder is unsupported | supported through the tracked `.codex/hooks.json`; live acceptance unobserved unless a Task records it | configured: generated `.agents/hooks.json` binds SessionStart, PreInvocation, PreToolUse, PostToolUse and Stop; PostInvocation is not bound; execution observed 2026-12-18 to 2026-12-19 through session capture, deny effect unobserved |
| Native subagent definition | supported through generated `.claude/agents/*.md`; a repository-owned execution adapter that launches them under a lease is unsupported unless a Task observes the session run | supported through generated `.codex/agents/*.toml`; the same adapter limit applies | configured through generated `.agents/agents/*.md`; discovery observed on 2026-12-22, invocation unobserved |
| Structured question gateway | supported: `AskUserQuestion` is in the PreToolUse and PostToolUse bindings in `.claude/settings.json`, and the shared gateway counts its `questions[]` items; live acceptance unobserved unless a Task records it; free-text questions in model output are not interceptable | unsupported: the hook bindings expose no structured question tool, so Codex questions are not counted by the gateway | not connected: `ask_question` items are not counted, because the adapter does not map the documented `questions` shape and has no question hook point; the budget is enforced only where a Claude `AskUserQuestion` reaches the gateway |
| Native memory | unsupported by this repository: `autoMemoryEnabled: false` and no agent sets `memory:`; shared memory follows [environment constraints](environment-constraints.md#5-shared-agent-memory) | unsupported: `memories.generate_memories = false` in `.codex/config.toml`; shared memory follows the same owner | unobserved: no repository setting; shared memory follows the same owner |

Codex stays configured. Its recorded observations keep their original version
and scope; new Codex native observation is deferred because the subscription
used for it ended.

###### Antigravity Evidence Levels
<!-- core-payload-level:4 -->

Levels: documented (official documentation), configured (tracked repository
file), observed (seen in an installed runtime), NOT_RUN (not yet attempted).
Installed on 2026-12-13: CLI 1.5.30 and a remote IDE server 2.10.0 on Linux.
The CLI reported version 1.6.1 on 2026-12-22.

| Capability | Level | Boundary |
| --- | --- | --- |
| Root `AGENTS.md` and `always_on` route rule | configured; loading NOT_RUN | a folder `AGENTS.md` below the workspace folder is documented as not loaded, so the rule names each folder guide |
| Role projections `.agents/agents/*.md` | observed discovery on 2026-12-22: `agy agents` (CLI 1.6.1) in this checkout listed all 14 role names; invocation as a subagent and tool limits NOT_RUN | tool names limited to documented `read_file`, `edit_file`, `write_file`, `run_command` |
| SessionStart intake | execution observed 2026-12-18 through session capture | context arrives as one `injectSteps` message; shown-to-user is not observed |
| PreToolUse admission | execution observed 2026-12-18 to 2026-12-19 through session capture; deny effect NOT_RUN | any guard denial or failure is `deny`; a tool outside the mapped and non-writing lists is `deny`; no `auto_approve` or `permissionOverrides` |
| Request observation | execution observed 2026-12-19 through session capture | the first model call of a turn (`invocationNum` 0) with a new, non-empty `lastUserInput` starts a new brief-guard request; later calls do not, and an identical repeated input keeps the current brief; with no observed request the brief guard denies every covered edit |
| Hook timeout, crash and malformed output | documented default 30 s timeout; documented to fail open on a non-zero exit, timeout or invalid JSON; observation NOT_RUN | no fail-closed claim without an installed observation |
| Terminal sandbox (`--sandbox`) | documented; NOT_RUN | terminal isolation is not extended to file tools, MCP or hooks |
| PostToolUse and Stop observation | execution observed 2026-12-18 to 2026-12-19 through session capture | capture only; both answer `{}` on success and error, never `deny` or `continue`; a `Stop` is one response, never task end or writer drain |
| Session capture | observed 2026-12-18 to 2026-12-19 | metadata of SessionStart, PreToolUse, a PostToolUse `error` and Stop, only when a `workspacePaths` entry is the canonical Git root of `cwd` and of this checkout |

Follow-up obligation (owner decision, 2026-12-16): the package 6.1.0 acceptance
of parallel role dispatch, hooks, skills and forecast observability closed with
no Antigravity coverage, because the account quota was exhausted (`agy usage`
2026-12-15T22:44:23Z: 0% remaining; resets 2026-12-18T09:56:55Z for Gemini and
2026-12-20T07:54:22Z for Claude and GPT). After a reset, the owner's Antigravity
session observes, each against the boundary in the table above: a native
parallel `invoke_subagent` dispatch with its claim, settle and refusal of a
top-level provider unit; the hook entry for one allowed request, one refused
write and one follow-up capture, with timeout and malformed output; skill
discovery with path and SHA-256, one selection and one near-miss
non-selection; and a native parent and child dispatch reported under
`provider=antigravity` with its parent session. Until a row records an
observation, its level stays as written above. Owner: @buenhyden.

The selected review route and the configured role are distinct capability
facts. Authored provider adapters own native syntax; the workspace environment
guide owns source/probe/scratch prerequisites. Actual review reports identify
surface, enforced/failed/unobserved/unsupported boundary status, observed
source-write result and the mechanism and limits of that witness. Unavailable
tools, a native permission refusal and an OS write refusal are different facts.
A shell/FS read-only result does not prove arbitrary MCP, network, Docker socket
or whole-home isolation. Narrow those surfaces using supported native controls;
never infer their denial from a role name or instruction text.

The current Codex carry covers the 0.169.0 read-only-parent inheritance and OS
write refusal in a retired Spec task. The recorded secret-pattern hook refusal is historical
and bounded; the matcher has since received focused regression fixes. Current
CLI preflight can disable configured MCP services and app/browser/skill-MCP
startup without changing user-global configuration. This is not a new paid
reviewer call or proof of every native surface. The writable-parent and managed
Desktop route failures are not resolved by successful CLI alternatives.

Native skill frontmatter uses `name`, `description`, and nested governance
`metadata`; the folder, name, and stable function identity agree. Discovery is
not invocation or approval. No skill adds tool grants or installers.

`.agents/` is the authored canonical source home, separate from generated native
roots. Unknown or unsafe entries fail closed and are preserved for review;
canonical files are never deleted or quarantined as stale projections.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

No exception is granted here; a separately authorized operation follows [Approval boundaries](../../docs/00.workspace/04.quality/0001-approval-boundaries.md).

###### Approval and Review
<!-- core-payload-level:4 -->

None: no exception exists to approve.

#### Enforcement

##### Mechanisms

Provider-native files may narrow behavior to actual capabilities. They cannot
invent shared policy, roles, skills, approvals, or unsupported parity. A documented capability, configured source, observed runtime result, and
hard-enforced control are separate facts. A configured event or discoverable
source proves tracked configuration, not a live event or picker result. Runtime
acceptance remains distinct from repository support. Account or subscription
limits remain unknown until directly observed. Git hooks, provider hooks, editor
actions, and CI are separate surfaces; an editor action requires its observed
version and action ID.

##### Limits

The policy names no check for any rule in Requirements.

- Authority namespaces (R1-R10): no check is named.
- Capability ownership (R11-R16): no check is named.
- Native skills (R17-R20): no check is named.
- Canonical source (R21-R24): no check is named.
- Enforcement gap: a configured event or discoverable source proves tracked configuration only, and runtime acceptance and account or subscription limits stay unknown until directly observed.
- Rules stated under Enforcement (Mechanisms) are outside this table.

#### Ownership

##### Owner

`@buenhyden` approves changes; `rules-engineer` reviews them ([approval boundaries](../../docs/00.workspace/04.quality/0001-approval-boundaries.md#authorization-source-and-records)).

##### Review Triggers

Changes land in place with Task evidence; related documents:

- [Provider registry](providers/registry.yaml)
- [Agentic policy](agentic.md)
- [Claude adapter](../../.claude/provider.md)
- [Codex adapter](../../.codex/provider.md)
- [Antigravity adapter](../providers/antigravity/provider.md)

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
