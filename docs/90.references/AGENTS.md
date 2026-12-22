---
title: "References Agent Guide"
version: "1.0.1"
type: "common/agent-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: References Agent Guide
  layer: agent
updated: "2026-12-22"
---

# References Agent Guide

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

Stage 90 holds non-normative evidence: research, audit and data packages that
help other stages judge facts but never decide them. This guide routes an
agent that records evidence here. The human guide is [README.md](README.md).

`01.research/`, `02.audits/` and `03.data/` packages (`RES-####`, `AUD-####`,
`DATA-####`) with their members and category READMEs.

###### Non-goals
<!-- core-payload-level:4 -->

A current rule, decision or procedure never lives here.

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
  [stage authoring matrix](../00.workspace/01.project/0002-stage-authoring-matrix.md).
- Role: [`doc-writer`](../../.agents/roles/doc-writer.md).
- Skills: [`knowledge-map-agent`](../../.agents/skills/knowledge-map-agent/SKILL.md),
  [`workspace-audit-revalidation`](../../.agents/skills/workspace-audit-revalidation/SKILL.md).
- Knowledge routes: [repository map](../../.agents/knowledge/repository-map.md).
- Provider loading: [Claude adapter](../../.claude/provider.md),
  [Codex adapter](../../.codex/provider.md),
  [Antigravity adapter](../../.agents/providers/antigravity/provider.md).

##### Execution

###### Inspect and Change
<!-- core-payload-level:4 -->

- Create a package from its pack template
  ([research](../99.templates/02.templates/90.references/research-pack.template.md),
  [audit](../99.templates/02.templates/90.references/audit-pack.template.md),
  [data](../99.templates/02.templates/90.references/data-pack.template.md)) and each
  member, `m####-<slug>.md`, from the matching member template.
- Record provenance and observation dates (`observed_at`, `reviewed_at`). A
  dated snapshot keeps its original values; record a new observation instead
  of rewriting one.
- Move a finding that should bind current behavior to its owner in Stage 01,
  02, 03 or 05; do not cite Stage 90 as authority.

###### Local Obligations
<!-- core-payload-level:4 -->

- Retired package numbers go into the Registry `reserved_history`.
- Package READMEs are Korean; member documents are English.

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

This guide adds no secret or external-effect rule;
[approval boundaries](../00.workspace/04.quality/0001-approval-boundaries.md) owns both.

#### Verification

##### Checks

- `python3 scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main`
- `python3 scripts/validation/check-document-links.py --mode alignment`
- `python3 scripts/validation/check-document-links.py --mode language`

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

- [References README](README.md)
- [Research pack template](../99.templates/02.templates/90.references/research-pack.template.md)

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
