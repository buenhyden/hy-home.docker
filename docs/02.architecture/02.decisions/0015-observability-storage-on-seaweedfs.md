---
title: "Observability Object Storage on SeaweedFS"
version: "2.0.0"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-16"
artifact_id: "PROD-ADR-0015"
parent_ids:
- "PROD-AD-0006"
created: "2026-11-06"
---

# PROD-ADR-0015: Observability Object Storage on SeaweedFS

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

The observability tier runs the Grafana LGTM stack (Loki, Grafana, Tempo,
Prometheus) with Grafana Alloy as the collector. Loki and Tempo store their
data in the shared SeaweedFS S3 service: the images are `hy/loki:*-seaweedfs`
and `hy/tempo:*-seaweedfs`, and each reads its own SeaweedFS S3 secret
(`seaweedfs_s3_loki_secret_key`, `seaweedfs_s3_tempo_secret_key`) and waits on
the `seaweedfs-buckets` job (`infra/06-observability/docker-compose.yml`). No
MinIO runtime exists. Long-term metrics storage is not implemented in tracked
Compose.

- Metrics, logs and traces must correlate in one UI.
- One collector should replace per-signal agents.
- Object storage should be the shared S3 service the platform already runs,
  not a second one.

###### Sources
<!-- core-payload-level:5 -->

Evidence is the current repository configuration; no runtime state is
claimed.

- [REQ-0007 Observability](../../01.requirements/0007-observability.md)
- [PROD-AD-0006 Observability architecture](../01.descriptions/0006-observability-architecture.md)
- [PROD-ADR-0007 Observability hardening](0007-observability-hardening-and-ha-expansion-strategy.md)

###### Decision Scope
<!-- core-payload-level:4 -->

This decision covers the observability tier (06-observability): the LGTM
stack, the Alloy collector and the object storage backend of Loki and Tempo.
ELK is not excluded for a specialized search need, which is evaluated on its
own; commercial SaaS migration is out of scope.

#### 검토한 기술 대안

##### Options

###### Considered Options
<!-- core-payload-level:4 -->

- ELK stack: rejected; high memory and storage footprint and weak tracing
  integration.
- Vanilla OpenTelemetry Collector: rejected; weaker discovery and integration
  with Loki and Prometheus than Alloy.
- A dedicated MinIO for Loki and Tempo: rejected; it duplicates the shared
  SeaweedFS S3 service.
- LGTM with Alloy on the shared SeaweedFS S3: selected.

###### Trade-offs
<!-- core-payload-level:4 -->

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| ELK stack | The ADR records no benefit for this option. | High memory and storage footprint and weak tracing integration. | Rejected; high memory and storage footprint and weak tracing integration. |
| Vanilla OpenTelemetry Collector | The ADR records no benefit for this option. | Weaker discovery and integration with Loki and Prometheus than Alloy. | Rejected; weaker discovery and integration with Loki and Prometheus than Alloy. |
| A dedicated MinIO for Loki and Tempo | The ADR records no benefit for this option. | It duplicates the shared SeaweedFS S3 service. | Rejected; it duplicates the shared SeaweedFS S3 service. |
| LGTM with Alloy on the shared SeaweedFS S3 | One Grafana UI for every signal, one collector to manage, and object storage reuses the shared SeaweedFS service and its operations documents. | Loki and Tempo depend on SeaweedFS availability, so a SeaweedFS outage stops log and trace ingestion; Alloy's configuration language must be learned. | Selected; metrics, logs and traces must correlate in one UI, one collector should replace per-signal agents, and object storage should be the shared S3 service the platform already runs. |

- Trade-off: Loki and Tempo depend on SeaweedFS availability; a SeaweedFS
  outage stops log and trace ingestion.
- Trade-off: Alloy's configuration language must be learned.

#### 선택과 근거

##### Decision

###### Chosen Option
<!-- core-payload-level:4 -->

1. Adopt the Grafana LGTM stack for metrics, logs and traces, navigated from
   one Grafana.
2. Adopt Grafana Alloy as the single collector for OTLP and Prometheus
   telemetry.
3. Loki and Tempo store their objects in SeaweedFS S3, each with its own
   bucket and its own credential injected as a Docker Secret.
4. The Loki and Tempo SeaweedFS collections are excluded from the backup state
   set; telemetry is rebuildable, not backed up.

###### Authority and Effect
<!-- core-payload-level:4 -->

Decided by the owner, @buenhyden; status `accepted`. No separate approval
record is linked. Effective from 2026-11-06.

###### Supersession
<!-- core-payload-level:5 -->

This record replaces an earlier ADR, deleted in the same change (WS-ADR-0007)
and retired before the P17 cutover. That ADR
adopted the LGTM stack and Grafana Alloy, rejecting the ELK stack (heavy
memory and storage, weak tracing integration) and a vanilla OpenTelemetry
Collector (weaker Grafana ecosystem integration), and chose an S3 (MinIO)
backend for Loki and Tempo. The LGTM and Alloy decisions carry forward
unchanged; the backend is now SeaweedFS.

#### 운영 영향 및 이관 대상

##### Consequences

###### Impacts
<!-- core-payload-level:4 -->

- Positive: one Grafana UI for every signal; one collector to manage.
- Positive: object storage reuses the shared SeaweedFS service and its
  operations documents.

###### Follow-up
<!-- core-payload-level:4 -->

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

None.

###### Compliance
<!-- core-payload-level:5 -->

`scripts/hardening/check-all-hardening.sh 06-observability` and the CI
`infrastructure-hardening` job guard the tier.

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
