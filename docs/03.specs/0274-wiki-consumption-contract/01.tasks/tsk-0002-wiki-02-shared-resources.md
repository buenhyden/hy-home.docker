---
title: "WIKI-02 Shared Wiki Resources Task"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-30"
layer: "specs"
artifact_id: "SPEC-0274-TSK-0002"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-11-30"
---

# WIKI-02 Shared Wiki Resources Task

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

Own AC-0006 to AC-0011 and W6 to W11 in the [Spec](../spec.md) and [Plan](../plan.md): prompt WIKI-02 of the v10 task package, work units WIKI-02-T01 to WIKI-02-T06.

##### Inputs and Authority

On 2026-11-30 the user asked to set the project ID and run WIKI-02. Asked in this chat, the owner named the repository `hy-home.llm-wiki`; because a project ID allows no dot, the owner chose the repository name `buenhyden/hy-home.llm-wiki` with project ID `hy-home-llm-wiki`, kept the visibility open, and held live resource creation: design and isolated tests only. Work ran in the primary checkout on branch `feat/wiki-02-shared-resources` from `main` `c30d4fe2b`; brief `wiki-02-shared-resources` bound the changed files. No secret was read; the isolated containers used generated dummy keys and passwords. The user then reran the WIKI-02 prompt and asked to close what was missing or differed from it; that pass ran on branch `feat/wiki-02-generation-rollback` from `main` `90fb75e74` under brief `wiki-02-gap-closure` and added the generation switch and rollback, the backup-role coverage, the model client contract, the engine licenses and profiles, and the rollback procedures. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Result |
| --- | --- |
| Inventory (T01) | Engines and dispositions below; no graph store or new search engine is added |
| PostgreSQL (T02) | `infra/04-data/dev-db/pg/provision/hy-home-llm-wiki.json`, a schema v1 manifest for the existing `project.py`: database `hy_home_llm_wiki_db`, schema `llm_wiki`, roles `hy_home_llm_wiki_owner`, `_migrator`, `_runtime`, `_reader`, secret references `dev_pg_hy_home_llm_wiki_*_password`. No Compose job runs it. Product tables, `data_version` and outbox stay with the Wiki app |
| Qdrant (T03) | `infra/04-data/qdrant/provision/hy-home-llm-wiki.json` and `collection.py`: collection `hy-home-llm-wiki-g0001` behind alias `hy-home-llm-wiki`, 768 Cosine, eight payload indexes; the provisioner creates once, refuses another size or distance and refuses an alias that points elsewhere. A generation switch is a reviewed alias change |
| Object and cache (T04) | Not applied: originals stay in Git, and the app has shown no object, cache or queue need. A `projects.tsv` line would render an ACL user at the next dev-valkey start, so none is added |
| Generations (T03) | `collection.py --generation-only` makes the next generation beside the served one; `--switch-from`/`--switch-to` moves the alias in one request and refuses a stale expectation, a missing or differently shaped target and an older target without `--rollback`. The Qdrant README holds the reindex, compare, switch and rollback steps |
| Backup role (T02) | A reader-role `pg_dump` of an RLS table fails with a row-level security error instead of dropping rows; an administrator dump restores every row into a new database. Backups use pgBackRest (whole cluster) or an administrator dump; the dev-pg README holds the project rollback by marker |
| Model client (T05) | On server B the model sits fully in GPU memory (531 MB, llama.cpp, 5 minute keep-alive). Throughput saturates at about 50 chunks/s from batch 8, and parallel requests only add latency, so the client uses concurrency 2, batch 32, connect timeout 5 s and request timeout 60 s; a full re-embed takes about 8 minutes. A filtered port ends at the 5 s timeout and an unreachable host fails in about 3 s |
| Model (T05) | Server B Ollama 0.40.19 holds `embeddinggemma-2:740m` (digest `f4981a15b998…`, same as `:740m-q8_0`); 768 dimensions; task prompts as in SPEC-0212 TSK-0127; inputs over about 2,048 tokens return 413 with `truncate:false`, so the chunker keeps chunks under it. No Docker-side model and no old `ollama-api` path |
| Contract (T06) | Repository name and project ID `CONFIRMED`, visibility `BLOCKED`; allocations stay `PLANNED_OUTPUT` with the definitions named; WIKI-01-H05 `BLOCKED` on the held creation; the WIKI-04 backlog carries the token and password needs |

###### Engine Dispositions

| Engine | Installed | Consumers today | Backup | Disposition |
| --- | --- | --- | --- | --- |
| dev-pg | `hy-home/dev-pg` PostgreSQL 18.7, TimescaleDB 2.32.1, pgBackRest 2.60.1; license PostgreSQL License, TimescaleDB Community under the Timescale License; profiles `dev-data`, `analytics-engineering`, `quality-results` | `opsflow_dev` (Opsflow); `max_connections` 100 | pgBackRest stanza `dev`, whole cluster, so a new database is covered | Reuse; new project manifest |
| mng-pg | `hy-home/mng-pg` 18.7 | Keycloak, Grafana, Airflow, n8n and other platform services | Platform backup | Not applied: management data, not an app store |
| Qdrant | v1.20.2, JWT RBAC on; license Apache-2.0; profiles `ai`, `ai-llm` | `vault-notes` (blog-data), 68 MiB storage | Snapshot path in storage; restore is WIKI-05 | Reuse; new collection and alias, `vault-notes` untouched |
| SeaweedFS | 4.54; license Apache-2.0; profiles `seaweedfs`, `storage-seaweedfs` | MLflow, Loki, Tempo, Airflow | Platform backup | Not applied until an object need |
| dev-valkey | Valkey 9.1.4, ACL per `projects.tsv` (no project lines); license BSD-3-Clause; profile `dev-data` | None | None (cache) | Not applied until a cache or queue need |
| mng-valkey | Valkey 9.1.4 | Argo CD cache for hy-home.k8s | Not applicable | Not applied |
| Ollama | Server B native 0.40.19; license MIT; model `embeddinggemma-2:740m` Q8_0 under the Gemma terms (no license text returned by `/api/show`); fully in GPU memory | Hermes A, OpenClaw B, `ollama-exporter` | Not applicable | Reuse for embedding |
| Opsflow engines | Airflow 3.4.0, n8n | Opsflow jobs | As recorded by SPEC-0212 | WIKI-03 |

###### Resource Budget

| Measure | Value | Basis |
| --- | --- | --- |
| Source size | 2,420 files, 90.7 MiB | Include paths of the four sources at their pinned revisions |
| Chunks | About 24,000 per generation | About 4 KiB of text per chunk |
| Vectors | About 70 MiB per generation, about 140 MiB during a switch | 768 float32 per chunk; index and payload overhead extra |
| Database | Under 1 GiB with two generations | Chunk text and metadata twice |
| Disk headroom | 129 GiB free on server A | `df` of the Docker root |
| Connections | dev-pg budget 10 runtime, 5 reader, 2 migrator | Existing `project.py` limits |

###### External Sources

| ID | Source | Checked | Installed | Applied |
| --- | --- | --- | --- | --- |
| W-01 | [PostgreSQL 18 Row Security Policies](https://www.postgresql.org/docs/18/ddl-rowsecurity.html) | 2026-11-30 | 18.7 | The owner bypasses RLS and the runtime role does not; the isolated test shows the runtime role filtered by policy |
| W-02 | [Qdrant Security](https://qdrant.tech/documentation/security/) | 2026-11-30 | v1.20.2 | Measured: access matches the literal collection or alias name; r and rw tokens cannot create, delete or re-alias; a token without `exp` never expires and an expired one is accepted for about 30 to 59 seconds |
| W-03 | [Qdrant Snapshots](https://qdrant.tech/documentation/concepts/snapshots/) | 2026-11-30 | v1.20.2 | A reader token cannot create a snapshot (403); backup and restore stay with WIKI-05 |
| W-04 | [Qdrant Ollama Embeddings](https://qdrant.tech/documentation/embeddings/ollama/) | 2026-11-30 | Ollama 0.40.19 | The client embeds and writes the vector; Qdrant never calls Ollama |
| N-01, N-02 | Network sources in the v10 package | 2026-11-30 | Traefik v3.8.0 | No new route: the app reaches dev-pg and Qdrant inside Docker; a LAN route, if needed, goes to NET-W02 |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0002 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0002 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0002 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- BLOCKED (owner): live creation of the database, roles and collection; then `project.py` with the manifest and `collection.py` with the management key run once.
- BLOCKED (owner): repository visibility, which still blocks generation (WIKI-01-H01).
- WIKI-04: three dev-pg password secrets; Qdrant tokens always carry a short `exp`, and revocation without `exp` needs a key rotation.
- No registration document is written yet: the project registration README admits one when the project ID and resource range are approved, and the range is approved but not created.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0006 | W6 | observation | Server A, 2026-11-30 | docker, psql, du, df | `docker inspect` images; `pg_database_size` and `pg_roles` on dev-pg; `du` of Qdrant storage; pgBackRest config without secrets; `df` | 0 | PASS | As in the engine and budget tables | true | - |
| E02 | AC-0007 | W7 | automated | Branch | Python 3 | `python3 infra/04-data/dev-db/pg/provision/project.py --validate-only infra/04-data/dev-db/pg/provision/hy-home-llm-wiki.json` | 0 | PASS | project manifest valid | true | - |
| E03 | AC-0007 | W7 | automated | Throwaway dev-pg container, image `f5b3b3c9806c`, network none, tmpfs | Python 3, docker | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_wiki_shared_resources` | 0 | PASS | Provision twice keeps 2 rows; runtime sees only its ACL row and none without it; runtime DDL, reader write, migrator without SET ROLE, cross-project connects both ways and a public table are refused; no elevated Wiki role. With BYPASSRLS injected the test fails (RED) | true | - |
| E04 | AC-0008 | W8 | automated | Throwaway Qdrant container, image `f60765106f26`, loopback port, tmpfs, dummy key | Python 3, docker | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_wiki_shared_resources` | 0 | PASS | Second provision changes nothing; other size and moved alias refused; collector upsert 200, wrong dimension 400, drop, create, re-alias and `vault-notes` read 403; reader on the alias 200, on the collection 403, write and snapshot 403, expired 403. With a recreating provisioner the test fails (RED) | true | - |
| E05 | AC-0009 | W9 | observation | Contract and dev-valkey config | review | Object and cache needs against the contract and `projects.tsv` | - | PASS | Not applied with reasons and conditions | true | - |
| E06 | AC-0010 | W10 | observation | Server B Ollama from server A, 2026-11-30 | Python urllib | `/api/version`, `/api/tags`, `/api/show`; `/api/embed` with prompted inputs; a missing model; 20,000 words with `truncate:false`; a 0.05 s client timeout; a bisection of the input limit | 0 | PASS | 768 dimensions in 0.23 s; 404 model not found; 413 context exceeded; client timeout raised; accepted up to about 2,031 words, refused at 2,070 | true | - |
| E07 | AC-0011 | W11 | automated | Branch | Python 3 | `python3 scripts/validation/check-wiki-consumer.py`; `.venv/bin/python -m unittest tests.validation.test_wiki_consumer_contract tests.validation.test_wiki_shared_resources tests.validation.test_dev_pg_provision tests.lib.test_surface_ownership` | 0 | PASS | violations=0 (confirmed=2, blocked=1); tests OK with the isolated classes skipped as NOT_RUN in this run | true | - |
| E08 | AC-0011 | W11 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode language`, `--mode alignment`, `--mode commands`; `check-document-corpus-lifecycle.py`; `check-script-manifest.py` | 0 | PASS | No violation | true | - |
| E09 | AC-0011 | W11 | observation | Server A after the runs | docker | `docker ps -aq --filter label=hyhome.test=wiki-shared-resources` and the probe label | 0 | PASS | No test or probe container left; live `dev-pg` and `qdrant` unchanged | true | - |
| E13 | AC-0006 | W6 | observation | Server A compose files and server B Ollama, 2026-11-30 | grep, Python urllib | Compose `profiles` of dev-pg, qdrant, seaweedfs-s3 and dev-valkey; `/api/show` and `/api/ps` on server B | 0 | PASS | Profiles, licenses and the GPU placement as in the engine table | true | - |
| E14 | AC-0007 | W7 | automated | Throwaway dev-pg container, branch `feat/wiki-02-generation-rollback` | Python 3, docker | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_wiki_shared_resources` | 0 | PASS | Reader `pg_dump` of the RLS table fails with a row-level security error; the administrator dump restores 2 of 2 rows into a new database | true | - |
| E15 | AC-0008 | W8 | automated | Throwaway Qdrant container, same branch | Python 3, docker | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_wiki_shared_resources` | 0 | PASS | g0002 created beside the served g0001 without touching the alias; switch refused from a stale expectation, to a missing g0003 and back to g0001 without `--rollback`; g0001 to g0002 then rollback to g0001 both serve the reader through the alias. With the generation order inverted the test fails (RED); 6 tests OK and no container left | true | - |
| E16 | AC-0010 | W10 | observation | Server B Ollama from server A, 2026-11-30 | Python urllib, threads | Batches of 1, 8 and 32; 1, 4 and 8 parallel batches of 8; a request to a closed port and to an unused LAN address with a 5 s timeout | 0 | PASS | 3.3, 47.7 and 50.7 chunks/s; parallel 49 to 53 chunks/s with latency growing to 1.2 s; TimeoutError at 5.0 s and OSError at 3.1 s | true | - |
| E10 | AC-0011 | W11 | automated | PR #1350 first CI run, commit `cf3a8cd33` | GitHub Actions candidate-core | `ci_gate_adapters.py run-unittest` gate `leaf.repository-integrity-regressions` with `--optional-runtime-skips` | 2 | FAIL | `ci-gate-adapter-tests-skipped`: the two isolated classes skipped without being declared optional runtime classes | true | - |
| E11 | AC-0011 | W11 | automated | Commit `329608ff2`, server A with a clean environment | Python 3 (.venv) | `ci_gate_adapters.py run-unittest` gate `leaf.repository-integrity-regressions` with `--optional-runtime-skips` | 1 | FAIL | Hosted run on `74617205c`: `test_p03_workflow_contract` pins that gate's optional skips to the two P03 classes, so the declaration there is refused | true | - |
| E12 | AC-0011 | W11 | automated | Branch with the module in `leaf.compose-baseline-regressions` beside the other isolated rehearsals; its pinned membership and optional count (31 to 33) updated in `test_github_workflow_contract` | Python 3 (.venv), clean environment with `node` | `ci_gate_adapters.py run-unittest` gate `leaf.repository-integrity-regressions` with `--optional-runtime-skips` | 0 | PASS | This gate and `leaf.compose-baseline-regressions`, `leaf.workflow-contract-regressions`, `leaf.ci-gate-contract-regressions` and `leaf.workflow-contract` exit 0; the Wiki module reports OK (skipped=2) in the compose gate | true | E10,E11 |

##### Resolution Links

E12 resolves E10 and E11.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, approved SPEC-0274 and its Plan and accepted the criteria below in chat on 2026-11-30 as producer acceptance after the WIKI-07 rerun on `main` `bae840a57`; integration stays with TSK-0007.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0006 | accept | accepted | E01,E13 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0007 | accept | accepted | E02,E03,E14 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0008 | accept | accepted | E04,E15 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0009 | accept | accepted | E05 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0010 | accept | accepted | E06,E16 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0011 | accept | accepted | E07,E08,E09,E10,E11,E12 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The criteria are accepted. The items below stay open as owner or integration steps; TSK-0007 tracks them:

The owner approves and accepts AC-0006 to AC-0011. Live creation is held; once approved, the two provisioners run once on server A and the isolated results are confirmed against the live services. Product integration stays NOT_RUN until the Wiki app exists (WIKI-07).

#### Handoff

##### Promotion Receipt

`infra/04-data/dev-db/pg/provision/hy-home-llm-wiki.json`, `infra/04-data/qdrant/provision/`, the contract and `test_wiki_shared_resources.py` hold the result.

##### Next Owner

@buenhyden for approval, live creation and visibility; WIKI-04 for the secrets and tokens; WIKI-05 for backup and restore of the new database and collection; the Wiki app for its schema, chunker and generation switch.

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
