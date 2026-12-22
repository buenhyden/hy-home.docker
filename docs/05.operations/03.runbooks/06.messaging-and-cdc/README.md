---
title: "메시징과 CDC 런북"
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

# 메시징과 CDC 런북

## Responsibility

### Purpose

메시징과 CDC의 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0036-kafka.md](0036-kafka.md) | HOME 단일 broker의 정적 진단과 계획된 백업·복제 캡처·격리 복원을 다룬다. |
| [0037-messaging-optimization-hardening.md](0037-messaging-optimization-hardening.md) | 이 런북은 Kafka family hardening baseline을 컨테이너를 시작하지 않고 정적으로 점검하는 절차를 다룬다. |

독립 Kafka LAB과 그 Schema Registry·Connect는 [RUN-0108](../15.labs/0108-kafka-cluster.md)을 따른다.

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 런북 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
