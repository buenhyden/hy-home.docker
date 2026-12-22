---
title: "Airflow (07-workflow)"
version: "2.1.4"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2025-11-12"
---

# Airflow (07-workflow)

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

> Apache Airflow + CeleryExecutor + 네이티브 Keycloak Auth Manager입니다.

#### Service

##### Purpose

###### Overview
<!-- core-payload-level:4 -->

Airflow는 `hy-home.docker`의 code-first 워크플로우 오케스트레이션 엔진입니다.
Compose 파일 하나에서 핵심 서비스를 구성하고, broker는 공유 `mng-valkey`의 `airflow` 이름 계정을 씁니다.

UI/API 인증은 OAuth2 Proxy ForwardAuth가 아니라
`KeycloakAuthManager`를 통해 Keycloak에 직접 연결합니다.

###### Audience
<!-- core-payload-level:4 -->

- Data Engineers
- SREs

###### Scope
<!-- core-payload-level:4 -->

###### In Scope
<!-- core-payload-level:5 -->

- apiserver
- scheduler
- dag-processor
- worker
- triggerer
- Flower
- StatsD
- DB/broker/auth wiring

###### Out of Scope
<!-- core-payload-level:5 -->

- 개별 DAG 비즈니스 로직
- 외부 소스 인프라

###### Structure
<!-- core-payload-level:4 -->

```text
airflow/
├── Dockerfile
├── Dockerfile.dockerignore
├── connection_uri.py
├── constraints-upstream-*.txt
├── docker-compose.yml
├── config/
├── workloads/
└── README.md
```

개별 배치 소스는 [workloads/](workloads/README.md)에서 탐색합니다.

###### Current Implementation Notes
<!-- core-payload-level:4 -->

- base: [Dockerfile declaration](Dockerfile)
- image: [declared runtime image](../../tech-stack.versions.json)
- Python 선택: [Dockerfile](Dockerfile)의 `PYTHON_VERSION`은 base image의 `-python` variant와 constraints를 함께 선택합니다. 빌드에서 interpreter·core·provider의 실제 버전과 `pip check`를 검사합니다.
- provider: `apache-airflow-providers-keycloak`, [Dockerfile](Dockerfile)에 고정됨
- auth manager:
  `airflow.providers.keycloak.auth_manager.keycloak_auth_manager.KeycloakAuthManager`
- client: `home-airflow`
- realm: `hy-home.realm`
- client secret: Docker Secret
- Airflow internal JWT secret: Docker Secret
- API base URL: `https://airflow.${DEFAULT_URL}`
- local CA: certifi + 마운트된 mkcert root
- API server: `--proxy-headers`
- trusted proxy: [docker-compose.yml](docker-compose.yml)의 `FORWARDED_ALLOW_IPS`에 선언됨 (`edge_net`)
- Airflow route:
  `traefik.http.routers.airflow.middlewares: gateway-standard-chain@file`
- OAuth2 Proxy ForwardAuth: **Airflow에는 적용되지 않음**

###### Token Boundary
<!-- core-payload-level:5 -->

Keycloak token:

- OIDC login
- Authorization Services

Airflow internal JWT:

- application session/API
- `airflow_api_jwt_secret`

두 토큰은 별개입니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `https://airflow.${DEFAULT_URL}` UI/API(`${AIRFLOW_PORT:-8080}`) | `airflow-apiserver` | 이 README는 소비자를 기록하지 않는다. | `KeycloakAuthManager`(`home-airflow`, `hy-home.realm`)와 `gateway-standard-chain@file`; ForwardAuth는 적용하지 않는다. | endpoint matrix로 authentication과 authorization 실패를 구분하고 callback 403은 `_oauth_state`를 확인한다. |
| 헬스 `/api/v2/monitor/health` | `airflow-apiserver` | 이 README는 소비자를 기록하지 않는다. | API listener와 같은 `${AIRFLOW_PORT:-8080}`을 쓴다. | RUN-0050 런북을 따른다. |
| Keycloak OIDC login·Authorization Services | Keycloak | Airflow | realm role `Viewer`~`SuperAdmin`이 필요하며 Keycloak token과 Airflow 내부 JWT는 별개다. | `invalid_scope`는 Authorization bootstrap, role 404는 필수 realm role을 확인한다. |
| MNG DB `mng-pg`(`${POSTGRES_PORT:-5432}`) | `mng-pg` | Airflow role 서비스 | Airflow 메타데이터 DB로 쓰인다. | DB migration 문제는 동일 이미지에서 `airflow db migrate`를 실행한다. |
| broker `mng-valkey`(`${VALKEY_PORT:-6379}`) | `mng-valkey` | Airflow CeleryExecutor | `AIRFLOW_VALKEY_HOST`/`AIRFLOW_VALKEY_SECRET`의 기본 `mng-valkey`·`mng_valkey_airflow_password`(사용자 `airflow`)와 rollback `mng_valkey_password`(default 사용자)만 허용한다. | `connection_uri.py`가 다른 조합을 거부한다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

호스트로 게시하는 포트 선언이 없다. 연결 네트워크는 `airflow_net`, `dev_data_net`, `edge_net`, `flower_ingress_net`, `mng_data_net`, `object_net`, `obs_net`이다. (출처: `infra/07-workflow/airflow/docker-compose.yml`의 `airflow-apiserver`, `airflow-scheduler`, `airflow-dag-processor`, `airflow-worker`, `airflow-triggerer`, `airflow-init`, `flower`, `airflow-statsd-exporter` 서비스)

###### Keycloak Bootstrap
<!-- core-payload-level:4 -->

Required realm roles:

```text
Viewer
User
Op
Admin
SuperAdmin
```

```bash
docker compose exec airflow-apiserver   airflow keycloak-auth-manager create-all     --username keycloak_admin     --user-realm master     --password
```

기존 non-team 구성에서 provider 0.9.0으로 업그레이드한 이후: <!-- runtime-version-exception: migration — permission migration is required when crossing this provider boundary -->

```bash
docker compose exec airflow-apiserver   airflow keycloak-auth-manager create-permissions     --username keycloak_admin     --user-realm master     --password
```

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

| Category | Technology | Version |
| --- | --- | --- |
| Airflow | Apache Airflow | declared version |
| Keycloak Provider | apache-airflow-providers-keycloak | declared version |
| Executor | CeleryExecutor | 분산 실행 |
| Broker | Valkey | 공유 `mng-valkey`, `airflow` 이름 계정 |
| DB | PostgreSQL | 관리용 DB |

##### Selected Start

###### Usage
<!-- core-payload-level:4 -->

1. Airflow guide/policy/runbook 확인.
2. DAG lifecycle guide 확인.
3. auth route는 gateway-only 유지.
4. secret 원문을 로그/문서에 기록하지 않는다.
5. provider upgrade 시 Keycloak permission migration 검토.
6. failure는 endpoint matrix로 authentication vs authorization을 구분.

###### Available Scripts
<!-- core-payload-level:4 -->

```bash
HYHOME_COMPOSE_PROFILES='workflow dev' bash scripts/validation/validate-docker-compose.sh
bash scripts/hardening/check-all-hardening.sh 07-workflow
docker compose exec airflow-apiserver airflow db check
docker compose exec airflow-apiserver airflow dags list
```

#### Checks

##### Readiness

루트에서 `HYHOME_COMPOSE_PROFILES`를 지정해 `scripts/validation/validate-docker-compose.sh`로 구성을 검증한다. 개별 leaf Compose는 루트 network와 secret 선언에 의존하므로 leaf 단독으로 검증하지 않는다(`infra/README.md` 참조).

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

이 서비스의 런북은 다음과 같다.

- RUN-0050: `docs/05.operations/03.runbooks/08.workflows-and-automation/0050-airflow.md`

###### Related Documents
<!-- core-payload-level:4 -->

- [운영 문서 탐색](../../../docs/05.operations/README.md)
- [Guide 탐색](../../../docs/05.operations/01.guides/08.workflows-and-automation/README.md)
- [Policy 탐색](../../../docs/05.operations/02.policies/08.workflows-and-automation/README.md)
- [Runbook 탐색](../../../docs/05.operations/03.runbooks/08.workflows-and-automation/README.md)
- [Incident 탐색](../../../docs/05.operations/04.incidents/2026/README.md)

런타임 고정 값은 Compose/Dockerfile 선언이 소유하고 [파생된 Compose 이미지 프로젝션](../../tech-stack.versions.json)으로 드리프트를 검증합니다.

###### Service Readiness
<!-- core-payload-level:4 -->

| Field | Evidence |
| --- | --- |
| API | `airflow-apiserver` |
| Auth | Keycloak Auth Manager |
| DB | `mng-pg` |
| Broker | `mng-valkey` |
| Secret | DB/Fernet/JWT/Keycloak client |
| Health | `/api/v2/monitor/health` |
| Port contract | API listener·execution API URL·health·Traefik은 `${AIRFLOW_PORT:-8080}`; MNG DB는 `${POSTGRES_PORT:-5432}`; 공유 broker는 `${VALKEY_PORT:-6379}` |

Broker 계정은 `mng-valkey`의 `airflow` ACL 역할입니다. Kombu
`global_keyprefix`(`AIRFLOW__CELERY_BROKER_TRANSPORT_OPTIONS__GLOBAL_KEYPREFIX=airflow:`)가
모든 key와 channel에 `airflow:`를 붙이고, 역할은 그 접두사와 DB 0, Celery가 쓰는 명령만
허용합니다. 접두사를 바꾸면 대기 중인 메시지가 남으므로 queue를 비운 뒤 바꿉니다. 전용
broker는 PROD-ADR-0022로 제거되어 지원하지 않습니다.

###### SEC01 업데이트 검증 경계
<!-- core-payload-level:5 -->

2026-11-27 공식 [Airflow release](https://github.com/apache/airflow/releases/tag/3.4.0)와 <!-- runtime-version-exception: compatibility — immutable source evidence reference; Compose/Dockerfile owns the deployment pin -->
[Keycloak provider PyPI](https://pypi.org/project/apache-airflow-providers-keycloak/0.13.0/)를 조회했습니다. <!-- runtime-version-exception: compatibility — immutable source evidence reference; Compose/Dockerfile owns the deployment pin -->
Compose의 모든 Airflow role은 같은 core·Python·provider build args와 로컬 이미지 태그를 사용합니다.
base의 OCI index digest는 Dockerfile이 소유하며 실제 배포 digest와 구별합니다.

[보존된 upstream constraints](constraints-upstream-3.4.0-python3.13.txt)는 <!-- runtime-version-exception: compatibility — immutable source evidence reference; Compose/Dockerfile owns the deployment pin -->
[공식 Python constraints](https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.13.txt)의 <!-- runtime-version-exception: compatibility — immutable source evidence reference; Compose/Dockerfile owns the deployment pin -->
원문입니다. upstream Keycloak·common-compat·Celery pin과 최신 직접 provider의 차이는 Dockerfile에 명시한 overlay로 해결합니다.
다른 pin은 보존하며 의존성을 정상 해석합니다. resolver나 `pip check` 실패는 업데이트 장애입니다.
런타임 `_PIP_ADDITIONAL_REQUIREMENTS`를 Compose에서 전달하지 않습니다. 추가 의존성은 이미지에서 검증해야 합니다.

UNIT의 build-input 정합 시험과 ISOLATED 후보 빌드를 HOME 적용 성공으로 해석하지 않습니다.
HOME cookie/bearer·logout·Keycloak 권한 이행·Celery 취소·scheduler fork/OTel·중립 DAG 실행은 NOT_RUN입니다.
현재 OTel 제한은 기존 장애 완화로 유지하며 수정 완료로 기록하지 않습니다.
SEC01 담당자는 2026-10-17까지 이 항목을 다음 검증 대상으로 확인해야 합니다.

HOME 전환 전 MNG DB, DAG·plugin·config, Fernet/JWT와 독립 복구 경계의 백업을 확인하고
후보 이미지에서 DB migration을 시험합니다. rollback은 사전 DB/파일 백업을 이전 검증 이미지의
빈 환경에 복원하는 절차이며 이미지 태그만 낮추는 방식은 허용하지 않습니다.
15분 중단 한도와 실제 복원은 NOT_RUN이고 총괄 통합 순서 확인 후 수행합니다.

이번 후보 검증은 `HYHOME_WORKFLOW_REHEARSAL=1 python3 -m unittest
tests.validation.test_workflow_version_bundle`로 수행했습니다. 2026-10-10 UNIT 5건과
ISOLATED 3건이 PASS(EXIT 0)였습니다. 시험 입력은 위 소스·Compose·constraints·두 n8n
Dockerfile·n8n Compose·시험 파일의 경로순 내용 SHA-256
`26e926e1bb82fd085ef1a6844b7d967315f5e76206cd36c79d8fca22556a73cf`입니다.

Airflow 후보를 네트워크·호스트 mount 없이 실행해 실제 interpreter/core/direct provider,
`pip check`, auth manager/Celery import를 확인했습니다. 다른 client의 credential grant와
기본 비활성인 JWT federation client를 거부하는 검사는 설치한 provider에서 수행했지만
exchange와 crypto는 mock을 사용했습니다. 실제 Keycloak login·token 검증으로 기록하지 않습니다.
linux/amd64 후보 manifest는
`sha256:c9096805e76159e0b18d55a5e357b1958894c291ebf88e9af2a497de208f227e`이고
서명·SBOM·scan·HOME rollout·DB 복원은 NOT_RUN입니다.

독립 검토 후 후보 실행 경계를 보완했습니다. 변경된 digest·다른 architecture·다른 OS는
container 생성 전에 거부합니다. native 시험은 mutable tag로 실행하지 않고 기록한 로컬
OCI index를 `--platform linux/amd64`로 inspect하여 위 platform manifest와 OS/architecture를
대조한 다음 같은 immutable index를 `--pull never`로 실행합니다. index와 platform manifest는
서로 다른 식별자입니다. 보완 후 같은 opt-in 명령은 8건 PASS(EXIT 0, 40.474초)였습니다.

Dockerfile lint에서 pipeline shell의 명시 선언 누락을 확인해 upstream의
`/bin/bash`와 `pipefail`·`errexit`·`nounset`·`nolog` 옵션을 그대로 선언했습니다.
이 변경으로 Airflow 후보를 다시 빌드하고 새 immutable OCI index
`sha256:8c139dddc7fcb484970340045848ae9f4d8d09f5b5444762e96f5b80504886f2`가
선택하는 위 manifest에서 전체 8건을 새로 실행했습니다. 이전 후보의 시험 결과나 scan을
새 digest의 증거로 재사용하지 않습니다. 새 digest의 서명·SBOM·scan은 NOT_RUN입니다.

###### 독립 게시 워크로드의 native 검증
<!-- core-payload-level:5 -->

고정 캐시 이미지의 import·provider 검사는 ISOLATED 증거입니다. 별도 opt-in Celery
게시·재실행·빈 대상 복원 시험의 첫 전체 실행은 migration 세션의 role 선택 오류로
ERROR였으며 게시·복원 성공 증거는 없습니다. 자동 cleanup FAIL과 후속 정확한 대상의
reconciliation PASS는 별도로 보존합니다. 새 실행은 source 수정과 fresh admission을
다시 확인한 뒤에만 선택합니다. 실행 선택자·자원·capture·
cleanup 조건은 [워크플로 Runbook 탐색](../../../docs/05.operations/03.runbooks/08.workflows-and-automation/README.md)의
RUN-0053, 워크로드 소스는 [manifest pipeline](workloads/manifest-pipeline/README.md)을 따릅니다.
Airflow가 만든 같은 outbox 데이터를 n8n이 소비하는 통합 인계는 아직 검증되지 않았습니다.
후속 전체 실행도 8개 role 기동 뒤 scheduler의 migration 명령에서 ERROR였습니다.
당시 내부 오류 출력을 보존하지 않아 원인은 UNKNOWN입니다. 이 실행의 자동 cleanup
FAIL과 별도 exact reconciliation PASS를 유지하며 새 config 수정이 과거 실패의 원인으로
입증됐다고 해석하지 않습니다. 세 번째 실행은 보호된 진단에서 metadata DB의 pg_hba 규칙
누락 FATAL을 확인했습니다. 자동 cleanup FAIL과 별도 진단·exact reconciliation PASS를
보존하며 새 인증 규칙의 실제 게시·복원 통과는 아직 확인하지 않았습니다.

현재 V6 전체 실행은 worker Python 호출의 PutObject InternalError로 ERROR였습니다.
Seaweed 내부 원인은 UNKNOWN이며 게시 수용·복원 성공 증거는 없습니다. Docker 잔여는
없고 자동 cleanup FAIL은 보호된 진단 보존이며 별도 reconciliation·독립 확인은 그 작업을 맡은 현재 Task가 기록합니다.

###### Troubleshooting
<!-- core-payload-level:4 -->

- config PermissionError -> 공유 볼륨 소유자/런타임 UID 확인
- DB migration -> 동일 이미지에서 `airflow db migrate` 실행
- JWT alg/format -> ForwardAuth 토큰 충돌 확인
- `invalid_scope` -> Keycloak Authorization bootstrap 확인
- role 404 -> 필수 realm role 확인
- callback 403 -> `_oauth_state` 확인
- Pool/DAG/Asset only 403 -> 리소스 authorization 확인

###### Convergence contract
<!-- core-payload-level:5 -->

- Airflow core/StatsD 서비스는 `workflow`/`workflow-airflow`에서 **HOME**입니다. Flower는 2026-11-10 owner 결정(7일간 요청 0건)으로 opt-in `airflow-flower` profile로 옮겼고 HOME이 시작하지 않습니다. Prometheus job `flower`는 `expected_state: "off"`이며 Flower를 시작하면 `on`으로 바꿉니다. 앱별 전용 Valkey는 PROD-ADR-0022 결정 10으로 제거되었습니다.
- Root preflight: `docker compose --profile workflow config --quiet`. Root start: `docker compose --profile workflow up -d airflow-apiserver airflow-scheduler airflow-dag-processor airflow-worker airflow-triggerer airflow-statsd-exporter`.
- Broker는 `mng-valkey`의 `airflow` 이름 계정(`mng_valkey_airflow_password`)이 기본이고 `mng_valkey_password`는 rollback 전용이며, `connection_uri.py`가 다른 조합을 거부합니다.
- 운영 문서는 Runbook Links의 탐색점의 `GDE-0050`, `POL-0050`, `RUN-0050`을 사용합니다. HOME 격리 복구는 미실행입니다.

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
