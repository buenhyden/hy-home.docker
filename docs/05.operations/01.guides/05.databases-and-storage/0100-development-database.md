---
title: "Development Database Usage Guide"
version: "1.2.2"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "GDE-0100"
parent_ids:
- "POL-0100"
implementation_services:
  infra/04-data/dev-db/docker-compose.yml:
  - "dev-pg"
  - "dev-platform-provision"
  - "dev-perf-provision"
  - "dev-pg-monitor-provision"
  - "dev-pg-windows-reader-provision"
  - "dev-pg-exporter"
  - "dev-valkey"
  - "dev-valkey-exporter"
created: "2026-10-03"
next_review_at: "2027-05-13"
---

# Development Database Usage Guide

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

미래 외부 프로젝트의 개발 DB를 준비하는 운영자와 프로젝트 소유자. `dev-db`의 구성 경계, 최소 권한 원칙, 정적 검사 방법, HOME 실행 전 승인 범위를 이해할 때 읽는다.

##### Outcome

`dev-db`는 미래 외부 프로젝트의 업무 데이터를 위한 선택형 개발 엔진이다.
관리 서비스 metadata·세션·관리 queue는 `mng-db`에 계속 남는다. `app_db`는 신규
프로젝트의 공용 DB가 아니며, 현재 source integration은 그 DB의 삭제·이관·전환을
승인하지 않는다.

미래 외부 프로젝트의 개발 DB를 준비하는 운영자와 프로젝트 소유자를 위한 문서다. 목표는
`dev-db`의 구성 경계, 최소 권한 원칙, 정적 검사 방법과 HOME 실행 전에 필요한 승인
범위를 이해하는 것이다.

###### Boundaries
<!-- core-payload-level:4 -->

- Artifact: `GDE-0100`; governing policy: `POL-0100`.
- Source contract: POL-0100과 REQ-0018; architecture context: `PROD-AD-0024`.
- Runtime authority: `infra/04-data/dev-db/docker-compose.yml`.

- [Development database policy](../../02.policies/05.databases-and-storage/0100-development-database.md)
- [Development database source preflight](../../03.runbooks/05.databases-and-storage/0100-development-database.md)
- [Management database guide](0028-management-database.md)
- [Development database package](../../../../infra/04-data/dev-db/README.md)

#### Prerequisites

##### Environment

[`infra/04-data/dev-db/docker-compose.yml`](../../../../infra/04-data/dev-db/docker-compose.yml)은
TimescaleDB Community 기반 `dev-pg`, 승인된 내부 fixture의 계정·DB를 만드는
`dev-platform-provision`, 공용 시험 결과의 `dev-perf-provision`, project ACL을 적용하는
`dev-valkey`를 소유한다. 지표는 exporter 둘이 Prometheus에 제공한다(`dev-pg-exporter`는 `dev-pg`와 같은 세 profile, `dev-valkey-exporter`는 `dev-data`만). `dev-pg-monitor-provision`이 통계·설정 읽기 권한만 가진 `dev_pg_monitor` role을 만들고, `dev-pg-exporter`(`9187`)가 이 role로 접속한다. `dev-valkey-exporter`(`9121`)는 읽기 전용 `devmonitor` ACL 사용자로 접속한다. 두 exporter는 관리자 비밀을 받지 않고 각자의 monitor secret(`dev_pg_monitor_password`, `dev_valkey_monitor_password`)만 쓴다. 두 exporter는 `dev_data_net`과 `obs_net`에 붙고 호스트 포트는 없다. DB 서비스는 `dev_data_net`과 독립 bind-backed state(`dev-pg-data`, `dev-valkey-data`)를 사용한다(`dev-pg`는 내부 `opsflow_notifier_db_net`에도 붙는다). `dev-pg`는 `dev-data`, `analytics-engineering`, `quality-results`에서, `dev-valkey`는 `dev-data`에서만 선택되며, host port는 `dev-pg`의 `127.0.0.1:${DEV_PG_HOST_PORT:-25433}`뿐이다. 내부 fixture
`hyhome-platform` project의 `platform_dev` database role은
`dev_pg_platform_migrator_password`, `dev_pg_platform_runtime_password`,
`dev_pg_platform_reader_password`를 쓴다. 함수 전용 `hyhome-opsflow` project의 로그인 네 개는
`dev_pg_opsflow_{migrator,ingest,notifier,reader}_password`를 쓰며, 같은 provision job에 mount만 되어 있다
(entrypoint는 `platform.json`; Opsflow 적용은 owner 승인 아래 `opsflow.json`으로 별도 실행한다).
image, profile, host exposure, resource limit, mount 및 secret reference는 Compose와
각 엔진 README가 권위다.

Windows 운영자(.22)는 DBeaver의 SSH 터널로 `127.0.0.1:25433`에 붙는다. `dev-pg-windows-reader-provision`(profile `windows-db-readers`, 명시 실행만)이 읽기 전용 로그인 `win_opsflow_reader`를 만든다. 이 계정은 `opsflow_dev`의 CONNECT, `ops_flow` 스키마 USAGE와 테이블·시퀀스 SELECT(소유 역할 `opsflow_owner`가 앞으로 만드는 테이블 포함)만 갖고, 프로젝트 역할을 재사용하지 않으며, 모든 세션이 읽기 전용이다. 되돌리기: `ALTER ROLE win_opsflow_reader NOLOGIN;`.

현재 외부 프로젝트에는 DB, role, Valkey ACL을 만들지 않는다. 승인된 project manifest가
명시적 `project_id`, DB 이름, owner/migrator/runtime/reader, Valkey user/prefix를 제공할
때만 infra provision을 확장한다. 앱 migration, 업무 schema, fixture와 E2E는 외부
Project-Template-derived workspace의 소유다.

`dev-perf-provision`은 명시적 `quality-results` profile에서 `perf_db`와 `quality`
schema를 준비한다. 해당 job의 실행과 프로젝트별 결과 writer/reader/verdict LOGIN
발급은 별도 운영 승인 범위다. `quality-results`를 `testing`에 암묵적으로 포함하지 않는다.

`dev-platform-provision`은 `analytics-engineering` profile에서만 내부
`platform_dev` fixture를 만들 수 있다. 이는 dbt/CDC source contract 확인용이며 외부
앱 provision이나 HOME cutover가 아니다. runtime과 reader는 schema/database owner가
아니며 migration 계정도 아니다.

##### Authority

필요한 secret은 `dev_pg_platform_migrator_password`, `dev_pg_platform_runtime_password`, `dev_pg_platform_reader_password`와 `dev_pg_opsflow_{migrator,ingest,notifier,reader}_password`다. Opsflow 적용, credential 발급·회전, `quality-results` provision은 각각 별도 owner 승인 범위다.

#### Procedure

##### Steps

###### Actions
<!-- core-payload-level:4 -->

정상 사용 절차는 아래 항목에 정리한다.

###### 시간 데이터 계약
<!-- core-payload-level:4 -->

현재 `platform_dev`에는 승인된 hypertable이 없고 provision은 Timescale 확장만 준비한다. 외부 앱 migration이 시간 이력 테이블을 소유할 때 다음 항목을 프로젝트 계약에 명시한다. 사용자·권한·구독·outbox는 필요가 입증되지 않으면 일반 관계형 테이블로 유지한다.

- 저장 시각은 UTC `timestamptz`로 정규화하고 입력 timezone·단위(`ns/us/ms/s`)를 명시한다. PostgreSQL의 microsecond 정밀도를 넘는 원본 `ns` 값은 별도 원본 열/객체에 보존한다.
- 이력의 event time은 `NOT NULL`로 검증하고, 선택 속성의 NULL 의미와 중복 식별자·재적재 시 upsert 기준을 계약으로 정한다. 늦게 온 이벤트의 허용 창, 재집계·재처리·백필 책임도 정의한다.
- hypertable을 승인하는 경우 시간 partition column을 모든 unique/primary key에 포함하고, chunk interval·인덱스·compression·continuous aggregate refresh window를 함께 시험한다. raw retention은 refresh window보다 짧게 줄이지 않으며 데이터 삭제 정책 활성화는 별도 승인한다.
- 실제 표본량·쿼리·디스크·WAL을 관측해 chunk와 retention을 조정한다. 현재 수치는 실측 성능 순위나 보존 승인으로 사용하지 않는다.

pgBackRest repository mount와 secret reference는 소스에 선언되어 있다.
퇴역한 Spec Task의 합성 격리 환경(당시 `archive_mode=off`)에서는 오프라인 전체 백업과 별도 볼륨 복원을
확인했고, 온라인 백업은 의도대로 거절됐다. 현재 source는 `archive_mode=on`과 `dev` stanza로 WAL을 보관한다. HOME stanza·WAL·첫 full backup·격리
restore canary는 2026-10-08 통과했다([GDE-0021](../10.platform-and-backup/0021-backup-and-restore.md)). HOME PITR, R2 복구, 실데이터 이관·전환은
`NOT_RUN`이다. 관리 DB 복구, HOME 서비스 기동·정지·재시작, 기존 자격 증명 회전은 실행하지 않았으며 별도 승인 범위다.

###### 앱 DB 계정 만들기
<!-- core-payload-level:4 -->

개발 중인 앱이 DB 계정을 필요로 하면, 앱 이름·대상 클러스터·계정·실행 위치가 아직 정해지지 않았더라도 같은 절차로 시작한다. 먼저 `project_id`(예: `hyhome-<앱>`)만 정하고 계획을 출력한다.

```bash
python3 scripts/operations/app-db-account.py plan --project-id hyhome-<앱> --cluster dev --runtime undecided
```

스크립트는 아무것도 쓰지 않고 비밀 값을 읽지 않는다. 출력은 JSON이며 다음을 담는다.

- `manifest`: dev-pg project 엔진(`infra/04-data/dev-db/pg/provision/project.py`)의 `validate()`를 통과한 schema v1 manifest. DB는 `<앱>_dev`, schema는 `app`, 역할은 `owner`(NOLOGIN, 객체 소유), `migrator`(DDL, 연결 2), `runtime`(앱 DML, 연결 10), `reader`(조회, 연결 5)이다.
- `secret_files`: 소유자가 만들 비밀 파일 세 개(`secrets/db/dev-pg/<앱>_<역할>_password.txt`, 권한 `0640`).
- `catalog_rows`, `registry_lines`: 다음 빈 `PG-*` ID로 만든 catalog 행 초안과 공개 registry에 붙일 행. 값 칸은 `(비어있음)`이고 날짜는 `YYYY-MM-DD`로 남아 있다.
- `compose_job`, `apply`: `dev-platform-provision`을 본뜬 one-shot job과 실행 명령.
- `lan_route`(`--runtime windows`일 때만): Windows 프로그램용 LAN 경로 점검표. 소유자 승인 전에는 게시하지 않는다.

정해지지 않은 항목은 다음처럼 다룬다.

| 미정 항목 | 처리 |
| --- | --- |
| 앱 이름 | `project_id`만 정하면 DB·역할·비밀 이름이 모두 거기서 나온다. 이름이 바뀌면 계획을 다시 출력한다. |
| 대상 클러스터 | 개발 중인 앱은 `dev`(dev-pg)가 기본이다. `mng`는 project 엔진이 없어 manifest 대신 수동 경로를 출력하며, 그 경우 소유자가 승인한 별도 SQL과 job이 필요하다([GDE-0028](0028-management-database.md)). |
| 필요한 계정 | 네 역할이 기본이다. 쓰지 않는 역할도 만들어 두고 비밀번호만 보관한다. 역할을 빼거나 더하려면 엔진 변경이 먼저다. |
| 실행 위치 | `docker`는 `dev_data_net`에 붙여 `dev-pg:5432`로 접속한다. `windows`는 수용된 SSH 터널로 접속한다. SSH를 쓸 수 없는 이름 있는 프로그램이 확인될 때만 별도 LAN 경로를 설계한다. `undecided`면 계정까지만 만든다. |

실제 계정을 만드는 순서는 [RUN-0100](../../03.runbooks/05.databases-and-storage/0100-development-database.md#steps)이 소유한다. 비밀 파일과 공개 registry 행은 소유자가 만들고, 계정 생성은 운영 DB 변경이므로 소유자 승인 뒤 소유자가 job을 실행한다.

###### Exceptions
<!-- core-payload-level:4 -->

이 가이드는 별도 예외 절을 두지 않으며, 한계와 경계는 Environment와 Actions의 해당 본문과 Troubleshooting에 함께 적혀 있다.

##### Expected Results

저장소 root에서 정적 Compose와 permission contract만 확인한다. 명령은
[RUN-0100 절차](../../03.runbooks/05.databases-and-storage/0100-development-database.md#steps)가 소유한다. 이 검사는
컨테이너를 시작하거나 private environment를 출력하지 않는다.

`dev-data`는 HOME의 기존 `dev` profile과 별도다. 현재 root candidate 선택에 새 엔진을
포함하거나 profile을 변경하지 않는다. `dev-pg` readiness는 연결 수락만 확인하며 extension,
project grant, 백업 또는 application readiness를 증명하지 않는다.

`dev-pg`는 `archive_mode=on`으로 시작한다. 새 호스트에서 `dev-data`를 처음 올리기 전에
RUN-0021의 순서대로 repository 최상위 디렉터리를 `70:70 0750`으로 두고 `dev` stanza를
만든다. stanza 없이 시작하면 `archive_timeout`(300초)마다 archive가 실패하고, `pg_wal`이 쌓인다.
`archive-push-queue-max=2GiB`를 넘는 WAL은 버려지고 그 구간은 PITR 공백이 된다([POL-0021](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md)).

#### Troubleshooting

##### Symptoms

- `dev-pg` 디스크 증가·archive 실패 로그: `dev` stanza와 `${BACKUP_STATE_REPO_DIR}/dev-pgbackrest` 권한을 확인하고 [RUN-0100](../../03.runbooks/05.databases-and-storage/0100-development-database.md)과 RUN-0021로 넘긴다.
- exporter `pg_up`/`redis_up`이 0: `dev-pg-monitor-provision` 종료 코드와 monitor secret을 확인한다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

정적 소스 사전 검사와 HOME 실행 경계는 [RUN-0100](../../03.runbooks/05.databases-and-storage/0100-development-database.md)이
소유한다. 합성 격리 검사 증거는 퇴역한 Spec Task가 기록했다(삭제됨). HOME stanza·WAL·첫 full backup·격리 restore
canary는 2026-10-08 통과했다([GDE-0021](../10.platform-and-backup/0021-backup-and-restore.md)). HOME PITR, R2 복구, 실데이터 이관·전환, HOME 기동, 실제 프로젝트 provision은 `NOT_RUN`이며 별도 승인이 필요하다.

##### Next Action

디스크 증가·archive 실패는 [RUN-0100](../../03.runbooks/05.databases-and-storage/0100-development-database.md)과 RUN-0021로 넘긴다. HOME 기동, 프로젝트 provision, 백업/복원, 이관, 전환은 별도 승인이 필요하다.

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
