---
title: "Compose Network Segmentation Architecture Description"
version: "3.0.1"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-AD-0022"
parent_ids:
- "REQ-0014"
created: "2026-04-01"
---

# Compose Network Segmentation Architecture Description

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the architecture-description payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 설계 대상과 제품 경계

##### Context and Boundaries

###### System Boundary
<!-- core-payload-level:4 -->

- Root `docker-compose.yml` owns the network definitions and their explicit
  `10.250.x.0/24` subnets, so Docker's automatic pool cannot take one first.
  A few leaf-owned networks are declared by their service package instead.
- `infra/**` service Compose files own membership: a service joins a network
  only for a peer it actually uses.
- Docker internal DNS provides discovery.
- Fixed addresses are the exception and each has a stated reason; everything
  else takes a dynamic address.
- `project_net`, the host firewall and any cloud VPC stay outside this
  architecture's ownership. No service joins `k3d-hyhome`; the owner removed
  the k3d integration on 2026-09-23. This removes shared-bridge membership, not the separately approved Kubernetes LAN endpoints governed by POL-0096.

###### Purpose and Readers
<!-- core-payload-level:5 -->

The Compose services once shared one bridge network, `infra_net`, so every
container could reach every other one. A retired Spec replaced that mesh with
networks that each carry one kind of flow. Maintainers and operators need to
know which network owns a flow, who declares membership, and what still holds a
fixed address.

###### Context
<!-- core-payload-level:5 -->

Traefik routes gateway traffic to backends over `edge_net` and the per-backend ingress networks, and Prometheus and Alloy scrape targets over `obs_net` and the consumer-only metrics networks. Restic offsite traffic leaves for Cloudflare R2, and the Crawl4AI and n8n egress networks reach public addresses.

###### Constraints
<!-- core-payload-level:4 -->

Fixed addresses are the exception and each has a stated reason; a service joins a segmented network only for a peer it uses. Duplicate or out-of-subnet static addresses fail validation, and runtime inspection is allowed only in an approved environment.

#### 컴포넌트 및 데이터 흐름

##### Structure

###### Building Blocks
<!-- core-payload-level:4 -->

`infra_net` was removed in two phases: services first joined their target
networks beside it, then it left the services and the root.

###### Networks
<!-- core-payload-level:5 -->

| Network | Subnet | Members | Flow |
| --- | --- | --- | --- |
| `edge_net` | 10.250.1.0/24, dynamic from .128/25 | Traefik (fixed .2, aliases `keycloak.`/`auth.${DEFAULT_URL}`), OAuth2 Proxy, every routed backend that has its own authentication | gateway → backend; backend → Traefik alias for OIDC discovery |
| `mng_data_net` | 10.250.2.0/24 | `mng-pg`, `mng-valkey`, their exporters and clients (including Pact Broker) | client → PostgreSQL/Valkey |
| `object_net` | 10.250.3.0/24 | `seaweedfs-s3`, Loki, Tempo, MLflow, `airflow-worker`, bucket jobs | S3 client → object store; Iceberg client → REST catalog 8181 (off since 2026-11-28) |
| `seaweed_internal` | 10.250.4.0/24, internal | SeaweedFS master, volume, filer, S3 | storage-internal only |
| `obs_net` | 10.250.5.0/24 | Prometheus, Alloy, Loki, Tempo, Pyroscope, Grafana, Alertmanager, Pushgateway, exporters, every scrape target, k6 | scrape, push, datasource queries |
| `kafka_net` | 10.250.6.0/24 | `kafka-1`, `kafka-init`, `kafka-exporter`, `kafbat-ui` | broker clients |
| `secrets_net` | 10.250.7.0/24 | OpenBao and its agent | agent → secret store |
| `ai_net` | 10.250.8.0/24 | Qdrant, MLflow | AI clients → model, vector and tracking backends |
| `airflow_net`, `n8n_net` | 10.250.10.0/24, 10.250.11.0/24 | the application's own services and private stores | application-internal |
| `mail_net` | 10.250.14.0/24 | Mailpit; no other root service joins it | SMTP capture on Mailpit 1025 |
| `quality_otlp_net` | 10.250.17.0/24, internal | Alloy and the per-run k6 metrics relays that `metrics_relay.py` attaches | relay → authenticated Alloy OTLP receiver 4319 |
| `dev_data_net` | 10.250.15.0/24 | `dev-pg`, `dev-valkey`, their exporters and provision jobs, RedisInsight, `airflow-worker` | development client → dev PostgreSQL/Valkey |
| `redisinsight_ingress_net` | 10.250.18.0/24, internal, isolated, dynamic from .128/25 | Traefik and RedisInsight (fixed .3) | gateway → RedisInsight only; no host address |
| `<service>_ingress_net` (12) | 10.250.24.0/24–10.250.40.0/24 and 10.250.50.0/24 (`searxng_ingress_net`), internal, isolated, dynamic from .128/25 | Traefik and one SSO-only backend each (PROD-ADR-0021) | gateway → that backend only |
| `seaweedfs_s3_metrics_net` | 10.250.41.0/24, internal, isolated, dynamic from .128/25 | `seaweedfs-s3` (metrics listener bound to fixed .2), Prometheus, Alloy | metrics/pprof scrape of `seaweedfs-s3:9327`; reaches no master/volume/filer API |
| `oauth2_proxy_metrics_net` | 10.250.43.0/24, internal, isolated, dynamic from .128/25 | OAuth2 Proxy (metrics listener bound to fixed .2, alias `oauth2-proxy-metrics`) and Prometheus | metrics scrape of 44180 only |
| `keycloak_management_net` | 10.250.44.0/24, internal, isolated, dynamic from .128/25 | Keycloak (management listener bound to fixed .2, alias `keycloak-management`), Prometheus and Gatus | health and metrics on 9000 only |
| `grafana_pprof_net` | 10.250.45.0/24, internal, isolated, dynamic from .128/25 | Grafana (pprof bound to fixed .2, alias `grafana-pprof`) and Alloy | profile scrape of 6060 only |
| `traefik_metrics_net` | 10.250.46.0/24, internal, isolated, dynamic from .128/25 | Traefik (metrics and ping entrypoint bound to fixed .2, alias `traefik-metrics`) and Prometheus | metrics scrape of 8082 only |
| `kafbat_ui_metrics_net` | 10.250.51.0/24, internal, isolated, dynamic from .128/25 | Kafbat UI (management port bound to fixed .2, alias `kafbat-ui-metrics`) and Prometheus | health and metrics on 8081 only |
| `mailpit_metrics_net` | 10.250.52.0/24, internal, isolated, dynamic from .128/25 | Mailpit (metrics listener bound to fixed .2, alias `mailpit-metrics`) and Prometheus | metrics scrape of 9090 only |
| `n8n_worker_metrics_net` | 10.250.53.0/24, internal, isolated, dynamic from .128/25 | `n8n-worker` (worker server bound to fixed .2, alias `n8n-worker-metrics`) and Prometheus | health and metrics on 5678 only |
| `blog_ingestion_metrics_net` | 10.250.58.0/24, internal, isolated, dynamic from .128/25 | `blog-ingestion` (Gateway metrics listener bound to fixed .2 through its owner-only config, alias `blog-ingestion-metrics`) and Prometheus | `GET /metrics` on 9464 only |
| `seaweedfs_metrics_net` | 10.250.19.0/24, internal, isolated | Prometheus and the SeaweedFS master, volume and filer | metrics scrape only |
| `n8n_blog_ingest_net` | 10.250.20.0/24, internal, isolated | `n8n-worker` and `blog-ingestion` | worker → Blog-data ingestion Gateway |
| `blog_export_net` | 10.250.21.0/24, internal, isolated | Traefik and `blog-ingestion` | exact-path Traefik routes → Gateway; no published port |
| `n8n_worker_runner_net` | 10.250.23.0/24, internal, isolated, dynamic from .128/25 | `n8n-worker` (task broker bound to fixed .2, `10.250.23.2`) with `n8n-task-runner-worker` | broker ↔ its external Code runner only; `10.250.22.0/24` (the removed main runner network) is not reused |
| `k3d-hyhome` (external, reserved) | 10.250.0.0/24 | none in this repository; created by hy-home.k8s k3d (`infrastructure/k3d/k3d-cluster.yaml`, its SPEC-0248, buenhyden/hy-home.k8s#385): nodes dynamic .2–.6, MetalLB pool .240–.250, k8s Traefik LoadBalancer 10.250.0.240 | no Compose flow; no Compose network may take this /24 and no service joins it (REQ-0014-FR-0003) |
| `search_net` | leaf-owned, internal | `searxng` and admitted consumers (`n8n`) | consumer containers → SearXNG JSON search only; no egress; POL-0110 admits each consumer |
| `searxng_outbound_net` | leaf-owned | `searxng` | SearXNG → public search engines, no destination or port limit |
| `n8n_sandbox_net` | 10.250.210.0/24, leaf-owned, internal | `n8n` and `n8n-sandbox-api` | n8n → sandbox API only |
| `n8n_sandbox_runner_net` | 10.250.211.0/24, leaf-owned, internal | `n8n-sandbox-api` and `n8n-sandbox-runner-1` | API ↔ runner registration and control; the runner never shares a network with n8n |
| `n8n_sandbox_outbound_net` | 10.250.212.0/24, leaf-owned | `n8n-sandbox-runner-1` | runner and its sandboxes → internet; the runner's built-in egress rules block sandbox traffic to private, link-local and loopback ranges (measured 2026-11-09); owner decision 2026-11-09 |
| `crawl4ai_net` | leaf-owned, internal | Crawl4AI and admitted consumers (POL-0091) | consumer → Crawl4AI API; no egress |
| `crawl4ai_egress_net` | 10.250.200.0/29, leaf-owned, internal (named egress-isolation exception in REQ-0014-FR-0002) | Crawl4AI (fixed .3) and `crawl4ai-egress` (fixed .2) | crawler → egress gateway |
| `crawl4ai_outbound_net` | leaf-owned | `crawl4ai-egress` | gateway → public addresses on ports 80/443 only; non-global and IPv6 addresses refused |
| `crawl4ai_ingress_net` | 10.250.54.0/24, internal, isolated | Traefik and `crawl4ai-gate` | gateway → Crawl4AI gate |
| `searxng_api_ingress_net` | 10.250.55.0/24, internal, isolated | Traefik and `searxng-gate` | gateway → SearXNG API gate |
| `firecrawl_api_ingress_net` | 10.250.56.0/24, internal, isolated | Traefik and `firecrawl-gate` | gateway → Firecrawl gate |
| `firecrawl_metrics_net` | 10.250.57.0/24, internal, isolated | `firecrawl-metrics-proxy` and Prometheus | metrics scrape only |
| `firecrawl_data_net` | leaf-owned, internal | `firecrawl-api`, its NuQ PostgreSQL, Redis and RabbitMQ, `firecrawl-gate`, `firecrawl-metrics-proxy` | Firecrawl internal |
| `firecrawl_browser_net` | leaf-owned, internal | `firecrawl-api` and `firecrawl-playwright` | API → browser service |
| `firecrawl_egress_net` | 10.250.201.0/29, leaf-owned, internal (named egress-isolation exception in REQ-0014-FR-0002) | `firecrawl-api`, `firecrawl-playwright` and `firecrawl-egress` | crawler → egress gateway |
| `firecrawl_outbound_net` | leaf-owned | `firecrawl-egress` | gateway → public web |
| `firecrawl_inspect_net` | leaf-owned, internal | `firecrawl-redis` and RedisInsight | queue store inspection only |
| `restic_offsite_net` | leaf-owned | `restic-offsite` | backup egress to Cloudflare R2 only (PROD-ADR-0018) |
| `opsflow_notifier_db_net` | 10.250.49.0/24, internal | `n8n-worker` and `dev-pg` | notifier → its development database only |
| `opsflow_capture_net` | 10.250.48.0/24, internal | `n8n-worker` and `mailpit` | notifier SMTP → Mailpit capture only |

Every network the root defines carries an explicit subnet, which a Compose
contract test checks. Sample projects under `examples/` declare their own
networks and are outside this description.

Open WebUI and the Kafka CDC companions use their own LAB Compose projects
without attachment to these HOME networks.

Services with no container peer (Renovate, OpenTofu) use the project default
network. WireMock also uses it until a named consumer exists;
that network is then its trust boundary, and the consumer gets a scoped network. `restic`, `backup-sqlite-export` and Conftest keep
`network_mode: none`, and `node-exporter` uses `network_mode: host`; only `restic-offsite` has egress. Registry joins `obs_net` for its metrics scrape; its loopback host publication remains separately declared. Mailpit uses `mailpit_ingress_net` for its routed UI and `mail_net` for SMTP. LABs, including Stalwart, declare their own networks in their standalone projects.

###### Interfaces
<!-- core-payload-level:4 -->

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Gateway to backend over `edge_net` and per-backend ingress networks | Routed backends | Traefik | PROD-ADR-0017, and PROD-ADR-0021 for the per-backend `<service>_ingress_net` networks | The description records no failure handling for this interface. |
| Metrics scrape over `obs_net` and consumer-only metrics networks | Scrape targets and fixed `.2` metrics listeners | Prometheus and Alloy | PROD-ADR-0017 for the consumer-only metrics networks | The description records no failure handling for this interface. |
| Authenticated Alloy OTLP receiver 4319 on `quality_otlp_net` | Alloy | Per-run k6 metrics relays attached by `metrics_relay.py` | POL-0040-R7/R9 and POL-0061-R16 | The description records no failure handling for this interface. |
| Docker internal DNS discovery | Docker internal DNS | Services | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Restic offsite egress on `restic_offsite_net` | `restic-offsite` | Cloudflare R2 | PROD-ADR-0018 | The description records no failure handling for this interface. |
| Crawl4AI public egress on `crawl4ai_outbound_net` | `crawl4ai-egress` | Public addresses on ports 80/443 | The description links no contract for this interface. | The description records no failure handling for this interface. |
| SearXNG public search on `searxng_outbound_net` | `searxng` | Public search engines | The description links no contract for this interface. | The description records no failure handling for this interface. |
| SearXNG route `searxng.${DEFAULT_URL}` on `searxng_ingress_net` | `searxng` through Traefik | Browsers (SSO) and programs on other hosts, such as Hermes on 192.168.0.22 (Basic `/search` API) | [POL-0110](../../05.operations/02.policies/09.ai-and-search/0110-searxng.md); `sso-auth` for browsers, `searxng-api-auth` htpasswd for `/search` | Traefik denies a request without SSO or valid Basic credentials |
| n8n sandbox internet egress on `n8n_sandbox_outbound_net` | `n8n-sandbox-runner-1` and its sandboxes | Internet | The description links no contract for this interface. | The description records no failure handling for this interface. |

- Each network in the Networks table names its subnet, members and flow.
- Services resolve names through Docker DNS and use static addresses only where tracked Compose declares them.
- A multi-homed server listens on `0.0.0.0`, and a listener without its own authentication binds only to its fixed `.2` address.

##### Runtime Behavior

###### Normal Flow
<!-- core-payload-level:4 -->

###### Runtime View
<!-- core-payload-level:5 -->

Services resolve names through Docker DNS and use static addresses only where
tracked Compose explicitly declares them. New allocation selects an unused
address within the appropriate group, updates the owning Compose file and this
view together, and preserves any additional network membership.

A service joins a segmented network only for a peer it actually uses: Traefik
routes and Prometheus scrape targets are the fixed flows, and every other flow
comes from the service's own configuration. Traefik is the only fixed address
on `edge_net` because OAuth2 Proxy and Airflow trust it as the proxy; the other
fixed addresses are RedisInsight on `redisinsight_ingress_net`, the
Crawl4AI pair on `crawl4ai_egress_net`, and the `.2` address of each
consumer-only metrics or management network: `seaweedfs_s3_metrics_net`
(10.250.41.2), `n8n_worker_runner_net` (10.250.23.2, the n8n broker),
`oauth2_proxy_metrics_net` (10.250.43.2), `keycloak_management_net`
(10.250.44.2), `grafana_pprof_net` (10.250.45.2), `traefik_metrics_net`
(10.250.46.2), `kafbat_ui_metrics_net` (10.250.51.2), `mailpit_metrics_net`
(10.250.52.2), `n8n_worker_metrics_net` (10.250.53.2) and `blog_ingestion_metrics_net` (10.250.58.2). 10.250.9.0/24 is no longer allocated in the root. A
multi-homed server listens on `0.0.0.0`, never on the address its own name
resolves to, because that resolves on only one of its networks. The exception
is a listener without its own authentication: it binds only to its fixed `.2`
address on its consumer-only internal network, so no other network reaches it.

###### Failure and Recovery
<!-- core-payload-level:4 -->

Internal and isolated networks keep a flow from reaching any other member, and a listener without its own authentication binds only to its consumer-only network. A network named here but absent from the root definition, or a member list that drifts from the leaf Compose files, misleads allocation; the leaf files win.

#### 배포·운영 토폴로지

##### Deployment View

Docker Compose creates every network from the root definition. Static
verification uses `scripts/validation/validate-docker-compose.sh`, the
`NetworkSegmentationContractTests` contracts and a repository search for
`ipv4_address` declarations. Runtime inspection is allowed only in an approved
environment and compares `docker network inspect` output with the tracked
Compose configuration.

#### 지속 운영 문서 승격 계획

- HOME development convergence and a later network Spec, both retired before the P17 cutover; this document holds their outcome
- [IP address management guide](../../05.operations/01.guides/02.gateway-and-networking/0077-ip-address-management.md)
- [IP address management policy](../../05.operations/02.policies/02.gateway-and-networking/0077-ip-address-management.md)
- [IP address management runbook](../../05.operations/03.runbooks/02.gateway-and-networking/0077-ip-address-management.md)
- ComfyUI is retired (PROD-ADR-0023): `comfyui_ingress_net` (10.250.27.0/24) and `comfyui_egress_net` (10.250.42.0/24) are released and may be reused.
- This document carries the retired Spec secondary-listener hardening outcome; that package was retired before the P17 cutover.

##### Evolution

- WireMock moves to a scoped network once a named consumer exists.

Runtime pins are owned by Compose/Dockerfile declarations; the [derived Compose image projection](../../../infra/tech-stack.versions.json) supplies Compose-image drift verification.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

#### Quality Attributes

- Reliability: duplicate or out-of-subnet static addresses fail validation.
- Security: services are exposed through the gateway unless their architecture
  explicitly owns another boundary.
- Scalability: each /24 holds its members with a dynamic range reserved above
  the fixed addresses.
- Operability: one Architecture Description and one Operations subject own the
  structural map and procedure.

#### Risks

- A network named here but absent from the root definition, or a member list
  that drifts from the leaf Compose files, misleads allocation; the leaf files
  win.

#### Trade-offs

- Replacing the shared `infra_net` mesh with per-flow networks isolates each
  flow, at the cost of explicit membership: a service joins a segmented
  network only for a peer it actually uses, and new allocation must update the
  owning Compose file and this view together (Purpose and Readers, Runtime
  View).
- Fixed addresses are kept as stated exceptions; every other service takes a
  dynamic address, and each /24 reserves a dynamic range above the fixed
  addresses (Constraints, Quality Attributes).
- A listener without its own authentication binds only to its fixed `.2`
  address on a consumer-only internal network instead of `0.0.0.0`
  (Runtime View).
- Services with no container peer and WireMock use the project default
  network, which is then their trust boundary until a named consumer exists
  (Building Blocks, Evolution).
- `searxng_outbound_net` has no destination or port limit, and the n8n
  sandbox outbound network relies on the runner's built-in egress rules
  (Networks).
- A member list here that drifts from the leaf Compose files misleads
  allocation; the leaf files win (Risks).

## 관계와 출처

### 관련 문서

#### Decisions

- [PROD-ADR-0017 Segmented per-flow networks](../02.decisions/0017-segmented-per-flow-networks.md)
- [PROD-ADR-0022 current HOME and LAB membership](../02.decisions/0022-home-lab-membership.md)

#### Requirement Mapping

- [REQ-0014 Compose network segmentation](../../01.requirements/0014-standardize-infra-net.md)

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
