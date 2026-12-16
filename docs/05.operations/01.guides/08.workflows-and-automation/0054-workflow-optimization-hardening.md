---
title: "07-Workflow Optimization Hardening Usage Guide"
version: "2.1.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "GDE-0054"
parent_ids:
- "POL-0054"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# 07-Workflow Optimization Hardening Usage Guide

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

`07-workflow` 계층의 최적화/하드닝 변경을 적용하는 SRE/플랫폼 운영자, DevOps 엔지니어, workflow 유지보수자.

##### Outcome

이 문서는 `07-workflow` 계층의 최적화/하드닝 변경을 운영자와 개발자가 재현 가능하게 적용하기 위한 가이드다. compose 보안 경계, health 기반 startup 계약, n8n 이미지 하드닝, 검증 절차를 제공한다.

**대상**

- SRE / Platform Operator
- DevOps Engineer
- Workflow Maintainer

**목적**

- Airflow/n8n 관리 경로를 gateway+SSO 정책에 정렬한다.
- startup 안정성을 높이고 장애 전파를 줄인다.
- workflow 하드닝 회귀를 script/CI로 조기 차단한다.
- 카탈로그 확장 항목의 운영 기준(Airflow/n8n)을 문서화한다.

###### Boundaries
<!-- core-payload-level:4 -->

- Declared parent: [07-Workflow Optimization Hardening Operations Policy](../../02.policies/08.workflows-and-automation/0054-workflow-optimization-hardening.md) (`POL-0054`)
- Governing authority: [07-Workflow Optimization Hardening Operations Policy](../../02.policies/08.workflows-and-automation/0054-workflow-optimization-hardening.md)
- Subject peers: [Policy](../../02.policies/08.workflows-and-automation/0054-workflow-optimization-hardening.md) (`POL-0054`), [Runbook](../../03.runbooks/08.workflows-and-automation/0054-workflow-optimization-hardening.md) (`RUN-0054`)

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.

#### Prerequisites

##### Environment

이 가이드가 전제하는 환경과 개념은 아래와 같다.

###### 사전 조건
<!-- core-payload-level:4 -->

- Docker / Docker Compose 실행 환경
- Traefik middleware(`gateway-standard-chain`, `sso-errors`, `sso-auth`) 준비

###### 현재 실행 구조와 상태 흐름
<!-- core-payload-level:4 -->

- **Airflow**: `CeleryExecutor`를 쓴다. `airflow-apiserver`, `airflow-scheduler`, `airflow-dag-processor`, `airflow-worker`, `airflow-triggerer`, 일회성 `airflow-init`, `airflow-statsd-exporter`는 `workflow`/`workflow-airflow` profile이다. `flower`는 opt-in `airflow-flower` profile에만 속하며 `workflow`가 선택하지 않는다.
- **n8n**: `n8n`(main), `n8n-worker`, `n8n-task-runner-worker`는 `workflow`/`workflow-n8n` profile이며 `EXECUTIONS_MODE: queue`와 `N8N_RUNNERS_MODE: external`로 동작한다. Task runner는 worker가 `n8n_worker_runner_net`의 `10.250.23.2`에 연 runner broker에만 붙고 worker healthy 이후 시작한다. main은 runner broker를 열지 않는다.
- **별도 profile**: Assistant code sandbox(`n8n-sandbox-certs`, `n8n-sandbox-api`, `n8n-sandbox-runner-1`)는 `n8n-sandbox`, Hermes 보고서 Gateway `blog-ingestion`은 `blog-ingestion` capability profile이다. `blog-ingestion`은 `n8n_blog_ingest_net`(n8n-worker), `blog_export_net`(Traefik), `blog_ingestion_metrics_net`(Prometheus)에만 붙는다.
- **Broker**: 두 엔진 모두 `${AIRFLOW_VALKEY_HOST:-mng-valkey}`, `${N8N_VALKEY_HOST:-mng-valkey}`로 공유 `mng-valkey`를 쓴다. Compose에는 앱별 Valkey 서비스나 `dedicated-valkey` profile이 없으며 이를 다시 만들지 않는다. OAuth2 Proxy 세션도 `mng-valkey`에 있으므로 `mng-valkey` 중단은 두 엔진의 대기 작업을 함께 멈추고 Flower 앞단 ForwardAuth의 세션 저장소에도 영향을 준다.
- **Metadata와 복구 권위**: Airflow metadata와 Celery result backend는 `mng-pg`의 Airflow DB, n8n 실행·credential metadata는 `POSTGRES_MNG_HOSTNAME`(예시 기본값 `mng-pg`)의 n8n DB에 있다. 영속 복구 권위는 PostgreSQL metadata와 각 앱의 암호화 키(`airflow_fernet_key`, `n8n_encryption_key`)다. Valkey queue는 진행 중 작업 조율일 뿐 복구 기록이 아니다.
- **인증 경계**: Airflow는 native Keycloak Auth Manager, n8n은 자체 로그인, Flower는 ForwardAuth를 쓴다(Step 2).
- **목적 구분**: Airflow DAG와 n8n workflow는 사용자 제품 자동화다. agent의 native 병렬 실행과 목적이 다르므로 서로 대체하지 않는다. `n8n-sandbox`는 n8n 제품의 code sandbox이므로 agent 실행 환경이 아니라는 이유로 제거하지 않는다.

##### Authority

- `infra/07-workflow` 수정 권한

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 정적 구성 점검: Common Checks의 Compose 검증 실행 (service-local compose는 root network/secrets context 없이 단독 `config` 대상으로 쓰지 않음) | 문서에 기록 없음 | 변경과 복구는 `RUN-0054`로 넘긴다 |
| 2 | Gateway/SSO 경계 정렬: Airflow는 `gateway-standard-chain@file`과 native Keycloak SSO, Flower는 `gateway-standard-chain@file,sso-errors@file,sso-auth@file`, n8n은 `gateway-standard-chain@file`만 사용하도록 확인 | 문서에 기록 없음 | 변경/복구는 `RUN-0054`로 넘긴다 |
| 3 | Health 기반 의존성 강화: shared `mng-valkey` broker dependency 경계 문서화, n8n worker/task-runner healthcheck와 task-runner dependency gating 확인 | 문서에 기록 없음 | 변경과 복구는 `RUN-0054`로 넘긴다 |
| 4 | n8n 이미지 하드닝 확인: custom image 사용, 선택된 Dockerfile의 `USER`와 entrypoint guard 확인 | 문서에 기록 없음 | 변경과 복구는 `RUN-0054`로 넘긴다 |
| 5 | 기준선 검증 실행: hardening, template, traceability 검사 | 문서에 기록 없음 | 변경과 복구는 `RUN-0054`로 넘긴다 |
| 6 | 카탈로그 확장 운영 기준 반영: Airflow DAG quality gate/worker autoscale, n8n Git backup/OpenBao credential 기준을 정책 문서에 반영하고 미구현 workflow service 문서를 active operations chain에서 제거 | 문서에 기록 없음 | 변경과 복구는 `RUN-0054`로 넘긴다 |

###### Actions
<!-- core-payload-level:4 -->

정상 사용과 확인 절차는 아래 항목을 따른다.

###### 사용 절차
<!-- core-payload-level:4 -->

1. 정적 구성 점검
   - 아래 `Expected Results`의 Compose 검증을 실행한다.
   - service-local compose 파일은 root network/secrets context 없이 단독 `config` 대상으로 쓰지 않는다.
2. Gateway/SSO 경계 정렬
   - Airflow는 `gateway-standard-chain@file`과 native Keycloak SSO를 사용한다. Flower는 `gateway-standard-chain@file,sso-errors@file,sso-auth@file`를 사용하고 n8n은 자체 로그인만 쓰므로 `gateway-standard-chain@file`만 사용한다(owner 결정 2026-11-09). 변경·복구는 RUN-0054로 넘긴다.
3. Health 기반 의존성 강화
   - shared `mng-valkey` broker dependency를 사용한다는 경계를 문서화한다.
   - n8n worker/task-runner healthcheck와 task-runner dependency gating을 확인한다.
4. n8n 이미지 하드닝 확인
   - compose가 custom image([hyhome/n8n image declaration](../../../../infra/07-workflow/n8n/docker-compose.yml))를 사용하도록 확인한다.
   - Compose가 선택한 dev.Dockerfile(`USER node`) 또는 Dockerfile(`USER 1000`)와 각각의 entrypoint guard를 확인한다. 두 entrypoint는 같은 내용이며 지원 broker 조합(host·username·secret·DB)과 선택된 secret 파일을 검사한다; [n8n Guide](0053-n8n.md#build-readiness-and-runner-boundary)를 따른다.
5. 기준선 검증 실행
   - 아래 `Expected Results`의 hardening·template·traceability 검사를 실행한다.
6. 카탈로그 확장 운영 기준 반영
   - Airflow DAG quality gate와 worker autoscale 기준을 정책 문서에 반영한다.
   - n8n workflow Git backup/OpenBao credential 기준을 정책 문서에 반영한다.
   - 미구현 workflow service 문서는 active operations chain에서 제거한다.

###### Exceptions
<!-- core-payload-level:4 -->

예외와 제한 사항은 아래 항목에 정리한다.

###### Static gate boundary
<!-- core-payload-level:4 -->

정적 게이트의 한계는 [정책의 Static gate boundary](../../02.policies/08.workflows-and-automation/0054-workflow-optimization-hardening.md#static-gate-boundary)를 따른다.

##### Expected Results

확인 항목과 기대 결과는 아래와 같다.

###### Common Checks
<!-- core-payload-level:4 -->

- `HYHOME_COMPOSE_PROFILES=workflow bash scripts/validation/validate-docker-compose.sh`
- `HYHOME_COMPOSE_PROFILES='workflow dev' bash scripts/validation/validate-docker-compose.sh`
- `bash scripts/hardening/check-all-hardening.sh 07-workflow`
- `bash scripts/validation/check-template-security-baseline.sh`
- `python3 scripts/validation/check-document-links.py --mode traceability`

#### Troubleshooting

##### Symptoms

- 일부 라우터에만 SSO 체인을 적용하는 실수
- worker/task-runner healthcheck 없이 startup 불안정을 방치하는 실수
- n8n custom image를 compose에서 사용하지 않아 hardening drift가 생기는 실수
- 카탈로그 확장 항목을 문서만 기록하고 task로 분해하지 않는 실수

###### Runbook Handoff
<!-- core-payload-level:4 -->

반복 실행 절차, 장애 대응, rollback 또는 escalation 기준은 [recovery runbook](../../03.runbooks/08.workflows-and-automation/0054-workflow-optimization-hardening.md)을 따른다.

- [Operations index](../../README.md)
- [Operations policy](../../02.policies/08.workflows-and-automation/0054-workflow-optimization-hardening.md)
- [Recovery runbook](../../03.runbooks/08.workflows-and-automation/0054-workflow-optimization-hardening.md)

##### Next Action

증상이 계속되거나 점검 결과가 기대와 다르면 [RUN-0054](../../03.runbooks/08.workflows-and-automation/0054-workflow-optimization-hardening.md)의 진단, 재시작, rollback, escalation 기준을 따른다.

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
