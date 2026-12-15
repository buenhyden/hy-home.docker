---
title: "Canonical Agent Governance Home"
version: "2.2.0"
type: "sdlc/architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "architecture"
artifact_id: "ADR-0032"
parent_ids:
- "AD-0027"
created: "2026-09-06"
---

# ADR-0032: Canonical Agent Governance Home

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

#### Context

##### Problem and Drivers

ADR-0029 separated the responsibilities of common norms, document machine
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
<!-- core-payload-level:4 -->

- [Agent governance requirement](../../../01.requirements/0024-agent-governance-standardization.md)
- [Canonical adapter architecture](../01.descriptions/0027-agent-governance-canonical-adapter.md)
- [Shared agent memory decision](0049-shared-agent-memory-store.md)
- Preserved-record decision: ADR-0031 (retired)
- Owning specification: SPEC-0173 (retired)
- Plan: SPEC-0173-PLAN-0001 (retired)

##### Decision Scope

The decision covers the location and loading of the common canonical source: `.agents/` replaces the old governance directory as the home of common policy, roles, skills, and the provider mapping. It does not grant execution approval to access operational input, and archived Tasks and already-frozen bodies are not modified.

#### Options

##### Considered Options

| Alternative | Effect and cost | Judgment |
| --- | --- | --- |
| Move the reviewed canonical source to `.agents` | Aligns native skill discovery with ownership; requires converting all consumers | Fits the request's goal |
| Keep the canonical source at the current document Stage | Preserves existing explicit reads; misses the requested canonical location/discovery goal | Not adopted for this request |
| Full duplication or root symlink | Duplicate authority, format mixing, output/input cycle and boundary risk | Not adopted |

##### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Move the reviewed canonical source to `.agents` | Aligns native skill discovery with ownership. | Requires converting all consumers. | Chosen because it fits the request's goal; adopted after an independent design review. |
| Keep the canonical source at the current document Stage | Preserves existing explicit reads. | Misses the requested canonical location/discovery goal. | Not adopted for this request because it misses the requested canonical location/discovery goal. |
| Full duplication or root symlink | The ADR records no benefit for this option. | Duplicate authority, format mixing, output/input cycle and boundary risk. | Not adopted because of duplicate authority, format mixing, and output/input cycle and boundary risk. |

Moving the canonical source aligns native skill discovery with ownership but requires converting all consumers. Keeping it at the current document Stage preserves existing explicit reads but misses the requested location/discovery goal. Full duplication or a root symlink brings duplicate authority, format mixing, and output/input cycle and boundary risk.

#### Decision

##### Chosen Option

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
  and Antigravity's when its native surface is adopted) owns loading and syntax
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
  holds no records (ADR-0051).
- The old common directory is not a reading, generation, linking or fallback
  target. An old path survives only as a regression-test negative example.

##### Authority and Effect

Decided by the owner, @buenhyden; status `accepted`. The approval basis is the explicit relocation request in the current
conversation and the actual independent review recorded in the Task. No
commit, remote, operations, secret, or global setting changes are approved.
Protected-path writes are performed only through the normal approval procedure
with a bounded target and action. Effective from 2026-09-06.

###### Supersession
<!-- core-payload-level:4 -->

ADR-0029 is retired and its number is reserved in the Registry.

- Predecessor authority decision: ADR-0029 (retired, historical)
- **Superseded decisions**: ADR-0027 defined the Stage 00 canonical adapter model, and ADR-0029 replaced it with a separated workspace governance authority model. This decision replaces ADR-0029.

#### Consequences

##### Impacts

- Common skills become native discovery targets, so controls that block
  implicit execution expansion must be checked separately from actual
  discovery results. Metadata is not an approval gate.
- Canonical input is not a generation/quarantine/deletion target. Unexpected
  files are preserved and cause failure.
- Path changes also change the Registry/schema/template/validator/test and
  relative links together.
- New plugins, servers, memory, `.codex/config.toml`, or additional common
  directories are not created for formal symmetry. Model, permission, and hook
  trust are not changed. ADR-0049 narrows this for shared memory and
  `.codex/config.toml` only.
- Local syntax/contract success, native discovery, invocation, permission
  enforcement, and actual hook receipt are separate pieces of evidence.

##### Follow-up

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

On 2026-12-13, at the owner's direction, the record was amended in place to
name the three supported providers and to state the completed relocation as the
current location model rather than as steps to run again.

###### Compliance
<!-- core-payload-level:4 -->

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

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
