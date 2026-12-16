---
title: "07-Workflow Optimization Hardening Runbook"
version: "2.1.0"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "RUN-0054"
parent_ids:
- "GDE-0054"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# 07-Workflow Optimization Hardening Runbook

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

이 런북은 `07-workflow` 하드닝 항목에서 발생하는 회귀를 즉시 복구하기 위한 실행 절차를 제공한다. gateway/SSO 체인 누락, health dependency 회귀, n8n image/entrypoint drift, CI 게이트 실패를 중심으로 점검/복구한다.

- workflow 관리 경로 보안과 startup 안정성 기준을 빠르게 복구한다.
- compose/script/CI 회귀를 표준 절차로 차단한다.

- `infrastructure-hardening` CI가 실패할 때
- Airflow/Flower/n8n 경로 접근 정책이 비정상일 때
- Airflow worker/scheduler startup이 불안정할 때
- n8n worker/task-runner 재시작 루프가 발생할 때

##### Targets

- Declared parent: [07-Workflow Optimization Hardening Usage Guide](../../01.guides/08.workflows-and-automation/0054-workflow-optimization-hardening.md) (`GDE-0054`)
- Governing authority: [07-Workflow Optimization Hardening Operations Policy](../../02.policies/08.workflows-and-automation/0054-workflow-optimization-hardening.md)
- Subject peers: [Guide](../../01.guides/08.workflows-and-automation/0054-workflow-optimization-hardening.md) (`GDE-0054`), [Policy](../../02.policies/08.workflows-and-automation/0054-workflow-optimization-hardening.md) (`POL-0054`)

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.

- [Operations index](../../README.md)
- [Usage guide](../../01.guides/08.workflows-and-automation/0054-workflow-optimization-hardening.md)
- [Operations policy](../../02.policies/08.workflows-and-automation/0054-workflow-optimization-hardening.md)

#### Preflight

##### Authority

승인·운영자·접근 조건은 아래 항목을 따른다.

###### Execution Boundary
<!-- core-payload-level:4 -->

저장소 root에서 아래의 정확한 service/profile과 기존 container를 선택한다. 변경 전에 승인 대상, source/image, 선행 readiness, 필요한 운영 권한과 부작용 범위를 확인한다. `up`은 dependency/provisioning job을 만들 수 있고 profile은 격리가 아니다. 진단은 기존 container의 `exec`를 사용하고 단순 조회를 위해 client/provisioner를 띄우지 않는다. 재시작은 요청 중단·memory/queue 손실·부작용 반복을 일으킬 수 있으므로 대상 drain/backup 조건을 먼저 충족한다. `restart`는 바뀐 Compose 설정이나 교체된 secret bind를 불러오지 않는다.

Log를 보존하기 전에 payload·credential·header/cookie·private path를 제거하고 명령·시각·상태·제한된 시험 증거만 남긴다. Config rollback은 data/schema 복구가 아니다. 전체 기동·중지는 [cold-start Runbook](../01.common/0098-cold-start-and-reboot.md)의 대상 선택·의존성 확인 절차를 사용한다. 공통 절차는 [백업](../10.platform-and-backup/0021-backup-and-restore.md), [image 변경](../10.platform-and-backup/0086-dependency-version-management.md), [시크릿](../04.security-and-secrets/0085-openbao.md), [계정](../03.identity-and-access/0014-keycloak.md), [gateway·인증서](../02.gateway-and-networking/0013-traefik.md)가 소유한다. 대상이 실제 사용하는 자격 증명·상태에만 적용하며 secret 값은 증거로 요구하지 않는다.

##### Environment

실행 전 확인할 점검은 아래 항목을 따른다.

###### 사전 점검
<!-- core-payload-level:4 -->

- [ ] 실패 항목(middleware, healthcheck, depends_on, image, script, docs) 식별
- [ ] 최근 변경 커밋 및 영향 범위 확인
- [ ] 운영 영향도(스케줄링, 자동화, 큐 지연) 평가

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 복구 단계: workflow compose 정적 구성 점검 (`validate-docker-compose.sh`를 `workflow`와 `workflow dev` profile로 실행) | workflow compose static validation 통과 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | 복구 단계: `check-all-hardening.sh 07-workflow`로 하드닝 기준 점검 | workflow hardening script 실패 0건 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 3 | 복구 단계: 증상별 복구 (middleware 회귀, Airflow startup race, n8n worker/task-runner 이상, n8n image drift) | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 4 | 복구 단계: 재검증 (hardening, template security baseline, traceability 검사) | optimization-hardening 문서 링크/README 인덱스 최신화 확인 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |

실행 절차는 아래 항목을 따른다.

###### 복구 단계
<!-- core-payload-level:4 -->

1. 정적 구성 점검
   - `HYHOME_COMPOSE_PROFILES=workflow bash scripts/validation/validate-docker-compose.sh`
   - `HYHOME_COMPOSE_PROFILES='workflow dev' bash scripts/validation/validate-docker-compose.sh`
   - service-local compose 파일은 root network/secrets context 없이 단독 `config` 대상으로 쓰지 않는다.
2. 하드닝 기준 점검
   - `bash scripts/hardening/check-all-hardening.sh 07-workflow`
3. 증상별 복구
   - middleware 회귀:
     - Airflow의 승인된 native Keycloak SSO와 `gateway-standard-chain@file`을 복원한다. Flower에는 `gateway-standard-chain@file,sso-errors@file,sso-auth@file`을, n8n에는 `gateway-standard-chain@file`만 복원한다(n8n 자체 로그인, owner 결정 2026-11-09). 로그인·권한 검증 전 정상으로 선언하지 않는다.
   - Airflow startup race:
     - shared `mng-valkey` broker 경계와 validation evidence 확인
     - `airflow-init`은 일회성 job이다. scheduler·dag-processor·worker·triggerer·statsd-exporter와 apiserver는 그 정상 종료(`service_completed_successfully`)를 기다리고, worker와 Flower는 추가로 `airflow-apiserver` health를 기다린다. init이 0이 아닌 코드로 끝났으면 daemon healthcheck가 아니라 init 로그와 DB/broker readiness를 먼저 확인한다. init 종료 상태는 daemon health가 아니며 daemon `healthy`는 작업 실행 성공이 아니다.
   - n8n worker/task-runner 이상:
     - healthcheck/depends_on 계약 복원
     - 의존 순서는 `n8n`(main, `/healthz/readiness`) → `n8n-worker`(`10.250.23.2:5679/healthz`의 runner broker) → `n8n-task-runner-worker`(`localhost:5680/healthz`)다. runner가 unhealthy이면 먼저 worker health와 broker listener를, worker가 unhealthy이면 main readiness와 DB·`mng-valkey` 연결을 확인한다. main 전용 runner를 다시 추가해 우회하지 않는다.
   - n8n image drift:
     - compose custom image 설정 복원
     - 선택된 dev.Dockerfile/production Dockerfile의 non-root USER와 matching entrypoint를 복원한다. 두 entrypoint는 지원 broker 조합과 선택된 secret 파일을 검사하지만 broker 인증 성공을 증명하지 않는다; [RUN-0053](0053-n8n.md) preflight를 따른다.
4. 재검증
   - `bash scripts/hardening/check-all-hardening.sh 07-workflow`
   - `bash scripts/validation/check-template-security-baseline.sh`
   - `python3 scripts/validation/check-document-links.py --mode traceability`

###### Static gate boundary
<!-- core-payload-level:4 -->

정적 게이트의 한계는 [정책의 Static gate boundary](../../02.policies/08.workflows-and-automation/0054-workflow-optimization-hardening.md#static-gate-boundary)를 따른다.

##### Stop Conditions

예상 밖 출력, backup 누락, dependency 실패나 승인되지 않은 부작용이면 중단하고 @buenhyden에게 넘긴다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

- [ ] workflow compose static validation 통과
- [ ] workflow hardening script 실패 0건
- [ ] optimization-hardening 문서 링크/README 인덱스 최신화 확인

###### Evidence
<!-- core-payload-level:4 -->

증거 기록은 아래 항목을 따른다.

###### Observability and Evidence Sources
<!-- core-payload-level:4 -->

- **Signals**: CI `infrastructure-hardening`, 컨테이너 상태, 큐 지연, scheduler heartbeat
- **Evidence to Capture**:
  - 변경 전후 hardening check 결과
  - compose config 결과
  - 관련 compose/Dockerfile/docs diff

###### 증거 기록
<!-- core-payload-level:4 -->

- 실행 명령·결과·시각과 운영자 또는 agent 조치를 기록한다.
- 실패 검사, 관찰 증상과 최종 복구·에스컬레이션 상태를 관련 Task/Incident에 남긴다.

##### Unverified Conditions

이 런북에서 아직 관찰되었다고 기록되지 않은 항목과, 이를 확인할 관찰은 다음과 같다.

- 증상별 복구(3단계): 이 문서에는 실행 결과가 기록되어 있지 않다. 복구 후 재검증 3종(hardening, template security baseline, traceability)이 통과해야 한다.
- 정적 게이트가 증명하지 않는 범위: 문서가 POL-0054의 Static gate boundary로 넘긴다. 런타임 broker 인증 성공 등은 별도 관찰이 필요하다.
- CI `infrastructure-hardening` 상태, 큐 지연, scheduler heartbeat: Signals로 나열되어 있으나 관찰 결과가 이 문서에 기록되어 있지 않다.
- 문서 링크/README 인덱스 최신화: 수동 확인 항목이며 결과가 기록되어 있지 않다.

#### Escalation

##### Next Owner

검증 실패, secret 노출 위험, 파괴적 변경 필요 또는 예상 절차와 다른 상태이면 중단하고 @buenhyden에게 넘긴다. 정제된 증거, 시도한 단계와 현재 rollback/recovery 상태를 함께 전달한다.

##### Recovery or Forward Repair

- 이 Runbook에 기록된 복구·rollback 절차와 아래의 `Safe Rollback or Recovery Procedure` 하위 절차만 사용한다.
- 설정 rollback rehearsal은 계획만 있으며 미실행 상태다. 상태 데이터 복구는 `RUN-0050`과 `RUN-0053`이 소유한다. 이 최적화 Runbook으로 DB·암호화 키·큐 복구를 입증하지 않는다.
- 관찰한 장애가 문서화된 절차와 다르면 변경을 중지하고 증거를 보존한 뒤 위 Next Owner에 따라 보고한다.

###### Safe Rollback or Recovery Procedure
<!-- core-payload-level:4 -->

- [ ] 롤백 대상 파일
  - `infra/07-workflow/airflow/docker-compose.yml`
  - `infra/07-workflow/n8n/{docker-compose.yml,Dockerfile,dev.Dockerfile,docker-entrypoint.sh,docker-entrypoint.dev.sh}`
  - `scripts/hardening/check-all-hardening.sh 07-workflow`
  - `.github/workflows/ci-quality.yml`
- [ ] 롤백 후 정적 검증 재실행
- [ ] 정책/가이드/태스크 문서 링크 재확인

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
