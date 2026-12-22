---
title: "시험과 품질 정책"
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

# 시험과 품질 정책

## Responsibility

### Purpose

시험과 품질의 적용 범위의 필수 통제, 승인, 예외와 검토 기준을 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0061-k6.md](0061-k6.md) | 격리 executor 전용 트래픽, 지표 relay·token, 증거와 정리 통제 |
| [0064-performance-testing.md](0064-performance-testing.md) | 대상 승인, 환경 격리, 결과 이력·보존과 접근 통제 |
| [0092-wiremock.md](0092-wiremock.md) | 모드 선택, loopback 노출, 합성 stub, request journal 통제 |
| [0093-pact-broker.md](0093-pact-broker.md) | 프로비저닝 권한, Basic 인증, loopback 노출, 자격 증명 경계 |
| [0095-conftest.md](0095-conftest.md) | 규칙·allowlist·unit test, job 접근 범위, corpus 권위 |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 정책 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
