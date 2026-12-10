---
title: "D-WIKI Shared Provision Intake Task"
version: "0.5.0"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-10"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0049"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-06"
---

# D-WIKI Shared Provision Intake Task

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

Own AC-0053 and W52 in the [Spec](../spec.md) and [Plan](../plan.md): stage 1 of the v13 `docker/12_D-WIKI` prompt. Docker provisions shared resources only for consumption contracts the separate Wiki workspace has actually sent (W-DATA schema, API, roles, registry and profile; W-INDEX model probe; W-OPS telemetry). It writes no Wiki product code.

##### Inputs and Authority

On 2026-12-06 (KST) the owner entered the v13 package prompt `prompts/docker/12_D-WIKI.md` in this chat. The prompt and `references/LLM_WIKI_HANDOFF.md` say: without a received contract, Docker confirms the existing base, documents it and prepares only the minimum; it issues no resource and activates nothing, and dummy schemas or assumed model dimensions never count as success. In the prompt A is Windows .22 and B is Linux .13. Stage 1 is read-only intake; no DB, role, Qdrant collection or key, Alloy receiver or container was created or changed. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### T01 Contract intake

The Wiki repository `buenhyden/hy-home.llm-wiki` was read read-only. Its local and remote `main` are both at `e549e706dc2ad0e186ea5b6cba472c3e438a48f3` ("Initial commit"), with no other branch and no pull request. Its tracked files are the governance scaffold and document templates; `docs/01`–`05` hold only README stubs, and no tracked file names W-DATA, W-INDEX, W-OPS, Qdrant, the embedding model, `client-hermes-a` or `wiki-proposal`.

| Requested resource (prompt) | Contract owner | Intake | Source |
| --- | --- | --- | --- |
| DB, schema, owner/migrator/runtime roles, extensions, pool | W-DATA | NOT_RECEIVED | Wiki `e549e706d`: no schema or migration contract |
| API port, health/readiness, origin, body and timeout | W-DATA, W-OPS | NOT_RECEIVED | same |
| Durable `POST /v1/jobs`, idempotency key, body digest, 404 lookup, deadlines | W-DATA | NOT_RECEIVED | same |
| Registry and model profile entries | W-DATA | NOT_RECEIVED | same |
| Qdrant collection, alias, dimension and digest from a model probe | W-INDEX | NOT_RECEIVED | same; no probe receipt |
| Answer schema v2 (Q09: success vs model-called vs failure stage) | W-DATA, W-QUERY | NOT_RECEIVED | same; `retrieval-response/1` stays |
| OTLP service names, signals, telemetry filters | W-OPS | NOT_RECEIVED | same |
| API, worker and migrator credentials; Keycloak and scope binding | W-DATA | NOT_RECEIVED | same |

No item is RECEIVED or AMBIGUOUS, so nothing is issued or prepared as a draft (no draft PR).

###### T02 Reuse check on the Docker side (read-only)

- **Consumer registration** `infra/09-platform-ops/project-registration/wiki-consumer/`: `wiki-consumer.json` (contract `wiki-consumer`, SPEC-0274) lists ten resources (`wiki-db`, `wiki-vector`, `wiki-object`, `wiki-cache`, `wiki-embedding`, `wiki-generation`, `wiki-identity`, `wiki-secrets`, `wiki-jobs`, `wiki-telemetry`), all `PLANNED_OUTPUT` with `allocation.value` null. Handoffs: WIKI-01-H01 READY, H02 PRODUCER_READY, H03 and H04 BLOCKED_DEPENDENCY, H05 BLOCKED. Kafka stays NOT_SELECTED.
- **Validators**: `check-wiki-consumer.py`, `check-wiki-access.py` and `check-wiki-dispatch.py` all exit 0 at `7735eced0`.
- **DB**: the dev-pg project manifest `infra/04-data/dev-db/pg/provision/hy-home-llm-wiki.json` (database `hy_home_llm_wiki_db`, schema `llm_wiki`, roles `hy_home_llm_wiki_{owner,migrator,runtime,reader}`, three password secret names) already exists and passed the isolated run (SPEC-0274 TSK-0002). A read-only catalog query on dev-pg found no database and no role matching `wiki`: nothing was issued. The project engine (`project.py`) and `scripts/operations/app-db-account.py` are the issue path once W-DATA confirms schema, extensions and pool.
- **Qdrant**: collections and keys were not listed; the container has no HTTP client and listing needs the API key, which this task does not read. NOT_OBSERVED; the collection stays DEFERRED_FOR_MODEL_PROBE in any case.
- **Telemetry**: the HOME Alloy config already uses OTLP ports 4317/4318 (default), 4319 (quality), 4320 (hermes), 4321 (openclaw), 4322 (k8s) and 4323 (blog-data Receiver run signal). A Wiki receiver must take its own port and credential after a collision check (4323 is assigned to the blog-data Receiver run signal by #1576; the Wiki port is chosen only after W-OPS is received, by an actual collision check) and must not borrow another consumer's receiver or token. The per-client pattern to copy is `infra/01-gateway/traefik/dynamic/{hermes,openclaw}-otlp.yml` (source allowlist, rate, body limit, bearer at Alloy).
- **n8n Wiki dispatch**: `infra/07-workflow/n8n/workloads/wiki-dispatch/` holds the single 25-node workflow (`active: false`), `binding.json` and `dispatch_policy.py`; no Wiki workflow exists in the running n8n. It stays inactive until D-ACCEPT.

###### T03 Handoff to the Wiki owner (what Docker needs to issue)

- **W-DATA**: schema and migration version and digest; required PostgreSQL extensions; roles and grants (runtime non-owner, non-superuser, no BYPASSRLS, CRUD only); pool sizes; API port, health and readiness paths, origin, body and timeout limits; the `POST /v1/jobs` contract (idempotency key, canonical body digest, authoritative 404 lookup, acceptance response, deadline and retry); registry and profile entries; answer schema v2 version and digest (Q09).
- **W-INDEX**: model probe receipt (`/api/tags`, `/api/show` digest, capability, embedding dimension), collection and alias names and settings, generation and fence semantics, restore needs.
- **W-OPS**: image digests and app Compose, service names and signals (traces, metrics, logs), bounded label set, API, worker and migrator resource requests, restore receipt format, RPO/RTO proposal.
- **Identity**: API, worker and migrator principals and scopes; UI through Keycloak SSO.

###### Owner prompt items 9 and 10 (2026-12-10)

- Wiki: `buenhyden/hy-home.llm-wiki` re-read read-only on 2026-12-10: `main` is still `e549e706dc2a` ("Initial commit"), one branch, no pull request, so W-DATA, W-INDEX and W-OPS are still NOT_RECEIVED and nothing is allocated beyond the planned registration. The handoff for the Wiki owner was a local, ignored working note (`HANDOFF_TO_WIKI_OWNER_20261209.md`, SHA-256 `ba502aed9faae8e8…`); the owner then supplied `06-llm-wiki-prompt.ko.md` (2026-12-10 02:3x KST, SHA-256 `f7fd88502857d5f6…`), stored verbatim beside it with A's verified facts. Neither note is a required input (v18 D-BASELINE-T04): the lasting contract is SPEC-0274 and `infra/09-platform-ops/project-registration/wiki-consumer/` (`wiki-consumer.json`, `access-policy.json`, `operations-contract.json`), and the notes carried (contract files, the `collection.py` publisher lock and fencing token, port 4323 taken, `vault-notes` not shared), for the owner to run in a `hy-home.llm-wiki` session; nothing was pushed to that repository. Boundaries unchanged: n8n records the first dispatch intent and resubmits the same key and body only on an authoritative not-accepted 404; job state and retries after acceptance belong to the Wiki; the Wiki gets its own collection, generation and credentials and never blog-data's `vault-notes` key or source text; 4323 is the blog-data Receiver's and the Wiki port is chosen from the live port list when W-OPS arrives.
- NotebookLM: the operator's manual selection, upload and import stays the default, because no automation demand, business API account, licence, authenticated user, project or location has been confirmed. blog-data alone owns any export, transfer and retry adapter and its remote notebook and source IDs, duplicates, changes, withdrawals and deletes; this repository would run a pinned build of it, place its credential, schedule it and test it on synthetic data; n8n would only schedule and report status. A separate adapter repository is recorded only when it gains its own deployment, authentication or several consumers.

###### v18 D-WIKI recheck (2026-12-10)

- **Intake (T01, T02):** the Wiki repository is still `e549e706dc2a` ("Initial commit", one branch, no pull request) on 2026-12-10 14:5x KST, so W-DATA, W-INDEX and W-OPS stay `NOT_RECEIVED` resource by resource: no database or role (W-DATA schema, migration, roles, extensions and pool), no vector collection (W-INDEX model and dimension probe), no route or dispatch (W-OPS readiness). `check-wiki-consumer.py` still reports ten resources with `null` allocation, 17 `PLANNED_OUTPUT` values and no violation; `retrieval-response.schema.json` and `fixtures/retrieval-cases.json` stay v1 until the Wiki hands over v2 with a digest. Kafka stays `NOT_SELECTED`; Alloy 4323 stays the Blog Receiver's; `vault-notes` is not shared.
- **Qdrant token guards (T03, v18 R17-W01):** Qdrant `v1.20.2` runs with `QDRANT__SERVICE__JWT_RBAC=true`. The access policy now also requires an explicit access claim on every Wiki token, lists `manage`, `create_collection` and `alias` as grants the app never gets, and names `qdrant_read_only_api_key` as the global Prometheus scrape key that reads every collection and is never a Wiki credential. `check-wiki-access.py` refuses a policy that drops either rule. The existing principal check already limits grants to `r` on the alias and `rw` on the generation collection; tokens are minted by the owner on server A, so no minting code changed.
- **Not done here (by design):** no DB, role, key or collection is issued, no route or dispatch is enabled, and NotebookLM stays manual.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0049 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0049 | ready | in-progress | #work-performed |

##### Blockers and Decisions

- **External dependency:** every D-WIKI issue step waits for the W-DATA, W-INDEX and W-OPS contracts; the Wiki repository has none yet. This wait does not block other Docker work.
- **Owner run (after contracts):** dev-pg project creation from the manifest, secret files, the Qdrant collection and key, the Wiki OTLP route and receiver, each after 2026-12-07 10:08 KST and with approval.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0053 | W52 | observation | Wiki repo, 2026-12-06 | git, gh | `git log`; `git ls-files`; `git grep` for the contract terms; `gh api repos/buenhyden/hy-home.llm-wiki/branches`; `gh pr list` | 0 | PASS | local and remote `main` at `e549e706d` only; no contract file; no PR | true | - |
| E02 | AC-0053 | W52 | automated | `7735eced0` | Python 3.12 | `check-wiki-consumer.py`; `check-wiki-access.py`; `check-wiki-dispatch.py` | 0 | PASS | all three validators pass; ten resources PLANNED_OUTPUT | true | - |
| E03 | AC-0053 | W52 | observation | HOME dev-pg, Alloy config, n8n DB, 2026-12-06 | psql (read-only), grep | `select datname … like '%wiki%'`; `select rolname … like '%wiki%'`; receiver ports in `config.home.alloy`; `select name, active from workflow_entity where name ilike '%wiki%'` | 0 | PASS | no Wiki DB, role or running workflow; OTLP ports 4317–4322 in use | true | - |
| E04 | AC-0053 | W52 | automated | The two new token-rule tests against `main` (`336b2c6ca`) | Python 3.12 unittest | `python -m unittest tests.validation.test_wiki_access` | 1 | FAIL | Witnessed RED: the access-claim and forbidden-grant refusals were not raised | true | - |
| E05 | AC-0053 | W52 | automated | Branch `feat/d-wiki-v18-qdrant-claims` | Python 3.12 unittest | `python -m unittest tests.validation.test_wiki_access` | 0 | PASS | Tests OK (1 skipped as before); `check-wiki-access.py` 9 principals, 0 violations; `check-wiki-consumer.py` 10 resources, 17 planned outputs, 0 violations | true | E04 |

##### Resolution Links

E05 resolves E04 with the same suite after the change.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0053 | accept | accepted | E01,E02,E03 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- The Wiki owner sends the W-DATA, W-INDEX and W-OPS contracts listed in T03; D-WIKI stage 2 then issues only the received items (DB first, collection after the probe receipt).
- Issued resources get the correct, wrong-credential, other-schema or collection, and stale lease or fence refusal tests before the registration replaces its null values.
- 2026-12-06: the owner accepted AC-0053 (direct message, "AC-0053 수용"); stage-2 items stay as listed above.

#### Handoff

##### Promotion Receipt

The intake table, the reuse findings and the contract field list for the Wiki owner.

##### Next Owner

The Wiki owner (W-DATA, W-INDEX, W-OPS) for the contracts; @buenhyden for the post-contract issue runs; D-ACCEPT for the dispatch activation.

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
