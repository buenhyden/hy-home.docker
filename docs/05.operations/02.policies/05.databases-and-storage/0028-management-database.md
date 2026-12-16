---
title: "Management Database Operations Policy"
version: "2.1.1"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-01"
layer: "operations"
artifact_id: "POL-0028"
parent_ids:
- "REQ-0004"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Management Database Operations Policy

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the policy payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose and Scope

##### Objective

이 정책은 현재 소스 구성을 데이터 보호, 보안, 리소스, 생명주기와 독립적으로 검증 가능한
운영 통제에 묶는다.

###### Authority
<!-- core-payload-level:4 -->

- Artifact: `POL-0028`; parent: `PROD-AD-0004`.
- Runtime 권한은 연결된 Compose/소스 파일에 남아 있으며, 정확한 pin도 그곳에 있다.

##### Applies To

여섯 개의 `mng-db` 서비스(`mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-exporter`, `mng-valkey`, `mng-valkey-exporter`)는 HOME 대상이다. 공유 의존성이므로 database,
role, broker, credential 변경은 consumer를 인지하는 유지보수와 rollback을
요구한다.

HOME `mng-pg`와 `mng-valkey`는 failover 없는 단일 인스턴스이며 LAB 클러스터와 분리된다. 같은 호스트의 replica는 호스트 HA를 제공하지 않는다. `mng-pg` 손실은 Auth, Workflow, Tooling, Grafana에 함께 영향을 주며 복구는 각 엔진의 지원되는 backup/restore 절차와 `POL-0021`을 따른다. 관리 PostgreSQL은 기존 consumer 요구 없이 Timescale을 얻지 않는다. Spilo/Patroni HA는 독립 LAB `labs/postgresql-ha`에만 있고 `mng-pg`를 설명하지 않는다. 이 정책은 tier 전체의 latency나 가용성 보장을 하지 않는다.

###### Exclusions
<!-- core-payload-level:4 -->

애플리케이션 인증 연동은 이 정책이 아니라 [POL-0079](../03.identity-and-access/0079-application-auth-integration.md)가 정한다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0028-R1 | 운영 시 | 필수: `mng`/`core`/`dev`/`local` 중 하나와 함께 root project를 통해 운영한다 | none | none |
| POL-0028-R2 | 항상 | 금지: Leaf Compose 파일의 독립 실행 | none | none |
| POL-0028-R3 | 항상 | 필수: PostgreSQL과 Valkey를 별도의 bind-backed volume에 유지하고 `mng_data_net`/health check/secret 파일/공유 리소스 제한을 보존한다 | none | none |
| POL-0028-R4 | 항상 | 필수: `mng_postgres_password`/`pgbackrest_cipher_pass`/`mng_valkey_password`/monitor·inspector credential/서비스 database credential을 Docker secret 보관에 유지한다 | none | none |
| POL-0028-R5 | dump/evidence | 금지: dump와 evidence에 plaintext 값 포함 | none | none |
| POL-0028-R6 | 항상 | 필수: `mng-pg-init`을 restore가 아니라 idempotent provisioning으로 취급한다 | none | none |
| POL-0028-R7 | rerun 전 | 필수: 완전한 role/database 목록을 검토한다 | 수동 | none |
| POL-0028-R8 | 항상 | 금지: optional-capability secret 읽기와 그 DDL 실행(feature provisioning job의 몫) | none | none |
| POL-0028-R9 | feature provisioning job | 필수: administrator role 이름과 타 소유 database/schema를 거부한다 | none | none |
| POL-0028-R10 | Init SQL | 필수: Init SQL이 읽는 모든 psql 변수를 실행자가 전달한다 | `tests/validation/test_compose_baseline_gates.py` contract test | none |
| POL-0028-R11 | 지표 수집 | 필수: `mng_pg_monitor`(통계·설정 읽기 전용 role)와 `mngmonitor`(읽기 전용 ACL 사용자)만 쓴다 | none | none |
| POL-0028-R12 | 항상 | 금지: MNG exporter에 관리자 비밀 제공 | none | none |
| POL-0028-R13 | 공간 회수 시 | 금지: `POL-0036`의 CDC 재동기화 승인 없이 replication slot 삭제 | none | none |
| POL-0028-R14 | 항상 | 필수: Valkey를 폐기 가능한 cache가 아니라 workflow broker state로 취급한다 | none | none |
| POL-0028-R15 | 백업 | 필수: PostgreSQL globals와 현재 각 database를 logical tool로 별도의 암호화된 destination에 capture한다 | none | none |
| POL-0028-R16 | 백업 | 필수: Valkey의 완전한 AOF 세트와 manifest, 그리고 문서화된 quiesced 시점의 RDB checkpoint를 capture한다 | none | none |
| POL-0028-R17 | 보관 기간 | 필수: PostgreSQL 일일 세트 30일, 주간 세트 90일, Valkey broker 세트 일일 7일 보관한다 | none | none |
| POL-0028-R18 | 목표 | 필수: RPO 24시간/RTO 4시간을 계획 목표로 한다 | none | none |
| POL-0028-R19 | 항상 | 필수: 공유 resource-template 제한을 유지한다 | none | none |
| POL-0028-R20 | removal/통합 | 필수: 모든 consumer/schema/credential/queue가 마이그레이션되고 rollback-tested 상태여야 한다 | none | none |
| POL-0028-R21 | 복원 | 필수: 새 isolated compatible cluster에서 database 이전에 PostgreSQL globals를 복원한다 | none | none |
| POL-0028-R22 | 복원 | 필수: 모든 dump를 신뢰할 수 없는 실행 가능 SQL로 취급하고 restore 권한을 제한한다 | none | none |
| POL-0028-R23 | 복원 | 필수: role/schema/row count/지명된 consumer의 health를 검증한다 | none | none |
| POL-0028-R24 | Valkey 복원 | 필수: workflow owner가 queue replay semantics를 승인한 뒤에만 복원한다 | 수동 | none |
| POL-0028-R25 | production cutover/data 교체 | 필수: 별도 승인을 받는다 | 수동 | none |
| POL-0028-R26 | 모든 pin 변경 | 필수: 공식 release note/extension·client 호환성/rollback을 검토한다 | 수동 | none |
| POL-0028-R27 | PostgreSQL major upgrade | 필수: isolated logical restore/rehearsal을 수행한다 | none | none |
| POL-0028-R28 | 항상 | 금지: `PGDATA` 직접 재사용 | none | none |
| POL-0028-R29 | acceptance/rollback 만료 전 | 필수: 이전 volume을 보존한다 | none | none |
| POL-0028-R30 | root 구성 검증 | 필수: root 구성을 정적 검증한다 | `docker compose --env-file .env.example --profile mng config --quiet` / `tests/validation/test_compose_baseline_gates.py` contract test | none |
| POL-0028-R31 | 승격/cutover 전 | 필수: application 수준 acceptance를 갖춘 isolated compatible restore를 요구한다 | none | none |
| POL-0028-R32 | 항상 | 필수: 검증되지 않은 runtime 속성을 명시적으로 기록한다 | none | none |
| POL-0028-R33 | 적용 identity 변경/운영 | 필수: 문서의 정적 검증과 runtime 운영 승인을 분리한다 | none | none |
| POL-0028-R34 | service image/profile/port/secret/mount, DDL·init, capacity 또는 backup 범위 변경 시 | 필수: 이 Policy와 linked Guide/Runbook을 함께 검토한다 | 수동 | none |
| POL-0028-R35 | engine secret/certificate | 필수: 이 subject의 credential 계약을 따른다 | none | none |
| POL-0028-R36 | 앱 인증 연동 | 필수: 적용되는 `POL-0079`의 통제를 따른다 | none | none |
| POL-0028-R37 | source 반영/재기동 | 필수: `POL-0006`의 적용 통제를 따른다 | none | none |
| POL-0028-R38 | 보존/삭제 | 필수: `POL-0021`의 적용 통제를 따른다 | none | none |
| POL-0028-R39 | exporter/stateless job | 필수: 설정·credential과 그 작업이 변경하는 upstream state를 통제 대상에서 제외하지 않고 포함한다 | none | none |
| POL-0028-R40 | 소유 artifact·복구 지점·expiry가 불명확할 때 | 필수: 삭제/재생성을 중단한다 | none | none |
| POL-0028-R41 | 항상 | 금지: 기존 Exceptions 외의 새 예외를 승인된 것으로 간주 | none | none |

- `mng`, `core`, `dev`, `local` 중 하나와 함께 root project를 통해 운영한다(PostgreSQL 쪽은 `mlops`, `data-science`, `contract-testing`, `bi`가 의존성 closure로도 선택한다).
  Leaf Compose 파일을 독립적으로 실행하지 않는다.
- PostgreSQL과 Valkey를 별도의 bind-backed volume에 유지하고 `mng_data_net`,
  health check, secret 파일, 공유 리소스 제한을 보존한다.
- `mng_postgres_password`, `pgbackrest_cipher_pass`, `mng_valkey_password`, monitor·inspector credential(`mng_pg_monitor_password`,
  `mng_valkey_monitor_password`, `mng_valkey_inspector_password`)과 서비스 database credential을
  Docker secret 보관에 유지한다. Dump와 evidence는 plaintext 값을 포함해서는
  안 된다.
- `mng-pg-init`을 restore가 아니라 idempotent provisioning으로 취급한다. Rerun
  전에 완전한 role/database 목록을 검토한다. Optional-capability secret을
  읽거나 그 DDL을 실행해서는 안 된다. 이 둘은 feature provisioning job에 속하며
  이 job은 administrator role 이름과 타 소유 database나 schema를 거부한다.
- Init SQL이 읽는 모든 psql 변수는 그 실행자가 전달해야 하며,
  `tests/validation/test_compose_baseline_gates.py`의 contract test가 이를
  강제한다.
- 지표 수집은 `mng_pg_monitor`(통계·설정 읽기 전용 role)와 `mngmonitor`(읽기 전용 ACL 사용자)만 쓴다. MNG exporter에 관리자 비밀을 주지 않는다.
- Replication slot은 CDC 복구 state다. `POL-0036`의 CDC 재동기화 승인 없이
  공간을 회수하기 위해 삭제하지 않는다.
- Valkey를 폐기 가능한 cache가 아니라 workflow broker state로 취급한다. 오래된
  queue를 복원하면 작업이 중복되거나 순서가 바뀔 수 있다.

###### Backup and restore
<!-- core-payload-level:4 -->

아래는 필수 보존 계약이다. 현 RUN-0021 automation은 physical pgBackRest/WAL+globals와 RDB만 제공하며 database별 logical/AOF capture 및 앱 quiescence는 별도 구현·승인 작업이다. Restic 30일 archive가 broker 7일 업무 replay 승인을 대신하지 않는다.

PostgreSQL globals와 현재 각 database를 logical tool로 별도의 암호화된
destination에 capture한다. Valkey의 완전한 AOF 세트와 manifest, 그리고
문서화된 quiesced 시점의 RDB checkpoint를 capture한다. PostgreSQL 일일 세트는
30일, 주간 세트는 90일 보관한다. Valkey broker 세트는 일일로 7일 보관한다.
계획 목표는 RPO 24시간과 RTO 4시간이며, 이를 증명하는 HOME rehearsal은 없다.
공유 resource-template 제한은 계속 필수다. Removal이나 통합을 하려면 모든 consumer,
schema, credential, queue가 마이그레이션되고 rollback-tested 상태여야 한다.

새 isolated compatible cluster에서 database 이전에 PostgreSQL globals를
복원한다. 모든 dump를 신뢰할 수 없는 실행 가능 SQL로 취급하고, restore 권한을
제한하며, role, schema, row count, 지명된 consumer의 health를 검증한다. Valkey는
workflow owner가 queue replay semantics를 승인한 뒤에만 복원한다. Production
cutover나 data 교체는 별도 승인이 필요하다.

###### Upgrade policy
<!-- core-payload-level:4 -->

모든 pin 변경에 대해 공식 release note, extension/client 호환성, rollback을
검토한다. PostgreSQL major upgrade는 isolated logical restore/rehearsal을
요구한다. `PGDATA`를 직접 재사용하는 것은 금지한다. Acceptance와 rollback
만료 시점까지 이전 volume을 보존한다.

###### Accountable lifecycle boundary
<!-- core-payload-level:4 -->

적용 identity: `mng-pg`, `mng-pg-exporter`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-valkey`, `mng-valkey-exporter`. 문서의 정적 검증과 runtime 운영 승인을 분리한다. service image/profile/port/secret/mount, DDL·init, capacity 또는 backup 범위 변경 시 이 Policy와 linked Guide/Runbook을 함께 검토한다. engine secret/certificate는 이 subject의 credential 계약을, 앱 인증 연동은 적용되는 [POL-0079](../03.identity-and-access/0079-application-auth-integration.md)를, source 반영·재기동은 [POL-0006](../01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary), 보존·삭제는 [POL-0021](../10.platform-and-backup/0021-backup-and-restore.md)의 적용 통제를 따른다. exporter와 stateless job 자체에는 database restore가 없지만 설정·credential와 그 작업이 변경하는 upstream state는 제외되지 않는다. 소유 artifact·복구 지점·expiry가 불명확하면 삭제/재생성을 중단한다. 기존 Exceptions 외의 새 예외는 승인된 것으로 간주하지 않는다.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

Workflow queue state에는 cache-only 예외가 적용되지 않는다. 예외는 runtime
mutation, plaintext secret, raw active storage 복사, 동일 host 가용성 주장을
허용하지 않는다.

###### Approval and Review
<!-- core-payload-level:4 -->

Profile, image, volume, credential, consumer, retention 또는 upstream
lifecycle 변경 후, 그리고 보관되는 동안 최소 연 1회 검토한다.

#### Enforcement

##### Mechanisms

`docker compose --env-file .env.example --profile mng config --quiet`와 `tests/validation/test_compose_baseline_gates.py` contract test로 root 구성을 정적 검증한 뒤, 승격이나 cutover
전에 application 수준 acceptance를 갖춘 isolated compatible restore를
요구한다. 검증되지 않은 runtime 속성은 명시적으로 기록한다.

##### Limits

이 정책에서 이름 붙은 검사는 root `config --quiet`와 contract test(`Init SQL` psql 변수 전달 규칙)뿐이며, 아래 규칙은 자동 검사 없이 검토·승인에 의존합니다.

- 운영 경로: 자동 검사 없음(none) `POL-0028-R1`, `POL-0028-R2`
- 구성 보존: 자동 검사 없음(none) `POL-0028-R3`
- secret: 자동 검사 없음(none) `POL-0028-R4`, `POL-0028-R5`
- init: 자동 검사 없음(none) `POL-0028-R6`, `POL-0028-R8`, `POL-0028-R9`; 수동 검토/승인 `POL-0028-R7`
- 지표 수집: 자동 검사 없음(none) `POL-0028-R11`, `POL-0028-R12`
- slot/Valkey: 자동 검사 없음(none) `POL-0028-R13`, `POL-0028-R14`
- 백업/복원: 자동 검사 없음(none) `POL-0028-R15`, `POL-0028-R16`, `POL-0028-R17`, `POL-0028-R18`, `POL-0028-R19`, `POL-0028-R20`, `POL-0028-R21`, `POL-0028-R22`, `POL-0028-R23`; 수동 검토/승인 `POL-0028-R24`, `POL-0028-R25`
- 업그레이드: 자동 검사 없음(none) `POL-0028-R27`, `POL-0028-R28`, `POL-0028-R29`; 수동 검토/승인 `POL-0028-R26`
- 검증: 자동 검사 없음(none) `POL-0028-R31`, `POL-0028-R32`
- lifecycle: 자동 검사 없음(none) `POL-0028-R33`, `POL-0028-R35`, `POL-0028-R36`, `POL-0028-R37`, `POL-0028-R38`, `POL-0028-R39`, `POL-0028-R40`, `POL-0028-R41`; 수동 검토/승인 `POL-0028-R34`
- 정책이 밝힌 공백: 계획된 RPO 24시간/RTO 4시간을 증명하는 HOME rehearsal이 없다.
- 정책이 밝힌 공백: 현 RUN-0021 automation은 physical pgBackRest/WAL+globals와 RDB만 제공하며 database별 logical/AOF capture와 앱 quiescence는 별도 구현·승인 작업이다.

#### Ownership

##### Owner

@buenhyden이 named consumer·target·중단 영향·보존 기간과 예외를 소유한다.

##### Review Triggers

- [Domain catalog](../../README.md)
- [Runbook](../../03.runbooks/05.databases-and-storage/0028-management-database.md)
- [PostgreSQL backup](https://www.postgresql.org/docs/current/backup.html)
- [pg_restore security and options](https://www.postgresql.org/docs/current/app-pgrestore.html)
- [Valkey persistence](https://valkey.io/topics/persistence/)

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
