---
title: 'LLM Wiki Consumption Contract'
version: 0.3.0
type: sdlc/spec
status: draft
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-11-30'
layer: specs
artifact_id: 'SPEC-0274'
parent_ids:
- 'AD-0031'
created: '2026-11-30'
---

# LLM Wiki Consumption Contract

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

Fix what an independent LLM Wiki consumes from this workspace, as prompt WIKI-01 of the v10 task package asks: accept the completed Wiki preparation assets at their own scope, record the four Git sources with their rights and immutable revisions, name the shared resources, consumers, data owners and open values with one owner each, and hand the product, Vault and template work to their owners. Under [AD-0031](../../02.architecture/01.descriptions/0031-home-development-host.md) the Wiki application is an external workspace; this workspace stays its service provider.

##### Consumers

The repository owner; the future Wiki workspace; blog-data and Project-Template owners; the WIKI-02 to WIKI-07 work; `scripts/validation/check-wiki-consumer.py`.

#### Scope

##### In Scope

- The consumer contract `infra/09-platform-ops/project-registration/wiki-consumer/` (schema, contract and README), its checker and test.
- The requirement crosswalk, the design decision, the source rights and completeness record, the handoffs and the WIKI backlog in TSK-0001.
- The SPEC-0212 clause that limited Wiki work to preparation, revised to point to this package while its historical acceptance keeps its scope.
- WIKI-02: the dev-pg project manifest, the Qdrant collection spec and its idempotent provisioner, isolated tests of both, the object, cache and model dispositions and the resource budget (TSK-0002).

##### Out of Scope

- Creating the Wiki repository, its API, workers, Compose or migrations; the Wiki workspace owns them.
- Creating the Wiki database, roles or collection on the live services; the owner held it on 2026-11-30, so WIKI-02 stops at the tested definitions.
- Issuing credentials or schedules; WIKI-03 to WIKI-05 own them.
- Changing blog-data, Project-Template or hy-home.k8s, or deploying the Wiki on Kubernetes.
- Changing the preparation schemas, helpers or fixtures of SPEC-0204 TSK-0008, or restoring the retired local Wiki generator.
- The retired v9 D14 language application.

#### Behavior Contract

##### Inputs and Outputs

- Input: tracked source, the interface ledger, and a read of the four source repositories through the GitHub API on 2026-11-30.
- Output: a contract whose every value is `CONFIRMED` with a value, or `PLANNED_OUTPUT` or `BLOCKED` with `null` and an owner, and a checker that exits 0 only when it holds.
- Invariant: no planned value is presented as an existing resource; no access widens beyond its resource kind; `vault-notes` stays with blog-data.

##### Failure Behavior

- A missing or unknown owner, a widened scope, a service or consumer absent from the ledger, a reused schema whose `$id` differs, a source on another ref, a filled planned value, collection allowed without a rights grant or on a truncated tree, or a handoff state that contradicts its blockers: the checker exits 1 and names each violation.
- A value that needs the owner or the Wiki workspace: the slot stays `BLOCKED` or `PLANNED_OUTPUT`, and only the step that needs it waits.

#### Acceptance Criteria

##### Criteria

- **AC-0001**: Every requirement source (the shared Wiki basis SH-01 to SH-35, SPEC-0204 TSK-0008, SPEC-0212 TSK-0127 and TSK-0129, RES-0002-m0009 and the active Spec clauses) is mapped with its owner and a related, unrelated or conflicting verdict, and the preparation PASS is not promoted to product success (C-02).
- **AC-0002**: The design decision records the skill used, the alternatives, the chosen contract shape and the owner decisions on rights and the repository (C-02).
- **AC-0003**: The consumer contract passes its checker, and each named defect (missing owner, widened scope, absent resource, version mismatch, planned value presented as existing) fails it (C-01).
- **AC-0004**: Each of the four Git sources carries its ref, immutable revision, rights basis, include and exclude paths and tree completeness, and every handoff names producer, consumer, inputs, direct and integrated acceptance, state and recovery without a circular wait (C-01, C-04).
- **AC-0005**: The SPEC-0212 preparation-only clause points to this package, the historical acceptance keeps its scope, and the WIKI-02 to WIKI-07 and NET backlog has one owner per item and no old D14 item (C-02, C-03).
- **AC-0006**: The data, vector, object, cache and model engines are inventoried with version, consumers, backup scope and a reuse, verify, required or not-applied disposition, and a resource budget is recorded without a new graph or search store (C-02, C-05).
- **AC-0007**: The dev-pg project manifest validates, and an isolated run shows that a rerun keeps data, RLS filters the runtime role, cross-project connections, runtime DDL and reader writes are refused, no Wiki role has BYPASSRLS or another elevated attribute, a reader-role logical backup fails instead of dropping RLS rows, and an administrator dump restores every row (C-06).
- **AC-0008**: The Qdrant collection spec matches the embedding contract, and an isolated run shows idempotent provisioning, refusal of a dimension or alias conflict, collector rw and reader r separation, refusal of collection management by either token, of a wrong-dimension vector and of an expired token; a new generation is created beside the served one, the alias moves in one request only from the expected generation to a newer existing one with the same vector parameters, and a rollback needs an explicit flag (C-06).
- **AC-0009**: Object and cache resources record why they are not applied and what would apply them (C-02).
- **AC-0010**: On server B the embedding call succeeds with the recorded model, digest and dimension, with the recorded placement, throughput, concurrency and timeouts, and a missing model, an over-limit input, a client timeout and an unreachable server B end with bounded errors (C-05).
- **AC-0011**: The contract records the confirmed project ID and repository name, the open visibility and the held creation with their owners, and the isolated containers are removed (C-01, C-03).

##### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | The contract holds and each defect is refused | `check-wiki-consumer.py`, `test_wiki_consumer_contract` | Static contract and ledger; not a resource or a search | After each contract change | Automated |
| C-02 | The crosswalk, decision and backlog match the sources | Review of the package references and repository documents | Reviewer reading | Before delivery | Observation |
| C-03 | Documents meet their profiles and links | Metadata, link and lifecycle checks | Static structure | After document changes | Automated |
| C-04 | Source refs, revisions, rights and trees are as recorded | GitHub API reads of branches, trees, `.gitmodules` and LICENSE | Read on 2026-11-30; later commits move the refs | When a source revision is recorded | Observation |
| C-05 | Engines and the server B model are as recorded | Read-only reads on server A and calls to server B Ollama | One host view at one time; no write to a live service | Before delivery | Observation |
| C-06 | The definitions behave as designed in isolation | `HYHOME_INTEGRATION=1` run of `test_wiki_shared_resources` on throwaway containers from the running images | Synthetic data and dummy keys; not the live services | After each definition change | Automated |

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
