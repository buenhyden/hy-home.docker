---
title: "WIKI-05 Wiki Observability, Backup and Restore Task"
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
artifact_id: "SPEC-0274-TSK-0005"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-11-30"
---

# WIKI-05 Wiki Observability, Backup and Restore Task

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

Own AC-0022 to AC-0026 and W22 to W26 in the [Spec](../spec.md) and [Plan](../plan.md): prompt WIKI-05 of the v10 task package, work units WIKI-05-T01 to WIKI-05-T05.

##### Inputs and Authority

On 2026-11-30 the user asked to run `prompts/active/WIKI-05_observability_backup_restore.md`, limited to its scope, through merge, and to close what is missing or differs from the requirements. Asked in this chat, the owner chose a warning after 10 minutes for a server B Ollama outage and approved one Prometheus reload after merge. Work ran in the primary checkout on branch `feat/wiki-05-operations` from `main` `4c158c1dd`; brief `wiki-05-operations` bound the changed files. No Alloy receiver or secret was added, no notification channel changed, and the vault-notes backup contract was not touched. No secret was read. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Result |
| --- | --- |
| Survey (T01) | Prometheus v3.16.0 loads `alert_rules.local.*.yml` from a read-only bind mount with lifecycle reload on; Alertmanager routes warning to the team channel and critical to the critical channel. Qdrant had alerts, server B Ollama had none although `ollama_up` and `ollama_model_info` are scraped. Alloy keeps only `hy-home-infra` container logs and has per-consumer authenticated OTLP receivers (quality, Hermes, OpenClaw), so the Wiki app must export OTLP to its own receiver; adding that receiver waits for its secret because Alloy must never load a missing file |
| Contract (T01) | `operations-contract.json`: traceparent with request, job, idempotency and generation IDs as span attributes only; nine metric names with bounded label values; forbidden fields (query, answer, body, path, user, tokens, email); liveness and readiness rules |
| Alerts (T02) | `alert_rules.local.wiki.yml`: `ServerBOllamaDown` (10 min, warning, silenced by `expected_state=off`), `WikiEmbeddingModelMissing`, `WikiTelemetryLost` (only after the app reported once), backlog, dead letter, stale index, retrieval error rate and unavailable authorization. Each rule links RUN-0112 (new LLM Wiki Operations Runbook) with the response table, the recovery steps and the restore order, because the repository requires every alert to link an existing Stage 05 runbook |
| Backup (T03) | The Wiki database rides dev-pg pgBackRest stanza `dev` (continuous WAL archive: 370 archived and 0 failed; latest full 2026-11-28, differential 2026-11-29) and the nightly Restic set, which includes the pgBackRest repository. Qdrant storage is not in the Restic set, which keeps the vault-notes contract; Wiki vectors are derived and regenerated from the restored database, and the alias is recreated because snapshots do not hold aliases. Sources stay in Git, credentials in OpenBao Raft snapshots |
| Restore (T04) | An isolated drill dumps a synthetic Wiki database, restores it to an independent target, matches the digest, refuses a second job with the same idempotency key, regenerates only live chunks into a fresh Qdrant generation behind a recreated alias, and keeps the alias-only reader; 12.9 s end to end for 3 chunks, recorded as synthetic |
| Budget (T05) | Server A: 12 CPU, 31 GiB RAM with 18 GiB available, load about 3.8, GTX 1060 6 GB idle, 128 GiB free. Server B: the embedding model sits in GPU memory; about 50 chunks/s saturated (TSK-0002). No model fallback on server A |

###### External Sources

| ID | Source | Checked | Installed | Applied |
| --- | --- | --- | --- | --- |
| W-03 | [Qdrant Snapshots](https://qdrant.tech/documentation/snapshots/) | 2026-11-30 | v1.20.2 | Snapshots hold no alias, so the restore recreates it; vectors are regenerated rather than snapshotted |
| W-09 | [Restic restore](https://restic.readthedocs.io/en/stable/050_restore.html) | 2026-11-30 | Restic set of server A | Restores go to an independent target; the drill never overwrites the source |
| W-12 | [Prometheus naming](https://prometheus.io/docs/practices/naming/) | 2026-11-30 | v3.16.0 | `wiki_` prefix, base units, `_total` counters, bounded labels; IDs stay out of labels |
| W-01 | [PostgreSQL 18 Row Security](https://www.postgresql.org/docs/18/ddl-rowsecurity.html) | 2026-11-30 | 18.7 | Restores and dumps use the administrator; a reader dump fails under RLS (TSK-0002) |
| W-04 | [Qdrant Ollama Embeddings](https://qdrant.tech/documentation/embeddings/ollama/) | 2026-11-30 | Ollama 0.40.19 | A changed model digest means a new generation and a full re-embed |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0005 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0005 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0005 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- PLANNED_OUTPUT: the Wiki OTLP receiver and its secret, and the app's metrics and health endpoints (Wiki app).
- Owner decision: RPO and RTO targets; the WAL archive timing and the synthetic drill are inputs, not targets.
- NOT_RUN until the app exists: a real restore of Wiki data and the live alert path from a real outage.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0022 | W22 | observation | Server A, 2026-11-30 | docker, Prometheus API, grep | Rule files, Alertmanager routes, Alloy log filter and receivers, `ollama_*` metric names and labels | 0 | PASS | As in Work Performed | true | - |
| E02 | AC-0022 | W22 | automated | Branch | Python 3 (.venv) | `.venv/bin/python -m unittest tests.validation.test_wiki_operations` | 0 | PASS | Rules use only contract metrics and bounded labels; no forbidden field or ID label; statuses match the retrieval contract | true | - |
| E03 | AC-0023 | W23 | automated | Branch, running Prometheus image `e04987641b57` | promtool | `promtool test rules` through `test_wiki_operations.WikiAlertRuleNativeTests` | 0 | PASS | Healthy silence, outage after 10 min and recovery, an intentional stop, a removed model, lost telemetry after reporting, an undeployed app, backlog, dead letter and error rate | true | - |
| E04 | AC-0024 | W24 | observation | Server A, 2026-11-30 | docker, psql, pgbackrest | `pg_stat_archiver`; `pgbackrest info --stanza=dev`; Restic include set | 0 | PASS | 370 archived, 0 failed; latest full 2026-11-28 and differential 2026-11-29; the pgBackRest repository is in the nightly set, Qdrant storage is not | true | - |
| E05 | AC-0025 | W25 | automated | Throwaway dev-pg and Qdrant containers | Python 3 (.venv), docker | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_wiki_operations.IsolatedRestoreDrillTests` | 1 | FAIL | `schema "llm_wiki" already exists`: the provisioned target already held the schema the dump creates | true | - |
| E06 | AC-0025 | W25 | automated | Same, dump with `--clean --if-exists` | Python 3 (.venv), docker | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_wiki_operations.IsolatedRestoreDrillTests` | 0 | PASS | Digest equal; repeated key refused; only chunks 1 and 2 regenerated; alias recreated; reader on the collection 403; 12.9 s. With the tombstone filter removed it fails with `[1, 2, 3] != [1, 2]` (RED); no container left | true | E05 |
| E07 | AC-0026 | W26 | observation | Server A, 2026-11-30 | free, nproc, nvidia-smi, df, uptime | Host CPU, memory, GPU, disk and load | 0 | PASS | As in the budget row | true | - |
| E08 | AC-0026 | W26 | automated | Branch on the live mount before reload | promtool | `docker exec prometheus promtool check rules /etc/prometheus/alert_rules/alert_rules.local.wiki.yml` | 0 | PASS | 8 rules found | true | - |
| E09 | AC-0026 | W26 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode language`, `--mode alignment`; `check-document-corpus-lifecycle.py`; `.venv/bin/python -m unittest tests.lib.gate.test_github_workflow_contract tests.lib.test_surface_ownership` | 0 | PASS | No violation; pinned optional count 37 | true | - |
| E10 | AC-0023 | W23 | automated | Branch, clean environment | Python 3 (.venv) | `ci_gate_adapters.py run-unittest` gate `leaf.compose-baseline-regressions` | 1 | FAIL | `test_every_alert_rule_links_an_existing_runbook`: the rules linked a README section instead of a Stage 05 runbook | true | - |
| E11 | AC-0023 | W23 | automated | Branch with RUN-0112 and repointed rules | Python 3 (.venv) | `ci_gate_adapters.py run-unittest` gate `leaf.compose-baseline-regressions` | 0 | PASS | Every Wiki rule links RUN-0112; promtool cases still pass; operations catalog PASS | true | E10 |
| E12 | AC-0026 | W26 | observation | Running Prometheus after the owner-approved reload, `main` `83fa55cf6` | Prometheus API | `POST /-/reload`; `prometheus_config_last_reload_successful`; `/api/v1/rules?type=alert` after the first evaluation | 0 | PASS | Reload successful (1); 23 alert groups loaded, `Wiki_dependencies` with 2 rules and `Wiki_app` with 6, all health ok and inactive (server B up, model present, app not deployed); no rule error in any group; no restart | true | - |

##### Resolution Links

E06 resolves E05; E11 resolves E10.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, approved SPEC-0274 and its Plan and accepted the criteria below in chat on 2026-11-30 as producer acceptance after the WIKI-07 rerun on `main` `bae840a57`; integration stays with TSK-0007.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0022 | accept | accepted | E01,E02 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0023 | accept | accepted | E03,E10,E11 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0024 | accept | accepted | E04 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0025 | accept | accepted | E05,E06 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0026 | accept | accepted | E07,E08,E09,E12 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The criteria are accepted. The items below stay open as owner or integration steps; TSK-0007 tracks them:

The approved Prometheus reload ran after the merge (E12). The owner approves and accepts AC-0022 to AC-0026 and sets the RPO and RTO targets.

#### Handoff

##### Promotion Receipt

`operations-contract.json`, `alert_rules.local.wiki.yml`, `wiki-alerts.test.yml`, RUN-0112 and `test_wiki_operations.py` hold the result.

##### Next Owner

The Wiki app for the metrics, spans, health endpoints and the OTLP export; WIKI-05 again for the Alloy receiver once its secret exists; @buenhyden for RPO and RTO targets; WIKI-07 for the live restore and alert runs.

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
