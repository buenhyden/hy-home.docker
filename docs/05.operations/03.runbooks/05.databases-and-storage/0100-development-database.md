---
title: "Development Database Source Preflight Runbook"
version: "1.2.1"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "RUN-0100"
parent_ids:
- "GDE-0100"
created: "2026-10-03"
next_review_at: "2027-05-13"
---

# Development Database Source Preflight Runbook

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

`dev-db` source 변경의 정적 사전 검사와 DEV 지표 경보·중지 절차를 다룬다.

`dev-db` source change를 검토하거나 runtime execution request를 준비할 때 사용한다.

##### Targets

- Artifact: `RUN-0100`; parent guide: `GDE-0100`.
- Governing source contract: POL-0100, REQ-0018과 PROD-AD-0024.
- Static implementation authority: `infra/04-data/dev-db/docker-compose.yml`.

- [Development database guide](../../01.guides/05.databases-and-storage/0100-development-database.md)
- [Development database policy](../../02.policies/05.databases-and-storage/0100-development-database.md)
- [Backup and restore runbook](../10.platform-and-backup/0021-backup-and-restore.md)

#### Preflight

##### Authority

현재 완료 범위는 소스 통합·정적 검증, 신규 dev/LAB 비밀 파일 20개 발급과
합성 격리 엔진의 기동·권한·오프라인 백업·별도 볼륨 복원이다.
HOME stanza·WAL·첫 full backup·격리 restore canary는 2026-10-08 통과했다([GDE-0021](../../01.guides/10.platform-and-backup/0021-backup-and-restore.md)).
HOME PITR, R2 복구, 실데이터 이관·전환, HOME 배포·기동·정지·재시작, 외부 프로젝트 계정 발급은 `NOT_RUN`이며 각각 별도 구체적 승인이 필요하다.

##### Environment

runtime request가 있으면 실행 전에 승인된 Docker context, project name, ports, networks,
volumes, bind paths, UID/GID, resource budget, exact cleanup 대상과 rollback target을
읽기 전용으로 재확인한다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | `dev-data` profile `config --quiet`와 세 unittest 실행 | 두 명령이 exit 0이고 source profile/secret reference/static grant·ACL contract가 일관됨 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | DEV 의도적 중지: `PROMETHEUS_DEV_DATA_EXPECTED`를 `off`로 바꾸고 Prometheus 재생성 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 3 | DEV 의도적 중지: `dev-data` 서비스를 내림 | DEV 대상은 계속 수집되어 그래프에 `off`로 보이고 장애 경보 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 4 | DEV 재가동: 서비스를 올린 뒤 값을 `on`으로 되돌리고 Prometheus 재생성 | 문서에 기록 없음 | `DevDatastoreUpWhileDeclaredOff`가 울리면 선언을 `on`으로 고침 |

저장소 root에서 working tree와 intended source를 확인한다. private `.env`, secret value,
rendered private Compose와 database content는 출력하지 않는다.

```bash
docker compose --env-file .env.example --profile dev-data config --quiet
python3 -m unittest tests.validation.test_dev_pg_provision tests.validation.test_dev_valkey_acl tests.validation.test_dev_data_boundary
```

두 명령이 exit 0이면 source profile, secret reference, static project grant/ACL contract가
일관됨을 기록한다. 이미지 빌드·컨테이너 health·확장 로드·격리 복원은 별도
퇴역한 Spec Task가 남긴 증거(삭제됨)를 기준으로 한다. 이 정적 명령만으로 HOME 도달성, WAL archive,
운영 복원 성공을 주장하지 않는다.

`perf_db` source는 `quality-results` profile의 `dev-perf-provision`과
[`perf` 계약](../../../../infra/04-data/dev-db/pg/perf/README.md)이 소유한다.
`testing` 선택만으로 개발 DB와 provision job을 시작하지 않는다.

외부 project provision은 manifest의 `project_id`, explicit DB/role, Valkey ACL prefix,
secret reference, quota와 approval state가 승인된 뒤에만 별도 task에서 실행한다. 앱 migration은
외부 workspace가 소유한다.

###### 앱 DB 계정 생성
<!-- core-payload-level:4 -->

개발 중인 앱의 계정은 [GDE-0100](../../01.guides/05.databases-and-storage/0100-development-database.md#앱-db-계정-만들기)의 계획에서 시작한다.

1. 계획 출력: `python3 scripts/operations/app-db-account.py plan --project-id hyhome-<앱> --cluster dev --runtime <docker|windows|undecided>`. exit 0이 아니면 `project_id`를 고친다.
2. 소유자: 출력의 `secret_files` 세 개를 만들고(`0640`), `registry_lines`를 공개 registry에 붙이고 날짜를 채운다. 에이전트는 비밀 파일과 registry 내용을 읽지 않는다.
3. PR: `manifest`를 `infra/04-data/dev-db/pg/provision/<project_id>.json`으로, `catalog_rows`를 secret catalog에, 세 비밀을 root와 dev-db Compose의 secret 정의에, `compose_job`을 dev-db Compose에 넣는다. secret catalog 시험과 `python3 infra/04-data/dev-db/pg/provision/project.py --validate-only <manifest>`가 통과해야 한다.
4. merge 뒤 소유자: 승인된 profile로 `apply` 명령을 실행한다. 다시 실행하면 비밀번호를 비밀 파일에 맞추므로 회전도 같은 명령이다.
5. 확인: `pg_roles`에서 네 역할과 연결 한도, `pg_database`에서 `<앱>_dev`의 CONNECT를 읽기 전용으로 읽는다.

`--cluster mng`는 계획만 출력하고 manifest를 만들지 않는다. `--runtime windows`의 LAN 경로는 P17 전환 전에 퇴역한 Spec Task가 설계했고 GDE-0100이 그 설계를 담으며, 프로그램과 로그인이 정해지고 소유자가 승인하기 전에는 게시하지 않는다. 되돌리기는 각 로그인 역할의 `ALTER ROLE <역할> NOLOGIN;`이다.

###### Windows 조회 계정 `win_opsflow_reader`
<!-- core-payload-level:4 -->

Windows .22의 DBeaver가 `opsflow_dev`의 `ops_flow`를 읽는 로그인이다.
`infra/04-data/dev-db/pg/provision/windows-reader.sql`을 profile
`windows-db-readers`의 `dev-pg-windows-reader-provision` job이 실행한다. job은 여러 번
실행해도 같은 권한을 남기고, 로그인이 접속할 수 있는 DB에서 임시 테이블을 만들 수 있으면
실패한다.

연결 프로필(비밀 없음): SSH 호스트 `192.168.0.13`, SSH 터널의 대상은
`127.0.0.1:25433`(`DEV_PG_HOST_PORT`), DB `opsflow_dev`(`postgres`는 거부된다),
사용자 `win_opsflow_reader`. 서버는 `ssl=off`이고 전송은 SSH가 암호화하므로
`sslmode`는 쓰지 않는다.

비밀번호 회전(소유자, 저장소 루트, 값은 출력하지 않는다):

```bash
umask 027
openssl rand -hex 20 | tr -d '\n' > secrets/db/dev-pg/win_opsflow_reader_password.txt
docker compose --profile windows-db-readers run --rm dev-pg-windows-reader-provision
```

job exit 0을 확인하고 DBeaver의 저장된 비밀번호를 바꾼다. 회귀 확인: 새 DBeaver 연결의
읽기, `pg_up{db_scope="dev"}`가 1,
`docker exec -u postgres dev-pg pgbackrest --stanza=dev info`가 정상, `opsflow`
프로젝트 역할의 접속.

철회(소유자 승인 뒤):

```bash
docker exec dev-pg psql -U postgres -c "ALTER ROLE win_opsflow_reader NOLOGIN"
```

다시 허용하려면 job을 다시 실행한다. 감사 쿼리는
[RUN-0028](0028-management-database.md)의 Windows 조회 계정 절과 같고 로그인
이름과 DB만 바꾼다.

###### 관측 경보와 의도적 중지
<!-- core-payload-level:4 -->

DEV 장애 경보는 `db_scope="dev"`이고 `expected_state="on"`일 때만 울리며, `DevDatastoreUpWhileDeclaredOff`만 `off` 선언 상태에서 울린다.
`expected_state`는 Prometheus 시작 시 루트 `.env`의
`PROMETHEUS_DEV_DATA_EXPECTED`(`on`|`off`)에서 온다.

| 경보 | 뜻 |
| --- | --- |
| `DevDatastoreExporterDown` | DEV를 켜 둔 상태에서 exporter를 5분 넘게 수집하지 못함 |
| `DevPostgresDown`, `DevValkeyDown` | exporter는 응답하지만 DEV DB 접속 실패(서버 중단, 비밀번호 또는 ACL 불일치) |
| `DevDatastoreUpWhileDeclaredOff` | `off`로 선언했는데 DEV가 1시간 넘게 응답함; 이 동안 DEV 장애가 경보되지 않으므로 선언을 `on`으로 고친다 |

DEV를 일부러 내릴 때:

1. `.env`의 `PROMETHEUS_DEV_DATA_EXPECTED`를 `off`로 바꾸고 Prometheus를 재생성한다.
2. `dev-data` 서비스를 내린다. DEV 대상은 계속 수집되어 그래프에 `off`로 보이고
   장애 경보는 없다.
3. 다시 올릴 때는 서비스를 올린 뒤 값을 `on`으로 되돌리고 Prometheus를 재생성한다.

`dev_pg_monitor`(`dev-pg-exporter`)와 `devmonitor`(`dev-valkey-exporter`) 비밀번호 회전은 MNG와 같은 순서다. 비밀 파일을
바꾸고 `dev-pg-monitor-provision`을 다시 실행하거나 `dev-valkey`를 재생성한 뒤
exporter를 재생성한다.

##### Stop Conditions

`down -v`, volume prune, 기존 management state 재연결, retention
축소, credential rotation은 이 runbook의 source-only 단계에서 금지한다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

`config --quiet`와 unittest 두 명령이 모두 exit 0이어야 한다. source profile, secret reference, static project grant/ACL contract가 일관되어야 한다.

###### Evidence
<!-- core-payload-level:4 -->

Task에는 source SHA, changed paths, 명령, exit code, 실행 시각, 정적·격리 결과와
운영 `NOT_RUN` 경계를 각각 기록한다. secret 값, private file 내용, raw log, DB row,
resolved mount path는 기록하지 않는다.

##### Unverified Conditions

이 runbook은 아래 항목을 아직 관측하지 않았다.

- 이미지 빌드, 컨테이너 health, 확장 로드, 격리 복원: 이 정적 명령으로는 입증되지 않으며 퇴역한 Spec Task 증거(삭제됨)를 기준으로 한다. 이 문서에는 해당 실행 결과가 기록되어 있지 않다.
- HOME stanza·WAL·첫 full backup·격리 restore canary는 2026-10-08 통과했다(GDE-0021). HOME 도달성, HOME PITR, R2 복구, 실데이터 이관·전환은 `NOT_RUN`이며 각각 별도 Task의 실행 evidence가 있어야 한다.
- DEV 의도적 중지/재가동과 monitor 비밀번호 회전: live 변경이며 실행 결과가 기록되어 있지 않다. 경보 상태와 exporter 재수집 관측이 필요하다.
- 외부 project provision: manifest 승인 후 별도 task에서만 실행하며 이 문서에는 실행 기록이 없다.

#### Escalation

##### Next Owner

Compose render failure, ambiguous project identity, secret/mount ownership drift, host port/network
collision, insufficient resource evidence, unsupported image/extension/backup compatibility,
grant isolation failure, current management dependency 발견 시 중단하고 @buenhyden에게
target, source SHA, failure signal, proposed approval boundary를 전달한다.

##### Recovery or Forward Repair

source 문제는 runtime mutation 전에 source patch를 되돌려 static checks를 재실행한다.
runtime activation 뒤의 rollback은 해당 승인 task의 preserved volume, compatible image,
consumer impact와 recovery point를 사용한다. source rollback은 schema, data, ACL 또는
credential rollback을 보장하지 않는다.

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
