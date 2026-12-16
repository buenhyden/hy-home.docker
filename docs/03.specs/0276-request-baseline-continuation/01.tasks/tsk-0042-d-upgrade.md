---
title: "D-UPGRADE Service Version Task"
version: "0.20.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0042"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-06"
---

# D-UPGRADE Service Version Task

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

Own AC-0046 and W45 in the [Spec](../spec.md) and [Plan](../plan.md): D-UPGRADE stage 1.

- **T01:** join the declared services with HOME.
- **T02:** fix each running service's target, including the Q12 security exception gate.
- **T03:** plan the waves.
- **T07:** list the handoffs.

Since 2026-12-08 it also owns AC-0057 and W56: the v15 recheck (T01, T02) and the T04 local tag gap found by it.

##### Inputs and Authority

On 2026-12-06 (KST) the user asked, in this chat, to run `prompts/docker/06_D-UPGRADE.md` of the workspace task prompt package v13, limited to that prompt, through commit, push, PR and merge.

Owner decision Q12 governs: major versions are in scope, with the 168 h wait and the existing approval procedure. An emergency or severe security fix may shorten only the wait, through an exact-target, single-use exception (POL-0086-R61, R62).

This stage changes no image pin, recreates no container and applies nothing on HOME. The D-STORAGE write-rate window (t0 2026-12-06 07:46:51 KST, t1 at or after 2026-12-07 07:47 KST) must see no container replacement. Work runs on branch `docs/d-upgrade-stage1` from `5cb6e7383`. Direct user authorization is the authority; this record is not.

On 2026-12-08 (KST) the user asked, in this chat, to run `prompts/docker/06_D-UPGRADE.md` of the workspace task prompt package v15, limited to that prompt, through commit, push, PR and merge. Stage 1 work merged under v13 is not rerun; the v15 work starts from `main` `358236fe7` on branch `feat/upgrade-v15-local-tags`.

#### Execution Log

##### Work Performed

###### Population and runtime join (D-UPGRADE-T01)

The root Compose with every profile declares 91 services. On HOME at 2026-12-06 09:20 KST, read-only through `docker ps -a`, `docker inspect` and `docker image inspect`, labels, image IDs and repo digests only:

| State | Count | Members |
| --- | --- | --- |
| Running | 65 | Listed under Targets |
| Stopped one-shot jobs | 8 | `airflow-init`, `dev-pg-monitor-provision`, `grafana-db-provision`, `mng-pg-init`, `mng-pg-monitor-provision`, `n8n-sandbox-certs`, `seaweedfs-buckets`, `pushgateway` (a stopped exporter) |
| Not deployed (on-demand job or optional profile) | 18 | Jobs: `backup-sqlite-export`, `conftest`, `dev-perf-provision`, `dev-platform-provision`, both Windows reader provisions, `kafka-init`, `k6`, `mlflow-db-provision`, `opentofu`, `pact-broker-db-provision`, `renovate`, `restic`, `restic-offsite`. Optional: `flower`, `neo4j`, `pact-broker`, `wiremock` |

Other observations:

- **Containers outside the root project:** a k3d cluster runs five containers, `rancher/k3s:v1.36.6-k3s1` and `ghcr.io/k3d-io/k3d-proxy:5.9.0`. The owner confirmed on 2026-12-06 that it is theirs and runs Kubernetes. It stays outside the root project and outside the version waves; W4 stops and starts it around the engine restart.
- **Host components:**
  - Docker Engine 29.9.2, containerd 2.4.2 and runc 1.5.2 come from the Docker apt packages `docker-ce 5:29.9.2-1~ubuntu.24.04~noble` and `containerd.io 2.4.2-3`.
  - Compose is 5.8.1.
  - The GPU is a GeForce GTX 1060 6 GB (Pascal) on driver 580.178.04 with CUDA 13.0.
- **Running behind source:** ten running services are older than the merged source, which was never applied to HOME. POL-0086-R56 and R57 keep the apply separate.
  - `alertmanager` v0.35.0 runs, against v0.35.1 in source.
  - Both Valkey instances run 9.1.4, against 9.2.1.
  - Both redis exporters run v1.97.0, against v1.99.0.
  - The four SeaweedFS services run 4.54, against 4.56.
  - The stopped `pushgateway` (v1.11.4 against v1.11.5) and the `seaweedfs-buckets` job (aws-cli 2.41.2 against 2.42.7) are also behind.
- **Ownership and backup:** owner, data owner and backup path come from the D-STORAGE dataset inventory (TSK-0041 E06) and the existing ledger. Stage 1 recollects no mounts.
- **Ledger:** the SEC01 update ledger (`update-ledger.json`, collected 2026-10-10, 91 entries) has the same membership. `latest_version_gate` reports `missing_services: 0` and `unexpected_services: 0`, but `ready: false` because no deployment or vendor-fact verification is recorded (E02). Stage 2 rebinds each changed pin through `sync-update-ledger.sh --write` (POL-0086-R51, R52).

###### Targets (D-UPGRADE-T02)

Checked against the official GitHub releases and registries on 2026-12-06:

- **Wait:** `earliest` is `published_at` plus 168 h in KST, computed by the new gate (E05).
- **Digest:** each candidate digest is the registry index digest from `docker buildx imagetools inspect`, read without pulling.
- **Superseding releases:** a release that appeared after the package's 2026-12-04 selection does not replace the selected target.

| Class | Running services | Count |
| --- | --- | --- |
| Verified unchanged: the running version is the newest stable release | `traefik` v3.8.0, `keycloak` 26.8.2, `oauth2-proxy` v7.15.6, `openbao` and `openbao-agent` 2.7.3, `grafana` 13.3.2, `prometheus` v3.16.0, `alloy` v1.22.0, `tempo` 3.1.1, `node-exporter` v1.13.1, `cadvisor` v0.61.1, `gatus` 5.38.0, both `postgres-exporter` v0.21.1, `kafka-1` 8.4.1, `kafbat-ui` v1.5.1, `airflow-statsd-exporter` v0.31.0, the four `crawl4ai` services (0.9.6 and Python 3.15.2), `mlflow` 3.18.0, the five Airflow 3.4.0 services, `redisinsight` 3.10.2, `ollama-exporter` 1.0.3, `searxng-gate`, and the seven Firecrawl services on 2.11.162 (D-FIRE owner; never lowered to the representative 2.11.0) | 37 |
| Apply candidate: wait elapsed and source already merged or rebuild only | `alertmanager` v0.35.1, both redis exporters v1.99.0, both Valkey 9.2.1 (merged, not applied), and `loki` 3.7.11 as a rebuild of the SeaweedFS-patched image | 6 |
| 7-day wait | See the wave table | 13 |
| Approval wait (approved 2026-12-06, see Blockers and Decisions) | n8n core, worker and runners 2.49.7 → 3.4.4 (major, POL-0086-R45/R59, owner approved); `searxng` → 2026.12.4-e734a72f5 (POL-0086-R18/R19 manual review by the owner) | 4 |
| Compatibility hold | `mng-pg` and `dev-pg` major 19 (below); `dcgm-exporter` 4.10.0 (below) | 2 |
| App-owned (built from the app's own commit) | `blog-ingestion`, `storybook`, `storybook-mcp` | 3 |

Compatibility holds:

- **PostgreSQL 19:** 19.0 is current (support to 2031-11-19). 18.7 stays supported to 2030-11-14.
  - TimescaleDB 2.32.2's release notes name PG18 fixes and no PG19 support, so `dev-pg` stays on 18.7 and takes only TimescaleDB 2.32.2.
  - `mng-pg` consumers (Keycloak, Airflow, n8n, MLflow, SonarQube, pact-broker, Grafana) have no confirmed PG19 support.
  - Owner: @buenhyden. Resume when TimescaleDB declares PG19 support and each consumer's support is confirmed. A major upgrade needs pg_upgrade or a dump/restore rehearsal in isolation.
- **DCGM exporter 4.10.0:** ships DCGM 4.8.0 and renames four profiling metrics (`DCGM_FI_PROF_PCIE_TX_BYTES` to `..._PER_SECOND`, the same for RX and NVLink).
  - Pascal (GTX 1060) support in DCGM 4.8 is not stated in the release notes.
  - Owner: @buenhyden, with the metric renames handed to D-OBS. Resume when an isolated 4.10.0 run on this GPU exports `DCGM_FI_*` metrics and D-OBS has updated the rules that use the renamed fields.

The security exception (Q12) is implemented, not just designed:

- `scripts/lib/supply_chain/release_age_gate.py` decides one candidate:
  - **PASS** once 168 h have elapsed;
  - **WAIT** (exit 1) before that;
  - **REFUSED** (exit 2) with no release timestamp, as POL-0086-R19 requires.
- An exception passes early only when all of these hold:
  - service, target and digest match;
  - the advisory URL is HTTPS;
  - an approver and approval time are recorded;
  - the time falls inside the `not_before`/`expires_at` window;
  - the exception is not yet consumed.
- It refuses a mismatch, an unapproved, consumed or expired exception and an inverted window.
- PASS output names what it does not cover: compatibility, backup and restore, and apply approval.
- POL-0086 1.3.0 adds R61 and R62 and names the gate as their mechanism.
- No exception exists for any current target.

###### Dependency order and waves (D-UPGRADE-T03)

Dependency order: data (PG, Valkey, SeaweedFS, Qdrant, Kafka), then auth (OpenBao, Keycloak, oauth2-proxy), queue, app (n8n, Airflow, MLflow, Firecrawl), exporters and clients.

Every wave below waits for the gates G0 to G2:

- **G0:** the D-STORAGE t1 snapshot exists (at or after 2026-12-07 07:47 KST), so no recreate spoils the measurement.
- **G1:** for any wave that touches a dataset, that dataset's placement decision (TSK-0041 stage 2) is recorded and accepted, and no storage move is in the same wave.
- **G2:** the release-age gate passes on the exact digest, a fresh backup exists, and the owner approves the apply at the merged SHA (POL-0086-R57).

This is a single node: each apply is a stop-and-start with a short outage, never zero-downtime.

| Wave | Source → target (earliest KST) | Consumers | Drain and backup | Rollback |
| --- | --- | --- | --- | --- |
| W0a stateless, merged | `alertmanager` v0.35.0 → v0.35.1; both redis exporters v1.97.0 → v1.99.0; `pushgateway` (stopped) → v1.11.5; `seaweedfs-buckets` job → aws-cli 2.42.7 | Prometheus, Grafana | None; no state | Image rollback to the running digest |
| W0b data, merged | both Valkey 9.1.4 → 9.2.1; SeaweedFS master, volume, filer and S3 4.54 → 4.56 (2026-12-07 11:50) | Valkey: n8n queue and caches, Airflow broker, apps. SeaweedFS: Loki, Tempo, MLflow and lakehouse buckets | Stop writers (n8n main and worker, Airflow scheduler and worker). Valkey: `BGSAVE` and a copy of the AOF set. SeaweedFS: a filer metadata export and the volume backup. One service at a time | Image rollback is safe only before new writes. After them, restore from the taken backup and reconcile; never reattach the old directory over new writes |
| W1 small | `dozzle` v11.6.0 (12-08 02:27); `mailpit` v1.34.1 (12-08 06:10); `kafka-exporter` v1.12.0 (12-10 16:56); `pyroscope` 2.5.1 (12-11 03:54); `registry` 3.1.3 (12-11 04:17, no GC in the same wave) | Operators, Prometheus, Grafana, image pushes | Mailpit, Pyroscope and registry volumes copied while stopped | Image rollback; restore the volume copy if the format changed |
| W2 data, each alone | `qdrant` v1.20.3-unprivileged (12-08 21:51; collection snapshot copied off the volume first); `loki` 3.7.11 rebuild keeping the SeaweedFS patch; `dev-pg` TimescaleDB 2.32.1 → 2.32.2 base (12-09 02:49; pgBackRest full backup, then `ALTER EXTENSION timescaledb UPDATE`) | RAG clients and Wiki (Qdrant); Grafana and Alloy (Loki); opsflow and dbt (dev-pg) | Stop the writers named; snapshot or backup first | Qdrant: snapshot restore. Loki: image rollback (object data is forward-compatible within 3.7). dev-pg: the extension update is one-way, so restore from pgBackRest |
| W3 n8n bundle, one change | core, worker and runners 2.49.7 → 3.4.4 (published 2026-12-04 08:19:45 UTC, earliest 12-11 17:19 KST; owner approved the major on 2026-12-06); sandbox api and runner 1.16.0 → 1.17.0 (12-07 22:14); custom nodes and OpsflowSmtp rebuilt together (POL-0086-R42/R43) | Hermes webhooks on Windows, Airflow triggers, operators | Pause triggers, drain the main, worker and runner queues, back up the n8n database on `mng-pg` and keep the encryption key | The image rollback is not a data rollback: a 3.x migration needs a database restore from the backup taken before the wave |
| W4 host, separate (owner approved 2026-12-06) | Docker Engine and CLI 29.9.2 → 29.10.1 (published 2026-11-24, wait elapsed). containerd stays on `2.4.2-3`: the apt candidate is the packaging revision `2.4.2-4`, not 2.4.3, and has no confirmed publish time. Owner-run with sudo after t1 (2026-12-07 07:47 KST): `k3d cluster stop hyhome`, `sudo apt-get install docker-ce=5:29.10.1-1~ubuntu.24.04~noble docker-ce-cli=5:29.10.1-1~ubuntu.24.04~noble`, then `docker version`, the healthy count, and `k3d cluster start hyhome` | Every container and the k3d cluster | Maintenance window with planned container restarts; never with a `data-root` or storage change | Pin the previous apt package versions |

Held outside the waves:

- PG 19 and DCGM 4.10.0 (holds above).
- `neo4j` (not deployed; the LTS or calendar channel decision waits until it is used).
- Not-deployed jobs (their targets are reviewed in the wave that first uses them).
- `opentofu` 1.13.11 and `renovate` 45 (maintenance jobs; Renovate's major needs Dashboard approval).

###### Applied waves and the measurement restart (stage 2)

- **W4, owner-run 2026-12-06 09:03:59 KST.** `docker-ce` and `docker-ce-cli` 5:29.10.1 (`docker version` 29.10.1 / 29.10.1); `containerd.io` held at 2.4.2-3. The plan put W4 after t1; it ran before t1, so the 07:46 t0 of TSK-0041 was invalidated (every container restarted).
  - Aftermath: 11 containers unhealthy for a few minutes, OpenBao sealed (expected after an engine restart), owner unseal (RUN-0085), then RUN-0103 `agent-restart`.
  - The first `agent-restart` ended `issue rc=1` with journal `rolled_back`: under IO pressure (some avg60 about 83) the helper container passed its 20 s limit and nothing was issued, the same pattern as 2026-11-29.
  - The owner stopped the k3d cluster `hyhome` to cut the IO, reran `agent-restart`: `issue rc=0`, journal `complete`, Agent healthy, 8 rendered `.txt` files at 0640 and 7 `.version` files at 0600 (`grafana_client_secret` has no version template by design).
  - k3d `hyhome`: the first start timed out waiting for `serverlb` under IO; the second start succeeded. By 09:52 KST all four nodes were Ready, External Secrets 3/3 Running and 8 ExternalSecrets Ready.
- **W0a, owner-approved and applied 2026-12-06 00:58:30 to 01:05:11 UTC at `ea6be9c78`.** `alertmanager` v0.35.0 (`sha256:e638797f…`) to v0.35.1 (`sha256:4e3d029e…`); `mng-valkey-exporter` and `dev-valkey-exporter` v1.97.0 (`sha256:ae30be38…`) to v1.99.0 (`sha256:7c3fbd30…`). All three healthy, Prometheus targets up, `redis_up` 1 for both, Alertmanager silences 3 (2 active) before and after. Rollback is the previous digest.
- **W1a, owner-run 2026-12-07 23:34:56–23:36:44 UTC at `967147a7f` (PR #1494).** `dozzle` v11.5.0 to v11.6.0 (`sha256:1c9b6b9f…`), `mailpit` v1.34.0 to v1.34.1 (`sha256:1c0beb8d…`); mailpit volume copied while stopped first; both healthy (E16). Rollback is the previous digest; the mailpit copy restores the volume.
- **D-STORAGE t0 retaken** 2026-12-06 10:07:16 KST (IO some avg60 18.5, 71 containers, boot `5bcc7d1b`) under `~/.local/state/hy-home/storage-write-rate/2026-12-06b`. G0 now means t1 at or after 2026-12-07 10:08 KST. TSK-0041 records it with the t1 comparison.

###### v15 recheck (2026-12-08)

**T01 join (E17).** The root Compose with every profile still declares 91 services. On HOME at about 09:50 KST the root project has 73 containers, 65 running. Every running service with a pinned image runs exactly its declared reference, so the waves applied so far (W4, W0a, W0b, W1a) left no drift. 18 running services use local builds, and two builds have no local tag:

- `oauth2-proxy` runs as Compose's default name `hy-home-infra-oauth2-proxy`.
- `k6`, an on-demand job, would be built the same way.

The ledger therefore recorded their declared version as `UNKNOWN`, and `local_image_tags` could not check them. The 18 declared services never created are the same on-demand jobs and optional profiles as in stage 1. The k3d containers stay outside the project.

**T02 recheck (E18).** Read on 2026-12-08: the GitHub latest release and the repository security advisories for the 43 upstreams the ledger names, and the PostgreSQL, Python, PyPI and Docker Hub sources for the rest.

- `traefik` v3.8.0 → v3.8.1: published 2026-12-07 07:47 UTC, earliest 2026-12-14 16:47 KST. New 7-day wait; it is the ingress for every route, so it gets its own wave.
- SeaweedFS 4.56 → 4.57 (four services): published 2026-12-07 20:02 UTC, earliest 2026-12-15 05:02 KST. New 7-day wait; its "Security and credentials" notes are KMS features, which are not used here.
- `dozzle` v11.6.0 → v11.6.1: published 2026-12-05 16:23 UTC, earliest 2026-12-13 01:23 KST. 7-day wait; W1a kept the fixed 11.6.0 target.
- pg8000 1.31.6 → 1.31.8 (`firecrawl-gate`): published 2026-12-03 22:19 UTC, earliest 2026-12-11 07:19 KST. 7-day wait. Stage 1 missed it and classed the gate as verified unchanged; 1.31.7 and 1.31.8 are parsing, notification and COPY fixes.
- n8n 3.4.5 and the n8n runners and sandbox 1.18.1 (2026-12-07): not adopted, because the W3 targets 3.4.4 and 1.17.0 are fixed (owner decision 2026-12-06).
- SearXNG `2026.12.6-*` rolling tags (2026-12-06): not adopted, because the target `2026.12.4-e734a72f5` is fixed.
- `renovate` 45.20.2 (2026-12-07 23:45 UTC): a maintenance job whose major still waits for Dashboard approval.

- **Security exception:** none of the 43 repositories published an advisory since 2026-12-05, and none of the release notes above names a vulnerability fix, so no exception is created (POL-0086-R61, R62).
- **Unchanged and still newest:** PostgreSQL 18.7 (the newest 18 minor; 19.0 stays a compatibility hold), Python 3.15.2, the Confluent Kafka 8.4.1 image and `ollama-exporter` 1.0.3.
- **Not used as targets:** the GitHub "latest" release of Pushgateway (v1.11.4) is below the pinned v1.11.5, and Firecrawl's representative release 2.11.0 is below the pinned 2.11.162 build.
- **Applied since stage 1, now verified unchanged:** `alertmanager`, both redis exporters, both Valkey, the four SeaweedFS services, `dozzle` and `mailpit` (E07, E08, E14 to E16).

**T04 local tags (E19 to E21).** Each locally built service now names its upstream version:

- `oauth2-proxy` declares `hy-home/oauth2-proxy:7.15.6-local`; both of its Dockerfiles build `FROM quay.io/oauth2-proxy/oauth2-proxy:v7.15.6`.
- `k6` declares `hy-home/k6:2.4.0-local` (`FROM grafana/k6:2.4.0`).
- `local_image_tags` reads a build file chosen as `${VAR:-default}` through its default, so `oauth2-proxy` is covered; a variable without a default stays uncovered.
- `ledger_rebind` accepts an untagged build's first tag only when it names the Dockerfile base version. The two rows are marked unverified (`BLOCKED`, digests `UNKNOWN`) until the built image is inspected, like any local tag rename.
- A new repository-wide test fails if any build row has no versioned local tag.
- Both services set `pull_policy: build`, as `opentofu` already did, so a `docker compose pull` never resolves the bare `hy-home/...` name against Docker Hub (automated security review of PR #1550). The secret-file registry key `build:oauth2-proxy` becomes `hy-home/oauth2-proxy` (E22).
- The other 20 local builds (Airflow, both PostgreSQL clusters, Firecrawl, n8n, Loki, Tempo, MLflow, Gatus, Flower) had the same bare names without `pull_policy`. On the owner's instruction (2026-12-08) all 13 of their `build:` stanzas now set `pull_policy: build`, so all 22 local builds are covered, and a repository-wide test refuses a build row without it (E26, E27). Every `docker compose up` of these services now rebuilds from the layer cache instead of reusing a tag that a pull could have replaced; a full-project `up` therefore rebuilds and recreates all of them, so waves keep naming their services.

**Apply.** Source merged as `6a836ceff` (PR #1550). The owner approved the rename on 2026-12-08 and it ran at `706c41a1f` (E25). The running `oauth2-proxy` keeps its current image until it is recreated; the rename needs an owner-approved `docker compose up -d --no-deps oauth2-proxy` at the merged SHA. It rebuilds the same pinned content under the new name and briefly interrupts SSO-protected routes. `k6` runs only on demand.

###### Compatibility per target (D-UPGRADE-T05)

Read from the official release notes between the running and the target version, and checked against this repository at `ea6be9c78` and the running n8n database (read-only). "No" means the change exists upstream but nothing here uses it.

| Target | Upstream change | Affects us | Required migration | Rollback note |
| --- | --- | --- | --- | --- |
| Valkey 9.1.4 → 9.2.1 | 9.2.0 adds opt-in configs (forkless RDB, `maxmemory-scripts`, `rdbcompression lz4`, `priority-subnets`); Hash path deletion now removes the empty key; 9.2.1 restores the pre-9.2 TLS loading | No: no TLS and none of the new configs in `infra/04-data/*` | None | Image rollback before new writes; after them, restore the AOF set taken in W0b |
| SeaweedFS 4.54 → 4.56 | 4.56 drops `weed-vector` tuning, config-dir and CLI flags; filer rename and race fixes | No: no `weed-vector` or s3vectors use | None | Same as W0b row |
| Dozzle v11.5.0 → v11.6.0 | Removed containers stay listed 24 h; new log display options off by default | No | None | Image rollback |
| Mailpit v1.34.0 → v1.34.1 | Security fix only | No | None | Image rollback |
| kafka-exporter v1.11.0 → v1.12.0 | A Kafka CA file without PEM certificates now fails start-up | No: no `--tls.ca-file` in `infra/05-messaging` | None | Image rollback |
| Pyroscope 2.4.4 → 2.5.1 | 2.5.0 removes server-side symbolization (`symbolizer:` block and flags), stops V2 compaction de-duplication, removes `pyroscope_compaction_worker_duplicate_profile_rows_dropped_total`, deprecates `-compaction-worker.metadata-source`; 2.5.1 UI CVE fixes | No: none of these keys or the metric appear in configs, rules or dashboards | None | Copy the volume while stopped; restore it if the block format changed |
| registry 3.1.2 → 3.1.3 | Pull-through caches need an HTTPS upstream for Bearer; blob mount parameters read from the query (GHSA-4w35-5628-h8rf) | No: no `proxy:` (pull-through) configuration | None | Copy the volume while stopped |
| Qdrant v1.20.2 → v1.20.3 | Faster segment open; Raft peer-removal fix | No | None | Collection snapshot restore |
| Loki 3.7.10 → 3.7.11 (rebuild) | containerd dependency security update | No | Rebuild keeping the SeaweedFS patch | Image rollback |
| TimescaleDB 2.32.1 → 2.32.2 | Fixes `ALTER DATABASE RENAME/SET TABLESPACE` and `CREATE DATABASE TEMPLATE` blocked by the scheduler | No config change | `ALTER EXTENSION timescaledb UPDATE` in `postgres` and `template1`, as on 2026-11-26/27 (SPEC-0212 TSK-0052) | One-way: restore from pgBackRest |
| SearXNG 2026.11.30 → 2026.12.4-e734a72f5 | Rolling release without notes | Not known from notes | Verify `settings.yml` keys start cleanly in an isolated container in W1 | Image rollback |
| n8n sandbox 1.16.0 → 1.17.0 | No public release notes found | Not known from notes | Verify start-up and one sandbox task in the W3 isolated test | Image rollback with the n8n bundle |

n8n 2.49.7 → 3.4.4 (the [v3.0 breaking changes](https://docs.n8n.io/changelog/v30-breaking-changes/) page, checked 2026-12-06):

| n8n 3.0 change | Affects us | Required migration | Rollback note |
| --- | --- | --- | --- |
| `OFFLOAD_MANUAL_EXECUTIONS_TO_WORKERS` removed; manual runs always go to workers | Yes: `infra/07-workflow/n8n/docker-compose.yml:40` | Remove the variable in the W3 PR | Re-add only with a 2.x image |
| `N8N_RUNNERS_TASK_TIMEOUT` default 300 → 60 | No: set to 300 at `docker-compose.yml:33` and `:262` | Keep the explicit value | - |
| Unverified community packages off by default | Yes: `n8n-nodes-browser-use-cloud` 1.2.1 is installed in the `n8n-data` volume and stops loading; no workflow uses it (node-type scan of `workflow_entity`) | None; keep the safer default | Set `N8N_UNVERIFIED_PACKAGES_ENABLED=true` only if a workflow needs it |
| Custom node peer pin | Yes: OpsflowSmtp pins `n8n-workflow` 2.49.5 (`nodes/OpsflowSmtp/package.json:15,19`), and the Dockerfile asserts it equals the bundled version | Rebuild OpsflowSmtp against `n8n-workflow` 3.4.2, the version `n8nio/n8n:3.4.4` bundles (observed in the pinned image), and rerun its node tests | Rebuild with the 2.x pin |
| `defaults.color` removed from the node description | No: OpsflowSmtp sets no `defaults.color` | None | - |
| Content Security Policy enforced by default | Possibly: the n8n router chain (`gateway-standard-chain`) injects no script or CSP header, so the default should hold | Check the editor in the isolated test | Set `N8N_CONTENT_SECURITY_POLICY` to `{}` |
| Encryption key rotation on by default | Yes, by design: existing credentials stay readable and are re-encrypted on the next update | Back up the n8n database before W3; keep `N8N_ENCRYPTION_KEY_FILE` | After any 3.x write, roll back by restoring the pre-W3 database, never by image only |
| `~/.n8n/binaryData` renamed to `storage` | No: the volume already has `storage` and no `binaryData` | None | - |
| Removed nodes (Function, Item Lists, Cron, Interval, legacy OpenAI, legacy HTTP Request Tool and others) | No: none of the removed types is in any workflow; `n8n-nodes-base.httpRequestTool` is the HTTP Request node used as a tool, which stays | None | - |
| `$getPairedItem` and `$evaluateExpression()` removed | No: neither appears in any workflow | None | - |
| Always Output Data on multi-output nodes | Yes, inactive only: two inactive workflows set `alwaysOutputData` | Review in the Migration Report before W3 | - |
| Gmail Trigger below 1.4 runs as 1.4 | Yes, inactive only: one inactive workflow has Gmail Trigger 1 and 1.1 | Review before activating it | - |
| Execute Sub-workflow Local File and URL sources removed | No: both nodes use the database source | None | - |
| Chat Trigger WebSocket frames are JSON | No: no custom chat client | None | - |
| Larger SSRF block list, lower Compression limits | No: SSRF protection is not enabled here and no Compression node is used | None | - |
| `N8N_PRE_EXECUTE_ERROR_CREATES_EXECUTION`, `N8N_DB_PING_TIMEOUT`, `N8N_WORKFLOW_TAGS_DISABLED`, in-memory binary mode removed | No: none is set | None | - |
| Chat Hub off by default, import from URL removed, Ask AI tab removed | No for the two active workflows (Task Runner Warm-up, Hermes Blog Ingestion) | Confirm Instance AI still starts in the isolated test | Add `chat-hub` to `N8N_ENABLED_MODULES` only if needed |
| Task runners (`n8n-task-runners.json`, `n8n-runner-vm-hardening.cjs`) | Partly: both launcher paths (`/opt/runners/task-runner-javascript/dist/start.js`, `/opt/runners/task-runner-python/.venv/bin/python`) exist in `n8nio/runners:3.4.4` (observed), Node is v26.13.0; the hardening preload wraps `vm.createContext` | Keep both files; confirm a Code node runs under the preload in the isolated test | Image rollback with the bundle |

The two active workflows are `n8n Task Runner Warm-up` and `Hermes Blog Ingestion`; 12 workflows exist in all.

###### Drain and resume (D-UPGRADE-T03)

RUN-0053 now has the W3 order as [판본 갱신 drain과 재개](../../../05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md#판본-갱신-drain과-재개): stop the main (the only intake in queue mode), wait until the Bull `active`, `wait` and `delayed` keys are `none` and no `new` or `running` execution remains (the existing read-only queries), stop the worker and runners, take a logical `pg_dump` of the n8n database (the rollback point, since `mng-pg` holds other databases) and a pgBackRest full, start the new main first for its migrations, then the worker and runners, and check the active workflow count and the `HermesBlogIngest` `activeVersionId`. No Airflow DAG calls n8n, so Airflow keeps running. Commands were made exact from existing ones, so no new script was added.

###### Handoffs (D-UPGRADE-T07)

These are named only; nothing is implemented for another owner:

- **D-OBS:**
  - the DCGM metric renames in rules and dashboards;
  - alerts for a Valkey, SeaweedFS or Loki version change;
  - HDD temperature (from TSK-0041).
- **D-TUNE:** per wave, the actual version, the changed options, the effective settings and the known bottleneck, chiefly IO pressure (some avg60 about 15). A version change is not tuning.
- **D-N8N:** the W3 bundle (major decision, custom nodes, OpsflowSmtp, encryption key).
- **D-CLIENT:** the Hermes webhook path stays the same through W3.
- **D-AGENT:** none from stage 1.
- **D-ACCEPT:** each wave's receipt.
- **Wiki (separate repository):** the Docker side keeps Qdrant 1.20.x, PostgreSQL 18.7, SeaweedFS S3 and the TLS and network contract. Endpoints, roles and secret references do not change in any wave. No app schema, API or worker work is planned here.

###### v19 D-CI: hosted Python candidates (2026-12-11)

TSK-0035 (completed) holds the accepted 3.14.10 alignment; it is not reopened. v19 prompt 01 is recorded here as the update owner (E29, E30):

- T01 drift: NO_CHANGE. All five `python-version` declarations in `.github/workflows` are `3.14.10`; the trusted jobs still call the interpreter by the absolute `TRUSTED_PYTHON_PATH`; no workflow changed since `45bd10605`. The four executed jobs and the static publish job stay as recorded in TSK-0035.
- T02 candidates: the `actions/python-versions` manifest (last commit `b401df7cfbd4`, 2026-12-09 04:34 UTC) lists 3.14.11 and 3.15.3 as stable with Linux x64 artifacts for Ubuntu 22.04, 24.04 and 26.04; the Docker jobs declare `ubuntu-latest` and ran on 26.04. Hosted releases `3.14.11-48195171397` and `3.15.3-48195386273` were published 2026-12-09 00:39:26 and 00:44:26 UTC, so the 168-hour wait ends 2026-12-16 09:39:26 and 09:44:26 KST (the earlier values still hold). An artifact is not a job run. No POL-0086 emergency exception is recorded, so neither is adopted before then. 3.15.3 is a minor-line change and needs its own compatibility review; it is not promoted automatically.
- T03, T04: NOT_RUN until a candidate is adopted. The lock is not regenerated without need; the cache stays disabled or keyed by OS, arch, patch and lock.
- T05: resume on 2026-12-16 09:39 KST with 3.14.11 in one change across all jobs, its lock markers and hash install checked on the hosted runner; then the hosted run is the evidence. The application images, Airflow and LAB Python do not follow.
- T06 to W-CI (Wiki): the applied runtime is 3.14.10; 3.14.11 is a candidate from 2026-12-16 09:39 KST and 3.15.3 a separate minor review; interpreter by absolute path, hash-pinned lock, no cross-patch cache. The Wiki checks its own declaration first and keeps its own runner type.

###### W2/W1b window of 2026-12-11 (missed) and the next one

- W2 #1496 merged at 03:48 KST (`d42a18b31`) after the nightly backup (success 03:35:54); source pins only, nothing recreated.
- The W1b #1495 branch update at 04:18 KST failed with a merge conflict in the update ledger and release lookups (W2 had changed both), and the waiting script did not stop on that answer, so the 04:35–06:20 window passed with nothing applied. The running services keep their previous images; nothing starts Compose automatically, so the merged W2 pins do not apply by themselves.
- The conflict was resolved at 07:2x KST (`ac3b2b619`): release lookups keep both review rounds; the update ledger takes main's rows plus W1b's kafka-exporter, pyroscope and registry rows and rebinds 16 rows. Merging main's rows matters: the merge script had first carried the branch's stale `loki` row over W2's updated one, which the rebind refused. #1495's title and body were corrected to its three-service diff (SearXNG is not part of it). #1495 then passed CI and merged at 07:3x KST (`1dadf0680`), again source pins only.
- Next window, the recommended one with the same conditions (after the nightly backup, before the research window): 2026-12-12 04:35–06:20 KST, `w2w1b-apply.sh all` from a clean `main` checkout, one service at a time. The D-STORAGE t0 follows it.

###### Valkey 9.2.2 under the POL-0086 security exception (2026-12-11)

Valkey 9.2.2 (released 2026-12-09 02:45:35Z; `9.2.2-alpine` index `sha256:ae04a502…b63b21a` pushed 08:18:05Z) fixes eight CVEs: script debugger use-after-free and overflow, RESTORE and FUNCTION RESTORE overflows, HSETEX overflow, Lua state use-after-free, and two Sentinel flaws. Every path needs an authenticated client; none of the three instances runs Sentinel; `mng-valkey` is published on the LAN but HYHOME-LAN-GUARD admits only this host and the k3d networks. The 168 h wait ends 2026-12-16 17:18 KST. The owner chose the emergency exception on 2026-12-11 (asked with that exposure stated; approval 03:32:26Z).

One exception per service (POL-0086-R61), each for `valkey/valkey:9.2.2-alpine` at that exact digest, advisory <https://github.com/valkey-io/valkey/releases/tag/9.2.2>, approved by @buenhyden, `not_before` 2026-12-11T03:32:26Z, `expires_at` 2026-12-16T08:18:05Z (when the normal wait would end), `consumed` false until applied: `SEC-EXC-20261211-dev-valkey`, `SEC-EXC-20261211-mng-valkey`, `SEC-EXC-20261211-firecrawl-redis`. The release-age gate passes each through its exception and still requires compatibility, backup and restore, and the apply (E31). The pins, the ledger rebind (23 rows) and the tech-stack projection change together (E32).

Apply plan: per service, `BGSAVE` and a copy of the RDB, recreate with `--no-deps`, then health, `INFO server` version and a read and write with the service's own client; rollback is the previous pin with the saved RDB. `dev-valkey` and `firecrawl-redis` right after merge; `mng-valkey` inside the W3 window while n8n is stopped. Each exception is marked consumed in the apply record.

###### W3 applied and v20 D-UPGRADE status (2026-12-11)

- **W3 (#1492, merged 17:19:5x KST, `7d046d4c7`)** applied per RUN-0053 row 71 from 17:20 to 17:38 KST: main stopped; drained (0 executions `new` or `running`); worker, task runner and sandbox stopped; `pg_dump` (`n8n-20261211T082201Z.dump`, 776K) and pgBackRest full `20261211-082202F` (126.2 MB); n8n 3.4.4 main first (3.x migrations completed), then worker 3.4.4, runners 3.4.4 and sandbox 1.17.0, all healthy; active workflows 2/12 as before and `HermesBlogIngest` `activeVersionId` `10fa35ec…` unchanged (E37). Rollback after 3.x wrote the database is the restore of that dump, not an image swap.
- Two differences from the runbook text, both recorded: the queue drain was read from `execution_entity` (every queued or running job has a `new` or `running` row) because the runbook's Bull read needs the inspector password, which this agent does not read; and the build ran per service, so main and worker got different image IDs (Compose stamps the service name into each build). Main was recreated at 17:47 KST with `--no-build` on the worker's image, so both run `538c405bf152` (E38). RUN-0053 step 5 now builds once and starts every service with `--no-build`.
- **Valkey exceptions consumed:** `dev-valkey` and `firecrawl-redis` at 14:56 KST, `mng-valkey` inside the W3 window at 17:28 KST (Airflow had no running or queued task). Each was stopped (Valkey persists on a clean shutdown), its `/data` copied to `~/.local/state/hy-home/valkey-upgrade/`, recreated on the 9.2.2 pin and found healthy with `valkey-server` v=9.2.2; Firecrawl's workers reconnected. The authenticated read and write probe of the plan was not run here (it needs the Valkey passwords); the services' own authenticated healthchecks passed (E39). `SEC-EXC-20261211-dev-valkey`, `-mng-valkey` and `-firecrawl-redis` are consumed.
- **D-CI (v20):** no workflow change since `45bd10605`; five declarations at 3.14.10; the hosted manifest is still at commit `b401df7cfbd4` with the same 3.14.11 and 3.15.3 tags and publish times, now also for arm64; eligibility stays 2026-12-16 09:39:26 and 09:44:26 KST (E40). `NO_CHANGE`.
- **Candidates (v20 T02):** Grafana 13.4.0 (13.3.2 pinned; a minor step), registry 3.1.4 (3.1.3 pinned), MLflow 3.18.1 (3.18.0) become eligible on 2026-12-16 at about 00:30, 08:32 and 15:45 KST by release time; the image push time decides. Neo4j 5.26.34's changed digest stays `UNBOUND_CURRENT_TARGET`; Neo4j does not run in HOME. Pyroscope 2.5.1 and registry 3.1.3 are pinned and apply with W2/W1b.
- **Traefik rollback pair (T07):** the v3.7.13 override parses the current static configuration (no unknown field; both images stop only at the metrics bind of an isolated run), so the pair is valid and kept for the 2026-12-12 recreate. `NO_CHANGE`.
- **Local image scan (T04, handed from D-FIRE):** no registered route scans a local service image; the only Grype route is the sample-service rehearsal. Owner decision 2026-12-11: leave it `NOT_RUN`.
- **Still open:** W2/W1b and the Traefik and `searxng-gate` recreates in the 2026-12-12 04:35 KST window.

###### Owner exception: hosted Python 3.14.11 before its wait (2026-12-11)

The owner directed at 23:5x KST that the D-CI candidate be adopted now rather than at the end of its 168-hour wait (2026-12-16 09:39:26 KST), and chose 3.14.11 alone; 3.15.3 stays a separate minor review. This is an owner exception, not a POL-0086-R61 security exception: R61 limits that route to urgent or serious security fixes, and no such need was claimed. `actions/python-versions` publishes `3.14.11` for Linux x64 on Ubuntu 22.04, 24.04 and 26.04 (release `2026-12-09T00:39:26Z`). The five hosted declarations (`ci-quality.yml` four, `publish-release.yml` one) and the workflow contract test move from 3.14.10 to 3.14.11 together; the contract's other-patch drift case now derives 3.14.9 from the new pin. TSK-0035 is terminal and is not edited; the pull request's own hosted run is the runtime evidence, and no release is published by this change.

###### Owner exception: Grafana, registry and MLflow before their wait (2026-12-11)

The owner directed at 23:5x KST that the three v20 T02 candidates be adopted now rather than at the end of their 168-hour wait. This is an owner exception, not a POL-0086-R61 security exception: R61 limits that route to urgent or serious security fixes and none was claimed. The gate still applies its other checks; each exception record names one service, the exact target and digest, the official release page as `advisory`, approval by @buenhyden at 2026-12-11T14:50:00Z, `not_before` now and `expires_at` 2026-12-16T15:00:00Z, and is consumed by its live apply. The gate labels any exception pass `security_exception`; the label is the gate's, the reason here is the owner's direction.

| Service | Current pin | Target and index digest | Published (gate input) | Gate without / with exception |
| --- | --- | --- | --- | --- |
| `grafana` | 13.3.2 | 13.4.0 `sha256:0dcf4655…0d68b2` | release 2026-12-08T15:30:18Z (Docker Hub push 10:11:53Z) | WAIT until 2026-12-15T15:30:18Z / PASS |
| `registry` | 3.1.3 (runtime 3.1.2) | 3.1.4 `sha256:638d463b…5df1e7` | image push 2026-12-09T20:38:39Z (release 2026-12-08T23:32:37Z) | WAIT until 2026-12-16T20:38:39Z / PASS |
| `mlflow` | base v3.18.0, tag `3.18.0-local` | base v3.18.1 `sha256:1e80413d…180607`, tag `3.18.1-local` | image built 2026-12-09T06:47:15Z (release 06:45:37Z) | WAIT until 2026-12-16T06:47:15Z / PASS |

- Advisories: the four high registry advisories (GHSA-pww6-g7jw-m9xp, GHSA-25cg-9hf8-v4m6, GHSA-gc9g-7q8j-mr8f, GHSA-4w35-5628-h8rf) affect 3.1.2 and earlier; the running registry is still 3.1.2 because W1b's 3.1.3 apply waits for the 04:35 window, so this update also closes them at runtime. Grafana and MLflow published no repository advisory after 2026-11-20.
- Compatibility: Grafana 13.4.0 drops the deprecated `alertId` annotations query parameter; no provisioning file here uses it. MLflow 3.18.1's notes name no schema migration.
- Records: review round `sec01_fresh_review_20261211_owner_exception` in `release-lookups.json`; the ledger rows are re-bound (`ledger_rebind --accept-image-updates`) and aligned to the round; the MLflow local-tag review names 3.18.1 on both sides; `sync-tech-stack-versions.sh --write` moved the local tag.
- Apply (live, separate step): Grafana with a `grafana-data` volume copy, MLflow with a `pg_dump` of its database, registry in the W2/W1b window with the window script's pin moved from 3.1.3 to 3.1.4.

###### 2026-12-12 apply: W2/W1b and the owner-exception images

The 04:35 window did not run: this session was waiting on an owner question until 07:33 KST, inside the 06:30–08:00 freeze agreed with blog-data. The owner moved it to 08:00 ("08:00 직후 바로"). The window script's time gate became 08:00–12:00 and its registry pin moved from 3.1.3 to 3.1.4 so that one recreate covers W1b and the exception (the script keeps its per-service volume copy, health wait and stop-on-failure).

- Grafana 13.4.0 (2026-12-12 00:24–00:43 KST): the full volume copy stalled at 62–68 % host I/O pressure (a `docker run` copy container was never created in 7 min; a `docker cp` of the stopped container reached 639 MB in 5 min), so `grafana.db` alone was copied (14.8 MB, `PRAGMA integrity_check` ok; the partial full copy is kept as such). Two overlapping `compose up` calls raced (one reported a name conflict); one recreate won, no stray container remains, Grafana is healthy on 13.4.0.
- MLflow 3.18.1 (08:05–08:10): `pg_dump -Fc mlflow` (158 KB, 71 table-data entries), image `hy-home/mlflow:3.18.1-local` built, recreated, healthy, `mlflow --version` 3.18.1, no error or migration line.
- W2/W1b (08:10–08:55, `DONE all`): kafka-exporter v1.12.0; registry 3.1.2 → 3.1.4 (volume copy 4.2 GB); pyroscope 2.4.4 → 2.5.1; qdrant v1.20.2 → v1.20.3; loki 3.7.10 → 3.7.11; dev-pg TimescaleDB 2.32.1 → 2.32.2 with `ALTER EXTENSION timescaledb UPDATE` in `postgres` and `template1`. All six healthy. Copies under `~/.local/state/hy-home/w2w1b-20261211/`, Grafana and MLflow copies under `~/.local/state/hy-home/upgrade-1212/`.
- The three owner-exception records (grafana, registry, mlflow) are consumed by these applies. The registry runtime no longer carries 3.1.2, so the four high advisories that affect 3.1.2 and earlier are closed at runtime.

###### Owner decision: D-CI stays on the latest 3.14 patch (2026-12-12)

The owner decided that hosted CI keeps the newest 3.14 patch (3.14.11 since #1648) and does not move to 3.15; the 3.15.3 minor review is closed as not adopted. A later 3.14 patch follows the normal 168-hour wait.

###### n8n 3.5.6 security update (2026-12-14)

The n8n security update of 2026-12-10 (n8n community forum, signed by the n8n Security Team; mail from `security@info.n8n.io`) lists eight advisories, two high (GHSA-crff-57pm-j5ph stored XSS through credential field expressions, GHSA-wmc2-39vm-5q69 prototype pollution that lets a Member run code on the host). Fixed versions are 1.123.106, 2.50.9, 3.5.6 (stable) and 3.6.1 (beta), so the W3 runtime 3.4.4 is affected. The owner asked for the version PR on 2026-12-14 ("PR 만들기").

- Bundle: n8n, n8n-worker and the runner move together to 3.5.6 (POL-0086-R42/R43). `n8nio/n8n:3.5.6` index `sha256:9a233a6b…eb03` and `n8nio/runners:3.5.6` index `sha256:258b1716…2200`, both pushed 2026-12-10T08:06:13Z; tag `n8n@3.5.6` is commit `e0804bab` of 2026-12-10. OpsflowSmtp moves to `n8n-workflow` 3.5.3, the version in that tag's `packages/workflow/package.json`. The sandbox stays 1.17.0.
- Release age: 168 h ends 2026-12-17T08:06:13Z (17:06 KST). Merging earlier needs an owner POL-0086-R61 security exception record; none exists.
- Apply: runbook RUN-0053 "판본 갱신 drain과 재개" steps 1–7 after the merge, with the n8n `pg_dump` and pgBackRest full backup first; rollback restores that dump with the 3.4.4 image.
- Not verified: per-advisory affected ranges on the GitHub advisory pages (not readable from this session), the bundled `n8n-workflow` inside the image (checked by the Dockerfile assertion at build), and the version running on HOME.

###### n8n sandbox service 1.18.1 alignment (2026-12-15)

The owner instructed on 2026-12-15 that n8n-related services follow the n8n update. n8n 3.5.6 (tag `n8n@3.5.6`, commit `e0804bab`) uses `@n8n/sandbox-client` 1.4.0 and names no sandbox service version; upstream `docs/RELEASE.md` supports the API, runner and sandbox images only at one shared version, with no compatibility matrix.

- Target: `service/v1.18.1` (2026-12-07T09:38:56Z), the newest final release past the 7-day age. API index `sha256:153d8785…9e1e` (certs and API services), runner-dind `sha256:de9d77c3…d08f`, sandbox `sha256:c8d26dc6…64be` (`SANDBOX_RUNNER_DOCKER_SANDBOX_IMAGE`). `service/v1.19.0` (2026-12-11T12:27:36Z) waits until 2026-12-18T12:27:36Z.
- Upstream changes since 1.17.0: `SANDBOX_RUNNER_CODE_SANDBOXES_ENABLED` became `SANDBOX_RUNNER_SANDBOX_KINDS` (default `general`; neither is set here); the API requires `SANDBOX_API_RUNNER_API_KEY` at startup (already exported from its secret file); the API image user is pinned to `100:101`, the ids it already used. Ports, mTLS files, `bootstrap-mtls.sh` options and `/healthz` are unchanged.
- Runners `3.5.6` and OpsflowSmtp `n8n-workflow` 3.5.3 already match n8n 3.5.6 (n8n 3.5.6 ships `n8n-workflow` 3.5.3; 3.5.6 does not exist), so they stay.
- Apply: after the merge, pull and recreate `n8n-sandbox-certs`, `n8n-sandbox-api` and `n8n-sandbox-runner-1` (profile `n8n-sandbox`); the runner's inner dockerd pulls the 1.18.1 sandbox image on start. Not verified: signatures, SBOM, scan and the sandbox on HOME.

###### n8n opsflow build stall fix (2026-12-15)

The n8n 3.5.6 image build hung for 30–50 min, twice, in the `opsflow-builder` stage. Cause: `npm ci` wrote `node_modules` in one RUN layer and `npm prune --omit=dev` renamed and removed it in a later one, so overlayfs copied the lower-layer tree up under BuildKit on this HDD host (IO pressure 50–60%). Change: both `Dockerfile` and `dev.Dockerfile` copy the package files, sources and `tsconfig.json` in one COPY and run `npm ci`, `tsc`, `npm prune` and the artifact copy in one RUN; every flag and the hash step are unchanged, and `test_n8n_outbox_contract` asserts the single layer.

###### n8n 3.5.6 live apply and Alpine 3.25.0 rebuild (2026-12-15/16)

Times are UTC.

- **Owner exception.** On 2026-12-15 the owner directed the n8n upgrade ahead of the release-age wait ("n8n도 예외로 이번에 업그레이드를 진행한다"); the gate's `eligible_after` was 2026-12-17T08:06:13Z (E47). The reason is the 2026-12-10 security advisories (E46).
- **Attempt 1 (12:46Z, E52).** The owner drained n8n (Valkey queue none, PostgreSQL running 0). `pg_dump` wrote `n8n-20261215T124725Z.dump` (983221 B) and pgBackRest took full backup `20261215-124731F`. The image build timed out in `opsflow-builder` at `npm prune` (overlayfs copy-up under HDD IO pressure), so 3.4.4 was restored: main restarted at 13:35Z and was healthy at 13:44Z, about 1 h of outage. The database was not migrated.
- **Build fixes (E53, E54).** PR #1718 (`3d08f5fa0`) moved the opsflow build into one npm layer. The build then failed in `font-builder`, because PR #1713 had moved that stage to Alpine 3.25.0 while its apk pins were for 3.24. PR #1719 (`095c6f3b6`) pins fontconfig 2.18.4-r0 and font-noto 2026.12.01-r0. The build finished at 15:35:23Z: image `402b5d3764fe`, `n8n --version` 3.5.6.
- **Attempt 2 (E55).** The owner drained n8n at about 15:37Z. `pg_dump` wrote `n8n-20261215T153842Z.dump` (966633 B) and pgBackRest took full backup `20261215-153844F`. Main 3.5.6 was healthy at 15:43:30Z after its migrations (through DropAppVisibility and AddCollectTracesToAgents). Worker and runners 3.5.6 and the sandbox 1.18.1 services (api, certs, runner-dind; PR #1716 `33ff58a09`) were healthy, and main and worker ran the same image. Active workflows: 10 of 13. HermesBlogIngest kept `activeVersionId` `10fa35ec-14c0-4afc-aedf-14a7a1482f79`. A webhook call without a token returned 403. OpsflowSmtp runs nodemailer 10.6.3 (PR #1684).
- **Task runner (E56, E57).** The JavaScript task runner then failed the launcher health checks ("Found runner unresponsive (6/6)", "Task request timed out"; execution 2340 ended in error, 2341 was left running) until it registered at 15:47Z. Runners 3.5.6 run Node 26.14, which needs `--no-experimental-webstorage` before the VM hardening preload. PR #1720 (`b3ae6d3bd`) adds it. The runner was recreated at 16:08Z; launcher-javascript and launcher-python registered and no runner was reported unresponsive after that.
- **Alpine 3.25.0 (E58, E59).** PR #1713 (`0afa62208`) moved the local Alpine images to 3.25.0. Rebuilt and recreated: gatus `faefdd357bb5`, tempo `c744730a6647`, loki `b76013eec039`, oauth2-proxy `cf94c2c34988`. All are healthy and report 3.25.0 in `/etc/alpine-release`; oauth2-proxy `/ping` and `/ready` answer OK. Rollback tags are `<repo>:rollback-alpine324`. The first gatus build failed on TLS handshake timeouts to proxy.golang.org (transient) and succeeded on retry.

###### Owner exception: six image updates before their wait (2026-12-16)

On 2026-12-16 the owner directed that the waiting image updates through python be applied now ("python까지 버전 업데이트는 지금 진행한다"). This is an owner exception to the 168-hour wait, not a POL-0086-R61 security exception; no exception record is written and every candidate still gates WAIT (E60). Each index digest was verified with `docker buildx imagetools inspect` and is the same kind as the current pin.

| Image | Current pin | Target and index digest | Files | Gate `eligible_after` |
| --- | --- | --- | --- | --- |
| `amazon/aws-cli` | 2.42.7 `ada60c30…` | 2.43.7 `7c55c4b0…` | `infra/04-data/seaweedfs/docker-compose.yml` (seaweedfs-buckets) | 2026-12-17T19:12:33Z |
| `amir20/dozzle` | v11.6.0 `1c9b6b9f…` | v11.6.2 `eb26b30a…` | `infra/06-observability/dozzle/docker-compose.yml` | 2026-12-18T00:28:20Z |
| `grafana/tempo` | 3.1.1 `64e2fbd5…` | 3.1.2 `9864b014…`, local tag `hy/tempo:3.1.2-seaweedfs` | `infra/06-observability/tempo/Dockerfile`, `infra/06-observability/docker-compose.yml` | 2026-12-17T12:05:12Z |
| `traefik` | v3.8.0 `00c97349…` | v3.8.2 `27266078…` | `infra/01-gateway/traefik/docker-compose.yml` | 2026-12-17T19:43:54Z |
| `node` | 26.13.1-alpine3.24 `6bd9ab43…` | 26.15.0-alpine3.24 `5ad993aa…` | `infra/07-workflow/n8n/Dockerfile`, `dev.Dockerfile` (opsflow-builder) | 2026-12-16T17:24:06Z |
| `python` | 3.15.2-alpine `0f9552bb…` | 3.15.3-alpine `ea999940…` | crawl4ai, firecrawl and `gate.Dockerfile`, searxng, restic | 2026-12-18T23:52:45Z |

- Python digest: the candidate `f45f653b…` is the tag's earlier index; Docker Hub replaced it on 2026-12-14T17:08:14Z with `ea999940…`, which rebuilt only `linux/riscv64` (amd64 still created 2026-12-11T23:52:45Z). The pin uses the live index. The current `0f9552bb…` was likewise an earlier 3.15.2-alpine index. No apk package is pinned in `gate.Dockerfile` or the python Compose services, so nothing else moves.
- Traefik: 3.8.0 is in the affected range of GHSA-h422-c34x-hh7w, GHSA-m3gr-xf9r-m4pm, GHSA-mr26-95m4-7g93 and GHSA-wggr-xpvg-397w (all high, fixed in 3.8.1); none of 102 published advisories covers 3.8.2. Migration notes: from 3.8.1 the file provider fails a servers transport whose `rootCAs` file exists but cannot be read, which applies to `openbao-tls` (`/openbao-ca/ca.pem`); the file is readable in the running container (E61), so it is not affected. From 3.8.2 Traefik logs a post-quantum warning for TLS options and servers transports that allow TLS below 1.3 (a warning only). No WASM plugin, `curvePreferences`, Kubernetes provider or servers-transport `minVersion` is configured. The rollback overlay `compose.window-ca.override.yml` stays on v3.7.13.
- Other advisories: dozzle has 15 published, the newest affecting 11.5.0 and earlier; tempo 3.1.2's notes list dependency security fixes and its one repository advisory does not cover it; aws-cli GHSA-47cw-3xjw-5wgj (2026-12-15) covers 2.36.0 up to 2.39.1 only; cpython has no published repository advisory. Newer releases not selected: dozzle v11.6.3, aws-cli 2.44.0 and 2.44.1.
- Records: `sync-tech-stack-versions.sh --write` moved the projection and the tempo local tag; `sync-update-ledger.sh --write` re-bound 36 rows; `ledger_rebind` reports no hash-only drift. Review round `sec01_fresh_review_20261216_owner_exception` in `release-lookups.json` covers the ten bound rows (tempo, traefik, dozzle, seaweedfs-buckets and six python rows) and the tempo local-tag review names 3.1.2, as MLflow's did on 2026-12-11. The node stage is a build input with no row of its own.
- Not changed: `labs/storybook/nextjs/Dockerfile` (`NODE_IMAGE` 26.13.1) and the hosted CI `node-version` 26.13.1 are separate pins outside this change.
- Apply (live, separate step): not done. Each service needs its own approved recreate; n8n and tempo need an image build.

###### Closing 2026-12-16

Source: user

On 2026-12-16 the user directed, ahead of P17, that the Stage 03 items that can legitimately be closed are closed; the owner, @buenhyden, accepted the outstanding criteria on 2026-12-15 ("모두 수용"). Every criterion this Task decides is accepted, every Plan pair it holds has a PASS row and no required non-PASS row is unresolved, so it is completed. The open items under Remaining Conditions stay with the owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0042 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0042 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0042 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- **Composite local tags (T04, 2026-12-06):** `ledger_rebind` refused the W2 dev-pg rename `18.7-ts2.32.1-pgbackrest2.60.1-r1` → `18.7-ts2.32.2-pgbackrest2.60.1-r1` because `local_image_tags` read no version for a composite tag, and the draft PR #1496 had swapped `expected_image` at runtime to write it. `local_image_tags` now reads each component (`ts`, `pgbackrest`) from its Dockerfile source and keeps the leading version and `-r` counter, and rows that run a built sibling's image follow that sibling (`expected_for`); #1496 redoes the rename through the normal `ledger_rebind --accept-image-updates` path, replacing the workaround.
- **Owner decisions, 2026-12-06:**
  - n8n takes the newest 3.x. That is 3.4.4 today (index digest `sha256:239af82b5092901ccf086942e1312a535faf6e329053ba653dad310eba119d19`, runners `sha256:0846ef45c5d45fb24d75cc30d501c50b6d4afbbc1acbb29d3c6ae73e091e1981`). It is fixed as the W3 target and not replaced by each newer patch; the major approval under POL-0086-R45/R59 is this decision, while the apply still needs the backup and the approval at the merged SHA.
  - SearXNG takes the newest tag, `2026.12.4-e734a72f5` (`sha256:a20a461d9fc6b6ac3715291d8aa2b180ba0ce479a0663cbe068a5ee95e77f7b9`). Docker Hub gives only a push time (2026-12-04 13:07:57 UTC), which the owner's manual review under POL-0086-R18/R19 accepts as the age basis: earliest 12-11 22:07 KST. It joins W1.
  - W4 proceeds as the row above, owner-run.
  - The k3d cluster `hyhome` belongs to the owner and runs Kubernetes.
- **Stage 2:** source pin PRs per wave, each passing the release-age gate on its digest and rebinding the ledger.
- **Stage 3:** the live apply per wave, after G0 to G2.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0046 | W45 | observation | HOME, 2026-12-06 09:20 KST, `5cb6e7383` | docker CLI 29.9.2, Compose 5.8.1, gh | `docker compose --profile '*' config --format json` (image fields only); `docker ps -a`; `docker inspect`; `docker image inspect`; `gh api repos/<repo>/releases`; `docker buildx imagetools inspect <tag>` | 0 | PASS | 91 declared, 65 running, 8 stopped, 18 not deployed; ten running behind merged source; classification and candidate digests under Targets; no environment value read | true | - |
| E02 | AC-0046 | W45 | automated | `update-ledger.json` at `5cb6e7383`, unchanged by this branch | Python 3.12 | `python3 -m scripts.lib.supply_chain.latest_version_gate --input infra/09-platform-ops/security-updates/update-ledger.json` | 2 | FAIL | `ready: false`, `missing_services: 0`, `unexpected_services: 0`, `deployed: false`, `verified_external_facts: false`: the ledger has the right membership but no deployment or vendor verification. This is the main-branch state, not a regression | false | - |
| E03 | AC-0046 | W45 | automated | New gate test before the module existed | Python 3.12 unittest | `python3 -m unittest tests.lib.supply_chain.test_release_age_gate` | 1 | FAIL | Witnessed RED: `ModuleNotFoundError: scripts.lib.supply_chain.release_age_gate` | true | - |
| E04 | AC-0046 | W45 | automated | Branch with the gate | Python 3.12 unittest | `python3 -m unittest tests.lib.supply_chain.test_release_age_gate` | 0 | PASS | 7 tests: wait, pass at exactly 168 h, no timestamp refused, valid exception passes and names the other gates, eight exception refusals, wait before `not_before`, CLI exit codes | true | E03 |
| E05 | AC-0046 | W45 | observation | 12 wave candidates with official `published_at` and index digest | Python 3.12 | `decide()` from `scripts.lib.supply_chain.release_age_gate` at 2026-12-06 09:30 KST | 0 | PASS | Loki 3.7.11 PASS; the other 11 WAIT with the earliest times in the wave table | true | - |
| E06 | AC-0046 | W45 | automated | Branch head | Python 3.12, markdownlint-cli2, ruff | `check-script-manifest.py`; `python3 -m unittest tests.lib.test_surface_ownership tests.lib.supply_chain.test_release_age_gate tests.lib.supply_chain.test_update_gates`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode all --changed`; markdownlint; ruff | 0 | PASS | Manifest and workflow contract PASS; surface ownership, the gate suite, `test_update_gates` and the workflow contract tests OK; metadata 47 selected, 0 violations; links no failure (2 pending dispositions); markdownlint 0 errors on 4 files; ruff clean; corpus lifecycle 0 violations | true | - |
| E07 | AC-0046 | W45 | observation | W4, owner-run 2026-12-06 09:03:59 KST, and the recovery until 09:52 KST | docker CLI 29.10.1, `owner-window.sh`, kubectl in `k3d-hyhome-server-0` | `docker version`; `owner-window.sh status`; RUN-0103 `agent-restart` (owner); `kubectl get pods -n external-secrets`; `kubectl get externalsecrets -A` | 0 | PASS | Engine and CLI 29.10.1, containerd 2.4.2-3; first `agent-restart` `issue rc=1`, journal `rolled_back` under IO avg60 about 83; rerun with k3d stopped `issue rc=0`, journal `complete`, Agent healthy, 8 `.txt` 0640 and 7 `.version` 0600; k3d 4 nodes Ready, External Secrets 3/3 Running, 8 ExternalSecrets Ready; no container unhealthy afterwards. Ran before t1, so the first t0 is void | true | - |
| E08 | AC-0046 | W45 | observation | W0a, owner-approved, 2026-12-06 00:58:30 to 01:05:11 UTC at `ea6be9c78` | Compose 5.8.1, Prometheus API | `docker compose up -d --no-deps alertmanager mng-valkey-exporter dev-valkey-exporter`; `docker inspect`; Alertmanager `/api/v2/silences`; Prometheus `/api/v1/targets` and `redis_up` | 0 | PASS | alertmanager v0.35.1 `sha256:4e3d029e…`, both exporters v1.99.0 `sha256:7c3fbd30…`, all healthy, targets up, `redis_up` 1 and 1, silences 3 (2 active) before and after | true | - |
| E09 | AC-0046 | W45 | observation | D-STORAGE t0 retake, 2026-12-06 10:07:16 KST | Python 3.12 | `python3 scripts/operations/storage-write-rate.py collect ~/.local/state/hy-home/storage-write-rate/2026-12-06b t0` | 0 | PASS | 71 containers, boot `5bcc7d1b`, IO some avg60 18.5 at capture; G0 is now t1 at or after 2026-12-07 10:08 KST | true | - |
| E10 | AC-0046 | W45 | observation | Release notes of every remaining target; n8n v3.0 breaking-changes page; `n8nio/n8n:3.4.4` and `n8nio/runners:3.4.4` by digest; n8n database read-only | gh API, docker CLI, psql | `gh api repos/<repo>/releases/tags/<tag>`; `gh api repos/n8n-io/n8n-docs/contents/docs/changelog/v30-breaking-changes.md`; `docker run --rm --network none <image>` version and path checks; read-only `workflow_entity` node-type scan | 0 | PASS | Compatibility tables above: n8n needs `OFFLOAD_MANUAL_EXECUTIONS_TO_WORKERS` removed and OpsflowSmtp rebuilt on `n8n-workflow` 3.4.2; no other target touches this repository's configuration | true | - |
| E11 | AC-0046 | W45 | automated | Throwaway `dupg-pg` (postgres:18.7-alpine) and `dupg-n8n:3.4.4` built from this branch's `dev.Dockerfile`, internal network, generated throwaway DB password and encryption key, the tracked `hermes-blog-ingestion/workflow.json`; all removed afterwards | docker CLI 29.10.1 | `hyhome/n8n:2.49.7-local n8n import:workflow`; `dupg-n8n:3.4.4 n8n export:workflow --all` (runs migrations); `n8n start` with `EXECUTIONS_MODE=regular` | 0 | PASS | Image build passed its own assertions (n8n 3.4.4, OpsflowSmtp loads, `n8n-workflow` peer 3.4.2) in 27.5 min under IO pressure. 2.49.7 schema 370 migrations; 3.4.4 added 21 (391) in 83 s with the workflow and its `versionId` intact; 3.4.4 ready in 56 s; warnings only for the test's internal runner mode. Limit: the workflow could not be published on 2.49.7 without its `httpHeaderAuth` credential, so keeping `activeVersionId` across the migration is not exercised, and no real data was used | true | - |
| E12 | AC-0046 | W45 | observation | Owner-approved isolated migration on a copy of production n8n data, 2026-12-06 04:30–04:36 UTC; production read before the dump: 12 workflows, 2 active, 370 migrations, `Hermes Blog Ingestion` versionId `a291e3f5-390a-49bc-9a39-ef7183d082ec`, activeVersionId `10fa35ec-14c0-4afc-aedf-14a7a1482f79` | docker CLI 29.10.1, `postgres:18.7-alpine`, `docker.n8n.io/n8nio/n8n:3.4.4@sha256:239af82b5092901ccf086942e1312a535faf6e329053ba653dad310eba119d19` (official image, main process only, no runners) | `docker exec mng-pg pg_dump -U postgres -d n8n -Fc` streamed to a scratch file (production read only); `pg_restore --no-owner --no-privileges` into `dupg-mig-pg` on the internal network `dupg-mig-net`; `dupg-mig-n8n` 3.4.4 with a throwaway `N8N_ENCRYPTION_KEY` and `N8N_DISABLE_PRODUCTION_MAIN_PROCESS=true` | 1 | FAIL | Dump 809,665 B in 13.8 s; restore 80.0 s, 0 error lines. All 21 migrations finished (370 → 391), workflows 12 and active 2 unchanged, and the Hermes Blog Ingestion versionId and activeVersionId preserved. n8n then exited before readiness: `Deployment key 'signing.hmac' cannot be read with this instance encryption key` — production already holds 8 `deployment_key` rows encrypted with its own key, so 3.4.4 refuses any other key at start. Readiness, credential decryption, the custom OpsflowSmtp node and worker/runner paths are untested here: they need the production key, i.e. the W3 live apply after its backup. Cleanup: both containers, the network and the dump file removed; the volume `dupg-mig-pgdata` (copy of production n8n data) is left for the owner because `docker volume rm` is denied to the agent | false | - |
| E13 | AC-0046 | W45 | observation | Leftover container `lucid_shamir`, HOME 2026-12-06 | docker CLI 29.10.1 | `docker inspect lucid_shamir` before; `docker rm lucid_shamir` (no `-v`, owner-approved, run about 04:00 UTC); `docker volume ls`; `docker inspect openbao-agent` after | 0 | PASS | Before: state `created`, created 2026-12-06T00:25:45Z, image `hy-home/openbao:2.7.3-go1.27.4-net0.62.0-r1@sha256:240e4a88…`, one read-only mount of the named volume `hy-home-infra_openbao-agent-data` at `/openbao/agent`; left by the first W4-recovery `agent-restart` that ended `rolled_back`. After: container gone, the named volume kept, `openbao-agent` healthy | false | - |
| E14 | AC-0046 | W45 | observation | W0b Valkey, owner-approved ("7단계(W0b) 실행"), 2026-12-07 11:59:15–12:06:16 UTC at `1e7d6a3ac` | Compose 5.8.1, psql read-only, owner-run inspector and RDB export, Prometheus API | read-only n8n and Airflow in-flight queries; `docker stop n8n`, then `n8n-worker airflow-scheduler airflow-worker`; owner queue check and backups; `docker compose up -d --no-deps mng-valkey` then `dev-valkey`; `valkey-server --version`; `redis_up`; `redis_db_keys`; writers started | 0 | PASS | Drain: n8n `new`/`running` executions 0 and Airflow running, queued, scheduled, up_for_retry and deferred task instances 0 at 11:59:15Z (2 active workflows); `n8n` stopped 11:59:31Z with executions still 0; the worker and Airflow writers stopped by 12:00:18Z. Owner checks: n8n queue active, wait, delayed, paused and failed all `none`. Backups in the owner-only (0700) `~/.local/state/hy-home/w0b-20261207`: `mng-valkey.rdb` 1,599,770 B (transfer 1,599,730 B plus the 40 B EOF marker), `dev-valkey.rdb` 212 B, `mng-valkey-data.tar` 43,255,808 B, `dev-valkey-data.tar` 6,144 B. Valkey 9.2.1 `sha256:3ad5a213…`: `mng-valkey` recreated 12:03:15Z, healthy 12:03:41Z, AOF loaded (base RDB plus incr, 2.516 s), ready 12:03:45Z; `dev-valkey` recreated 12:03:56Z, healthy 12:04:15Z; both report v=9.2.1 and `redis_up` 1. Keys: mng 84 against 89 thirty minutes earlier (TTL expiry while the writers were stopped), dev 0 against 0. Writers started 12:05:11Z: airflow-scheduler, airflow-worker and n8n-worker healthy, n8n healthy 12:05:51Z; the n8n worker reports ready on queue `jobs`, Celery connected to `mng-valkey` and `celery@airflow-worker ready` at 12:06:16Z; n8n `/healthz` ok; Gatus Management Valkey checks succeed. Rollback after new writes restores these backups, because a 9.2.1-written RDB may not load on 9.1.4 | true | - |
| E15 | AC-0046 | W45 | observation | W0b SeaweedFS, same approval, 2026-12-07 12:09:53–12:33:22 UTC | SeaweedFS shell through `hyhome-seaweedfs.sh`, docker CLI, Compose 5.8.1, Prometheus API | `volume.vacuum.disable`; `fs.meta.save`; stop s3, filer, volume, master; read-only `tar` of the three volumes; `docker compose up -d --no-deps seaweedfs-master seaweedfs-volume seaweedfs-filer seaweedfs-s3`; `volume.vacuum.enable`; Loki, Tempo and MLflow logs and storage request metrics | 0 | PASS | Before: vacuum disabled and filer metadata saved (`seaweedfs-filer.meta` 7,423,565 B: 2,253 directories, 10,565 files); the four services stopped 12:10:13–12:10:46Z; cold read-only archives of master 15,872 B, volume 2,382,715,904 B and filer 76,831,744 B took about 18 min under about 60 % HDD IO pressure. SeaweedFS 4.56 `sha256:01e431db…`: started 12:28:51Z; healthy master 12:29:41Z, volume 12:30:42Z, filer 12:30:57Z, s3 12:31:28Z; vacuum re-enabled. SeaweedFS was unavailable 12:10:46–12:31:28Z (about 21 min). After: no S3-related warning or error in loki, tempo or mlflow since 12:32Z; Loki S3 requests 200, Tempo backend 200, 204 and 206; SeaweedFS targets up 4 of 4. Loki logged 179 flush failures during the outage, all retried, flush queue 0. Loki discarded 65,772 samples (`too_far_behind` 43,602, `greater_than_max_sample_age` 22,170), all in the 12:05–12:10Z bucket: old log lines re-read after the n8n and Airflow containers were started again, not new logs lost; none in the same window an hour earlier. Side observation: `K3sContainerRestarting` for argo-rollouts (5 restarts in 6 h, alert since 12:29:36Z, during the HDD IO pressure), not caused by W0b; watched | true | - |
| E16 | AC-0046 | W45 | observation | W1a, owner-run 2026-12-07 23:34:56–23:36:44 UTC at `967147a7f` (PR #1494, merged after the release-age gate) | Compose 5.8.1, docker CLI, owner-run `~/.local/state/hy-home/w1a-20261208/w1a-apply.sh` | `docker compose pull dozzle mailpit`; `docker stop mailpit`; read-only `tar` of `hy-home-infra_mailpit-data`; `docker compose up -d --no-deps dozzle mailpit`; health wait; mailpit `/api/v1/info`; `dozzle --version`; logs since 23:36Z | 0 | PASS | Before: dozzle v11.5.0 `sha256:74600d62…`, mailpit v1.34.0 `sha256:23a2ef85…`. Mailpit copy `mailpit-data-v1.34.0.tar` SHA-256 `af9d2f8b213ad79e58da5d073629731e2f7b42f2a4fe674121642ae9b4a86240` (volume 136 KiB). After: dozzle v11.6.0 healthy (started 23:36:33Z), mailpit v1.34.1 healthy (started 23:36:28Z), 2 messages kept; mailpit unavailable about 62 s (23:35:26–23:36:28Z). No error in either log; mailpit 1.34.1 logs a new warning that the API listens without `--allowed-hosts`, which changes no exposure: 8025 and 1025 are published on 127.0.0.1 only and the `mailpit-ui` route carries `sso-auth` | true | - |
| E17 | AC-0057 | W56 | observation | HOME, 2026-12-08 about 09:50 KST, `main` `358236fe7` | docker CLI, Compose 5.8.1 | `docker compose --profile '*' config --format json`; `docker ps -a`; `docker inspect` of the running root-project containers | 0 | PASS | 91 declared; 73 root-project containers, 65 running; every running pinned reference equals its declared reference; 18 local builds; `oauth2-proxy` runs as `hy-home-infra-oauth2-proxy` (no local tag); 18 declared services never created (on-demand jobs and optional profiles) | true | - |
| E18 | AC-0057 | W56 | observation | Official sources, 2026-12-08 | `gh api` releases and security advisories for 43 upstreams; postgresql.org `versions.json`; python.org releases API; PyPI JSON; Docker Hub tags | per upstream `releases/latest` and `security-advisories` (published since 2026-12-05); release notes of traefik v3.8.1, SeaweedFS 4.57, n8n 3.4.5, dozzle v11.6.1 and pg8000 1.31.7, 1.31.8 | 0 | PASS | New 7-day candidates: traefik v3.8.1 (earliest 12-14 16:47 KST), SeaweedFS 4.57 (12-15 05:02), dozzle v11.6.1 (12-13 01:23), pg8000 1.31.8 (12-11 07:19, missed in stage 1). No new advisory and no vulnerability fix named, so no security exception. Fixed targets (n8n 3.4.4, sandbox 1.17.0, SearXNG 2026.12.4) are not replaced | true | - |
| E19 | AC-0057 | W56 | automated | Branch `feat/upgrade-v15-local-tags` before the library and Compose change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.supply_chain.test_local_image_tags` | 1 | FAIL | Witnessed RED: the repository check lists `k6` and `oauth2-proxy` as untagged builds; the `${VAR:-default}` build file returns no expected image; the ledger refuses a first local tag at the base version | true | - |
| E20 | AC-0057 | W56 | automated | Same branch after the change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.supply_chain.test_local_image_tags` | 0 | PASS | 10 tests OK | true | E19 |
| E21 | AC-0057 | W56 | automated | Same branch | repository scripts | `python -m unittest tests.lib.supply_chain.test_ledger_rebind tests.lib.supply_chain.test_update_gates tests.validation.test_sec01_version_contract tests.validation.test_tech_stack_version_contract` with the tag tests (148 tests OK); `sync-update-ledger.sh --write` (2 rows re-bound, unverified); `sync-tech-stack-versions.sh --write` then `--check` (in sync, 85 repositories); `check-supply-chain-policy.py --check` (pass); `docker compose --profile '*' config -q`; `check-script-manifest.py`; `tests.lib.test_surface_ownership` | 0 | PASS | All pass. The local `run-ci-gate.py --profile changed` stops on Python 3.12.3 against the hosted 3.14.10 (the accepted D-CI E04 limit); hosted CI runs the gate | true | - |
| E22 | AC-0057 | W56 | automated | PR #1550 head `7b648aaed` | GitHub Actions `CI Quality Gates` run 47954140665 | `candidate-core` | 1 | FAIL | `test_service_runtime_compatibility`: `infra/secret-file-support.json` still keyed `OAUTH2_PROXY_CLIENT_SECRET_FILE` to `build:oauth2-proxy`, the identity of an untagged build | true | - |
| E23 | AC-0057 | W56 | automated | Branch after the registry key and `pull_policy` change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_service_runtime_compatibility`, then the supply-chain suites of E20 and E21 and `tests.validation.test_compose_baseline_gates tests.validation.test_service_wiring_contracts tests.lib.document_governance.test_operations_catalog tests.validation.test_p03_owned_docker` | 0 | PASS | 26, 174 and 310 tests OK (29 opt-in rehearsals skipped, NOT_RUN); ledger re-bound again; tech-stack projection in sync; Compose config valid. The hosted rerun is the resolving check for E22 | true | - |
| E24 | AC-0057 | W56 | automated | PR #1550 head `d236d99bb` | GitHub Actions `CI Quality Gates` run 47957023907 | `candidate-core` | 0 | PASS | All candidate jobs pass, including `test_service_runtime_compatibility`; PR #1550 merged as `6a836ceff` | true | E22 |
| E25 | AC-0057 | W56 | observation | HOME, owner-approved ("Apply the oauth2-proxy rename"), 2026-12-08 01:43:53–01:45:38 UTC at `706c41a1f` | Compose 5.8.1, docker CLI, curl | `docker compose up -d --no-deps oauth2-proxy`; health wait; `oauth2-proxy --version`; `docker events` for the container; an SSO-protected route before and after; logs since 01:45Z | 0 | PASS | Before: image `hy-home-infra-oauth2-proxy` `sha256:8528e8ea…`, healthy, route 302 to the Keycloak authorization endpoint. Build about 90 s; container stopped to started about 11 s. After: image `hy-home/oauth2-proxy:7.15.6-local` `sha256:c4fd23f3…`, `oauth2-proxy v7.15.6 (built with go1.26.10)`, healthy at 01:45:38Z, route 302 to Keycloak again, no error in the log. The old image stays on disk as the rollback | true | - |
| E26 | AC-0057 | W56 | automated | Throwaway worktree at `origin/main` `706c41a1f` with the new test copied in | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.supply_chain.test_local_image_tags` | 1 | FAIL | Witnessed RED: `test_every_repository_build_is_never_pulled_from_a_registry` lists the 20 build services without `pull_policy: build` | true | - |
| E27 | AC-0057 | W56 | automated | Branch `feat/upgrade-local-pull-policy` | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.supply_chain.test_local_image_tags` | 0 | PASS | 11 tests OK; the Compose model shows 22 builds, all `pull_policy: build`; ledger re-bound; supply-chain, version-contract, runtime-compatibility, Compose baseline, wiring and operations-catalog suites pass (counts in the PR) | true | E26 |
| E28 | AC-0046 | W45 | automated | Draft PR #1496 (W2), 279 commits behind `main`, merged with `origin/main` `8be38821f` on 2026-12-10 into `b0aa7f8d0` in a separate worktree, no force-push | git, Python 3.12 (.venv), `ledger_rebind`, `check-supply-chain-policy.py` | `git merge origin/main`; three-way merge of the W2 ledger rows; `ledger_rebind --write` (hashes only); `check-supply-chain-policy.py --check`; `python -m unittest tests.validation.test_service_wiring_contracts tests.lib.supply_chain.test_ledger_rebind` | 0 | PASS | Conflicts resolved: Loki keeps 3.7.11 with main's `pull_policy: build`; `release-lookups.json` keeps main and adds `sec01_fresh_review_20261206_w2`; the ledger starts from main and takes the fields the branch changed in the qdrant, loki and dev-pg family rows, so the 12-06 W2 review stays instead of the unverified `--accept-image-updates` mode; 21 rows and 3 include inputs re-bound; policy pass; 26 tests OK. Kept draft: a merged pin would be recreated by the next HOME `compose-start` without a plan, so it merges only at its approved, per-service apply time, scheduled off the `sdb` load (TSK-0041 E16) | true | - |
| E29 | AC-0057 | W56 | automated | `main` `1f0d0a3fc`, 2026-12-11 | git grep | `git grep -n -E "python-version" -- .github/workflows`; `git log -- .github/workflows` | 0 | PASS | Five declarations, all `3.14.10`; `TRUSTED_PYTHON_PATH` used by the trusted jobs; last workflow change `45bd10605` | true | - |
| E30 | AC-0057 | W56 | observation | GitHub `actions/python-versions`, 2026-12-11 KST, read-only | gh api | `versions-manifest.json` (Linux x64 entries); `releases` tags `3.14.11-*` and `3.15.3-*` | 0 | PASS | Manifest commit `b401df7cfbd4`; 3.14.11 and 3.15.3 stable with 22.04/24.04/26.04 x64 artifacts; published 2026-12-09 00:39:26 and 00:44:26 UTC; 168 h ends 2026-12-16 09:39:26 and 09:44:26 KST. Not adopted; no hosted job run on them | true | - |
| E31 | AC-0057 | W56 | automated | Branch `feat/valkey-9.2.2-security`; the three exception records above | Python 3.12 (.venv) | `python -m scripts.lib.supply_chain.release_age_gate --candidate <service> --exception <service>` for dev-valkey, mng-valkey and firecrawl-redis; the same without `--exception` | 0 | PASS | Each PASS `security_exception`, `still_required` compatibility, backup and restore, apply approval; without the exception WAIT until 2026-12-16T08:18:05Z (exit 1, expected) | true | - |
| E32 | AC-0057 | W56 | automated | Same branch | Python 3.12 (.venv); docker | `docker buildx imagetools inspect valkey/valkey:9.2.2-alpine`; `valkey-server --version` in the pulled image; `python -m scripts.lib.supply_chain.ledger_rebind --accept-image-updates --write`; `sync-tech-stack-versions.sh --write` then `--check` | 0 | PASS | Index digest `ae04a502…` confirmed; image reports v=9.2.2; 23 ledger rows rebound; tech-stack in sync (85 repositories) | true | - |
| E33 | AC-0046 | W45 | observation | n8n sandbox 1.17.0 images (`n8n-sandbox-service-api`, `-runner-dind`, `-sandbox`) with their pinned index digests; official release `service/v1.17.0` published 2026-11-30T13:14:28Z (GitHub releases, re-queried 2026-12-06); Docker Hub tag push 13:04:51–13:13:15Z | Python 3.12 | `python -m scripts.lib.supply_chain.release_age_gate --candidate <candidate>` at 2026-12-06T10:49Z and with `--now 2026-12-07T13:14:29Z` | 0 | PASS | All three WAIT now and PASS after the soak, `eligible_after` 2026-12-07T13:14:28Z (22:14 KST), matching the W3 wave row. The `latest_published_at` 2026-12-04T08:17:34Z in `release-lookups.json` belongs to the newer `service/v1.18.0`, not to the 1.17.0 target, so it does not move the sandbox gate to 12-11; the record is correct and unchanged | false | - |
| E34 | AC-0046 | W45 | automated | Branch `feat/n8n-3.4.4-bundle` after merging `main` `17f02446d` (merge `99d26c369`, ledger rebind `9523fe49e`), 2026-12-09 | Python 3.12 (.venv) | `python3 scripts/validation/check-operations-catalog.py` | 1 | FAIL | `service-inventory-drift`: the n8n and n8n-worker Env cells of `m0021-local-docker-service-consolidation.md` still list `OFFLOAD_MANUAL_EXECUTIONS_TO_WORKERS`, which the 3.4.4 bundle removed | true | - |
| E35 | AC-0046 | W45 | automated | Same branch after dropping that name from the two Env cells (owner: "추가 허용 (Recommended)") | Python 3.12 (.venv) | `python3 scripts/validation/check-operations-catalog.py` | 0 | PASS | operations-catalog PASS; `validate-docker-compose.sh`, `check-all-hardening.sh`, `check-supply-chain-policy.py --check` and `check-interface-policy.py` also exit 0 | true | E34 |
| E36 | AC-0046 | W45 | automated | Same branch; `sync-update-ledger.sh --write` re-bound 7 rows (hash-only); upstream `n8nio/n8n:3.4.4` pinned by digest, throwaway containers | Python 3.12 (.venv) unittest, docker | `python3 -m unittest tests.lib.supply_chain.test_ledger_rebind tests.lib.supply_chain.test_update_gates tests.validation.test_sec01_version_contract tests.lib.supply_chain.test_local_image_tags tests.validation.test_n8n_research_mail tests.lib.gate.test_github_workflow_contract tests.lib.test_surface_ownership`; then `HYHOME_INTEGRATION=1 python3 -m unittest tests.validation.test_n8n_research_mail.IsolatedImport` | 0 | PASS | 173 tests OK (3 integration-only skipped), then the research-mail flows import inactive into n8n 3.4.4 | true | - |
| E37 | AC-0046 | W45 | observation | HOME, 2026-12-11 17:20–17:38 KST, `main` `7d046d4c7` | docker, psql (read-only), pgBackRest | The W3 apply script: `docker stop n8n`; `execution_entity` new/running count; `docker stop` of worker and runners; `pg_dump -Fc`; `pgbackrest --type=full backup`; `docker compose build`; `up -d --no-deps` main then workers; active workflow count and `activeVersionId` | 0 | PASS | Drained 0; dump 776K; full backup `20261211-082202F` 126.2 MB; n8n 3.4.4 main and worker, runners 3.4.4, sandbox 1.17.0 healthy; 2/12 active; `activeVersionId` `10fa35ec…` unchanged; 3.x migrations finished | true | - |
| E38 | AC-0046 | W45 | observation | HOME, 2026-12-11 17:37–17:5x KST | docker | `docker inspect` of the image ID of n8n and n8n-worker; `docker compose up -d --no-deps --no-build n8n`; the same inspect | 0 | PASS | Before: main `280e92c6eb33`, worker `538c405bf152`, both n8n 3.4.4; after: both `538c405bf152`; main healthy at 17:58:47 KST, 11.5 min after start, under HDD IO pressure (`sdb` writeback, IO some 73 %); 2/12 active and `activeVersionId` unchanged after the restart | true | - |
| E39 | AC-0057 | W56 | observation | HOME, 2026-12-11 14:56 and 17:28 KST | docker | `docker stop`; `docker cp <service>:/data`; `docker compose up -d --no-deps <service>`; health; `valkey-server --version` | 0 | PASS | `dev-valkey`, `firecrawl-redis`, `mng-valkey` healthy on v=9.2.2 at `ae04a502…`; backups 24K, 3.8M, 62M; Firecrawl workers reconnected; the authenticated probe was not run (owner) | true | - |
| E40 | AC-0057 | W56 | observation | GitHub `actions/python-versions` and `.github/workflows`, 2026-12-11 KST, read-only | gh, git | `versions-manifest.json`; releases `3.14.11-*`, `3.15.3-*`; `git log 45bd10605..origin/main -- .github/workflows`; `git grep python-version` | 0 | PASS | Manifest commit `b401df7cfbd4`; same tags and publish times; arm64 added; no workflow change; five declarations 3.14.10 | true | - |
| E41 | AC-0057 | W56 | automated | Branch `feat/ci-python-3.14.11`; `actions/python-versions` manifest, 2026-12-11 KST | Python 3.12 (.venv) unittest, gh api | `python -m unittest tests.lib.gate.test_github_workflow_contract tests.lib.gate.test_ci_gate_evidence`; `versions-manifest.json` entry 3.14.11 | 0 | PASS | 94 tests OK after the other-patch case was corrected (it produced no change from 3.14.11 and failed once); 3.14.11 Linux x64 for Ubuntu 22.04, 24.04 and 26.04 | true | - |
| E42 | AC-0057 | W56 | automated | Branch `feat/owner-exception-image-updates`; candidate and exception records per service | Python 3.12 | `python -m scripts.lib.supply_chain.release_age_gate --candidate <svc>` with and without `--exception <svc>` for grafana, registry, mlflow | 0 | PASS | Each WAIT without the exception and PASS with it; eligible_after 2026-12-15T15:30:18Z, 2026-12-16T20:38:39Z, 2026-12-16T06:47:15Z | true | - |
| E43 | AC-0057 | W56 | automated | Same branch | Python 3.12 (.venv) unittest, shell | `python -m unittest discover -s tests/lib/supply_chain -t .`; `python -m unittest tests.validation.test_service_runtime_compatibility`; `bash scripts/validation/validate-docker-compose.sh`; `bash scripts/operations/sync-tech-stack-versions.sh --check` | 0 | PASS | 127 OK (four advisory-coverage failures before the review round and the MLflow assessment version were added); 27 OK; Compose valid; tech-stack in sync | true | - |
| E44 | AC-0057 | W56 | observation | Linux .13, 2026-12-12 00:24–08:55 KST, owner-directed apply | docker, Compose, pg_dump, sqlite3 | Grafana `grafana.db` copy and recreate; MLflow `pg_dump` and build; `w2w1b-apply.sh all`; `docker inspect` image, state and health per service | 0 | PASS | Grafana 13.4.0, MLflow 3.18.1, kafka-exporter v1.12.0, registry 3.1.4, pyroscope 2.5.1, qdrant v1.20.3, loki 3.7.11, dev-pg TimescaleDB 2.32.2, all healthy; exceptions consumed | true | - |
| E45 | AC-0057 | W56 | observation | Owner answer in this session, 2026-12-12 KST | n/a | Owner decision | 0 | PASS | D-CI stays on 3.14 (3.14.11); 3.15 not adopted | true | - |
| E46 | AC-0046 | W45 | observation | n8n community forum security update of 2026-12-10; `git ls-remote` of `n8n-io/n8n` tags; Docker Hub registry, 2026-12-14 | git, registry API | Tag and index digest lookups for `n8nio/n8n:3.5.6` and `n8nio/runners:3.5.6` | 0 | PASS | Eight advisories (two high), fixed stable 3.5.6; tag `n8n@3.5.6` at `e0804bab` (2026-12-10); index digests `9a233a6b…` and `258b1716…`, pushed 2026-12-10T08:06:13Z. GitHub advisory pages returned 403 to this session, so per-advisory ranges are not read | true | - |
| E47 | AC-0046 | W45 | automated | Branch `fix/n8n-3.5.6-security` | Python 3.13 | `python -m scripts.lib.supply_chain.release_age_gate --candidate <n8n and runners 3.5.6>` | 1 | PASS | WAIT as expected (exit 1): `eligible_after` 2026-12-17T08:06:13Z, `soak_not_elapsed`; no R61 exception record | true | - |
| E48 | AC-0046 | W45 | automated | Same branch | Node 22, Python 3.13 unittest, shell | OpsflowSmtp `npm ci --ignore-scripts && npm test`; `sync-update-ledger.sh --write`; `sync-tech-stack-versions.sh --check`; supply-chain, n8n validation, runner and bundle unittest modules; `validate-docker-compose.sh`; `check-all-hardening.sh`; `check-supply-chain-policy.py --check`; `check-interface-policy.py`; `check-operations-catalog.py` | 0 | PASS | OpsflowSmtp 38/38 on `n8n-workflow` 3.5.3; 459 unittest tests OK (37 skipped); every check exit 0. No image build, integration import, signature, scan or HOME apply | true | - |
| E49 | AC-0046 | W45 | automated | `n8n-io/n8n-sandbox-service` GitHub releases and advisories, `n8n-io/n8n` tag `n8n@3.5.6`, Docker Hub tag API and `docker buildx imagetools inspect`, 2026-12-15 | gh, registry API, Python 3.13 | `python3 -m scripts.lib.supply_chain.release_age_gate --candidate <api, runner-dind, sandbox at 1.18.0, 1.18.1, 1.19.0>` at 2026-12-15T13:08Z | 0 | PASS | 1.18.0 and 1.18.1 PASS (`eligible_after` 2026-12-11T08:17:34Z and 2026-12-14T09:38:56Z); 1.19.0 WAIT (exit 1, 2026-12-18T12:27:36Z) and is not selected; no published sandbox advisory | true | - |
| E50 | AC-0046 | W45 | automated | Branch `chore/n8n-sandbox-1.18.1` | Python 3.13 unittest, shell | `sync-tech-stack-versions.sh --write` and `--check`; `sync-update-ledger.sh --write`; `python3 -m unittest discover -s tests/lib/supply_chain -t .`; `tests.validation.test_service_runtime_compatibility`; `validate-docker-compose.sh`; `check-all-hardening.sh 07-workflow`; `check-supply-chain-policy.py --check` | 0 | PASS | 152 and 27 tests OK; every check exit 0. No image pull, signature, scan or HOME apply | true | - |
| E51 | AC-0046 | W45 | automated | Branch `fix/n8n-opsflow-single-layer` | Docker BuildKit, Python 3.13 unittest, shell | `timeout 900 docker buildx build --target opsflow-builder -f infra/07-workflow/n8n/Dockerfile -o type=cacheonly infra/07-workflow/n8n`; `sync-update-ledger.sh --write`; `sync-tech-stack-versions.sh --check`; `validate-docker-compose.sh`; `check-all-hardening.sh 07-workflow`; `check-supply-chain-policy.py --check`; supply-chain, `test_service_runtime_compatibility`, n8n validation and bundle unittest modules | 0 | PASS | Stage built in 502 s wall; the merged RUN took 137.9 s with `npm prune` removing 134 packages in 1 s (previously hung 30–50 min). 152, 27 and 152 tests OK (43 skipped); every check exit 0. Stage only: no full image build, tag, run or HOME apply | true | - |
| E52 | AC-0046 | W45 | observation | HOME, 2026-12-15 12:46Z, `main` with n8n 3.5.6 pins; owner exception to the release-age wait | docker, Compose, psql (read-only), pg_dump, pgBackRest | RUN-0053 drain check; `pg_dump -Fc`; `pgbackrest --type=full backup`; `docker compose build`; `up -d --no-deps` main, then worker and runners; health, active workflow count and `activeVersionId` | - | FAIL | Drain OK (Valkey none, PG 0); dump `n8n-20261215T124725Z.dump` 983221 B; full `20261215-124731F`; build timed out in `opsflow-builder` at `npm prune` (overlayfs copy-up, HDD IO pressure; exit code not recorded); 3.4.4 restored, main restarted 13:35Z, healthy 13:44Z, about 1 h outage; DB not migrated | true | - |
| E53 | AC-0046 | W45 | automated | `main` after PR #1718 (`3d08f5fa0`), 2026-12-15 | Docker BuildKit | `docker compose build n8n` | - | FAIL | `font-builder` failed: PR #1713 moved it to Alpine 3.25.0 with apk pins for 3.24 (exit code not recorded) | true | - |
| E54 | AC-0046 | W45 | automated | `main` after PR #1719 (`095c6f3b6`: fontconfig 2.18.4-r0, font-noto 2026.12.01-r0), 2026-12-15 | Docker BuildKit | `docker compose build n8n` | 0 | PASS | Build finished 15:35:23Z; image `402b5d3764fe`; `n8n --version` 3.5.6 | true | E53 |
| E55 | AC-0046 | W45 | observation | HOME, 2026-12-15 15:37–15:44Z, `main` after PR #1719; owner exception; follows E52 | docker, Compose, psql (read-only), pg_dump, pgBackRest | RUN-0053 drain check; `pg_dump -Fc`; `pgbackrest --type=full backup`; `docker compose build`; `up -d --no-deps` main, then worker and runners; health, active workflow count and `activeVersionId` | 0 | PASS | Drained; dump `n8n-20261215T153842Z.dump` 966633 B; full `20261215-153844F`; main 3.5.6 healthy 15:43:30Z after migrations (DropAppVisibility, AddCollectTracesToAgents); worker, runners 3.5.6 and sandbox 1.18.1 (api, certs, runner-dind) healthy; main and worker same image; 10/13 active; HermesBlogIngest `activeVersionId` `10fa35ec-14c0-4afc-aedf-14a7a1482f79` unchanged; webhook without token 403; OpsflowSmtp nodemailer 10.6.3 | true | E52 |
| E56 | AC-0046 | W45 | observation | HOME, 2026-12-15 15:44–15:47Z, runner 3.5.6 (Node 26.14) | docker | `docker logs` of n8n and the runner; execution status | 0 | FAIL | Launcher health checks failed ("Found runner unresponsive (6/6)", "Task request timed out"); execution 2340 error, 2341 left running; the runner registered at 15:47Z. Cause: Node 26.14 needs `--no-experimental-webstorage` before the VM hardening preload | true | - |
| E57 | AC-0046 | W45 | observation | HOME, 2026-12-15 16:08Z, runner recreated from `main` after PR #1720 (`b3ae6d3bd`); follows E56 | docker | `docker logs` of n8n and the runner; execution status | 0 | PASS | launcher-javascript and launcher-python registered; no unresponsive runner reported after the recreate | true | E56 |
| E58 | AC-0057 | W56 | observation | HOME, 2026-12-15, `main` after PR #1713 (`0afa62208`) | docker, Compose | `docker compose build` and `up -d --no-deps` per service (gatus, tempo, loki, oauth2-proxy); `docker inspect`; `/etc/alpine-release`; oauth2-proxy `/ping` and `/ready` | - | FAIL | First gatus build failed on TLS handshake timeouts to proxy.golang.org (transient; exit code not recorded) | true | - |
| E59 | AC-0057 | W56 | observation | Same, retried; follows E58 | docker, Compose | `docker compose build` and `up -d --no-deps` per service (gatus, tempo, loki, oauth2-proxy); `docker inspect`; `/etc/alpine-release`; oauth2-proxy `/ping` and `/ready` | 0 | PASS | gatus `faefdd357bb5`, tempo `c744730a6647`, loki `b76013eec039`, oauth2-proxy `cf94c2c34988`, all healthy; `/etc/alpine-release` 3.25.0; oauth2-proxy `/ping` and `/ready` OK; rollback tags `<repo>:rollback-alpine324` | true | E58 |
| E60 | AC-0057 | W56 | automated | Branch `chore/image-updates-1216` from `main` `421b24045`; candidates for aws-cli 2.43.7, dozzle v11.6.2, tempo 3.1.2, traefik v3.8.2, node 26.15.0-alpine3.24 and python 3.15.3-alpine (verified digest `ea999940…`), 2026-12-16 | docker buildx imagetools, Python 3.12 | `docker buildx imagetools inspect <image:tag>` for the six targets and the current pins; `python3 -m scripts.lib.supply_chain.release_age_gate --candidate <candidate>` | 1 | PASS | Six multi-arch index digests, same media type as the current pins; python's candidate `f45f653b…` is an earlier index of the tag (live `ea999940…`, riscv64-only rebuild on 2026-12-14). Gate WAIT for all six as expected (exit 1, `soak_not_elapsed`), `eligible_after` as in the owner-exception table; adopted by the owner exception, no R61 record | true | - |
| E61 | AC-0057 | W56 | observation | GitHub releases and published security advisories of traefik, dozzle, tempo, aws-cli and cpython; Docker Hub tags; python.org releases API; traefik migration guide at v3.8.2; running `traefik` container on HOME, 2026-12-16 | gh api, curl, docker CLI | `gh release view v3.8.1`/`v3.8.2 -R traefik/traefik`; `gh api repos/<repo>/releases`; `gh api repos/<repo>/security-advisories?state=published`; `docs/content/migrate/v3.md` at v3.8.2; grep of `infra/01-gateway/traefik`; `test -r /openbao-ca/ca.pem` in the running `traefik` container (run by the parent session) | 0 | PASS | traefik 3.8.0 affected by four high advisories fixed in 3.8.1, none covers 3.8.2; `/openbao-ca/ca.pem` is readable in the running container, so the 3.8.1 unreadable-`rootCAs` change does not affect `openbao-tls`; no other configured option is affected. No advisory covers dozzle 11.6.2, tempo 3.1.2, aws-cli 2.43.7 or python 3.15.3 | true | - |
| E62 | AC-0057 | W56 | automated | Same branch, commit `ef6891fa9` | Python 3.12 (.venv) unittest, shell | `sync-tech-stack-versions.sh --write` then `--check`; `sync-update-ledger.sh --write`; `python3 -m scripts.lib.supply_chain.ledger_rebind`; `check-supply-chain-policy.py --check`; `validate-docker-compose.sh`; `check-all-hardening.sh` for 01-gateway, 04-data, 06-observability, 07-workflow, 08-ai and 09-platform-ops; `python -m unittest discover -s tests/lib/supply_chain -t .`; 25 `tests.validation` modules (tech-stack, sec01, Compose baseline, supply-chain, crawl4ai, firecrawl, searxng, restic, seaweedfs, observability, P02, n8n, gatus) | 0 | PASS | Projection in sync (85 repositories); 36 rows re-bound; no hash-only drift; policy pass; Compose 59 selections valid; hardening all pass per tier; 152 tests OK (11 advisory-coverage failures before the review round and the tempo assessment version were added); 579 tests OK (50 skipped). No image build, pull, signature, scan or HOME apply | true | - |

##### Resolution Links

E04 resolves E03 with the same suite after the change. E54 resolves E53 with the same build command after PR #1719; E55 resolves E52 with the same apply sequence after PRs #1718 and #1719; E57 resolves E56 with the same observation after PR #1720; E59 resolves E58 with the same rebuild sequence on retry. E02 stays a recorded non-required observation of the existing ledger.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0046 | accept | accepted | E01,E04,E05,E06,E07,E08,E09,E10 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0057 | accept | accepted | E17,E18,E20,E21,E23,E24,E25,E27 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- 2026-12-10 (v18 priority, owner "v18 프롬프트에 작성된 내용들을 우선시"): **Neo4j** `5.26.34-community` with the new digest `0bf0ec1c…` from Renovate #1528 is UNBOUND_CURRENT_TARGET and BLOCKED for deployment until the exact artifact is verified; the earlier digest's evidence is not carried over. No `neo4j` container exists on HOME, so nothing runs the new digest; do not start or recreate it before that verification.
- 2026-12-10: **W2** (#1496) stays draft until its window; the owner set it ("권장안대로") to 2026-12-11 04:35–06:20 KST after the nightly backup, one service at a time with its own backup and rollback. The 168-hour wait alone never merges it. **W1b** (#1495) carries kafka-exporter, pyroscope and registry in the same window; SearXNG left W1b and gets its own change after 2026-12-11 22:07 KST.
- 2026-12-10: **W3** stays the n8n activation gate only: from 2026-12-11 17:19 KST, with a fresh backup, compatibility checks and the existing approval; a newer n8n release does not replace the approved 3.4.4 candidate.
- n8n 3.4.4 (W3) waits until 12-11 17:19 KST and SearXNG until 12-11 22:07 KST.
- W4 and W0a are applied (E07, E08). The next gate G0 is t1 at or after 2026-12-07 10:08 KST.
- W3 isolated migration on real data ran with a `pg_dump` copy (E12): schema migration and workflow data PASS; start-up stops at the deployment-key check under a throwaway key, so readiness and credentials are confirmed only at the W3 live apply with the production key, after the n8n logical backup. Owner: remove the leftover volume with `docker volume rm dupg-mig-pgdata`.
- Stage 2: one source pin PR per wave after its earliest time, each passing the release-age gate on the exact digest and rebinding the ledger.
- Stage 3: each wave's live apply after G0 to G2, with owner approval at the merged SHA. W4 is owner-run.
- W1a is applied (E16). The mailpit copy stays in `~/.local/state/hy-home/w1a-20261208` until the next nightly snapshot has passed. Next W1 items: `kafka-exporter` after 12-10 16:56 KST, `pyroscope` and `registry` after 12-11.
- v15 (2026-12-08, AC-0057): new 7-day candidates traefik v3.8.1 (12-14 16:47 KST), SeaweedFS 4.57 (12-15 05:02), dozzle v11.6.1 (12-13 01:23) and pg8000 1.31.8 for `firecrawl-gate` (12-11 07:19) form a later wave, each with its own source PR after its earliest time; traefik goes alone. The `oauth2-proxy` image rename takes effect only at an owner-approved recreate after merge.
- 2026-12-08: the owner accepted AC-0057 in this chat ("Accept AC-0057, Apply the oauth2-proxy rename, Add pull_policy 진행"); the rename is applied (E25) and `pull_policy: build` covers every local build (E27). The open waves keep their named dates and approvals.
- W0b is applied (E14, E15). Lesson: the cold `tar` of the 2.4 GB SeaweedFS volume on the loaded HDD cost about 18 minutes of SeaweedFS downtime. For the next SeaweedFS change, use the nightly Restic snapshot plus a fresh `fs.meta.save` instead, or archive before stopping the services, and keep the backups in `~/.local/state/hy-home/w0b-20261207` until the next nightly snapshot has passed.
- PG 19 and DCGM 4.10.0 stay held until their resume conditions.
- The leftover helper container `lucid_shamir` is removed with the owner's approval and its named volume kept (E13); the T01 unowned-container item is closed.
- 2026-12-16: n8n 3.5.6 is live (E55, E57) and the four Alpine 3.25.0 images are recreated (E59). The 2026-12-15 dumps and full backups stay until the next nightly snapshot has passed.
- 2026-12-16: the six owner-exception pins (aws-cli, dozzle, tempo, traefik, node, python) are source changes only; none is applied on HOME. Each apply needs its own approval.
- 2026-12-16 (#closing-2026-12-16): the stage 2 and stage 3 waves above are carried forward to RUN-0086 (see Next Owner); this Task holds no open required row.
- 2026-12-16 23:51Z: the six pins were applied on HOME after PR #1724 (dozzle, tempo rebuild, the python-based crawl4ai, firecrawl and searxng services, traefik v3.8.2; all healthy), except n8n, whose rebuild waits for the owner-run queue drain under RUN-0053; carried forward to RUN-0086 with the stage 2/3 waves.
- 2026-12-06: the owner accepted AC-0046 in this chat ("AC-0043, 0044, 0045, 0046, 0047 승인"); the open items above move with their named owners.

#### Handoff

##### Promotion Receipt

The release-age gate and its tests, POL-0086 1.3.0 (R61, R62 and the mechanism), the manifest and workflow contract rows, and this Task's population, targets, waves and handoffs.

##### Next Owner

@buenhyden. AC-0046 and AC-0057 are accepted and n8n 3.5.6 is live. The open stage 2 source pin PRs and stage 3 live applies per wave (including the held Neo4j digest, PG 19 and DCGM 4.10.0 and the later traefik, SeaweedFS, dozzle and pg8000 wave) are carried forward to [RUN-0086](../../../05.operations/03.runbooks/10.platform-and-backup/0086-dependency-version-management.md), which owns the release-age gate and each wave's approval at the merged SHA.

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
