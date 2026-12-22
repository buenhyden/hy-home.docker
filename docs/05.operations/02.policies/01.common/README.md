---
title: "공통 운영 정책"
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

# 공통 운영 정책

## Responsibility

### Purpose

공통 운영의 적용 범위의 필수 통제, 승인, 예외와 검토 기준을 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0001-common-optimizations-template-exceptions.md](0001-common-optimizations-template-exceptions.md) | 이 문서는 `infra/common-optimizations.yml` 적용 시 허용되는 예외 목록과 승인 기준을 정의한다. |
| [0004-harness-agent-first-engineering.md](0004-harness-agent-first-engineering.md) | 이 운영 정책은 `hy-home.docker`의 하네스 엔지니어링과 Agent-first Engineering 계약을 유지하기 위한 통제 기준을 정의한다. |
| [0006-infrastructure-optimization-governance.md](0006-infrastructure-optimization-governance.md) | 이 정책은 root Compose가 include하는 정상 서비스와 `labs/*/docker-compose.yml`의 LAB 서비스에 대한 공통 운영 통제와 개선 백로그를 소유한다. |
| [0078-compose-profile-vocabulary.md](0078-compose-profile-vocabulary.md) | 추적된 Compose profile의 이름·분류·목적을 소유하며, 여러 profile 선택은 합집합이고 보안 격리를 제공하지 않는다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 정책 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
