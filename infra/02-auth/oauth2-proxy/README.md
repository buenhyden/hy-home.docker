---
title: "OAuth2 Proxy"
version: "2.1.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2025-11-29"
---

# OAuth2 Proxy

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

독자는 아래 역할 본문에서 이 문서가 제공하는 정보와 판단을 확인합니다.

### 책임과 적용 범위

적용 대상과 유지 책임은 frontmatter와 역할 본문의 범위 선언이 소유합니다.

## 내용 계약

### 입력과 전제

실제 입력과 전제는 아래 역할 본문의 해당 항목을 따릅니다.

### 본문과 규칙

> 승인된 애플리케이션 native OIDC를 사용하지 않는 서비스를 위한 OIDC ForwardAuth 게이트웨이입니다.

#### Service

##### Purpose

###### Overview
<!-- core-payload-level:4 -->

OAuth2 Proxy는 적절한 내장 OIDC 지원이 없는 서비스에 게이트웨이 인증을 제공합니다.
OIDC에는 Keycloak을, 세션 상태에는 Valkey를 사용합니다.

OAuth2 Proxy는 모든 보호 대상 서브도메인의 필수 hop이 **아닙니다**.
Airflow와 Kafbat UI는 애플리케이션 native OIDC를 사용하며 OAuth2 Proxy
ForwardAuth로 보호되지 않습니다.

###### Audience
<!-- core-payload-level:4 -->

- Developers
- Operators

###### Scope
<!-- core-payload-level:4 -->

###### In Scope
<!-- core-payload-level:5 -->

- OAuth2 Proxy 설정
- Traefik ForwardAuth
- Valkey 세션
- secret 주입
- cookie/issuer/redirect 계약

###### Out of Scope
<!-- core-payload-level:5 -->

- Keycloak identity 관리
- Native OIDC 애플리케이션 RBAC
- TLS 인증서 발급

###### Structure
<!-- core-payload-level:4 -->

```text
oauth2-proxy/
├── config/
├── Dockerfile
├── dev.Dockerfile
├── docker-entrypoint.sh
├── docker-entrypoint.dev.sh
├── docker-compose.yml
└── README.md
```

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| ForwardAuth listener `0.0.0.0:${OAUTH2_PROXY_PORT:-4180}` | `oauth2-proxy` | Traefik ForwardAuth middleware(Flower, Prometheus 등 자체 OIDC가 없는 서비스 앞단) | Keycloak issuer `https://keycloak.${DEFAULT_URL}/realms/hy-home.realm`의 OIDC client `home-proxy-client`로 인증하고 세션은 공유 `mng-valkey`에 둔다 | Troubleshooting에서 issuer/redirect/cookie domain, Valkey 연결, ForwardAuth middleware route를 점검하고 OAuth2 Proxy 런북을 따른다 |
| Health endpoint `/ping` | `oauth2-proxy` | healthcheck와 운영자 readiness 확인 | ForwardAuth와 같은 `OAUTH2_PROXY_PORT` 포트에서 HTTP GET으로 응답한다 | 이 README는 실패 처리를 기록하지 않는다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

호스트로 게시하는 포트 선언이 없다. 연결 네트워크는 `edge_net`, `mng_data_net`, `oauth2_proxy_metrics_net`, `obs_net`이다. (출처: `infra/02-auth/oauth2-proxy/docker-compose.yml`의 `oauth2-proxy` 서비스)

###### Security Boundary
<!-- core-payload-level:4 -->

Compose가 참조하는 secret은 선택된 Valkey secret(기본 `mng_valkey_oauth2_proxy_password`), `oauth2_proxy_client_secret`, `oauth2_proxy_cookie_secret`이며 값은 저장소에 두지 않는다. 호스트로 게시하는 포트 선언은 없다. (출처: `infra/02-auth/oauth2-proxy/docker-compose.yml`의 `oauth2-proxy` 서비스)

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

| Category | Technology | Notes |
| --- | --- | --- |
| Proxy | OAuth2 Proxy | ForwardAuth |
| Session | Valkey | Redis 호환 |
| Protocol | OIDC | Keycloak |
| Gateway | Traefik | ForwardAuth 호출자 |

##### Selected Start

###### Usage
<!-- core-payload-level:4 -->

1. Auth Operations와 integration guide를 먼저 확인.
2. new service onboarding 시 ForwardAuth vs Native OIDC를 먼저 분류.
3. ForwardAuth 대상에만 OAuth2 Proxy middleware 적용.
4. cookie/client/session secret 변경 영향 확인.
5. `Authorization` header forwarding은 upstream JWT scheme과 충돌 여부 검증.
6. callback URL을 재사용하지 않는다.

###### SEC01 후보와 검증 경계
<!-- core-payload-level:5 -->

upstream 바이너리 태그와 공개 OCI index digest는 [Dockerfile](Dockerfile)과
[dev.Dockerfile](dev.Dockerfile)이 소유한다. Compose의 기본 빌드 경로와 명시적
운영 Dockerfile override는 같은 바이너리 digest를 사용한다. 기본 경로의
`oauth2proxy:oauth2proxy`·dev wrapper 및 override 경로의 `100:101`·운영 wrapper,
각 Valkey secret 경로와 기본 실행 인수는 유지한다.
[공식 릴리스](https://github.com/oauth2-proxy/oauth2-proxy/releases)의
경로 예외·클라이언트 IP 신뢰 경계 보안 변경에 대해 현재 Keycloak provider,
정확한 Traefik `trusted_proxy_ips`, 인증 생략 IP/경로 미설정을 소스에서 확인한다.

소스 계약 및 합성 wrapper 시험은 실제 OIDC 인증·쿠키·ForwardAuth 증거가 아니다.
이미지 build, native 설정 검증, Traefik을 통한 정상/비정상 경로 인증과 기존 쿠키
갱신 시험은 `NOT_RUN`이다. 운영 반영 전에 동일 이미지의 기능 시험과 기존 이미지로
되돌리는 인수 조건을 그 작업을 맡은 현재 Task에서 충족해야 한다.

###### Authentication Applicability
<!-- core-payload-level:5 -->

ForwardAuth 대상:

- Flower
- 자체 OIDC가 없는 서비스

Native OIDC 대상:

- Airflow
- Dozzle
- Gatus
- Grafana
- Kafbat UI
- OpenBao

Native OIDC app에는 `sso-auth@file`/`sso-errors@file`을 중복 적용하지 않는다.

###### Secrets
<!-- core-payload-level:5 -->

- `oauth2_proxy_cookie_secret`
- `oauth2_proxy_client_secret`
- Valkey 세션 secret: 기본 `mng_valkey_oauth2_proxy_password`(`oauth2proxy` 이름 계정), rollback `mng_valkey_password`(default 사용자). 두 entrypoint가 다른 조합을 거부한다.

#### Checks

##### Readiness

###### Testing
<!-- core-payload-level:4 -->

```bash
HYHOME_COMPOSE_PROFILES=auth bash scripts/validation/validate-docker-compose.sh
bash scripts/hardening/check-all-hardening.sh 02-auth
docker compose --profile auth exec oauth2-proxy sh -c 'wget -qO- "http://127.0.0.1:$OAUTH2_PROXY_PORT/ping"'
```

##### Failure Handling

###### Related Documents
<!-- core-payload-level:4 -->

- [Keycloak](../keycloak/README.md)
- [Gateway](../../01-gateway/README.md)
- OAuth2 Proxy 운영 문서: `docs/05.operations/01.guides/03.identity-and-access/0015-oauth2-proxy.md`, `docs/05.operations/02.policies/03.identity-and-access/0015-oauth2-proxy.md`, `docs/05.operations/03.runbooks/03.identity-and-access/0015-oauth2-proxy.md`
- 애플리케이션 인증 통합 가이드: `docs/05.operations/01.guides/03.identity-and-access/0079-application-auth-integration.md`
- [문서 인덱스](../../../docs/README.md)

런타임 고정 값은 Compose/Dockerfile 선언이 소유하며 [curated 버전 투영](../../tech-stack.versions.json)은 drift 검증을 제공합니다.

빌드 소스 권한: [Dockerfile](Dockerfile), [dev.Dockerfile](dev.Dockerfile).

###### Service Readiness
<!-- core-payload-level:4 -->

| Field | Evidence |
| --- | --- |
| Service | `oauth2-proxy` |
| Session | 공유 `mng-valkey`의 `oauth2proxy` 계정. ACL은 `__Secure-sso-cookie-*` 세션 ticket과 `.lock` key, DB 0만 허용 |
| Health | `/ping` |
| Listener | `0.0.0.0:${OAUTH2_PROXY_PORT:-4180}`; health, Traefik, ForwardAuth가 같은 포트를 사용 |
| OIDC client | `home-proxy-client` |
| Issuer | `https://keycloak.${DEFAULT_URL}/realms/hy-home.realm` |

###### Troubleshooting
<!-- core-payload-level:4 -->

- issuer/redirect/cookie domain
- Valkey connectivity
- ForwardAuth middleware route
- Native OIDC app에 중복 적용 여부
- upstream `Authorization` collision

## 적용과 확인

### 적용 방법

아래 역할 본문의 절차나 탐색 순서에 따라 사용합니다.

### 확인 기준

해당 문서에 선언된 확인 기준과 한계만 적용하며 실행·검증·인수를 구분합니다.

## 관계와 출처

### 관련 문서

현재 소유자와 의존 문서의 연결은 아래 역할 본문의 링크가 소유합니다.

### 외부 근거

외부 출처와 적용 한계는 아래 역할 본문에 선언된 범위이며 권한을 부여하지 않습니다.
