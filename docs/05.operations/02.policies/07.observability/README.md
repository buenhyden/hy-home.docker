---
title: "관측 정책"
version: "1.0.2"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
---

# 관측 정책

## Responsibility

### Purpose

관측의 적용 범위의 필수 통제, 승인, 예외와 검토 기준을 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0039-alertmanager.md](0039-alertmanager.md) | Alertmanager routing·grouping·inhibition·receiver·silence와 secret 렌더링 통제를 정한다. |
| [0040-alloy.md](0040-alloy.md) | Alloy 설정 선택, discovery·relabel·exporter·route와 품질 metric 수신 통제를 정한다. |
| [0041-grafana.md](0041-grafana.md) | Grafana provisioning, datasource UID, Keycloak role mapping, secret과 route 통제를 정한다. |
| [0043-loki.md](0043-loki.md) | Loki retention, SeaweedFS storage, cardinality, compactor, resource와 LAN 예외 통제를 정한다. |
| [0044-observability-optimization-hardening.md](0044-observability-optimization-hardening.md) | 관측 tier의 gateway 경계, health 의존성, 커스텀 이미지 하드닝과 확장 승인 조건을 정한다. |
| [0045-prometheus.md](0045-prometheus.md) | Prometheus scrape·rule·TSDB·lifecycle·secret·API route와 host·GPU exporter 통제를 정한다. |
| [0046-pushgateway.md](0046-pushgateway.md) | Pushgateway의 사용 범위, label·stale group 관리와 Prometheus scrape 연동 요구를 정한다. |
| [0047-pyroscope.md](0047-pyroscope.md) | Pyroscope ingestion 제한, filesystem storage, label cardinality, route와 health 통제를 정한다. |
| [0048-telemetry-retention.md](0048-telemetry-retention.md) | metrics·logs·traces·profiles의 보존 요구와 현재 구현의 미준수 경계를 정한다. |
| [0049-tempo.md](0049-tempo.md) | Tempo ingestion, SeaweedFS storage, metrics generator, retention gap과 LAN 예외 통제를 정한다. |
| [0072-dozzle.md](0072-dozzle.md) | OPTIONAL 특권 뷰어 Dozzle의 OIDC·CIDR·socket·로그 프라이버시 통제를 정한다. |
| [0087-gatus.md](0087-gatus.md) | Gatus의 native OIDC, metrics 경계, SQLite 상태와 업그레이드 통제를 정한다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 정책 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
