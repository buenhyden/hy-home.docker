---
title: "Operations Agent Guide"
version: "1.0.7"
type: "common/agent-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Operations Agent Guide
  layer: agent
updated: "2026-12-31"
---

# Operations Agent Guide

## Scope

### Allowed Scope

Stage 05 holds operator knowledge: Guides, Policies, Runbooks and incident
packets. This guide routes an agent that authors them or responds to an
incident. The human guide is [README.md](README.md).

`01.guides/`, `02.policies/`, `03.runbooks/` (by numbered family), `04.incidents/<year>/`
and their READMEs.

#### Non-goals

Product requirements belong to Stage 01, and designs that are not built yet to
the `design.md` of their Stage 03 Spec Package; change execution belongs to the
Stage 03 Task.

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
  [approval boundaries](../00.workspace/04.quality/0001-approval-boundaries.md),
  [environment constraints](../../.agents/governance/environment-constraints.md).
- Roles: [`doc-writer`](../../.agents/roles/doc-writer.md),
  [`incident-responder`](../../.agents/roles/incident-responder.md).
- Skills: [`ops-runbook-agent`](../../.agents/skills/ops-runbook-agent/SKILL.md),
  [`incident-response`](../../.agents/skills/incident-response/SKILL.md),
  [`stateful-recovery-contract-review`](../../.agents/skills/stateful-recovery-contract-review/SKILL.md).
- Hook rules: [`warn-stage-doc-edit`](../../.agents/governance/hooks/hookify.warn-stage-doc-edit.md).
- Provider loading: [Claude adapter](../../.claude/provider.md),
  [Codex adapter](../../.codex/provider.md),
  [Antigravity adapter](../../.agents/providers/antigravity/provider.md).

### Execution

#### Inspect and Change

- Author from the operations templates:
  [guide](../99.templates/02.templates/05.operations/guide.template.md),
  [policy](../99.templates/02.templates/05.operations/policy.template.md),
  [runbook](../99.templates/02.templates/05.operations/runbook.template.md),
  [incident](../99.templates/02.templates/05.operations/incident.template.md),
  [postmortem](../99.templates/02.templates/05.operations/postmortem.template.md).
  Identities are `GDE-####`, `POL-####`, `RUN-####` and `inc-YYYY-####`.
- Store incident packets only at
  `04.incidents/<year>/inc-####-<slug>/incident.md` and `postmortem.md`.

#### Local Obligations

- A Guide's `implementation_services` must name the exact Compose path and
  service it documents; the operations catalog joins Guides, Policies and
  Runbooks to Compose, so do not add a parallel service registry.
- Stage 05 operations documents are Korean; this agent guide is English.
- Name a runtime version only by linking the Compose file or Dockerfile that pins
  it. The metadata check also reads a bare section number such as `8.5.1` as a
  version, so name the section instead.
- A stage index links each member folder's README exactly once.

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

- Never write a secret value; name a secret only by its file or reference.
- A procedure step that changes live runtime, remote settings or stateful data
  is executed only once the user names its exact target; documenting it grants
  no approval.

## Verification

### Checks

- `python3 scripts/validation/check-operations-catalog.py`
- `python3 scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main`
- `python3 scripts/validation/check-document-links.py --mode alignment`

### Reporting

#### Evidence and Limits

Record each check's command, revision and exit in the current Task, or in the
change description when no Spec applies. These
checks are static or local; they do not prove runtime state, native provider
delivery, remote enforcement or owner acceptance.

#### Handoff

Record progress, decisions and evidence in the same place, and leave the
next owner named there. Human-facing and related documents:

- [Operations README](README.md)
- [Runbook template](../99.templates/02.templates/05.operations/runbook.template.md)
