---
title: "Workflow Tier (07-workflow) Architecture Description"
version: "3.1.0"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-30"
artifact_id: "PROD-AD-0007"
parent_ids:
- "REQ-0008"
created: "2026-03-26"
---

# Workflow Tier (07-workflow) Architecture Description

## 설계 대상과 제품 경계

- **Owns:** the Airflow services (`airflow-apiserver`, `airflow-scheduler`,
  `airflow-dag-processor`, `airflow-worker`, `airflow-triggerer`,
  `airflow-init`, `flower`, `airflow-statsd-exporter`); the n8n services (`n8n`,
  `n8n-worker`, `n8n-task-runner-worker`, `n8n-sandbox-certs`,
  `n8n-sandbox-api`, `n8n-sandbox-runner-1`); the optional
  `blog-ingestion` job; broker wiring; and the Airflow authentication boundary.
- **Consumes:** `04-data` `mng-pg` and `mng-valkey`; `02-auth` Keycloak and
  OAuth2 Proxy; `06-observability` Prometheus and Loki.
- **Does not own:** business logic inside DAGs or n8n workflows, external
  CI/CD, or stream processing.

### Purpose and Readers

`07-workflow` is the owner-confirmed always-on HOME orchestration layer. It
runs Apache Airflow for code-first DAGs, authenticated natively through the
Keycloak Auth Manager, and n8n for low-code automation with its own login and no
gateway SSO.

### Context

Browsers reach Airflow, Flower and n8n through Traefik. The tier consumes `mng-pg` and `mng-valkey` (`04-data`), Keycloak and OAuth2 Proxy (`02-auth`), and Prometheus and Loki (`06-observability`).

### Constraints

The tier is owner-confirmed always-on HOME orchestration. Airflow authenticates natively through the Keycloak Auth Manager, n8n through its own login with no gateway SSO, and both share `mng-valkey` as broker with no per-app broker (PROD-ADR-0022 decision 10).

## 컴포넌트 및 데이터 흐름

### Building Blocks

- **Airflow** (`infra/07-workflow/airflow/`) uses `CeleryExecutor`. The image
  is built from `airflow/Dockerfile`, which pins Airflow and the Keycloak
  provider. The API server uses `KeycloakAuthManager` with the Keycloak
  `home-airflow` client and Authorization Services, reads the fixed
  `airflow_api_jwt_secret`, trusts the CA bundle and runs with
  `--proxy-headers`. Its router applies only `gateway-standard-chain@file`.
- **Flower** routes through ForwardAuth.
- **n8n** (`infra/07-workflow/n8n/`) runs in queue mode
  (`EXECUTIONS_MODE: queue`) with an external task runner for the worker
  process (main starts none); its router applies only
  `gateway-standard-chain@file`, and n8n's own login authenticates users.
- **Broker:** both use the shared `mng-valkey`; no per-app broker exists
  (PROD-ADR-0022 decision 10).

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Airflow API server browser route | `airflow-apiserver` | Browsers through Traefik `gateway-standard-chain@file` | `KeycloakAuthManager` with the Keycloak `home-airflow` client and Authorization Services; [PROD-ADR-0009 Selective Native OIDC](../02.decisions/0009-selective-native-oidc-for-native-auth-apps.md) | The description records no failure handling for this interface. |
| Flower browser route | `flower` | Browsers through the Traefik ForwardAuth chain | ForwardAuth | The description records no failure handling for this interface. |
| n8n browser route | `n8n` | Browsers through Traefik `gateway-standard-chain@file` | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Celery and queue broker | `mng-valkey` (`04-data`) | Airflow (`CeleryExecutor`) and n8n queue mode (`EXECUTIONS_MODE: queue`) | The description links no contract for this interface. | A `mng-valkey` outage stops queued work in both engines; the queue is not a recovery record. |
| Workflow metadata store | `mng-pg` (`04-data`) | Airflow | The description links no contract for this interface. | PostgreSQL metadata and the application encryption key are the durable recovery authority. |
| Metrics and logs | `airflow-statsd-exporter` and Flower | Prometheus and Loki (`06-observability`) | The description links no contract for this interface. | The description records no failure handling for this interface. |

Airflow uses `CeleryExecutor` and a Keycloak `home-airflow` client with Authorization Services; its internal JWT is separate from the Keycloak access token. Flower routes through ForwardAuth, and n8n runs in queue mode with its own login.

### Runtime Behavior

#### Normal Flow

```text
Browser -> Traefik TLS -> airflow-apiserver -> Keycloak OIDC + Authorization Services
Browser -> Traefik ForwardAuth chain -> flower
Browser -> Traefik TLS -> n8n (own login)
DAG files -> scheduler / dag-processor -> Celery broker -> worker -> task metadata in mng-pg
```

The Airflow internal JWT is separate from the Keycloak access token.
PostgreSQL metadata and the application encryption key are the durable
recovery authority; the Valkey queue is in-flight coordination, not a recovery
record.

#### Failure and Recovery

Airflow, n8n and OAuth2 Proxy share `mng-valkey`, so its outage stops queued work in both engines (see Risks below). PostgreSQL metadata and the application encryption key are the durable recovery authority; the Valkey queue is in-flight coordination only.

## 배포·운영 토폴로지

`workflow` selects Airflow and n8n (excluding Flower, which is selected
separately by `airflow-flower`); `workflow-airflow` and `workflow-n8n`
select one each; core services are HOME and resolve `${AIRFLOW_VALKEY_HOST:-mng-valkey}`
and `${N8N_VALKEY_HOST:-mng-valkey}` to shared `mng-valkey`. Health-based boot
order, worker/task-runner healthcheck gating, and n8n non-root plus secret
guards are checked statically by the registered `infrastructure-hardening` gate
in `.github/workflow-contract.yml`. The `blog-ingestion`
capability profile selects the blog ingestion gateway, which shares isolated
internal networks only with `n8n-worker` and Traefik. `n8n-worker` submits reports
from Google Drive to it, and one receiver app on the Windows host reads and
acknowledges them through Traefik. The reports are not signed (owner decision). The
contract is in the
[relay README](../../../infra/07-workflow/n8n/workloads/vault-export-relay/README.md).

## 지속 운영 문서 승격 계획

The description reflects the current tree at its `updated` date and history lives in Git.

- [Airflow guide](../../05.operations/01.guides/08.workflows-and-automation/0050-airflow.md)
- [Workflow optimization hardening guide](../../05.operations/01.guides/08.workflows-and-automation/0054-workflow-optimization-hardening.md)
- [Workflow optimization hardening policy](../../05.operations/02.policies/08.workflows-and-automation/0054-workflow-optimization-hardening.md)
- [Workflow optimization hardening runbook](../../05.operations/03.runbooks/08.workflows-and-automation/0054-workflow-optimization-hardening.md)
- [Application authentication integration](../../05.operations/01.guides/03.identity-and-access/0079-application-auth-integration.md)
- [Derived Compose image projection](../../../infra/tech-stack.versions.json)
- Future hardening tracks Airflow DAG parse/schedule CI gates and worker autoscale criteria plus n8n workflow Git backup standardization and OpenBao credential integration; workflow services without tracked infra artifacts remain outside active scope.
- Consolidated and retired the former 07-Workflow Optimization Hardening Architecture Description (`PROD-AD-0018`) into this description on 2026-12-30.

## Quality Attributes

- **Reliability:** scheduler, worker and triggerer health and broker
  availability.
- **Security:** Airflow uses native OIDC; Flower uses ForwardAuth; n8n uses its own login.
- **Scalability:** Celery workers scale horizontally.
- **Observability:** Flower, the StatsD exporter, logs and metrics.
- **Operability:** provider, database migration and auth bootstrap procedures
  live in Stage 05.

### Risks

Airflow, n8n and OAuth2 Proxy share `mng-valkey`;
its outage stops queued work in both engines.

### Trade-offs

- Airflow and n8n share `mng-valkey` as broker with no per-app broker
  (PROD-ADR-0022 decision 10); the accepted cost is that a `mng-valkey` outage,
  shared also with OAuth2 Proxy, stops queued work in both engines (Risks).
- The Valkey queue is in-flight coordination, not a recovery record;
  PostgreSQL metadata and the application encryption key are the durable
  recovery authority (Normal Flow).
- n8n uses its own login with no gateway SSO (Constraints).

## Related Documents

### Decisions

- [PROD-ADR-0004 Airflow and n8n hybrid](../02.decisions/0004-airflow-n8n-hybrid-workflow.md)
- [PROD-ADR-0009 Selective Native OIDC](../02.decisions/0009-selective-native-oidc-for-native-auth-apps.md)
- [PROD-ADR-0019 Native OIDC for Open WebUI and the Airflow UI](../02.decisions/0019-native-oidc-open-webui-and-airflow.md)
- [PROD-ADR-0022 HOME Membership and Planned LABs](../02.decisions/0022-home-lab-membership.md)

### Requirement Mapping

- [REQ-0008 Workflow](../../01.requirements/0008-workflow.md)
