---
title: "05-Messaging Optimization Hardening Runbook"
version: "2.1.0"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "RUN-0037"
parent_ids:
- "GDE-0037"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# 05-Messaging Optimization Hardening Runbook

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

이 런북은 Kafka family hardening baseline을 컨테이너를 시작하지 않고 정적으로 점검하는 절차를 다룬다.

현재 Kafka hardening baseline에 대한 승인된 정적 진단에 사용한다.

##### Targets

- Artifact: `RUN-0037`; parent guide: `GDE-0037`.
- 정적 evidence는 runtime이나 restore를 입증하지 않는다.

- [Kafka runbook](0036-kafka.md)
- [Hardening policy](../../02.policies/06.messaging-and-cdc/0037-messaging-optimization-hardening.md)

#### Preflight

##### Authority

runtime
변경, restore, 정리, credential rotation은 별도 task가 필요하다.

##### Environment

Upgrade/config 변경 전에 declared image/build/entrypoint와 mount를 비교하고 release 호환성·보존된 recovery point를 확인한다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | `messaging` profile, LAB `lab-kafka` 렌더링과 `check-all-hardening.sh 05-messaging` 실행 | root configuration parse, 현재 profile resolve, scoped hardening script 통과 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | root 렌더링 서비스/profile/네트워크/secret 참조/volume/health check/리소스 제한 검사 | 문서에 기록 없음 | private 치환 값은 출력하지 않음, 불명확하면 escalation |
| 3 | broker listener protocol 문서화, Kafbat native OIDC template/secret, `gateway-standard-chain@file` 사용 확인 | native OIDC와 standard gateway routing이 일치 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 4 | HOME RF1와 LAB RF3 topic initialization의 cluster ID/data directory/offset 분리 확인 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | 정확한 diff와 운영 문서 검토, 명령/종료 상태/미해결 gap 기록 | recovery ownership이 명시됨 | 컨테이너를 시작하지 않음 |

1. 저장소 루트에서 현재 selector를 렌더링한다.

   ```bash
   docker compose --env-file .env.example --profile messaging config --quiet
   LAB_DATA_DIR=/tmp/hy-home-lab-kafka-static LAB_KAFKA_CLUSTER_ID=static-contract-id docker compose --env-file labs/.env.example -f labs/kafka-cluster/docker-compose.yml --profile lab-kafka config --quiet
   bash scripts/hardening/check-all-hardening.sh 05-messaging
   ```

2. root로 렌더링한 서비스, profile, 네트워크, secret 참조, volume, health
   check, 리소스 제한을 검사한다. private 치환 값은 출력하지 않는다.
3. broker listener protocol이 명시적으로 계속 문서화되는지, Kafbat가 native
   OIDC template와 secret을 사용하는지, 모든 Kafbat route가
   `gateway-standard-chain@file`만 사용하는지 확인한다.
4. HOME RF1와 별도 LAB RF3 topic initialization의 cluster ID·data directory·offset이
   서로 분리되는지 확인한다. HOME `messaging` render에 Connect, Schema Registry,
   REST proxy가 없고, LAB Connect와 Schema Registry가 `lab_kafka_net`에만 있으며
   source connector·원천 DB·credential이 선언되지 않았는지 확인한다. HOME 단일
   broker와 같은 host의 LAB broker 3개는 각각 broker·host 중복성을 증명하지 않는다.
5. 정확한 diff와 운영 문서를 검토한다. 컨테이너를 시작하지 않고 명령, 종료
   상태, 미해결 gap을 기록한다.

##### Stop Conditions

중단 조건과 실행 경계는 아래 항목을 따른다.

###### Execution and stop boundary
<!-- core-payload-level:4 -->

HOME 대상: `kafbat-ui`, `kafka-1`, `kafka-exporter`, `kafka-init`. LAB 대상은 별도 `labs/kafka-cluster/docker-compose.yml`의 `lab-kafka-1/2/3`, exporter, init, `lab-schema-registry`, `lab-kafka-connect`이다. 운영 checkout의 repository root와 승인된 Docker context를 확인한다. static source 점검만 승인된 경우 모든 runtime command는 NOT_RUN이다. raw log, rendered Compose, SQL/문서/벡터 payload, credential URI는 evidence에 붙이지 않고 결과·시간·target·source revision·종료 코드만 요약한다.

기동/정지는 [GDE-0099](../../01.guides/01.common/0099-system-operations.md#selection-and-readiness)와 [POL-0006](../../02.policies/01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary)의 consumer 영향·graceful shutdown 계약을 적용한다. 아래 재기동 예시는 정확한 daemon과 의존성 정상 상태를 owner가 승인했을 때만 사용한다. init/key-generator/provisioning job은 DDL·cluster identity·bucket policy를 변경하므로 routine restart 대상에서 제외한다. `--no-deps`는 이미 준비된 dependency를 유지할 때만 쓰며 최초 provisioning을 대신하지 않는다.

Upgrade/config 변경은 declared image/build/entrypoint와 mount를 비교하고 release 호환성·보존된 recovery point를 승인받은 뒤 대상만 적용한다. Git/image rollback은 schema/data/credential rollback이 아니다. 예상 health와 실제 사용자 기능이 다르거나 data/backup/ownership/credential이 불명확하면 중단하고 @buenhyden에게 scope·실패 신호·다음 검토를 전달한다. 실패한 복원 target과 증거는 보존하며 cleanup은 원래 기록한 identity를 확인한 소유 artifact만 별도 승인한다. 새로운 restore executor·client·network를 즉석에서 만들지 않는다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

통과란 root configuration이 parse되고 현재 profile이 resolve되고 scoped
hardening script가 통과하고 native OIDC와 standard gateway routing이
일치하고 recovery ownership이 명시되었다는 뜻이다. runtime, 성능, OIDC 로그인,
failover, restore는 입증하지 않는다.

###### Evidence
<!-- core-payload-level:4 -->

정적 점검 증거에는 명령, 종료 상태, 미해결 gap을 기록한다. 결과·시간·target·source revision·종료 코드만 요약하고 raw log, rendered Compose, payload, credential URI는 붙이지 않는다.

##### Unverified Conditions

이 runbook은 아래 항목을 아직 관측하지 않았다.

- runtime, 성능, OIDC 로그인, failover, restore: 문서는 이 정적 점검이 입증하지 않는다고 밝힌다. 각 항목의 격리 실행 관측이 있어야 검증된다.
- 세 정적 명령의 실행 결과: 이 문서에는 종료 상태가 기록되어 있지 않다. 날짜가 기록된 종료 상태 evidence가 필요하다.

#### Escalation

##### Next Owner

source/profile, persistence, secret, OIDC, listener-security, 또는 recovery
ownership drift에서 중단하고 messaging @buenhyden에게 escalation한다.

##### Recovery or Forward Repair

정적 실패라면 이를 소유한 leaf source나 shared template을 식별하고 승인된
범위만 수정한다. 동일한 selector를 다시 렌더링한다. 실패한 secret, health,
resource, network, persistence 제어를 삭제해서 우회하지 않는다.

runtime incident라면 record나 credential 없이 broker/UI 로그를 보존하고
mutation을 중단한 뒤 [RUN-0036](0036-kafka.md)을 사용한다. raw log-directory
수리, offset 이동, schema 삭제, connector 재개, cluster identity 변경은
승인된 recovery task가 필요하다.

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
