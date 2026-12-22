---
title: "관측 런북"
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

# 관측 런북

## Responsibility

### Purpose

관측의 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0039-alertmanager.md](0039-alertmanager.md) | Alertmanager readiness, Prometheus 전달, 렌더링 설정과 알림 경로를 진단·복구한다. |
| [0040-alloy.md](0040-alloy.md) | Alloy readiness, Docker discovery, OTLP 입력과 downstream exporter를 진단·복구한다. |
| [0041-grafana.md](0041-grafana.md) | Grafana readiness, OAuth 역할 매핑, datasource·provisioning을 진단·복구한다. |
| [0043-loki.md](0043-loki.md) | Loki readiness, Alloy 입력, SeaweedFS 저장·retention을 진단하고 재시작·rollback한다. |
| [0044-observability-optimization-hardening.md](0044-observability-optimization-hardening.md) | 관측 hardening 회귀(middleware, 의존성, 이미지, 검사)를 진단하고 rollback한다. |
| [0045-prometheus.md](0045-prometheus.md) | Prometheus readiness, config·rule 검증, reload, scrape target과 TSDB 증상을 다룬다. |
| [0046-pushgateway.md](0046-pushgateway.md) | Pushgateway의 stale·오염 metric group 정리, readiness와 메모리 버퍼 초기화를 다룬다. |
| [0047-pyroscope.md](0047-pyroscope.md) | Pyroscope readiness, profile 입력, 로컬 저장소와 용량 문제를 진단한다. |
| [0049-tempo.md](0049-tempo.md) | Tempo readiness, OTLP 수집, SeaweedFS 저장, metrics generator와 WAL 증상을 다룬다. |
| [0072-dozzle.md](0072-dozzle.md) | Dozzle의 OIDC/CIDR 거부, 로그 스트림, socket 오류, 설정 손실과 업그레이드를 다룬다. |
| [0087-gatus.md](0087-gatus.md) | Gatus readiness, 승인된 배포, SQLite 백업·복구와 native OIDC 운영을 다룬다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 런북 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
