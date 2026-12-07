---
title: "Attester Queue Fairness and Producer Authentication Task"
version: "0.1.0"
type: "sdlc/task"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-08"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0052"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-08"
---

# Attester Queue Fairness and Producer Authentication Task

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

Own AC-0056 and W55 in the [Spec](../spec.md) and [Plan](../plan.md): hy-home.docker's share of two joint items agreed between Hermes (B), blog-data and hy-home.docker (A). It sits next to the Hermes move in [TSK-0036](tsk-0036-hermes-windows-move.md) and does not change its record.

##### Inputs and Authority

On 2026-12-08 (about 02:0x KST) the owner gave the joint agreement in this chat. The A reply file `_workspace/repo-support/analysis/hermes-windows-20261207/REPLY_FROM_HY_HOME_DOCKER.md` §1-2 holds the same text; it is an ignored workspace file and is context only. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Queue fairness: cause and agreed split

- **Cause:** the Gateway pages `GET /v1/attestation-queue` by the implicit SQLite `rowid` (`store.mjs:337` in the running image `hy-home/blog-ingestion:bcefdc0c0bc4fced9c47d0624d6ca815ddbcaf48`, blog-data code). The A Attester ends a run with `queue_page_limit` once it passes `MAX_QUEUE_PAGES = 10` (`infra/07-workflow/n8n/workloads/hermes-blog-ingestion/publisher/attester.py`, about lines 27 and 81–116). Items behind the tenth page are never reached while older unsignable items stay in front.
- **Exposure on 2026-12-08:** one report has no attestation, so the limit cannot be reached today. The risk is latent; nothing has failed.
- **blog-data:** defines an explicit stable sequence, excludes finished and quarantined items from the queue view while keeping their ledger, and defines a retry-eligible time.
- **hy-home.docker:** implements a persistent Attester cursor that resumes across runs. An implicit `rowid` alone is never the durable cursor.
- **Joint test:** data that really exceeds 10 pages. No late item and no item that later becomes retry-eligible is missed. After a restart, a VACUUM and restoring an older database there is no duplicate processing and no miss. New processing is held while a restore is in progress.
- **Dependency:** A implements only after the blog-data contract exists.

###### Producer authentication: agreed split

- **blog-data:** defines the credentials and scopes of direct Hermes and of the Publisher.
- **hy-home.docker:** maps the authenticated producer per route: the n8n webhook today, a Publisher route later.
- A producer label in the request body and the Attester signature are not producer authentication.
- **Check:** offline, one producer's credential cannot use another producer's route. This check is a precondition of any Publisher activation.
- **Today:** the only producer path is Hermes → n8n webhook → Gateway; the Publisher was never installed on A.

###### Observation limits

Production quarantine 409 responses and Publisher success responses are unobserved. No request is sent to create them.

###### Lifecycle Events

This Task is created at draft; its first transition is recorded when the blog-data contract arrives and A starts W55 work unit (2).

##### Blockers and Decisions

- **Blocker:** work unit (2) waits for the blog-data queue contract (sequence, exclusion, retry-eligible time).
- **Decision (joint, 2026-12-08):** the split above; Publisher activation is gated on the offline cross-credential check.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0056 | W55 | observation | HOME, 2026-12-08, Gateway image `bcefdc0c`, A Attester release `e8fe700ae` | read-only SQLite in `blog-ingestion`; source read | count reports without an attestation; read the queue query and the Attester page loop | 0 | PASS | 1 report without an attestation; the queue is ordered by `rowid` (`store.mjs:337`); the Attester stops at `MAX_QUEUE_PAGES = 10` with `queue_page_limit` | true | - |
| E02 | AC-0056 | W55 | automated | Attester cursor and resume | unittest | tests with more than 10 pages, restart, VACUUM, restore hold | - | NOT_RUN | waits for the blog-data contract | true | - |
| E03 | AC-0056 | W55 | automated | route→producer mapping | offline fixture | one producer's credential refused on another route | - | NOT_RUN | waits for the blog-data producer scopes; precondition of Publisher activation | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0056 | accept | pending | E01 | - | - | @buenhyden | - |

##### Remaining Conditions

- Work unit (1): wait for the blog-data contract (queue sequence, exclusion, retry-eligible time; producer credentials and scopes).
- Work unit (2): Attester cursor and resume with the joint test (E02).
- Work unit (3): route→producer mapping and the offline cross-credential refusal test (E03), before any Publisher activation.

#### Handoff

##### Promotion Receipt

The joint agreement, the cause locations and the current exposure.

##### Next Owner

@buenhyden; blog-data for the queue and producer contract.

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
