---
title: "Airflow Usage Guide"
version: "2.1.1"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "GDE-0050"
parent_ids:
- "POL-0050"
implementation_services:
  infra/07-workflow/airflow/docker-compose.yml:
  - airflow-apiserver
  - airflow-dag-processor
  - airflow-init
  - airflow-scheduler
  - airflow-statsd-exporter
  - airflow-triggerer
  - airflow-worker
  - flower
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# Airflow Usage Guide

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

Airflow(CeleryExecutor) 구조와 UI/모니터링 접근을 이해하려는 개발자(DAG 개발/통합), 서버 상태와 자원을 관리하는 운영자, 스케줄링 환경을 분석하는 AI agent.

##### Outcome

이 문서는 `hy-home.docker` 플랫폼의 Apache Airflow 시스템에 대한 가이드다. 현재 구현은 Airflow, `airflow-apiserver`, `airflow-scheduler`, `airflow-dag-processor`, `airflow-worker`, `airflow-triggerer`, `flower`, `airflow-statsd-exporter`를 기준으로 한다.

**대상**

- **Developers**: DAG 개발 및 시스템 통합
- **Operators**: 서버 상태 모니터링 및 리소스 관리
- **AI Agents**: 자동화된 스케줄링 환경 분석

**목적**

- Airflow 분산 아키텍처 (CeleryExecutor) 이해
- 웹 UI 및 모니터링 도구 접근 방법 확인
- 기본 개발 환경 설정 및 검증 절차 습득

###### Boundaries
<!-- core-payload-level:4 -->

- Declared parent: [Airflow Operations Policy](../../02.policies/08.workflows-and-automation/0050-airflow.md) (`POL-0050`)
- Governing authority: [Airflow Operations Policy](../../02.policies/08.workflows-and-automation/0050-airflow.md)
- Subject peers: [Policy](../../02.policies/08.workflows-and-automation/0050-airflow.md) (`POL-0050`), [Runbook](../../03.runbooks/08.workflows-and-automation/0050-airflow.md) (`RUN-0050`)

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.

#### Prerequisites

##### Environment

Airflow의 Celery broker는 공유 `mng-valkey`다. 앱별 전용 Valkey와 exporter는 PROD-ADR-0022 결정 10으로 제거되었고, `mng-valkey-exporter` health로 broker readiness를 대신하지 않는다.

###### 사전 조건
<!-- core-payload-level:4 -->

- **Docker/Compose**: 로컬 실행 환경
- **Network**: `airflow_net`과 `mng_data_net`; `airflow-apiserver`는 `edge_net`, `flower`는 `flower_ingress_net`과 `obs_net`에도 연결된다

###### Service readiness and build selection
<!-- core-payload-level:4 -->

로컬 Airflow build를 공유하는 서비스는 `airflow-apiserver`, `airflow-scheduler`, `airflow-dag-processor`, `airflow-worker`, `airflow-triggerer`, `airflow-init`, `flower` 7개다. HOME은 별도 이미지인 `airflow-statsd-exporter`를 포함한 7개(일회성 init 포함)이고 `flower`는 opt-in이다.

| Identity | 정상 역할과 기대 신호 | 상태·준비 상태의 한계 |
| --- | --- | --- |
| `airflow-apiserver` | UI/API와 Keycloak 네이티브 로그인, `/api/v2/monitor/health`의 구성 요소별 JSON 상태 | HTTP 200은 상태 조회의 성공만 뜻하므로 응답 본문의 DB·scheduler 상태를 확인한다. |
| `airflow-scheduler` | DAG 실행 예약과 선언된 scheduler 상태 서버 | heartbeat만으로 worker의 작업 실행을 입증할 수 없다. |
| `airflow-dag-processor` | 마운트한 DAG 파싱과 `DagProcessorJob` 점검 | 파싱 성공, 예약 처리, 작업의 외부 효과를 구분한다. |
| `airflow-worker` | Celery 작업 실행과 선언된 Celery ping | 공유 로그·DB 메타데이터를 큐·작업 상태와 대조한다. |
| `airflow-triggerer` | 지연 작업 재개와 `TriggererJob` 점검 | 정상 상태여도 대기 중인 외부 이벤트가 완료된 것은 아니다. |
| `airflow-init` | 마이그레이션 가능한 일회성 초기화와 종료 코드 | root로 디렉터리를 만들지만 소유권은 바꾸지 않는다. HTTP 점검이나 사용자 역할 부여는 없고, 자원 점검은 용량을 강제하지 않고 경고한다. |
| `flower` | 프록시 SSO로 보호한 Celery 모니터링 UI와 HTTP 상태 | 모니터링 가용성은 worker 상태와 다르며 독립적인 워크플로 원본 백업을 소유하지 않는다. |
| `airflow-statsd-exporter` | 추적되는 매핑으로 StatsD 이벤트를 수집 지표로 변환 | Compose healthcheck는 `:9102/metrics` 응답만 확인한다. 이벤트 지표는 해당 이벤트가 있어야 생긴다. 매핑은 보존 대상이지만 지표 캐시는 워크플로 이력이 아니다. |

Build context는 저장소 root이고 linked Dockerfile·Compose args를 사용하며 target은 없다. Compose가 서로 다른 base/stage 기본값을 덮어쓴다. `PYTHON_VERSION`은 constraints 파일만 선택하고 interpreter를 고정하지 않는다. Dockerfile은 constraints 기반 의존성과 고정 Keycloak provider를 설치하고 로컬 COPY 없이 upstream entrypoint/CMD를 상속한다. 서비스별 command를 쓰되 init은 entrypoint를 바꾼다. Dockerfile 기본값만 쓰는 직접 build는 Compose build와 달라 별도 조정이 필요하다. 정확한 pin은 소스가 소유한다.

Init 전에 소유자 절차로 host DAG/log/plugin/config의 runtime UID 권한, CA, DB/role과 broker를 준비한다. 공유 DB/broker readiness는 Compose가 보장하지 않는다. Keycloak permission bootstrap은 사용자 역할을 부여하지 않으므로 따로 확인한다. Airflow는 native SSO와 표준 gateway chain을 사용하고 proxy SSO 추가는 이중 인증이 된다. Flower는 proxy SSO를 유지한다.

##### Authority

- **Secrets**: `airflow_keycloak_client_secret`, `airflow_api_jwt_secret` 등 서비스 접근 권한

#### Procedure

##### Steps

###### Actions
<!-- core-payload-level:4 -->

정상 사용과 확인 절차는 아래 항목을 따른다.

###### 사용 절차
<!-- core-payload-level:4 -->

사용 절차는 아래 항목을 따른다.

###### 현재 구현 변경사항
<!-- core-payload-level:5 -->

- Airflow는 [Dockerfile](../../../../infra/07-workflow/airflow/Dockerfile)에 선언된 upstream base와 Python constraints로 Keycloak provider를 포함한 로컬 이미지를 빌드한다. 실행 image tag는 [Compose](../../../../infra/07-workflow/airflow/docker-compose.yml)에서 확인한다.
- 인증 manager는
  `airflow.providers.keycloak.auth_manager.keycloak_auth_manager.KeycloakAuthManager`다.
  `AIRFLOW_KEYCLOAK_CLIENT_ID`, `KEYCLOAK_REALM`, `KEYCLOAK_URL`은 환경 설정으로,
  client secret은 기본적으로 `airflow_keycloak_client_secret` Docker Secret에서 읽는다.
  `AIRFLOW_CLIENT_SECRET_FILE`을 `/run/openbao/airflow` 아래 경로로 설정하면 API server가
  OpenBao Agent 출력(`${DEFAULT_SECURITY_DIR}/openbao/out/airflow`, 읽기 전용 bind)을 읽는다.
  이 host 디렉터리가 없으면 API server는 시작하지 않는다.
- API server는 시작 전에 시스템 CA와 `${DEFAULT_CERT_DIR}/rootCA.pem`을 합쳐
  임시 CA bundle을 만들고 `airflow api-server --proxy-headers`로 실행한다.
  Forwarded header 신뢰 범위는 Traefik 고정 주소 `10.250.1.2`(`edge_net`)로 제한한다.
- Celery broker는 공유 `mng-valkey`다. `AIRFLOW_VALKEY_HOST`와
  `AIRFLOW_VALKEY_SECRET`의 기본값(`mng-valkey`, `mng_valkey_airflow_password`, 계정 `airflow`)과 롤백용 공유 기본 계정 쌍(`mng-valkey`, `mng_valkey_password`)만
  `connection_uri.py`가 허용한다.

###### 시스템 아키텍처 이해
<!-- core-payload-level:5 -->

Airflow는 다음과 같은 분산 컴포넌트로 구성됩니다:

- **Scheduler & DAG Processor**: 작업 예약 및 DAG 파일 해석 (독립 실행으로 안정성 확보)
- **Celery Workers**: 실제 태스크가 실행되는 동적 확장 노드
- **Valkey Broker**: 스케줄러와 워커 간의 메시지 교환. 공유 `mng-valkey`를 쓴다(위 `현재 구현 변경사항`의 broker 항목).
- **API Server**: UI 및 외부 통합을 위한 `airflow-apiserver` 엔드포인트

로그인 흐름은 `airflow.${DEFAULT_URL}`에서 Traefik HTTPS route를 거쳐
Keycloak auth manager가 처리한다. Keycloak client secret이나 JWT secret을
로그, Compose 출력, DAG 코드에 기록하지 않는다.

Keycloak client는 `home-airflow`(기본 `AIRFLOW_KEYCLOAK_CLIENT_ID`)이며 역할 판정은
Keycloak Authorization Services가 한다. Airflow router에는 `gateway-standard-chain@file`만
적용한다. Airflow 내부 API JWT(`airflow_api_jwt_secret`, issuer `airflow`)는 Keycloak access
token과 별개다. 실행 흐름은 다음과 같다.

```text
Browser -> Traefik TLS -> airflow-apiserver -> Keycloak OIDC + Authorization Services
Browser -> Traefik ForwardAuth chain -> flower (airflow-flower profile)
DAG files -> dag-processor / scheduler -> Celery broker(mng-valkey) -> airflow-worker -> metadata(mng-pg)
```

`mng-valkey`는 n8n queue와 OAuth2 Proxy 세션도 함께 쓰므로 그 중단은 Airflow와 n8n의
대기 작업을 함께 멈춘다. 복구 권위는 PostgreSQL metadata와 Fernet key이며 queue가 아니다.

###### UI 접근 및 모니터링
<!-- core-payload-level:5 -->

- **Main UI**: `https://airflow.${DEFAULT_URL}` (작업 모니터링, 로그 확인)
- **Flower Dashboard**: `https://flower.${DEFAULT_URL}` (Celery 워커 부하 상태 확인; 2026-11-10부터 opt-in `airflow-flower` profile이며 HOME이 시작하지 않음)
- **Metrics**: Prometheus/Grafana를 통해 StatsD 지표 확인 가능

###### 개발 환경 검증
<!-- core-payload-level:5 -->

새로운 DAG를 추가하기 전에 다음 명령으로 시스템 상태를 확인합니다:

```bash

# workflow root compose static validation
HYHOME_COMPOSE_PROFILES='workflow dev' bash scripts/validation/validate-docker-compose.sh

# DAG 목록 로드 확인
docker compose --profile workflow-airflow exec airflow-apiserver airflow dags list
```

###### Source-backed operating contract
<!-- core-payload-level:4 -->

- **Purpose/classification**: Airflow 코어 7개 서비스(일회성 init 포함, `flower`는 opt-in)는 owner-confirmed `HOME` orchestration capability다.
- **Profiles/source**: 코어는 `workflow`/`workflow-airflow`; authoritative source는 [Compose](../../../../infra/07-workflow/airflow/docker-compose.yml)와 [Dockerfile](../../../../infra/07-workflow/airflow/Dockerfile)이다.
- **상태 흐름**: DAG는 `dags` mount를 통해 들어온다. scheduler/processor는 PostgreSQL database `airflow`에 기준이 되는 metadata를 영속 저장하며 이 database는 `mng-pg`에 있다. Celery message는 공유 `mng-valkey`를 거치며 worker는 task log를 `airflow-logs`에 쓴다. queue 내용은 처리 중인 작업을 조율하는 상태이며 영속 workflow 기록이 아니다.
- **secret·환경 설정**: `airflow_db_password`, `airflow_fernet_key`, `airflow_api_jwt_secret`, `airflow_keycloak_client_secret`과 `mng_valkey_airflow_password`를 보존한다. Fernet key는 암호화된 Connections와 분리하여 복구할 수 없다.
- **의존성·보안**: `mng-pg`, `mng-valkey`, Keycloak, Traefik, root CA와 `airflow_net`·`mng_data_net`이 준비되어야 한다. native Keycloak Auth Manager가 Airflow UI를 보호하고 Flower는 gateway auth chain을 사용한다. 내부 scheduler, worker, broker 또는 database port를 노출하지 않는다.
- **영속성·자원**: PostgreSQL metadata와 `airflow-dags`, `airflow-logs`, `airflow-plugins`, `airflow-config`가 복구 세트를 이룬다. Compose CPU/memory 값은 source limit이며 측정된 여유 용량이 아니다. 관찰된 scheduler/worker/DB/broker 부하를 근거로만 규모를 조정한다.
- **정상 사용·수명 주기**: 저장소 root에서 `docker compose --profile workflow config --quiet`를 사용한 뒤, 대상별 기동과 upgrade는 [RUN-0050](../../03.runbooks/08.workflows-and-automation/0050-airflow.md)을 따른다. workflow 전체를 시작하면 n8n과 migration을 수행할 수 있는 초기화도 실행될 수 있다. pause/drain, 일관된 DB/artifact/key backup, migration, canary와 재개 결정은 Runbook이 소유한다.
- **공식 문서·license**: [Airflow database 설정](https://airflow.apache.org/docs/apache-airflow/stable/howto/set-up-database.html), [Connections/Fernet 지침](https://airflow.apache.org/docs/apache-airflow/stable/howto/connection.html), [권장 운영 방식](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html)을 따른다. Apache Airflow에는 Apache-2.0 license가 적용된다.

###### Exceptions
<!-- core-payload-level:4 -->

공유 DB/broker readiness를 Compose가 보장하지 않는 한계는 Environment의 `Service readiness and build selection`에 기술되어 있다.

##### Expected Results

확인 항목과 기대 결과는 아래와 같다.

###### Common Checks
<!-- core-payload-level:4 -->

- `HYHOME_COMPOSE_PROFILES='workflow dev' bash scripts/validation/validate-docker-compose.sh`
- `bash scripts/hardening/check-all-hardening.sh 07-workflow`
- Runtime이 실행 중이면 `docker compose --profile workflow-airflow exec airflow-apiserver airflow dags list`

#### Troubleshooting

##### Symptoms

- **Scheduler Heavy Load**: DAG 파일 내에서 DB 쿼리나 파일 시스템 접근을 직접 수행하면 스케줄러 성능이 저하됩니다.
- **Worker Timeout**: 리소스 부족으로 워커가 종료되면 태스크가 `Queued` 상태로 멈출 수 있습니다.
- **XCom Abuse**: XCom은 작은 데이터 교환용입니다. 대용량 데이터는 S3(SeaweedFS) 등 외부 저장소를 사용하십시오.

###### Runbook Handoff
<!-- core-payload-level:4 -->

반복 실행 절차, 장애 대응, rollback 또는 escalation 기준은 [recovery runbook](../../03.runbooks/08.workflows-and-automation/0050-airflow.md)을 따른다.

- [Operations index](../../README.md)
- [Operations policy](../../02.policies/08.workflows-and-automation/0050-airflow.md)
- [Recovery runbook](../../03.runbooks/08.workflows-and-automation/0050-airflow.md)

##### Next Action

증상이 계속되거나 점검 결과가 기대와 다르면 [RUN-0050](../../03.runbooks/08.workflows-and-automation/0050-airflow.md)의 진단, 재시작, rollback, escalation 기준을 따른다. pause/drain, 일관된 백업, migration, canary와 재개 결정도 Runbook이 소유한다.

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
