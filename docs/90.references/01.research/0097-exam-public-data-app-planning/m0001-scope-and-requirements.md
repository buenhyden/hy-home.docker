---
title: "Exam App Scope and Requirements"
version: 0.1.0
type: reference/research
status: draft
owner: '@buenhyden'
document_scope:
  subject: Exam App Scope and Requirements
  layer: reference
updated: '2026-11-29'
layer: references
artifact_id: RES-0097-m0001
parent_ids:
- RES-0097
created: '2026-11-29'
---

# Exam App Scope and Requirements

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the research payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Question and Scope

##### Question

D13-T01: what is the planning scope of the civil-service exam and public-data
study app, who are its users, which exams, grades, series and subjects does
it cover, which facts are confirmed, assumed or open, and which owner,
output and acceptance criterion does each preserved requirement map to?

##### Scope

Read on 2026-11-29: the v10 package prompt `D13_exam_public_data_planning.md`,
its `REQUIREMENT_CROSSWALK.csv` rows EXT-01, EXT-02, `H-제약-10` to `H-제약-13`,
`H-제약-22`, ISSUE-16 and UR-27, `EXECUTION_CONTRACT.md`, `OWNERSHIP.md`,
`DOCS_LIFECYCLE.md` and `EXTERNAL_RESEARCH.md` D13-R01 to D13-R06; this
workspace's Stage 01 to 03 documents (no prior D13 plan exists; TSK-0115
recorded D13 as held); AD-0031 and the project-registration contract; and
the `buenhyden/Project-Template` repository metadata through `gh`. Out of
scope: app code, bulk data collection, product workspace creation and
deployment (EXT-01). The retired D14 language-app planning is not part of
this package.

#### Sources

##### Primary Sources

- v10 package prompt and crosswalk rows named above (2026-11-29).
- [AD-0031 Home Development Host](../../../02.architecture/01.descriptions/0031-home-development-host.md):
  external Project-Template-derived workspaces own business API/UI,
  migrations, adapters, workflows, fixtures, E2E and application Compose;
  this repository owns engines, ingress, identity, observability, backup and
  resource registration.
- [Project registration contract](../../../../infra/09-platform-ops/project-registration/README.md).
- `gh repo view buenhyden/Project-Template`: private, template repository,
  default branch `main`, no licence detected; `main` head
  `ee4f409cc03118627ded88b69ba304ef8b5f0aef` (2026-10-14); the local
  clone tracks branch `dev` at `3ead6468`; its README describes a language-
  and framework-neutral AI-native governance template.
- Official sources in [RES-0097-m0002](m0002-official-source-register.md).
- Share page `https://chatgpt.com/share/6ac75226-1858-83e8-a8bf-9d56928512b7`
  (D13-R06): not accessible; the package records `DisabledError` and this run
  did not retry it.

##### Versions and Dates

| Source ID | Source | Version | Checked At | Finding | Application | Limits |
| --- | --- | --- | --- | --- | --- | --- |
| RES-0097-m0001-S1 | v10 D13 prompt and crosswalk | v10, 2026-11-29 | 2026-11-29 | D13 is a planning task with five work units; app code, collection and deployment are out | Scope and requirement table | The prompt is a planning input, not a product owner decision |
| RES-0097-m0001-S2 | AD-0031 and project-registration README | `main` d83df8fe0 | 2026-11-29 | The product owns app code and adapters; infrastructure owns engines and registration | Ownership split and handoff | Registration passing grants no resource |
| RES-0097-m0001-S3 | Project-Template via `gh` | `main` ee4f409c; `dev` 3ead6468 | 2026-11-29 | Private template, default `main`, no licence | The future product workspace starts from it (EXT-01) | Template structure beyond the top level not reviewed |
| RES-0097-m0001-S4 | mpm.go.kr releases (m0002 S7) | 2023-11-20 to 2026-11-05 | 2026-11-29 | `9급` and `7급` subject rules and their dated changes | Exam taxonomy | 2026 `공고문` body not read |
| RES-0097-m0001-S5 | D13-R06 share page | none | 2026-11-29 | Not accessible (`DisabledError`, package record) | Lineage kept; no condition inferred | Its content is unknown |

#### Analysis

##### Findings

###### Product scope

- Users: one self-studying candidate for a Korean national or local
  civil-service open competitive exam, and an operator who reviews and
  publishes source data. No organisation or instructor role in the MVP.
- Exams in the MVP: `9급` national and local open competitive written exams
  whose papers `인사혁신처` publishes in SRC-01. `7급` (PSAT `기본` from 2027) and
  `5급` are later scope.
- `9급` subjects: `국어`, `영어` and `한국사` as common subjects plus two
  series-specific subjects. `한국사` is replaced by `한국사능력검정` grade 3 or
  higher from 2027; from 2027 each subject has 25 questions (100 in total);
  `국어` and `영어` changed to a job-skills style from 2025. The app stores these
  as dated exam rules.
- Series (`직렬`) and the subject list per series come from the yearly `공고`;
  the MVP starts with the series an owner selects (OPEN-07).
- Product location: a future Project-Template-derived workspace (EXT-01,
  ISSUE-16). This repository keeps the planning record and the
  infrastructure registration contract only.

###### Terms

| Term | Meaning here |
| --- | --- |
| `정답가안` / provisional answer | First published answer key, before appeals |
| `최종정답` / final answer | Answer key after appeals |
| Corrected answer | A later official change to a final answer |
| `책형` / booklet | Question-order variant of one paper |
| Duplicate group | Same item in more than one booklet or exam (SRC-01 `중복그룹`) |
| `data_version` | Identifier of one published, checked release of source data |
| Official item | A question from an official source with a final or corrected answer |
| Generated item | A question or explanation produced by a model; never official |

###### Confirmed, assumed and open

| ID | Statement | Status | Basis or decision owner |
| --- | --- | --- | --- |
| FACT-01 | `인사혁신처` publishes structured past papers 2005 to 2026 as file data | Confirmed (page) | m0002 S1, S2 |
| FACT-02 | Provisional and final answers are separate official posts, also for local `7급` | Confirmed (page) | m0002 S3 |
| FACT-03 | No official API for past papers or schedules was found | Not confirmed; none found | m0002 |
| FACT-04 | Local statistics are `공공누리 제4유형` | Confirmed (page) | m0002 S5 |
| ASM-01 | `인사혁신처` sets local `9급` papers by delegation | Assumption from secondary sources | Product owner to confirm |
| ASM-02 | The MVP is a web app usable on mobile | Assumption | Product owner |
| OPEN-01 | Rights to reuse SRC-01 commercially and in derived form | Open | Owner asks `인사혁신처 데이터정보담당관` |
| OPEN-02 | Rights in third-party passages and images in past papers | Open | Product owner with legal review |
| OPEN-03 | Reuse terms of local issuers' posts (KLID, Seoul, cities) | Open | Product owner |
| OPEN-04 | Review interval ladder, daily load and catch-up caps | Open | Product owner |
| OPEN-05 | KWCAG 2.2 conformance target alongside WCAG 2.2 AA | Open | Product owner |
| OPEN-06 | open.law.go.kr key, terms, cost and call budget | Open | Product owner applies for the key |
| OPEN-07 | Which series are in the MVP | Open | Product owner |
| OPEN-08 | Free or paid product (decides whether SRC-04 can be shown at all) | Open | Product owner |
| OPEN-09 | Project-Template licence for the derived workspace | Open | Template owner |
| OPEN-10 | Conditions in the unavailable share page (D13-R06) | Open; not inferred | Requester supplies the content |

###### Requirement trace

| Requirement | Planning output | Owner | Acceptance criterion |
| --- | --- | --- | --- |
| EXT-01 separate planning; Project-Template checked; no app, collection or deployment | This pack; m0004 item D13-W01 | D13 now, product workspace later | Template metadata recorded; no repository, code or resource created |
| EXT-02 official exam, law, past-paper and public-data research | m0002 | D13 | Every candidate has URL, identifier, checked date, rights, format and open items |
| EXT-02 daily flow from diagnosis to recovery | m0003 F1 to F9 | D13 | Every step has a screen, events and a success rule |
| EXT-02 answer source, correction, rights, privacy, generated-content quality | m0002 rules, m0003 privacy | D13 | Rules state answer states, regrading, labels and minimum data |
| EXT-02 MVP, cost and acceptance tests | m0003 S1 to S10, m0004 budget and work table | D13 | Each follow-up item has normal, reject and restore checks |
| `H-제약-10` exam app excluded from infrastructure implementation | Scope above | D13 | No infrastructure change in this delivery |
| `H-제약-11/12` separate daily-learning planning | m0003 | D13 | The flow is one user's day |
| `H-제약-13` language app | Not here | Retired (D14) | Not planned |
| `H-제약-22`, D13-R06 share page | OPEN-10 | Requester | Limit recorded, nothing inferred |
| UR-27 five planning tasks active | Members m0001 to m0005 | D13 | One member per task |

##### Alternatives

- A Stage 01 Requirement Package in this repository: not chosen. AD-0031
  gives product requirements and code to the external workspace; Stage 01
  here holds this repository's requirements. The future product workspace
  adopts this pack as the input to its own Requirement Package (D13-W02).
- Creating the product repository now from Project-Template: not done;
  EXT-01 excludes it from this planning stage.

#### Application and Limits

##### Design Implications

- The product workspace writes its Requirement Package from the scope,
  terms and trace above and closes OPEN-01 to OPEN-10 before publishing
  official data to users.
- The work plan in [RES-0097-m0004](m0004-architecture-and-work-plan.md)
  carries each requirement into follow-up items.

##### Unverified Conditions

- No product owner has accepted this scope; the pack is a planning input.
- The 2026 and 2027 `공고` bodies and the per-series subject lists were not read.
- The share page content (D13-R06) is unknown.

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
