---
title: "04-Data Optimization Hardening Runbook"
version: "2.2.1"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "RUN-0030"
parent_ids:
- "GDE-0030"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# 04-Data Optimization Hardening Runbook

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

data tier(`infra/04-data`)의 정적 hardening 점검 절차와 회귀 대응을 다룬다. 서비스 실행과 데이터 복구는 포함하지 않는다.

승인된 정적 진단, 백업 계획 또는 정확히 이 주제에 해당하는 격리 복구에 사용한다.

##### Targets

- Artifact: `RUN-0030`; parent guide: `GDE-0030`.
- 날짜가 기록된 verification record가 실행 사실을 명시하지 않는 한 절차는 계획 상태다.

- [Policy](../../02.policies/05.databases-and-storage/0030-data-optimization-hardening.md)
- [Guide](../../01.guides/05.databases-and-storage/0030-data-optimization-hardening.md)

#### Preflight

##### Authority

실 쓰기, 복원, cutover, 정리, credential 변경은 별도 승인된 task가 필요하다.

대상: 0024/0028/0033/0034/0076/0100의 명명된 data identities. 운영 checkout의 repository root와 승인된 Docker context를 확인한다. static source 점검만 승인된 경우 모든 runtime command는 NOT_RUN이다. raw log, rendered Compose, SQL/문서/벡터 payload, credential URI는 evidence에 붙이지 않고 결과·시간·target·source revision·종료 코드만 요약한다.

기동/정지는 [GDE-0099](../../01.guides/01.common/0099-system-operations.md#selection-and-readiness)와 [POL-0006](../../02.policies/01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary)의 consumer 영향·graceful shutdown 계약을 적용한다. 아래 재기동 예시는 정확한 daemon과 의존성 정상 상태를 owner가 승인했을 때만 사용한다. init/key-generator/provisioning job은 DDL·cluster identity·bucket policy를 변경하므로 routine restart 대상에서 제외한다. `--no-deps`는 이미 준비된 dependency를 유지할 때만 쓰며 최초 provisioning을 대신하지 않는다.

##### Environment

Steps 2번의 `config --quiet` 명령은 렌더링 검증이며, 완전히 치환된 configuration은 지속 evidence에 남기지 않는다(Steps 3번).

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 영향받은 서비스의 현재 root profile을 Compose 파일과 [POL-0078](../../02.policies/01.common/0078-compose-profile-vocabulary.md)에서 식별 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | 각 profile `config --quiet`와 `check-all-hardening.sh 04-data` 실행 | root configuration parse 성공, scoped hardening 성공 | parse 실패는 소유 root include/leaf source/shared template에서 수정, 누락 secret은 secret-management 절차로 복원 |
| 3 | 서비스/profile/네트워크/secret/volume/health check/리소스 제한/port publication 검사 | 문서에 기록 없음 | 완전히 치환된 configuration을 evidence에 남기지 않음 |
| 4 | 소유 policy/runbook의 백업 범위/destination/isolation/검증/rollback 명시 여부 확인 | 정확한 classification/profile 문서화와 명시적 recovery owner | 미검증 runtime 속성을 기록, 불명확하면 escalation |
| 5 | 정확한 diff 검토 후 소유 source만 수정하고 확인 반복 | 문서에 기록 없음 | state-path 충돌 시 ownership 입증 전까지 변경 중단, 데이터 손실/손상 시 쓰기를 중단하고 엔진별 runbook 사용 |

1. 영향받은 서비스와 소유 Compose 파일 및 [POL-0078](../../02.policies/01.common/0078-compose-profile-vocabulary.md)로부터 현재 root
   profile을 식별한다.
2. 저장소 루트에서 관련 명령을 실행한다.

   ```bash
   docker compose --env-file .env.example --profile mng config --quiet
   docker compose --env-file .env.example --profile dev-data config --quiet
   docker compose --env-file .env.example --profile seaweedfs config --quiet
   docker compose --env-file .env.example --profile storage config --quiet
   docker compose --env-file .env.example --profile graph config --quiet
   docker compose --env-file .env.example --profile admin-data config --quiet
   bash scripts/hardening/check-all-hardening.sh 04-data
   ```

3. 서비스, profile, 네트워크, secret 참조, volume, health check, 리소스 제한,
   port publication을 검사한다. 완전히 치환된 configuration을 지속 evidence에
   남기지 않는다.
4. 소유 policy/runbook이 백업 범위, 별도 destination, isolation, 검증, rollback을
   명시하는지 확인한다. 미검증 runtime 속성을 기록한다.
5. 정확한 diff를 검토한다. 소유 source만 수정하고 동일한 확인을 반복한다.

###### Regression response
<!-- core-payload-level:4 -->

parse 실패는 이를 소유한 root include, leaf source 또는 shared template에서
수정한다. 누락된 secret은 secret-management 절차를 통해 복원하며 inline
plaintext로 대체하지 않는다. state-path 충돌이 있으면 ownership이 입증될
때까지 변경을 중단한다.

실제 데이터 손실이나 손상이 발생하면 쓰기를 중단하고 엔진별 runbook을 사용한다.
management PostgreSQL/Valkey [RUN-0028](0028-management-database.md), 개발 DB [RUN-0100](0100-development-database.md), Neo4j [RUN-0033](0033-neo4j.md), RedisInsight 설정 [RUN-0076](0076-redisinsight.md),
LAB 전용 Valkey Cluster [RUN-0022](../15.labs/0022-valkey-cluster.md), 또는 SeaweedFS
[RUN-0024](0024-seaweedfs.md), Qdrant [RUN-0034](../09.ai-and-search/0034-qdrant.md). 이 범용 runbook은 restore shortcut을 제공하지
않는다.

엔진별 복구는 그 엔진이 지원하는 backup·restore 절차와 [POL-0021](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md)을
따른다. healthcheck와 volume 선언은 시작 순서와 state 분리만 주며 복원 가능성을 증명하지 않는다.
같은 host의 replica는 host HA가 아니다. RedisInsight 복구는 자기 연결·설정 metadata만 다루고 대상
엔진 data는 그 엔진 runbook으로 복구한다. `labs/` 아래 독립 LAB은 각자의 LAB runbook이 소유하며
HOME state 경로로 복원하지 않는다. 추가 HA, 생명주기 자동화, failover drill은 엔진마다 구현된 것이
아니므로 이 runbook에서 실행 조건으로 가정하지 않는다.

##### Stop Conditions

Upgrade/config 변경은 declared image/build/entrypoint와 mount를 비교하고 release 호환성·보존된 recovery point를 승인받은 뒤 대상만 적용한다. Git/image rollback은 schema/data/credential rollback이 아니다. 예상 health와 실제 사용자 기능이 다르거나 data/backup/ownership/credential이 불명확하면 중단하고 @buenhyden에게 scope·실패 신호·다음 검토를 전달한다. 실패한 복원 target과 증거는 보존하며 cleanup은 원래 기록한 identity를 확인한 소유 artifact만 별도 승인한다. 새로운 restore executor·client·network를 즉석에서 만들지 않는다.

state-path 충돌이 있으면 ownership이 입증될 때까지 변경을 중단하고, 데이터 손실이나 손상이 발생하면 쓰기를 중단한다(Steps의 Regression response).

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

정적 acceptance 기준은 다음과 같다.

###### Acceptance
<!-- core-payload-level:4 -->

정적 acceptance는 root configuration parse 성공, scoped hardening 성공,
정확한 classification/profile 문서화, 명시적인 recovery owner를 요구한다.
날짜가 기록된 scoped evidence package가 달리 명시하지 않는 한 runtime 상태,
암호화, 용량, restore는 입증되지 않은 상태로 남는다.

###### Evidence
<!-- core-payload-level:4 -->

source revision/version, 범위, timestamp, manifest/checksum 요약, 명령과 종료
상태, 검증 결과, 관측된 recovery point/시간, 미검증 gap을 모두 기록한다.
secret, raw payload, private resolved path는 제외한다.

##### Unverified Conditions

이 runbook은 아래 항목을 아직 관측하지 않았다.

- runtime 상태, 암호화, 용량, restore: 날짜가 기록된 scoped evidence package가 없으면 입증되지 않은 상태로 남는다고 문서가 밝힌다. 해당 evidence package가 이를 verify한다.
- `check-all-hardening.sh 04-data`와 각 profile `config --quiet`: 이 문서에는 실행 결과가 기록되어 있지 않다. 종료 상태와 날짜가 기록된 실행 evidence가 필요하다.
- 데이터 손실 대응: 이 runbook은 restore shortcut을 제공하지 않으며 엔진별 runbook의 복구 결과를 따로 확인해야 한다.

#### Escalation

##### Next Owner

범위, identity, checksum, 보안, 호환성, 또는 ownership drift에서 중단하고
안전한 evidence를 보존한 뒤 서비스/데이터 @buenhyden에게 escalation한다.

##### Recovery or Forward Repair

rollback은 client를 이전에 유효했던 source configuration과 엔진별 runbook으로
되돌린다. cutover는 owner 승인, 최종 consistency capture, 애플리케이션 검증,
보존된 rollback window 이후에만 실행한다.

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
