---
title: "DEV Timescale, InfluxDB Retirement and Load Tools"
version: "2.0.0"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-16"
artifact_id: "PROD-ADR-0012"
parent_ids:
- "PROD-AD-0004"
- "PROD-AD-0024"
created: "2026-10-07"
---

# PROD-ADR-0012: DEV Timescale, InfluxDB Retirement and Load Tools

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the architecture-decision payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 개발 맥락과 제약

##### Context

###### Problem and Drivers
<!-- core-payload-level:4 -->

The 2026-10-07 user request asks for one time-series and test-result store,
removal of every active InfluxDB surface, a single default load tool, and
HA/replica services kept out of normal startup. At `main` `23b0e6959`,
`dev-pg` already runs a TimescaleDB build, `mng-pg` holds management metadata,
k6 has a run/result contract, Locust and every HA/cluster service already
live in standalone `labs/*.yml` files, and `infra/04-data/influxdb` is still
root-included with its own profile and Traefik route. A retired ADR listed InfluxDB
in the Data tier and REQ-0005-FR-0001 still required it. A retired Spec recorded the
baseline and inventory.

Reuse running engines and contracts. Keep one owner per data role. Do not
duplicate raw results across stores. Keep normal startup free of lab topology.
Removal must be complete in source while data disposal stays a separate,
verified operation.

###### Sources
<!-- core-payload-level:5 -->

- [PROD-AD-0004](../01.descriptions/0004-data-architecture.md)
- [PROD-AD-0024](../01.descriptions/0024-home-development-host.md)
- [PROD-ADR-0022](0022-home-lab-membership.md)

###### Decision Scope
<!-- core-payload-level:4 -->

This decision covers the DEV TimescaleDB time-series and test-result store, the retirement of InfluxDB from every active surface, the default load tool, and the placement of HA/replica topologies. It affected the Data tier list of an ADR since retired, REQ-0005, PROD-AD-0004/PROD-AD-0012, POL-0078 and the InfluxDB guide, policy and runbook.

#### 검토한 기술 대안

##### Options

###### Considered Options
<!-- core-payload-level:4 -->

- Keep InfluxDB as an optional service: rejected; the request retires it and
  it would remain a second time-series owner.
- QuestDB, ClickHouse or VictoriaMetrics: deferred to LAB comparison when a
  measured bottleneck appears; none has a current consumer.
- TimescaleDB on MNG: rejected; no MNG consumer needs it.
- Locust as default: rejected for now; k6 already owns the result contract.
  The choice is reopened if Python protocol needs dominate.
- Root profiles for HA services: rejected; explicit service targeting
  activates a profiled service, so a profile cannot keep lab services out.

###### Trade-offs
<!-- core-payload-level:4 -->

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Keep InfluxDB as an optional service | The ADR records no benefit for this option. | It would remain a second time-series owner. | Rejected; the request retires InfluxDB and it would remain a second time-series owner. |
| QuestDB, ClickHouse or VictoriaMetrics | The ADR records no benefit for this option. | None has a current consumer. | Deferred to LAB comparison when a measured bottleneck appears; none has a current consumer. |
| TimescaleDB on MNG | The ADR records no benefit for this option. | No MNG consumer needs it. | Rejected; no MNG consumer needs it, and MNG PostgreSQL stays plain PostgreSQL for service metadata. |
| Locust as default | The ADR records no benefit for this option. | k6 already owns the result contract. | Rejected for now; k6 already owns the result contract. The choice is reopened if Python protocol needs dominate. |
| Root profiles for HA services | The ADR records no benefit for this option. | Explicit service targeting activates a profiled service, so a profile cannot keep lab services out. | Rejected; a profile is a selector, not an isolation boundary. |
| DEV TimescaleDB for time-series and `perf_db` results, InfluxDB retired, k6 default, HA/replica topologies in standalone LAB files (chosen) | Reuses running engines and contracts, keeps one owner per data role, and keeps normal startup free of lab topology. | A DEV-only engine shares CPU and I/O between projects; real data export, purge and HOME container removal stay `NOT_RUN` until a confirmed target and recovery path exist. | Chosen; it answers the request for one time-series and test-result store, removal of every active InfluxDB surface, a single default load tool and HA/replica services kept out of normal startup. |

Each option's reason for rejection or deferral is stated in its entry above. The chosen decisions reuse running engines and contracts, keep one owner per data role, and keep normal startup free of lab topology.

#### 선택과 근거

##### Decision

###### Chosen Option
<!-- core-payload-level:4 -->

1. DEV TimescaleDB is the store for project time-series history and for
   `perf_db` results. Run, attempt, verdict and checksum records stay ordinary
   relational tables; only measured point/histogram tables become hypertables.
2. MNG PostgreSQL stays plain PostgreSQL for service metadata. It receives no
   TimescaleDB extension and no test raw data.
3. InfluxDB is retired from every active surface: service, root include,
   profile, route, env keys, version projection, consumers, active operations
   documents and their tests. Historical records and the migration receipt
   stay. Source removal and data purge are reported separately.
4. k6 is the default load tool. Locust stays a standalone LAB for Python or
   protocol comparisons. WireMock simulates dependencies and is not a load
   generator. Live load metrics flow through the existing Alloy to Prometheus;
   final results are imported into `perf_db` after the run.
5. HA, replica and multi-broker topologies stay in standalone LAB files with
   their own project, network, data root, secrets and ports. They are never
   root-included; a profile is a selector, not an isolation boundary.

###### Authority and Effect
<!-- core-payload-level:4 -->

Decided by the owner, @buenhyden; status `accepted`. No separate approval record is linked. Effective from 2026-10-07, the date the Follow-up records for acceptance.

#### 운영 영향 및 이관 대상

##### Consequences

###### Impacts
<!-- core-payload-level:4 -->

The retired ADR's Data tier list lost InfluxDB when the retirement change landed;
its storage/processing boundary is otherwise unchanged. REQ-0005,
PROD-AD-0004/PROD-AD-0012, POL-0078 and the InfluxDB guide, policy and runbook change
in that same follow-on package. A DEV-only engine shares CPU and I/O between
projects; a separate quality instance is considered only after measured
interference, never by moving load to MNG.

###### Follow-up
<!-- core-payload-level:4 -->

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

Accepted on 2026-10-07 with a Spec retired before the P17 cutover, which implemented
decisions 1-3 and retired InfluxDB. Decisions 4 and 5 describe the current source (k6 default,
Locust and HA topologies in standalone LAB files); the live load metric path
is completed by the follow-on quality package. Real data export, purge and HOME container removal
need a confirmed target and recovery path; until then they stay `NOT_RUN`.

###### Compliance
<!-- core-payload-level:5 -->

The retirement package proves an empty active reference set outside history,
a root model without `influxdb`, and passing replacement regressions. The
LAB package proves no LAB key or network in the root `--profile '*'` model
and a standalone render for each LAB file.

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
