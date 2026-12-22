---
title: "Gatus Implementation"
version: "1.2.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
---

# Gatus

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

#### Service

##### Purpose

###### Overview
<!-- core-payload-level:4 -->

설정된 엔드포인트 가용성을 모니터링하고 SQLite 이력을 `gatus-data`의
`/data/gatus.db`에 저장합니다. Compose는 호스트에 직접 게시하지 않고 네이티브
Keycloak OIDC 설정을 선택합니다. 네이티브 로그인 승인이 기록된 이후, 라우터는
표준 게이트웨이 체인만 유지하며 OAuth2 Proxy ForwardAuth는 제거되었습니다.
모니터가 정상이라고 해서 모니터링 대상 애플리케이션이 모두 정상 동작함을
증명하지는 않습니다.

###### Audience
<!-- core-payload-level:4 -->

서비스 설정을 검토하는 운영자와 개발자.

###### Scope
<!-- core-payload-level:4 -->

Lifecycle: **HOME**. 운영 통제와 복구는 [documentation index](../../../docs/README.md)를 거쳐 `docs/05.operations/01.guides/07.observability/0087-gatus.md`, `docs/05.operations/02.policies/07.observability/0087-gatus.md`, `docs/05.operations/03.runbooks/07.observability/0087-gatus.md`(ID: `GDE-0087`, `POL-0087`, `RUN-0087`)가 담당합니다.

###### Structure
<!-- core-payload-level:4 -->

[Compose](../docker-compose.yml)가 서비스, 마운트, 네트워크 권한, 엔트리포인트를 소유합니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `/`, `/endpoints/*`, `/suites/*`, 정적 자산 | `gatus` | 이 README는 소비자를 기록하지 않는다. | Public bootstrap 경계로 네이티브 세션 전에 SPA와 로그인 화면을 로드한다. | 이 README는 실패 처리를 기록하지 않는다. |
| `/oidc/login`, `/authorization-code/callback` | `gatus` | Keycloak OIDC(기밀 클라이언트 `home-gatus`) | authorization-code 플로우이며 정확한 콜백은 `https://status.<domain>/authorization-code/callback`이다. | 시크릿·subject·도메인·CA 입력값이 없으면 엔트리포인트가 fail-closed로 동작한다. |
| `/api/v1/config` | `gatus` | 이 README는 소비자를 기록하지 않는다. | Public minimal bootstrap으로 `oidc`·`authenticated` 플래그와 UI 공지를 반환한다. | 이 README는 실패 처리를 기록하지 않는다. |
| `/health` | `gatus` | 컨테이너 헬스체크 | Public minimal probe이며 응답에는 헬스 상태만 포함된다. | 헬스체크 `wget -qO- http://127.0.0.1:${GATUS_PORT}/health` 실패 시 `exit 1`(interval 30s). |
| `/metrics` | `gatus` | Prometheus | Internal network only이며 Traefik 라우터는 이 경로를 제외한다. | 이 README는 실패 처리를 기록하지 않는다. |
| 모니터링 데이터 라우트(상태, 배지, 가동 시간, 응답 시간 이력) | `gatus` | 이 README는 소비자를 기록하지 않는다. | Native OIDC session 경계로 동일한 세션 미들웨어를 사용한다. | 이 README는 실패 처리를 기록하지 않는다. |
| `POST /api/v1/endpoints/:key/external` | `gatus` | 머신 수집 | Per-endpoint bearer token 경계를 독립적으로 유지한다. | 이 README는 실패 처리를 기록하지 않는다. |
| 내부 상태 probe 대상 | Keycloak(`${KEYCLOAK_MANAGEMENT_PORT:-9000}`), OAuth2 Proxy(`${OAUTH2_PROXY_PORT:-4180}`), 관리 PostgreSQL·Valkey | `gatus` | DNS·전송·프로세스 준비 증거이며 로그인이나 데이터 기능 완료를 대신하지 않는다. | 이 README는 실패 처리를 기록하지 않는다. |

###### Configuration
<!-- core-payload-level:4 -->

프로필: `availability / obs / dev`. 루트 Compose가 이 정의를 include하지만 include 자체만으로는 서비스가 시작되지 않습니다. 네트워크는 `edge_net`, `mng_data_net`, `obs_net`, `keycloak_management_net`입니다. 비공개 값을 출력하지 않고 [공개 환경 변수 키](../../../.env.example)와 [시크릿 참조](../../../secrets/README.md)를 검토합니다.

내부 상태 대상은 Provider의 실제 listener를 따릅니다. Keycloak readiness는
`${KEYCLOAK_MANAGEMENT_PORT:-9000}`, OAuth2 Proxy ping은
`${OAUTH2_PROXY_PORT:-4180}`, 관리 PostgreSQL·Valkey는 각각
`${POSTGRES_PORT:-5432}`·`${VALKEY_PORT:-6379}`를 사용합니다. Kafka 브로커는
`${KAFKA_INTERNAL_PORT:-19092}` TCP 연결, n8n은 `${N8N_PORT:-5678}`의
`/healthz/readiness`, Airflow API 서버는 `${AIRFLOW_PORT:-8080}`의
`/api/v2/monitor/health`(메타DB·스케줄러 healthy)를 봅니다. dev-pg는
`dev_data_net`에만 있어 Gatus 대상이 아닙니다. 이 제한된 probe는
DNS·전송·프로세스 준비 증거이며 로그인이나 데이터 기능 완료를 대신하지 않습니다.

기밀 클라이언트 ID는 `home-gatus`이며 정확한 콜백은
`https://status.<domain>/authorization-code/callback`입니다. 클라이언트
시크릿은 엔트리포인트가 Docker Secret에서 읽습니다. Gatus는
`allowed-subjects`를 ID 토큰의 불변 `sub` 클레임과 비교하므로,
`GATUS_OIDC_ALLOWED_SUBJECT`에는 정확한 Keycloak subject 값이 들어 있어야
합니다. 시크릿, subject, 도메인, CA 입력값이 없으면 엔트리포인트는 fail-closed
방식으로 동작합니다.

이미지는 [Dockerfile](Dockerfile)에서 선택한 불변 업스트림 소스를 빌드하고,
아카이브 체크섬을 검증한 뒤 [로컬 OIDC 하드닝 패치](patches/oidc-hardening.patch)를
퍼지(fuzz) 없이 적용합니다. 이 패치는 S256 PKCE, secure 및 HTTP-only 쿠키,
1회용 state/nonce/PKCE 쿠키 정리, 인증된 상태 데이터 라우트, 소스 수준
회귀 테스트를 추가합니다. 이 로컬 패치는 고정된 업스트림 구현이 해당
통제를 갖추지 않았기 때문에 필요하며 업스트림 소스를 변경할 때는
다시 검토해야 합니다.

외부 라우트 경계는 다음과 같습니다.

| Route | Boundary | Reason |
| --- | --- | --- |
| `/`, `/endpoints/*`, `/suites/*`, 정적 자산 | Public bootstrap | 네이티브 세션이 존재하기 전에 SPA와 로그인 화면이 먼저 로드되어야 합니다. |
| `/oidc/login`, `/authorization-code/callback` | OIDC protocol | authorization-code 플로우를 시작하고 완료합니다. |
| `/api/v1/config` | Public minimal bootstrap | `oidc`와 `authenticated` 플래그, UI 공지를 반환합니다. 공지는 OIDC 인증에 성공하기 전까지는 비어 있습니다. |
| `/health` | Public minimal probe | 컨테이너 헬스체크에 필요하며 응답에는 헬스 상태만 포함됩니다. |
| `/metrics` | Internal network only | Prometheus가 컨테이너를 직접 스크레이프합니다. Traefik 라우터는 이 경로를 제외하므로 공개 호스트명으로는 일치하는 Gatus 라우트가 없습니다. |
| 엔드포인트/suite 상태, 헬스 배지, 가동 시간, 응답 시간 배지/차트/이력 | Native OIDC session | 이 모니터링 데이터 라우트들은 동일한 세션 미들웨어를 사용합니다. |
| `POST /api/v1/endpoints/:key/external` | Per-endpoint bearer token | 머신 수집은 독립된 토큰 경계를 유지합니다. |

2026-10-26에는 SEC01 장부의 후보에 해당하는 정확한 commit과 아카이브 SHA256으로 소스만
준비했습니다. 기존 OIDC 패치 일곱 파일은 fuzz 없이 적용되는 것을 확인했고,
현재 Go builder는 후보 upstream의 최소 SDK 요구사항을 충족합니다. builder/runtime의 기존
Alpine 선택과 Go 버전은 유지했으므로 compiler·base 이미지 보안 검증을 완료한
것으로 해석하지 않습니다. 장부에 기록한 SQLite와 crypto 의존성 변화에 대한
실제 Go/module 시험, 이미지 빌드, OIDC 실행 및 `/data/gatus.db` 복원은
`NOT_RUN`입니다. 기존 custom image tag가 같아도 새 이미지가 빌드되거나
수용된 증거는 아니며, 상태가 바뀐 뒤 tag만 되돌려 복구할 수 있다고 가정하지 않습니다.

2026-11-27에는 Dockerfile이 고정한 다음 업스트림 릴리스로 올렸습니다(commit과 아카이브
SHA256은 [Dockerfile](Dockerfile)에 있습니다). upstream이 `security/oidc.go`에 로그를 더해
기존 패치 다섯 hunk 중 셋이 맞지 않았으므로, 이전 릴리스 위 패치 결과를 새 릴리스에
3-way 병합해 하드닝(PKCE, secure·HTTP-only 쿠키, 상수 시간 state/nonce 비교, 정확한
subject 일치, 콜백 쿠키 정리, 보호 라우트)을 모두 유지하고 upstream 로그를 받아들였습니다.
IdP가 보낸 `error`·`error_description`은 로그 줄 주입을 막으려고 `%q`로 기록합니다. 독립
보안 검토는 APPROVE였고, 이미지 빌드에서 fuzz 없는 적용과 `go test ./api ./security`가
통과했습니다. Compose 태그의 버전은 Dockerfile의 `GATUS_VERSION`을 따릅니다
([`local_image_tags`](../../../scripts/lib/supply_chain/local_image_tags.py)).

###### Security Boundary
<!-- core-payload-level:4 -->

Compose가 참조하는 secret은 `gatus_oidc_client_secret`이며 값은 저장소에 두지 않는다. 호스트로 게시하는 포트 선언은 없다. (출처: `infra/06-observability/docker-compose.yml`의 `gatus` 서비스)

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

업스트림 빌드 고정 값은 [Dockerfile](Dockerfile)에, 런타임 설정은 [Compose](../docker-compose.yml)에 속합니다. [버전 레지스트리](../../../infra/tech-stack.versions.json)는 정제된 프로젝션이며 배포 매니페스트가 아닙니다.

##### Selected Start

###### Usage
<!-- core-payload-level:4 -->

변경 작업 중에는 데이터와 자격 증명을 보존합니다. 배포 전에 정확한 런타임
대상을 검토합니다. 운영 절차는 기존 운영 주제(operations subject) 안에
유지합니다.

###### Convergence contract
<!-- core-payload-level:5 -->

- Classification: **HOME**. Exact profiles: `obs`, `availability`, `dev`.
- Source authority: `infra/06-observability/docker-compose.yml`과 이 패키지의 추적 설정/빌드 입력. 이미지 선언이 권위이며 `infra/tech-stack.versions.json`은 파생 값입니다.
- Root preflight: `docker compose --profile obs config --quiet`. Root targeted start: `docker compose --profile obs up -d gatus`.
- 안정적인 진입점은 [docs/README.md](../../../docs/README.md)입니다. 정확한 Stage 05 경로: `docs/05.operations/01.guides/07.observability/0087-gatus.md`; ID: `GDE-0087`, `POL-0087`, `RUN-0087`.
- 해당 런북의 계획된 격리 복구 절차를 따릅니다. 날짜가 명시된 근거가 없는 한 아직 실행되지 않은 것으로 간주하며 이 README에서 운영 중인 상태를 변경하지 않습니다.

#### Checks

##### Readiness

###### Validation
<!-- core-payload-level:4 -->

저장소 루트에서 문서화된 프로필을 선택하고
`scripts/validation/validate-docker-compose.sh`를 실행합니다. 이미지 빌드는
패치된 업스트림 보안 테스트를 실행합니다. 런타임 확인은 소유 Runbook을
사용합니다. 설정 검증만으로는 네이티브 로그인, 로그아웃, 거부, 세션 만료,
모니터링 이력 복구를 증명하지 못합니다.

##### Failure Handling

###### Related Documents
<!-- core-payload-level:4 -->

- [Infrastructure index](../../../infra/README.md)
- [Documentation index](../../../docs/README.md)

###### Observability and Recovery
<!-- core-payload-level:4 -->

헬스체크: `gatus` 서비스는 `wget -qO- http://127.0.0.1:${GATUS_PORT}/health >/dev/null 2>&1 || exit 1` (interval 30s).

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
