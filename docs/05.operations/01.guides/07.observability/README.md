---
title: "관측 가이드"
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

# 관측 가이드

## Responsibility

### Purpose

관측의 정상 구성과 사용 전제를 이해하고 필요한 통제와 실행 절차로 연결한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0039-alertmanager.md](0039-alertmanager.md) | Alertmanager의 route·receiver·inhibition·silence와 secret 렌더링 경계를 설명한다. |
| [0040-alloy.md](0040-alloy.md) | Alloy의 두 설정 파일, log·trace·profile·품질 metric 파이프라인과 구현 경계를 설명한다. |
| [0041-grafana.md](0041-grafana.md) | Grafana의 datasource·dashboard provisioning, Keycloak OAuth와 신호 연결을 설명한다. |
| [0042-lgtm-stack.md](0042-lgtm-stack.md) | 관측 tier 전체 서비스, 신호별 data path와 storage 경계를 한눈에 연결한다. |
| [0043-loki.md](0043-loki.md) | Loki의 SeaweedFS 저장, retention, label cardinality, Alloy 수집과 LogQL 조회를 설명한다. |
| [0044-observability-optimization-hardening.md](0044-observability-optimization-hardening.md) | 관측 tier의 gateway·SSO 정렬, health 의존성, 커스텀 이미지 하드닝과 cAdvisor 경계를 설명한다. |
| [0045-prometheus.md](0045-prometheus.md) | Prometheus의 선택 config, scrape job, alert rule, TSDB와 host·GPU exporter 경계를 설명한다. |
| [0046-pushgateway.md](0046-pushgateway.md) | Pushgateway의 batch metric push·삭제와 현재 없는 Prometheus scrape 연동을 설명한다. |
| [0047-pyroscope.md](0047-pyroscope.md) | Pyroscope의 local filesystem 저장, 입력 제한, Alloy profile source와 readiness를 설명한다. |
| [0049-tempo.md](0049-tempo.md) | Tempo의 OTLP 수신, SeaweedFS 저장, metrics generator와 retention gap을 설명한다. |
| [0072-dozzle.md](0072-dozzle.md) | OPTIONAL admin 로그 뷰어 Dozzle의 native OIDC·CIDR·Docker socket 경계를 설명한다. |
| [0087-gatus.md](0087-gatus.md) | Gatus의 native OIDC status UI, SQLite probe history와 수명 주기를 설명한다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 가이드 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
