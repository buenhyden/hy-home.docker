---
title: "게이트웨이와 네트워크 가이드"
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

# 게이트웨이와 네트워크 가이드

## Responsibility

### Purpose

게이트웨이와 네트워크의 정상 구성과 사용 전제를 이해하고 필요한 통제와 실행 절차로 연결한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0012-edge-routing-stack.md](0012-edge-routing-stack.md) | 이 문서는 `01-gateway` 티어의 초기 설정 및 검증 가이드이다. |
| [0013-traefik.md](0013-traefik.md) | 이 문서는 `Traefik Primary` 모델에서 01-gateway 소유 라우터를 운영하는 방법을 설명한다. Traefik의 lifecycle class는 **HOME**이다. 표준 미들웨어 체인 적용과 검증 흐름을 중심으로 다룬다. |
| [0077-ip-address-management.md](0077-ip-address-management.md) | 이 가이드는 Compose 서비스의 Docker network 소속과 고정 주소 사용 기준을 설명한다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 가이드 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
