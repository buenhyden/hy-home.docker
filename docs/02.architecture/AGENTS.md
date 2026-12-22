---
title: "Architecture Agent Guide"
version: "1.2.2"
type: "common/agent-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Architecture Agent Guide
  layer: agent
updated: "2026-12-22"
---

# Architecture Agent Guide

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the agent-guide payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Scope

##### Allowed Scope

###### Allowed Surface
<!-- core-payload-level:4 -->

Stage 02 holds Architecture Descriptions and Architecture Decision Records as
temporary development artifacts; promoted current facts belong to their
durable owners. This guide routes an agent that changes a file here. The human
guide is [README.md](README.md).

`01.descriptions/####-<slug>.md` (`PROD-AD-####`),
`02.decisions/####-<slug>.md` (`PROD-ADR-####`) and the READMEs of this folder.

###### Non-goals
<!-- core-payload-level:4 -->

Requirements, change contracts and operating procedures belong to Stage 01,
Stage 03 and Stage 05.

##### Instruction Precedence

When this guide and the owner of a rule it summarizes disagree, the owner wins
and this guide is corrected
([documentation protocol](../00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd)).
[Bootstrap](../../.agents/governance/bootstrap.md#authority-and-precedence)
sets the full precedence order; a folder guide routes only and never overrides
canonical governance or a Stage contract.

#### Workflow

##### Intake

- [Bootstrap](../../.agents/governance/bootstrap.md),
  [documentation protocol](../00.workspace/03.process/0003-documentation-protocol.md),
  [stage authoring matrix](../00.workspace/01.project/0002-stage-authoring-matrix.md),
  [approval boundaries](../00.workspace/04.quality/0001-approval-boundaries.md).
- Roles: [`doc-writer`](../../.agents/roles/doc-writer.md),
  [`rules-engineer`](../../.agents/roles/rules-engineer.md) for governance
  review.
- Skills: [`adr-writing`](../../.agents/skills/adr-writing/SKILL.md),
  [`requirements-to-design-agent`](../../.agents/skills/requirements-to-design-agent/SKILL.md).
- Hook rules: [`warn-stage-doc-edit`](../../.agents/governance/hooks/hookify.warn-stage-doc-edit.md),
  [`enforce-docs-templates`](../../.agents/governance/hooks/hookify.enforce-docs-templates.md).
- Provider loading: each provider router reaches the
  [bootstrap](../../.agents/governance/bootstrap.md) and this guide; native
  syntax lives only in the [Claude adapter](../../.claude/provider.md), the
  [Codex adapter](../../.codex/provider.md) and the
  [Antigravity adapter](../../.agents/providers/antigravity/provider.md). No
  router copies this guide's rules or namespace.

##### Execution

###### Inspect and Change
<!-- core-payload-level:4 -->

- Create a Description from
  [`product-architecture-description.template.md`](../99.templates/02.templates/02.architecture/product-architecture-description.template.md)
  and an ADR from
  [`product-architecture-decision.template.md`](../99.templates/02.templates/02.architecture/product-architecture-decision.template.md),
  under the `product-architecture-description` and
  `product-architecture-decision` profiles (`PROD-AD-####`, `PROD-ADR-####`).
  The existing documents use the same `product-architecture-description` and
  `product-architecture-decision` profiles; the workspace architecture
  documents under `docs/00.workspace/02.architecture/` use the
  `ws-architecture-description` and `ws-architecture-decision` profiles.
- A new ADR enters as `proposed`, the initial status of the
  `architecture-decision` lifecycle in the [Registry](../99.templates/registry.json);
  the [SDLC](../00.workspace/03.process/0006-sdlc.md) owns the ADR states.
- Change a Description or ADR in place under the owner's direction, bumping
  `version`; do not add a replacement or redirect file. When a decision is
  replaced, per
  [WS-ADR-0007](../00.workspace/02.architecture/02.decisions/0007-summarize-and-delete-retirement.md) and the
  [documentation protocol](../00.workspace/03.process/0003-documentation-protocol.md),
  the new ADR summarizes it under a `Supersession` heading in Decision
  `Authority and Effect`, the old ADR is deleted in the same change, and its
  number goes into the Registry `reserved_history`. Stage 02 uses no
  `supersedes` or `superseded_by` metadata and no `deprecated` or
  `superseded` status.
- When a member's current facts are promoted to their durable owner, delete
  the member and its README link in the same change. A deleted body is not a
  required input or a recovery source, and a status such as `accepted` does
  not by itself complete a live obligation.

###### Local Obligations
<!-- core-payload-level:4 -->

- Current agent working rules come from this guide and canonical governance,
  not from an `AI Agent Guidance` subsection inside a decision.
- Keep the root to `README.md`, `AGENTS.md`, `01.descriptions/`, `02.decisions/`
  and the generated `CLAUDE.md` import shim; the Stage 02 loader rejects any
  other root entry.
- Do not link a retired identity.
- Write prose in English, per the profile `language`.

#### Boundaries

##### Authority

###### Stop and Escalate
<!-- core-payload-level:4 -->

Stop and report when this guide and its canonical owner disagree (the owner
wins and this guide is corrected), when an action needs an approval that
[approval boundaries](../00.workspace/04.quality/0001-approval-boundaries.md)
has not granted, or when a required check fails.

###### Protected Actions
<!-- core-payload-level:4 -->

- Edit only with an authorizing request; Stage documents are read-only by
  default.

##### Secrets and External Effects

- Do not record a secret value, an unobserved runtime state or an interface
  that does not exist as an architecture fact.

#### Verification

##### Checks

- `python3 scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main`
- `python3 scripts/validation/check-document-links.py --mode alignment`
- `python3 scripts/validation/check-document-corpus-lifecycle.py`

##### Reporting

###### Evidence and Limits
<!-- core-payload-level:4 -->

Record each check's command, revision and exit in the current Task. These
checks are static or local; they do not prove runtime state, native provider
delivery, remote enforcement or owner acceptance.

###### Handoff
<!-- core-payload-level:4 -->

Record progress, decisions and evidence in the current Task, and leave the
next owner named there. Human-facing and related documents:

- [Architecture README](README.md)
- [Description template](../99.templates/02.templates/02.architecture/product-architecture-description.template.md)
- [Decision template](../99.templates/02.templates/02.architecture/product-architecture-decision.template.md)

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
