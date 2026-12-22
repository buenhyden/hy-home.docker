---
title: "시험과 품질 런북"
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

# 시험과 품질 런북

## Responsibility

### Purpose

시험과 품질의 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0061-k6.md](0061-k6.md) | 승인된 격리 k6 실행의 준비, 취소·정리, 지표 누락 진단 |
| [0064-performance-testing.md](0064-performance-testing.md) | 공유 서비스에 영향을 준 k6·Locust LAB 부하의 중단과 대상 회복 판정 |
| [0092-wiremock.md](0092-wiremock.md) | 모드 이상, stub 404, 매핑 로드 실패, 메모리 한계 대응 |
| [0093-pact-broker.md](0093-pact-broker.md) | 프로비저닝 실패, 비정상 broker, 401, DB 손실, 자격 증명 교체 |
| [0095-conftest.md](0095-conftest.md) | 정책 검사 실패 단계 분리와 선언·규칙 수정 |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 런북 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
