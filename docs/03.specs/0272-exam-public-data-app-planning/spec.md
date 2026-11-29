---
title: 'Exam and Public Data App Planning'
version: 0.2.0
type: sdlc/spec
status: approved
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-11-29'
layer: specs
artifact_id: 'SPEC-0272'
parent_ids:
- 'AD-0031'
created: '2026-11-29'
---

# Exam and Public Data App Planning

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

Write the planning for a civil-service exam and public-data study app (prompt
D13 of the v10 task package) as research pack
[RES-0097](../../90.references/01.research/0097-exam-public-data-app-planning/README.md),
so a future Project-Template-derived product workspace can write its own
requirements and Spec from it. It follows the ownership split in
[AD-0031](../../02.architecture/01.descriptions/0031-home-development-host.md):
the product owns its requirements, code and adapters; this repository keeps
the planning record and the project registration contract.

##### Consumers

The repository owner, who accepts the scope and the open-decision owners;
the future product workspace; this repository's infrastructure owner for the
later project registration (RES-0097-m0004 item D13-W03).

#### Scope

##### In Scope

- One RES-0097 member per D13 work unit: scope and requirement trace, national
  and local official source register and data contract, daily learning flow
  and scenarios, architecture and follow-up work items, cross-check.
- The RES-0097 registration in the Registry and the research index, and this
  package in the Stage 03 index.

##### Out of Scope

- App code, bulk data download or collection, product repository creation,
  deployment, and any infrastructure resource, secret or route.
- A Stage 01 Requirement Package for the app; the product workspace owns it.
- The retired D14 language-app planning.
- This Spec grants no authority to create the product or to request resources.

#### Behavior Contract

##### Inputs and Outputs

- Input: the v10 D13 prompt and its preserved requirements, the official
  pages opened on 2026-11-29, AD-0031 and the registration contract.
- Output: RES-0097 with five members; every official fact is marked
  confirmed or not confirmed with its URL and checked date.
- Invariant: no figure, licence or API is stated as fact unless a page showed
  it; open items keep a named decision owner.

##### Failure Behavior

- An official page cannot be opened: the source is recorded as blocked or not
  confirmed; nothing is inferred from it.
- Rights or terms are unclear: the source stays a candidate or reference only;
  publication in the product waits for the owner's decision.
- A document check fails: the change is fixed before delivery; the failed run
  stays in the Task.

#### Acceptance Criteria

##### Criteria

- **AC-0001**: RES-0097 holds one member for each of D13-T01 to D13-T05, and each preserved D13 requirement traces to a source, an output, a work item and a check (C-01, C-02).
- **AC-0002**: The source register covers national and local sources separately, and each row records URL, identifier, checked date, rights, format and open items (C-01).
- **AC-0003**: The delivery changes only documents and the Registry (C-02).

##### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | Facts match the official pages on the checked date | The official pages listed in RES-0097-m0002 | Pages may change later; no file was downloaded | Before delivery | Observation |
| C-02 | Documents meet their profiles, links and language, and only documents changed | Metadata, link, language and lifecycle checks; the PR diff | Static structure, not content truth | After each document change | Automated |

Owner acceptance of the scope is recorded in the Task.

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
