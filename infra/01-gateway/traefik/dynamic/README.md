---
title: "Traefik Dynamic Configuration"
version: "2.2.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
---

# Traefik Dynamic Configuration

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

Traefik은 이 디렉터리의 설정을 재시작 없이 hot-reload합니다.

- **middleware.yml**: `sso-auth`(ForwardAuth), `dashboard-auth`(BasicAuth) 같은 재사용 가능한 미들웨어를 정의합니다.
- **tls.yaml**: 기본 TLS store와 인증서 위치를 정의합니다.
- **hermes-otlp.yml**: 서버 B(native Windows)의 Hermes가 보내는 OTLP를 `hermes-otlp.<DEFAULT_URL>`에서 Alloy `hermes`
  수신기(4320)로 보냅니다. OpenClaw와 출발지가 같아 host를 따로 두며, 출발지 `<HERMES_OTLP_SOURCE_IP>/32`와 Alloy Bearer가 경계입니다.
  Hermes dashboard와 `hermes.yml` route는 2026-12-04에 퇴역했습니다.
- **blog-receiver-otlp.yml**: 서버 B의 blog-data 수신기가 실행 뒤 한 번 보내는 OTLP metric(마지막 성공 시각과 결과 두 gauge)을 `blog-receiver-otlp.<DEFAULT_URL>`에서 Alloy `blog_receiver` 수신기(4323)로 보냅니다. `POST /v1/metrics` 하나만 받고, 같은 서버 B이므로 출발지는 기존 `<HERMES_OTLP_SOURCE_IP>/32`를 다시 쓰며, 분당 30회·본문 64 KiB입니다. Hermes와 다른 자체 Bearer(`blog_receiver_signal_token`)가 경계입니다. 이 파일을 지우면 되돌립니다.
- **openclaw-otlp.yml**: 서버 B OpenClaw의 OTLP를 `otlp.<DEFAULT_URL>`에서 Alloy `openclaw` 수신기로 보냅니다.
- **hermes-webhook.yml**: 서버 B Hermes의 `POST /webhook/hermes-blog-ingestion` 하나를 별도 router로 n8n에
  보냅니다. n8n의 나머지 경로는 2026-11-09부터 SSO 없이 `gateway-standard-chain@file`과 n8n 자체 로그인을 쓰며, n8n router는 `/metrics`와 Hermes 경로 접두를 대소문자 구분 없이 제외하며(`PathRegexp` `(?i)`), 이 router는 정확한 경로만 받으므로 대소문자가 다른 Hermes 요청은 어느 router에도 맞지 않아 404입니다. 출발지 `<HERMES_WEBHOOK_SOURCE_IP>/32`(서버 B), 본문 1 MiB, 분당 6회. 인증은 n8n 헤더 인증입니다.
- **blog-export.yml**: `blog-export.<DEFAULT_URL>`에서 Windows B(`<BLOG_EXPORT_RECEIVER_IP>/32`)의 Export 조회·ACK와 메일 후보 조회·triage,
  서버 A 호스트(`<HOST_LAN_BIND_IP>/32`)의 Attestation 등록·연기·대기열 조회만 Blog-data Gateway로 보냅니다. 다른 경로는 404입니다.
  다섯 route 파일의 호스트와 출발지는 `{{ env "이름" }}`으로 Traefik 환경에서 읽습니다. 값은 `.env`의 `DEFAULT_URL`,
  `HOST_LAN_BIND_IP`, `BLOG_EXPORT_RECEIVER_IP`, `OPENCLAW_OTLP_SOURCE_IP`, `HERMES_OTLP_SOURCE_IP`, `HERMES_WEBHOOK_SOURCE_IP`이고 Traefik Compose가 전달하므로, 값을 바꾸면 Traefik을 재생성합니다.
  변수가 비면 해당 router가 비활성화되어 요청을 받지 않습니다.
  `hermes-webhook.yml`과 `blog-export.yml`의 출처와 승인 기록은 [수집 전송 소스](../../../07-workflow/n8n/workloads/hermes-blog-ingestion/README.md)와 RUN-0053입니다.

---

#### Service

##### Purpose

###### Overview
<!-- core-payload-level:4 -->

`infra/01-gateway/traefik/dynamic`는 Docker Compose 서비스, 설정, 운영 문서의 구현 위치다. 이 README는 하위 파일을 찾는 진입점이며 기존 본문과 실제 디렉터리 구조를 함께 기준으로 삼는다.

###### Audience
<!-- core-payload-level:4 -->

이 README의 주요 독자:

- Developers
- Operators
- Documentation Writers

###### Scope
<!-- core-payload-level:4 -->

###### In Scope
<!-- core-payload-level:5 -->

- Compose 서비스 정의와 관련 설정 설명
- 서비스별 README와 운영 문서 연결
- 검증 시 참고해야 할 구성 파일 인벤토리

###### Out of Scope
<!-- core-payload-level:5 -->

- secret 값 원문
- 사용자 승인 없는 runtime 동작 변경
- 다른 tier의 서비스 정책 중복 정의

###### Structure
<!-- core-payload-level:4 -->

```text
infra/01-gateway/traefik/dynamic/
├── blog-export.yml  # Blog-data Export·ACK·메일 후보·Attestation route
├── blog-receiver-otlp.yml  # 서버 B blog-data 수신기 실행 신호 route
├── hermes-otlp.yml  # 서버 B Hermes OTLP route
├── hermes-webhook.yml  # Hermes 수집 Webhook route
├── middleware.yml  # 구성 파일
├── openclaw-otlp.yml  # 서버 B OpenClaw OTLP route
├── README.md  # 이 파일
└── tls.yaml  # 구성 파일
```

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `blog-receiver-otlp.<DEFAULT_URL>` (`blog-receiver-otlp.yml`) | 서버 B blog-data 수신기 | Alloy `blog_receiver` 수신기 | 출발지 `<HERMES_OTLP_SOURCE_IP>/32`의 `POST /v1/metrics`만, 분당 30회, 본문 64 KiB, 자체 Alloy Bearer 확인 | 다른 출발지는 403, Bearer가 없으면 401, 다른 경로·메서드는 404 |
| `hermes-otlp.<DEFAULT_URL>` (`hermes-otlp.yml`) | 서버 B Hermes | Alloy `hermes` 수신기 | 출발지 `<HERMES_OTLP_SOURCE_IP>/32`의 세 OTLP 경로 `POST`만, Alloy Bearer 확인 | 다른 출발지는 403, Bearer가 없으면 401 |
| `POST /webhook/hermes-blog-ingestion` (`hermes-webhook.yml`) | 서버 B Hermes | n8n | 출발지 `<HERMES_WEBHOOK_SOURCE_IP>/32`, 본문 1 MiB, 분당 6회, n8n 헤더 인증의 정확한 경로만 받는다. | 대소문자가 다른 Hermes 요청은 어느 router에도 맞지 않아 404이며 변수가 비면 router가 비활성화된다. |
| `blog-export.<DEFAULT_URL>` (`blog-export.yml`) | Windows B(`<BLOG_EXPORT_RECEIVER_IP>/32`)의 Export 조회·ACK·메일 후보 조회·triage와 서버 A 호스트의 Attestation 등록·연기·대기열 조회 | Blog-data Gateway | 허용 출발지의 해당 경로만 Blog-data Gateway로 보낸다. | 다른 경로는 404이며 변수가 비면 해당 router가 비활성화된다. |
| `sso-auth`·`dashboard-auth` 미들웨어 (`middleware.yml`) | 이 폴더의 `middleware.yml` | 보호 대상 라우터 | `sso-auth`는 ForwardAuth, `dashboard-auth`는 BasicAuth이며 보호 라우터는 `oauth2-proxy-svc` 서비스를 거친다. | 이 README는 실패 처리를 기록하지 않는다. |
| `/dynamic` 동적 설정 마운트 | 이 폴더의 동적 설정 파일 | Traefik 파일 공급자 | 상위 Compose가 이 폴더를 `/dynamic`에 읽기 전용으로 마운트하고 Traefik이 재시작 없이 hot-reload한다. | 파일 공급자가 로드 오류를 로그로 남기며 `traefik` 서비스 로그와 헬스체크로 확인한다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

라우터 호스트는 `blog-export.`, `blog-receiver-otlp.`, `hermes-otlp.`, `n8n.`, `otlp.` 하위 도메인이며, 도메인 값은 `{{ env "DEFAULT_URL" }}`로 읽는다. 별도 포트는 열지 않는다.

###### Security Boundary
<!-- core-payload-level:4 -->

`tls.yaml`은 `/certs/cert.pem`과 `/certs/key.pem` 경로만 참조하며 인증서 본문은 이 폴더에 없다. 보호 대상 라우터는 `middleware.yml`의 미들웨어와 `oauth2-proxy-svc` 서비스를 거친다.

#### Usage

##### Prerequisites

파일 공급자용 동적 설정(`blog-export.yml`, `blog-receiver-otlp.yml`, `hermes-otlp.yml`, `hermes-webhook.yml`, `middleware.yml`, `openclaw-otlp.yml`, `tls.yaml`)만 두며 Compose와 Dockerfile은 없다. 상위 Compose가 이 폴더를 `/dynamic`에 읽기 전용으로 마운트한다.

##### Selected Start

###### Usage
<!-- core-payload-level:4 -->

1. 상위 tier README와 해당 서비스의 `docker-compose*.yml` 또는 설정 파일을 먼저 확인한다.
2. 새 문서나 README를 만들 때는 `docs/99.templates/`의 대응 템플릿을 따른다.
3. 변경 후 상위 README와 관련 stage 문서의 링크를 함께 확인한다.
4. secret 값, token, 인증서 원문은 문서에 쓰지 않는다.

#### Checks

##### Readiness

없음: 이 폴더는 자체 테스트나 검증 스크립트를 두지 않는다. Traefik 파일 공급자가 로드 오류를 로그로 남기며, 로드 결과는 `traefik` 서비스 로그로 확인한다.

##### Failure Handling

###### Related Documents
<!-- core-payload-level:4 -->

- [infra/README.md](../../../README.md)
- [Traefik 서비스 README](../README.md)
- 게이트웨이 운영 정책 (`docs/05.operations/02.policies/README.md`)
- [문서 인덱스](../../../../docs/README.md)

런타임 고정 값은 Compose/Dockerfile 선언이 소유하며 [curated 버전 투영](../../../tech-stack.versions.json)으로 drift를 검증합니다.

###### Observability and Recovery
<!-- core-payload-level:4 -->

없음: 이 폴더는 자체 헬스체크를 선언하지 않는다. 라우터와 서비스 로드 상태는 상위 `traefik` 서비스의 헬스체크와 로그가 소유한다.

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
