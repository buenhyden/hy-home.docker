---
title: "Analytics Tier Architecture Description"
version: "3.0.3"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-31"
artifact_id: "PROD-AD-0012"
parent_ids:
- "REQ-0005"
created: "2026-03-26"
---

# Analytics Tier Architecture Description

## 설계 대상과 제품 경계

The analytics capability covers seven execution packages, delivered as four LAB entrypoints: Flink, Spark, Trino and Great Expectations (`lakehouse`), Superset, dbt and JupyterLab. No LAB is promoted; promotion is an owner decision recorded in each `labs/<name>/promotion.yaml`. Great Expectations validates data; software verification belongs to `11-quality`. Data owns the shared object/database stores;
Messaging transports events; Workflow schedules jobs; Observability handles
operational telemetry. Each LAB is its own Compose project (`hy-home-lab-<name>`), which isolates its project and network names but not host failure.

### Purpose and Readers

The analytics tier groups stream/batch processing, SQL queries, transformation,
data quality and BI for data engineers and analysts. Since a retired Spec its packages
are standalone LAB entrypoints (`labs/lakehouse/docker-compose.yml`, `labs/dbt/docker-compose.yml`,
`labs/superset/docker-compose.yml`, `labs/jupyterlab/docker-compose.yml`) that join no HOME network and reach
HOME stores only through approved LAB endpoint inputs; `infra/12-analytics` holds
no root package. The former description
covered only `04-data/analytics` storage engines; PROD-ADR-0022 makes the storage
versus processing boundary explicit. The single-node OpenSearch was retired on 2026-12-05; InfluxDB is retired (POL-0100).

### Context

The owners of shared stores, events, scheduling and telemetry are named under 설계 대상과 제품 경계. LAB packages reach HOME stores only through approved LAB endpoint inputs. Related material:

- [Analytics packages](../../../infra/12-analytics/README.md) and [LAB sources](../../../labs/README.md)
- [platform map](../../00.workspace/02.architecture/01.descriptions/0007-implemented-docker-platform-architecture.md)

### Constraints

Optional profiles, network/secret boundaries, loopback-only interfaces and the static-validation limit are stated under Quality Attributes; version pins remain in Compose/Dockerfiles.

## 컴포넌트 및 데이터 흐름

### Building Blocks

| Package | Interface and dependency | Activation |
| --- | --- | --- |
| Flink | stream/batch SQL and Iceberg catalog; Kafka input selected separately | `lab-lakehouse` (LAB) |
| Spark | batch and Iceberg table maintenance | `lab-lakehouse` (LAB) |
| Trino | SQL over the SeaweedFS Iceberg catalog | `lab-lakehouse` (LAB) |
| Great Expectations | quality checks through Trino | `lab-lakehouse` (LAB) |
| Superset | BI, Keycloak OIDC and mng-pg metadata; configured Trino datasource | `lab-superset` (LAB) |
| dbt | PostgreSQL transformations using feature-owned grants/schema | `lab-dbt` (LAB) |
| JupyterLab | interactive data analysis, token-protected kernels and optional MLflow SDK access | `jupyterlab` (LAB) |

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Flink stream/batch SQL and Iceberg catalog | Flink (`lab-lakehouse`) | Iceberg tables on SeaweedFS | SeaweedFS Iceberg catalog; [platform map](../../00.workspace/02.architecture/01.descriptions/0007-implemented-docker-platform-architecture.md) | The description records no failure handling for this interface. |
| Spark batch and Iceberg table maintenance | Spark (`lab-lakehouse`) | Iceberg tables on SeaweedFS | SeaweedFS Iceberg catalog; [platform map](../../00.workspace/02.architecture/01.descriptions/0007-implemented-docker-platform-architecture.md) | The description records no failure handling for this interface. |
| Trino SQL over the Iceberg catalog | Trino (`lab-lakehouse`) | Great Expectations and Superset | SeaweedFS Iceberg catalog | The description records no failure handling for this interface. |
| Superset BI | Superset (`lab-superset`) | Data engineers and analysts | Keycloak OIDC | The description records no failure handling for this interface. |
| dbt PostgreSQL transformations | PostgreSQL | dbt (`lab-dbt`) | Feature-owned grants and schema | The description records no failure handling for this interface. |
| JupyterLab kernels and optional MLflow SDK | JupyterLab (`jupyterlab`) | The description names no consumer for this interface. | Token-protected kernels | The description records no failure handling for this interface. |
| Approved LAB endpoint inputs to HOME stores | HOME stores | LAB packages | [LAB sources](../../../labs/README.md) | The description records no failure handling for this interface. |

The Building Blocks table lists each package's interface: Flink stream/batch SQL and Iceberg catalog, Spark Iceberg maintenance, Trino SQL over the SeaweedFS Iceberg catalog, Great Expectations checks through Trino, Superset with Keycloak OIDC and a Trino datasource, dbt over PostgreSQL, and JupyterLab with optional MLflow SDK access.

### Runtime Behavior

#### Normal Flow

Flink writes and Spark maintains Iceberg tables on SeaweedFS; Trino reads them.
Great Expectations validates through Trino and Superset presents configured
data sources. dbt uses PostgreSQL, not an implied Trino adapter. Shared
storage identity, schema ownership and provisioning stay unchanged. Running
a query engine does not automatically ingest a Kafka topic or run a dbt model.

#### Failure and Recovery

Each LAB is its own Compose project, which isolates its project and network names but not host failure. Checkpoint and metadata preservation is stated under Quality Attributes. Running-container reconciliation is a separate operational action.

## 배포·운영 토폴로지

Root Compose includes none of these packages. Each LAB entrypoint is started
on its own and selected by its LAB profile; none has a HOME activation. Service
identities are unchanged by the move. Running-container reconciliation is a
separate operational action.

## 지속 운영 문서 승격 계획

The description reflects the current tree at its `updated` date and history lives in Git; the former description covered only `04-data/analytics` storage engines.

Operations guides:

- [Lakehouse guide](../../05.operations/01.guides/15.labs/0094-lakehouse.md)
- [Superset guide](../../05.operations/01.guides/15.labs/0097-superset.md)
- [dbt guide](../../05.operations/01.guides/15.labs/0090-dbt.md)

## Quality Attributes

Retain optional profiles and current network/secret boundaries. Preserve
Flink checkpoints and Superset metadata; processing packages are not assumed
stateless. Loopback-only Trino/Flink interfaces remain loopback-only. No
performance, HA, authenticated runtime or backup success is inferred from
static source validation. Runtime version pins remain in Compose/Dockerfiles.

### Trade-offs

- Each analytics package runs as its own standalone LAB Compose project,
  which isolates its project and network names but not host failure (System
  Boundary, Failure and Recovery).
- Processing packages are not assumed stateless: Flink checkpoints and
  Superset metadata must be preserved (Quality Attributes).
- No performance, HA, authenticated runtime or backup success is inferred
  from static source validation (Quality Attributes).

## Related Documents

### Decisions

- [PROD-ADR-0022](../02.decisions/0022-home-lab-membership.md)
- [POL-0100](../../05.operations/02.policies/05.databases-and-storage/0100-development-database.md)

### Requirement Mapping

- [REQ-0005](../../01.requirements/0005-data-analytics.md)
