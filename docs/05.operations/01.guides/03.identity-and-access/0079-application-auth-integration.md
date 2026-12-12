---
title: "Application Authentication Integration Guide"
version: "1.10.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "GDE-0079"
parent_ids:
- "POL-0079"
created: "2026-09-18"
next_review_at: "2027-05-13"
---

# Application Authentication Integration Guide

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the guide payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose

##### Audience

인프라/DevOps 엔지니어, 운영자, 플랫폼 개발자, AI Agent가 Keycloak, OAuth2 Proxy, Traefik, Kafbat UI, Airflow를 중복 인증 없이 연결하고 서비스별 authorization model을 유지할 때 읽는다.

##### Outcome

Keycloak, OAuth2 Proxy, Traefik, Kafbat UI, Airflow를 중복 인증 없이 연결하고
서비스별 authorization model을 유지하는 방법을 설명한다.

대상 독자는 인프라/DevOps 엔지니어, 운영자, 플랫폼 개발자, AI Agent다.

- ForwardAuth와 Native OIDC의 책임 경계를 명확히 한다.
- Keycloak application client 설정을 일관되게 유지한다.
- Kafbat/Airflow RBAC와 OpenBao policy를 gateway auth와 충돌시키지 않는다.

###### Boundaries
<!-- core-payload-level:4 -->

- Parent: [POL-0079](../../02.policies/03.identity-and-access/0079-application-auth-integration.md)

- 런타임 버전은 Compose/Dockerfile 선언이 소유하며, [파생 Compose 이미지 목록](../../../../infra/tech-stack.versions.json)은 drift 검증에 사용한다.

- [Keycloak Guide](0014-keycloak.md)
- [OAuth2 Proxy Guide](0015-oauth2-proxy.md)
- [Kafka/Kafbat Guide](../06.messaging-and-cdc/0036-kafka.md)
- [Airflow Guide](../08.workflows-and-automation/0050-airflow.md)
- [OpenBao Guide](../04.security-and-secrets/0085-openbao.md)
- 공식 참고 문서 확인일: 2026-09-19. runtime version 고정값은 구현 source가 소유한다.

#### Prerequisites

##### Environment

이 가이드는 시스템 가이드이자 how-to·통합 참조다. 아래 절에서 인증 패턴, Keycloak client, 서비스별 연동과 검증 방법을 다룬다.

###### 용어와 책임
<!-- core-payload-level:4 -->

| 용어 | 의미 | 이 저장소에서의 역할 |
| --- | --- | --- |
| OAuth 2.0 | 클라이언트가 API 접근 권한을 위임받는 체계 | Access Token의 대상·범위와 수명 관리 |
| OIDC | OAuth 2.0 위에서 사용자 인증 정보를 전달하는 프로토콜 | `openid` 요청과 ID Token으로 로그인 결과 확인 |
| Keycloak | OIDC Provider이자 사용자·클라이언트 관리 서버 | `hy-home.realm`의 사용자, 그룹, 세션, 토큰 발급 |
| OAuth2 Proxy | OIDC 클라이언트인 인증 프록시 | Keycloak 로그인 후 자체 세션으로 ForwardAuth 응답 |
| Traefik | 요청 라우터와 TLS 진입점 | 서비스에 적용된 middleware에 따라 인증 검사 호출 |
| 애플리케이션 | OIDC 클라이언트 또는 보호 대상 | 자체 정책으로 데이터·기능 접근 권한 판단 |

OIDC는 제품명이 아니다. Keycloak은 OIDC를 구현하는 서버이고, OAuth2 Proxy와
OpenBao는 이 서버를 이용하는 서로 다른 클라이언트다. 로그인 성공이 모든 서비스의
관리자 권한을 뜻하지 않는다. 프로토콜 정의는
[OIDC Core](https://openid.net/specs/openid-connect-core-1_0.html),
Keycloak의 endpoint 역할은 [공식 OIDC 안내](https://www.keycloak.org/securing-apps/oidc-layers)를 따른다.

##### Authority

SSO route는 Keycloak `/admins` 구성원만 통과한다. OAuth2 Proxy client ID는 `OAUTH2_PROXY_CLIENT_ID`, Airflow JWT는 `AIRFLOW__API_AUTH__JWT_SECRET` secret을 쓴다. client secret은 Docker Secret 또는 승인된 secret store로만 전달한다. owner 행 검증에는 로그인된 브라우저나 Keycloak 관리자 접근이 필요하다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | `Authorization Code와 검증 경계`: 클라이언트가 discovery의 issuer·authorization endpoint·token endpoint·JWKS를 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 2 | `Authorization Code와 검증 경계`: 브라우저는 등록된 client와 callback으로 인증을 시작한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 3 | `Authorization Code와 검증 경계`: callback의 `state`를 시작한 브라우저 세션과 대조하고 code를 서버에서 교환한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 4 | `Authorization Code와 검증 경계`: 클라이언트는 서명·issuer·대상 audience·만료와 요청한 nonce를 검증한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 5 | `Authorization Code와 검증 경계`: 그룹·역할 claim을 앱 정책으로 변환한 뒤 앱 세션을 발급한다. | 문서에 기록 없음 | 문서에 기록 없음 |

###### Actions
<!-- core-payload-level:4 -->

정상 사용 절차는 아래 항목에 정리한다.

###### Authentication Pattern
<!-- core-payload-level:4 -->

인증 방식은 gateway ForwardAuth와 application-native OIDC 두 가지로 나뉘며 아래에 각각 정리한다.

###### Gateway ForwardAuth
<!-- core-payload-level:5 -->

```mermaid
sequenceDiagram
    participant B as Browser
    participant T as Traefik
    participant P as OAuth2 Proxy
    participant K as Keycloak
    participant A as Protected app
    B->>T: HTTPS app request + proxy cookie if present
    T->>P: / (static upstream)
    alt Valid proxy session
        P-->>T: 200 + configured identity headers
        T->>A: Original request + selected headers
        A-->>B: App response through Traefik
    else Machine client without a session (Accept: application/json)
        P-->>T: 401 JSON
        T-->>B: 401, never a login page
    else Browser without a session
        P-->>T: 302 to Keycloak (PKCE S256, state)
        T-->>B: 302
        B->>K: Login or existing SSO session
        K-->>B: Redirect with one-use authorization code
        B->>P: /oauth2/callback
        P->>K: Server-side code exchange
        P-->>B: Proxy session cookie + return redirect
    end
```

실제 앱 요청은 Traefik이 전달한다. `static://200`인 OAuth2 Proxy가 모든 앱의
본문을 대신 프록시하는 구성이 아니다. `sso-auth`는 OAuth2 Proxy의 root(`/`)를
ForwardAuth로 호출한다. session이 없으면 브라우저는 Keycloak으로 가는 302를,
`Accept: application/json` 요청은 401 JSON을 받는다. 로그인 HTML의 HTTP 200은
machine API 성공이 아니므로 machine client에는 로그인 화면을 주지 않는다.
`sso-errors`는 403만 sign-in 응답으로 바꾸고 401은 그대로 둔다. 이 동작은
`HYHOME_SSO_REHEARSAL=1`인 `SsoRehearsalTests`가 같은 이미지와 추적 설정으로
확인한다(브라우저 302, JSON 401, 그룹 구성원 200, 비구성원 거부, 로그아웃). 설정 근거는
[Traefik middleware](../../../../infra/01-gateway/traefik/dynamic/middleware.yml)이며,
2xx일 때 원래 요청을 진행하는 동작은 [공식 ForwardAuth 문서](https://doc.traefik.io/traefik/reference/routing-configuration/http/middlewares/forwardauth/)에서 확인했다.

###### Application-native OIDC
<!-- core-payload-level:5 -->

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as App through Traefik
    participant K as Keycloak
    B->>A: Login
    A-->>B: Authorization redirect
    B->>K: Login or existing SSO session
    K-->>B: Code to registered app callback
    B->>A: Callback with code and state
    A->>K: Code exchange and token validation
    A-->>B: App session or app-specific token
    B->>A: Resource request
    A->>A: Apply local roles or policies
```

Airflow, Dozzle, Grafana, Kafbat UI, OpenBao, Gatus가 이 경로를 사용한다. Superset(SPEC-0262)과 Open WebUI(ADR-0062
개정 2026-11-10)도 native OIDC지만 독립 LAB이라 gateway router가 없다. 이 router들은
`gateway-standard-chain@file`을 사용하며 `sso-auth@file`을 적용하지 않는다.
Keycloak에 이미 로그인했다면 비밀번호 입력이 생략될 수 있지만, 애플리케이션별
callback 처리와 세션·권한 생성은 여전히 필요하다. OpenBao의 OIDC 로그인은
게이트웨이 쿠키나 AppRole 토큰으로 대체되지 않는다.

###### 현재 route별 인증 경로
<!-- core-payload-level:4 -->

Keycloak(`hy-home.realm`)이 유일한 identity source이고 프로토콜은 OIDC다. 경로는 서비스마다
선택하며, 모든 서비스에 같은 ForwardAuth를 부과하지 않는다. 아래 분류는 현재 Compose
router label 기준이다.

| 경로 | 현재 router(Compose label) | 인증·권한 소유 |
| --- | --- | --- |
| Gateway ForwardAuth(`gateway-standard-chain@file,sso-errors@file,sso-auth@file`) | `alertmanager`, `alloy`, `cadvisor`, `flower`, `loki`, `mailpit-ui`, `mlflow`, `prometheus`, `pushgateway`, `pyroscope`, `qdrant`, `redisinsight`, `redisinsight-static`, `searxng`, `tempo` | OAuth2 Proxy session과 `/admins` 허용 조건; 일부 route는 allowlist를 더한다 |
| HOME native OIDC(`gateway-standard-chain@file`만) | `airflow`(`KeycloakAuthManager`), `kafka-ui`, `grafana`, `gatus`, `openbao`, `dozzle`(`dozzle-admin-ip@docker` 추가) | 각 앱의 client·role mapping·RBAC |
| Application login | `n8n`(`gateway-standard-chain@file`만) | n8n 자체 login |
| 독립 LAB native OIDC | Open WebUI 등 LAB 서비스(gateway router 없음) | LAB 앱 자체 |

Keycloak의 realm·user·session 상태는 `mng-pg`, OAuth2 Proxy session은 공유 `mng-valkey`에
있다. 두 서비스는 `core`/`auth`/`dev`/`local` profile이 선택한다. Compose가 주입하는 client·cookie·DB
secret은 `/run/secrets`의 파일로만 읽는다. OpenBao는 Keycloak group `/openbao-admins`를 OIDC role
`home-admin`에 매핑하고, 이 role이 `hy-home-operator` policy token을 발급한다. Keycloak group과
OpenBao role·policy는 서로 다른 객체다.

장애 귀속은 다음과 같다. Keycloak이나 단일 `mng-pg`가 멈추면 Keycloak에 의존하는 신규 로그인이
막힌다. ForwardAuth route에서 middleware label이 빠지면 그 route는 gateway 보호를 잃는다.
Keycloak·Valkey·PostgreSQL health는 각 앱의 로그인 흐름과 따로 확인하고, 실패는 Keycloak,
OAuth2 Proxy, 앱 중 어디의 로그인지로 구분한다. 설정이 존재한다는 사실은 인증 변경의 수용
증거가 아니며, 앱별 실제 로그인·거부 확인은 아래 SSO Behavioural Matrix로 따로 기록한다.

###### Keycloak Client Matrix
<!-- core-payload-level:4 -->

Realm은 `hy-home.realm`, issuer는
`https://keycloak.${DEFAULT_URL}/realms/hy-home.realm`이다.

| Application | Client ID | Callback | 권한 소유자·근거 |
| --- | --- | --- | --- |
| OAuth2 Proxy | 공개 예제 `home-proxy-client`; 실제 주입은 `OAUTH2_PROXY_CLIENT_ID` | `https://auth.${DEFAULT_URL}/oauth2/callback` | Proxy의 허용 조건 + 앱 자체 권한; [설정](../../../../infra/02-auth/oauth2-proxy/docker-compose.yml) |
| Kafbat UI | `home-kafbat` | `https://kafbat-ui.${DEFAULT_URL}/login/oauth2/code/keycloak` | Kafbat 그룹 기반 RBAC; [선언](../../../../infra/05-messaging/kafka/docker-compose.yml) |
| Airflow | `home-airflow` | `/auth/login_callback` at the Airflow origin | Keycloak Auth Manager와 Authorization Services; [운영 안내](../08.workflows-and-automation/0050-airflow.md) |
| OpenBao | `home-openbao` | `https://openbao.${DEFAULT_URL}/ui/vault/auth/oidc/oidc/callback` | `home-admin` → `hy-home-operator`; [검증된 로그인 절차](../04.security-and-secrets/0085-openbao.md) |
| Open WebUI | `home-openwebui` | `https://chat.${DEFAULT_URL}/oauth/oidc/callback` | 독립 LAB, gateway route 없음; LAB origin redirect 등록은 미결정; [운영 절차](../../03.runbooks/15.labs/0057-open-webui.md) |
| Gatus | `home-gatus` | `https://status.${DEFAULT_URL}/authorization-code/callback` | 정확한 subject allowlist; [운영 절차](../../03.runbooks/07.observability/0087-gatus.md) |
| Superset | `home-superset` | `https://superset.${DEFAULT_URL}/oauth-authorized/keycloak` | 가입은 `Gamma`, 역할은 Superset Admin이 부여. SPEC-0262 이후 LAB이며 gateway host가 없으므로 LAB loopback origin의 redirect 등록은 소유자 승인 전 미결정; [운영 절차](../../03.runbooks/15.labs/0097-superset.md) |

OpenBao CLI callback은 `http://localhost:8250/oidc/callback`이다. 이는 브라우저
루프백 수신점이며 서버의 공개 HTTP 주소가 아니다. 현재 OpenBao 그룹은
`/openbao-admins`이고 Kafbat의 `/admins`·`/users`와 별개다. 이 표는 새 client를
자동 생성하지 않는다. OpenBao의 실제 로그인은 확인됐고, 다른 앱은 이 조사에서
선언을 검토했으며 전체 재로그인·권한 검증을 다시 수행하지 않았다.

###### Authorization Code와 검증 경계
<!-- core-payload-level:4 -->

1. 클라이언트가 discovery의 issuer·authorization endpoint·token endpoint·JWKS를 확인한다.
2. 브라우저는 등록된 client와 callback으로 인증을 시작한다.
3. callback의 `state`를 시작한 브라우저 세션과 대조하고 code를 서버에서 교환한다.
4. 클라이언트는 서명·issuer·대상 audience·만료와 요청한 nonce를 검증한다.
5. 그룹·역할 claim을 앱 정책으로 변환한 뒤 앱 세션을 발급한다.

PKCE의 S256은 code와 최초 요청을 연결하며 client secret이나 TLS 검증을 대신하지
않는다. 현재 Proxy와 OpenBao는 S256을 설정했다. 다른 앱까지 검증 없이 같은
상태로 표시하지 않는다. 새 연동은 정확한 callback 등록과 Authorization Code +
PKCE를 기준으로 설계하고, password grant나 implicit flow를 편의상 추가하지 않는다.
보안 근거는 [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html)이다.

###### 토큰·쿠키·권한의 구분
<!-- core-payload-level:4 -->

| 항목 | 소비자 | 주의할 점 |
| --- | --- | --- |
| ID Token | 로그인한 OIDC 클라이언트 | 사용자 인증 결과이며 범용 API 자격 증명이 아님 |
| Access Token | 해당 audience의 resource server | 다른 앱의 토큰과 임의 교환 불가 |
| Refresh Token | 발급받은 클라이언트 | 재발급용 비밀; 브라우저 URL·로그에 넣지 않음 |
| Keycloak SSO 세션 | Keycloak | 앱 자체 세션과 수명이 다름 |
| Proxy 쿠키/Valkey 세션 | OAuth2 Proxy | ForwardAuth 판단용이며 OpenBao 정책 권한을 부여하지 않음 |
| OpenBao 토큰 | OpenBao API | OIDC 결과로 발급되고 Bao 정책·TTL에 따름 |
| Airflow 내부 JWT | Airflow API | Keycloak Access Token과 별개 |

`groups`는 이 연동이 사용하는 claim이며 OIDC 표준이 자동 생성하는 그룹 권한이
아니다. mapper, scope, claim이 실리는 token 종류와 앱의 매핑을 함께 확인한다.
`openid`나 `groups` scope를 요청했다는 사실만으로 관리 권한이 생기지 않는다.

###### 로그아웃과 권한 회수
<!-- core-payload-level:4 -->

앱 로그아웃, Proxy 쿠키 삭제, Keycloak SSO 종료, 이미 발급된 API 토큰 폐기는
각각 확인해야 한다. 하나의 쿠키 삭제가 모든 앱의 로그아웃을 증명하지 않는다.
Keycloak 세션 종료 후에도 앱 로컬 세션이나 이미 발급된 토큰이 유효할 수 있으므로
앱의 만료·재검증·폐기 동작을 점검한다. RP-initiated logout의 endpoint와 허용된
복귀 URI는 [공식 Logout 규격](https://openid.net/specs/openid-connect-rpinitiated-1_0.html)을 따른다.
Proxy의 구체적 절차는 [Proxy runbook](../../03.runbooks/03.identity-and-access/0015-oauth2-proxy.md)이 소유한다.

###### 신규 앱 연동 순서와 완료 기준
<!-- core-payload-level:4 -->

- 먼저 native OIDC/RBAC 지원 여부로 인증 경로를 선택한다.
- client, 정확한 callback, Web Origin, 최소 scope, claim mapper를 등록한다.
- secret은 승인된 비밀 저장소로 전달하고 DNS·CA·issuer를 검증한다.
- 정상 사용자 성공, 비허용 사용자 거부, 만료 후 재로그인, 로그아웃 범위를 확인한다.
- API는 브라우저 쿠키와 별도 방식인지 확인하고, 오류 시 헤더·토큰 원문을 남기지 않는다.

등록만으로 완료하지 않는다. 브라우저 성공과 최소 권한 거부 사례가 해당 서비스의
Task에 기록되어야 해당 검증의 완료로 취급한다. 별도 실제 비허용 사용자가 없는
현재 Gatus 전환은 exact-subject 거부 회귀 검증과 실제 미인증/잘못된 세션 거부를
확인했다. 두 번째 실제 Keycloak 사용자 로그인 거부는 수행하지 않았으며, 이
검증 한계는 전환 완료와 구분해 Task에 남긴다.

###### ForwardAuth Service Review
<!-- core-payload-level:4 -->

Native OIDC 전환은 제품의 browser login/session 기능이 Keycloak을 직접 신뢰할 수
있고, 현재 설치판에서 라이선스나 외부 plugin 없이 지원될 때만 선택한다.
OAuth2 Proxy 뒤에 있다는 사실만으로 애플리케이션 권한 모델이 OIDC를 이해한다고
보지 않는다.

2026-09-20 조사 및 단계별 구현 상태는 다음과 같다. 실제 로그인 검증이 끝나기 전에는
후보나 설정 완료를 전환 완료로 표시하지 않는다.

| 서비스 | 지원 근거와 현재 상태 | 처리 |
| --- | --- | --- |
| Open WebUI | Native OIDC; 전용 `home-openwebui` confidential client 생성, 정확한 `https://chat.hy.home.arpa/oauth/oidc/callback`, S256, 서비스 healthy | 실제 관리자 로그인·동일 계정 검증 완료, 임시 병합·로컬 로그인 비활성화, 표준 gateway chain만 유지 |
| Gatus | Native OIDC; session cookie·PKCE·정확한 subject·데이터 경로 보완, 전용 client와 실제 로그인 확인 | 전환 완료; 표준 gateway chain만 유지, 외부 metrics 차단·내부 수집 유지 |
| Terrakube | 독립 LAB(`labs/terrakube/`, ADR-0062 항목 9): Keycloak native OIDC, LAB 전용 public client `lab-terrakube` | Traefik route와 ForwardAuth 없이 loopback 18096(API)·18097(UI)만 게시; HOME 네트워크에 합류하지 않음 |
| n8n Community | [공식 SSO 안내](https://docs.n8n.io/deploy/host-n8n/configure-n8n/security/configure-sso)는 self-hosted Business/Enterprise만 지원 | 유료 기능 도입 없이 n8n 자체 로그인만 사용; gateway ForwardAuth는 제거(owner 결정 2026-11-09, 이중 로그인 불가) |
| Flower | [공식 인증 안내](https://flower.readthedocs.io/en/latest/auth.html)는 provider별 OAuth와 custom handler 제공; generic Keycloak OIDC 계약 없음 | custom 인증 코드 추가 없이 ForwardAuth 유지 |
| Stalwart WebUI | [OIDC backend](https://stalw.art/docs/auth/backend/oidc/)는 클라이언트가 제시한 bearer token 검증; 서버가 browser OIDC를 시작하지 않음 | mail/JMAP OIDC 지원을 WebUI SSO로 오인하지 않음. SPEC-0262 이후 독립 LAB `labs/stalwart/docker-compose.yml`이며 gateway·SSO route 없이 loopback에만 게시 |
| RedisInsight | [공식 설정](https://redis.io/docs/latest/operate/redisinsight/configuration/)에서 UI OIDC 연동 설정 미확인; DB 연결 인증과 구분 | native 지원 미검증으로 유지; 불가능하다고 단정하지 않음 |
| Open Notebook | [upstream OIDC 요청](https://github.com/lfnovo/open-notebook/issues/607)과 현재 배포의 password 인증 | native 계약 미확인; router는 ForwardAuth 없이 IP allowlist와 앱 password (2026-09 `b90b74837`) |
| Mailpit, Ollama | [Mailpit HTTP 인증](https://mailpit.axllent.org/docs/configuration/http/), [Ollama 인증](https://docs.ollama.com/api/authentication)은 native Keycloak browser login 모델이 아님 | 유지 |
| SonarQube Community | [공식 인증 목록](https://docs.sonarsource.com/sonarqube-server/2025.4/instance-administration/authentication/overview/)의 SAML/위임 인증과 OIDC를 구분 | 설치판에서 native OIDC 미확인. SPEC-0262 이후 독립 LAB `labs/sonarqube/docker-compose.yml`이며 gateway·SSO route 없이 loopback에만 게시 |
| Prometheus, Alertmanager, Pushgateway, Loki, Tempo, Alloy, Pyroscope, cAdvisor | 현재 배포의 browser OIDC 계약 미확인; Grafana/API/reverse-proxy 보호 사용 | 유지 |

Open WebUI는 OAuth role/group 자동 관리를 끄고 기존 로컬 관리자 역할을 보존한다.
검증된 이메일을 가진 단일 기존 사용자만 초기 연결하며, 연결 후 email merge를 끈다.
기존 데이터 ID·역할·채팅 소유권과 provider subject를 대조한다. 로그인 폼 설정은
DB persistence 영향을 받으므로 UI/API readback으로 종료 여부를 확인한다.
2026-11-10부터 Open WebUI는 독립 LAB이며 LAB 전용 secret과 HOME 퇴역 단계는 [Open WebUI runbook](../../03.runbooks/15.labs/0057-open-webui.md)에 있다.

전환 후보의 완료 기준:

- 전용 Keycloak client와 정확한 redirect URI를 등록하고 client secret은 Docker Secret
  또는 승인된 secret store로만 전달한다.
- gateway ForwardAuth 제거는 해당 서비스의 native login success, 접근 거부 검증의 범위·한계,
  logout/session behavior, data/account preservation, rollback evidence가 기록된 뒤에만
  적용한다.
- rejected 또는 unverified 서비스는 `sso-errors@file,sso-auth@file` chain을 유지한다.

Primary references: Open WebUI SSO docs (<https://docs.openwebui.com/features/sso/>),
Gatus OIDC source (<https://raw.githubusercontent.com/TwiN/gatus/master/security/oidc.go>),
Prometheus web config (<https://prometheus.io/docs/prometheus/latest/configuration/https/>),
Loki authentication docs (<https://grafana.com/docs/loki/latest/operations/authentication/>),
n8n SSO docs (<https://docs.n8n.io/user-management/saml/>), Mailpit docs
(<https://mailpit.axllent.org/docs/>), Stalwart OIDC backend docs
(<https://stalw.art/docs/auth/backend/oidc/>).

###### Kafbat UI
<!-- core-payload-level:4 -->

현재 구현:

- [kafbat/kafka-ui image declaration](../../../../infra/05-messaging/kafka/docker-compose.yml)
- `auth.type: OAUTH2`
- direct Keycloak issuer
- `roles-field: groups`
- gateway-only Traefik route

Keycloak client:

- Client ID: `home-kafbat`
- Client Authentication: ON
- Standard Flow: ON
- Redirect: `https://kafbat-ui.${DEFAULT_URL}/login/oauth2/code/keycloak`
- Web Origin: `https://kafbat-ui.${DEFAULT_URL}`

RBAC:

- `/admins` -> admin
- `/users` -> readonly

`rbac.roles[*].clusters`는 `KAFKA_CLUSTERS_0_NAME`과 일치해야 한다.

###### Local CA Trust
<!-- core-payload-level:5 -->

```text
JDK default cacerts
  -> copy
  -> import mkcert rootCA.pem
  -> use copied truststore
```

local root CA만 담긴 새 truststore로 JDK public CA roots를 대체하지 않는다.

###### Airflow
<!-- core-payload-level:4 -->

현재 구현:

- Airflow: [build declaration](../../../../infra/07-workflow/airflow/Dockerfile)
- Keycloak provider: [build declaration](../../../../infra/07-workflow/airflow/Dockerfile)
- `KeycloakAuthManager`
- `home-airflow`
- fixed Airflow API JWT secret
- certifi + local root CA bundle
- `--proxy-headers`
- gateway-only Airflow router

###### Token model
<!-- core-payload-level:5 -->

Keycloak tokens:

- OIDC login
- Authorization Services evaluation

Airflow internal JWT:

- Airflow browser/API session
- `AIRFLOW__API_AUTH__JWT_SECRET`으로 서명

두 token은 서로 대체하지 않는다.

###### Keycloak prerequisites
<!-- core-payload-level:5 -->

Realm roles:

```text
Viewer
User
Op
Admin
SuperAdmin
```

Client:

- Client Authentication ON
- Authorization ON
- Standard Flow ON
- Redirect: `https://airflow.${DEFAULT_URL}/*`
- Web Origin: `https://airflow.${DEFAULT_URL}`

###### Authorization bootstrap
<!-- core-payload-level:5 -->

Keycloak에는 method/menu/list scope, Dag/Asset/Pool/View resource, role policy와
permission이 필요하다. bootstrap과 provider 경계의 기존 permission 재생성 명령은
[Keycloak Runbook](../../03.runbooks/03.identity-and-access/0014-keycloak.md#application-authorization-provisioning)이
소유한다. provider update만으로 기존 Keycloak permissions는 자동 갱신되지 않는다.

###### Route Authentication Matrix
<!-- core-payload-level:4 -->

Compose label과 file provider(`infra/01-gateway/traefik/dynamic/`)에 선언된 모든 Traefik HTTP router는
(CouchDB·MongoDB·PostgreSQL HA 등은 SPEC-0262 이후 gateway router가 없는 LAB이다)
`sso-errors@file,sso-auth@file`을 사용하거나 아래 표에 이를 대신하는 인증 방식이 명시되어 있다.
test는 각 선언을 개별적으로 확인하므로 두 서비스가 같은 router 이름(`opensearch`)을
선언한 경우 어느 한쪽에서라도 chain이 빠지면 실패한다. ForwardAuth는 TCP router를 보호할 수 없으므로
TCP router는 두지 않는다.
`RouteAuthContractTests`(`tests/validation/test_compose_baseline_gates.py`의 `ROUTES_WITHOUT_SSO`)는 router가
두 조건 중 어느 것도 충족하지 않거나, 표에 더 이상 존재하지 않는 router 또는 이제 SSO를
사용하는 router가 있거나, router에 middleware가 전혀 없으면 실패한다(`grafana-static` 제외).

| Router | Authentication without the SSO chain |
| --- | --- |
| `airflow`, `dozzle`, `gatus`, `grafana`, `kafka-ui`, `openbao` | native OIDC(Dozzle은 IP allowlist도 적용) |
| `n8n` | n8n 자체 로그인과 API 인증(owner 결정 2026-11-09, `gateway-standard-chain@file`만 사용); 요청 본문은 `N8N_PAYLOAD_SIZE_MAX`로 제한 |
| `keycloak`, `oauth2-proxy` | identity provider와 ForwardAuth 서비스 자체 |
| `neo4j` | application 관리자 credential |
| `dashboard`(Traefik), `prometheus-api`, `searxng-api`, `qdrant-api` | Traefik basic auth(`prometheus-api`, `searxng-api`, `qdrant-api`는 `Authorization: Basic` 헤더가 있는 요청만 받고, 헤더 없는 요청은 SSO router로 간다. `qdrant-api`는 서버 B만 받고 Qdrant `api-key`도 필요하다. `searxng-api`는 `searxng-gate`로 가며 htpasswd 사용자 이름별 예산(분당 10회, burst 5, 동시 2)과 retry 없는 `gateway-machine-chain@file`을 쓴다(POL-0110-R12~R15)) |
| `s3` | S3 SigV4 identity |
| `hermes-blog-ingestion-webhook` | n8n 헤더 인증; `POST /webhook/hermes-blog-ingestion` 정확한 경로만, 출발지 `HERMES_WEBHOOK_SOURCE_IP`(서버 B `192.168.0.22/32`, SPEC-0276 TSK-0036) |
| `blog-receiver-otlp` | Alloy `blog_receiver` 수신기의 Bearer(`blog_receiver_signal_token`, 수신기 전용, Hermes 토큰과 별개); `blog-receiver-otlp.<domain>`의 `POST /v1/metrics`만, 출발지 `HERMES_OTLP_SOURCE_IP`(서버 B의 수신기, Hermes와 같은 호스트) |
| `hermes-otlp` | Alloy `hermes` 수신기의 Bearer(`hermes_otlp_token`); `hermes-otlp.<domain>`의 `POST /v1/traces`·`/v1/metrics`·`/v1/logs`만, 출발지 `HERMES_OTLP_SOURCE_IP`(서버 B Hermes) |
| `blog-export-read`, `blog-export-ack`, `blog-attestation` | Blog-data Gateway 단일 범위 Bearer(`export_read`, `export_ack`, `attest`); 정확한 경로·메서드만, 출발지 `192.168.0.22/32`(Export)와 `192.168.0.13/32`(Attestation) |
| `blog-attestation-read` | Blog-data Gateway Bearer(`attest` 범위 credential이 읽기도 겸함); `GET /v1/attestation-queue`와 `GET /v1/ingestions/{uuid}/request` 정확한 경로만, 출발지 `192.168.0.13/32` |
| `blog-attestation-defer` | Blog-data Gateway Bearer(`attest`); `POST /v1/ingestions/{uuid}/deferrals` 정확한 경로만(SPEC-0167 재시도 미룸), 출발지 `192.168.0.13/32` |
| `blog-mail-triage-read`, `blog-mail-triage` | Blog-data Gateway Bearer(운영자 `gmail` `read`·`triage` credential, SPEC-0175); `GET /v1/candidates`(쿼리 허용), `POST /v1/candidates/{uuid}/triage` 두 경로만, 출발지 `192.168.0.22/32` |
| `openclaw-otlp` | Alloy `openclaw` 수신기의 Bearer(`openclaw_otlp_token`); `POST /v1/traces`·`/v1/metrics`·`/v1/logs`만, 출발지 `192.168.0.22/32`(서버 B OpenClaw gateway) |
| `crawl4ai-api` | `crawl4ai-gate`가 확인하는 소비자별 Bearer(SHA-256 목록, 폐기 가능); `POST /crawl`만, retry 없는 `gateway-machine-chain@file`(POL-0091-R26~R28) |
| `firecrawl-api` | `firecrawl-gate`가 확인하는 소비자별 만료 Bearer(SHA-256 목록, 폐기 가능); v2 search·scrape·map·crawl과 자기 crawl 상태·취소만, retry 없는 `gateway-machine-chain@file`(POL-0113) |
| `grafana-static` | SSO 인증 예외: 정확히 `/favicon.ico`와 `/robots.txt`의 GET/HEAD만 해당하며 `gateway-standard-chain@file`은 유지한다. 범위와 승인은 아래 Scope and current limitations와 POL-0079가 소유한다. |
| `grafana-static-deny` | 다른 메서드를 `noop@internal`로 종료하는 terminal router(`418`) |

2026-09-24(SPEC-0180 S18)에 identity 확인 없이 application에 도달하던 route 네 개의
허점을 막았다. `qdrant`(HOME, API key 없음)와 Kafka의 `kafka-rest`, `schema-registry` API에
SSO chain을 적용했고, `mongo-express`에는 기존 credential이 의도했던 basic auth를
활성화했다. Qdrant gRPC TCP route는 제거했다. container는 계속 각자의 network에서
service 이름을 사용한다.

###### SSO Behavioural Matrix
<!-- core-payload-level:4 -->

위 route matrix는 정적 정보다. 이 matrix는 SPEC-0182 criterion9 test 사례와 날짜가 명시된
증거 경로를 보존하며 현재 gateway를 새로 관찰한 결과가 아니다. 각 행은 pass, fail 또는
사유를 명시한 owner-declined로 마무리한다. agent 행은 host에서 gateway 주소로 credential이나
cookie 없이 읽기 전용 GET을 보낸다(승인된 host·CA를 사용하는 상태 코드 전용 요청이며
TLS 검사를 끄지 않는다). owner 행에는 로그인된 browser나 Keycloak 관리자 접근이 필요하다.

| Behaviour | Routers covered | Method | Expected | Performer |
| --- | --- | --- | --- | --- |
| Cookie 없음, SSO route | 이 matrix에 기록된 `sso-auth` router 12개: `alertmanager`, `alloy`, `cadvisor`, `flower`, `loki`, `mlflow`, `prometheus`, `pyroscope`, `qdrant`, `redisinsight`, `redisinsight-static`, `tempo` | GET `/`(`/favicon.ico`는 `redisinsight-static`용) | upstream content가 노출되지 않고 응답이 Keycloak authorization endpoint를 가리킴 | agent |
| Cookie 없음, API client | `alloy`(`Accept: application/json`), `prometheus`(`/api/v1/status/buildinfo`) | credential 없이 GET | 401을 유지하고 upstream content를 노출하지 않음 | agent |
| Session 없음, native OIDC | `grafana`, `airflow`, `gatus`, `kafka-ui`, `dozzle`, `openbao` | `/`, app login 경로, API 경로 하나에 GET | Keycloak이나 app login 페이지에서 로그인이 시작되고 API는 거부함 | agent |
| `/admins` 밖의 사용자 | 모든 SSO route | `/admins` 밖의 realm 사용자로 로그인하고 SSO route에 접속 | 거부됨: OAuth2 Proxy callback group 거부가 log와 Proxy 오류 화면으로 끝남. 이는 gateway `sso-errors`가 ForwardAuth 403을 가로채는 경우와 별도임 | owner |
| Logout | 모든 SSO route | 로그인 후 `https://auth.hy.home.arpa/oauth2/sign_out`에 접속하고 SSO route에 다시 접속 | Proxy cookie가 삭제되고 다음 요청은 다시 Keycloak으로 이동함(Keycloak SSO가 prompt 없이 다시 로그인할 수 있음) | owner |
| Role 제거 | 모든 SSO route | 로그인 후 Keycloak의 `/admins`에서 사용자를 제거하고 `cookie_refresh`(1h)를 기다리거나 logout 후 다시 로그인 | session refresh 이후 접근 거부 | owner |
| Valkey 도달 불가 | 모든 SSO route | `oauth2-proxy`만 `mng_data_net`에서 분리하고 cookie가 있을 때와 없을 때 각각 SSO route를 요청한 뒤 다시 연결 | fail-closed: cookie 유무와 관계없이 upstream content 비노출 | owner 승인 후 agent 또는 owner |
| Native OIDC 로그인 상태의 동작 | `grafana`, `airflow`, `gatus`, `kafka-ui`, `dozzle`, `openbao` | 로그인하고 role mapping을 확인한 뒤 logout | 각 app이 자체 client와 role mapping을 적용하며 Proxy allowlist는 적용되지 않음 | owner |

당시 대기 중이던 owner 행을 포함한 각 행의 결과는 삭제된
SPEC-0182 Task 0003에 기록되었고 Git history에 남아 있다.

###### Exceptions
<!-- core-payload-level:4 -->

특수 사례와 한계는 아래 항목에 정리한다.

###### Scope and current limitations
<!-- core-payload-level:4 -->

이 문서는 cross-cutting integration 설명이며 별도 Compose service를 소유하지 않는다.
기동·resource·persistence·backup은 각 서비스 subject와 [시스템 Guide](../01.common/0099-system-operations.md)가
소유한다. 위 2026-09 조사·전환 표는 당시 사실/미검증 후보를 보존하며 제품의 현재
설치 버전이나 모든 앱 로그인 결과를 대신하지 않는다. 새 전환은 해당 owning
Guide의 실제 Compose/build와 그 릴리스 공식 근거를 다시 확인해야 한다.

`grafana-static`은 2026-11-02 사용자 승인에 따른 제한된 공개 예외다. 정확한
`Host(grafana.${DEFAULT_URL})`의 `/favicon.ico` 또는 `/robots.txt` GET/HEAD만 SSO
인증 예외이며 `gateway-standard-chain@file`은 유지한다. 다른 메서드는 더 높은 우선순위의
`grafana-static-deny` router가 `noop@internal`으로 종료해 `418`을 반환한다. 리스크·rate
limit·재검토일(2026-12-02)과 종료 조건은 [POL-0079](../../02.policies/03.identity-and-access/0079-application-auth-integration.md#exception-conditions)가
소유한다. 이 정적 소스 계약은 실제 Grafana 접근·로그인·권한·backend 호출의 새 운영
검증을 의미하지 않는다.

###### OAuth2 Proxy의 현재 경계
<!-- core-payload-level:4 -->

현재 [설정](../../../../infra/02-auth/oauth2-proxy/config/oauth2-proxy.cfg)은
`keycloak-oidc`, S256, Redis 프로토콜의 Valkey 세션을 사용한다.
`allowed_groups = ["/admins"]`이므로 Keycloak `/admins` 그룹 구성원만 SSO route를
통과한다(owner 결정 2026-09-24). 다른 realm 사용자는 앱에 도달하지 못한다.
브라우저의 세션 없는 요청은 OAuth2 Proxy가 Keycloak 로그인으로 302를 시작하고,
`Accept: application/json` 요청은 401을 유지한다. `sso-errors` middleware는
ForwardAuth가 반환한 403을 오류 응답으로 가로챈다. OAuth2 Proxy callback에서
발생하는 `/admins` group 거부 403은 이 gateway middleware 결과와 별도이며,
그룹 거부 로그와 callback 흐름 끝의 Proxy 오류 화면으로 확인한다.
`groups` claim은 Kafbat이 `/admins`를 매핑하는 것과 같은 전체 경로 형식이다.
native OIDC route는 이 allowlist를 거치지 않으므로 각 앱의 역할 매핑이 따로
권한을 정한다. 새 그룹에 SSO route를 열려면 이 설정과 POL-0079를 함께 바꾼다.

`trusted_ips`는 일치하는 client 주소의 **인증을 생략**하는 설정이다. 과거 값
`172.19.0.0/16`은 당시 공용 network의 모든 컨테이너가 Traefik 경유 요청에서 SSO를
우회하게 했고, 확인된 소비자(Gatus·exporter는 서비스를 직접 호출)가 없어
2026-09-21 변경에서 제거했다. `trusted_proxy_ips`는 forwarded header를 보낼 수 있는
proxy 범위를 정하는 별개 설정이며 인증 생략이 아니다. 현재 Traefik 고정 주소 `10.250.1.2/32`(`edge_net`, SPEC-0180 S05)만 신뢰한다(미설정 시 모든 주소를 신뢰한다는 경고가 있었음). Traefik 진입점에는
`forwardedHeaders` 신뢰가 없어 외부 client가 보낸 `X-Forwarded-For`를 덮어쓴다.
같은 날 host loopback과 LAN 주소에서 무인증 GET으로 SSO 보호 route(Alloy)를 요청해
두 경로 모두 `401`을 확인했다. 이는 한 route의 상태 코드 관측이며 전체 route의
인가 검증이 아니다.

표준 `sso-auth`는 이제 사용자·이메일·preferred username 헤더만 전달한다.
`Authorization`, access token, ID token 전달은 모든 upstream에 사용자 Keycloak
token을 재사용 가능하게 노출했고 SonarQube 같은 자체 Bearer 방식과
충돌했으므로 제거했다. token이 실제로 필요한 소비자는 전용 middleware를 별도로
정의하고 검증한다. `trustForwardHeader: false`여도 백엔드가 같은 network이나 host
port로 직접 접근 가능하면 신뢰 헤더 방식의 보호가 성립한다고 볼 수 없다.
Traefik dynamic directory는 file watch 대상이다. 실제 실행 컨테이너의 mount source 변경이 적용 경계이며 Git merge만으로 배포를 단정하지 않는다. Proxy 단일 설정 파일은 POL-0006의 재생성·hash 확인을 따른다.

##### Expected Results

각 application이 문서화된 ForwardAuth 또는 native OIDC 경로를 사용하는지, client ID가 provision된 Keycloak metadata와 일치하는지, 인가되지 않은 접근이 거부되는지 확인한다. client secret이나 token을 출력하지 않는다. container health만으로 role 인가를 입증할 수 없다.

###### 서비스별 정적 검증
<!-- core-payload-level:4 -->

```bash
HYHOME_COMPOSE_PROFILES=auth bash scripts/validation/validate-docker-compose.sh
HYHOME_COMPOSE_PROFILES=messaging bash scripts/validation/validate-docker-compose.sh
HYHOME_COMPOSE_PROFILES=security bash scripts/validation/validate-docker-compose.sh
HYHOME_COMPOSE_PROFILES=availability bash scripts/validation/validate-docker-compose.sh
HYHOME_COMPOSE_PROFILES=ai bash scripts/validation/validate-docker-compose.sh
HYHOME_COMPOSE_PROFILES='workflow dev' bash scripts/validation/validate-docker-compose.sh

bash scripts/hardening/check-all-hardening.sh 02-auth
bash scripts/hardening/check-all-hardening.sh 03-security
bash scripts/hardening/check-all-hardening.sh 05-messaging
bash scripts/hardening/check-all-hardening.sh 07-workflow
bash scripts/hardening/check-all-hardening.sh 06-observability
bash scripts/hardening/check-all-hardening.sh 08-ai
```

Airflow:

```bash
docker compose exec -T airflow-apiserver airflow providers list | grep -i keycloak
docker compose exec -T airflow-apiserver airflow db check
docker compose exec -T airflow-apiserver airflow dags list
```

#### Troubleshooting

##### Symptoms

로그인 루프·callback 거부·권한 403 패턴은 아래 Airflow 장애 패턴과 서비스별 Runbook을 따른다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

- [Keycloak Runbook](../../03.runbooks/03.identity-and-access/0014-keycloak.md)
- [OAuth2 Proxy Runbook](../../03.runbooks/03.identity-and-access/0015-oauth2-proxy.md)
- [Kafka/Kafbat Runbook](../../03.runbooks/06.messaging-and-cdc/0036-kafka.md)
- [Airflow Runbook](../../03.runbooks/08.workflows-and-automation/0050-airflow.md)

###### Airflow 장애 패턴
<!-- core-payload-level:4 -->

Airflow 연동 장애는 증상별로 아래에 정리한다.

###### Config PermissionError
<!-- core-payload-level:5 -->

`airflow-init` root-created file과 runtime UID mismatch를 확인한다.

###### DB migration
<!-- core-payload-level:5 -->

[POL-0050](../../02.policies/08.workflows-and-automation/0050-airflow.md)에 따라 schema upgrade 전 schedule과 producer를
pause하고 running/queued task를 정리해야 한다. 절차는 [Airflow runbook](../../03.runbooks/08.workflows-and-automation/0050-airflow.md#steps)을 따른다.

###### JWT algorithm/format error
<!-- core-payload-level:5 -->

OAuth2 Proxy Bearer token이 Airflow application JWT 경계로 유입된 경우를 의심한다.
Airflow router는 gateway-only + Native Keycloak Auth Manager를 사용한다.

###### `invalid_scope`
<!-- core-payload-level:5 -->

Keycloak Authorization Services bootstrap 미완료.

###### role 404
<!-- core-payload-level:5 -->

`Viewer`, `User`, `Op`, `Admin`, `SuperAdmin` realm role을 먼저 생성한다.

###### provider 0.8.2 Admin 403 <!-- runtime-version-exception: compatibility — 이 provider release에는 later admin permission repair가 없어 403이 재현됨 -->
<!-- core-payload-level:5 -->

`Admin` permission에 alternative role policies가 `UNANIMOUS`로 묶일 수 있다.
0.9.0으로 upgrade하고 `create-permissions`를 다시 실행한다. <!-- runtime-version-exception: compatibility — 새 provider schema에 맞는 permission row 재생성이 필요함 -->

###### `/auth/login_callback` 403
<!-- core-payload-level:5 -->

query `state`와 `_oauth_state` cookie mismatch.
old callback URL을 재사용하지 않고 `/auth/login`에서 새 flow를 시작한다.

###### 일부 resource만 403
<!-- core-payload-level:5 -->

`/ui/auth/me` 등은 200인데 Pool/DAG/Asset만 403이면 authentication이 아니라
Keycloak resource authorization 문제다.

##### Next Action

로그인 루프·callback 거부·권한 403은 서비스별 Runbook으로 넘긴다: [Keycloak](../../03.runbooks/03.identity-and-access/0014-keycloak.md), [OAuth2 Proxy](../../03.runbooks/03.identity-and-access/0015-oauth2-proxy.md), [Kafka/Kafbat](../../03.runbooks/06.messaging-and-cdc/0036-kafka.md), [Airflow](../../03.runbooks/08.workflows-and-automation/0050-airflow.md).

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
