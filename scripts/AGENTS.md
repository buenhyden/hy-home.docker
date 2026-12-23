---
title: "Scripts Agent Guide"
version: "1.1.4"
type: "common/agent-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Scripts Agent Guide
  layer: agent
updated: "2026-12-23"
---

# Scripts Agent Guide

## Scope

### Allowed Scope

`scripts/` holds the executable gates: validators, hardening checks, hooks,
operation commands and their shared libraries. This guide routes an agent that
changes or runs them. The human guide is [README.md](README.md).

`scripts/validation/`, `scripts/hardening/`, `scripts/hooks/`,
`scripts/knowledge/`, `scripts/operations/`, `scripts/security/`,
`scripts/lib/<domain>/` and `scripts/manifest.yaml`.

#### Non-goals

Policy text is out of scope; a script implements a canonical rule and never
becomes its owner.

### Instruction Precedence

When this guide and the owner of a rule it summarizes disagree, the owner wins
and this guide is corrected
([documentation protocol](../docs/00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd)).
[Bootstrap](../.agents/governance/bootstrap.md#authority-and-precedence)
sets the full precedence order; a folder guide routes only and never overrides
canonical governance or a Stage contract.

## Workflow

### Intake

- [Bootstrap](../.agents/governance/bootstrap.md),
  [quality standards](../docs/00.workspace/04.quality/0002-quality-standards.md),
  [approval boundaries](../docs/00.workspace/04.quality/0001-approval-boundaries.md),
  [GitHub governance](../docs/00.workspace/03.process/0005-github-governance.md).
- Roles: [`qa-engineer`](../.agents/roles/qa-engineer.md),
  [`ci-cd-engineer`](../.agents/roles/ci-cd-engineer.md),
  [`hook-developer`](../.agents/roles/hook-developer.md).
- Skills: [`ci-cd-patterns`](../.agents/skills/ci-cd-patterns/SKILL.md),
  [`style-validation`](../.agents/skills/style-validation/SKILL.md),
  [`test-authoring`](../.agents/skills/test-authoring/SKILL.md).
- Hook rule: [`warn-pre-commit-manual`](../.agents/governance/hooks/hookify.warn-pre-commit-manual.md).
- Native hooks: `.claude/hooks/`, `.codex/hooks.json` and the generated
  `.agents/hooks.json` (Antigravity, through
  `scripts/lib/hooks/antigravity_hook.py`) call
  `scripts/hooks/agent-event-hook.sh`, which calls
  `scripts/hooks/post-tool-validate.sh` for post-edit validation on Claude and
  Codex; the Antigravity PostToolUse route only captures.
- Provider loading: [Claude adapter](../.claude/provider.md),
  [Codex adapter](../.codex/provider.md),
  [Antigravity adapter](../.agents/providers/antigravity/provider.md).

### Execution

#### Inspect and Change

- Inspect the selected gates with
  `python3 scripts/validation/run-ci-gate.py --profile changed --explain`
  before running them.

#### Local Obligations

- Register every new, moved or retired script in `scripts/manifest.yaml`; the
  Script Manifest check rejects an unregistered or orphaned script.
- Give a change to `scripts/lib/<domain>/` a behavior test in
  `tests/lib/<domain>/`, and a CLI or entrypoint change a test in
  `tests/validation/`.

## Boundaries

### Authority

Stop and report when this guide and its canonical owner disagree (the owner
wins and this guide is corrected), when an action needs an approval that
[approval boundaries](../docs/00.workspace/04.quality/0001-approval-boundaries.md)
has not granted, or when a required check fails.

### Secrets and External Effects

- Let the installed hooks check the reviewed index and message on an ordinary
  commit when their delivery has been confirmed. If delivery is unconfirmed or
  a diagnosis is needed, use
  `scripts/validation/run-ci-precommit.sh --mode local-staged` for the reviewed
  index, then commit normally. Never run `pre-commit run` directly.
- An all-files run follows the
  [execution boundary](../docs/00.workspace/04.quality/0004-validation-routing.md#execution-boundary)
  and its `scripts/validation/run-agent-precommit-all-files.sh` route.
- Generated provider surfaces under `.claude/` and `.codex/`, the Antigravity
  native outputs the Provider Registry lists under `.agents/`, and each folder
  `CLAUDE.md` import shim beside a folder `AGENTS.md`, come from
  `scripts/operations/provider_surface_renderer.py`; re-render them, never
  hand-edit them.
- A script never prints, logs or writes a secret value.

## Verification

### Checks

- `python3 scripts/validation/check-script-manifest.py`
- `python3 scripts/operations/provider_surface_renderer.py --check`
- `python3 scripts/validation/check-agent-governance-contract.py`

### Reporting

#### Evidence and Limits

Record each check's command, revision and exit in the current Task, or in the
change description when no Spec applies. These
checks are static or local; they do not prove runtime state, native provider
delivery, remote enforcement or owner acceptance.

#### Handoff

Record progress, decisions and evidence in the same place, and leave the
next owner named there. Human-facing and related documents:

- [Scripts README](README.md)
- [Tests agent guide](../tests/AGENTS.md)
