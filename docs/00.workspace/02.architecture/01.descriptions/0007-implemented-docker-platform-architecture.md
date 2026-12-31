---
title: "Implemented Docker Platform Architecture"
version: "0.2.11"
type: "governance/workspace-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
artifact_id: "WS-AD-0007"
created: "2026-12-30"
---

# Implemented Docker Platform Architecture

## 이해관계자와 관심사

This workspace operates a self-hosted Docker Compose platform (`hy-home-infra`)
composed of 10 active root infrastructure tiers (85 declared services across 26
included Compose files) and 20 independent experiment topologies under `labs/`.
While [WS-AD-0006](0006-infrastructure-compose-and-supply-chain.md) describes
the workspace overlay, validation, and supply-chain control plane, stakeholders
need one durable workspace-level architecture map of the implemented Docker
runtime topology itself—showing how ingress, identity, secret delivery, data
stores, messaging, observability, workflows, AI/search services, backup/ops
services, and LABs connect.

- **Operator (`@buenhyden`)**: requires a clear end-to-end map of active HOME
  tiers, profile boundaries, network segmentation, secret delivery, and backup
  flows without having to read 26 Compose files or temporary Stage 02 designs.
- **Security Reviewer**: requires visibility into trust boundaries—TLS edge
  termination, SSO forward-auth vs native OIDC, per-flow segmented networks,
  internal-only bridges, and mounted Docker secrets vs OpenBao delivery.
- **Service Maintainer**: requires an accurate inventory of shared management
  vs development data stores, object storage, telemetry pipelines, external
  Server B inference dependencies, and isolated LAB boundaries.

## 제어 평면 및 시스템 경계

Inside the implemented Docker platform boundary are the root project
[`docker-compose.yml`](../../../../docker-compose.yml) (`name: hy-home-infra`,
`x-hyhome-data-root: ${DEFAULT_DATA_DIR}`), its 26 included Compose files under
`infra/`, 50 declared segmented Docker networks, 85 file-backed Docker secrets
sourced from local `secrets/`, and the 20 standalone LAB directories under
`labs/`.

Outside the boundary are host OS networking (`dnsmasq`, `DOCKER-USER` rules),
remote Cloudflare R2 offsite backup storage, external GitHub/Google/Telegram/
Slack APIs, the Windows development host and Vault receiver, Server B's GPU
Ollama inference engine consumed by HOME `08-ai`, and the independent external
LLM Wiki workspace (`hy-home-llm-wiki`), whose own Compose stack lives outside
this repository while attaching to `wiki_ingress_net` and targeting shared HOME
`dev-pg`, `qdrant`, `openbao` (`wiki-api.hcl`, `wiki-worker.hcl`,
`wiki-migrator.hcl`), Prometheus wiki alerts, and Server B Ollama embeddings
(tracked integration contracts pending external Wiki runtime deployment and
OpenBao policy application). Exact container image pins remain owned by
Compose/Dockerfile declarations and projected in
[`infra/tech-stack.versions.json`](../../../../infra/tech-stack.versions.json).

**Diagram — Implemented Docker Platform Topology (`hy-home-infra` & `labs/`)**

- **Scope**: End-to-end HOME tier topology, ingress/identity boundary, shared
  data/object/secret planes, observability and backup planes, Server B external
  inference link, and isolated `labs/` boundary.
- **Audience**: Operators, security reviewers, and maintainers.
- **Legend**: Boxes represent implemented Docker tiers or external peer
  boundaries; solid arrows indicate primary runtime traffic or data flows;
  dashed arrows indicate telemetry, backup, or external peer interactions.

```mermaid
flowchart LR
  Client["Internal Users & LAN Clients"]
  Gateway["01-gateway (Traefik on edge_net)"]
  Auth["02-auth (Keycloak & OAuth2-Proxy)"]
  Sec["03-security (OpenBao & OpenBao Agent)"]
  Data["04-data (mng-db, dev-db, SeaweedFS, Qdrant, RedisInsight)"]
  Msg["05-messaging (Kafka, Kafbat UI)"]
  Obs["06-observability (Prometheus, Loki, Tempo, Alloy, Grafana, Pyroscope, Alertmanager, Gatus, Dozzle)"]
  Wf["07-workflow (Airflow, n8n, blog-ingestion)"]
  AI["08-ai (Crawl4AI, Firecrawl, MLflow, SearXNG, ollama-exporter)"]
  Ops["09-platform-ops (Registry, Renovate, Restic, OpenTofu)"]
  Qual["11-quality (Mailpit, k6, Conftest)"]
  ServerB["External Peer: Server B GPU (Ollama)"]
  Wiki["External Peer: LLM Wiki (hy-home-llm-wiki)"]
  Offsite["External Storage: Cloudflare R2"]
  Labs["labs/* (20 Standalone LAB Topologies)"]

  Client -->|"HTTPS ingress"| Gateway
  Gateway -->|"SSO forward-auth / OIDC"| Auth
  Gateway -->|"per-service *_ingress_net"| Wf
  Gateway -->|"per-service *_ingress_net"| AI
  Gateway -->|"per-service *_ingress_net"| Obs
  Gateway -->|"per-service *_ingress_net"| Data
  Gateway -->|"native-OIDC UI (edge_net)"| Msg
  Gateway -->|"mail UI / registry"| Qual
  Gateway -.->|"scoped Hermes reading routes (wiki_ingress_net)"| Wiki
  Sec -->|"file-rendered secrets (secrets_net)"| Data
  Wf -->|"metadata & queues (mng_data_net / dev_data_net)"| Data
  Wf -->|"mail capture (mail_net / opsflow_capture_net)"| Qual
  AI -->|"vectors, artifacts & DBs (ai_net / object_net / mng_data_net)"| Data
  AI -.->|"GPU inference & metrics"| ServerB
  Wiki -.->|"dev-pg & Qdrant"| Data
  Wiki -.->|"OpenBao AppRole (configured)"| Sec
  Obs -->|"long-term blocks (object_net)"| Data
  Obs -.->|"isolated *_metrics_net scrape & OTLP"| Gateway
  Obs -.->|"isolated *_metrics_net scrape"| Data
  Obs -.->|"isolated *_metrics_net scrape"| Wf
  Obs -.->|"isolated *_metrics_net scrape"| AI
  Wiki -.->|"OTLP telemetry via Alloy (planned)"| Obs
  Obs -.->|"Prometheus wiki alerts"| Wiki
  Ops -.->|"local snapshots & SQLite export"| Data
  Ops -.->|"encrypted offsite sync"| Offsite
  Labs -.->|"independent Compose projects (no root net)"| Client
```

## 구성 요소와 인터페이스

### Building Blocks

Root [`docker-compose.yml`](../../../../docker-compose.yml) composes 10 active
infrastructure tiers (85 declared services) via 26 `include` entries, while
three additional tier directories (`10-communication`, `12-analytics`,
`13-experience`) hold navigation READMEs pointing to moved LAB or quality-tier
implementations and declare zero root services.

| Tier / Surface | Included Files & Services (Count) | Architectural Responsibility |
| --- | --- | --- |
| `01-gateway` | `traefik` (1) | Single HTTPS edge reverse proxy on fixed `edge_net` IP, TLS termination, host-based routing, `Forwarded` header stripping, and isolated backend ingress bridging |
| `02-auth` | `keycloak`, `oauth2-proxy` (2) | Central OpenID Connect identity provider (`keycloak`) and forward-auth SSO proxy (`oauth2-proxy`) protecting backends without native OIDC |
| `03-security` | `openbao`, `openbao-agent` (2) | Single-node integrated-storage secrets server with native TLS, manual threshold unseal, audit logging, and template-based file secret delivery |
| `04-data` | `mng-pg` (+ init/provisioners/exporter), `mng-valkey` (+ exporter), `dev-pg` (+ provisioners/exporter), `dev-valkey` (+ exporter), `seaweedfs` (`master`, `volume`, `filer`, `s3`, `buckets`), `qdrant`, `redisinsight` (22) | Split management state (`mng-db`) and development/analytics state (`dev-db`), S3-compatible object storage (`seaweedfs`), vector store (`qdrant`), and admin UI (`redisinsight`) |
| `05-messaging` | `kafka-1`, `kafka-init`, `kafka-exporter`, `kafbat-ui` (4) | Single-broker event streaming (`kafka-1`) with topic bootstrap, Prometheus exporter, and native-OIDC admin UI |
| `06-observability` | `prometheus`, `loki`, `tempo`, `alloy`, `grafana` (+ db provisioner), `pyroscope`, `alertmanager`, `pushgateway`, `node-exporter`, `cadvisor`, `gatus`, `dcgm-exporter`, `dozzle` (14) | Unified metrics, logs, traces, continuous profiling, availability checks, alerting, host/container telemetry, and read-only container log viewer; Loki and Tempo objects are in SeaweedFS, other state is on local volumes, and `mng-pg` is a read-only Grafana datasource |
| `07-workflow` | Airflow (`apiserver`, `scheduler`, `dag-processor`, `worker`, `triggerer`, `init`, `flower`, `statsd-exporter`), n8n (`n8n`, `n8n-worker`, `n8n-task-runner-worker`, `n8n-sandbox-*`), `blog-ingestion` (15) | Code-defined ETL orchestration (Airflow), queued low-code automation with isolated external task runners and sandbox (n8n), and SQLite-backed report/note ingestion gateway (`blog-ingestion`) |
| `08-ai` | `crawl4ai` (+ gate/egress), `firecrawl` (api, playwright, nuq-postgres, redis, rabbitmq, egress, metrics-proxy, gate), `mlflow` (+ db provisioner), `ollama-exporter`, `searxng` (+ gate) (16) | Controlled web crawling/search with explicit egress proxies and auth gates, experiment tracking (`mlflow`), and metrics proxy for Server B Ollama inference |
| `09-platform-ops` | `opentofu`, `registry`, `renovate`, `restic`, `restic-offsite`, `backup-sqlite-export` (6) | Local container image registry, IaC CLI helper, self-hosted dependency update runner, and scheduled local + Cloudflare R2 encrypted backup services |
| `11-quality` | `conftest`, `k6`, `mailpit` (3) | Policy-as-code checker (`conftest`), load testing runner (`k6`), and local SMTP capture/review server (`mailpit`) |
| `10-communication`, `12-analytics`, `13-experience` | 0 root services | Navigation boundaries; mail server (`stalwart`), analytics/BI (`lakehouse`, `dbt`, `superset`, `jupyterlab`) run as standalone LABs, while local dev mail capture lives in `11-quality/mailpit` |
| `labs/*` | 20 standalone Compose projects (`cassandra`, `couchdb`, `dbt`, `jupyterlab`, `kafka-cluster`, `lakehouse`, `locust`, `mongodb`, `neo4j`, `open-notebook`, `open-webui`, `opensearch-cluster`, `pact-broker`, `postgresql-ha`, `sonarqube`, `stalwart`, `superset`, `terrakube`, `valkey-cluster`, `wiremock`) | Isolated experiment, multi-node cluster, notebook, quality, and UI topologies outside root `hy-home-infra` with independent secrets and lifecycle |

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Edge HTTPS & SSO routing | `01-gateway/traefik` & `02-auth` (`keycloak`, `oauth2-proxy`) | Internal clients and SSO-protected/native-OIDC backends | [Gateway Policy](../../../05.operations/02.policies/02.gateway-and-networking/0013-traefik.md), [Keycloak Policy](../../../05.operations/02.policies/03.identity-and-access/0014-keycloak.md), [OAuth2-Proxy Policy](../../../05.operations/02.policies/03.identity-and-access/0015-oauth2-proxy.md) | Fail-closed auth middleware refuses unauthenticated requests; dedicated `*_ingress_net` bridges prevent lateral traffic between unrelated backends |
| Segmented per-flow networks | Root [`docker-compose.yml`](../../../../docker-compose.yml) (50 networks: 48 with explicit `10.250.x.0/24` IPAM plus external `project_net` and `hyhome-external-net`) | Every root service | [IPAM Guide](../../../05.operations/01.guides/02.gateway-and-networking/0077-ip-address-management.md) and [Service Interface Network Policy](../../../05.operations/02.policies/02.gateway-and-networking/0111-service-interface-network.md) | Services attach only to peer-specific bridges; internal bridges (`seaweed_internal`, `n8n_worker_runner_net`, `opsflow_*`, `wiki_ingress_net`) block direct external egress |
| External LLM Wiki integration | `01-gateway/traefik`, `03-security/openbao`, `04-data` (`dev-pg`, `qdrant`), and `06-observability` | External `hy-home-llm-wiki` stack and Server B Hermes client | [RUN-0112 LLM Wiki Operations Runbook](../../../05.operations/03.runbooks/09.ai-and-search/0112-llm-wiki.md), `infra/01-gateway/traefik/dynamic/wiki.yml`, and `infra/09-platform-ops/project-registration/wiki-consumer/` | Traefik returns `502` until the external Wiki runs; Server B IP allowlist and bearer-token pass-through gate `/mcp`, `/v1/search`, and `/v1/evidence/...` reads without SSO; failed indexing preserves the published Qdrant alias |
| Secret material & OpenBao delivery | Local `secrets/` (85 Compose secrets) & `03-security/openbao` + `openbao-agent` | Root service containers | [OpenBao Policy](../../../05.operations/02.policies/04.security-and-secrets/0085-openbao.md) and [POL-0006 Infrastructure Optimization Governance](../../../05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md) | Sealed OpenBao halts new rendered-secret delivery until owner manual unseal; missing secret files fail Compose startup |
| Telemetry & alerting pipeline | `06-observability` (`prometheus`, `alloy`, `loki`, `tempo`, `pyroscope`, `alertmanager`, `grafana`) | Exporters on `*_metrics_net`, OTLP emitters, and operators | [Observability Policies](../../../05.operations/02.policies/07.observability/README.md) | Scrape failures or stale backup/workflow heartbeats raise Prometheus/Alertmanager alerts; Loki and Tempo write to SeaweedFS on `object_net`, so its outage interrupts log and trace persistence, and their lost history is not restored but collected anew |
| Scheduled backup & offsite sync | `09-platform-ops` (`restic`, `restic-offsite`, `backup-sqlite-export`) | Host `${DEFAULT_DATA_DIR}`, PostgreSQL/OpenBao/SQLite snapshots, and Cloudflare R2 | [RUN-0021 Backup and Restore](../../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md) | Cap-exceeded R2 uploads refuse copy and raise `HyhomeBackupStale`; `.workspace-memory/` is explicitly excluded from backup |
| Development mail capture | Development applications, the Opsflow notifier and host clients | `11-quality/mailpit` | [POL-0084 Mailpit Policy](../../../05.operations/02.policies/11.mail-and-notifications/0084-mailpit.md) | Mailpit accepts any SMTP credential, so its trust boundary is the loopback host ports and the networks it joins, plus gateway SSO for the UI route; no relay is configured, so captured mail stays on the host. The Stalwart LAB joins no root network and refuses relaying ([POL-0070](../../../05.operations/02.policies/15.labs/0070-mail.md)) |
| Profile selection contract | [POL-0078 Compose Profile Vocabulary](../../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md) | `compose-start.py`, `validate-docker-compose.sh`, and operators | [POL-0078](../../../05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md) | Services activate only by declared profile combinations (`core`, `mng`, `obs`, `workflow`, `ai`, `dev-data`, `backup`, etc.) |

## 실행·수명주기 관점

### Runtime View

1. **Ingress and Identity Flow**: external or LAN HTTPS requests enter
   `traefik` on `edge_net`. Services with native OIDC (`airflow`, `dozzle`,
   `gatus`, `grafana`, `kafbat-ui`, `openbao`) authenticate directly with
   `keycloak`; SSO-only
   backends route through `oauth2-proxy` forward-auth and reach their target
   only over a dedicated `*_ingress_net` bridge. For the external LLM Wiki
   (`hy-home-llm-wiki`), `infra/01-gateway/traefik/dynamic/wiki.yml` exposes
   only scoped Hermes reading routes (`/mcp`, `/v1/search`, `/v1/evidence/...`)
   over the isolated `wiki_ingress_net` bridge using Server B IP allowlisting,
   rate/body limits, and bearer-token pass-through without SSO.
2. **Data and Object Persistence Flow**: operational control-plane services
   (Keycloak, Airflow, n8n, MLflow) store relational and queue state
   in `mng-pg` and `mng-valkey` over `mng_data_net`, isolated from development
   databases (`dev-pg`, `dev-valkey` on `dev_data_net`). Observability blocks
   (Loki, Tempo) and MLflow artifacts persist to `seaweedfs-s3` over
   `object_net`; Prometheus, Pyroscope, Grafana and Gatus keep local stores, and
   Grafana only reads `mng-pg`, while `seaweed_internal` isolates cluster metadata traffic.
3. **Workflow and AI Integration Flow**: `n8n` dispatches queue jobs over
   `mng-valkey` to `n8n-worker`, which isolates JavaScript/Python Code nodes
   over the internal `n8n_worker_runner_net` to `n8n-task-runner-worker` and
   delivers reports/notes to `blog-ingestion` over `n8n_blog_ingest_net`.
   `08-ai` crawl/search services force external web egress through dedicated
   egress proxies (`crawl4ai-egress`, `firecrawl-egress`) and auth gates, while
   LLM inference routes to Server B's GPU Ollama host.
4. **Observability and Backup Flow**: `prometheus` scrapes most targets over
   `obs_net`, and listeners bound to a consumer-only network over dedicated
   `*_metrics_net` bridges and `keycloak_management_net`; `alloy` collects logs,
   traces, and profiles into `loki`, `tempo`, and `pyroscope`. Daily host
   backup jobs export consistent database/SQLite/OpenBao snapshots to local
   `restic` storage and mirror encrypted snapshots to Cloudflare R2 within the
   configured size cap.

**Diagram — Two Login Paths Behind Traefik**

- **Scope**: how a LAN request to an SSO-only application and to an application
  with native OIDC is authenticated. Applications with their own accounts, such
  as `n8n`, and machine routes are left out. The OIDC arrows show who talks to
  Keycloak; its public name leads that traffic through Traefik as well.
- **Audience**: operators and security reviewers.
- **Legend**: in the figure. The highlighted box decides whether a request
  reaches an SSO-only application.

<!-- DIAGRAM:START id="ingress-login-paths" type="architecture" sources="infra/01-gateway/traefik/dynamic/middleware.yml infra/02-auth/oauth2-proxy/docker-compose.yml infra/02-auth/keycloak/docker-compose.yml"
mermaid:
flowchart LR
  browser["Browser<br/>LAN client"]
  traefik["traefik<br/>edge_net"]
  proxy["oauth2-proxy<br/>forwardAuth"]
  ssoapp["SSO-only app"]
  oidcapp["Native OIDC app"]
  keycloak["keycloak<br/>identity provider"]
  valkey["mng-valkey<br/>SSO sessions"]
  pg["mng-pg<br/>accounts"]
  browser ==>|"HTTPS"| traefik
  traefik ==>|"check"| proxy
  traefik ==>|"after a 200"| ssoapp
  traefik ==>|"direct"| oidcapp
  proxy ==>|"OIDC"| keycloak
  proxy ==>|"session"| valkey
  oidcapp ==>|"OIDC"| keycloak
  keycloak ==>|"SQL"| pg
-->
![Two login paths behind Traefik: oauth2-proxy checks requests to SSO-only applications, native OIDC applications use Keycloak themselves](../../assets/diagrams/ingress-login-paths.svg)
<!-- DIAGRAM:END -->

### Deployment View

**Diagram — n8n Container Topology**

- **Scope**: one representative application of the HOME host with its reverse
  proxy, containers, data stores, networks, published ports and named volumes.
  Other connections of `n8n` and its worker, such as the sandbox, metrics,
  traces, search, mail and report delivery, are left out.
- **Audience**: operators and maintainers.
- **Legend**: in the figure. `n8n` adds jobs to the queue, the worker takes
  them, and both use the database. A label names the network or the use of a
  connection; the frame is the `mng_data_net` network of the data stores.
- **Sources**: [n8n Compose](../../../../infra/07-workflow/n8n/docker-compose.yml),
  [mng-db Compose](../../../../infra/04-data/mng-db/docker-compose.yml) and
  [Traefik Compose](../../../../infra/01-gateway/traefik/docker-compose.yml).

<!-- DIAGRAM:START id="n8n-container-topology" type="architecture" sources="infra/01-gateway/traefik/docker-compose.yml infra/04-data/mng-db/docker-compose.yml infra/07-workflow/n8n/docker-compose.yml"
mermaid:
flowchart LR
  client["LAN client"]
  traefik["traefik<br/>LAN :80 :443"]
  n8n["n8n<br/>:5678"]
  worker["n8n-worker<br/>queue mode"]
  runner["n8n-task-runner-worker<br/>Code nodes"]
  valkey["mng-valkey<br/>:6379, LAN :26379"]
  pg["mng-pg<br/>:5432, localhost:25432"]
  n8ndata[("volume n8n-data")]
  dbdata[("volumes mng-valkey-data, mng-pg-data")]
  client ==>|"HTTPS"| traefik
  traefik ==>|"edge_net"| n8n
  n8n ==>|"enqueue, mng_data_net"| valkey
  worker ==>|"dequeue, mng_data_net"| valkey
  n8n ==>|"SQL, mng_data_net"| pg
  worker ==>|"SQL, mng_data_net"| pg
  runner ==>|"broker :5679, n8n_worker_runner_net"| worker
  n8n ==> n8ndata
  worker ==> n8ndata
  valkey ==> dbdata
  pg ==> dbdata
-->
![n8n container topology: Traefik, n8n, its worker and task runner, mng-valkey, mng-pg and their named volumes](../../assets/diagrams/n8n-container-topology.svg)
<!-- DIAGRAM:END -->

- **Primary HOME Host**: Linux host running Docker Engine with Compose v2,
  root `docker-compose.yml` (`hy-home-infra`), persistent host directories
  under `${DEFAULT_DATA_DIR}`, local secret files under `secrets/`, and
  explicit profile-selected starts via `scripts/operations/compose-start.py`
  and [RUN-0098](../../../05.operations/03.runbooks/01.common/0098-cold-start-and-reboot.md).
- **External Compute Peer (Server B)**: hosts GPU-accelerated Ollama inference
  on the local LAN; HOME `08-ai` consumes it and exports metrics via
  `ollama-exporter`.
- **Standalone LAB Host Context**: each `labs/<name>/` directory is an
  independent Compose project managed through `scripts/operations/lab.py` with
  its own admission reservation and teardown lifecycle.

### Failure and Recovery

- **Gateway outage**: Traefik is the single ingress and keeps no state of its
  own, so its outage affects every routed UI. The Docker provider adds and
  removes routes as containers change health and state.
- **Host reboot / cold start**: OpenBao starts sealed and halts new secret
  rendering until the owner completes manual threshold unseal; ordered startup
  and verification follow
  [RUN-0098 Cold Start and Reboot](../../../05.operations/03.runbooks/01.common/0098-cold-start-and-reboot.md)
  and [RUN-0099 System Operations](../../../05.operations/03.runbooks/01.common/0099-system-operations.md).
- **Secret store recovery**: OpenBao Raft snapshot recovery, off-host R2
  custody verification, and writer fencing follow
  [RUN-0085](../../../05.operations/03.runbooks/04.security-and-secrets/0085-openbao.md)
  and [RUN-0105](../../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md).
- **Database, queue, and backup recovery**: PostgreSQL/Valkey recovery, n8n
  outbox/worker crash recovery, and Restic local/R2 restore drills belong to
  their Stage 05 Runbooks ([RUN-0028](../../../05.operations/03.runbooks/05.databases-and-storage/0028-management-database.md),
  [RUN-0053](../../../05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md),
  [RUN-0021](../../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)).
- **Partial start accounting**: uncertain root Compose starts are reconciled
  with `compose-start.py recover` ([WS-AD-0005](0005-managed-execution-and-parallel-dispatch.md))
  without tearing down running HOME services.

## 품질 속성 및 제약

### Constraints

- Compose profiles select services for convenience only; they are not security
  or resource-isolation boundaries (`POL-0078`, `WS-PRJ-0001`).
- `04-data` owns its database and object-store configuration and state
  contracts, not every persistent file: analytics checkpoints, application
  metadata and package-local stores stay with their consumers, and secrets,
  ingress and backup orchestration keep their owners.
- Static Compose validation and hardening checks prove configuration validity
  only; live service health, authentication, persistence, backup, and restore
  require separately authorized runtime observations (`WS-QUA-0002` R39).
- All 85 root services must keep digest-pinned images (`@sha256:...`), non-root
  or explicitly justified exception hardening, and zero plaintext secrets in
  tracked YAML.
- OpenBao trust and custody: the server, Agent, Traefik, Prometheus and Gatus
  paths verify TLS against one shared internal root, so that root key can
  impersonate every internal TLS endpoint (accepted risk). The unpublished
  metrics listener of the Agent is a recorded plain-HTTP exception. Bootstrap
  trust, the server key, unseal shares, backup repository keys and R2
  credentials never depend on OpenBao, and access fails closed on authentication, seal or CA failure
  ([POL-0085](../../../05.operations/02.policies/04.security-and-secrets/0085-openbao.md)).

### Quality Attributes

- **Network Least Privilege**: 50 segmented networks (48 explicit
  `10.250.x.0/24` IPAM-allocated bridges plus external `project_net` and
  `hyhome-external-net`) separate ingress, SSO forward-auth, management data,
  development data, object storage, secret delivery, code runners, external
  LLM Wiki ingress, and Prometheus scrape paths.
- **Separation of Concerns**: management persistence (`mng-db`), development
  persistence (`dev-db`), and experimental `labs/` topologies share no data
  volumes or credentials.
- **Observability Coverage**: every core tier exposes health checks and
  dedicated scrape or OTLP endpoints into `06-observability`.

### Risks

- OpenBao runs as a single node; while sealed or unavailable, restarting
  consumers cannot receive newly rendered secrets, and full recovery-gate
  closure (cold boot, 14-day audit capacity samples, and first post-boot
  backup) remains tracked in its active Stage 03 Task and `REQ-0003`.
- Because `hy-home-infra` shares one Linux host across 10 active tiers, starting
  all profiles simultaneously would exhaust CPU/memory; profile discipline and
  host admission (`WS-AD-0005`) are mandatory.
- Keycloak and its database `mng-pg` are single instances: while either is
  down, no new Keycloak-backed login succeeds. A forward-auth route that loses
  its middleware label loses its gateway protection; `RouteAuthContractTests`
  guards the declared routes
  ([POL-0079](../../../05.operations/02.policies/03.identity-and-access/0079-application-auth-integration.md)).
- The single Kafka broker has replication factor 1 and PLAINTEXT listeners: it
  has no redundancy and must not carry sensitive or untrusted traffic
  ([POL-0036](../../../05.operations/02.policies/06.messaging-and-cdc/0036-kafka.md)).
- Ollama on Server B has no authentication: the Windows firewall rule that
  admits only server A is the only access control, LAN traffic is unencrypted,
  and HOME has no fallback engine
  ([POL-0056](../../../05.operations/02.policies/09.ai-and-search/0056-ollama.md)).
- SeaweedFS and PostgreSQL run on one host and are not independent failure
  domains, so a host failure takes both; continuity needs separate backup and
  isolated recovery evidence
  ([POL-0021](../../../05.operations/02.policies/10.platform-and-backup/0021-backup-and-restore.md)).
- The platform block `10.250.0.0/16` can still collide with another local
  network
  ([POL-0077](../../../05.operations/02.policies/02.gateway-and-networking/0077-ip-address-management.md)).
- Static image pin updates merged to `main` do not automatically recreate live
  HOME containers until an owner-approved recreate runs.

### Trade-offs

- Declaring 50 per-flow segmented networks in root `docker-compose.yml`
  increases YAML verbosity and IPAM maintenance compared to a flat bridge,
  trading configuration simplicity for strict lateral-movement containment.
- Running 20 experimental/cluster stacks under standalone `labs/` instead of
  root Compose profiles keeps the HOME root stack lean and deterministic, at
  the cost of maintaining separate LAB Compose files and promotion runbooks.

## Related Documents

### Decisions

- [WS-ADR-0007 Summarize-and-Delete Retirement](../02.decisions/0007-summarize-and-delete-retirement.md)
- [WS-ADR-0008 Operations Documents in Role and Domain Folders](../02.decisions/0008-operations-role-and-domain-folders.md)
- [WS-ADR-0009 Numbered Classification Folders and Workspace Ownership](../02.decisions/0009-numbered-folders-and-workspace-ownership.md)

### Requirement Mapping

- [REQ-0001 Gateway](../../../01.requirements/0001-gateway.md), [REQ-0002 Auth](../../../01.requirements/0002-auth.md), [REQ-0003 Security](../../../01.requirements/0003-security.md), [REQ-0004 Data](../../../01.requirements/0004-data.md), [REQ-0005 Analytics](../../../01.requirements/0005-data-analytics.md), [REQ-0006 Messaging](../../../01.requirements/0006-messaging.md), [REQ-0007 Observability](../../../01.requirements/0007-observability.md), [REQ-0008 Workflow](../../../01.requirements/0008-workflow.md), [REQ-0009 AI](../../../01.requirements/0009-ai.md), [REQ-0010 Tooling](../../../01.requirements/0010-tooling.md), [REQ-0011 Communication](../../../01.requirements/0011-communication.md), [REQ-0012 Laboratory](../../../01.requirements/0012-laboratory.md)
- [REQ-0013 Open WebUI](../../../01.requirements/0013-ai-open-webui.md)
- [REQ-0014 Compose Network Segmentation](../../../01.requirements/0014-standardize-infra-net.md)
- [REQ-0018 Home and Development Host Requirements](../../../01.requirements/0018-home-development-host.md)

### Currentness and Lineage

- [WS-AD-0006 Workspace Infrastructure, Compose Overlay and Supply-Chain Architecture](0006-infrastructure-compose-and-supply-chain.md)
- [WS-AD-0005 Managed Task Execution, Dispatch and Host Admission Architecture](0005-managed-execution-and-parallel-dispatch.md)
- [Root `docker-compose.yml`](../../../../docker-compose.yml)
- [Infrastructure README](../../../../infra/README.md)
- [Labs README](../../../../labs/README.md)
- [System Operations Guide](../../../05.operations/01.guides/01.common/0099-system-operations.md)
- [RUN-0112 LLM Wiki Operations Runbook](../../../05.operations/03.runbooks/09.ai-and-search/0112-llm-wiki.md)
- [Operations Index](../../../05.operations/README.md)

### Evolution

- Whenever a tier service, network boundary, or LAB promotion changes in
  `docker-compose.yml`, `infra/`, or `labs/`, update the owning Stage 05
  Guide/Policy/Runbook first and keep this workspace-level topology map in sync
  in the same logical change.
