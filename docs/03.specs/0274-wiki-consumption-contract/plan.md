---
title: 'LLM Wiki Consumption Contract Plan'
version: 0.15.0
type: sdlc/plan
status: approved
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-12-01'
layer: specs
artifact_id: 'SPEC-0274-PLAN-0001'
parent_ids:
- 'SPEC-0274'
created: '2026-11-30'
---

# LLM Wiki Consumption Contract Plan

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the plan payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Outcome

Delivers [SPEC-0274](spec.md): the Wiki consumer contract, its checker and test, the crosswalk, decision, handoffs and backlog, and the SPEC-0212 clause revision.

##### Constraints

- Fact: on 2026-11-30 no Wiki repository exists under the `buenhyden` account; the only repository generated from Project-Template is `video-analysis`.
- Fact: the four sources have no LICENSE file; blog-data and Project-Template are private; every recursive tree reads `truncated=false`; blog-data's own structure stays in the private config.
- Decision: the owner allowed all four sources as Wiki sources with third-party material excluded, left the repository name and visibility open, and chose a new contract with its own checker (2026-11-30, in chat).
- Superseded (observed 2026-11-30, later the same day; recorded 2026-12-01 by TSK-0014): the owner then chose the name and private visibility, and `buenhyden/hy-home.llm-wiki` was generated from Project-Template `main` (TSK-0007 Repository row). The first fact and the open name and visibility above are the observation that preceded it; the remaining blocker is the Wiki application, not the repository.
- Authority: the user's 2026-11-30 request to run WIKI-01 through merge.

#### Dependencies

##### Prerequisites

The interface ledger of SPEC-0273 for service and client identifiers; the preparation schemas of SPEC-0204 TSK-0008 for the reused `$id` values.

##### Shared Resources

`.github/workflow-contract.yml`, `scripts/manifest.yaml`, `docs/99.templates/registry.json` and the SPEC-0212 Spec; no other change touches them in this delivery.

#### Work Breakdown

##### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Requirement crosswalk and acceptance of the completed assets (WIKI-01-T01) | None | TSK-0001 | TSK-0001 | AC-0001 | C-02 |
| W2 | Design alternatives and decision (WIKI-01-T02) | W1 | TSK-0001 | TSK-0001 | AC-0002 | C-02 |
| W3 | Consumer contract, schema, checker and test (WIKI-01-T03) | W2 | TSK-0001 | `infra/09-platform-ops/project-registration/wiki-consumer/`, `scripts/validation/check-wiki-consumer.py`, `tests/validation/test_wiki_consumer_contract.py`, manifest, workflow contract | AC-0003 | C-01 |
| W4 | Sources, completeness and handoffs (WIKI-01-T04) | W3 | TSK-0001 | Contract `sources`, `collection_completeness` and `handoffs` | AC-0004 | C-01, C-04 |
| W5 | Related documents and backlog (WIKI-01-T05) | W4 | TSK-0001 | SPEC-0212 Spec, contract `backlog`, registration README, Stage 03 index, Registry | AC-0005 | C-02, C-03 |
| W6 | Engine and consumer inventory and budget (WIKI-02-T01) | W5 | TSK-0002 | TSK-0002 | AC-0006 | C-02, C-05 |
| W7 | dev-pg project manifest and isolated test (WIKI-02-T02) | W6 | TSK-0002 | `infra/04-data/dev-db/pg/provision/hy-home-llm-wiki.json`, dev-pg README, `tests/validation/test_wiki_shared_resources.py` | AC-0007 | C-06 |
| W8 | Qdrant collection spec, provisioner and isolated test (WIKI-02-T03) | W6 | TSK-0002 | `infra/04-data/qdrant/provision/`, Qdrant README, the same test | AC-0008 | C-06 |
| W9 | Object and cache dispositions (WIKI-02-T04) | W6 | TSK-0002 | Contract `resources` | AC-0009 | C-02 |
| W10 | Server B model contract (WIKI-02-T05) | W6 | TSK-0002 | Contract `wiki-embedding`, Qdrant spec `embedding` | AC-0010 | C-05 |
| W11 | Contract update, handoff and cleanup (WIKI-02-T06) | W7, W8, W9, W10 | TSK-0002 | Contract, schema, checker and its test, workflow contract | AC-0011 | C-01, C-03 |
| W12 | Engine roles and single ownership (WIKI-03-T01) | W11 | TSK-0003 | `infra/07-workflow/n8n/workloads/wiki-dispatch/binding.json`, contract `wiki-jobs` | AC-0012 | C-02, C-07 |
| W13 | Inactive definition, registration mapping and validator (WIKI-03-T02) | W12 | TSK-0003 | `wiki-dispatch/workflow.json`, `scripts/validation/check-wiki-dispatch.py`, manifest | AC-0013 | C-07 |
| W14 | Decision policy (WIKI-03-T03) | W12 | TSK-0003 | `wiki-dispatch/dispatch_policy.py` | AC-0014 | C-07 |
| W15 | Node, credential and runner boundaries (WIKI-03-T04) | W13 | TSK-0003 | Validator rules, wiki-dispatch README | AC-0015 | C-05, C-07 |
| W16 | Isolated import, records and delivery (WIKI-03-T05) | W13, W14, W15 | TSK-0003 | `tests/validation/test_wiki_dispatch.py`, workflow contract and its pinned test | AC-0016 | C-08 |
| W17 | Principal, route and action contract (WIKI-04-T01) | W16 | TSK-0004 | `infra/09-platform-ops/project-registration/wiki-consumer/access-policy.json`, `scripts/validation/check-wiki-access.py`, manifest | AC-0017 | C-09 |
| W18 | OpenBao policies, issue, rotation and revocation (WIKI-04-T02) | W17 | TSK-0004 | `infra/03-security/openbao/config/policies/wiki-api.hcl`, `wiki-worker.hcl`, OpenBao README | AC-0018 | C-09, C-10 |
| W19 | Qdrant and PostgreSQL grant rules (WIKI-04-T03) | W17 | TSK-0004 | Access contract `token_rules` and `stores` | AC-0019 | C-06, C-09 |
| W20 | Retrieval response states (WIKI-04-T04) | W17 | TSK-0004 | `retrieval-response.schema.json`, `fixtures/retrieval-cases.json` | AC-0020 | C-09 |
| W21 | Client handoff and delivery (WIKI-04-T05) | W18, W19, W20 | TSK-0004 | Access contract `handoffs`, `tests/validation/test_wiki_access.py`, workflow contract and its pinned test | AC-0021 | C-02 |
| W22 | Telemetry contract and budget inputs (WIKI-05-T01) | W21 | TSK-0005 | `infra/09-platform-ops/project-registration/wiki-consumer/operations-contract.json` | AC-0022 | C-11 |
| W23 | Alert rules and responses (WIKI-05-T02) | W22 | TSK-0005 | `infra/06-observability/prometheus/config/alert_rules/alert_rules.local.wiki.yml`, `tests/validation/fixtures/wiki-alerts.test.yml`, RUN-0112, Prometheus and wiki-consumer READMEs, Registry | AC-0023 | C-12 |
| W24 | Backup and deletion contract (WIKI-05-T03) | W22 | TSK-0005 | Operations contract `backup`, `deletion`, `restore_order` | AC-0024 | C-11 |
| W25 | Independent restore drill (WIKI-05-T04) | W24 | TSK-0005 | `tests/validation/test_wiki_operations.py` | AC-0025 | C-13 |
| W26 | Load, reload and delivery (WIKI-05-T05) | W23, W25 | TSK-0005 | Workflow contract and its pinned test; Prometheus reload after merge | AC-0026 | C-05, C-12 |
| W27 | Relevance inventory (WIKI-06-T01) | W26 | TSK-0006 | TSK-0006 | AC-0027 | C-02 |
| W28 | Status reconciliation (WIKI-06-T02) | W27 | TSK-0006 | SPEC-0212 Plan, SPEC-0212 TSK-0122, TSK-0123 and TSK-0125 | AC-0028 | C-03 |
| W29 | Agent and hook boundary (WIKI-06-T03) | W27 | TSK-0006 | `.agents/skills/knowledge-map-agent/SKILL.md` | AC-0029 | C-14 |
| W30 | References, D14 disposition and delivery (WIKI-06-T04) | W28, W29 | TSK-0006 | Stage 03 index | AC-0030 | C-02, C-03 |
| W31 | Version binding and test selection (WIKI-07-T01) | W30 | TSK-0007 | TSK-0007 | AC-0031 | C-15 |
| W32 | Representative knowledge, source and permission flows (WIKI-07-T02) | W31 | TSK-0007 | None in this workspace | AC-0032 | C-16 |
| W33 | Hermes A and OpenClaw B use (WIKI-07-T03) | W31 | TSK-0007 | None in this workspace; NET-W03 owns the client files | AC-0033 | C-16 |
| W34 | Failure, independent restore and regression (WIKI-07-T04) | W31 | TSK-0007 | None in this workspace | AC-0034 | C-16 |
| W35 | Documents, Git and cleanup (WIKI-07-T05) | W32, W33, W34 | TSK-0007 | SPEC-0274, Stage 03 index | AC-0035 | C-03 |
| W36 | Accepted feature review (v6.1 P12-I01) | W30 | TSK-0008 | TSK-0008; SPEC-0212 TSK-0082 evidence | AC-0036 | C-02, C-15 |
| W37 | Legacy and deprecated disposition (v6.1 P12-L01) | W30 | TSK-0009 | TSK-0009; `infra/07-workflow/n8n/docker-compose.yml`, the n8n ingress E2E script, the n8n Guide | AC-0037 | C-02, C-15 |
| W38 | Docker readiness, live service and Hermes consumer survey (v6.1 P12-T01) | W30 | TSK-0010 | TSK-0010; the wiki-preparation readiness README; `interface-policy.json` host identity and its checker and test | AC-0038 | C-02, C-15 |
| W39 | Wiki resource, model and store consumer contract (v6.1 P12-T02) | W30 | TSK-0011 | TSK-0011; `check-wiki-consumer.py`, the consumer contract and schema, the Qdrant `collection.py` and spec, their tests, the Qdrant and consumer READMEs, RUN-0112 | AC-0039 | C-02, C-15 |
| W40 | Wiki dispatch, engine and runner consumption (v6.1 P12-T03) | W30 | TSK-0012 | TSK-0012; the wiki-dispatch policy, workflow, binding and README; `check-wiki-dispatch.py` and its test | AC-0040 | C-02, C-15 |
| W41 | Wiki secret, backup, restore and readiness evidence (v6.1 P12-T04) | W30 | TSK-0013 | TSK-0013; `check-wiki-access.py`, the retrieval fixture, `operations-contract.json`, the consumer README, RUN-0112 and the access and operations tests | AC-0041 | C-02, C-15 |
| W42 | Docker documents, QA, CI and handoff currency (v6.1 P12-T05) | W36, W37, W38, W39, W40, W41 | TSK-0014 | TSK-0014; this Plan's Constraints; the TSK-0007 Product row | AC-0042 | C-03 |

##### Dependency Edges

W1 to W5 in order; W6 after W5; W7 to W10 after W6 in any order; W11 after them; W12 to W16 for WIKI-03 after W11; W17 to W21 for WIKI-04 after W16; W22 to W26 for WIKI-05 after W21; W27 to W30 for WIKI-06 after W26; W31 to W35 for WIKI-07 after W30. W36 to W41 after W30; W42 after W36 to W41, independent of W31 to W35. Rollback is reverting the delivery commit; no live resource is created.

#### Verification Plan

##### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | The contract holds and each defect is refused | `check-wiki-consumer.py`, `test_wiki_consumer_contract` | Static contract and ledger; not a resource or a search | After each contract change | Automated |
| C-02 | The crosswalk, decision and backlog match the sources | Review of the package references and repository documents | Reviewer reading | Before delivery | Observation |
| C-03 | Documents meet their profiles and links | Metadata, link and lifecycle checks | Static structure | After document changes | Automated |
| C-04 | Source refs, revisions, rights and trees are as recorded | GitHub API reads of branches, trees, `.gitmodules` and LICENSE | Read on 2026-11-30; later commits move the refs | When a source revision is recorded | Observation |
| C-05 | Engines and the server B model are as recorded | Read-only reads on server A and calls to server B Ollama | One host view at one time; no write to a live service | Before delivery | Observation |
| C-07 | The dispatch binding, definition and policy hold | `check-wiki-dispatch.py`, `test_wiki_dispatch` | Static definition and pure policy; not a live engine | After each dispatch change | Automated |
| C-08 | The definition imports into the running n8n version | `HYHOME_INTEGRATION=1` run of `test_wiki_dispatch.IsolatedN8nImportTests` | Throwaway container without network; not the live n8n | After each definition change | Automated |
| C-09 | The access contract and retrieval states hold | `check-wiki-access.py`, `test_wiki_access` | Static contract, policy files and synthetic cases; not a live API | After each access change | Automated |
| C-10 | The OpenBao policies behave as designed | `HYHOME_INTEGRATION=1` run of `test_wiki_access.IsolatedOpenBaoTests` | Throwaway dev server without network; not the live OpenBao | After each policy change | Automated |
| C-11 | The operations contract and rules agree | `test_wiki_operations` static tests | Static contract and rule text | After each operations change | Automated |
| C-12 | The rules behave as designed | `test_wiki_operations.WikiAlertRuleNativeTests` with the running Prometheus image | Synthetic series in promtool; not live alerts | After each rule change | Automated |
| C-13 | Restore reproduces the data without deleted bodies | `HYHOME_INTEGRATION=1` run of `test_wiki_operations.IsolatedRestoreDrillTests` | Throwaway containers with synthetic rows; not the live services | After each restore-path change | Automated |
| C-14 | Agent and provider surfaces stay consistent | `provider_surface_renderer.py --check`, `check-agent-governance-contract.py` | Static repository surfaces | After an agent document change | Automated |
| C-15 | Producer handoffs hold at the current version | All Wiki checkers and tests, including the opt-in isolated classes, on the current `main`; read-only live regression reads | Current source and isolated containers; not the Wiki application | At each integration attempt | Automated |
| C-16 | The product flow works end to end | Real requests through the Wiki application from Hermes A and OpenClaw B, failure injection and an independent restore | The Wiki application and both hosts | When the Wiki application exists | Observation |
| C-06 | The definitions behave as designed in isolation | `HYHOME_INTEGRATION=1` run of `test_wiki_shared_resources` on throwaway containers from the running images | Synthetic data and dummy keys; not the live services | After each definition change | Automated |

##### Evidence Plan

C-01 and C-03 run locally and in hosted CI; C-02 and C-04 are recorded once in the Task.

#### Promotion Map

##### Durable Owners

The contract owns the consumption values and their states; the checker enforces them; the wiki-consumer README describes them.

##### Consumer Updates

The project-registration README and the Stage 03 index list the new owners.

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
