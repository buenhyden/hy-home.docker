---
title: "Choice of Spilo/Patroni for PostgreSQL HA"
version: "3.0.1"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-ADR-0003"
parent_ids:
- "PROD-AD-0004"
created: "2026-03-26"
---

# PROD-ADR-0003: Choice of Spilo/Patroni for PostgreSQL HA

## 개발 맥락과 제약

### Problem and Drivers

This document is the architecture decision record for adopting a Patroni and Etcd based high-availability (HA) cluster solution, instead of a single PostgreSQL instance, to guarantee data integrity and uptime for `hy-home.docker`.

- Need to prevent a single point of failure (SPOF) in the data tier.
- Need automated failover and replication-lag monitoring.
- Need flexible cluster configuration and operational convenience in a container environment.

#### Sources

The confirming evidence for this decision is limited to the Architecture Description, Spec, and Operations documents linked below, and the current repository configuration. It makes no claim about runtime state without separate execution evidence.

- **PRD**: [../../01.requirements/0004-data.md](../../01.requirements/0004-data.md)
- **Architecture Description**: [../descriptions/0004-data-architecture.md](../01.descriptions/0004-data-architecture.md)

### Decision Scope

Explicit non-goals:

- Database sharding (out of scope for this ADR).
- Application-level data migration strategy.

## 검토한 기술 대안

### Considered Options

#### Vanilla PostgreSQL with Replication

- Good: simple configuration and low resource consumption.
- Bad: needs manual failover and replication-lag monitoring is difficult.

#### Postgres Operator (K8s)

- Good: highly automated in a Kubernetes environment.
- Bad: introduces significant overhead since the current environment is Docker Compose based.

### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Vanilla PostgreSQL with Replication | Simple configuration and low resource consumption. | Needs manual failover, and replication-lag monitoring is difficult. | Not chosen because it needs manual failover and makes replication-lag monitoring difficult. |
| Postgres Operator (K8s) | Highly automated in a Kubernetes environment. | Introduces significant overhead since the current environment is Docker Compose based. | Not chosen because it adds significant overhead in the current Docker Compose based environment. |
| Spilo (Zalando's PostgreSQL + Patroni) with Etcd | Minimizes data loss and increases uptime on failure with automated failover; Patroni with Etcd gives stable leader election. | Increased resource consumption from the 3-node configuration and complex routing through HAProxy (pg-router); per a retired Spec it runs only in the standalone LAB on one host, so it is not host HA. | Selected to meet the drivers of preventing a data-tier SPOF, automated failover and replication-lag monitoring, and flexible cluster configuration in a container environment. |

Vanilla replication was not chosen because it needs manual failover and makes replication-lag monitoring difficult. The Postgres Operator was not chosen because it adds significant overhead in the current Docker Compose based environment.

## 선택과 근거

### Chosen Option

**Spilo (Zalando's PostgreSQL + Patroni)** is selected for the PostgreSQL HA
topology. A retired Spec narrowed where it runs: the topology exists only in the
standalone LAB `labs/postgresql-ha/docker-compose.yml`. HOME `mng-pg` and DEV `dev-pg` are
single nodes without failover, and the LAB nodes share one host, so the LAB
exercises replication and failover but is not host HA.

- **Patroni**: works with Etcd to provide stable leader election and automatic failover.
- **Spilo Image**: uses the proven PostgreSQL HA image maintained by Zalando.
- **Etcd**: manages cluster state as a strongly consistent store.

### Authority and Effect

Decided by the owner, @buenhyden; status `accepted`. No separate approval record is linked. Effective from 2026-03-26.

## 운영 영향 및 이관 대상

### Impacts

- **Positive**: minimizes data loss and increases uptime on failure, with automated failover.
- **Trade-offs**: increased resource consumption from the 3-node configuration, and a need for complex routing configuration through HAProxy (pg-router).

### Follow-up

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

No follow-up work is recorded in this decision.
