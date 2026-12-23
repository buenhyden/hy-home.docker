---
title: "Tests Agent Guide"
version: "1.0.5"
type: "common/agent-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Tests Agent Guide
  layer: agent
updated: "2026-12-23"
---

# Tests Agent Guide

## Scope

### Allowed Scope

`tests/` holds repository-wide tests. `tests/lib/<domain>/` mirrors the
library units in `scripts/lib/<domain>/`, and `tests/validation/` covers
entrypoints and execution context. This guide routes an agent that adds or
changes a test. The human guide is [README.md](README.md).

`tests/lib/`, `tests/validation/`, `tests/fixtures/` and
`tests/requirements-integration.txt`.

#### Non-goals

Package-local tests under `projects/` belong to their package.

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
  [task checklists](../docs/00.workspace/04.quality/0003-task-checklists.md).
- Role: [`qa-engineer`](../.agents/roles/qa-engineer.md).
- Skills: [`test-authoring`](../.agents/skills/test-authoring/SKILL.md),
  [`e2e-testing`](../.agents/skills/e2e-testing/SKILL.md).
- Prompt: [test design](../.agents/prompts/test-design.md).
- Provider loading: [Claude adapter](../.claude/provider.md),
  [Codex adapter](../.codex/provider.md),
  [Antigravity adapter](../.agents/providers/antigravity/provider.md).

### Execution

#### Inspect and Change

- Check `scripts/` and package scripts for an existing check before adding a
  test.
- Build fixtures with `_fixtures.py`-style builders in a temporary directory;
  add `tests/fixtures/` only for input a builder cannot reproduce.
- Synthetic identity literals in test fixtures (temporary roots, in-memory
  data, schema fixtures) are format samples, not citations of the documents
  that once held those numbers.

#### Local Obligations

- Place a library test in the mirroring `tests/lib/<domain>/` module and an
  entrypoint test in `tests/validation/`.
- Register every new test module in its suite in `.github/workflow-contract.yml`.
  The full profile must reach each module exactly once,
  which `tests/lib/test_surface_ownership.py` enforces.
- After changing suite or path selection in `.github/workflow-contract.yml`,
  run every module that `git grep -l select_public_suites -- tests` lists;
  several pin the exact suites.
- A RED/GREEN test fails without the change it proves; confirm that before
  recording it.
- Opt-in integration tests skip unless `HYHOME_INTEGRATION=1`; report a skip
  as `NOT_RUN`, never as a live pass.

## Boundaries

### Authority

#### Stop and Escalate

Stop and report when this guide and its canonical owner disagree (the owner
wins and this guide is corrected), when an action needs an approval that
[approval boundaries](../docs/00.workspace/04.quality/0001-approval-boundaries.md)
has not granted, or when a required check fails.

#### Protected Actions

- Delete a test only when the behavior it checks is removed, and replace a
  removed fail-closed check.

### Secrets and External Effects

This guide adds no secret or external-effect rule;
[approval boundaries](../docs/00.workspace/04.quality/0001-approval-boundaries.md) owns both.

## Verification

### Checks

- `python3 -m unittest tests.lib.test_surface_ownership`
- `python3 scripts/validation/run-ci-gate.py --profile changed --explain`
- `python3 scripts/validation/check-script-manifest.py`

### Reporting

#### Evidence and Limits

Record each check's command, revision and exit in the current Task, or in the
change description when no Spec applies. These
checks are static or local; they do not prove runtime state, native provider
delivery, remote enforcement or owner acceptance.

#### Handoff

Record progress, decisions and evidence in the same place, and leave the
next owner named there. Human-facing and related documents:

- [Tests README](README.md)
- [Scripts agent guide](../scripts/AGENTS.md)
