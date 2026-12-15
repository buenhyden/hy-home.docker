---
title: "Agent Governance Canonical Adapter Architecture"
version: "2.2.0"
type: "sdlc/architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "architecture"
artifact_id: "AD-0027"
parent_ids:
- "REQ-0024"
created: "2026-06-01"
---

# Agent Governance Canonical Adapter Architecture

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the architecture-description payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Context and Boundaries

##### System Boundary

- `.agents/` owns agent behavior rules, canonical roles/skills, and the provider
  boundary. `docs/00.workspace/` owns the workspace contract that people and
  agents share; the two are not duplicated.
- Stage 99 owns the typed contract for docs profile, path, identity,
  lifecycle, and template.
- `.agents/governance/`, `.agents/roles/`, `.agents/skills/`,
  `.agents/knowledge/`, `.agents/prompts/` are the authored canonical source,
  not generated output or a compatibility copy.
- `.agents/knowledge/` owns verified navigational knowledge that routes to the
  canonical owner and bounded durable facts with invalidation, and
  `.agents/prompts/` owns the input/output contract for reusable prompts. Neither category duplicates mandatory rules or procedure
  bodies, and neither owns execution progress state.
- The supported providers are Claude, Codex and Antigravity (`antigravity`).
  Each has an authored provider document (`.claude/provider.md`,
  `.codex/provider.md`, and Antigravity's when its native surface is adopted)
  that owns its loading and syntax differences and connects its native
  directory to the features and settings it actually supports
  ([capability matrix](../../../../.agents/governance/provider-capability-matrix.md)). Generated README, role, and Claude skill adapters,
  and existing runtime mechanics, neither define shared policy nor overwrite
  the canonical source.
- The current Task owns the execution result. Its durable meaning moves to
  current owners. A completed package can wait until its removal is separately
  approved under the [SDLC retirement rules](../../03.process/sdlc.md#sequence).
- A configured provider is not an accepted one: configuration presence,
  native discovery, invocation and hook receipt are separate facts, and only
  direct native evidence accepts the last three. Codex stays configured while
  its native observations are deferred.
- User-global configuration, credentials, provider availability, and
  deployment state are outside this architecture. Evaluation data under
  `.agents/evaluations/` is evidence, not instructions; agentic policy owns
  evaluation authority and the current Task owns execution and acceptance.

###### Purpose and Readers
<!-- core-payload-level:4 -->

Policy, provider translation, document shape and execution evidence have
separate canonical owners. Every supported provider discovers the same
repository-owned instructions through its native adapter, within the capability
the capability matrix records, and consumes one shared memory store through
`scripts/operations/agent_memory.py`; native Claude memory is off.
Even when several AI providers modify the same repository, policy, roles,
skills, SDLC, and approval boundaries must stay single. The maintainer
reviews the norm in `.agents/`, the agent consumes the same norm through the
provider adapter in native runtime form, and the reviewer independently
verifies projection drift.

###### Context
<!-- core-payload-level:4 -->

The maintainer reviews the norm in `.agents/`, the agent consumes it through the provider adapter in native runtime form, and the reviewer verifies projection drift. Claude, Codex and Antigravity read the same repository-owned instructions and share one memory store through `scripts/operations/agent_memory.py`.

##### Constraints

Policy, roles, skills, SDLC and approval boundaries must stay single even when several AI providers modify the same repository. The canonical `.agents/` sources are never generated output, native Claude memory is off, and user-global configuration, credentials and deployment state are outside this architecture.

#### Structure

##### Building Blocks

| Component | Responsibility |
| --- | --- |
| canonical agent governance bootstrap and policies | authority resolution, safety, workflow |
| canonical agent governance roles and skills | reusable provider-neutral behavior |
| canonical agent governance knowledge | verified surface-to-authority routing and repository vocabulary |
| paired Skill evaluation evidence | task/output/scoring/aggregate relationship; no recurring scoring or runtime authority |
| canonical agent governance prompts | reusable input and output contracts for recurring agent work |
| Provider Registry | provider identity and translation facts |
| Authored native provider documents | provider-specific loading and syntax |
| Generated native adapters | role translation and thin Claude skill pointers |
| Stage 99 Registry | document shape and lifecycle machine contract |
| Validators and suites | focused predicate execution and routing |

Governance, role, skill, knowledge and prompt documents are English and every
`README.md` is Korean; each profile's Registry `language` field decides, and
the documentation protocol owns the rule. Native adapters consume the same
meaning without creating another language or policy authority.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Bootstrap entry (root shim to shared policy and provider adapter) | Root `AGENTS.md`/`CLAUDE.md`, `.agents/governance/` and the matching authored provider document | Claude, Codex and Antigravity | [canonical agent governance bootstrap](../../../../.agents/governance/bootstrap.md) | The description records no failure handling for this interface. |
| Provider Registry translation facts | Provider Registry | Generated native adapters | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Stage 99 Registry document contract | Stage 99 Registry | The description names no consumer for this interface. | [Stage 99 Registry](../../../99.templates/registry.json) | The description records no failure handling for this interface. |
| Canonical `SKILL.md` and native skill adapters | `.agents/skills/` | Claude (`disable-model-invocation: true`) and Codex (`allow_implicit_invocation: false`) | The canonical `SKILL.md` with `name`, `description` and `metadata` | The description records no failure handling for this interface. |
| Shared memory store | `scripts/operations/agent_memory.py` | Claude, Codex and Antigravity | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Task handoff and resumption | Current Task and reviewed Git diff | Controller resuming work | [Approval Boundaries](../../04.quality/approval-boundaries.md#authorization-source-and-records) | A material mismatch stops dependent work until it is reconciled. |

- Bootstrap moves from the root shim to the shared policy and the matching provider adapter, per the Runtime View.
- The Provider Registry carries provider identity and translation facts, and the Stage 99 Registry carries document shape and lifecycle.
- The canonical `SKILL.md` uses `name`, `description` and `metadata`, and native adapters require explicit invocation.

#### Runtime Behavior

##### Normal Flow

###### Runtime View
<!-- core-payload-level:4 -->

Bootstrap moves from the root shim to the shared agent governance policy and
the matching provider adapter. It selectively loads only the canonical
role/skill and the active Spec/Task the request needs. The canonical
`SKILL.md` uses `name`, `description`, and `metadata` that carries the
existing contract. Codex's skill-local `allow_implicit_invocation: false` and
Claude's `disable-model-invocation: true` require explicit invocation, and
discovery itself is neither an approval nor observed runtime acceptance.
The Provider Registry's translation facts generate and verify the native
surface, and the Stage 99 Registry verifies the profile and lifecycle of
repository documents. The execution result returns to the current Task and
the reviewed Git diff. Handoff is a derived Task view; resumption follows
[Approval Boundaries](../../04.quality/approval-boundaries.md#authorization-source-and-records),
and a material mismatch stops dependent work until it is reconciled.

###### Deployment View
<!-- core-payload-level:4 -->

The implementation surface is tracked Markdown, YAML, JSON, TOML, and
validation scripts. Provider sync and governance tests check projection
freshness. A document or adapter change alone does not require Docker
runtime, a remote service, or secret mutation.

##### Failure and Recovery

This description records no failure boundary beyond its Risks: static renderer parity proves tracked configuration only, and a provider runtime change can alter the loading behavior that an authored adapter describes. An adapter cannot relax the shared approval boundary.

#### Quality Scenarios

##### Scenarios

###### Quality Attributes
<!-- core-payload-level:4 -->

- **Determinism**: the same source and registry must produce the same
  projection and verdict.
- **Security**: an adapter cannot relax the shared agent governance approval
  boundary.
- **Maintainability**: policy, provider translation, and document schema each
  have exactly one owner.
- **Efficiency**: bootstrap loads request-relevant context, not the whole
  corpus.
- **Recoverability**: the canonical sources and the current Task hold current
  state; a reviewed Git diff shows a change, but no current knowledge or
  recovery depends on Git history, snapshots or SHA pins.

###### Risks
<!-- core-payload-level:4 -->

- Static renderer parity proves tracked configuration only; native invocation, hook
  trust and runtime acceptance need direct evidence.
- A provider runtime change can alter loading behavior that the authored
  adapter describes.

##### Trade-offs

- Keeping one canonical `.agents/` source with generated native adapters
  gives single ownership and deterministic projection, but static renderer
  parity proves tracked configuration only; native invocation, hook trust and
  runtime acceptance need direct evidence (Quality Attributes, Risks).
- Authored provider adapters describe native loading, so a provider runtime
  change can alter loading behavior that the adapter describes (Risks).
- Explicit invocation is required for skills, and discovery is neither an
  approval nor observed runtime acceptance (Runtime View).
- Recoverability relies on the canonical sources and the current Task, not on
  Git history, snapshots or SHA pins (Quality Attributes).

#### Decisions and Adoption

##### Decisions

- [ADR-0032 Canonical Agent Governance Home](../02.decisions/0032-canonical-agent-governance-home.md)
- [ADR-0034 Canonical Knowledge and Prompt Surfaces](../02.decisions/0034-canonical-knowledge-and-prompt-surfaces.md)

##### Adoption Boundaries

###### Requirement Mapping
<!-- core-payload-level:4 -->

- [REQ-0024 Agent Governance Standardization](../../../01.requirements/0024-agent-governance-standardization.md)

###### Currentness and Lineage
<!-- core-payload-level:4 -->

- [canonical agent governance bootstrap](../../../../.agents/governance/bootstrap.md)
- [Stage 99 Registry](../../../99.templates/registry.json)
- SPEC-0264 (retired) delivered folder guides through the provider adapters and the shared hook dispatcher.
- SPEC-0253 (retired) removed the frozen archive payload boundary and the deleted-Task CI gate evidence owner from the QA and CI surfaces.
- SPEC-0270 (retired) delivered the 1 GiB shared memory capacity ledger, bounded read-only search and memory backup source.
- SPEC-0254 (retired) delivered the plain-text stage identities in infra READMEs, the agent-governance suite selection for folder guide edits, the `common/agent-guide` type and the active folder guides.
- SPEC-0251 (retired) split folder README (people) from folder AGENTS.md (agents), added the placement rule and the nine first folder guides.

###### Evolution
<!-- core-payload-level:4 -->

- A new provider enters through a Provider Registry entry and an authored
  adapter, never a second policy copy.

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
