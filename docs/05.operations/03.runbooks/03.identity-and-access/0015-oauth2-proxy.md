---
title: "02-Auth OAuth2 Proxy Runbook"
version: "2.1.0"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "RUN-0015"
parent_ids:
- "GDE-0015"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# 02-Auth OAuth2 Proxy Runbook

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the runbook payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Trigger and Scope

##### Trigger

이 런북은 OAuth2 Proxy 인증 루프, OIDC 장애, CA/issuer/callback 불일치, Redis/Valkey session 장애, logout 경계 혼동, readonly/tmpfs 관련 오류, 설정 검증 실패 상황에 대한 복구 절차를 정의한다.

목적은 인증 경로 장애의 신속한 복구, degraded-mode 수행/종료 통제, config lint 실패 시 안전한 롤백이다.

다음 경우에 사용한다.

- 로그인 루프(무한 redirect)
- OIDC issuer 접근 실패
- callback `https://auth.${DEFAULT_URL}/oauth2/callback` 거부 또는 state/CSRF 오류
- Keycloak login 후 OAuth2 Proxy cookie/session 생성 실패
- logout 후 Keycloak SSO가 남아 즉시 재로그인되는 현상
- `/ping` healthcheck 실패
- readonly/tmpfs 관련 쓰기 오류
- compose/config 변경 후 런타임 부팅 실패
- Keycloak `/admins` group 사용자가 거부되거나 비허용 사용자가 통과할 때

##### Targets

> Scope: OAuth2 Proxy ForwardAuth Recovery

- Declared parent: [02-Auth OAuth2 Proxy Usage Guide](../../01.guides/03.identity-and-access/0015-oauth2-proxy.md) (`GDE-0015`)
- Subject peers: [Guide](../../01.guides/03.identity-and-access/0015-oauth2-proxy.md) (`GDE-0015`), [Policy](../../02.policies/03.identity-and-access/0015-oauth2-proxy.md) (`POL-0015`)

- [Official OAuth2 Proxy Keycloak OIDC provider](https://oauth2-proxy.github.io/oauth2-proxy/configuration/providers/keycloak_oidc/)
- [Official OAuth2 Proxy configuration overview](https://oauth2-proxy.github.io/oauth2-proxy/configuration/overview/)
- [Official OAuth2 Proxy session storage](https://oauth2-proxy.github.io/oauth2-proxy/configuration/session_storage/)
- [Official OAuth2 Proxy endpoints](https://oauth2-proxy.github.io/oauth2-proxy/features/endpoints/)

- 런타임 버전은 Compose/Dockerfile 선언이 소유하며, [파생 Compose 이미지 목록](../../../../infra/tech-stack.versions.json)은 drift 검증에 사용한다.

- [Operations index](../../README.md)
- [Usage guide](../../01.guides/03.identity-and-access/0015-oauth2-proxy.md)
- [Operations policy](../../02.policies/03.identity-and-access/0015-oauth2-proxy.md)

#### Preflight

##### Authority

승인 대상과 증거 처리 기준은 다음과 같다.

###### Target, approval and safe evidence
<!-- core-payload-level:4 -->

저장소 루트의 승인된 Docker context에서 아래에 명시한 서비스만 다룬다.
명령이 runtime을 변경하는 단계는 대상, 영향받는 사용자·소비자, 이전 image/config,
중단 조건이 확인된 별도 승인 뒤에만 수행한다. 원문 로그나 전체 환경·inspect는
출력하지 않는다. 필요한 오류 유형과 횟수는 승인된 운영자가 로컬에서 정제해 전달하며
token, code, cookie, session ID, 사용자·비공개 주소를 증거에서 제외한다.
여러 앱 공통 장애는 [RUN-0099](../01.common/0099-system-operations.md), cold-start는
[RUN-0098](../01.common/0098-cold-start-and-reboot.md)이 소유한다.

##### Environment

조치 전에 확인할 항목은 다음과 같다.

###### Preflight checks
<!-- core-payload-level:4 -->

- [ ] `HYHOME_COMPOSE_PROFILES=auth bash scripts/validation/validate-docker-compose.sh` 성공
- [ ] `bash scripts/hardening/check-all-hardening.sh 02-auth` 실행
- [ ] Proxy의 정제된 인증/backend 오류 요약 오류 패턴 확인

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Diagnosis and recovery steps: 기본 진단(`/ping`, `/ready`, OIDC issuer, 정제된 로그) | `/ping`이 성공하고 issuer가 `https://keycloak.${DEFAULT_URL}/realms/hy-home.realm`이다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | Diagnosis and recovery steps: issuer/CA/JWKS 대응 | root CA mount `/etc/ssl/certs/rootCA.pem`과 `ssl_insecure_skip_verify=false`이다 | CA 오류를 `ssl_insecure_skip_verify=true`로 우회하지 않는다 |
| 3 | Diagnosis and recovery steps: callback/state/PKCE 대응 | `home-proxy-client`의 Valid Redirect URI가 `https://auth.${DEFAULT_URL}/oauth2/callback`이고 `code_challenge_method = "S256"`이 호환된다 | state/CSRF 오류이면 `cookie_domains`, `cookie_secure`, HTTPS 진입, browser stale cookie를 함께 확인한다 |
| 4 | Diagnosis and recovery steps: session store 대응 | `/ready`는 Redis/Valkey 연결까지 확인한다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | Diagnosis and recovery steps: logout 진단 | `/oauth2/sign_out`만 호출하면 OAuth2 Proxy cookie만 제거된다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 6 | Diagnosis and recovery steps: 로그인 루프 대응(cookie/whitelist/redirect 정합성, trusted proxy) | 문서에 기록 없음 | Forwarded header spoofing을 허용하는 경로가 있으면 중단하고 gateway boundary를 먼저 확인한다 |
| 7 | Diagnosis and recovery steps: readonly/tmpfs 장애 복구 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 8 | Diagnosis and recovery steps: degraded-mode 절차(승인 필요) | 문서에 기록 없음 | 자동 fail-open 명령은 없으며 별도 승인 전에는 fail-closed를 유지하고 Keycloak 정상화 즉시 복귀한다 |
| 9 | Diagnosis and recovery steps: config lint 실패 롤백 | 문서에 기록 없음 | Rollback or Recovery의 파일 복원 절차를 따른다 |
| 10 | Lifecycle, helpers and change acceptance: 승인된 `oauth2-proxy` 대상 기동·중지 후 `/ping`, `/ready`, callback, 비허용 그룹 거부, logout 범위 확인 | `/ping`과 `/ready`, 로그인 callback, 비허용 그룹 거부, logout 범위를 각각 확인한다 | image가 없거나 build 선택이 불명확하면 RUN-0086의 별도 검토·build 절차로 넘기며 임의 build/pull하지 않는다 |

###### Diagnosis and recovery steps
<!-- core-payload-level:4 -->

1. 기본 진단
   - `/ping` 확인: `docker compose --profile auth exec oauth2-proxy wget -qO- http://127.0.0.1:4180/ping`
   - `/ready` 확인: `docker compose --profile auth exec oauth2-proxy wget -qO- http://127.0.0.1:4180/ready`
   - OIDC issuer 확인: `https://keycloak.${DEFAULT_URL}/realms/hy-home.realm`
   - 장애 귀속: Proxy 장애는 ForwardAuth route(`sso-auth@file`을 쓰는 router)에만 영향을 준다. native OIDC route(Airflow, Grafana, Gatus, Kafbat UI, OpenBao, Dozzle)와 n8n 자체 로그인은 Proxy를 거치지 않으므로 이들 장애는 Keycloak이나 앱 쪽에서 찾는다. Keycloak이나 단일 `mng-pg`가 멈추면 Proxy와 native OIDC 앱 모두 신규 로그인이 막힌다. 복구 수단으로 native OIDC 앱 앞에 ForwardAuth를 추가하지 않는다.
   - 로그 확인: Proxy의 정제된 인증/backend 오류 요약; 로컬 운영 화면 밖으로 공유하기 전에는 token, authorization code, session id, cookie, email, IP 등 식별자와 credential 후보를 redaction한다.
2. issuer/CA/JWKS 대응
   - tracked issuer는 `https://keycloak.${DEFAULT_URL}/realms/hy-home.realm`이다.
   - root CA mount는 `/etc/ssl/certs/rootCA.pem`, `SSL_CERT_FILE`과 `ssl_insecure_skip_verify=false`를 확인한다.
   - CA 오류를 `ssl_insecure_skip_verify=true`로 우회하지 않는다.
3. callback/state/PKCE 대응
   - Keycloak client `home-proxy-client`의 Valid Redirect URI가 `https://auth.${DEFAULT_URL}/oauth2/callback`인지 확인한다.
   - OAuth2 Proxy config의 `code_challenge_method = "S256"`와 Keycloak client flow가 호환되는지 확인한다.
   - state/CSRF 오류가 있으면 `cookie_domains=.${DEFAULT_URL}`, `cookie_secure=true`, HTTPS 진입, browser stale cookie를 함께 확인한다.
4. session store 대응
   - tracked default는 `OAUTH2_PROXY_SESSION_STORE_TYPE=redis`, `OAUTH2_PROXY_REDIS_CONNECTION_URL=redis://${OAUTH2_PROXY_VALKEY_HOST:-mng-valkey}:${VALKEY_PORT:-6379}`이다.
   - 세션 저장소는 공유 `mng-valkey`뿐이다(앱별 전용 Valkey는 ADR-0062 결정 10으로 제거됨). `OAUTH2_PROXY_VALKEY_HOST`, selected image, entrypoint secret path가 함께 맞아야 한다.
   - `/ping`은 process health이고 `/ready`는 Redis/Valkey 연결까지 확인한다.
   - Valkey credential rotation 후 기존 sessions는 무효화될 수 있으며 secret 값은 출력하지 않는다.
5. logout 진단
   - `/oauth2/sign_out`만 호출하면 OAuth2 Proxy cookie만 제거된다.
   - Keycloak SSO까지 종료하려면 provider `end_session_endpoint`로 redirect해야 하며, `rd` 대상 domain이 `OAUTH2_PROXY_WHITELIST_DOMAINS=.${DEFAULT_URL}`에 맞아야 한다.
   - 현재 tracked config만으로 모든 app logout이 Keycloak SSO를 끝낸다고 기록하지 않는다.
6. 로그인 루프 대응
   - `OAUTH2_PROXY_COOKIE_DOMAINS`, `OAUTH2_PROXY_WHITELIST_DOMAINS`, `OAUTH2_PROXY_REDIRECT_URL` 정합성 확인
   - `reverse_proxy=true`, `trusted_proxy_ips = ["10.250.1.2/32"]`(Traefik)와 `trusted_ips` 미설정 상태를 검토한다. Forwarded header spoofing을 허용하는 네트워크 경로가 있으면 중단하고 gateway boundary를 먼저 고친다.
7. readonly/tmpfs 장애 복구
   - 쓰기 대상 경로가 `/tmp`, `/run` 내인지 점검
   - 엔트리포인트/인증서 마운트 경로 권한 확인
   - 기동 직후 종료되면 entrypoint가 session-store secret(`/run/secrets/` 아래 선택된 Valkey secret 파일)이 없거나 비어 있어 멈춘 것인지 정제된 오류 유형으로 확인한다. secret을 Compose 환경 변수 리터럴로 넣어 우회하지 않는다.
8. degraded-mode 절차(승인 필요)
   - 현재 구현에는 자동 fail-open/degraded-mode 전환 명령이 없다. OIDC 장기 장애 시 대상별 대체 관리 경로·인가·rollback이 별도 승인되기 전에는 fail-closed를 유지한다
   - 적용 시간/범위/종료 조건을 티켓에 기록
   - Keycloak 정상화 즉시 기본 fail-closed로 복귀
   - 복귀 후 비허용 그룹 거부와 미인증 요청 차단을 다시 확인하고 원복 시각을 티켓에 기록한다
9. config lint 실패 롤백
   - 아래 Rollback or Recovery의 파일 복원 절차를 따른다

###### Lifecycle, helpers and change acceptance
<!-- core-payload-level:4 -->

Proxy의 issuer·CA와 공유 `mng-valkey`가 준비되어야 한다. 기본 공유 경로에서 `auth`
선택이 DB/Valkey readiness를 기다린다고 가정하지 않는다. 기존 로컬 image를
사용하는 승인된 대상 기동·중지는 다음과 같다.

```bash
docker compose --profile auth up -d --no-deps --no-build --pull never oauth2-proxy
docker compose stop oauth2-proxy
```

기동 후 `/ping`과 `/ready`, 로그인 callback, 비허용 그룹 거부, logout 범위를
각각 확인한다. Proxy 중지는 ForwardAuth 소비자에 영향을 준다. cfg/CA/secret
파일 변경은 [POL-0006](../../02.policies/01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary)에
따른 대상 재생성과 hash 검사로 반영한다. 코드/Dockerfile 변경은 restart로
반영되지 않는다. image가 없거나 build 선택이 불명확하면 [RUN-0086](../10.platform-and-backup/0086-dependency-version-management.md)의
별도 검토·build 절차로 넘기고 여기서 임의 build/pull하지 않는다.

공유 `mng-valkey`는 이 절차로 중지/flush하지 않는다. 세션 손실 시 재로그인이 기본
복구이며 cleanup을 위해 `down -v`나 `FLUSHALL`을 사용하지 않는다.

##### Stop Conditions

runtime을 변경하는 단계는 중단 조건이 확인된 별도 승인 뒤에만 수행한다(Authority). 검증 실패, secret 노출 위험, 파괴적 data 변경 필요, 결과 불일치는 중단하고 에스컬레이션한다(Escalation).

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

수용 확인은 다음과 같다.

###### Acceptance checks
<!-- core-payload-level:4 -->

- [ ] `bash scripts/hardening/check-all-hardening.sh 02-auth` 통과
- [ ] `docker compose --profile auth exec oauth2-proxy wget -qO- http://127.0.0.1:4180/ping` 성공
- [ ] 인증 콜백(`/oauth2/callback`) 정상 동작
- [ ] `/ready`가 session store 연결까지 성공
- [ ] `/oauth2/sign_out`과 Keycloak end-session redirect의 효과를 구분해서 기록

###### Evidence
<!-- core-payload-level:4 -->

관측 신호와 증거 기록은 다음과 같다.

###### Observability and evidence sources
<!-- core-payload-level:4 -->

- **Signals**: `/ping`, oauth2-proxy 로그, Keycloak 연결 오류율
- **Evidence to Capture**:
  - Proxy의 정제된 인증/backend 오류 요약
  - Keycloak의 정제된 OIDC 오류 요약
  - check-all-hardening.sh 02-auth 출력

###### 증거 기록
<!-- core-payload-level:4 -->

- 원문을 제외한 명령 종료 상태·시각·승인 대상·조치와 미검증 항목만 기록한다.
- 실패한 점검, 관찰된 증상과 최종 복구 또는 에스컬레이션 상태를 관련 Task나 incident evidence에 기록한다.
- Valkey credential의 노출 경계는 [Policy](../../02.policies/03.identity-and-access/0015-oauth2-proxy.md#rules)를 따른다. `docker inspect`, `docker top`, `/proc/*/cmdline`·`environ`, 원문 `.State.Health.Log`는 기록하지 않는다.

###### Shared Valkey outage rehearsal (2026-09-22, owner-approved)
<!-- core-payload-level:4 -->

> Historical evidence (not current authority; source: Git history):
> Source: `c26bc8026254`, `docs/05.operations/03.runbooks/03.identity-and-access/0015-oauth2-proxy.md`, 2026-09-22 owner-approved rehearsal.
>
> `mng-valkey` was stopped for 68 seconds and recreated. Probes every five seconds:
> unauthenticated SSO route 401, `/oauth2/start` 302 and `/ping` OK throughout;
> oauth2-proxy logged no errors and did not restart. The Airflow Celery worker
> logged connection errors and reconnected four seconds after Valkey returned
> without a restart; n8n and its worker restarted twice and were healthy 37 seconds
> after Valkey returned. Not measured: an existing authenticated session during
> the outage, because oauth2-proxy rejects an unsigned cookie before it reaches
> Valkey and no test credentials were used.

위 outage 관찰은 당시 공유 backend와 unauthenticated 요청만 다룬다. 현재 선언
이미지에서 재실행한 결과도, 인증된 기존 세션의 fail-closed 검증도 아니다.

##### Unverified Conditions

이 런북에서 아직 관측되지 않은 항목은 다음과 같다.

- 대상 기동·중지와 cfg/CA/secret 변경 반영: 런타임을 바꾸며 승인된 대상에만 수행한다. 이 문서에는 현재 실행 결과가 기록되어 있지 않다. `/ping`, `/ready`, callback, 비허용 그룹 거부, logout 범위의 확인으로 검증한다.
- degraded-mode 절차: 승인이 필요하며 현재 구현에 자동 전환 명령이 없고 이 문서에는 실행 결과가 기록되어 있지 않다.
- 인증된 기존 세션의 outage 중 fail-closed: 2026-09-22 rehearsal에서 측정하지 않았다고 문서에 기록되어 있다. 현재 선언 이미지에서의 재실행 결과도 없다. 테스트 credential 없이는 검증할 수 없으며 승인된 인증 세션으로 outage를 재현해 검증한다.
- Acceptance checks(`check-all-hardening.sh 02-auth`, `/ready`, 콜백, `sign_out`과 end-session 구분): 체크리스트이며 이 문서에는 통과 기록이 없다. 각 명령의 실행 결과로 검증한다.

#### Escalation

##### Next Owner

검증 실패, secret 노출 위험, 파괴적인 data 변경 필요, 또는 예상한 절차 결과와 관찰 상태의 불일치가 나타나면 중단하고 @buenhyden에게 에스컬레이션한다. 수집한 evidence, 시도한 단계와 현재 rollback/recovery 상태를 포함한다. evidence가 local 운영자 환경을 벗어나기 전에 credential, authorization code, token, cookie, session identifier, 필요한 경우 private IP, 개인 account 정보를 가린다.

##### Recovery or Forward Repair

###### Rollback or Recovery
<!-- core-payload-level:4 -->

설정 파일 복원 절차는 다음과 같다.

- [ ] 아래 파일을 직전 정상 커밋으로 복원
  - `infra/02-auth/oauth2-proxy/docker-compose.yml`
  - `infra/02-auth/oauth2-proxy/docker-entrypoint.sh`
  - `infra/02-auth/oauth2-proxy/docker-entrypoint.dev.sh`
  - `infra/02-auth/oauth2-proxy/Dockerfile`
  - `infra/02-auth/oauth2-proxy/dev.Dockerfile`
  - `infra/02-auth/oauth2-proxy/config/oauth2-proxy.cfg`
- [ ] 위 Lifecycle의 승인된 대상 재생성과 hash 점검 수행
- [ ] `/ping`, `/ready`, 로그인 시나리오 재검증

이미지 upgrade는 [RUN-0086](../10.platform-and-backup/0086-dependency-version-management.md)을 따라 release와
설정 변경을 검토한 뒤 격리된 issuer discovery, PKCE callback, ready, ForwardAuth
identity headers, logout와 session 만료를 확인한다. 이전 image로 돌아갈 때
cookie secret과 session-store endpoint를 동일하게 유지하거나 전 사용자 재로그인을
선언한다. config 복구만으로 image/build 내용이 되돌아가지 않는다.

Valkey session state를 잃었거나 호환되지 않으면 ForwardAuth를 fail-closed로 유지하고,
검토된 endpoint와 credential 참조를 복구한 뒤 사용자에게 재인증을 요구한다.
출처가 불명확한 시점의 오래된 session을 복구하거나 login을 유지하기 위해
cookie/client secret을 노출하지 않는다. cookie secret이 바뀌었다면 이전 cookie를
명시적으로 무효화하고 새 Keycloak login을 test한다. session-loss 복구와 upgrade
rollback 경로는 계획된 절차이며 2026-09-20 문서 수정 때 실행하지 않았다.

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
