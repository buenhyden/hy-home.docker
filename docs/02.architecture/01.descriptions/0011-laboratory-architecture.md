---
title: "Administration and Experimentation Architecture Description"
version: "3.1.0"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-30"
artifact_id: "PROD-AD-0011"
parent_ids:
- "REQ-0012"
created: "2026-03-26"
---

# Administration and Experimentation Architecture Description

## 설계 대상과 제품 경계

- **Dozzle:** `admin`/`admin-logs`; reads Docker logs through a read-only socket,
  stores settings under `/data`, and uses both native OIDC configuration and the
  tracked gateway controls. A read-only socket does not restrict Docker API reads.
- **RedisInsight:** `admin`/`admin-data`; stores local connections/settings under
  `/data` and manages external Redis/Valkey targets. Target data remains owned by
  each target service. Current Compose does not declare `RI_ENCRYPTION_KEY`.
- **Open Notebook:** the standalone LAB `labs/open-notebook/docker-compose.yml` (moved from HOME on 2026-12-05), selected by its `lab-open-notebook` LAB profile; stores app data under the LAB data root, connects to its own SurrealDB on the LAB network, and uses LAB copies of its password/encryption-key secrets. It has no gateway route and is published only on the LAB bind address. Provider/API egress is a distinct authorization boundary.
- **SurrealDB:** the nested build in `labs/open-notebook/surrealdb`, in the same LAB, persists Open Notebook records under `/mydata` and publishes no host port.
- **MLflow:** `08-ai/mlflow` retains tracking and feature-owned DB provisioning under `mlops`/`data-science`; PostgreSQL metadata and SeaweedFS artifacts recover together. The browser uses ForwardAuth, while direct SDK access on all four declared networks lacks equivalent authentication.
- **JupyterLab:** the standalone LAB `labs/jupyterlab/docker-compose.yml`, selected by its `jupyterlab` LAB profile, retains its token-file startup guard and UID1000 notebook workspace under the LAB data root. It has no gateway route and is published only on the LAB bind address.
- **Non-goals:** this tier does not own primary Redis/Valkey backups, copied Docker
  logs, production notebook workloads, or Metabase. No current Metabase service is
  declared in this tier.

### Purpose and Readers

The former Laboratory capabilities now reside in their owning Data, Observability, AI and Analytics tiers; a Spec retired before the P17 cutover moved them there. This description records the structure of those operator and knowledge-work services; their obligations are owned by [REQ-0012](../../01.requirements/0012-laboratory.md).

### Context

Operators reach Dozzle and RedisInsight through the gateway and the Open Notebook LAB on the LAB bind address; Dozzle reads the Docker API/logs, RedisInsight connects to Redis/Valkey targets, and Open Notebook calls approved model/provider APIs and persists records in SurrealDB.

### Constraints

Preserve gateway/allowlist/authentication controls, protect local settings databases, and never expose provider credentials, target passwords, logs, notebook content, or encryption keys in evidence. Provider/API egress is a distinct authorization boundary, and a read-only Docker socket does not restrict Docker API reads. Runtime pins are owned by Compose/Dockerfile declarations; the
[derived Compose image projection](../../../infra/tech-stack.versions.json) supplies drift verification.

## 컴포넌트 및 데이터 흐름

### Building Blocks

```mermaid
flowchart LR
  Admin --> Gateway
  Gateway --> Dozzle --> DockerAPI[Docker API/logs]
  Gateway --> RedisInsight --> Targets[Redis/Valkey targets]
  Admin --> Notebook[Open Notebook LAB]
  Notebook --> SurrealDB[(SurrealDB /mydata)]
  Notebook --> Providers[approved model/provider APIs]
```

| Tool | Package | Ingress chain | Authentication |
| --- | --- | --- | --- |
| Dozzle | `infra/06-observability/dozzle` (`admin`) | `gateway-standard-chain`, `dozzle-admin-ip` | native Keycloak OIDC; Docker socket read-only |
| RedisInsight | `infra/04-data/redisinsight` (`admin`) | `gateway-standard-chain`, `redisinsight-admin-ip`, `sso-errors`, `sso-auth` | ForwardAuth |
| Open Notebook and SurrealDB LAB | `labs/open-notebook` (`lab-open-notebook`) | none (no gateway route) | password file; UI and API on LAB bind address only |
| MLflow | `infra/08-ai/mlflow` (`mlops`) | `gateway-standard-chain`, `sso-errors`, `sso-auth` | ForwardAuth |

Each standalone LAB lives in `labs/<name>/` with `docker-compose.yml`,
`README.md`, and `promotion.yaml` (governed by `POL-0107`) using secrets under
`secrets/labs/<name>/`; `labs/README.md` lists current LABs and no LAB is
promoted without owner approval.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Gateway routes to Dozzle and RedisInsight | Gateway | Operators | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Docker API and log streams | Docker API/logs through a read-only socket | Dozzle | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Redis/Valkey target connections | External Redis/Valkey targets | RedisInsight | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Model and provider API requests | Approved model/provider APIs | Open Notebook | The description links no contract for this interface. | The description records no failure handling for this interface. |
| SurrealDB records | SurrealDB (`/mydata`) | Open Notebook | The description links no contract for this interface. | Open Notebook recovery requires app data, SurrealDB data and the matching encryption key at one recovery point. |
| MLflow browser route and SDK access | MLflow | Browsers and SDK clients on the four declared networks | ForwardAuth for the browser route only | The description records service-level recovery only: PostgreSQL metadata and SeaweedFS artifacts recover together. |
| JupyterLab LAB bind address | JupyterLab | The description names no consumer for this interface. | The description links no contract for this interface. | The description records no failure handling for this interface. |

- Gateway routes operators to Dozzle and RedisInsight per the Building Blocks diagram; the JupyterLab and Open Notebook LABs have no gateway route and is published only on the LAB bind address.
- Dozzle uses native OIDC configuration with the tracked gateway controls; MLflow's browser uses ForwardAuth.
- Open Notebook uses LAB copies of its password/encryption-key secrets and connects to SurrealDB within the `labs/open-notebook` LAB.

### Runtime Behavior

#### Normal Flow

Dozzle requests Docker log streams, RedisInsight opens operator-defined target
connections, and Open Notebook sends approved provider requests while persisting
application records in SurrealDB. These flows are independent; selecting one
narrow profile must not grant another tool's target or API access.

#### Failure and Recovery

Runtime flows are independent: selecting one narrow profile must not grant another tool's target or API access. Restore rehearsals block provider egress, production Docker API, and production data targets until sanitized acceptance passes; recovery per service is described under Recoverability in Scenarios.

## 배포·운영 토폴로지

`admin` selects Dozzle and RedisInsight; `admin-logs`/`admin-data` select each
separately. Dozzle has its own Observability Compose leaf, included by the
root (`infra/common-optimizations.yml` supplies the shared template). Open
Notebook and SurrealDB are the standalone `labs/open-notebook` LAB,
moved from HOME on 2026-12-05 as PROD-ADR-0022 planned; its promotion record has
`kind: add`. `mlops` and `data-science` select MLflow and its
provisioner. JupyterLab is the standalone `labs/jupyterlab` LAB; its promotion
record has `kind: undecided`. Static source-drift hardening runs via
`scripts/hardening/check-all-hardening.sh 04-data 06-observability 08-ai` and
the CI `infrastructure-hardening` job; live access acceptance requires separate
runtime evidence.

## 지속 운영 문서 승격 계획

The description reflects the current tree at its `updated` date and history lives in Git. Operations guides:

- [Dozzle operations](../../05.operations/01.guides/07.observability/0072-dozzle.md)
- [Open Notebook operations](../../05.operations/01.guides/15.labs/0073-open-notebook.md)
- [RedisInsight operations](../../05.operations/01.guides/05.databases-and-storage/0076-redisinsight.md)
- [Laboratory optimization hardening guide](../../05.operations/01.guides/10.platform-and-backup/0074-laboratory-optimization-hardening.md)
- [Laboratory optimization hardening policy](../../05.operations/02.policies/10.platform-and-backup/0074-laboratory-optimization-hardening.md)
- [Laboratory optimization hardening runbook](../../05.operations/03.runbooks/10.platform-and-backup/0074-laboratory-optimization-hardening.md)
- Consolidated and retired the former Admin and Experiment Tools Hardening Architecture Description (`PROD-AD-0021`) into this description on 2026-12-30.
- An ADR retired before the P17 cutover
  selected Homer, Portainer, RedisInsight, Dozzle and Open Notebook with SurrealDB
  for the former `11-laboratory` tier, and recorded that the Docker socket
  exposure needs SSO access control. It was deprecated on 2026-10-29, when a
  Spec retired before the P17 cutover removed that tier, and was deleted on 2026-11-04. RedisInsight and Dozzle remain
  current under this description, Open Notebook with SurrealDB as a LAB; Homer and
  Portainer have no current service.

## Quality Attributes

- **Security:** preserve gateway/allowlist/authentication controls, protect local
  settings databases, and never expose provider credentials, target passwords,
  logs, notebook content, or encryption keys in evidence.
- **Recoverability:** Dozzle settings can be restored without a production Docker
  socket. RedisInsight local settings and each target database recover separately.
  Open Notebook recovery requires app data, SurrealDB data, and the matching
  encryption key at one recovery point; loss of the key can make provider secrets
  unreadable.
- **Isolation:** restore rehearsals block provider egress, production Docker API,
  and production data targets until sanitized acceptance passes.

### Trade-offs

- Dozzle reads Docker logs through a read-only socket, which does not restrict
  Docker API reads (설계 대상과 제품 경계, Constraints).
- MLflow's browser route uses ForwardAuth while direct SDK access on all four
  declared networks lacks equivalent authentication (설계 대상과 제품 경계).
- Open Notebook recovery needs app data, SurrealDB data and the matching
  encryption key at one recovery point; loss of the key can make provider
  secrets unreadable (Quality Attributes).
- Current Compose does not declare `RI_ENCRYPTION_KEY` for RedisInsight
  (설계 대상과 제품 경계).

## Related Documents

### Decisions

- [PROD-ADR-0022 HOME Membership and Planned LABs](../02.decisions/0022-home-lab-membership.md)

### Requirement Mapping

- [Laboratory requirement](../../01.requirements/0012-laboratory.md)
