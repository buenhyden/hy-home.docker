---
title: "D-OBS Search Observation Task"
version: "0.8.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0044"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-06"
---

# D-OBS Search Observation Task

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

Own AC-0048 and W47 in the [Spec](../spec.md) and [Plan](../plan.md): stage 1 of the v13 `docker/07_D-OBS` prompt for the SearXNG, Firecrawl and Crawl4AI observation surface. Since 2026-12-08 it also owns AC-0058 and W57: the research pipeline protections the owner approved after the pipeline analysis ("Both #1 and #3 (Recommended)" when asked to widen D-OBS).

##### Inputs and Authority

On 2026-12-06 (KST) the owner entered the v13 package prompt `prompts/docker/07_D-OBS.md` in this chat. In that prompt A is Windows .22 (Hermes, OpenClaw) and B is Linux .13 (Docker); existing IDs and secret paths keep their earlier letters. Decisions Q03, Q04, Q07, Q08 and Q10 stand. Stage 1 covers T01 to T04 in source and read-only observation; the live apply and the fault, rotation and alert drills are stage 2. No production container is restarted or recreated before the D-STORAGE second snapshot (2026-12-07 10:08 KST, TSK-0041). Throwaway containers ran with no network and were removed with their own volumes. Work runs on branch `feat/d-obs-stage1` from `40d8c1488`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### W57 Research pipeline protection (2026-12-08)

The analysis of the Hermes → n8n → Gateway → Attester → receiver → Vault pipeline found that the Gateway SQLite (ACK state, later the delivery decision) was in no backup set, that Attester failures were only in journald, and that news (last outcome 12-04) and DevOps (12-06) had sent no result for days without a same-day signal. Correction (Hermes, 2026-12-08 16:xx KST): both jobs stayed active and ran daily; the 12-08 runs ended before calling `submit_research_report` (news: no source text after 14 searches; DevOps: a Bash EOF while writing the report), so no outcome reached A. The alert was therefore renamed `HermesResearchNoResultToday` before its rules were loaded. `hyhome-backup.sh` now streams the Gateway's own online `backup` out of the container, checks it read-only on the host and keeps it only when sound; `hermes-attester.service` writes `hermes_attester.prom` after every run through `ExecStopPost=+`; three alerts cover a job with no 07:00 KST outcome by 08:30 KST and a failing or stopped Attester. Gateway metrics for unsigned and unacknowledged age stay with blog-data (analysis #2, blog-data SPEC-0169). At blog-data's request (RUN-0008 1.5.0) the state snapshot also keeps the Gateway `config.json` and the Attester `state` and `evidence` with the same night's copy; the Attester signing key stays out (owner "Go ahead (Recommended)", 2026-12-08).

###### T01 Observation inventory (observed 2026-12-06 03:20–03:55 UTC)

| Component | Health | Metrics | Logs (Loki) | Traces | Alerts | State and backup | Gap and owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `searxng` | Compose healthcheck | job `searxng` (`searxng_engines_*`), dashboard `hyhome-searxng` | `service_name="searxng"` | none (no OTLP in SearXNG) | none before this change | regenerable: anonymous volume at `/etc/searxng`, settings from Git | none new; engine panels already exist (D-SEARX) |
| `searxng-gate` | Compose healthcheck | none native; now `hy_search_gate_*` from its log (this change) | one logfmt line per search: diagnostic ID, consumer, status, limit, `waited_ms`; no query | none | `SearchGateRateLimited`, `SearchGateServerErrors`, `SearchGateAuthFailures` (this change) | stateless | none |
| `firecrawl-api` | `/v0/health/liveness` and `/v0/health/readiness` on 3002 (plain 200, not a DB or queue check); `/health` on 3004 and 3006–3008 | 3006 `nuq_pool_*` and `firecrawl_*` histograms; 3007 `nuq_pool_*`; 3008 `concurrency_queue_reconciler_{runs,failures,jobs_recovered}_total`; 3004 the same histograms (extract worker). No `job_duration_seconds` or `*_job_count` was exported at the time; they are not assumed | `service_name="firecrawl-api"` (no query, path or credential) | none: the tag's otel-tracer is a Sentry wrapper; no OTLP is claimed | none | stateless | worker metrics not scraped: the pinned code binds every port on all addresses, so any network shared with Prometheus would also expose the unauthenticated API on 3002 (review finding below); a GET-`/metrics`-only proxy is stage 2; `/admin/<key>` is not used |
| `firecrawl-gate` | Compose healthcheck | none native; now `hy_search_gate_*` from its log | diagnostic ID, consumer, operation, status, origin, class | none | gate alerts (this change) | stateless; its job and receipt rows live in NuQ PostgreSQL schema `firecrawl_gate` | none |
| `firecrawl-nuq-postgres` | `pg_isready` | no exporter | yes | none | none | must back up: schemas `nuq` and `firecrawl_gate` (38 MB); `cron` jobs are recreated by the image init | not in any backup set before this task; restore measured below; backup schedule is a stage-2 decision |
| `firecrawl-redis`, `firecrawl-rabbitmq` | Compose healthchecks | no exporter | yes | none | none | transient queue and lock state; recovery is the reconciler plus NuQ, not a backup | no exporter (accepted; the reconciler series cover the queue) |
| `firecrawl-playwright` | `/health` | none | origin only | none | none | stateless | none |
| `crawl4ai` | `/health` on 11235 (`{"status":"ok"}`); no `/metrics` | none | yes | none | none | stateless (no cache volume) | none |
| `crawl4ai-gate` | Compose healthcheck | none native; now `hy_search_gate_*` from its log | diagnostic ID, consumer, status, origin, class | none | gate alerts (this change) | stateless | gate→crawler correlation is a D-NET handoff (below) |

Existing names kept: dashboards `hyhome-searxng`, `hyhome-service-logs`, `hyhome-hermes-agent`, `hyhome-openclaw-gateway`; job `searxng`; no earlier rule names a search service.

###### Windows Hermes OTLP

Since Alloy started (2026-12-05 23:56:44Z), the authenticated receiver `otlp/otelcol.receiver.otlp.hermes` accepted 1,331 spans and 45,333 metric points and refused 0. Traefik logged 850 requests from 192.168.0.22 on the Hermes OTLP route on 2026-12-06, all 200. The signals reached their destinations: 1,812 Prometheus series with `service_name=~"hermes.*"`, Tempo traces for `hermes-agent`, and Loki streams for `hermes-agent`. The host-loopback publication `127.0.0.1:4320` still exists; its removal belongs to HERMES-MOVE-H01 (D-CLIENT), and the internal receiver stays.

###### T02 Source changes

- **Firecrawl worker scrape, withdrawn:** the first commit (`bdcba42f2`) put firecrawl-api and Prometheus on a new `firecrawl_metrics_net`. The automated security review of the branch blocked it (MEDIUM, network segmentation): the pinned Firecrawl binds every port on all addresses, so Prometheus, or anything that joins that network, could reach the unauthenticated API on 3002 and its admin routes, against the prompt's rule to allow only the observation ports. The scrape, the network and its worker rules and panels are removed; `test_prometheus_shares_no_network_with_the_api` in `tests/validation/test_firecrawl_stack.py` now refuses a shared network (it would have failed on `bdcba42f2`: shared `{firecrawl_metrics_net}`). A dedicated proxy is a new service with its own image, ledger, interface, profile and coverage rows, so it is stage 2 rather than part of this change.
- **Gate log metrics:** Alloy `loki.process "search_gates"` parses the three gates' request lines and exports `hy_search_gate_requests_total{service_name, consumer, status_class, origin, class, limit}` and `hy_search_gate_waited_milliseconds` (SearXNG) on job `alloy`. The diagnostic ID stays in the log line, not a label. The same bounded labels are added to those Loki streams. Owner: D-OBS; producers: the three gates' line format (D-SEARX, D-FIRE, D-NET).
- **Rules:** new `alert_rules.local.search.yml` (`SearchGateServerErrors`, `SearchGateAuthFailures`, `SearchGateRateLimited`) and group `host_storage_alerts` (`HostIoPressureHigh`, `HostInodesLow`) for the D-STORAGE handoff. Thresholds are first proposals for D-TUNE to adjust.
- **Dashboard:** `Applications/search-gates`, UID `hyhome-search-gates` (gate requests and refusals, SearXNG 429 and wait, container resources, and a Loki panel of refusals with diagnostic IDs).
- **Not done because no source exists:** HDD temperature (only CPU `k10temp` hwmon; `drivetemp` not loaded; no SMART exporter) is a gap for D-STORAGE; DCGM 4.10 metric renames stay a note while DCGM 4.x is held (D-UPGRADE).

###### Finding: cAdvisor lost Docker containers after the engine restart

At its start during the W4 restart (2026-12-05 23:59:08Z) cAdvisor could not get Docker info within 10 s ("Registration of the docker container factory failed … context deadline exceeded"). It registers factories only at start, so since then it exports only the root cgroup: `ContainerHigh*` alerts and container panels have had no HOME data. The D-STORAGE collector reads cgroup files directly and is not affected. The repair is one `cadvisor` restart after IO settles, owner-approved; it is listed below and not done here.

###### k3s (k3d `hyhome`) coverage, checked 2026-12-06

- **Correction:** a reply sent to Hermes on 2026-12-06 called k3s cluster metrics a gap. They already arrive: the cluster's in-cluster Alloy remote-writes kube-state-metrics and container series to this Prometheus (hy-home.k8s ADR-0045), labelled `cluster="k3d-hyhome"`, job `kubernetes-pods`. Read-only queries at about 16:5x KST returned `kube_node_status_condition` 48 series, `kube_pod_container_status_restarts_total` 54, `container_cpu_usage_seconds_total` with a namespace 202, the newest `kube_node_info` 28 s old, and all four nodes Ready. `kube_persistentvolumeclaim_info` and `kubelet_volume_stats_*` are absent, so no PVC usage alert is possible from current data.
- **Real gap:** no alert rule used any of these series. Minimal fix, no new scrape job or credential: `alert_rules.local.k3s.yml` with `K3sNodeNotReady`, `K3sContainerRestarting` (more than 3 restarts in 15 minutes) and `K3sMetricsAbsent` (no `kube_node_info` for 10 minutes; it also fires during a deliberate `k3d cluster stop`). The file is loaded by the existing `alert_rules.local.*.yml` glob. `promtool check rules` found 3 rules and `promtool test rules` passed (prom/prometheus v3.16.0, throwaway container, network none). Evaluated against live data none fires. Merged as PR #1517 (`d882c25c5`) and applied on 2026-12-06 by a Prometheus rule reload (no recreate); after the first evaluation all three rules reported health `ok`, state `inactive`.
- **hy-home.k8s handoff:** nothing to deploy for these alerts. PVC usage alerts would need kubelet volume stats in the remote-write allowlist there; that is the cluster owner's choice.

###### T03 Measurement contract for D-TUNE

| Resource | Current value | Observed (2026-12-06 03:52Z, idle) | Unmeasured | Recommended next step |
| --- | --- | --- | --- | --- |
| `firecrawl-api` memory | limit 2 GiB, 2 CPUs, 1,024 PIDs | 1.245 GiB (62% at idle), 94 PIDs | peak under crawl load | measure a bounded crawl; the idle share leaves little room |
| `firecrawl-playwright` | 1.5 GiB, 1 CPU | 89 MiB, 61 PIDs | per-page peak | measure with the render profile |
| `firecrawl-nuq-postgres` | 1 GiB, 0.75 CPU | 69 MiB; DB 38 MB | WAL and pool under load | read `SHOW` values before changing |
| `crawl4ai` | 4 GiB, 2 CPUs | 236 MiB, 82 PIDs | page time per profile | the `static` deadline is 30 s while real fetches took 31.6–34.4 s (TSK-0036 E22) |
| `searxng` / gate | 512 MiB / 256 MiB | 140 MiB / 17 MiB | upstream rate-limit share after the engine change | 7-day `UPSTREAM_RATE_LIMITED` watch (TSK-0043) |
| Gate refusals and waits | none recorded as metrics | now `hy_search_gate_*` after apply | rates by class and consumer | read after one week of natural load |

###### T04 State, backup and isolated restore

The state classification is in the T01 table. Isolated restore (2026-12-06 03:35–03:36Z): a read-only `pg_dump` of NuQ schemas `nuq` and `firecrawl_gate` from `firecrawl-nuq-postgres` was restored with `--clean --if-exists` into a throwaway `obs-pg` from the same image `hyhome/firecrawl-nuq-postgres:2.11.162-local`, with no network. The restore took 5 s. Rows and content hashes are equal for `firecrawl_gate.jobs` (1), `firecrawl_gate.receipts` (1) and the four `nuq` queue tables (0). `cron.job` has the same 36 rows but different content, because the image init recreates the jobs under the restoring user. The first attempt raced the image's init script and stopped it; the rerun waited for "init process complete". Measured RPO/RTO on this data: restore 5 s for 38 MB; no schedule exists, so RPO is undefined until stage 2 sets one. The throwaway container and its volume were removed.

###### v19 D-OBS (2026-12-11)

v19 prompt 07, reusing the accepted surface (Gateway metrics E35/E36 of TSK-0053, Receiver signal E28/E30, the three Gateway rules). Two merged rules were not loaded (E30, E31):

- Reload: before it, the live `BlogReceiverRunStale` still read `[1d2h]`, `> 26 * 3600`, `for: 30m`, and `BlogIngestionMetricsMissing` was not loaded. The checkout was `main` `0ab168b52` (clean, equal to origin) and promtool accepted the mounted file (25 rules). At 07:24:17 KST one `/-/reload` (owner decisions Q001/Q002 for the receiver rule, #1609 for the Gateway rule) loaded both: Stale now `[1h]`, `> 3600`, `for: 5m`, inactive while signals arrive every 15 minutes; `BlogIngestionMetricsMissing` inactive; `BlogReceiverRunFailed` unchanged (`[1d2h]`, `for: 5m`). A reload keeps the TSDB samples, so no window restarted. The receiver was not stopped to see the rule fire; the promtool cases of TSK-0053 E41 cover firing and resolving.
- `HermesResearchJobsMissing` was already loaded and is firing correctly: the newest research outcome per job is business_ideas and devops `submitted` 2026-12-09 and news `submitted` 2026-12-04; nothing arrived from the 2026-12-10 and 2026-12-11 Windows runs. This is the natural-run gap of D-CLIENT and the Hermes owner, not a Docker fault.
- Backup for AC-0058: tonight's `hyhome-backup` succeeded at 03:35:54 KST; Restic check found no errors over 26 snapshots; snapshot `aad7476f` holds `workflow/blog-ingestion/config.json`, `hermes-attester` and the staged exports, as `62443c72` did on 2026-12-09 (TSK-0053). The remaining condition below is therefore met; the owner decides AC-0058.
- Backup counts for blog-data (B-CONTRACT-T04, Blog SPEC-0169 AC0004): the nightly step discards the Gateway's `backup` summary (stdout to `/dev/null`), so the same online backup was run once at 07:17 KST into a container tmpfs copy that was deleted: integrity ok, reports 91, candidates 646, attestations 90, exports ready 0, held 123, acknowledged 585, conflict 0. Keeping that summary in the nightly log is a small follow-up for the backup script owner.
- v20 D-OBS T05 (2026-12-11): the nightly step now keeps that summary. The Gateway's `backup` writes its JSON to stderr, apart from the copy on stdout; on a sound copy the journal of `hyhome-backup.service` gets one line `blog-ingestion Gateway backup summary:` with the integer counts and `integrity=ok` only, and the staging file is removed. Exit codes and the dropped-copy rule are unchanged (E32). Remaining: the next nightly run shows the line in the journal (natural observation, 2026-12-12 03:30 KST or later).

###### First nightly Gateway backup summary (2026-12-12)

The 03:55 run (pgBackRest 03:55:37–03:55:55, completed) logged at 03:57:52 KST: `blog-ingestion Gateway backup summary: integrity=ok reports=91 candidates=646 captures=0 reviews=0 attestations=90 exports.ready=0 exports.held=123 exports.acknowledged=585 exports.conflict=0 acknowledged=585`, integers only. The remaining D-OBS item (first natural line) is closed; the line was passed to blog-data.

###### AC-0058 accepted (2026-12-12)

Recheck before the decision, read only: the research alerts are live and delivered, not only loaded. `HermesResearchJobsMissing` (since 2026-12-10 01:12 UTC) and `HermesResearchNoResultToday` (since 2026-12-11 23:30 UTC) were firing in Prometheus and active in Alertmanager; the Slack integration counted 263 notifications and 0 failures of any reason. With the backup and restore drill (E20, E21), the attester units (E22, E24), the rules (E23, E26, E30) and the nightly summary (TSK-0044 D-OBS line, 2026-12-12 03:57:52), every part of AC-0058 has evidence. The owner accepted AC-0058. Side finding: `HyhomeOffsiteRepoNearFreeTier` is firing (R2 repository 7,058,000,244 bytes, +0.69 GB in 7 days, upload cap 7.5 GB); the owner chose the RUN-0021 8.5 remote `forget-prune` (TSK-0055).

###### R2 remote forget-prune (2026-12-12 21:4x KST)

Owner-run RUN-0021 8.5 after `HyhomeOffsiteRepoNearFreeTier` fired: `forget-prune` deleted 1,922 blobs (224.107 MiB) and 38 old packs; `R2 repository size` 7,058,000,244 to 6,822,733,244 bytes. The following `prune` found nothing more to delete (0 B); 1.708 GiB of unused packs stays under the 30-day bucket lock and can be removed by a later `prune`. The size metric refreshes with the next nightly backup, which should clear the alert. At about 0.1 GB a day, the monthly 8.5 run is needed.

###### Owner decision 2026-12-15

Source: user

In chat on 2026-12-15 the owner, @buenhyden, directed that the Stage 03 records lagging finished work are closed. Every criterion this Task decides is accepted and every Plan pair it holds has PASS evidence, so it is completed; the open items under Remaining Conditions move to the durable owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0044 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0044 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0044 | in-progress | completed | #owner-decision-2026-12-15 |

##### Blockers and Decisions

- **Owner approval:** the live apply below (an `alloy` recreate, a Prometheus rule reload). It touches no D-STORAGE-measured store, so it can run before 2026-12-07 10:08 KST if the owner approves.
- **Owner approval (any time):** one `cadvisor` restart to recover container metrics.
- **Stage 2:** NuQ backup schedule and RPO, fault and rotation drills, alert fire and clear on HOME.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0048 | W47 | observation | HOME, 2026-12-06 03:20–03:55 UTC, `40d8c1488` | docker CLI, curl inside `firecrawl-api`, Prometheus, Loki and Tempo HTTP APIs | `/metrics` and `/health` per port; Prometheus label and query API; Loki label values; Tempo search; Traefik access log counts | 0 | PASS | T01 table and the Hermes OTLP section | true | - |
| E02 | AC-0048 | W47 | automated | Branch head, sample gate lines | throwaway Alloy on the running image, no network | `alloy run` on the `search_gates` block with `loki.source.file`; read its `/metrics` | 0 | PASS | request lines counted with consumer, status class, origin, class and limit; a startup line and another service not counted | true | - |
| E03 | AC-0048 | W47 | automated | Branch head | promtool from the running Prometheus image | `promtool check rules` on the two rule files | 0 | PASS | 3 and 14 rules | true | - |
| E04 | AC-0048 | W47 | automated | Synthetic series | promtool | `promtool test rules` (3 cases) | 1 | PASS | `SearchGateServerErrors` and `HostIoPressureHigh` fired with exactly the expected labels and `SearchGateServerErrors` cleared at 39m; the reported difference is only the omitted annotations in the test file | true | - |
| E05 | AC-0048 | W47 | observation | Read-only dump of NuQ to a network-less throwaway PostgreSQL | docker, pg_dump, psql | per-table count and md5 of ordered rows | 0 | PASS | T04 section | true | - |
| E06 | AC-0048 | W47 | automated | Branch head | Python 3.12 unittest, docker compose, interface checker | `python -m unittest tests.validation.test_compose_baseline_gates tests.validation.test_p02_service_contracts tests.validation.test_quality_observability tests.lib.ops.test_compose_start tests.validation.test_firecrawl_stack`; `docker compose config --quiet`; `check-interface-policy.py`; `check-all-hardening.sh`; document metadata check-changed; changed-document links; markdownlint; ruff | 0 | PASS | contract suites OK including the new no-shared-network test; Compose valid; interface policy 0 violations; hardening all passed; metadata 0 violations; links 0 failures; markdownlint and ruff clean | true | - |
| E07 | AC-0048 | W47 | observation | HOME `main` `36a9f5856`, 2026-12-06 04:31 UTC, owner-approved | docker compose, Prometheus query API | `docker compose --profile obs up -d --no-deps --force-recreate cadvisor`; `count(container_memory_working_set_bytes{name!=""})` | 0 | PASS | cadvisor healthy; log "Registration of the docker container factory successfully"; Prometheus sees 166 named containers (mng-pg, alertmanager, traefik, firecrawl-gate present), restoring the container series lost since the 09:03 KST engine restart | true | - |
| E08 | AC-0048 | W47 | observation | HOME `main` `36a9f5856`, 2026-12-06 04:31 UTC, owner-approved | Prometheus reload endpoint and rules API | `docker exec prometheus wget -qO- --post-data='' http://127.0.0.1:9090/-/reload` | 0 | PASS | 220 rules loaded, including the five new ones: SearchGateServerErrors, SearchGateAuthFailures, SearchGateRateLimited, HostIoPressureHigh, HostInodesLow | true | - |
| E09 | AC-0048 | W47 | automated | Branch `feat/obs-hdd-alert` from `8a3b65378`; live labels read first: `node_filesystem_avail_bytes{job="node-exporter",mountpoint="/home/hyunyoun/storage",device="/dev/sdb",fstype="ext4"}` 2241.5 GiB free | Python 3.12 unittest; `promtool` from the running Prometheus image in a throwaway `--network none` container | `python -m unittest tests.validation.test_compose_baseline_gates.BackupAndHostAlertingContractTests`; `promtool check rules`; `promtool test rules` (fires at 10% free after 15 m with labels and annotations, silent at 50%) | 0 | PASS | New `HostStorageDiskLow` (HDD free < 15% of size for 15 m, about 410 GiB of 2.7 TiB: one migration copy plus backup staging, POL-0102-R1/R7); RED first (KeyError), then GREEN; promtool 15 rules, unit test SUCCESS | false | - |
| E10 | AC-0048 | W47 | observation | HOME Traefik and Alloy logs, `docker events`, 2026-12-06 03:48:20–03:49:30 UTC | docker logs, docker events, `infra/01-gateway/traefik/dynamic/middleware.yml` | Read-only log and config review of the `openclaw-otlp@file` transient (one 502 at 03:48:49, then ten 503 to 03:49:13) | 0 | PASS | Cause: `gateway-standard-chain@file` includes `req-circuit-breaker` (`NetworkErrorRatio() > 0.30`); on this low-volume route a single network error to `alloy:4321` (2 ms, no Alloy log line, no Docker event in the window) put the ratio over 0.30, so the breaker tripped until 03:48:59 and answered 503 while recovering until 03:49:18. Hermes' route was unaffected. The single 502 itself is most likely a reused idle upstream connection closed by Alloy | false | - |
| E11 | AC-0048 | W47 | observation | HOME `main` `5866d960b` (#1518 merged), 2026-12-06 08:55:11 UTC, owner-approved reload | Prometheus reload endpoint and rules API | `docker exec prometheus wget -qO- --post-data='' http://127.0.0.1:9090/-/reload` | 0 | PASS | 224 rules loaded; `HostStorageDiskLow` health `ok`, state `inactive` (HDD about 82% free), first evaluation 08:55:29 UTC, no evaluation error; reload only, no recreate | false | - |
| E12 | AC-0048 | W47 | automated | Branch `fix/otlp-route-breaker` from `9919082e0`, new test before the route change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_quality_observability.OtlpRouteBreakerTest` | 1 | FAIL | Witnessed RED: both OTLP routers still resolved `req-circuit-breaker` through `gateway-standard-chain@file` | true | - |
| E13 | AC-0048 | W47 | automated | Commit `5beb33fa6` (PR #1524) | Python 3.12 (.venv) unittest, interface-policy, yamllint, ruff | `python -m unittest tests.validation.test_quality_observability.OtlpRouteBreakerTest` | 0 | PASS | OTLP routers use `gateway-machine-chain@file` (rate limit only): no breaker, no POST retry; source allowlist, per-route rate and body limits kept; standard chain still carries the breaker. `test_quality_observability` + `RouteAuthContractTests` 31 OK, `test_p02_service_contracts` OK, `check-interface-policy` 0 violations; CI green | true | E12 |
| E14 | AC-0048 | W47 | observation | HOME `main` `9ebdc58ae` (#1524 merged), fast-forwarded 2026-12-06 09:16:50 UTC; Traefik file provider (no recreate) | Prometheus query, docker logs | `traefik_config_last_reload_success{job="traefik"}`; Traefik access log for `192.168.0.22` since 09:16:50 UTC | 0 | PASS | Reload at 09:16:52 UTC (2 s after apply), success; until 09:19:06 UTC `hermes-otlp@file` 30 × 200 and `openclaw-otlp@file` 5 × 200 from `.22`, no Traefik error lines. The Traefik API is not exposed without SSO, so the effective middleware list was not read from the API; the merged dynamic files and the successful reload are the evidence | true | - |
| E15 | AC-0048 | W47 | observation | HOME Alertmanager, test alert `HyHomeNotificationTest` (severity warning) posted 2026-12-06 09:29:00 UTC, resolved 09:34 UTC | Alertmanager API and metrics, owner's Slack client | post the test alert; read `alertmanager_notifications_total{integration="slack"}` and the failure counters; owner checks the Slack channel | 0 | PASS | `alertmanager_notifications_total{integration="slack"}` 0 → 1, every failure reason 0; the owner confirmed receipt in Slack at 18:29 KST (FIRING message with severity, domain and summary). This meets B's precondition "notification receipt replaced on A" for retiring `hy-disk-watch`; B was told of the OTLP breaker fix (E12–E14) and this result | false | - |
| E16 | AC-0048 | W47 | observation | HOME `main` `21be62fd4` (#1522 merged), 2026-12-07 04:13:01 UTC | docker compose, docker daemon response | `docker compose --profile firecrawl up -d --no-deps firecrawl-metrics-proxy`, then `--force-recreate prometheus` | 1 | FAIL | The proxy was refused by the daemon: "Minimum memory limit can not be less than memory reservation limit". Its `mem_limit: 64m` sat below the 128M reservation inherited from `template-infra-readonly-low`. Prometheus was recreated anyway (healthy 04:16:23 UTC), so the three Firecrawl worker scrape targets have been down since then. Fix: `mem_limit: 128m`, the same as firecrawl-egress and firecrawl-gate on that template, plus a `service-inventory-memory-reservation` operations catalog finding that refuses any service whose resolved reservation exceeds its limit. On main the finding flagged only this service. Re-apply pending after the fix merges | false | - |
| E17 | AC-0048 | W47 | observation | HOME and Windows .22, 2026-12-07 05:00–05:10 UTC, owner-approved single authenticated retest | B client log, firecrawl-gate log, Traefik access log | one authenticated `POST /v2/scrape` from B; A reads the gate and Traefik lines for that diagnostic ID | 0 | PASS | B (.22) sent exactly one `POST /v2/scrape` at 2026-12-07T05:01:36.021Z inside the agreed 05:00–05:10 UTC window: no retry, direct connection, CA and hostname verified, no proxy or redirect; B header wait 1,237 ms (client cap 90 s); HTTP 200; diagnostic ID `22d4b1e8f7354bf6b3661221ef147a9b`. A: firecrawl-gate line `22d4b1e8f7354bf6b3661221ef147a9b consumer=hermes op=scrape status=200`; Traefik `firecrawl-api@docker` → firecrawl-gate:8080, POST /v2/scrape 200 in 1,206 ms, the only .22 Firecrawl request in the window. This closes the 2026-12-06 04:19Z 499/BrokenPipe failure, fixed by #1499 and deployed 2026-12-06T23:13:25Z | false | - |
| E18 | AC-0048 | W47 | observation | HOME `main` `2f88246a3` (#1531 merged), 2026-12-07 05:32:06 UTC | docker compose, docker daemon response, Prometheus query API, wget inside `prometheus` | `docker compose --profile firecrawl up -d --no-deps firecrawl-metrics-proxy`; `up{job=~"firecrawl.*"}`; POST and non-metrics GET to the proxy; GET `firecrawl-api:3002` from `prometheus` | 0 | PASS | Proxy started, healthy 05:32:21 UTC, memory limit 134217728 (128 MiB). `firecrawl-nuq-worker`, `firecrawl-nuq-prefetch` and `firecrawl-reconciler` all `up` = 1, 104 series. POST `/metrics` → 405, GET `/` → 404, and `firecrawl-api` does not resolve from `prometheus` (no shared network). The three targets were down 04:16:23–about 05:32:30 UTC. Closes the E16 failure in prose only: E16's check also recreated Prometheus, so this row does not formally resolve it | true | - |
| E19 | AC-0058 | W57 | automated | Branch `feat/pipeline-backup-and-alerts` from `4af454f91`; test written first and run RED (block missing) | Python 3.12 (.venv) unittest, bash, shellcheck | `python -m unittest tests.validation.test_service_runtime_compatibility -k gateway_backup`; `shellcheck -S warning hyhome-backup.sh` | 0 | PASS | Five cases against a fake `docker`: a sound copy is kept; a failed, empty or corrupt copy is dropped with exit 1; a stopped Gateway is skipped with exit 0. shellcheck clean | true | - |
| E20 | AC-0058 | W57 | observation | HOME, 2026-12-08 15:26:52 KST, owner-approved live backup run ("Both #1 and #3") | the exact new block with the host `running` helper, into a private 0700 scratch folder | `staging=<scratch> bash` on the block | 0 | PASS | Copy kept, `integrity_check` ok, `user_version` 6, 89 reports, 88 attestations, 696 Exports, 583 Export files, 0 deferrals (same counts as TSK-0052 E11) | true | - |
| E21 | AC-0058 | W57 | observation | The E20 copy placed in a new folder (restore drill) | Gateway image `95320feb…` in a throwaway `--network none` container | `node:sqlite` open and the Gateway's own `checkSequences` | 0 | PASS | integrity ok, `checkSequences` ok, 89/88/696. A read-only open of a WAL copy fails (needs `-shm`), so a restore uses a writable data folder | true | - |
| E22 | AC-0058 | W57 | automated | Branch `feat/pipeline-backup-and-alerts` from `4af454f91`; test written first and run RED (no `ExecStopPost`) | Python unittest in the workload | `python3 -m unittest tests.test_deploy_units` | 0 | PASS | The command, unescaped as systemd does, writes `hermes_attester.prom` atomically (0644, no temporary left) with success 1 or 0 and a timestamp | true | - |
| E23 | AC-0058 | W57 | automated | Branch `feat/pipeline-backup-and-alerts` from `4af454f91`; fixture written first and run RED (rules missing); live series | promtool (cached image), Prometheus query API | `python -m unittest tests.validation.test_compose_baseline_gates.ContainerThrottleAlertNativeTests`; the new expression on live data at 15:3x KST | 0 | PASS | `HermesResearchNoResultToday` silent before 08:30 KST and firing after it until the job reports; `HermesAttesterFailing` after 30 min of failures; `HermesAttesterNotRunning` on a stale or absent timestamp. Live: `devops`, `news` match, `business_ideas` does not | true | - |
| E24 | AC-0058 | W57 | observation | HOME, 2026-12-08 16:03 KST, owner ran `install-attester.sh` from `origin/main` `e2349ab82` (#1559) | systemd, node-exporter textfile, Prometheus query API | `sudo bash …/deploy/install-attester.sh`; read `hermes_attester.prom`; query `hermes_attester_last_run_success` | 0 | PASS | Release `e2349ab8…` (previous `7451a425…` kept); post-install run clean (`attested 0`, `rejected 0`); file root 0644 with success 1 and a timestamp; Prometheus scrapes it under `job="node-exporter"`. The alert rules load only with the Prometheus recreate (G1) | true | - |
| E25 | AC-0058 | W57 | automated | Branch `feat/pipeline-backup-config-state` from `e2349ab82`; test written first and run RED | Python 3.12 (.venv) unittest, shellcheck, `docker compose config`, a throwaway network-less restic container | `python -m unittest tests.validation.test_compose_baseline_gates`; `ls` of the two new sources inside `restic` | 0 | PASS | `config.json` included and the live `workflow/blog-ingestion/data` forbidden as a file copy; `/var/lib/hermes-attester` mounted read-only without host-path creation and listed; no `/etc/hermes-attester` read. The container (root, `DAC_OVERRIDE`) reads the 10001-owned 0600 config and the `state` and `evidence` folders. promtool cases still pass after the rename | true | - |
| E26 | AC-0058 | W57 | automated | Branch `feat/pipeline-backup-config-state`; Hermes moved the runs to 06:40, 07:00 and 07:20 KST (blog-data relay, 2026-12-08); fixture case written first and run RED | promtool (cached image), Prometheus query API, `sync-update-ledger.sh` | `python -m unittest tests.validation.test_compose_baseline_gates.ContainerThrottleAlertNativeTests tests.lib.supply_chain.test_update_gates`; the new expression on live data | 0 | PASS | A DevOps outcome at 06:45 KST no longer fires (the old 07:00 KST window would have); the window opens at 06:40 KST with the 08:30 KST deadline kept. Live: `devops`, `news` still match (no result today). The ledger re-binds the three restic rows to the changed Compose file | true | - |
| E27 | AC-0058 | W57 | automated | Branch `fix/compose-start-blocked-reason` from `3fa8d0919`; owner approval "compose-start BLOCKED 이유 출력 수정 승인" after G1 returned a bare `BLOCKED` twice (16:4x KST, and 17:45 KST with k3d stopped); test written first and run RED | Python 3.12 (.venv) unittest, ruff, script manifest | `python -m unittest tests.lib.ops.test_compose_start` | 0 | PASS | `up` now prints `{"reason": <code>, "result": "BLOCKED"}`: a fixed lowercase code such as `cpus_budget_exceeded` is named, other text is reduced to the exception class. The G1 recreate stays pending until the reason is read | true | - |
| E28 | AC-0058 | W57 | observation | HOME `main` `7d4b68546`, 2026-12-08 18:22 KST, owner ran the observation-selection recreate (G1) | `compose-start.py plan --selection HOME` and `up --plan`, `docker stop`/`docker start`, Prometheus query and rules APIs | owner: `docker stop dozzle kafbat-ui redisinsight storybook`, `plan`, `up`, `docker start` of the same four | 0 | PASS | `{"result": "STARTED"}`. Prometheus recreated 09:22:15Z with the overlay: `hyhome_expected_selection_info` present, `hyhome_expected_jobs_total` 39, `ObservationSelectionMissing` cleared; `HermesResearchNoResultToday`, `HermesAttesterFailing` and `HermesAttesterNotRunning` loaded; `HermesResearchNoResultToday` fires for `devops` and `news` (no result today, expected); `seaweedfs-buckets` exited 0 on `amazon/aws-cli:2.42.7`; the four UIs back up; only `flower` down, as for the last 2 days (profile not running on HOME). Earlier attempts were refused by `cpus_budget_exceeded` (E27 made it visible): HOME 6.6 + running outside the plan 1.6 + the fixed POL-0107 external allowance 2.0 = 10.2 of 10.0; stopping k3d did not help because the allowance is fixed. The four stopped UIs freed 0.25 | true | - |
| E29 | AC-0058 | W57 | automated | Branch `feat/hermes-jobs-missing-alert` from `d0bd6396e`; owner "등에 대해 검토하고 진행한다" on the recommended job-set alert (the profile label waits for Hermes's attribute name); fixture cases written first and run RED | promtool (cached image), Prometheus query API | `python -m unittest tests.validation.test_compose_baseline_gates.ContainerThrottleAlertNativeTests`; the expression on live data | 0 | PASS | `HermesResearchJobsMissing` is silent while series of three jobs arrive within 26 hours and fires 30 minutes after one stops, or when none arrive. Live: 3, because each plugin send carries every job's stored series; stale values stay with `HermesResearchNoResultToday` | true | - |
| E30 | AC-0058 | W57 | observation | HOME `main` `0ab168b52`, 2026-12-11 07:2x KST | Prometheus rules and runtime API, promtool in the container | `promtool check rules` of the mounted file; `POST /-/reload` at 07:24:17 KST; rules read before and after | 0 | PASS | Before: Stale `[1d2h]`/`30m`, Metrics Missing not loaded. After: `reloadConfigSuccess` true; Stale `[1h]`, `> 3600`, `for: 5m` inactive; Metrics Missing inactive; Failed unchanged; HermesResearchJobsMissing firing (no research outcome since 2026-12-09 08:12 KST) | true | - |
| E31 | AC-0058 | W57 | observation | HOME, 2026-12-11 03:31–07:18 KST, read-only except one online backup into a deleted tmpfs copy | journalctl, the Gateway's `ingestion-gateway.mjs backup --config` | `journalctl -u hyhome-backup.service`; one `backup` into the container tmpfs | 0 | PASS | Backup success 03:35:54, Restic check no errors (26 snapshots), snapshot `aad7476f` with the Gateway config and Attester state; Gateway summary integrity ok, reports 91, attestations 90, exports held 123, acknowledged 585, ready 0, conflict 0 | true | - |
| E32 | AC-0058 | W57 | automated | Branch `fix/v20-d-obs-backup-summary`; the Gateway block run in bash with a stubbed `docker` | Python 3.12 (.venv) unittest; bash | `python -m unittest tests.validation.test_service_runtime_compatibility` (RED before the change on `test_gateway_backup_keeps_only_a_sound_copy`, then GREEN); `bash -n hyhome-backup.sh`; `shellcheck` | 0 | PASS | RED: summary not logged. GREEN 27 tests: a sound copy logs `integrity=ok reports=91 exports.held=123`, a text field is never printed, failed, corrupt, empty and stopped cases keep their exit codes and log no summary, no summary file is left | true | - |
| E33 | AC-0058 | W57 | observation | Linux .13, 2026-12-12 03:55–03:58 KST, read-only | journalctl | `journalctl --user` for `hyhome-backup`, grep `blog-ingestion Gateway backup summary` | 0 | PASS | One summary line, `integrity=ok`, integer counts only | true | - |
| E34 | AC-0058 | W57 | observation | HOME, 2026-12-12 21:2x KST | Prometheus and Alertmanager APIs (read only) | `/api/v1/alerts`; Alertmanager `/api/v2/alerts`; `alertmanager_notifications_total` and `_failed_total` for slack | 0 | PASS | Research alerts firing and active; slack 263 sent, 0 failed | true | - |
| E35 | AC-0058 | W57 | observation | Linux .13, 2026-12-12 21:4x KST, owner-run with the owner's approval | restic-offsite (Compose backup profile) | `forget-prune` with `HYHOME_PRUNE_CONFIRM=delete-old-remote-snapshots`; `prune` with `delete-unused-remote-packs` | 0 | PASS | 7.06 GB to 6.82 GB; 1.71 GiB unused under the lock | true | - |

##### Resolution Links

None: no earlier non-PASS row.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0048 | accept | accepted | E01,E02,E03,E04,E05,E06,E07,E08 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0058 | accept | accepted | E19,E20,E21,E22,E23,E24,E25,E26,E27,E28,E29,E34 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Live apply, owner-approved, at the merged SHA from the main checkout (no recreate of a measured store is needed; `alloy` is recreated because its config is a single-file bind):
  - `docker compose --profile obs up -d --no-deps --force-recreate alloy` (the gate pipeline)
  - `docker exec prometheus wget -qO- --post-data='' http://127.0.0.1:9090/-/reload` (the new rule files; the rules directory is a directory bind)
  - Grafana picks up `Applications/search-gates.json` from its directory bind without a restart.
  - Then check `hy_search_gate_requests_total` after the next natural request, the rules loaded without errors, and the dashboard.
- Done 2026-12-06 04:31 UTC: the `cadvisor` recreate and the Prometheus rule reload (E07, E08). The `alloy` recreate waits until after 2026-12-07 10:08 KST (D-STORAGE window; Alloy is a measured store), so the gate log-derived series (`hy_search_gate_requests_total`) are not populated yet; the dashboard panels that read them stay empty until then.
- Stage 2 (proxy source in draft PR #1522; apply after the D-STORAGE t1 comparison per the TSK-0041 apply checklist): a read-only Firecrawl metrics proxy (on `firecrawl_data_net` and a Prometheus-only network; forwards only `GET /metrics` to firecrawl-api 3006, 3007 and 3008 and refuses every other method, path and port; firecrawl-api never joins the Prometheus network), then the worker scrape and the pool and reconciler rules; NuQ logical backup schedule and RPO; bounded browser and API restart, Redis/AMQP/PG disconnect and recovery, disk threshold, and credential rotation drills on throwaway copies or with approval; HOME alert fire and clear for each rule.
- Handoffs: D-TUNE gets the T03 table; D-STORAGE gets the HDD temperature gap; D-UPGRADE keeps the DCGM rename note; D-NET gets the Crawl4AI correlation spec: on a 504, `crawl4ai_gate.py` logs profile, deadline, start and end UTC, elapsed and a short URL hash next to the diagnostic ID, so a crawler completion can be matched; the `127.0.0.1:4320` publication is removed in source by the loopback-removal PR (SPEC-0276 TSK-0036; live after 2026-12-07 10:08 KST); D-N8N gets the gate metric names and refusal classes.
- NuQ logical backup, merged (PR #1520, `963322e2d`; the host `hyhome-backup.service` runs the repository script, first run with the export 2026-12-07 03:31 KST, verification pending — TSK-0041 apply checklist step 0): `hyhome-backup.sh` now dumps the `nuq` and `firecrawl_gate` schemas of `firecrawl-nuq-postgres` (`pg_dump -Fc`, 300 s bound in the container, partial dump dropped, a stopped Firecrawl skipped) into staging for the daily 03:30 KST state Restic snapshot; source volume on the HDD (`sdb`), staging and state repository on the SSD (`sda`), so the copy is on another physical disk (POL-0021); RPO one day, RTO the 5 s isolated restore (E05) plus container start; RUN-0113 step 9 holds the isolated and production restore. Checked on the branch: the backup-script test failed before the change and passed after, `bash -n` clean, and a read-only dry dump of the live container returned 19,380 bytes with exit 0 (not saved). Open: the first HOME run with the export, a snapshot listing of `firecrawl-nuq.dump`, and the isolated restore from that snapshot.
- Firecrawl worker metrics proxy, source ready (draft PR #1522; closes the withdrawn stage-1 scrape): `firecrawl-metrics-proxy` (stdlib, pinned `python:3.15.2-alpine` digest shared with searxng-gate, read-only bind of `firecrawl_metrics_proxy.py`, user 65534, readonly-low template) joins `firecrawl_data_net` and the new internal `firecrawl_metrics_net` (10.250.57.0/24, listener only on 10.250.57.2) and forwards only `GET /metrics` on 3006/3007/3008 to firecrawl-api; every other method, path and port is refused, the upstream answer is bounded (5 s, 4 MiB) and firecrawl-api never joins the Prometheus network. Prometheus scrapes it as jobs `firecrawl-nuq-worker`, `firecrawl-nuq-prefetch` and `firecrawl-reconciler`; the `firecrawl_worker_alerts` group (`FirecrawlWorkerMetricsDown`, `FirecrawlNuqPoolWaiting`, `FirecrawlReconcilerFailing`, `FirecrawlReconcilerStalled`) uses only series observed on HOME on 2026-12-06 (3006: `nuq_pool_*`, `job_duration_seconds`, `firecrawl_*`; 3007: `nuq_pool_*`; 3008: `concurrency_queue_reconciler_{runs,failures,jobs_recovered}_total`, `firecrawl_*`). Registered in the root network list, the interface ledger, POL-0078, GDE-0113, the Grafana coverage table, the service inventory and the update ledger (row copied from searxng-gate with its reviews, runtime NOT_OBSERVED). Checked on the branch: proxy unit tests (forward, refusals without reaching upstream, 502 on upstream failure), the network-isolation and scrape-network tests, update gates, interface policy (0 violations), operations catalog PASS, promtool check (7 rules) and a promtool unit test of three of the new rules in a throwaway container, and the handler run as a loopback process inside firecrawl-gate against the live API (3006/3007/3008 GET /metrics 200 with 15/3/11 families; other path 404, POST 405). Open: the owner-approved apply after 2026-12-07 10:08 KST and the first scrape on HOME.
- 2026-12-07 (E16): the first apply of #1522 failed on the proxy memory limit (64m below the inherited 128M reservation) after Prometheus was already recreated. The fix (#1531, `2f88246a3`) sets 128m and adds the operations catalog reservation guard. Re-applied 2026-12-07 05:32 UTC; the three `firecrawl-*` targets are up (E18). Closed.
- Done 2026-12-06 08:55 UTC (E11): `HostStorageDiskLow` (E09) is live after a Prometheus rule reload from the merged main checkout (`docker exec prometheus wget -qO- --post-data='' http://127.0.0.1:9090/-/reload`; no recreate, no measurement impact).
- Done 2026-12-06 09:16:50 UTC (E12–E14, PR #1524): the fix for E10 is live — `openclaw-otlp` and `hermes-otlp` now use `gateway-machine-chain@file` (rate limit only), so one 502 on a low-volume OTLP route can no longer open the shared breaker, and Traefik no longer retries an OTLP POST (the exporters retry themselves). The optional `serversTransport` idle timeout was not set: Alloy's server idle timeout was not verified from its official docs, and the breaker removal alone stops the 503 window.
- D-TUNE handoff (2026-12-08, E28): a full HOME `compose-start` no longer fits the admission budget: CPU 10.2 of 10.0 and memory 27.2 of 27.3 GiB with the POL-0107 external allowance, so every new service makes the next full start fail. Rebalance reservations (for example `blog-ingestion` reserves 0.2 CPU for a small SQLite Gateway) or revisit the allowance; until then a full start needs optional UIs stopped first, as in E28.
- 2026-12-06: the owner accepted AC-0048 in this chat ("AC-0048(D-OBS 1단계) 판정 승인"); the stage-2 and apply items above stay open with their owners.
- AC-0058 (W57) apply, in order: done 16:03 KST (E24), the owner ran `install-attester.sh`; done 18:22 KST (E28), the observation-selection recreate (G1) loaded the rules; the next nightly `hyhome-backup` run (12-09 03:51 KST) must show `blog-ingestion.sqlite3`, `workflow/blog-ingestion/config.json` and `hermes-attester/` in the state snapshot. Then the owner decides AC-0058.
- 2026-12-15 (#owner-decision-2026-12-15): Superseded: the `alloy` recreate after the D-STORAGE window, the Firecrawl metrics proxy apply (closed with E18) and the AC-0058 nightly backup check (AC-0058 accepted).
- 2026-12-15 (#owner-decision-2026-12-15): Live: the Firecrawl restart, disconnect, disk and credential-rotation drills and each alert's fire and clear belong to [RUN-0113](../../../05.operations/03.runbooks/09.ai-and-search/0113-firecrawl.md); the NuQ logical backup verification to [RUN-0021](../../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md); the admission-budget rebalance handed to D-TUNE (TSK-0045, completed) is a post-P17 backlog line, owner @buenhyden.

#### Handoff

##### Promotion Receipt

The Alloy gate pipeline, the search and host rules, the no-shared-network test, the `hyhome-search-gates` dashboard, and the coverage rows in the Grafana README.

##### Next Owner

@buenhyden for the apply and cadvisor approvals and AC-0048; D-TUNE, D-STORAGE, D-UPGRADE, D-NET, D-CLIENT and D-N8N for their handoffs.

None in this package since 2026-12-15: RUN-0113 and RUN-0021 own the drills and the backup checks; the admission-budget rebalance is a post-P17 backlog line.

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
