---
title: "인증과 접근 가이드"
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

# 인증과 접근 가이드

## Responsibility

### Purpose

인증과 접근의 정상 구성과 사용 전제를 이해하고 필요한 통제와 실행 절차로 연결한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0014-keycloak.md](0014-keycloak.md) | 이 문서는 `02-auth`의 Keycloak 운영 구성과 OIDC 발급자 계약을 설명한다. Keycloak의 lifecycle class는 **HOME**이다. DB/관리자 시크릿 주입, hostname/proxy header, health endp |
| [0015-oauth2-proxy.md](0015-oauth2-proxy.md) | 이 문서는 OAuth2 Proxy를 Traefik `ForwardAuth` 표준으로 운영하는 방법을 설명한다. |
| [0079-application-auth-integration.md](0079-application-auth-integration.md) | Keycloak, OAuth2 Proxy, Traefik, Kafbat UI, Airflow를 중복 인증 없이 연결하고 서비스별 authorization model을 유지하는 방법을 설명한다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 가이드 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
