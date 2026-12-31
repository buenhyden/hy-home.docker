---
title: "Specifications Agent Guide"
version: "1.1.0"
type: "common/agent-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Specifications Agent Guide
  layer: agent
updated: "2026-12-31"
---

# Specifications Agent Guide

## Scope

### Allowed Scope

Stage 03 holds Spec Packages: a Spec contracts the change, a design describes
structure that is not built yet when one is needed, a Plan sequences the work,
and Tasks record execution and evidence. This guide routes an agent that
creates or executes a package. The human guide is [README.md](README.md).

`####-<slug>/spec.md`, `design.md`, `plan.md`, `01.tasks/tsk-####-<slug>.md`, `02.contracts/` and
this folder's README.

#### Non-goals

Long-lived requirements, the structure that exists and operating procedures
belong to Stage 01, Stage 00 and Stage 05, and agent rules to governance.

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
  [SDLC](../00.workspace/03.process/0006-sdlc.md),
  [workflows](../../.agents/governance/workflows.md),
  [documentation protocol](../00.workspace/03.process/0003-documentation-protocol.md),
  [task checklists](../00.workspace/04.quality/0003-task-checklists.md),
  [quality standards](../00.workspace/04.quality/0002-quality-standards.md).
- Roles: [`workflow-supervisor`](../../.agents/roles/workflow-supervisor.md),
  [`code-reviewer`](../../.agents/roles/code-reviewer.md).
- Skills: [`execution-plan-agent`](../../.agents/skills/execution-plan-agent/SKILL.md),
  [`task-breakdown-agent`](../../.agents/skills/task-breakdown-agent/SKILL.md),
  [`change-review-execution`](../../.agents/skills/change-review-execution/SKILL.md).
- Prompt: [handoff](../../.agents/prompts/handoff.md).
- Provider loading: [Claude adapter](../../.claude/provider.md),
  [Codex adapter](../../.codex/provider.md),
  [Antigravity adapter](../../.agents/providers/antigravity/provider.md).

### Execution

#### Inspect and Change

- Load the governing Spec, its design, the Plan and current Task before a change this package governs,
  and record progress, decisions and evidence in that Task.
- Create documents from
  [`spec.template.md`](../99.templates/02.templates/03.specs/spec.template.md),
  [`design.template.md`](../99.templates/02.templates/03.specs/design.template.md),
  [`plan.template.md`](../99.templates/02.templates/03.specs/plan.template.md) and
  [`task.template.md`](../99.templates/02.templates/03.specs/task.template.md).
  Allocate the next Spec number from the Registry `spec` space and advance its
  high-water mark in the same change.
- Answer `#### Design` below Goal in every Spec, and add `design.md` only when
  the change [needs a design](../00.workspace/03.process/0003-documentation-protocol.md#design-of-a-spec-package).
  The [SDLC](../00.workspace/03.process/0006-sdlc.md#sequence) says who approves
  it and what a change of it during the work requires.
- Record each check as an Evidence row with an honest result from the
  Registry `result_domain` in [`registry.json`](../99.templates/registry.json)
  and the revision it examined. What a row may
  `Resolve` is defined by the [SDLC](../00.workspace/03.process/0006-sdlc.md#sequence)
  and the Registry `evidence_columns` contract.
- Remove a package only as the
  [retirement preconditions](../00.workspace/03.process/0003-documentation-protocol.md#retirement-preconditions)
  and the [SDLC](../00.workspace/03.process/0006-sdlc.md#sequence) readiness and
  approval sequence define it.

#### Local Obligations

- Write prose in English, per the profile `language`.

## Boundaries

### Authority

#### Stop and Escalate

Stop and report when this guide and its canonical owner disagree (the owner
wins and this guide is corrected), when an action needs an approval that
[approval boundaries](../00.workspace/04.quality/0001-approval-boundaries.md)
has not granted, or when a required check fails.

#### Protected Actions

- Never edit the body of a terminal Task. Record a later correction in the
  current Task instead.

### Secrets and External Effects

This guide adds no secret or external-effect rule;
[approval boundaries](../00.workspace/04.quality/0001-approval-boundaries.md) owns both.

## Verification

### Checks

- `python3 scripts/validation/check-document-corpus-lifecycle.py`
- `python3 scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main`
- `python3 scripts/validation/check-document-links.py --mode alignment`
- `python3 scripts/validation/check-document-links.py --mode commands`

### Reporting

#### Evidence and Limits

Record each check's command, revision and exit in the current Task. These
checks are static or local; they do not prove runtime state, native provider
delivery, remote enforcement or owner acceptance.

#### Handoff

Record progress, decisions and evidence in the current Task, and leave the
next owner named there. Human-facing and related documents:

- [Specifications README](README.md)
- [Task template](../99.templates/02.templates/03.specs/task.template.md)
