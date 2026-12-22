---
title: "MongoDB Usage Guide"
version: "3.0.3"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "GDE-0027"
parent_ids:
- "POL-0027"
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# MongoDB Usage Guide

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

MongoDB replica set LAB의 서비스명, keyfile volume, init job, Mongo Express 접속 경계를 사용하고 점검하는 운영자, 개발자, AI Agent가 읽는다.

##### Outcome

이 문서는 [MongoDB Compose 구현](../../../../labs/mongodb/docker-compose.yml)의 replica set 사용 기준을 설명한다. 여섯 서비스는 모두 정확히 `mongodb` profile과 선언된 network에서 동작한다. frozen classification은 `LAB`이고 두 data-bearing member와 arbiter가 한 host에 있으므로 host-level HA가 아니다.

대상 독자: 운영자, 개발자, AI Agent.

목적: MongoDB replica set의 서비스명, keyfile volume, init job, Mongo Express 접속 경계를 현재 compose와 맞춰 사용하도록 한다.

###### Traceability
<!-- core-payload-level:4 -->

- Declared parent: [MongoDB Operations Policy](../../02.policies/15.labs/0027-mongodb.md) (`POL-0027`)
- Governing authority: [Backup and Restore Policy](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md)
- Subject peers: [Policy](../../02.policies/15.labs/0027-mongodb.md) (`POL-0027`), [Runbook](../../03.runbooks/15.labs/0027-mongodb.md) (`RUN-0027`)

###### Related Documents
<!-- core-payload-level:4 -->

- [MongoDB backup and restore tools](https://www.mongodb.com/docs/v8.0/tutorial/backup-and-restore-tools/)
- [MongoDB security hardening](https://www.mongodb.com/docs/v8.0/core/security-hardening/)
- [MongoDB Community licensing](https://www.mongodb.com/legal/licensing/community-edition)

- [Operations index](../../README.md)
- [Operations policy](../../02.policies/15.labs/0027-mongodb.md)
- [Recovery runbook](../../03.runbooks/15.labs/0027-mongodb.md)
- [LAB 설명](../../../../labs/mongodb/README.md)
- [Compose implementation: labs/mongodb/docker-compose.yml](../../../../labs/mongodb/docker-compose.yml)

#### Prerequisites

##### Environment

###### Current implementation
<!-- core-payload-level:4 -->

| 항목 | 이 저장소의 구현 결정 |
| --- | --- |
| Consumer와 data 근거 | 확인된 HOME consumer는 없음; LAB replica-set과 document-database 평가용. |
| Source·update 책임 | [Compose](../../../../labs/mongodb/docker-compose.yml)가 image source를 소유한다. dependency 자동화 제안은 호환성 검토가 필요하다. |
| 서비스·profile | key generator, data member 2개, arbiter, init, UI; 정확한 profile은 `mongodb`. exporter는 소비자가 없어 퇴역했다. |
| 흐름·의존성 | `mongo-init`이 `MyReplicaSet`을 생성한다. client는 두 data member에 접속하며 arbiter는 data 없이 투표한다. |
| 노출·영속성 | Mongo Express만 loopback port `${LAB_MONGO_EXPRESS_HOST_PORT:-38081}`에 게시하고 HOME Traefik label은 없다. member는 내부에 둔다. data/key는 `${LAB_DATA_DIR}/mongodb/` bind에 저장한다. |
| 환경 설정·secret | root/UI username은 환경 식별자이고 root/UI password는 Docker Secret이다. keyfile은 `mongo-key`에 생성한다. |
| Health·자원 | member healthcheck, `rs.status()`, init log; data member는 `template-stateful-db-high`를 확장한다. |
| 보안 | 내부 keyfile 인증과 secret 기반 root/UI password를 사용한다. 같은 host의 topology는 DR이 아니다. |
| Backup·upgrade | `mongodump --oplog`와 격리된 `--oplogReplay`를 사용한다. upgrade/제거 전에 tool/server 호환성과 restore evidence가 필요하다. |
| License·edition | MongoDB Community에는 SSPL 조건이 적용된다. 이 topology는 Enterprise backup이나 관리 기능을 제공한다고 주장하지 않는다. |

##### Authority

secret은 `lab_mongodb_root_password`와 `lab_mongo_express_basicauth_password`이며 점검은 client의 native password prompt로 수행한다. 값은 문서에 적지 않는다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 애플리케이션 연결 문자열에 내부 서비스명 `mongodb-rep1`/`mongodb-rep2`와 `replicaSet=MyReplicaSet`을 사용한다 | 문서에 기록 없음 | 문서에 기록 없음 |
| 2 | 관리 UI `mongo-express`에 `127.0.0.1:${LAB_MONGO_EXPRESS_HOST_PORT:-38081}`로 접속하고 `ME_CONFIG_BASICAUTH=true`를 확인한다 | basic auth가 켜진 loopback 접속 | 문서에 기록 없음 |

###### Identity-specific behavior
<!-- core-payload-level:4 -->

rep1/rep2 는 data member, arbiter 는 투표만 담당하며 data backup 이 아니다. mongo-key 는 `${LAB_DATA_DIR}/mongodb/mongo-key` bind volume 이며 key-generator 는 공식 mongo 이미지의 Node crypto로 내부 key를 만들거나 보존한다. mongo-init 는 두 data node와 arbiter health를 기다린 뒤 replica set을 확인한다. ping health 는 credential/replica readiness 가 아니다. `mongo-express`는 TCP 8081 healthcheck만 있으며 DB 연결은 증명하지 않는다. 선언 release tag 의 전체 integration 은 미검증이다. source의 credential 전달은 argv를 피하지만 실제 인증은 미검증이다.

| 정확한 식별자 | 목적·상태·기동 차이 | 준비 상태 판단의 한계 | 구현 소유자 |
| --- | --- | --- | --- |
| `mongo-express` | 관리 UI; Basic Auth와 DB credential 경계 분리 | TCP 8081 healthcheck; DB 연결과 해당 기능은 별도 확인 | [선택·의존·접속·입력·mount](../../../../labs/mongodb/docker-compose.yml) |
| `mongo-init` | replica initialization job; data node와 arbiter health 대기, membership mutation | HTTP health 없음; 종료 코드와 변경된 대상의 실제 상태 확인 | [선택·의존·접속·입력·mount](../../../../labs/mongodb/docker-compose.yml) |
| `mongo-key-generator` | 내부 인증 key 생성/permission 변경 job | HTTP health 없음; 종료 코드와 변경된 대상의 실제 상태 확인 | [선택·의존·접속·입력·mount](../../../../labs/mongodb/docker-compose.yml) |
| `mongodb-arbiter` | 투표용 arbiter; data backup member 아님 | healthcheck 선언; replica 투표 기능 별도 확인 | [선택·의존·접속·입력·mount](../../../../labs/mongodb/docker-compose.yml) |
| `mongodb-rep1` | data-bearing replica 1; 각각 named data, shared internal key | ping; 인증/replica 상태 별도 | [선택·의존·접속·입력·mount](../../../../labs/mongodb/docker-compose.yml) |
| `mongodb-rep2` | data-bearing replica 2; 각각 named data, shared internal key | ping; 인증/replica 상태 별도 | [선택·의존·접속·입력·mount](../../../../labs/mongodb/docker-compose.yml) |

선택 profile, version, port, 환경 입력, secret identifier와 mount의 정확한 값은 각 행의 구현이 소유한다. [공통 template](../../../../infra/common-optimizations.yml)의 resource·security 상속과 서비스 override를 함께 읽는다. 값의2026-10-01 source snapshot과 official version/build 검토는 P17 전환 전에 퇴역한 Spec의 Task가 기록했다. 반복OOM, disk/WAL/checkpoint 증가와 metrics 누락은 capacity 검토 trigger이며 health는 사용자 기능이나 복원을 증명하지 않는다.

###### Preflight and normal use
<!-- core-payload-level:4 -->

이 LAB의 입력은 [예시 환경 파일](../../../../labs/.env.example)과 비공개 `labs/.env`가 소유한다. secret 파일은 `LAB_SECRET_DIR`(기본 `../../secrets/labs`) 아래의 [LAB별 경로](../../../../labs/mongodb/docker-compose.yml)에 둔다. source 반영, 실제 실행, 비밀 파일 이동 완료와 복구 검증은 별도로 확인한다.

- [독립 LAB Compose](../../../../labs/mongodb/docker-compose.yml)는 root에 include되지 않으며 모든 서비스는 `mongodb` profile에 속한다.
- `LAB_MONGODB_ROOT_USERNAME`, `LAB_MONGO_EXPRESS_USERNAME`, `lab_mongodb_root_password`, `lab_mongo_express_basicauth_password`가 준비되어 있어야 한다.
- replica set 이름은 compose command에 고정된 `MyReplicaSet` 기준이다. 현재 구현에는 별도 replica-set-name 환경 변수가 없다.

정상 운영 중 점검은 compose profile 렌더링, init job/replica member 상태, `mongodb-rep1` 내부 client의 native password prompt를 통한 `rs.status()` 확인으로 구성된다. 실행 가능한 명령 순서와 기대 결과는 [MongoDB runbook](../../03.runbooks/15.labs/0027-mongodb.md#steps)을 따른다.

1. 애플리케이션 연결 문자열은 내부 서비스명을 포함한다.

   ```text
   mongodb://<user>:<password>@mongodb-rep1:27017,mongodb-rep2:27017/?replicaSet=MyReplicaSet&authSource=admin
   ```

2. 관리 UI `mongo-express`는 독립 LAB network에만 있다. HOME Traefik route는 없고 `127.0.0.1:${LAB_MONGO_EXPRESS_HOST_PORT:-38081}`가 유일한 접속 경로다. `ME_CONFIG_BASICAUTH=true`로 basic auth가 켜져 있어야 하며(mongo-express 1.x는 이 값 없이 자격 증명을 무시한다).

###### Exceptions
<!-- core-payload-level:4 -->

이 가이드는 Troubleshooting에 적은 내용 외의 예외를 따로 기록하지 않는다.

##### Expected Results

- `LAB_DATA_DIR=/tmp docker compose --env-file labs/.env.example -f labs/mongodb/docker-compose.yml --profile mongodb config --quiet`
- `docker compose --env-file "$LAB_ENV_FILE" -f labs/mongodb/docker-compose.yml logs mongo-init`
- `rs.status()` 확인은 [MongoDB runbook의 private TTY/native-prompt 절차](../../03.runbooks/15.labs/0027-mongodb.md#steps)를 따른다. 승인된 custody/실제 TTY가 없으면 중단하고 password를 URL·argv·환경 변수·history·로그에 넣지 않는다.

#### Troubleshooting

##### Symptoms

- `mongodb-arbiter`는 투표 전용 구성원이다. 데이터 보관 노드로 설명하거나 백업 대상으로 취급하지 않는다.
- keyfile은 `mongo-key-generator`가 `mongo-key` bind volume에 생성한다. repository 경로의 `configdb/` 디렉터리를 전제로 하지 않는다.
- `mongodb-rep1`, `mongodb-rep2`, `mongodb-arbiter`, `mongo-express`(TCP 8081)에 compose healthcheck가 있다. `mongo-init`의 readiness와 `mongo-express`의 DB 연결은 logs와 dependency 상태로 확인한다.
- replica-set backup은 primary에서 authenticated `mongodump --oplog`로 일관성을 잡고 `mongorestore --oplogReplay`로 빈 격리 replica set에 검증한다. arbiter는 data backup 대상이 아니다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

반복 실행 절차, 장애 대응, rollback 또는 escalation 기준은 [MongoDB runbook](../../03.runbooks/15.labs/0027-mongodb.md)을 따른다.

##### Next Action

증상이 계속되면 [RUN-0027](../../03.runbooks/15.labs/0027-mongodb.md)를 따른다. 반복 실행 절차, 장애 대응, rollback 또는 escalation 기준은 이 runbook이 소유한다.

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
