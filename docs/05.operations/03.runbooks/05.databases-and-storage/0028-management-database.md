---
title: "Management Database Health and Init Runbook"
version: "2.2.0"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-06"
layer: "operations"
artifact_id: "RUN-0028"
parent_ids:
- "GDE-0028"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Management Database Health and Recovery Runbook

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

management database의 정적 진단, 계획된 백업·격리 복구, monitor 계정과 경보 대응 절차를 다룬다.

승인된 정적 진단, 백업 계획 또는 정확히 이 주제에 해당하는 격리 복구에 사용한다.

##### Targets

- Artifact: `RUN-0028`; parent guide: `GDE-0028`.
- 날짜가 기록된 verification record가 실행 사실을 명시하지 않는 한 절차는 계획 상태다.

- [Domain catalog](../../README.md)
- [Policy](../../02.policies/05.databases-and-storage/0028-management-database.md)
- [PostgreSQL backup and restore](https://www.postgresql.org/docs/current/backup.html)
- [pg_restore](https://www.postgresql.org/docs/current/app-pgrestore.html)
- [Valkey persistence](https://valkey.io/topics/persistence/)

#### Preflight

##### Authority

실 쓰기, 복원, cutover, 정리, credential 변경은 별도 승인된 task가 필요하다.

대상: `mng-pg`, `mng-pg-exporter`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-valkey`, `mng-valkey-exporter`. 운영 checkout의 repository root와 승인된 Docker context를 확인한다. static source 점검만 승인된 경우 모든 runtime command는 NOT_RUN이다. raw log, rendered Compose, SQL/문서/벡터 payload, credential URI는 evidence에 붙이지 않고 결과·시간·target·source revision·종료 코드만 요약한다.

기동/정지는 [GDE-0099](../../01.guides/01.common/0099-system-operations.md#selection-and-readiness)와 [POL-0006](../../02.policies/01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary)의 consumer 영향·graceful shutdown 계약을 적용한다. 아래 재기동 예시는 정확한 daemon과 의존성 정상 상태를 owner가 승인했을 때만 사용한다. init/key-generator/provisioning job은 DDL·cluster identity·bucket policy를 변경하므로 routine restart 대상에서 제외한다. `--no-deps`는 이미 준비된 dependency를 유지할 때만 쓰며 최초 provisioning을 대신하지 않는다.

##### Environment

Steps의 첫 코드 블록에서 `config --quiet`와 `config --services`는 렌더링과 서비스 목록만 확인하며, 완전히 렌더링된 configuration은 출력하지 않는다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Planned PostgreSQL backup: consumer 시간대 확보, role과 database 조사 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | Planned PostgreSQL backup: cluster globals와 각 database를 복원 가능한 logical format으로 dump | 문서에 기록 없음 | 실행 중인 `PGDATA`를 raw로 복사하지 않고 Stop Conditions에 따라 escalation |
| 3 | Planned PostgreSQL backup: 버전/이름/크기/종료 상태/해시 기록, 암호화된 destination에 저장 | source/server·client 버전, dump 크기, 종료 상태, 해시 기록 | 비밀번호를 인자나 evidence에 남기지 않음, 불명확하면 escalation |
| 4 | Planned PostgreSQL isolated restore: 애플리케이션 경로 없는 호환 버전의 빈 격리 target과 최소 권한 operator 준비 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | Planned PostgreSQL isolated restore: dump source 신뢰 검사 후 globals/role부터 database 복원 | 문서에 기록 없음 | dump source를 신뢰할 수 없으면 복원하지 않고 escalation |
| 6 | Planned PostgreSQL isolated restore: role/grant/schema/extension/table·row 개수/애플리케이션 읽기 검증 | 문서에 기록 없음 | owner 승인 없이 consumer disposable 확인에 연결하지 않음 |
| 7 | Planned PostgreSQL isolated restore: recovery point와 소요 시간 기록, cutover 시 writer 중지 후 최종 dump | recovery point와 소요 시간 기록 | rollback을 위해 이전 volume 보존 |
| 8 | Planned Valkey backup and restore: workflow producer/worker를 일시 중지/drain하고 대기 job 처리 방침 문서화 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 9 | Planned Valkey backup and restore: RDB checkpoint 생성/확인 후 전체 AOF 디렉터리와 manifest 복사 | 해시와 persistence 설정 기록 | AOF rewrite를 가로지르지 않음, 불명확하면 escalation |
| 10 | Planned Valkey backup and restore: 빈 격리 Valkey target에 복원하고 key/type/TTL 개수와 disposable 읽기/쓰기/삭제 확인 | 정상 로드와 key/type/TTL 개수 확인 | 문서에 기록 없음 |
| 11 | Planned Valkey backup and restore: workflow owner 승인 전 stale queue를 active worker에 연결하지 않음 | 문서에 기록 없음 | 승인 없이는 연결하지 않고 escalation |
| 12 | monitor 비밀번호 회전: `monitor_password.txt`를 base64 문자(16자 이상) 새 값으로 교체 | 문서에 기록 없음 | 다른 문자가 섞이면 provision job이 계정 변경 전에 거부 |
| 13 | monitor 비밀번호 회전: `mng-pg-monitor-provision` 재실행 후 `mng-pg-exporter` 재생성 | provision job이 exit 0 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 14 | monitor 비밀번호 회전: Valkey `monitor_password.txt` 교체 후 `mng-valkey`와 `mng-valkey-exporter` 재생성 | 공유 소비자가 잠시 다시 연결됨 | 문서에 기록 없음 |
| 15 | monitor 비밀번호 회전: `pg_up`과 `redis_up` 복귀 확인 | `pg_up{db_scope="mng"}`와 `redis_up{db_scope="mng"}`가 1 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |

저장소 루트에서 실행한다.

```bash
docker compose --env-file .env.example --profile mng config --quiet
docker compose --env-file .env.example --profile mng config --services
```

두 엔진, `mng-pg-init`, `mng-pg-monitor-provision`, 두 exporter, 분리된 persistent volume(`mng-pg-data`, `mng-valkey-data`), pgBackRest repository bind(`${BACKUP_STATE_REPO_DIR}/pgbackrest`), secret 참조, health check,
`mng_data_net`을 확인한다. 환경 변수 치환으로 private value가 노출될 수 있는
완전히 렌더링된 configuration은 출력하지 않는다.

###### Planned PostgreSQL backup
<!-- core-payload-level:4 -->

1. consumer를 고려한 시간대를 확보하고 role과 `postgres`, `n8n`,
   `keycloak`, `airflow`, `sonarqube`, 그리고 설정된 애플리케이션
   database를 조사한다. 이 목록이 전부라고 가정하지 말고 추가 항목을 찾는다.
2. 호환되는 PostgreSQL client를 사용해 cluster globals와 각 database를 복원
   가능한 logical format으로 dump한다. 실행 중인 `PGDATA`를 raw로 복사하지 않는다.
3. source/server 및 client 버전, database 이름, 크기, dump 크기, 종료 상태,
   해시를 기록한다. 산출물은 별도의 암호화된 destination에 저장하고 비밀번호는
   인자나 evidence에 남기지 않는다.

###### Planned PostgreSQL isolated restore
<!-- core-payload-level:4 -->

1. 애플리케이션 경로가 없는 지원되는 호환 버전의 빈 격리 target을 준비한다.
   최소 권한 restore operator를 사용한다.
2. `pg_restore`는 source superuser가 선택한 문장을 실행할 수 있으므로 dump
   source를 신뢰할 수 있는지 검사한다. globals/role을 먼저 복원한 뒤 의존성
   순서에 맞춰 각 database를 생성하고 복원한다.
3. role과 grant, schema object, extension 가용성, table/row 개수, 선택한
   애플리케이션 읽기를 검증한다. Keycloak, Airflow, n8n, SonarQube의
   disposable 확인은 해당 owner가 승인한 경우에만 연결한다.
4. recovery point와 소요 시간을 기록한다. 별도 cutover에서 writer를 일시
   중지하고 최종 dump를 뜬 뒤 consumer를 전환하며, rollback을 위해 이전
   volume을 보존한다.

###### Planned Valkey backup and restore
<!-- core-payload-level:4 -->

1. workflow producer/worker를 일시 중지하거나 drain하고, 대기 중인 job을
   재생할지 폐기할지 문서화한다.
2. RDB checkpoint를 생성/확인하고 AOF rewrite를 가로지르지 않은 상태로 전체
   AOF 디렉터리와 manifest를 복사한다. 해시와 persistence 설정을 기록한다.
3. 전체 세트를 비어 있는 격리된 호환 Valkey target에 복원한다. 정상 로드,
   key/type/TTL 개수, disposable 읽기/쓰기/삭제 테스트를 확인한다.
4. workflow owner의 승인 없이는 복원된 stale queue 상태를 active worker에
   연결하지 않는다.

###### 관측 경보와 monitor 계정
<!-- core-payload-level:4 -->

`mng-pg-exporter`와 `mng-valkey-exporter`는 관리자 비밀 대신 `mng_pg_monitor`
role과 `mngmonitor` ACL 사용자로 접속한다. 경보는 `db_scope="mng"`로 구분한다.

| 경보 | 뜻 | 먼저 볼 것 |
| --- | --- | --- |
| `MngDatastoreExporterDown` | Prometheus가 exporter를 수집하지 못함(`up=0`) | exporter 컨테이너 상태와 재시작 반복, `obs_net` 연결 |
| `PostgresDown` | exporter는 응답하지만 `mng-pg` 접속 실패(`pg_up=0`) | `mng-pg` health, monitor 비밀번호 불일치, 연결 한도 3 |
| `ValkeyDown` | exporter는 응답하지만 `mng-valkey` 접속 실패(`redis_up=0`) | `mng-valkey` health, `mngmonitor` 비밀번호 불일치 |
| `PostgresqlExporterError` | 마지막 수집에 오류가 있음 | `pg_scrape_collector_success`가 0인 collector와 role 권한 |

monitor 비밀번호 회전은 다음 순서다. 비밀 값은 출력하지 않는다.

1. `secrets/db/mng-pg/monitor_password.txt`를 base64 문자(16자 이상)의 새 값으로
   바꾼다. 다른 문자가 섞이면 provision job이 계정을 바꾸기 전에 거부한다.
2. `mng-pg-monitor-provision`을 다시 실행해 exit 0을 확인하고 `mng-pg-exporter`를
   재생성한다.
3. Valkey는 `secrets/db/mng-valkey/monitor_password.txt`를 바꾸고 `mng-valkey`를
   재생성한 뒤(ACL은 시작할 때 렌더링된다; 공유 소비자가 잠시 다시 연결된다)
   `mng-valkey-exporter`를 재생성한다.
4. `pg_up{db_scope="mng"}`와 `redis_up{db_scope="mng"}`가 1로 돌아오는지 확인한다.

###### Windows 조회 계정 `win_ops_reader`
<!-- core-payload-level:4 -->

Windows .22의 DBeaver가 쓰는 읽기 전용 로그인이다(SPEC-0276 TSK-0040).
`infra/04-data/mng-db/pg/provision/windows-reader.sql`을 profile
`windows-db-readers`의 `mng-pg-windows-reader-provision` job이 실행한다. job은
여러 번 실행해도 같은 권한을 남기고, 로그인이 접속할 수 있는 DB에서 임시 테이블을 만들 수
있으면 실패한다.

연결 프로필(비밀 없음): SSH 호스트 `192.168.0.13`, 사용자는 소유자 계정, SSH 터널의
대상은 `127.0.0.1:25432`(`POSTGRES_HOST_PORT`); DB는 `postgres` 또는 조회할 운영 DB
(airflow, app_db, mlflow, n8n, pact_broker, sonarqube, superset), 사용자
`win_ops_reader`. 서버는 `ssl=off`이고 전송은 SSH가 암호화하므로 `sslmode`는 쓰지
않는다. keycloak은 거부된다.

비밀번호 회전(소유자, 저장소 루트, 값은 출력하지 않는다):

```bash
umask 027
openssl rand -hex 20 | tr -d '\n' > secrets/db/mng-pg/win_ops_reader_password.txt
docker compose --profile windows-db-readers run --rm mng-pg-windows-reader-provision
```

job exit 0을 확인하고 DBeaver의 저장된 비밀번호를 바꾼다. 회귀 확인: 기존 세션이 아닌
새 DBeaver 연결의 읽기, `pg_up{db_scope="mng"}`가 1,
`docker exec -u postgres mng-pg pgbackrest --stanza=mng info`가 정상, 내부 앱
컨테이너 healthy.

철회(소유자 승인 뒤):

```bash
docker exec mng-pg psql -U postgres -c "ALTER ROLE win_ops_reader NOLOGIN"
```

다시 허용하려면 job을 다시 실행한다(job이 `LOGIN`을 되돌린다). 감사 쿼리: 로그인이
CONNECT와 TEMP를 함께 가진 DB가 없어야 하고, 조회 가능한 DB에 PUBLIC EXECUTE가 열린
`SECURITY DEFINER` 함수가 없어야 한다(있으면 그 함수로 쓰기가 가능하다).

```bash
docker exec mng-pg psql -U postgres -At -c "select datname from pg_database where has_database_privilege('win_ops_reader', datname, 'CONNECT') and has_database_privilege('win_ops_reader', datname, 'TEMP')"
docker exec mng-pg psql -U postgres -d <db> -At -c "select n.nspname, p.proname from pg_proc p join pg_namespace n on n.oid = p.pronamespace where p.prosecdef and n.nspname not in ('pg_catalog', 'information_schema') and (p.proacl is null or exists (select 1 from aclexplode(p.proacl) a where a.grantee = 0 and a.privilege_type = 'EXECUTE'))"
```

##### Stop Conditions

Upgrade/config 변경은 declared image/build/entrypoint와 mount를 비교하고 release 호환성·보존된 recovery point를 승인받은 뒤 대상만 적용한다. Git/image rollback은 schema/data/credential rollback이 아니다. 예상 health와 실제 사용자 기능이 다르거나 data/backup/ownership/credential이 불명확하면 중단하고 @buenhyden에게 scope·실패 신호·다음 검토를 전달한다. 실패한 복원 target과 증거는 보존하며 cleanup은 원래 기록한 identity를 확인한 소유 artifact만 별도 승인한다. 새로운 restore executor·client·network를 즉석에서 만들지 않는다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

`pg_up{db_scope="mng"}`와 `redis_up{db_scope="mng"}`가 1로 돌아오는지 확인한다.

###### Evidence
<!-- core-payload-level:4 -->

source revision/version, 범위, timestamp, manifest/checksum 요약, 명령과 종료
상태, 검증 결과, 관측된 recovery point/시간, 미검증 gap을 모두 기록한다.
secret, raw payload, private resolved path는 제외한다.

##### Unverified Conditions

이 runbook은 아래 항목을 아직 관측하지 않았다.

- PostgreSQL backup/restore: Planned로 표기되어 있고 이 문서에는 실행 결과가 기록되어 있지 않다. 격리 target에서 role/grant, extension, table/row 개수 일치와 recovery point 기록이 있으면 검증된다.
- Valkey backup/restore: Planned이며 실행 결과가 기록되어 있지 않다. 격리 target의 정상 로드와 key/type/TTL 개수, disposable 읽기/쓰기/삭제 결과가 필요하다.
- monitor 비밀번호 회전: live 비밀과 서비스 재생성을 바꾸는 절차이며 실행 기록이 없다. provision job exit 0과 `pg_up`/`redis_up`이 1로 복귀한 관측이 필요하다.
- 경보 4종(`MngDatastoreExporterDown` 등): 실제 발생 시 대응한 기록이 없다.

#### Escalation

##### Next Owner

database 누락, dump 오류, 지원되지 않는 extension, ownership drift, AOF
truncation/repair prompt, checksum mismatch, 또는 모호한 queue semantics에서
중단한다. 이 문서에 설명한 recovery는 이번 문서 수정 task에서 실행하지 않았다.

##### Recovery or Forward Repair

cutover가 실패하면 consumer를 검증된 이전 HOME 엔진과 volume으로 되돌리고
격리된 restore는 client로부터 계속 차단해 둔다. cutover는 owner
승인, 최종 consistency capture, 애플리케이션 검증, 보존된 rollback window
이후에만 실행한다.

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
