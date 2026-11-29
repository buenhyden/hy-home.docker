---
title: 'Server B Model Inventory Task'
version: 0.2.0
type: sdlc/task
status: completed
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
document_lifecycle: draft
updated: '2026-11-29'
layer: specs
artifact_id: 'SPEC-0271-TSK-0002'
parent_ids:
- 'SPEC-0271-PLAN-0001'
created: '2026-11-29'
---

# Server B Model Inventory Task

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the task payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Scope

##### Objective and Parent

Own AC-0006/W8 in the [Spec](../spec.md) and [Plan](../plan.md): the Stage 05
Ollama documents list every model server B holds.

##### Inputs and Authority

On 2026-11-29 the user asked in this chat to add server B's additional models
to RUN-0056 and GDE-0056, after OpenClaw on server B was seen calling
`mimo-v2.6:9b`. Work ran in the primary checkout from `main` `5aa33dc89`; brief
`ollama-model-inventory` bound the changed files. Direct user authorization is
authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Change |
| --- | --- |
| RUN-0056 step 3 | Table of the four additional models (size, family, parameters, quantization), the two alias tags that share a digest, the VRAM caution and who adds or removes models |
| GDE-0056 | Names the additional models next to the service models and points to RUN-0056 |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0271-TSK-0002 | draft | ready | #inputs-and-authority |
| SPEC-0271-TSK-0002 | ready | in-progress | #work-performed |
| SPEC-0271-TSK-0002 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

None. The four service models and their callers are unchanged.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0006 | W8 | observation | Server B Ollama, 2026-11-29 16:2x KST | curl | `curl -s http://192.168.0.22:11434/api/tags` | 0 | PASS | 10 tags, 8 digests: the 4 service models, `gemma4:e4b`, `mimo-v2.6:9b`, `tev1:4b-q4_K_M`, `huihui_ai/qwen3.5-abliterated:4B-q4_K`; `bonsai-2:9b` and `embeddinggemma-2:740m` share their service model's digest | true | - |
| E02 | AC-0006 | W8 | automated | Branch | Python 3 | `check-operations-catalog.py`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment` | 0 | PASS | See the PR | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0006 in chat on 2026-11-29 after PR #1335 merged.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0006 | accept | accepted | E01,E02 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None.

#### Handoff

##### Promotion Receipt

RUN-0056 step 3 and GDE-0056 hold the inventory.

##### Next Owner

None; AC-0006 is accepted. The owner updates the RUN-0056 table when server B's models change.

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
