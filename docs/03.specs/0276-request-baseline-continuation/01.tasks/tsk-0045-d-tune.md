---
title: "D-TUNE Service Settings Task"
version: "0.7.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0045"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-06"
---

# D-TUNE Service Settings Task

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

Own AC-0049 and W48 in the [Spec](../spec.md) and [Plan](../plan.md): stage 1 of the v13 `docker/08_D-TUNE` prompt (T01 to T04). Stage 2 (T05 apply, T06 before/after comparison, T07 closure) follows the D-STORAGE t1 comparison and the owner's per-service approval. Since 2026-12-08 it also owns AC-0059 and W58: stage 2 for the v15 `docker/08_D-TUNE` prompt, which the owner entered in this chat.

##### Inputs and Authority

On 2026-12-06 (KST) the owner entered `prompts/docker/08_D-TUNE.md` of the v13 package in this chat, after being told that the D-STORAGE total budget is not fixed until the t1 comparison (2026-12-07 10:08 KST). In that prompt B is Linux .13 and A is Windows .22; identifiers keep their letters. Ownership: D-STORAGE host, disks, total budget and placement; D-UPGRADE versions and schema; D-OBS observation; D-TUNE per-service effective settings. Inputs reused, not re-collected: TSK-0042 E01 (service classification), TSK-0041 (storage inventory, host facts, SMART), TSK-0044 T03 (measurement contract) and the package `SERVICE_OPTIMIZATION_PLAN.csv` (93 rows) and `SEARCH_TUNING_INHERITED_REQUIREMENTS.md`.

#### Execution Log

##### Work Performed

###### T01 Population (HOME `main` `ef906eed8`, 2026-12-06 06:2x UTC)

- The package's 93 rows = the 90 services declared now + 5 no longer declared − 2 new one-off jobs. The 5: `opensearch`, `opensearch-dashboards`, `open_notebook`, `surrealdb` (moved to labs, AC-0042) and `crawl4ai-loopback` (retired in #1501; its container still runs until the post-t1 apply). The 2 new: `dev-pg-windows-reader-provision`, `mng-pg-windows-reader-provision` (AC-0043).
- Running: 64 declared root services plus `crawl4ai-loopback`. Declared and not running: 26, all one-off jobs, optional profiles or stopped (`neo4j`, `wiremock`, `pact-broker`, `flower`, `pushgateway`, provision and backup jobs); they are not promoted to always-on and need no tuning row beyond that disposition.
- The 5 `k3d-hyhome-*` containers belong to the owner's Kubernetes cluster outside this project and are out of scope.
- D-FIRE: the 7 Firecrawl services are the delivered D-FIRE stack (TSK-0034/0036); no component is reinstalled.

###### T02 Effective settings

- **Limits:** the rendered Compose (`docker compose --profile '*' config`, `.env.example`) and `docker inspect` agree for every running service: 0 differences in memory, CPU and PID limits. Precedence is template (`infra/common-optimizations.yml`, e.g. `resource-low` 0.50 CPU / 256 MiB) < service override < `${VAR:-default}` environment overrides (e.g. `CADVISOR_CPUS`). A `cpus`/`mem_limit` change needs a recreate.
- **PostgreSQL** (`pg_settings`, value and source):
  - `mng-pg`: shared_buffers 160 MiB (file), max_connections 100 (file), work_mem 4 MiB, random_page_cost 4, effective_io_concurrency 16 (defaults); 24 sessions.
  - `dev-pg`: shared_buffers 640 MiB, work_mem 8 MiB, max_wal_size 2 GiB (command line), **random_page_cost 1.1 and effective_io_concurrency 256 (config file)**, autovacuum_max_workers 10, timescaledb preloaded; 13 sessions.
  - `firecrawl-nuq-postgres`: shared_buffers 160 MiB, max_connections 60, checkpoint_timeout 15 min, **effective_io_concurrency 200 (config file)**, pg_cron; 9 sessions.
  - All three data directories are on the HDD (TSK-0041 inventory); 1.1 and 200–256 are solid-state values.
- **Valkey:** `dev-valkey` file `infra/04-data/dev-db/valkey/config/valkey.conf`: maxmemory 128 MB, `noeviction`, AOF `everysec`, RDB saves. `mng-valkey` and `firecrawl-redis` start from scripts; the exporters report maxmemory 128 MiB, AOF on, 0 evictions in the window, 3.6 and 1.1 MiB used, 46 and 1 clients.
- **Official basis** (package `TUNING_SOURCE_RECEIPTS.json`, not re-fetched in stage 1; re-fetched in "T02 Official basis re-fetched" below): Docker resource constraints (<https://docs.docker.com/engine/containers/resource_constraints/>), PostgreSQL 18 resource and planner settings (<https://www.postgresql.org/docs/18/runtime-config-resource.html>, <https://www.postgresql.org/docs/18/runtime-config-query.html>). The option names used here exist in the running versions (they are read from the live `pg_settings` and `docker inspect`).

###### T02 Official basis re-fetched (2026-12-06)

Fetched 2026-12-06 from the official pages; quoted sentence first, then what it means here.

| Option (decision) | Source and version | Sentence relied on | Result |
| --- | --- | --- | --- |
| Compose `deploy.resources.limits.cpus` (A) | <https://docs.docker.com/reference/compose-file/deploy/>; Docker Engine 29.10.1 | "cpus configures a limit or reservation for how much of the available CPU resources, as number of cores, a container can use." | Supports A |
| CFS quota behind `--cpus` (A) | <https://docs.docker.com/engine/containers/resource_constraints/> | "if the host machine has two CPUs and you set --cpus="1.5", the container is guaranteed at most one and a half of the CPUs. This is the equivalent of setting --cpu-period="100000" and --cpu-quota="150000"." | Supports A: the throttled seconds are CFS quota exhaustion |
| Erlang schedulers via `RABBITMQ_SERVER_ADDITIONAL_ERL_ARGS` `+S` (E) | <https://www.rabbitmq.com/docs/runtime>; image `rabbitmq:4.4.1-alpine`, OTP 29 | "By default the runtime will start one scheduler for one CPU core it detects. Starting with Erlang 23, this takes CPU quotas into account in containerized environments such as Docker and Kubernetes." and "The number of schedulers can be explicitly set using the +S flag." | **Contradicts E's premise.** Read-only check: `schedulers` 12, `schedulers_online` 1, dirty CPU 12/1 online. The quota is already honoured; `+S 1:1` would only trim idle threads. The likely throttling source is the health check `rabbitmq-diagnostics -q check_running` every 15 s, which starts a separate Erlang VM in the same cgroup (same pattern as the gates and `airflow-triggerer`). E is revised: stage 2 measures the health-check cost and compares a longer interval or a lighter check before any `+S` change |
| PostgreSQL 18 `random_page_cost` (B, C) | <https://www.postgresql.org/docs/18/runtime-config-query.html> | "The default is 4.0." and "Storage that has a higher random read cost relative to sequential, like magnetic disks, might also be better modeled with a higher value for random_page_cost." | Supports B/C on HDD: 4 (or higher), not 1.1 |
| PostgreSQL 18 `effective_io_concurrency` (B, C) | <https://www.postgresql.org/docs/18/runtime-config-resource.html> | "The allowed range is 1 to 1000, or 0 to disable issuance of asynchronous I/O requests. The default is 16. Higher values will have the most impact on higher latency storage where queries otherwise experience noticeable I/O stalls and on devices with high IOPs. Unnecessarily high values may increase I/O latency for all queries on the system." | **Contradicts the proposed HDD value 2.** PG 18 no longer ties the value to spindle count; its default is 16. Revised B/C: on HDD use the default 16 (drop 256 and 200), on SSD keep the current values |
| PostgreSQL 18 `maintenance_io_concurrency` (B, C) | same page | "Similar to effective_io_concurrency, but used for maintenance work that is done on behalf of many client sessions. The default is 16." | Leave at the default |
| Crawl4AI `page_timeout` (D) | <https://docs.crawl4ai.com/api/parameters/>; image `unclecode/crawl4ai:0.9.6` | "page_timeout int (60000 ms) Timeout for page navigation or JS steps. Increase for slow sites." | Consistent with D: the gate's own `static` page timeout (20 s) and deadline (30 s) are below the library default; D still waits for natural 504 samples |

###### T03 Baseline (read-only, 2026-12-06 04:32–06:22 UTC, 110 min)

The window starts when cAdvisor container metrics resumed (TSK-0044 E07) and falls inside the D-STORAGE measurement window; no load was generated.

- **Host:** CPU busy 42.8 %; IO pressure some 12.4 %, full 9.0 %; memory pressure 0; MemAvailable 13.6 GiB; swap used 3.9 GiB with 24 pages/s out and 4 pages/s in; HDD `sdb` utilisation 61 %, write await 46.5 ms, read await 19.3 ms; SSD `sda` utilisation 0.2 %.
- **Restarts:** `oauth2-proxy` 11, `gatus` 11, `kafbat-ui` 7, `firecrawl-api` 5, `kafka-exporter` 2 — all between 00:01 and 00:10 UTC during the engine restart (TSK-0042 E07), e.g. oauth2-proxy waiting for Keycloak's OIDC verifier; none since and no OOM kill.
- **Throttling with Python health probes:** the gates and egress proxies (`firecrawl-egress` 0.25 CPU 78 % of periods, 182 s; `firecrawl-gate` 28 %, 50 s; `searxng-gate`, `crawl4ai-gate`, `crawl4ai-egress` 35–61 %, about 50 s each) average under 0.012 CPU; their 30-second health probe starts a Python interpreter in the same cgroup, which accounts for the throttling, so it is not request-path evidence.
- **Not measured:** request latency p95/p99 per service and queue age (no series yet; the gate log metrics start after the post-t1 Alloy recreate), Firecrawl worker metrics (wait for D-OBS stage 2's metrics proxy), and load tests (forbidden before t1).

Per running service:

| Service | Limit MiB / CPU | Working set max MiB (%) | CPU 5 m peak | Throttled periods | Restarts | Decision | Basis |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `airflow-apiserver` | 2048 / 2.0 | 221 (10.8) | 0.007 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `airflow-dag-processor` | 2048 / 2.0 | 431 (21.0) | 0.632 | 0.089 | 0 | keep | keep: 8.9 % throttled periods at 2.0 CPU with 0.63 peak; no backlog signal |
| `airflow-scheduler` | 2048 / 2.0 | 255 (12.5) | 0.049 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `airflow-statsd-exporter` | 256 / 0.5 | 26 (10.1) | 0.009 | 0.004 | 0 | keep | working set and throttling inside the limits for the window |
| `airflow-triggerer` | 384 / 0.5 | 159 (41.4) | 0.095 | 0.228 | 0 | change (draft #1504) | CPU limit 0.50 → 1.00; 500 s throttled, caused by the 1-minute `airflow jobs check` probe |
| `airflow-worker` | 2048 / 2.0 | 456 (22.3) | 0.212 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `alertmanager` | 256 / 0.5 | 25 (9.7) | 0.005 | 0.011 | 0 | keep | working set and throttling inside the limits for the window |
| `alloy` | 512 / 1.0 | 227 (44.3) | 0.045 | 0.002 | 0 | keep | working set and throttling inside the limits for the window |
| `blog-ingestion` | 512 / 1.0 | 66 (12.9) | 0.006 | 0.144 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `cadvisor` | 1024 / 1.5 | 419 (40.9) | 0.112 | 0.105 | 0 | keep | 5.1 s average scrape under a 50 s timeout at a 1 m interval; 809 s throttled at 1.5 CPU |
| `crawl4ai` | 4096 / 2.0 | 195 (4.7) | 0.007 | 0.0 | 0 | proposed, stage 2 | `static` deadline 30 s vs observed 31.6–34.4 s crawls (three 504s on 12-05); a longer deadline is a design assumption until natural samples and the D-CLIENT budget confirm it |
| `crawl4ai-egress` | 256 / 0.5 | 22 (8.6) | 0.011 | 0.607 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `crawl4ai-gate` | 256 / 0.5 | 23 (9.0) | 0.011 | 0.355 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `crawl4ai-loopback` | 256 / 0.5 | 28 (11.1) | 0.011 | 0.613 | 0 | removal pending | retired in #1501; removed at the post-t1 apply |
| `dcgm-exporter` | 512 / 1.0 | 202 (39.5) | 0.011 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `dev-pg` | 2048 / 2.0 | 52 (2.5) | 0.019 | 0.0 | 0 | proposed, gated | HDD-resident but `random_page_cost=1.1` and `effective_io_concurrency=256` (SSD values, config file); set for the medium the D-STORAGE decision picks; never in the W2 TimescaleDB wave |
| `dev-pg-exporter` | 256 / 0.5 | 14 (5.3) | 0.007 | 0.115 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `dev-valkey` | 256 / 0.5 | 8 (3.0) | 0.006 | 0.013 | 0 | keep | working set and throttling inside the limits for the window |
| `dev-valkey-exporter` | 256 / 0.5 | 10 (3.9) | 0.002 | 0.14 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `dozzle` | 512 / 1.0 | 31 (6.1) | 0.028 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `firecrawl-api` | 2048 / 2.0 | 1091 (53.3) | 0.012 | 0.0 | 5 | keep limit; handoff | working set max 1 091/2 048 MiB (53 %); playwright served a static page in about 20 s — engine selection is D-FIRE |
| `firecrawl-egress` | 128 / 0.25 | 28 (21.8) | 0.011 | 0.784 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `firecrawl-gate` | 128 / 0.25 | 19 (14.7) | 0.004 | 0.279 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `firecrawl-nuq-postgres` | 1024 / 0.75 | 68 (6.6) | 0.021 | 0.003 | 0 | proposed, gated | HDD-resident with `effective_io_concurrency=200` (config file); same placement gate; 9 of 60 connections used |
| `firecrawl-playwright` | 1536 / 1.0 | 165 (10.7) | 0.003 | 0.001 | 0 | keep | working set and throttling inside the limits for the window |
| `firecrawl-rabbitmq` | 512 / 1.0 | 167 (32.5) | 0.093 | 0.141 | 0 | investigate, stage 2 | 240 s throttled at 1.0 CPU with 0.093 peak; Erlang scheduler count vs CPU quota unverified |
| `firecrawl-redis` | 256 / 0.5 | 5 (2.0) | 0.008 | 0.014 | 0 | keep | working set and throttling inside the limits for the window |
| `gatus` | 256 / 0.5 | 20 (7.8) | 0.003 | 0.024 | 11 | keep | working set and throttling inside the limits for the window |
| `grafana` | 1024 / 1.0 | 354 (34.5) | 0.02 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `kafbat-ui` | 512 / 1.0 | 292 (57.0) | 0.007 | 0.0 | 7 | keep, watch | working set max 292/512 MiB (57 %) |
| `kafka-1` | 2048 / 2.0 | 803 (39.2) | 0.072 | 0.015 | 0 | keep | working set and throttling inside the limits for the window |
| `kafka-exporter` | 256 / 0.5 | 15 (5.9) | 0.005 | 0.061 | 2 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `keycloak` | 2048 / 2.0 | 652 (31.9) | 0.01 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `loki` | 2048 / 2.0 | 219 (10.7) | 0.016 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `mailpit` | 512 / 1.0 | 11 (2.2) | 0.004 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `mlflow` | 1024 / 1.0 | 373 (36.4) | 0.009 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `mng-pg` | 512 / 1.0 | 115 (22.5) | 0.105 | 0.001 | 0 | keep | working set and throttling inside the limits for the window |
| `mng-pg-exporter` | 256 / 0.5 | 15 (5.7) | 0.007 | 0.122 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `mng-valkey` | 256 / 0.5 | 9 (3.6) | 0.008 | 0.009 | 0 | keep | working set and throttling inside the limits for the window |
| `mng-valkey-exporter` | 256 / 0.5 | 9 (3.5) | 0.003 | 0.144 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `n8n` | 2048 / 2.0 | 332 (16.2) | 0.01 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `n8n-sandbox-api` | 256 / 0.5 | 13 (5.0) | 0.004 | 0.045 | 0 | keep | working set and throttling inside the limits for the window |
| `n8n-sandbox-runner-1` | 4096 / 3.0 | 53 (1.3) | 0.007 | 0.0 | 1 | keep | working set and throttling inside the limits for the window |
| `n8n-task-runner-worker` | 256 / 0.5 | 7 (2.9) | 0.002 | 0.056 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `n8n-worker` | 2048 / 2.0 | 255 (12.5) | 0.005 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `node-exporter` | 256 / 0.5 | 37 (14.6) | 0.026 | 0.604 | 0 | change (draft #1504) | CPU limit 0.50 → 1.00; 236 s throttled, 1.28 s average scrape |
| `oauth2-proxy` | 512 / 1.0 | 16 (3.2) | 0.002 | 0.0 | 11 | keep | working set and throttling inside the limits for the window |
| `ollama-exporter` | 256 / 0.5 | 37 (14.6) | 0.002 | 0.033 | 0 | keep | working set and throttling inside the limits for the window |
| `openbao` | 512 / 1.0 | 61 (11.8) | 0.031 | 0.008 | 0 | keep | working set and throttling inside the limits for the window |
| `openbao-agent` | 512 / 1.0 | 39 (7.7) | 0.087 | 0.287 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `prometheus` | 2048 / 2.0 | 1437 (70.2) | 0.064 | 0.0 | 0 | keep, watch | working set max 1 437/2 048 MiB (70 %), 155 k head series |
| `pyroscope` | 512 / 1.0 | 136 (26.5) | 0.022 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `qdrant` | 512 / 1.0 | 29 (5.6) | 0.004 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `redisinsight` | 512 / 1.0 | 118 (23.1) | 0.002 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `registry` | 512 / 1.0 | 27 (5.3) | 0.002 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `searxng` | 512 / 1.0 | 140 (27.3) | 0.011 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `searxng-gate` | 256 / 0.5 | 26 (10.0) | 0.011 | 0.364 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `seaweedfs-filer` | 512 / 1.0 | 215 (42.0) | 0.011 | 0.001 | 0 | keep | working set and throttling inside the limits for the window |
| `seaweedfs-master` | 512 / 1.0 | 34 (6.7) | 0.006 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `seaweedfs-s3` | 512 / 1.0 | 68 (13.3) | 0.013 | 0.001 | 0 | keep | working set and throttling inside the limits for the window |
| `seaweedfs-volume` | 2048 / 2.0 | 78 (3.8) | 0.006 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `storybook` | 256 / 0.5 | 9 (3.6) | 0.002 | 0.056 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `storybook-mcp` | 256 / 0.5 | 28 (10.9) | 0.002 | 0.061 | 0 | keep | keep: throttling comes from the 30 s Python health probe starting an interpreter in the same cgroup, not from request load |
| `tempo` | 2048 / 2.0 | 355 (17.3) | 0.019 | 0.0 | 0 | keep | working set and throttling inside the limits for the window |
| `traefik` | 512 / 1.0 | 60 (11.7) | 0.016 | 0.004 | 0 | keep | working set and throttling inside the limits for the window |

###### T04 Decisions

- **Draft source PR #1504** (`72764ada0`, plus `1353f57fe`, a hash-only `ledger_rebind --write` of the 21 SEC01 ledger rows and two include inputs that the Compose edit changed — CI `test_update_gates` had failed on those hashes; not merged): `airflow-triggerer` and `node-exporter` CPU limit 0.50 → 1.00, reservations unchanged; apply by recreating each after approval; rollback by removing the line.
- **Gated proposals:**
  - `dev-pg` and `firecrawl-nuq-postgres`: set `random_page_cost` and `effective_io_concurrency` for the medium D-STORAGE chooses (HDD: 4 and the PG 18 default 16 — revised from 2 by the official basis above; SSD: keep). Both are reload-level settings in the config files. `dev-pg` never shares a wave with its W2 TimescaleDB change.
  - `crawl4ai`: the `static` deadline (30 s) against observed 31.6–34.4 s crawls; a longer value is a design assumption, decided with natural samples from the new gate 504 line and the D-CLIENT time budget.
- **Investigate in stage 2:** `firecrawl-rabbitmq` throttling at 1.0 CPU. The official basis shows the scheduler count already follows the quota (1 online); measure the 15 s `rabbitmq-diagnostics` health-check cost first (decision E revised).
- **Keep with watch:** `prometheus` (70 % of its memory limit) and `kafbat-ui` (57 %).
- **Handoffs:** swap behaviour on the SSD (swappiness 60, steady swap-out with 13.6 GiB available) to D-STORAGE; cold-start restart storms to the cold-start runbook owner (RUN-0098); Firecrawl engine selection (playwright for static pages, about 20 s) to D-FIRE; request-latency and queue-age series to D-OBS.

Inherited search conditions (`SEARCH_TUNING_INHERITED_REQUIREMENTS.md`):

| Condition | Current implementation | Stage 1 state |
| --- | --- | --- |
| Resources and load (historical 5.5 GiB / 5 CPU, worker/page 1) | Firecrawl limits as declared; `firecrawl-api` working set max 1 091/2 048 MiB | measured idle only; load profiles are stage 2 |
| NuQ PostgreSQL, queue, broker | NuQ settings above; Valkey `noeviction` + AOF; RabbitMQ watermark not yet read | NuQ read; RabbitMQ watermark and disk alarm in stage 2 |
| Deadlines and cancellation | gate deadlines per op (search 12, scrape 75, map 35, crawl 15, status 10 s); client-close logging merged (#1499), not applied | apply after t1; then measure cancel and resource return |
| Cache and ledger | Firecrawl gate keeps no cache; ledger only for crawl jobs | keep; D-CLIENT owns the Tavily/Parallel ledger |
| Access limits and 429 | SearXNG 15/min with per-user shares (TSK-0043); `Retry-After` and `waited_ms` logged | keep; watch the upstream-rate-limited share for 7 days |
| Observation | gate log metrics in Alloy (#1497) | live after the post-t1 Alloy recreate |
| Closure | before/after under the same load | stage 2 |

###### Stage 2 (v15, 2026-12-08)

- **RabbitMQ throttling, root cause:** `firecrawl-rabbitmq` was throttled 69,329 periods in 24 h while idle at 333 CPU-s/h. One `rabbitmq-diagnostics -q check_running` costs 1,426–1,591 ms of CPU (cgroup `usage_usec` before and after, three runs), because each run boots an Erlang VM; at 15 s that is the whole observed load. A throwaway broker (same image, 1 CPU, no network) showed `+S 1:1` takes the server from 12 to 1 schedulers (1 online as before, watermark unchanged at 320 MiB, about 15 MiB less memory); the same flag for the CLI (`RABBITMQ_CTL_ERL_ARGS`) cuts a check to about 1,290 ms. Decision (owner: "60 s interval, same check"): both flags, `interval` 60 s, `retries` 3 (unhealthy in about 3 min instead of 90 s), `start_period` 60 s with `start_interval` 5 s so startup is not slower (Docker Engine 29.10.1 supports it). The check itself stays a full application check.
- **NuQ PostgreSQL:** `random_page_cost=4` and `effective_io_concurrency=16` for the HDD (D-STORAGE KEEP). They are `-c` arguments of the Compose `command`, so applying them is a recreate, not a reload (the stage 1 note said reload).
- **Admission budget (D-OBS handoff, TSK-0044 E28):** a full HOME `compose-start` was refused at 10.2 of 10.0 CPUs. `airflow-dag-processor` reserved 2.0 CPU (owner decision 2026-11-06, a 1.65 CPU parse peak) against a 7-day maximum of 0.67 CPU (5-minute rate); the next largest gaps are 0.1–0.4. Decision (owner: "Reserve 1.0, keep the limit"): reservation 1.0, CPU limit unchanged. The reservation counts for admission at once (the rendered model), so a full start now sums to 9.20 of 10.0 CPUs and 25.4 of 27.3 GiB with every UI running.
- **Airflow health checks, root cause of the triggerer throttling:** `airflow-triggerer` was throttled in 1,421 of 20,452 periods in an hour although its busiest minute in 6 h was 0.15 CPU. One `airflow jobs check` costs 4.3–4.5 CPU-s (cgroup `usage_usec`), and in an idle 60 s window the triggerer used 5.48 CPU-s, so the 60 s check is about 87 % of its CPU (305 CPU-s/h). The dag-processor runs the same check (about 12 % of its 2,226 CPU-s/h); the worker's `celery inspect ping` costs 5.6–6.5 CPU-s every 15 s, most of its 713 CPU-s/h. The scheduler and API server use HTTP `/health` and cost nothing; Airflow 3.4.0 has no such endpoint for the other three. Decision (owner: "Worker 120 s, others 300 s"): the same checks, worker every 120 s with 3 retries (unhealthy after about 6 min), triggerer and dag-processor every 300 s with 2 retries (about 10 min), `start_period` 120 s with `start_interval` 5 s so startup is not slower.
- **`node-exporter` throttling, root cause:** at its 1.0 CPU limit it averages about 2 % of a CPU (2,657 CPU-s in 33.8 h) but was throttled in 15,563 of 57,287 active periods, because a scrape (every 30 s, about 0.78 s) runs all collectors at once. The largest is `netclass` (about 0.5 s in production, 0.27 s alone), which reads sysfs attributes for each of 260 interfaces, 193 of them Docker `veth` devices that the dashboards already filter out (`device!~"(veth|azv|lxc).*"`) and no alert uses. A temporary second exporter inside the running container (loopback port, `netclass` and `netdev` only, stopped after) measured: netlink alone 0.04–0.065 s, `veth` excluded 0.055–0.08 s, both 0.017–0.031 s; `node_network_*` series 9,359 → 2,411 with `veth` excluded, and netlink emits the same metric names and values as sysfs. Decision (owner: "Approve: netlink + veth excluded"): `--collector.netclass.netlink`, and `^veth.*$` excluded from `netclass` and `netdev`. `processes` (about 0.5 s) stays: dashboards use `node_processes_*`.
- **Crawl4AI `static` deadline, root cause:** the one natural 504 since the gate restart (`hermes`, `static`, 2026-12-08 07:05 KST, `elapsed_ms=30365`) was browser start-up, not the crawl: the crawler began a new browser at 22:05:13Z and had it at 22:06:24Z (71 s), after which the page hit its own 20 s navigation timeout. Every cold start since 2026-12-03 (15 failures in 12 starts) first launches full Chromium, which dies at once because its crash handler needs a database under `~/.config` on the read-only root (`chrome_crashpad_handler: --database is required`, SIGTRAP); the crawler then falls back to `chrome-headless-shell`. That failed attempt took 0.7–2.4 s on an idle host and 25–39 s at 07:00 KST, and the whole start 38–71 s: Docker's data root is on the rotational `sdb`, so after idle the 414 MiB and 282 MiB browser binaries are read cold (a full Chromium launch with `XDG_CONFIG_HOME` writable took 52 s cold and 0.39 s warm). The always-on default browser never served a request (0 "Using permanent browser" lines): 0.9.6 `/crawl` builds `BrowserConfig()` defaults while that browser carries `config.yml` `text_mode` and `extra_args`, and an untrusted request may not send `extra_args` (`UntrustedConfigError`), so the gate cannot reach it and the earlier gate comment was wrong. Decision (owner: "Writable ~/.config, keep 30 s"): tmpfs `/home/appuser/.config` so full Chromium starts on the first try (behaviour change: full Chromium instead of headless-shell, as upstream intends), the `static` deadline stays 30 s, the comment is corrected, and the remaining cold read of the HDD goes to D-STORAGE.
- **Apply (owner 2026-12-09: "D-TUNE 적용 승인"):** the seven recreates run from one script, one service at a time in this order: `node-exporter`, `firecrawl-rabbitmq`, `firecrawl-nuq-postgres`, `airflow-worker`, `airflow-triggerer`, `airflow-dag-processor`, `crawl4ai`. Before each, the script checks the window (02:45–03:50 KST, so a run cannot reach the 03:59 backup) and that the service is idle: RabbitMQ messages plus unacked 0 and no queued, active or backlog NuQ job for Firecrawl; no running, queued or deferred `task_instance` for Airflow; no gate request in the last 120 s for Crawl4AI. It stops on the first failed check or on a container not healthy within 300 s. The run on 2026-12-09 did not start (the script was not executable, and the window had passed); it is scheduled for 2026-12-10 02:46 KST. Baseline (E17), throttled periods in 24 h and CPU-s/h: `firecrawl-rabbitmq` 69,476 / 335, `airflow-dag-processor` 48,803 / 2,225, `airflow-triggerer` 33,296 / 310, `node-exporter` 11,258 / 81, `firecrawl-nuq-postgres` 1,593 / 75, `airflow-worker` 18 / 718, `crawl4ai` 7 / 26.
- **Still open:** The `dev-pg` planner values wait for W2 (#1496 edits the same Compose file). The load profiles and the before/after comparison (T03 load, T06) remain.

###### 24-hour comparison after the seven recreates (2026-12-11 03:00 KST)

Read-only Prometheus comparison against the E17 baseline, each window from the container's last start and at most 24 h (E19). `airflow-worker` and `airflow-triggerer` were recreated again at 09:53–09:55 KST by TSK-0053 E36, so their window is 17.1 h and their 24-hour figures are pro rata.

- `firecrawl-rabbitmq`: throttled periods 69,476 to 15,078 (−78 %), CPU 335 to 83 s/h (−75 %); the single scheduler `+S 1:1` holds.
- `node-exporter`: 11,258 to 3,795 (−66 %), 81 to 48 s/h; the processes collector change (#1606) is measured separately.
- `airflow-triggerer`: 33,296 to about 4,460 per 24 h (−87 %), 310 to 122 s/h; `airflow-worker` 18 to 10, 718 to 119 s/h.
- `firecrawl-nuq-postgres` 1,593 to 1,680 and `crawl4ai` 7 to 0: no change of note.
- `airflow-dag-processor`: 48,803 to 39,375 (−19 %), 2,225 to 2,057 s/h (−8 %). The five-minute health interval did not remove its load; DAG parsing itself is the cost and stays open for a measured change (parse interval or file processes) under its own approval.

Natural cold start, bounded load and the n8n worker limit stay open, as do the Pyroscope flush (#1594) and the node-exporter collector (#1606) as separate measured changes.

###### v19 D-TUNE read-only findings (2026-12-11)

v19 prompt 09; the seven recreates and the 24-hour comparison above are reused (E20).

- T05 n8n: the running worker (`hyhome/n8n:2.49.7-local`, `command: worker`) logs `Concurrency: 10`, the CLI default; neither `--concurrency` nor `N8N_CONCURRENCY_PRODUCTION_LIMIT` is set. The runner's `N8N_RUNNERS_MAX_CONCURRENCY=1` bounds only Code-node tasks (task timeout 300 s), so up to ten workflows can run while their Code steps queue at one runner slot; runner 1 is not a workflow limit. An explicit worker limit is the recommendation, set after W3: the 3.4.4 worker source must show the same contract first, and the delivery and search flows change the load. Code writers stay D-N8N and D-DELIVERY.
- T02 journald (systemd 255): only `ForwardToSyslog=yes` is set (rsyslog inactive, so no second disk copy is shown); sync interval, storage and size limits are defaults. Nothing is weakened without evidence; the processes-collector denials leave with #1606 after W2/W1b.
- T03 SearXNG time: the search policy gives the SearXNG step 12 s and the gate allows 15 s. This is an intended difference: the gate also serves consumers outside the 50 s pipeline, and policy callers cancel at 12 s on their side; neither value changes. Quality and throughput sets (relevance, p50/p95, engine failures, 429) need an agreed public query set and window.
- T04: the Crawl4AI `~/.config` tmpfs (E18) waits for a natural cold start to show the crashpad result; no cache drop or forced recreate is done to provoke it. Bounded multi-page Firecrawl load waits for its own window.

###### v20 D-TUNE: Crawl4AI timeouts and the SearXNG n8n share (2026-12-11)

The two Crawl4AI 504s of TSK-0048 E18 (static, 30 s gate deadline, 08:34–08:37 KST) are broken down from the gate and Crawl4AI logs and Prometheus (E21). Egress is not the cause: three proxied fetches of the same public page from the Crawl4AI container took 0.35–0.47 s. The time was in the browser: the first request waited about 91 s for a new cold-pool browser and each fetch then took 43–46 s, although the static profile sets `page_timeout` 20 s with `domcontentloaded`. At that time the HDD `sdb` was 98.9 % busy and the host spent 25 % of the time fully stalled on IO; the Docker data root, and so the browser's image layers, is on that HDD. The same request at 12:16 KST, with `sdb` at 61.5 % and full stall at 8 %, completed in about 2 s including a new browser (gate 200). The slowness therefore follows host IO contention, not the deadline or the profile. Both crawls also ran to completion after the gate had answered 504, so cancellation does not reach Crawl4AI and the work is not reclaimed.

Handed on, without raising the 30 s deadline: D-STORAGE, a narrow placement review of the Crawl4AI browser layers or cache off the saturated HDD, measured in its next window; D-TUNE, scheduling the morning IO-heavy jobs apart from interactive crawling and checking whether `page_timeout` covers browser start; the gate's cancellation gap stays recorded until a supported cancel path is confirmed on the installed Crawl4AI 0.9.6.

SearXNG: the gate has no `n8n` share. An unknown Basic user falls back to the OpenClaw share (4 a minute, burst 2, concurrency 1) in its own bucket under the global 15 a minute, not 6 a minute as TSK-0046 said; that line is corrected. The owner chose on 2026-12-11 an explicit `n8n` share equal to the fallback (4 a minute, burst 2, concurrency 1, own bucket); `searxng_gate.py` names it and a test pins it (RED before, 27 tests GREEN after). It applies with the next `searxng-gate` recreate, planned for the 2026-12-12 04:35 KST window. The SearXNG README no longer calls Hermes a host process.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0045 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0045 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0045 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- **Wait:** the D-STORAGE t1 comparison (after 2026-12-07 10:08 KST) and its placement decision.
- **Owner approval per service:** merging and applying draft #1504; each gated proposal.
- **Wave rule:** no service is tuned in the same wave as its D-UPGRADE version change.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0049 | W48 | observation | HOME `main` `ef906eed8`, 2026-12-06 06:2x UTC | docker CLI, docker compose | `docker compose --env-file .env.example --profile '*' config --services`; `docker ps`; join with the package plan | 0 | PASS | 90 declared, 64 + 1 running, 93-row reconciliation in T01 | true | - |
| E02 | AC-0049 | W48 | observation | Same | docker compose, docker inspect | rendered `config --format json` limits vs `docker inspect` HostConfig | 0 | PASS | 0 differences | true | - |
| E03 | AC-0049 | W48 | observation | 2026-12-06 04:32–06:22 UTC | Prometheus query API (cAdvisor, node-exporter, pg and valkey exporters), `pg_settings` | `max_over_time` working set, CPU rate, CFS throttled periods and seconds, PSI, disk await, swap, exporter gauges; `select … from pg_settings` | 0 | PASS | T03 table and host lines | true | - |
| E04 | AC-0049 | W48 | automated | Draft branch `feat/d-tune-stage1` `72764ada0` | Python 3.12 unittest, compose validation, hardening | `bash scripts/validation/validate-docker-compose.sh`; `bash scripts/hardening/check-all-hardening.sh`; `python -m unittest tests.validation.test_compose_baseline_gates tests.validation.test_p09_compose_controls tests.validation.test_root_resource_contract` | 0 | PASS | 60 selections, 288 services; hardening all passed; 173 tests OK (29 skipped); after the rebind `tests.lib.supply_chain.test_update_gates` 43 OK | true | - |
| E05 | AC-0049 | W48 | observation | Official docs fetched 2026-12-06; `firecrawl-rabbitmq` read-only | curl, `rabbitmqctl eval` (`erlang:system_info/1`) | fetch of the five pages in "T02 Official basis re-fetched"; `rabbitmqctl eval 'erlang:system_info(schedulers_online)'` | 0 | PASS | A and the HDD `random_page_cost` confirmed; E premise and the HDD `effective_io_concurrency` value 2 revised; schedulers 12, online 1, OTP 29 | false | - |
| E06 | AC-0049 | W48 | observation | HOME, 2026-12-07, after the owner-approved merge of #1504 (`33b41fb55`) | docker CLI | `docker compose up -d --no-deps airflow-triggerer node-exporter`; `docker inspect` HostConfig.NanoCpus of both | 0 | PASS | Both recreated 03:14:12Z, NanoCpus 1000000000 for both, both healthy. Throttling over the next hour is not yet observed | false | - |
| E07 | AC-0059 | W58 | observation | HOME, 2026-12-08 19:4x–20:0x KST, read-only | Prometheus (cAdvisor), `docker exec` cgroup `cpu.stat`, the running health-check command | `increase(container_cpu_cfs_throttled_periods_total[24h])`; `usage_usec` around three `rabbitmq-diagnostics -q check_running` runs | 0 | PASS | Throttled periods 24 h: `firecrawl-rabbitmq` 69,329, `airflow-triggerer` 32,935, `node-exporter` 11,101; RabbitMQ 333 CPU-s/h; one check 1,426–1,591 ms CPU | true | - |
| E08 | AC-0059 | W58 | observation | Throwaway `rabbitmq:4.4.1-alpine@sha256:c71e1fed…`, `--network none`, 1 CPU, dummy secret | docker, `rabbitmqctl eval`, cgroup `cpu.stat` | schedulers with and without `RABBITMQ_SERVER_ADDITIONAL_ERL_ARGS=+S 1:1`; check cost with and without `RABBITMQ_CTL_ERL_ARGS=+S 1:1` | 0 | PASS | Server 12/1 → 1/1 schedulers, watermark 335544320 both; check 1,594 → 1,286 ms CPU; `ping` 1,317 ms; containers removed | true | - |
| E09 | AC-0059 | W58 | observation | HOME, read-only, 7-day window | Prometheus, the repository admission model (`lab.render`, `footprint`, `execution_admission._observed`) | reservation against 7-day p95 and maximum 5-minute CPU; the full-start sum recomputed without a claim | 0 | PASS | `airflow-dag-processor` 2.0 reserved vs 0.67 max; full HOME start 10.2 → 9.20 of 10.0 CPUs with the source change, memory 25.4 of 27.3 GiB | true | - |
| E10 | AC-0059 | W58 | automated | Branch `feat/d-tune-stage2` from `22be8e341`; tests written first and run RED | Python 3.12 (.venv) unittest, compose validation, hardening, `sync-update-ledger.sh --write`, operations catalog, tech-stack check | `python -m unittest tests.validation.test_compose_baseline_gates`; `bash scripts/validation/validate-docker-compose.sh`; `bash scripts/hardening/check-all-hardening.sh` | 0 | PASS | `DTuneStageTwoTests` 3 tests; ledger re-bound 16 rows for the two Compose files; inventory rows for `airflow-dag-processor` (Resources) and `firecrawl-rabbitmq` (Env) refreshed | true | - |
| E11 | AC-0059 | W58 | observation | HOME, 2026-12-08 19:58–20:1x KST, read-only | Prometheus (cAdvisor), `docker exec` cgroup `cpu.stat`, each service's own health-check command | throttled and total periods over 1 h; `usage_usec` around two runs of each check; an idle 60 s window | 0 | PASS | Triggerer 1,421/20,452 periods, max 1-minute 0.15 CPU, check 4,304–4,494 ms CPU, 5,480 ms in 60 s idle; worker ping 5,594–6,466 ms CPU at 15 s; CPU-s/h: dag-processor 2,226, worker 713, triggerer 305, scheduler 166, apiserver 24 | true | - |
| E12 | AC-0059 | W58 | automated | Branch `perf/airflow-health-check-cost` from `67812b947`; the existing interval test updated first and run RED | Python 3.12 (.venv) unittest, compose validation, hardening, `sync-update-ledger.sh --write`, operations catalog | `python -m unittest tests.validation.test_compose_baseline_gates` | 0 | PASS | Worker 120 s / 3, triggerer and dag-processor 300 s / 2, `start_interval` 5 s; ledger re-bound 8 rows | true | - |
| E13 | AC-0059 | W58 | observation | HOME, 2026-12-08 22:00 KST, read-only on configuration; temporary loopback exporter processes inside `node-exporter`, stopped after | cgroup `cpu.stat`, `/metrics` collector durations, `scrape_duration_seconds`, a second `node_exporter` with `--collector.disable-defaults` | four variants of `netclass`/`netdev` flags, three to six scrapes each; metric-name diff sysfs vs netlink | 0 | PASS | `netclass` 0.25–0.30 s → 0.017–0.031 s with netlink and `veth` excluded; series 9,359 → 2,411; identical metric names; afterwards only the production process runs | true | - |
| E14 | AC-0059 | W58 | automated | Branch `perf/node-exporter-netclass` from `2e901698f`; test written first, RED without the Compose change | Python 3.12 unittest, compose validation, hardening, `sync-update-ledger.sh --write`, operations catalog, supply-chain check | `python3 -m unittest tests.validation.test_compose_baseline_gates.DTuneStageTwoTests` | 0 | PASS | 4 tests; ledger re-bound 13 rows; all four infra gates pass | true | - |
| E15 | AC-0059 | W58 | observation | HOME, 2026-12-08 22:3x KST; one-off Python processes inside `crawl4ai` (Playwright launch, `BrowserConfig` signature), four empty test directories removed after | `docker logs` of `crawl4ai-gate` and `crawl4ai`, Playwright 0.9.6 image, `crawler_pool._sig` | full Chromium launch with and without `XDG_CONFIG_HOME`; `_sig` of the default and `/crawl` configs; `BrowserConfig.load` with `extra_args` | 0 | PASS | Gate since restart: 2 × 200, 4 × 401, 1 × 504; crash `--database is required` without a writable config home, launch OK with it (52 s cold, 0.39 s warm); signatures differ in `text_mode` and `extra_args`; `extra_args` refused as untrusted | true | - |
| E16 | AC-0059 | W58 | automated | Branch `fix/crawl4ai-chromium-config` from `3fd438926`; test written first, RED without the Compose change | Python 3.12 unittest, compose validation, hardening, `sync-update-ledger.sh --write`, operations catalog, supply-chain check, markdownlint | `python3 -m unittest tests.validation.test_compose_baseline_gates tests.validation.test_crawl4ai_gate tests.validation.test_crawl4ai_egress` | 0 | PASS | `DTuneStageTwoTests` 5 tests; ledger re-bound 3 rows; all infra gates pass | true | - |
| E17 | AC-0059 | W58 | observation | HOME `main` `aa6b94b78`, 2026-12-09 00:36–00:38 KST, read-only | `rabbitmqctl list_queues`, `psql` on NuQ, SQLAlchemy in `airflow-scheduler`, `docker logs crawl4ai-gate`, docker compose, Prometheus (cAdvisor, `sum by (name)`) | `docker compose up --dry-run -d --no-deps` for the seven services; `increase(container_cpu_cfs_throttled_periods_total[24h])`; 6 h average CPU-s/h | 0 | PASS | All idle checks pass; the dry run recreates exactly the seven and running containers keep their start times; baseline in "Apply" under Stage 2. Pre-apply only: no recreate yet | true | - |
| E18 | AC-0059 | W58 | observation | HOME `main` `2bd527921`, the owner-approved apply script run at 2026-12-10 02:46:18–02:57:15 KST (scheduled 2026-12-09), one service at a time in the planned order | bash, docker compose, docker inspect, `rabbitmqctl eval` | `d-tune-apply.sh` (scratch); per-service `docker inspect` of start time, health, restart count, command, health interval and tmpfs | 0 | PASS | All seven recreated and healthy, restarts 0; each idle check passed before its recreate (Firecrawl queue 0 and NuQ jobs 0, Airflow active tasks 0, Crawl4AI gate requests in 120 s 0); the local `firecrawl-nuq-postgres` and Airflow images rebuilt from cache only. Live settings: RabbitMQ `+S 1:1` with 1 scheduler online; node-exporter `--collector.netclass.netlink` and `ignored-devices=^veth.*$`; Airflow health intervals worker 2 m, triggerer 5 m, dag-processor 5 m; Crawl4AI `/home/appuser/.config` tmpfs. The log's last line `exit=` is empty because that shell did not keep `PIPESTATUS`, but the script reached `DONE`. Still open: the Crawl4AI cold start on the next natural request, and throttled periods and CPU-s/h after 24 h against E17 | true | - |
| E19 | AC-0059 | W58 | observation | HOME `main` `b92ea5a5c`, 2026-12-11 03:00 KST, read-only; each window from the container start (24 h, or 17.1 h for `airflow-worker` and `airflow-triggerer`) | Prometheus (cAdvisor), docker inspect | `sum(increase(container_cpu_cfs_throttled_periods_total{name=...}[w]))`; `sum(rate(container_cpu_usage_seconds_total{name=...}[w]))*3600`; start time and restart count | 0 | PASS | Restarts 0 for all seven. Throttled periods and CPU-s/h: rabbitmq 15,078 / 83, node-exporter 3,795 / 48, nuq-postgres 1,680 / 74, airflow-worker 10 / 119, airflow-triggerer 3,179 / 122 (17.1 h), airflow-dag-processor 39,375 / 2,057, crawl4ai 0 / 23 | true | - |
| E20 | AC-0059 | W58 | observation | HOME, 2026-12-11 07:4x KST, read-only | docker logs and inspect, systemd-analyze | `docker logs n8n-worker` (concurrency line); worker environment names (values of secrets not read); `systemd-analyze cat-config systemd/journald.conf` | 0 | PASS | Worker concurrency 10 (default), no production limit set, runner limit 1 applies to Code tasks only; journald sets only `ForwardToSyslog=yes` | true | - |
| E21 | AC-0059 | W58 | observation | Linux .13, 2026-12-11 12:14–12:20 KST; consumer `claude-b`, public fixture, no cloud fallback | docker logs, `docker exec` urllib through the egress proxy, Prometheus query API, `agent-service-call.py` | Gate and Crawl4AI logs 08:30–08:40 KST; three proxied fetches; one `crawl4ai crawl` static; `node_pressure_io_*` and `node_disk_io_time_seconds_total` at 08:36 and 12:16 KST | 0 | PASS | 08:34: cold browser about 91 s, fetch 43–46 s, both finished after the 504; proxy 0.35–0.47 s; 12:16: crawl about 2 s, gate 200 (`a26cf2bf…`); `sdb` busy 98.9 % vs 61.5 %, IO full stall 25 % vs 8 %; Docker data root on `sdb` | true | - |

##### Resolution Links

None: no earlier non-PASS row.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0049 | accept | accepted | E01,E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0059 | accept | accepted | E07,E08,E09,E10,E11,E12 | #remaining-conditions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- 2026-12-10 (v18 priority): the 24-hour comparison after the E18 apply uses **each service's own last restart or counter reset** as its window start. The 09:50–09:55 KST HOME recreate (Prometheus, the Airflow apiserver, triggerer, scheduler and worker; TSK-0053 E36) breaks the window that began at 02:57 for those services; averages of counter ratios are not reported as p95 or p99.
- 2026-12-10 (v18 priority): a service's version change and its settings change never share one step. The Pyroscope flush change (#1594, `-segment-writer.segment-duration=10s`, `-async-ingest=true`) waits until W1b's Pyroscope 2.5.1 is applied and a 2.5.1 baseline of its sdb writes and IOPS exists, then gets its own window and comparison.
- 2026-12-06: the owner accepted AC-0049 (stage 1) in this chat ("AC-0049(D-TUNE 1단계) 수용").
- 2026-12-06: the owner decided that the gated proposals (`dev-pg` and `firecrawl-nuq-postgres` `random_page_cost` / `effective_io_concurrency`, and the Crawl4AI `static` deadline) proceed only after the D-STORAGE placement decision, which follows the t1 comparison after 2026-12-07 10:08 KST.
- 2026-12-06: the owner adopted the recommendations ("a는 권장안대로, E, F, J, K, L: 권장안대로 진행"):
  - (A) draft #1504 (`airflow-triggerer` and `node-exporter` CPU 0.50 → 1.00) merges after the D-STORAGE t1 comparison, with the update ledger rebound on the current `main`, and is applied per service in a wave that never overlaps a D-UPGRADE change of the same service.
  - (E) `firecrawl-rabbitmq`: match the Erlang schedulers to the 1.0 CPU limit with `+S 1:1` through `RABBITMQ_SERVER_ADDITIONAL_ERL_ARGS`; verify in a throwaway container in stage 2, then apply with owner approval.
- Stage 2 after t1: merge and apply #1504 per service with approval; decide the gated proposals; measure load profiles (normal, limited concurrency, large response, queue saturation) and request latency; before/after comparison; closure.
- 2026-12-07: the CPU raise is live (E06). airflow-triggerer had an unplanned restart at 2026-12-06T16:03:12Z: no OOM, and its log was silent from 15:55:43Z. Watch whether it recurs at 1.0 CPU.
- 2026-12-07: the D-STORAGE placement decision is KEEP on HDD (TSK-0041), so proposals 3 and 4 proceed with the HDD values `random_page_cost` 4 and `effective_io_concurrency` 16.
- 2026-12-08 (stage 2, AC-0059): after this source merges, three applies, each with owner approval and after the D-STORAGE t1 window (2026-12-09 02:45 KST): `firecrawl-rabbitmq` recreate (Firecrawl queue drained first), `firecrawl-nuq-postgres` recreate (no running Firecrawl job), and nothing for `airflow-dag-processor` for its reservation (it only counts for admission). The Airflow health-check intervals apply with a recreate of `airflow-worker`, `airflow-triggerer` and `airflow-dag-processor`, one at a time with no running task (also owner approval after the t1 window). The `node-exporter` collector flags apply with a recreate of `node-exporter` (owner approval; a gap of one or two scrapes). The Crawl4AI `~/.config` tmpfs applies with a recreate of `crawl4ai` when no crawl is in flight (owner approval); then confirm no "Full Chromium failed" line on the next cold start. Rollback: revert the source and recreate. Then measure the throttling and the planner effect against E07 and E09.
- 2026-12-15: the owner, @buenhyden, accepted AC-0059 in chat on 2026-12-15 (accepted in chat on 2026-12-15); the open items above stay with their named owners. Every Work Unit assigned to this Task has PASS evidence and each criterion it decides is accepted, so the Task is completed.

#### Handoff

##### Promotion Receipt

The T01 reconciliation, the declared-vs-running comparison, the 110-minute baseline, the per-service decision table and draft PR #1504.

##### Next Owner

@buenhyden for AC-0049 and the stage 2 approvals; D-STORAGE (swap, placement for the PostgreSQL planner settings), D-FIRE (engine selection), D-OBS (latency and queue-age series), the cold-start runbook owner (restart storms).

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
