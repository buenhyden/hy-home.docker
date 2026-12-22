---
title: "Canonical Agent Governance Home"
version: "3.0.1"
type: "governance/workspace-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
artifact_id: "WS-ADR-0001"
created: "2026-09-06"
---

# WS-ADR-0001: Canonical Agent Governance Home

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the architecture-decision payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 현재 맥락과 결정 동인

##### Context

###### Problem and Drivers
<!-- core-payload-level:4 -->

A retired ADR separated the responsibilities of common norms, document machine
contracts, executors, and native adapters. While keeping that separation, the
user explicitly requested moving the common canonical source to
repository-owned `.agents/` and removing the old governance directory. That
relocation is complete; this record keeps the reasons and constraints of the
resulting location model, and the policy owners keep the procedures.

- Keep exactly one canonical source per shared meaning and changeable list.
- Align each supported provider's native skill discovery with the actual
  owning path.
- Preserve native format and per-provider support differences, and existing
  approval/security boundaries.
- Keep role and skill identifiers stable.
- Document validation and CI must not miss the hidden canonical source.

###### Sources
<!-- core-payload-level:5 -->

- [Agent governance requirement](../../../01.requirements/0015-agent-governance-standardization.md)
- [Canonical adapter architecture](../01.descriptions/0001-agent-governance-canonical-adapter.md)
- [Shared agent memory decision](0006-shared-agent-memory-store.md)

###### Decision Scope
<!-- core-payload-level:4 -->

The decision covers the location and loading of the common canonical source: `.agents/` replaces the old governance directory as the home of common policy, roles, skills, and the provider mapping. It does not grant execution approval to access operational input, and archived Tasks and already-frozen bodies are not modified.

#### 검토한 대안

##### Options

###### Considered Options
<!-- core-payload-level:4 -->

| Alternative | Effect and cost | Judgment |
| --- | --- | --- |
| Move the reviewed canonical source to `.agents` | Aligns native skill discovery with ownership; requires converting all consumers | Fits the request's goal |
| Keep the canonical source at the current document Stage | Preserves existing explicit reads; misses the requested canonical location/discovery goal | Not adopted for this request |
| Full duplication or root symlink | Duplicate authority, format mixing, output/input cycle and boundary risk | Not adopted |

###### Trade-offs
<!-- core-payload-level:4 -->

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Move the reviewed canonical source to `.agents` | Aligns native skill discovery with ownership. | Requires converting all consumers. | Chosen because it fits the request's goal; adopted after an independent design review. |
| Keep the canonical source at the current document Stage | Preserves existing explicit reads. | Misses the requested canonical location/discovery goal. | Not adopted for this request because it misses the requested canonical location/discovery goal. |
| Full duplication or root symlink | The ADR records no benefit for this option. | Duplicate authority, format mixing, output/input cycle and boundary risk. | Not adopted because of duplicate authority, format mixing, and output/input cycle and boundary risk. |

Moving the canonical source aligns native skill discovery with ownership but requires converting all consumers. Keeping it at the current document Stage preserves existing explicit reads but misses the requested location/discovery goal. Full duplication or a root symlink brings duplicate authority, format mixing, and output/input cycle and boundary risk.

#### 선택된 결정과 이유

##### Decision

###### Chosen Option
<!-- core-payload-level:4 -->

Adopt the following location model after an independent design review.

- `.agents/governance/` owns agent execution rules. Workspace-wide language,
  documentation, CI, quality and SDLC policy is owned in `docs/00.workspace/`
  and is not duplicated under `.agents/`.
- `.agents/roles/` owns the existing responsibility/input-output/permission/
  delegation contracts.
- `.agents/skills/<name>/SKILL.md` owns the actual invocable procedures.
  Existing metadata is preserved inside the standard native envelope, and each
  supported provider's explicit invocation control applies.
- The governance/providers Registry owns the common provider mapping. The
  supported providers are Claude, Codex and Antigravity (`antigravity`). Each
  provider's authored description (`.claude/provider.md`, `.codex/provider.md`,
  `.agents/providers/antigravity/provider.md`) owns loading and syntax
  differences, and generated READMEs and role/skill adapters use the native
  locations. Generated output is not an input canonical source.
- Stage 99 is the sole machine authority for document path, profile, ID,
  section, lifecycle, traceability, and template. Existing scripts own
  execution verification and conversion.
- The script manifest, validation suites and workflow configuration keep
  their inventory responsibility. The location model grants no execution
  approval to access operational input.
- Detailed Requirement, Architecture, Spec/Plan/Task, and Operations documents
  stay in the existing docs. Stage 90 is non-authoritative evidence. Stage 98
  holds no records (WS-ADR-0007).
- The old common directory is not a reading, generation, linking or fallback
  target. An old path survives only as a regression-test negative example.

###### Authority and Effect
<!-- core-payload-level:4 -->

Decided by the owner, @buenhyden; status `accepted`. The approval basis is the explicit relocation request in the current
conversation and the actual independent review recorded in the Task. No
commit, remote, operations, secret, or global setting changes are approved.
Protected-path writes are performed only through the normal approval procedure
with a bounded target and action. Effective from 2026-09-06.

###### Supersession
<!-- core-payload-level:5 -->

- **Superseded decisions**: two earlier ADRs, retired before the P17 cutover, first defined the Stage 00 canonical adapter model and then replaced it with a separated workspace governance authority model. This decision replaces the second; it and the [canonical adapter architecture](../01.descriptions/0001-agent-governance-canonical-adapter.md) hold what remains current.

#### 긍정적·부정적 영향 및 후속 조치

##### Consequences

###### Impacts
<!-- core-payload-level:4 -->

- Common skills become native discovery targets, so controls that block
  implicit execution expansion must be checked separately from actual
  discovery results. Metadata is not an approval gate.
- Canonical input is not a generation/quarantine/deletion target. Unexpected
  files are preserved and cause failure.
- Path changes also change the Registry/schema/template/validator/test and
  relative links together.
- New plugins, servers, memory, `.codex/config.toml`, or additional common
  directories are not created for formal symmetry. Model, permission, and hook
  trust are not changed. WS-ADR-0006 narrows this for shared memory and
  `.codex/config.toml` only.
- Local syntax/contract success, native discovery, invocation, permission
  enforcement, and actual hook receipt are separate pieces of evidence.

###### Follow-up
<!-- core-payload-level:4 -->

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

On 2026-12-13, at the owner's direction, the record was amended in place to
name the three supported providers and to state the completed relocation as the
current location model rather than as steps to run again.

On 2026-12-22, with the owner's approval, the record names the adopted
Antigravity adapter instead of describing its adoption as a future step.

###### Compliance
<!-- core-payload-level:5 -->

Required static checks, protected-path
approval status, and pending native verification continue to be tracked in the
current Task.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

Parent trace (formerly the `parent_ids` frontmatter): [WS-AD-0001 Agent Governance Canonical Adapter Architecture](../01.descriptions/0001-agent-governance-canonical-adapter.md).
The role payload retains the other owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
