---
title: "P12-T01 Docker Readiness, Live Service and Hermes Consumer Survey Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-01"
layer: "specs"
artifact_id: "SPEC-0274-TSK-0010"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-12-01"
---

# P12-T01 Docker Readiness, Live Service and Hermes Consumer Survey Task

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

Own AC-0038 and W38 in the [Spec](../spec.md) and [Plan](../plan.md): prompt `prompts/docker/P12-T01.md` of the git-ignored v6.1 LLM Wiki task package. The prompt surveys the Docker preparation contracts, the live services and the Hermes consumer, and separates reuse from the acceptance that remains.

##### Inputs and Authority

On 2026-12-01 the user asked to run P12-T01, limited to its scope, through merge, without re-running completed work. Work ran in the primary checkout on branch `docs/p12-t01-readiness-map` from `main` `85b4ae672`; brief `p12-t01-readiness-map` bound the changed files. Package inputs read: the README, the prompt and the P12-I01 and P12-L01 results already recorded in TSK-0008 and TSK-0009. The P07-A01 source inventory the prompt consumes is not produced (PLANNED_CREATE); this Task pins its own denominator (E01) and does not read the planned file. The prompt cites `docs/03.specs/0164-wiki-end-to-end-integration/` and `docs/05.operations/01.guides/0008-wiki-interface-handoff.md`; neither path exists in this repository's history (INACCESSIBLE as named). Their subject is owned by SPEC-0274, RUN-0112 and `infra/09-platform-ops/project-registration/wiki-consumer/`. Runtime reads were read-only container listings and health probes; no container, volume, credential or secret was changed or read. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

The package single-writer boundary keeps the dispatch files with P12-T03, the resource manifests with P12-T02 and OpenBao, OTLP and restore with P12-T04. This Task changes none of their files. It corrects two stale or missing facts in its own scope:

- The readiness README listed four preparation schemas and 35 tests; three schemas remain since `99f74ada0`, and 33 preparation tests pass now (E02). The old counts stay as dated history.
- `interface-policy.json` named the hosts only by the repository's A (Linux .13) and B (Windows .22). The v6.1 package and the owner call the same hosts A (Windows .22) and B (Linux .13). A `host_identity` block now records `host_id`, IP, OS and the package alias for each repository key, and the checker refuses a missing key, an IP not in the host text or a non-permutation alias (E03, E04). Client IDs such as `CL-HERMES-A` and `CL-OPENCLAW-B` and every secret reference are unchanged.

###### Docker Readiness Map

This table carries the `P12-T01-docker-readiness-map` fields; the evidence rows below carry the execution-record fields. Preparation, source readiness, test residual, implementation gap and runtime acceptance are separate columns; no column is inferred from another.

| Capability | Schema, helper and fixture | Owner Task | Preparation | Current source | Test residual | Implementation gap | Runtime acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Consumer manifest | `wiki-preparation/schemas/consumer-manifest.schema.json`, `scripts/lib/ops/wiki_preparation.py`, valid and invalid fixtures | SPEC-0204 TSK-0008 | PREPARATION_COMPLETED (criterion 13) | SOURCE_READY: 33 tests PASS at `85b4ae672` (E02) | None for the schema | No Wiki application consumes it yet | NOT_RUN: no Wiki application |
| Source artifact provenance | `source-artifact.schema.json`, `wiki_preparation_semantics.py`, fixtures | SPEC-0204 TSK-0008 | PREPARATION_COMPLETED | SOURCE_READY (E02) | Real source rights and ACL are not checked by a schema | Application-side rights check | NOT_RUN |
| Job, outbox and handoff | `job-outbox-handoff.schema.json`, fixtures | SPEC-0204 TSK-0008 | PREPARATION_COMPLETED | SOURCE_READY (E02) | LOCAL-D02 Retry-After clamp (TSK-0008) | P12-T03 dispatch fix; P05-T03 job lease and receipt | NOT_RUN: dispatch workflow inactive (E05) |
| blog-data handoff (fourth schema) | Retired in `99f74ada0` | SPEC-0274 TSK-0007 | Retired, not restored | Unknown contract kind by design | - | - | - |
| Consumer contract and checker | `wiki-consumer/wiki-consumer.json`, `check-wiki-consumer.py` | SPEC-0274 TSK-0001 | AC-0001 to AC-0005 accepted | violations=0 (E05) | LOCAL-D03 fixed four sources | P12-T02 versioned source registry | NOT_RUN |
| Shared resources (dev-pg manifest, Qdrant provisioner) | `infra/04-data/` manifests | SPEC-0274 TSK-0002 | AC-0006 to AC-0011 accepted | Tests PASS (E05) | LOCAL-D05 to D07 | P12-T02, P12-T04 | NOT_RUN: no Wiki database, role or collection exists (E10) |
| Access and OpenBao policies | `access-policy.json`, `check-wiki-access.py` | SPEC-0274 TSK-0004 | AC-0017 to AC-0021 accepted | violations=0 (E05) | LOCAL-D01, LOCAL-D04 | P12-T04; Wiki application owner | NOT_RUN: no Wiki credential issued (E10) |
| Operations, alerts and restore drill | `operations-contract.json`, RUN-0112 | SPEC-0274 TSK-0005 | AC-0022 to AC-0026 accepted | Tests PASS (E05) | Product restore and RPO/RTO | TSK-0007 AC-0034 | NOT_RUN |
| Host aliases | `interface-policy.json` `host_identity` | This Task | - | Checker and test PASS (E04) | - | None | Hosts observed: `hy-home-server` carries 192.168.0.13 and .14 (E06) |

Attestation, export and acknowledgment have no Wiki producer yet; for the existing Hermes chain they are in the stage map below. `producer_identity` for the Wiki is unassigned. `implementation_baseline_refs`: `main` `85b4ae672`, tree `e91dda3f6a6f167a71e0561df988d12928c43dc0`.

###### Service Reuse Matrix

| Service | Declared | Recorded runtime | Direct runtime (this run) | Wiki-specific allocation | Disposition |
| --- | --- | --- | --- | --- | --- |
| dev-pg | `infra/04-data/dev-db/` | SPEC-0274 TSK-0002 isolated runs | Healthy (E06) | None: no Wiki database or role | REUSE_ACCEPTED for the definition; allocation NOT_RUN |
| Qdrant | `infra/04-data/qdrant/` | TSK-0002 | Healthy (E06) | None: no Wiki collection or JWT | REUSE_ACCEPTED; allocation NOT_RUN |
| OpenBao and agent | `infra/03-security/` | TSK-0004 | Healthy (E06) | No Wiki secret path issued | REUSE_ACCEPTED; issuance NOT_RUN |
| n8n main, worker and runner | `infra/07-workflow/n8n/` | TSK-0009 E16 recreation | Main health and readiness ok; worker liveness ok, worker readiness endpoint 404 (E07, E08); DB `mng-pg` and queue `mng-valkey` containers healthy (E06) | wiki-dispatch inactive | REUSE_ACCEPTED; worker DB and Redis readiness not observable through the endpoint |
| Prometheus and Alloy | `infra/06-observability/` | SPEC-0212 TSK-0055 criterion 108 accepted 2026-11-15 | Healthy (E06) | No Wiki OTLP client or label | REUSE_ACCEPTED: authenticated loopback receiver `127.0.0.1:4320` with bearer `hermes_otlp_token`; no new receiver, port or secret |
| Traefik, LAN DNS and CA | `infra/01-gateway/` | NET-W01 inventory | Traefik healthy (E06) | No Wiki route | REUSE_ACCEPTED; route NOT_RUN |
| Ollama on the package's server A (Windows .22) | Outside Docker; `ollama-exporter` scrapes it | SPEC-0271 | `/api/version` HTTP 200 from Linux .13 (E09) | Model, dimension, load and failure tests not run | Reachability only; USER_CONFIRMED placement kept |
| Opsflow notifier | n8n workflow inside `n8n-worker`; `opsflow_notifier_db_net` (worker, dev-pg) and `opsflow_capture_net` (worker, mailpit) | SPEC-0212 TSK-0044 criterion 75; TSK-0122 E03; TSK-0128 E19: one Mailpit message each | Networks unchanged (TSK-0009 E05) | None; `dev_data_net` and `mail_net` are not added | NO_CHANGE. Role timeouts stay `opsflow_notifier` 5 s and migrator, ingest, reader 30 s (`infra/04-data/dev-db/pg/provision/project.py:37-42`); a Wiki budget is designed separately by P05-T03 and P06 |
| Shared agent memory, backup | TSK-0008 rows | TSK-0008 E04, E05 | - | - | NO_CHANGE as recorded in TSK-0008 |

`retired_service_resources`: the two detached runner volumes (TSK-0009 E17), the Nginx gateway, `COMPOSE_FILE` overlays and the blog-data handoff schema; none is restored.

###### Hermes Stage Map

Each stage keeps its own evidence; channel acceptance is not Wiki ingestion.

| Stage | Implemented | Recorded evidence | Remaining |
| --- | --- | --- | --- |
| Installation | `install.py`; plugin `research-report` 0.4.5 | SPEC-0204 TSK-0022 "Protected install" PASS 2026-10-31; installed copy equals tracked, PASS 2026-11-26 | The server A protected-install row is NOT_APPLICABLE after the verifier moved into the attester |
| Intake (webhook to n8n) | `workflow.json` webhook node | "Direct path operational live": 18 submissions, HTTP 201, 2026-11-20 to 11-25 | Worker outage and recovery never exercised |
| Producer authentication and attestation | `publisher/attestation.py`, `publisher/attester.py` | "Production attester live" 2026-11-18 to 11-25; one run exited 1 on 2026-11-09; 18 reports, 17 attested, 1 in retry | Producer signing is an accepted residual risk (`producer-keys.json` empty); queue fairness handed to the blog-data provider (TSK-0008) |
| Export | blog-data Gateway | "Live delivery tally 2026-11-26": 127 exports acknowledged, 17 held `SOURCE_UNVERIFIED` | Held exports stay held; Export 2.0 Windows delivery unaccepted (SPEC-0212 TSK-0050) |
| ACK | Windows Export and ACK | PASS 2026-11-01; latest ACK 2026-11-25T22:27Z | No live 409 conflict was provoked; the 409 case is proven only by the isolated E2E |
| Product acceptance | SPEC-0204 criterion 23 | Accepted by @buenhyden 2026-11-26 | Not extended to Wiki ingestion |

Direct send contract: 45 s per request, 60 s overall and three automatic attempts (`hermes-plugin/tools.py:54-55`, `:1477`); `_cron()` refuses a run without `scheduled_instant` before any network call (`tools.py:510-524`), so a manual rerun ends `scheduled_instant_required`. The plugin redrives at most two earlier `uncertain` records of the same job with the same bytes and idempotency key; the Opsflow notifier never resends an `unknown` row. These values apply to their own paths and are not Wiki defaults. The transport kills only an integer PID greater than 1 started in its own session (`webhook_transport.py:372-374`); E11 reran its isolated tests without touching a HOME process.

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T01-01, -04 | PASS | Preparation acceptance is reused per schema; runtime columns stay NOT_RUN |
| AC-P12-T01-02 | PASS | Sample namespaces, model names and the Ollama 200 are not counted as issued resources (E09, E10) |
| AC-P12-T01-03, -07 | PASS | The Hermes stage map keeps each failure, its resolution and the open residuals with Task and date |
| AC-P12-T01-05 | PASS | Worker liveness, DB and queue container health and the recorded synthetic job (SPEC-0212 TSK-0128 E19) are separate rows; no new synthetic job was run (E12) |
| AC-P12-T01-06 | PASS | Worker readiness returned 404, so worker DB and Redis readiness is recorded as not observable and no runtime acceptance is declared (E08) |
| AC-P12-T01-08 | PASS | No merge, schema pass or HTTP 200 is reported as Hermes execution or Wiki ingestion |
| AC-P12-T01-09 | PASS | The two Opsflow networks are kept; `dev_data_net` and `mail_net` are not added |
| AC-P12-T01-10 | PASS | Opsflow role timeouts are preserved; no Wiki value is written to them |
| AC-P12-T01-11 | PASS | The installed notifier is reused; SMTP acceptance into Mailpit is not external delivery or Wiki acceptance |
| AC-P12-T01-12 | PASS | The `scheduled_instant` refusal is kept and tested (E11); no Wiki fixture result is written as a Hermes scheduled run |
| AC-P12-T01-13 | PASS | The PID guard tests pass in isolation (E11) |
| AC-P12-T01-14 | PASS | TSK-0055 keeps source and live PASS with criterion 108 accepted; its stale Remaining Conditions text is a terminal-Task body and is not edited |

###### External Sources

| ID | Source | Checked | Applied |
| --- | --- | --- | --- |
| RS-N8N-QUEUE | Package reference 65, n8n queue mode | Not re-read; checked against the running 2.49.7 worker | The worker readiness endpoint returned 404 on the worker health port (E08); liveness only |
| RS-OLLAMA-LOCAL-FAQ | Package reference 65, Ollama FAQ | Not re-read | The Windows host answers on the LAN at :11434 (E09) |
| R6-COMPOSE-NETWORK | Package reference 65, Compose networks | Not re-read | No external network is added for the Wiki |
| RS-GIT-TREE | Package reference 65, GitHub Git trees | Not needed | The denominator comes from the local `git ls-tree`, not the remote API (E01) |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0010 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0010 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0010 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- No owner question: the only changes beyond the survey are a fact correction and the alias mapping the prompt names; client IDs and secret references are untouched.
- The n8n worker readiness endpoint is absent on its health port in 2.49.7 as configured; the n8n update owner decides whether to enable or replace it. Until then worker DB and queue readiness have no direct signal.
- The 361 and 383 source counts and the earlier 2,768 and 2,763 entry denominators stay with their own commits; E01 is a new, separate denominator.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0038 | W38 | automated | `origin/main` | git | `git rev-parse origin/main origin/main^{tree}`; `git ls-tree -r` and `git ls-tree -r -t` | 0 | PASS | Commit `85b4ae672`, tree `e91dda3f6a6f167a71e0561df988d12928c43dc0`; 2,765 entries, 2,205 blobs. Path listing only, not a body review | true | - |
| E02 | AC-0038 | W38 | automated | `main` `85b4ae672` | Python 3 (.venv) unittest | `python -m unittest tests.lib.ops.test_wiki_preparation tests.validation.test_wiki_preparation_contracts` | 0 | PASS | 33 tests OK; three schemas | true | - |
| E03 | AC-0038 | W38 | automated | Branch before the checker change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy` | 1 | FAIL | RED: the new host identity test fails because the checker ignores `host_identity` | true | - |
| E04 | AC-0038 | W38 | automated | Branch after the checker change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy` | 0 | PASS | 10 tests OK; `check-interface-policy.py` violations=0 with the repository `host_identity` | true | E03 |
| E05 | AC-0038 | W38 | automated | Branch | Python 3 (.venv) unittest; checkers; `ledger_rebind` dry run | The Wiki suites (`test_wiki_access`, `test_wiki_consumer_contract`, `test_wiki_dispatch`, `test_wiki_operations`, `test_wiki_preparation_contracts`, `test_wiki_shared_resources`, `tests.lib.ops.test_wiki_preparation`) | 0 | PASS | 80 tests OK, 6 opt-in classes skipped (NOT_RUN); consumer, dispatch (`active=False`) and access violations=0; no hash-only ledger drift | true | - |
| E06 | AC-0038 | W38 | observation | Linux .13, 2026-12-01 | docker ps, ip | Running Wiki-related containers; host addresses | 0 | PASS | dev-pg, Qdrant, OpenBao and agent, n8n main, worker and runner, `mng-pg`, `mng-valkey`, Prometheus, Alloy, Traefik, mailpit and `ollama-exporter` healthy; `hy-home-server` carries 192.168.0.13 and .14 | true | - |
| E07 | AC-0038 | W38 | observation | `n8n` main | docker exec, wget | `/healthz` and `/healthz/readiness` on the main | 0 | PASS | Both `{"status":"ok"}` | true | - |
| E08 | AC-0038 | W38 | observation | `n8n-worker` health port | docker exec, wget | `/healthz` and `/healthz/readiness` on the worker | 1 | FAIL | `/healthz` ok; `/healthz/readiness` HTTP 404, so worker DB and Redis readiness is not observable there | false | - |
| E09 | AC-0038 | W38 | observation | Windows .22 from Linux .13 | curl, 5 s timeout | `GET http://192.168.0.22:11434/api/version` | 0 | PASS | HTTP 200; reachability only | false | - |
| E10 | AC-0038 | W38 | observation | Wiki-specific database, role, collection, credential, route, OTLP client and MCP | - | Allocation and issuance readback | - | NOT_RUN | None exists; no Wiki application; TSK-0007 owns the integration | false | - |
| E11 | AC-0038 | W38 | automated | `main` `85b4ae672` | Python 3 (.venv) unittest in the hermes-blog-ingestion workload | `python -m unittest tests.test_webhook_transport tests.test_research_report_plugin` | 0 | PASS | 156 tests OK, including the non-child PID guard and the `scheduled_instant` refusal | true | - |
| E12 | AC-0038 | W38 | observation | An approved synthetic job through the worker | - | Synthetic job run and receipt | - | NOT_RUN | Not run here; the recorded run is SPEC-0212 TSK-0128 E19 | false | - |
| E13 | AC-0038 | W38 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation | true | - |

##### Resolution Links

E04 resolves E03.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0038 in chat on 2026-12-01.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0038 | accept | accepted | E01,E02,E04,E05,E06,E07,E11,E13 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner accepted AC-0038 on 2026-12-01. Wiki allocations (E10) and a new synthetic job (E12) stay NOT_RUN; the worker readiness gap (E08) goes to the n8n update owner and does not block this survey.

#### Handoff

##### Promotion Receipt

The readiness README and `interface-policy.json` hold the corrected schema count and the host alias mapping.

##### Next Owner

- The n8n update owner: worker readiness endpoint (E08).
- P12-T02, P12-T03 and P12-T04: the reproduced gaps recorded in TSK-0008.
- P10 and P06: the Hermes residuals in the stage map; no Windows receiver reinstall is part of this survey.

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
