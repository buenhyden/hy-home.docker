---
title: "시험과 품질 가이드"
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

# 시험과 품질 가이드

## Responsibility

### Purpose

시험과 품질의 정상 구성과 사용 전제를 이해하고 필요한 통제와 실행 절차로 연결한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0061-k6.md](0061-k6.md) | root `k6` inventory job과 `quality_run.py` 격리 executor의 경계, OTLP 지표 경로와 결과 해석 |
| [0064-performance-testing.md](0064-performance-testing.md) | k6·WireMock·Locust LAB의 역할, 실행 전 입력, 결과 판정과 `perf_db` 적재 기준 |
| [0092-wiremock.md](0092-wiremock.md) | `api-mock` 기능·부하 모드, 추적 stub, admin API 노출 경계 |
| [0093-pact-broker.md](0093-pact-broker.md) | `contract-testing` 계약 저장소의 게시·검증 흐름, 인증, 준비 상태 |
| [0095-conftest.md](0095-conftest.md) | `policy-check` Rego 정책 검사의 규칙, 명령, 검사 범위 |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 가이드 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
