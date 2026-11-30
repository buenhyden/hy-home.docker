---
title: 'Request Baseline Continuation'
version: 0.3.0
type: sdlc/spec
status: approved
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-11-30'
layer: specs
artifact_id: 'SPEC-0276'
parent_ids:
- 'REQ-0004'
- 'REQ-0005'
- 'REQ-0024'
- 'REQ-0026'
- 'REQ-0027'
- 'AD-0004'
- 'AD-0030'
created: '2026-11-30'
---

# Request Baseline Continuation

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the spec payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Goal

Continue the request-baseline and reconciliation record of [SPEC-0212](../0212-request-baseline-and-reconciliation/spec.md), which reached the Stage 03 limit of 128 Task records on 2026-11-30. New request-baseline, D-series follow-up and SPEC-0212 closeout work is recorded here; SPEC-0212 keeps its history and its open Tasks.

##### Consumers

The owner, later D-series and closeout prompts, and readers tracing a SPEC-0212 criterion to its current state.

#### Scope

##### In Scope

- The SPEC-0212 closeout of 2026-11-30 (TSK-0001): finished, superseded and re-observed Tasks.
- Later request-baseline work that would otherwise need a new SPEC-0212 Task, including the Codex request-brief binding defect found by the TSK-0106 probe on 2026-11-30 (TSK-0002), and the research submission retry that refused the 2026-11-29 DevOps report (TSK-0003).

##### Out of Scope

- Rewriting terminal SPEC-0212 records or earlier owner acceptances.
- Work owned by another package (SPEC-0271 to SPEC-0275).

#### Behavior Contract

##### Inputs and Outputs

- Input: the owner's decisions in chat and read-only observations.
- Output: SPEC-0212 Task states that match their criteria, with each change recorded in a Task of this package.

##### Failure Behavior

- A criterion whose evidence cannot support acceptance stays pending or keeps its Task open; no gate is relaxed.

#### Acceptance Criteria

##### Criteria

- **AC-0001**: Each SPEC-0212 Task the closeout touches has a state and criterion disposition that match its evidence and the owner's decision, with the reason recorded (C-01).
- **AC-0002**: Each new observation names its source, time and result (C-02).
- **AC-0003**: A session whose sandbox cannot write the private brief binding can bind its brief through the edit hook with the same validation, an invalid or non-regular draft is refused with its reason, and the same Codex probe that failed in TSK-0106 E16 passes the first-edit gate (C-03).
- **AC-0004**: After a `source_quality` refusal, the research submission prompt tells the agent to resubmit with the report_path of its first call, never the stored report path from the result, and the deploy tests hold that text (C-04).

##### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | Task states and criterion dispositions are valid and traceable | Document metadata, corpus lifecycle and link checks | Document structure | After each change | Automated |
| C-02 | New observations are real | Prometheus, systemd and journal readbacks named in each row | Read-only observation at the stated time | When an observation is recorded | Observation |
| C-03 | The sandbox bind route works | `request_brief` unit tests, hook routing suites, governance contract, and the TSK-0106 Codex probe | Unit fixtures and one native Codex run on this host | After the change | Automated and observation |
| C-04 | The retry instruction is unambiguous | `hermes-blog-ingestion` deploy tests | Prompt text; not a live Hermes run | After the change | Automated |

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
