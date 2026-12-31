---
title: "Architecture Agent Guide"
version: "1.4.0"
type: "common/agent-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Architecture Agent Guide
  layer: agent
updated: "2026-12-31"
---

# Architecture Agent Guide

## Scope

### Allowed Scope

Stage 02 holds Architecture Descriptions and Architecture Decision Records as
temporary development artifacts; promoted current facts belong to their
durable owners. This guide routes an agent that changes a file here. The human
guide is [README.md](README.md).

`01.descriptions/####-<slug>.md` (`PROD-AD-####`),
`02.decisions/####-<slug>.md` (`PROD-ADR-####`) and the READMEs of this folder.

#### Non-goals

Requirements, change contracts and operating procedures belong to Stage 01,
Stage 03 and Stage 05.

### Instruction Precedence

When this guide and the owner of a rule it summarizes disagree, the owner wins
and this guide is corrected
([documentation protocol](../00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd)).
[Bootstrap](../../.agents/governance/bootstrap.md#authority-and-precedence)
sets the full precedence order; a folder guide routes only and never overrides
canonical governance or a Stage contract.

## Workflow

### Intake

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

### Execution

#### Inspect and Change

- Add no new document to this folder. A design that is not built yet lives in
  `design.md` of the Spec Package that builds it
  ([documentation protocol](../00.workspace/03.process/0003-documentation-protocol.md#design-of-a-spec-package)).
  The rules below have no document left to apply to.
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
  `architecture-decision` lifecycle in the [Registry](../99.templates/registry.json),
  which owns the ADR states. The
  metadata check compares with `origin/main`, so the proposal must merge first; a
  second pull request sets `accepted` and, in the same change, deletes the ADR it
  replaces.
- Change a Description or ADR in place under the owner's direction, bumping
  `version`; do not add a replacement or redirect file. When a decision is
  replaced, per
  [WS-ADR-0007](../00.workspace/02.architecture/02.decisions/0007-summarize-and-delete-retirement.md) and the
  [documentation protocol](../00.workspace/03.process/0003-documentation-protocol.md),
  the new ADR summarizes it under a `Supersession` heading in `Authority and Effect`, the old ADR is deleted in the same change, and its
  number goes into the Registry `reserved_history`. Stage 02 uses no
  `supersedes` or `superseded_by` metadata and no `deprecated` or
  `superseded` status.
- Promote what is implemented by the [promotion
  rules](../00.workspace/03.process/0003-documentation-protocol.md#promotion-of-a-temporary-architecture-document),
  which own the destination, the order and the review. Delete the member and its
  README link in the change that promotes it, or in the last change of a staged
  promotion, after the owner approves that removal. A deleted body is not a
  required input or a recovery source, and a status such as `accepted` does not
  by itself complete a live obligation.

#### Local Obligations

- Current agent working rules come from this guide and canonical governance,
  not from an `AI Agent Guidance` subsection inside a decision.
- Keep the root to `README.md`, `AGENTS.md`, `01.descriptions/`, `02.decisions/`
  and the generated `CLAUDE.md` import shim, plus `03.diagrams/` when a
  document here publishes a diagram; the Stage 02 loader rejects any other root
  entry.
- Do not link a retired identity.
- Write prose in English, per the profile `language`.

## Boundaries

### Authority

#### Stop and Escalate

Stop and report when this guide and its canonical owner disagree (the owner
wins and this guide is corrected), when an action needs an approval that
[approval boundaries](../00.workspace/04.quality/0001-approval-boundaries.md)
has not granted, or when a required check fails.

#### Protected Actions

- Edit only with an authorizing request; Stage documents are read-only by
  default.

### Secrets and External Effects

- Do not record a secret value, an unobserved runtime state or an interface
  that does not exist as an architecture fact.

## Verification

### Checks

- `python3 scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main`
- `python3 scripts/validation/check-document-links.py --mode all`
- `python3 scripts/validation/check-document-corpus-lifecycle.py`

### Reporting

#### Evidence and Limits

Record each check's command, revision and exit in the current Task, or in the
change description when no Spec applies. These
checks are static or local; they do not prove runtime state, native provider
delivery, remote enforcement or owner acceptance.

#### Handoff

Record progress, decisions and evidence in the same place, and leave the
next owner named there. Human-facing and related documents:

- [Architecture README](README.md)
- [Description template](../99.templates/02.templates/02.architecture/product-architecture-description.template.md)
- [Decision template](../99.templates/02.templates/02.architecture/product-architecture-decision.template.md)
