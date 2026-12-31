---
title: "Traefik Dynamic Configuration"
version: "2.2.11"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
---

# Traefik Dynamic Configuration

Traefik은 이 디렉터리의 설정을 재시작 없이 hot-reload합니다.

- **middleware.yml**: `gateway-standard-chain`, `gateway-machine-chain`, `sso-auth`(ForwardAuth), `dashboard-auth`(BasicAuth) 같은 재사용 가능한 미들웨어를 정의합니다(라우터별 체인 소속 정본은 `POL-0013-R8`).
- **tls.yaml**: `tls.options.default`(`VersionTLS12` + PFS AEAD 암호군, `POL-0013-R34`), 기본 TLS store, 인증서 위치와 `openbao-tls` transport를 정의합니다.
- **hermes-otlp.yml**: 서버 B(native Windows)의 Hermes가 보내는 OTLP를 `hermes-otlp.<DEFAULT_URL>`에서 Alloy `hermes`
  수신기(4320)로 보냅니다. 출발지 `<HERMES_OTLP_SOURCE_IP>/32`와 Alloy Bearer가 경계입니다.
  Hermes dashboard와 `hermes.yml` route는 2026-12-04에 퇴역했습니다.
- **blog-receiver-otlp.yml**: 서버 B의 blog-data 수신기가 실행 뒤 한 번 보내는 OTLP metric(마지막 성공 시각과 결과)과 매일 vault 백업 뒤 보내는 metric(남긴 노트 수, 마지막 백업 시각과 결과)을 `blog-receiver-otlp.<DEFAULT_URL>`에서 Alloy `blog_receiver` 수신기(4323)로 보냅니다. `POST /v1/metrics` 하나만 받고, 같은 서버 B이므로 출발지는 기존 `<HERMES_OTLP_SOURCE_IP>/32`를 다시 쓰며, 분당 30회·본문 64 KiB입니다. Hermes와 다른 자체 Bearer(`blog_receiver_signal_token`)가 경계입니다. 이 파일을 지우면 되돌립니다.
- **wiki.yml**: 서버 B의 Hermes와 Obsidian 플러그인이 LLM Wiki를 읽고, hy-home.receiver 앱이 PDF와 링크를 보내고, 바꾸고, 지우는 경로입니다. `wiki.<DEFAULT_URL>`의 `/mcp`, `POST /v1/search`, `POST /v1/related`, `GET /v1/evidence/…`와 `POST`·`PUT`·`DELETE /v1/library/files`, `POST /v1/library/links`, `GET /v1/library`만 `wiki_ingress_net`의 `wiki-api`로 보냅니다. SSO가 없고 Wiki API가 Bearer를 확인합니다. `/mcp`에는 쓰는 도구도 있어 경로로는 막지 못하므로, Hermes의 호출자에는 `evidence:read`만 줍니다. 앱의 호출자에는 `document:add`만 줍니다. 바꾸기와 지우기는 소유자가 `document:remove`를 함께 준 뒤에 됩니다. PDF 본문은 버퍼 없이 넘기며 크기(20,000,000바이트)는 Wiki가 셉니다. Wiki가 켜지기 전에는 502입니다.
- **blog-export.yml**: `blog-export.<DEFAULT_URL>`에서 Windows B(`<BLOG_EXPORT_RECEIVER_IP>/32`)의 Export 조회·ACK, Drive 보고서 조회·ACK와 메일 후보 조회·triage만
  Blog-data Gateway로 보냅니다. 다른 경로는 404입니다.
  다섯 route 파일의 호스트와 출발지는 `{{ env "이름" }}`으로 Traefik 환경에서 읽습니다. 값은 `.env`의 `DEFAULT_URL`,
  `BLOG_EXPORT_RECEIVER_IP`, `HERMES_OTLP_SOURCE_IP`이고 Traefik Compose가 전달하므로, 값을 바꾸면 Traefik을 재생성합니다.
  변수가 비면 해당 router가 비활성화되어 요청을 받지 않습니다.
  `blog-export.yml`의 배치 절차는 RUN-0053, 생산자는 [Gateway 설정](../../../07-workflow/n8n/workloads/blog-gateway/README.md)이 소유합니다.

---

## Service

### Purpose

`infra/01-gateway/traefik/dynamic`는 Docker Compose 서비스, 설정, 운영 문서의 구현 위치다. 이 README는 하위 파일을 찾는 진입점이며 기존 본문과 실제 디렉터리 구조를 함께 기준으로 삼는다.

#### Audience

이 README의 주요 독자:

- Developers
- Operators
- Documentation Writers

#### Scope

##### In Scope

- Compose 서비스 정의와 관련 설정 설명
- 서비스별 README와 운영 문서 연결
- 검증 시 참고해야 할 구성 파일 인벤토리

##### Out of Scope

- secret 값 원문
- 사용자 승인 없는 runtime 동작 변경
- 다른 tier의 서비스 정책 중복 정의

#### Structure

```text
infra/01-gateway/traefik/dynamic/
├── blog-export.yml  # Blog-data Export·ACK·메일 후보 route
├── blog-receiver-otlp.yml  # 서버 B blog-data 수신기 실행 신호 route
├── hermes-otlp.yml  # 서버 B Hermes OTLP route
├── middleware.yml  # 구성 파일
├── README.md  # 이 파일
├── tls.yaml  # 구성 파일
└── wiki.yml  # 서버 B의 LLM Wiki 읽기와 자료 보내기 route
```

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `blog-receiver-otlp.<DEFAULT_URL>` (`blog-receiver-otlp.yml`) | 서버 B blog-data 수신기 | Alloy `blog_receiver` 수신기 | 출발지 `<HERMES_OTLP_SOURCE_IP>/32`의 `POST /v1/metrics`만, 분당 30회, 본문 64 KiB, 자체 Alloy Bearer 확인 | 다른 출발지는 403, Bearer가 없으면 401, 다른 경로·메서드는 404 |
| `hermes-otlp.<DEFAULT_URL>` (`hermes-otlp.yml`) | 서버 B Hermes | Alloy `hermes` 수신기 | 출발지 `<HERMES_OTLP_SOURCE_IP>/32`의 세 OTLP 경로 `POST`만, Alloy Bearer 확인 | 다른 출발지는 403, Bearer가 없으면 401 |
| `blog-export.<DEFAULT_URL>` (`blog-export.yml`) | Windows B(`<BLOG_EXPORT_RECEIVER_IP>/32`)의 Export·Drive 보고서 조회·ACK, 메일 후보 조회·triage | Blog-data Gateway | 허용 출발지의 해당 경로만 Blog-data Gateway로 보낸다. | 다른 경로는 404이며 변수가 비면 해당 router가 비활성화된다. |
| `wiki.<DEFAULT_URL>` (`wiki.yml`) | 서버 B의 Hermes, Obsidian 플러그인, hy-home.receiver 앱 | LLM Wiki `wiki-api` | 출발지 `<HERMES_OTLP_SOURCE_IP>/32`의 일곱 경로만. 읽기는 분당 120회, 자료 보내기는 분당 30회와 동시 4건. 본문은 64 KiB이고 PDF만 gateway 상한이 없다. Wiki API가 Bearer 확인 | 다른 출발지는 403, Bearer가 없으면 401, 다른 경로는 404, Wiki가 꺼져 있으면 502 |
| `sso-auth`·`dashboard-auth` 미들웨어 (`middleware.yml`) | 이 폴더의 `middleware.yml` | 보호 대상 라우터 | `sso-auth`는 ForwardAuth, `dashboard-auth`는 BasicAuth이며 보호 라우터는 `oauth2-proxy-svc` 서비스를 거친다. | 이 README는 실패 처리를 기록하지 않는다. |
| `/dynamic` 동적 설정 마운트 | 이 폴더의 동적 설정 파일 | Traefik 파일 공급자 | 상위 Compose가 이 폴더를 `/dynamic`에 읽기 전용으로 마운트하고 Traefik이 재시작 없이 hot-reload한다. | 파일 공급자가 로드 오류를 로그로 남기며 `traefik` 서비스 로그와 헬스체크로 확인한다. |

#### Inputs and Outputs

라우터 호스트는 `blog-export.`, `blog-receiver-otlp.`, `hermes-otlp.`, `otlp.`, `wiki.` 하위 도메인이며, 도메인 값은 `{{ env "DEFAULT_URL" }}`로 읽는다. 별도 포트는 열지 않는다.

#### Security Boundary

`tls.yaml`은 `/certs/cert.pem`과 `/certs/key.pem` 경로만 참조하며 인증서 본문은 이 폴더에 없다. 보호 대상 라우터는 `middleware.yml`의 미들웨어와 `oauth2-proxy-svc` 서비스를 거친다.

## Usage

### Prerequisites

파일 공급자용 동적 설정(`blog-export.yml`, `blog-receiver-otlp.yml`, `hermes-otlp.yml`, `middleware.yml`, `tls.yaml`, `wiki.yml`)만 두며 Compose와 Dockerfile은 없다. 상위 Compose가 이 폴더를 `/dynamic`에 읽기 전용으로 마운트한다.

### Selected Start

1. 상위 tier README와 해당 서비스의 `docker-compose*.yml` 또는 설정 파일을 먼저 확인한다.
2. 새 문서나 README를 만들 때는 `docs/99.templates/`의 대응 템플릿을 따른다.
3. 변경 후 상위 README와 관련 stage 문서의 링크를 함께 확인한다.
4. secret 값, token, 인증서 원문은 문서에 쓰지 않는다.

## Checks

### Readiness

없음: 이 폴더는 자체 테스트나 검증 스크립트를 두지 않는다. Traefik 파일 공급자가 로드 오류를 로그로 남기며, 로드 결과는 `traefik` 서비스 로그로 확인한다.

### Failure Handling

#### Related Documents

- [infra/README.md](../../../README.md)
- [Traefik 서비스 README](../README.md)
- 게이트웨이 운영 정책 (`docs/05.operations/02.policies/README.md`)
- [문서 인덱스](../../../../docs/README.md)

런타임 고정 값은 Compose/Dockerfile 선언이 소유하며 [curated 버전 투영](../../../tech-stack.versions.json)으로 drift를 검증합니다.

#### Observability and Recovery

없음: 이 폴더는 자체 헬스체크를 선언하지 않는다. 라우터와 서비스 로드 상태는 상위 `traefik` 서비스의 헬스체크와 로그가 소유한다.
