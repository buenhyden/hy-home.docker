---
title: "게이트웨이와 네트워크 런북"
version: "1.1.2"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
---

# 게이트웨이와 네트워크 런북

## Responsibility

### Purpose

게이트웨이와 네트워크의 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0013-traefik.md](0013-traefik.md) | 이 런북은 Traefik 미들웨어 회귀, dashboard 접근 장애, 라우팅 이상 상황에서 복구 절차를 정의한다. |
| [0077-ip-address-management.md](0077-ip-address-management.md) | Compose 서비스의 network membership과 고정 주소를 변경하거나 DNS/IP 충돌을 진단하는 절차다. |
| [0111-service-interface-network.md](0111-service-interface-network.md) | 서버 B용 LAN DNS(`hy.home.arpa`)와 LAN `restricted-direct` 포트 guard를 서버 A에 설치·확인·롤백하는 절차다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 런북 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
