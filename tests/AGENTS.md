---
title: "Tests Agent Guide"
version: "1.0.1"
type: "common/agent-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: Tests Agent Guide
  layer: agent
updated: "2026-12-22"
---

# Tests Agent Guide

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

`tests/` holds repository-wide tests. `tests/lib/<domain>/` mirrors the
library units in `scripts/lib/<domain>/`, and `tests/validation/` covers
entrypoints and execution context. This guide routes an agent that adds or
changes a test. The human guide is [README.md](README.md).

`tests/lib/`, `tests/validation/`, `tests/fixtures/` and
`tests/requirements-integration.txt`.

###### Non-goals
<!-- core-payload-level:4 -->

Package-local tests under `projects/` belong to their package.

##### Instruction Precedence

When this guide and the owner of a rule it summarizes disagree, the owner wins
and this guide is corrected
([documentation protocol](../docs/00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd)).
[Bootstrap](../.agents/governance/bootstrap.md#authority-and-precedence)
sets the full precedence order; a folder guide routes only and never overrides
canonical governance or a Stage contract.

#### Workflow

##### Intake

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

##### Execution

###### Inspect and Change
<!-- core-payload-level:4 -->

- Check `scripts/` and package scripts for an existing check before adding a
  test.
- Build fixtures with `_fixtures.py`-style builders in a temporary directory;
  add `tests/fixtures/` only for input a builder cannot reproduce.
- Synthetic identity literals in test fixtures (temporary roots, in-memory
  data, schema fixtures) are format samples, not citations of the documents
  that once held those numbers.

###### Local Obligations
<!-- core-payload-level:4 -->

- Place a library test in the mirroring `tests/lib/<domain>/` module and an
  entrypoint test in `tests/validation/`.
- Register every new test module in its suite in `.github/workflow-contract.yml`.
  The full profile must reach each module exactly once,
  which `tests/lib/test_surface_ownership.py` enforces.
- A RED/GREEN test fails without the change it proves; confirm that before
  recording it.
- Opt-in integration tests skip unless `HYHOME_INTEGRATION=1`; report a skip
  as `NOT_RUN`, never as a live pass.

#### Boundaries

##### Authority

###### Stop and Escalate
<!-- core-payload-level:4 -->

Stop and report when this guide and its canonical owner disagree (the owner
wins and this guide is corrected), when an action needs an approval that
[approval boundaries](../docs/00.workspace/04.quality/0001-approval-boundaries.md)
has not granted, or when a required check fails.

###### Protected Actions
<!-- core-payload-level:4 -->

- Delete a test only when the behavior it checks is removed, and replace a
  removed fail-closed check.

##### Secrets and External Effects

This guide adds no secret or external-effect rule;
[approval boundaries](../docs/00.workspace/04.quality/0001-approval-boundaries.md) owns both.

#### Verification

##### Checks

- `python3 -m unittest tests.lib.test_surface_ownership`
- `python3 scripts/validation/run-ci-gate.py --profile changed --explain`
- `python3 scripts/validation/check-script-manifest.py`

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

- [Tests README](README.md)
- [Scripts agent guide](../scripts/AGENTS.md)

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
