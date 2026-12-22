---
title: "메시징과 CDC 가이드"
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

# 메시징과 CDC 가이드

## Responsibility

### Purpose

메시징과 CDC의 정상 구성과 사용 전제를 이해하고 필요한 통제와 실행 절차로 연결한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0036-kafka.md](0036-kafka.md) | 루트의 선택형 단일 KRaft broker, Kafbat 관리 UI, exporter와 init을 안내한다. Schema Registry와 Connect는 별도 LAB 구성에 속한다. |
| [0037-messaging-optimization-hardening.md](0037-messaging-optimization-hardening.md) | 이 가이드는 05-messaging 계층의 hardening 점검 범위를 설명한다. 현재 messaging surface는 Kafka 전용이며 OPTIONAL이다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 가이드 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
