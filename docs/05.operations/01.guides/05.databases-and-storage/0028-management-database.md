---
title: "Management Database Usage Guide"
version: "2.3.2"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "GDE-0028"
parent_ids:
- "POL-0028"
implementation_services:
  infra/04-data/mng-db/docker-compose.yml:
  - 'mng-pg'
  - 'mng-pg-exporter'
  - 'mng-pg-init'
  - 'mng-pg-monitor-provision'
  - 'mng-pg-windows-reader-provision'
  - 'mng-valkey'
  - 'mng-valkey-exporter'
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# Management Database Usage Guide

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

management database를 사용하는 서비스 소유자와 운영자. 서비스 구성, 공유 의존성의 영향 범위, 지표 수집 구조, 백업·복구·업그레이드 경계를 파악할 때 읽는다.

##### Outcome

management database는 인증, 워크플로, 도구를 위한 6개 서비스(PG 엔진·init·monitor provision·exporter, Valkey 엔진·exporter)로 구성된 HOME
의존성이다. `mng-pg`는 `n8n`, `keycloak`, `airflow`, `sonarqube`,
`postgres`를 저장한다. 기존 `app_db`는 소유자 진술상 자료·앱 소비자가 없는
기술적 이관 대상으로 보존하며 새 업무 앱의 공용 DB로 사용하지 않는다. `mng-valkey`는
Airflow/n8n이 공유하는 broker/cache다. Grafana의 자체 상태는 management PostgreSQL에 두지 않는다.
다만 `n8n-db`·`airflow-db` datasource가 읽기 전용 `grafana_reader`로 `mng-pg`를 조회한다. Grafana는 자체 `grafana-data`를 소유하고 기본 데이터베이스
구성을 그대로 사용한다.

management database를 사용하는 서비스 소유자와 운영자를 위한 문서다. 목표는 서비스
구성, 공유 의존성의 영향 범위, 지표 수집 구조, 백업·복구·업그레이드 경계를 이해하고
정적 검사로 구성을 확인하는 것이다.

###### Boundaries
<!-- core-payload-level:4 -->

- Artifact: `GDE-0028`; 거버넌스 정책: `POL-0028`.
- Runtime authority: `infra/04-data/mng-db/docker-compose.yml`.

- [Operations policy](../../02.policies/05.databases-and-storage/0028-management-database.md)
- [Health and recovery runbook](../../03.runbooks/05.databases-and-storage/0028-management-database.md)
- [Backup policy](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md)

#### Prerequisites

##### Environment

이 가이드가 전제하는 구현과 환경 사실은 아래 항목에 정리한다.

###### Current implementation
<!-- core-payload-level:4 -->

[`infra/04-data/mng-db/docker-compose.yml`](../../../../infra/04-data/mng-db/docker-compose.yml)은
`mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-exporter`,
`mng-valkey`, `mng-valkey-exporter`를 정의한다. `mng`, `core`, `dev`, `local`
profile은 여섯 service를 모두 선택한다. PostgreSQL 쪽 네 service(`mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-exporter`)는 추가로 `mlops`, `data-science`, `contract-testing`, `bi`에서도 선택된다.

Windows 운영자(.22)는 DBeaver의 SSH 터널로 `127.0.0.1:25432`에 붙는다. `mng-pg-windows-reader-provision`(profile `windows-db-readers`, 명시 실행만)이 읽기 전용 로그인 `win_ops_reader`를 만든다. 이 계정은 `pg_read_all_data`와 airflow·app_db·mlflow·n8n·pact_broker·sonarqube·superset의 CONNECT만 갖고(keycloak 제외), 모든 세션이 읽기 전용이다. 같은 작업이 airflow·app_db·keycloak·n8n·sonarqube의 PUBLIC CONNECT·TEMP를 회수한다(소유 앱과 `grafana_reader`·`dbt`·`debezium`의 명시 허가는 유지). 되돌리기: `GRANT CONNECT, TEMP ON DATABASE <db> TO PUBLIC;`, `ALTER ROLE win_ops_reader NOLOGIN;`.

지표는 관리자 비밀 없이 수집한다. `mng-pg-monitor-provision`이 통계·설정 읽기 권한만
가진 `mng_pg_monitor` role을 만들고 `mng-pg-exporter`(`9187`)가 이 role로 접속한다.
`mng-valkey-exporter`(`9121`)는 읽기 전용 `mngmonitor` ACL 사용자로 접속한다. 두
exporter는 `mng_data_net`과 `obs_net`에 붙고 호스트 포트는 없다. monitor 비밀번호
회전과 경보 대응은 [RUN-0028](../../03.runbooks/05.databases-and-storage/0028-management-database.md#관측-경보와-monitor-계정)이
소유한다.

PostgreSQL은 `${DEFAULT_MANAGEMENT_DIR}/pg`의 `mng-pg-data`를 소유하고
`mng_postgres_password` secret을 사용한다. 기본 init job은 base 서비스별 데이터베이스
비밀번호 secret만 읽어 해당 role/database를 idempotent하게 생성한다. 선택적
기능은 자체 객체를 별도 feature job(`mlflow-db-provision`, `superset-db-provision`(LAB), `pact-broker-db-provision`)에서 provision한다. 이 job들은 입력을 검증하는
[runner](../../../../infra/04-data/mng-db/pg/provision/run-feature-provision.sh)를
공유하지만 SQL과 grant는 각자의 패키지에 둔다. `mlops`, `data-science`,
`bi`, `contract-testing`도 의존성 closure를 위해 `mng-pg`와 `mng-pg-init`을
선택하지만, base job은 이들의 credential을 읽지 않으므로 `core`, `mng`, `dev`,
`local`은 이들 없이 기동한다.

선언된 command는 CDC를 위해 `wal_level=logical`, `max_replication_slots`,
`max_wal_senders`, `max_slot_wal_keep_size`를 설정한다. 실행 중인 인스턴스는
승인된 recreate 전까지 이전 설정을 유지한다. recreate하면 management database의
공유 DB 연결이 중단된다. Compose는 모든 consumer를 자동 재시작하지 않는다. logical WAL은 WAL 볼륨을 소폭 늘리고, slot은
등록된 CDC connector만 생성한다(현재 HOME에는 CDC connector가 없다). Valkey는 `${DEFAULT_MANAGEMENT_DIR}/valkey`의
`mng-valkey-data`를 소유하고 AOF를 활성화하며 `mng_valkey_password`, `mng_valkey_monitor_password`, `mng_valkey_inspector_password`로 ACL을 만든다. 소비자는 각자 이름 계정으로 접속한다: n8n은 `n8n`(`mng_valkey_n8n_password`, `n8n:*`), OAuth2 Proxy는 `oauth2proxy`(`mng_valkey_oauth2_proxy_password`, `__Secure-sso-cookie-*`), Airflow는 `airflow`(`mng_valkey_airflow_password`, Kombu 접두사 `airflow:`). 모두 DB 0이고, ACL 번호·이름은 소비자별 메모리 quota나 장애 격리가 아니다. 서버 `maxmemory`와 AOF가 모든 소비자의 공동 한도다.
256 MiB 컨테이너 한도 아래 `maxmemory 128mb`·`noeviction`이라, 가득 차면 OOM kill 대신
쓰기 오류를 반환하고 기존 큐 key는 축출하지 않는다.
둘 다 `mng_data_net`을 사용한다. PostgreSQL host port(`POSTGRES_HOST_PORT`,
기본값 `25432`)는 `127.0.0.1`에만 게시하고, Valkey host port
(`VALKEY_MNG_HOST_PORT`, 기본값 `26379`)는 `HOST_LAN_BIND_IP`(기본값
`192.168.0.13`)에 게시해 k3d Argo CD 캐시가 도달한다. healthcheck와 리소스
제한은 공유 템플릿에서 온다.

##### Authority

필요한 secret은 `mng_postgres_password`, `mng_valkey_password`, `mng_valkey_monitor_password`, `mng_valkey_inspector_password`다. 승인된 runtime task 없이 init을 재실행하거나, credential을 회전하거나, HOME 데이터베이스를 조회하거나, broker queue를 변경하지 않는다.

#### Procedure

##### Steps

###### Actions
<!-- core-payload-level:4 -->

정상 사용 절차는 아래 항목에 정리한다.

###### Identity-specific behavior
<!-- core-payload-level:4 -->

`mng-pg`는 pgBackRest 기반 physical/WAL 백업을, `mng-valkey`는 AOF state와 백업 orchestrator의 RDB export를 사용한다. `mng-pg-init`은 base role/database DDL이며 선택 기능의 runner/SQL은 해당 subject가 소유한다(MLflow, Superset, Pact 등). PG는 loopback, Valkey는 `HOST_LAN_BIND_IP`에 host port를 게시한다. 두 exporter는 각각 PG/Valkey 한 대상만 보며 health는 업무 정합성을 확인하지 않는다. feature profile에는 `bi`, `contract-testing`도 포함한다. 앱 quiescence와 조정된 logical dump 요구는 여전히 필수이며, 현재 daily physical/RDB automation은 앱별 동시 복구를 보장하지 않는다.

| 정확한 식별자 | 목적·상태·기동 차이 | 준비 상태 판단의 한계 | 구현 소유자 |
| --- | --- | --- | --- |
| `mng-pg` | 공유 PG database/roles + physical backup/WAL; custom entrypoint | PG 연결 수락; SQL 권한/업무 정합성 별도 | [선택·의존·접속·입력·mount](../../../../infra/04-data/mng-db/docker-compose.yml) |
| `mng-pg-exporter` | 공유 PG metrics | 선언된 endpoint health; scrape/data 기능 별도 | [선택·의존·접속·입력·mount](../../../../infra/04-data/mng-db/docker-compose.yml) |
| `mng-pg-monitor-provision` | `mng_pg_monitor` role 생성·갱신 job | HTTP health 없음; 종료 코드 0과 exporter의 `pg_up` 확인 | [선택·의존·접속·입력·mount](../../../../infra/04-data/mng-db/docker-compose.yml) |
| `mng-pg-init` | base role/database provisioning job; feature DDL 제외 | HTTP health 없음; 종료 코드와 변경된 대상의 실제 상태 확인 | [선택·의존·접속·입력·mount](../../../../infra/04-data/mng-db/docker-compose.yml) |
| `mng-valkey` | 공유 workflow/session AOF state; queue replay 별도 승인 | 인증 PING; cluster slot/queue 정합성 별도 | [선택·의존·접속·입력·mount](../../../../infra/04-data/mng-db/docker-compose.yml) |
| `mng-valkey-exporter` | 공유 Valkey metrics | 선언된 endpoint health; scrape/data 기능 별도 | [선택·의존·접속·입력·mount](../../../../infra/04-data/mng-db/docker-compose.yml) |

선택 profile, version, port, 환경 입력, secret identifier와 mount의 정확한 값은 각 행의 구현이 소유한다. [공통 template](../../../../infra/common-optimizations.yml)의 resource·security 상속과 서비스 override를 함께 읽는다. 값의 2026-10-01 source snapshot과 official version/build 검토는 P17 전환 전에 퇴역한 Spec의 Task가 기록했다. 반복 OOM, disk/WAL/checkpoint 증가와 metrics 누락은 capacity 검토 trigger이며 health는 사용자 기능이나 복원을 증명하지 않는다.

###### Images, configuration and resource controls
<!-- core-payload-level:4 -->

Compose 파일은 PostgreSQL custom image `hy-home/mng-pg`(`pg/backup/Dockerfile`, pgBackRest 포함), init/monitor job의 upstream PostgreSQL, Valkey, 두 exporter 이미지의
권위 있는 정의다. 저장소 Renovate가 업데이트를 제안하면 버전 projection은
파생된다. PostgreSQL은 `POSTGRES_PASSWORD_FILE`, `POSTGRES_USER`,
`POSTGRES_DB`, `PGDATA`, `POSTGRES_PORT`와 pgBackRest `PGBACKREST_*` 값을 사용하며, init은
관리 서비스의 계정·DB 이름만 추가한다. root 포트 키가
host binding을 제어한다. `mng-pg`는 `template-stateful-db-med`를,
`mng-valkey`는 `template-stateful-low`를, init은 `template-job-low`를,
exporter는 `template-infra-readonly-low`를 extend하며, 엔진/exporter
healthcheck가 선언되어 있다. 현재 consumer는 `mng_data_net`으로 연결되며,
init은 PostgreSQL health 이후 role/database를 생성하고 exporter는 엔진을
관찰한다.

###### Static preflight
<!-- core-payload-level:4 -->

정적 점검 명령은 [RUN-0028 절차](../../03.runbooks/05.databases-and-storage/0028-management-database.md#steps)가
소유한다. 저장소 루트에서 실행하며, leaf 파일만 단독으로 렌더링하거나 기동하지 않는다.
승인된 runtime task 없이 init을 재실행하거나, credential을 회전하거나, HOME
데이터베이스를 조회하거나, broker queue를 변경하지 않는다.

###### Backup, recovery and upgrades
<!-- core-payload-level:4 -->

PostgreSQL은 global role과 모든 데이터베이스의 logical dump가 필요하다.
현재 자동 백업은 pgBackRest physical/WAL과 globals export, Valkey RDB이며 이 logical/AOF 요구를 전부 구현하지 않는다. 완전한 앱 정합 복원은 별도 승인·검증이 필요하다. Valkey는 완전한 AOF set/manifest 하나와 RDB checkpoint 하나가 필요하며,
incident owner가 지연된 대기 작업을 재실행해도 안전한지 판단해야 한다.
[RUN-0028](../../03.runbooks/05.databases-and-storage/0028-management-database.md)이 격리된 복구 순서와
애플리케이션 검증을 정의한다.

PostgreSQL major upgrade는 logical dump/restore 또는 별도로 승인된 다른
upstream 방법을 사용한다. minor 이미지 변경과 Valkey 변경도 release note,
backup, rollback이 필요하다. 새 major PostgreSQL 이미지를 기존 `PGDATA`에
연결하거나 실행 중인 데이터베이스 파일을 복사하지 않는다.

###### Official references
<!-- core-payload-level:4 -->

- [PostgreSQL backup and restore](https://www.postgresql.org/docs/current/backup.html)
- [pg_restore](https://www.postgresql.org/docs/current/app-pgrestore.html)
- [PostgreSQL upgrading](https://www.postgresql.org/docs/current/upgrading.html)
- [PostgreSQL license](https://www.postgresql.org/about/licence/)
- [Valkey persistence](https://valkey.io/topics/persistence/)

###### Exceptions
<!-- core-payload-level:4 -->

이 가이드는 별도 예외 절을 두지 않으며, 한계와 경계는 Environment와 Actions의 해당 본문과 Troubleshooting에 함께 적혀 있다.

##### Expected Results

정확한 root profile, service, health/resource 제어, writable-state 소유권,
secret reference, exposure, 엔진별 복구 경계를 확인한다. static pass는 구성
증거일 뿐이며, runtime과 restore는 별개로 남는다.

#### Troubleshooting

##### Symptoms

- consumer DB 연결 실패: `mng-pg` healthcheck(`pg_isready`)와 `mng-pg-init` 종료 코드를 먼저 확인한다. init은 base 서비스 role/database만 만들고 feature DB는 각 feature job이 만든다.
- Airflow/n8n queue 쓰기 오류: `maxmemory 128mb`·`noeviction` 한도에 도달했을 수 있다. key 삭제나 replay는 [RUN-0028](../../03.runbooks/05.databases-and-storage/0028-management-database.md)의 승인 경계를 따른다.
- exporter `pg_up`/`redis_up`이 0: monitor provision job과 monitor 계정 secret을 확인한다.

##### Next Action

증상이 계속되면 [RUN-0028](../../03.runbooks/05.databases-and-storage/0028-management-database.md)의 승인 경계와 복구 순서를 따른다.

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
