---
title: "Management Database (mng-db)"
version: "2.3.4"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2025-12-03"
---

# Management database

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

독자는 아래 역할 본문에서 이 문서가 제공하는 정보와 판단을 확인합니다.

### 책임과 적용 범위

적용 대상과 유지 책임은 frontmatter와 역할 본문의 범위 선언이 소유합니다.

## 내용 계약

### 입력과 전제

실제 입력과 전제는 아래 역할 본문의 해당 항목을 따릅니다.

### 본문과 규칙

#### Service

##### Purpose

###### Overview
<!-- core-payload-level:4 -->

이 패키지는 저장소의 HOME 관리 PostgreSQL과 Valkey를 정의합니다.

###### Audience
<!-- core-payload-level:4 -->

공유 관리 상태의 operator와 maintainer를 대상으로 합니다.

###### Scope
<!-- core-payload-level:4 -->

[`docker-compose.yml`](docker-compose.yml)이 HOME `mng-pg`, `mng-pg-init`,
`mng-pg-exporter`, `mng-valkey`, `mng-valkey-exporter`와 명시 실행용
`mng-pg-windows-reader-provision`(profile `windows-db-readers`)을 정의합니다. `mng`,
`core`, `dev`, `local` profile이 두 엔진/init과 기존 monitor provisioner·exporter를
함께 선택합니다. `mlops`, `data-science`, `contract-testing`, `bi`도
`mng-pg`·`mng-pg-init`과 monitor provisioner·exporter를 선택합니다. 선언된 `mng-pg`
명령은 CDC와 pgBackRest로의 연속 WAL 아카이빙을 위해 logical WAL
(`wal_level=logical`과 slot, sender, retention cap)을 활성화합니다. 실행 중인
인스턴스는 승인된 재생성 전까지 이전 설정을 유지합니다.

`mng-pg`는 일반 PostgreSQL 이미지에 고정된 Alpine pgBackRest 패키지를 더한
`pg/backup/Dockerfile`로 빌드되므로, `archive_command`는 서버 내부에서
`postgres` 사용자(UID/GID 70)로 실행됩니다. `pg/backup/pgbackrest.conf`는
`/var/lib/pgbackrest`의 암호화된 repository를 사용하는 stanza `mng`를
정의하며 다른 물리 디스크의 `${BACKUP_STATE_REPO_DIR}/pgbackrest`에
바인딩됩니다(`create_host_path: false`). `pg/backup/entrypoint.sh`는 공식
entrypoint가 시작되기 전에 `pgbackrest_cipher_pass` secret을
`/tmp/pgbackrest/conf.d` 아래 0600 include 파일에 씁니다. 이 passphrase는
환경 변수나 추적된 설정에 절대 들어가지 않습니다. 비어 있거나 공백만 있는
secret은 컨테이너를 exit 64로 중지시킵니다.

###### Structure
<!-- core-payload-level:4 -->

`mng-pg-data`는 `${DEFAULT_MANAGEMENT_DIR}/pg`에 매핑됩니다. init job은
n8n, Keycloak, Airflow, SonarQube와 설정된 애플리케이션 database를
위한 현재 role/database를 생성합니다. `mng-valkey-data`는
`${DEFAULT_MANAGEMENT_DIR}/valkey`에 매핑되며 workflow broker/cache 상태를
위해 AOF가 활성화되어 있습니다. `maxmemory 128mb`와 `noeviction`으로 256 MiB
한도 전에 쓰기를 거부하며 key를 축출하지 않습니다. Grafana는 `grafana-db-provision`이 만드는 읽기 전용
`grafana_reader`로 n8n·airflow DB를 datasource로 조회합니다.

PostgreSQL은 `mng_postgres_password`와 `pgbackrest_cipher_pass`를 읽습니다.
init은 서비스 database password secret을 읽습니다. Valkey는 시작할 때
`valkey/scripts/render-acl.sh`로 `/run/valkey` tmpfs에 ACL을 만듭니다. OAuth2 Proxy·n8n·Airflow는
각자의 이름 계정(`oauth2proxy`, `n8n`, `airflow`)으로 인증하고, `default`는 `mng_valkey_password`로
관리·health·backup·rollback에 씁니다. LAN 외부 클라이언트용 이름 계정은 없어 외부 k8s의
Argo CD cache도 `default`로 인증합니다(GDE-0096, Gatus는 인증 없는 TCP 검사). RedisInsight 조회용
`mnginspector`는 `mng_valkey_inspector_password`로 읽기만 합니다. 지표 수집용
`mngmonitor`는 `mng_valkey_monitor_password`로 `PING`·`INFO`와 로그 길이만 읽습니다.
두 exporter는 관리자 비밀을 받지 않습니다. `mng-pg-monitor-provision`이 만드는
`mng_pg_monitor` role(통계·설정·WAL 디렉터리 조회만, 읽기 전용, 연결 3개)로
`mng-pg-exporter`가 접속하고, `mng-valkey-exporter`는 `mngmonitor`로 접속합니다.
Windows 운영자(.22)의 DBeaver는 SSH 터널로 loopback `25432`에 붙습니다.
`mng-pg-windows-reader-provision`(profile `windows-db-readers`, 명시 실행만)이 만드는
`win_ops_reader`는 `pg_read_all_data`와 keycloak을 뺀 운영 DB의 CONNECT만 갖고
읽기 전용으로 접속하며(연결 10개, DBeaver는 연결 하나에 세션 3개를 연다), 같은 job이 airflow·app_db·keycloak·n8n·sonarqube의 PUBLIC
CONNECT·TEMP를 회수합니다. 되돌리기는 `GRANT CONNECT, TEMP ON DATABASE <db> TO PUBLIC;`와
`ALTER ROLE win_ops_reader NOLOGIN;`입니다.
mng-pg에는 project 엔진이 없으므로 앱 DB 계정은 `scripts/operations/app-db-account.py plan --cluster mng`이 안내하는 수동 경로(소유자 승인 SQL과 전용 job)로 만듭니다.
provision job은 실행할 때마다 비밀번호를 비밀 파일에 맞추므로, 회전은 비밀 파일을
바꾸고 job을 다시 실행한 뒤 exporter를 재생성하는 순서입니다. 두 엔진 모두
`mng_data_net`을 사용합니다.

`docker-compose.yml`의 `MNG_VALKEY_N8N_ENABLED`는 공유 Valkey에
별도 `n8n` 계정을 선언하고, `render-acl.sh`는 OAuth2 Proxy 세션용 `oauth2proxy`
(`mng_valkey_oauth2_proxy_password`, `CACHE-031`)와 Airflow broker용 `airflow`
(`mng_valkey_airflow_password`, `CACHE-032`) 계정을 항상 만듭니다. 각 계정은 자기 key
접두사와 DB 0, 실제 client가 쓰는 명령만 허용하고, default 계정은 관리·health·backup과
소비자 rollback에만 씁니다. 이 stack은 `mng_valkey_n8n_password`를 항상 마운트하며 원본은
`secrets/db/mng-valkey/n8n_password.txt` (`CACHE-027`) 하나이며, 실제 UID999와
추가 secrets group에서 읽을 수 있는 단일 링크 일반 파일(0400/0600 소유자 읽기
또는 0440/0640 group 읽기)만 허용합니다. 비어 있거나 중복·symlink·잘못된 mode는
기존 ACL 교체 전에 거부합니다. `db=0`과 `n8n:*` key/channel에 한정한 명시 command
목록은 소스 후보이며 실제 Bull queue·Retry·회전·AOF 복원은 아직 인수하지 않았습니다.
기존 default 계정과 큐 데이터는 보존합니다. 선택·복구 절차는
[워크플로와 자동화 런북 목록](../../../docs/05.operations/03.runbooks/08.workflows-and-automation/README.md)에서
n8n Runbook의 「선택형 공유 Valkey 계정과 Local Ollama」 절을 확인합니다.
PostgreSQL은 루트 `POSTGRES_HOST_PORT` 키로 `127.0.0.1`에만 호스트 포트를
게시하고, Valkey는 루트 `VALKEY_MNG_HOST_PORT` 키로
`HOST_LAN_BIND_IP`(기본값 `192.168.0.13`)에 게시합니다. exporter는
내부용입니다. PostgreSQL 서버 listener, `pg_isready`, pgBackRest와 MNG 소비자는
`${POSTGRES_PORT:-5432}`를 사용합니다. 공유 Valkey의 서버·검사·소비자는
`${VALKEY_PORT:-6379}`를 사용합니다. PostgreSQL은 `pg_isready`를, Valkey는 인증된 `PING`을, exporter는 HTTP 헬스 체크를
사용하며 init은 완료 여부로 게이트됩니다. `pg/init-scripts/init_users_dbs.sql`은
기본 role/database 초기화를 소유하며 optional-capability secret은 절대 읽지
않습니다. `pg/provision/run-feature-provision.sh`는 feature 소유 job
(`mlflow-db-provision`, `grafana-db-provision`, `pact-broker-db-provision`과 LAB의
`dbt-db-provision` 등)의 공유
입력 처리기입니다. 연결 전에 식별자와 secret 파일을 검증하고 secret은
argv가 아니라 psql 환경(`\getenv`)으로 전달합니다. 각 feature는 자신의 SQL과
grant를 자신의 패키지에 둡니다. 그 외 엔진 설정은 Compose에 남아 있습니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `127.0.0.1:${POSTGRES_HOST_PORT:-25432}:${POSTGRES_PORT:-5432}` (`mng-pg`) | `mng-pg` | n8n, Keycloak, Airflow, SonarQube 등 MNG 소비자 | `mng_data_net`에서 init job이 만든 서비스별 role/database로 접속한다. | `pg_isready` 헬스체크를 쓰며 복구는 RUN-0028을 따른다. |
| `${HOST_LAN_BIND_IP:-192.168.0.13}:${VALKEY_MNG_HOST_PORT:-26379}:${VALKEY_PORT:-6379}` (`mng-valkey`) | `mng-valkey` | OAuth2 Proxy·n8n·Airflow, LAN 외부 클라이언트, Gatus, RedisInsight(`mnginspector`) | OAuth2 Proxy·n8n·Airflow는 각자의 이름 계정으로 인증하고, `default`는 `mng_valkey_password`로 관리·health·backup·rollback과 LAN 외부 클라이언트(Argo CD cache)에 쓰며, `mnginspector`는 읽기만 하며 Gatus는 인증 없는 TCP 검사다. | 인증된 `PING` 헬스체크를 쓰며 `noeviction`으로 한도 전에 쓰기를 거부한다. |
| `mng-pg-exporter`·`mng-valkey-exporter` | `mng-pg-exporter`, `mng-valkey-exporter` | 이 README는 소비자를 기록하지 않는다. | 내부용이며 `mng_pg_monitor` role과 `mngmonitor` 사용자로만 접속하고 관리자 비밀을 받지 않는다. | HTTP 헬스체크를 쓴다. |
| pgBackRest stanza `mng` repository(`${BACKUP_STATE_REPO_DIR}/pgbackrest`) | `mng-pg`의 `archive_command` | 호스트 백업 job | 연속 WAL 아카이빙과 물리 백업을 암호화된 repository에 저장하고 point-in-time restore에 쓴다. | 비어 있는 cipher secret은 exit 64로 중지하며 복원은 먼저 격리된 target에만 한다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

호스트 게시 포트는 `${HOST_LAN_BIND_IP:-192.168.0.13}:${VALKEY_MNG_HOST_PORT:-26379}:${VALKEY_PORT:-6379}`, `127.0.0.1:${POSTGRES_HOST_PORT:-25432}:${POSTGRES_PORT:-5432}`이다. 연결 네트워크는 `mng_data_net`, `obs_net`이다. (출처: `infra/04-data/mng-db/docker-compose.yml`의 `mng-valkey`, `mng-valkey-exporter`, `mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-windows-reader-provision`, `mng-pg-exporter` 서비스)

###### Security Boundary
<!-- core-payload-level:4 -->

Compose가 참조하는 secret은 `airflow_db_password`, `keycloak_db_password`, `mng_pg_monitor_password`, `mng_pg_win_ops_reader_password`, `mng_postgres_password`, `mng_valkey_inspector_password`, `mng_valkey_airflow_password`, `mng_valkey_monitor_password`, `mng_valkey_n8n_password`, `mng_valkey_oauth2_proxy_password`, `mng_valkey_password`, `n8n_db_password`, `pgbackrest_cipher_pass`, `sonarqube_db_password`이며 값은 저장소에 두지 않는다. 호스트로 게시되는 포트는 `${HOST_LAN_BIND_IP:-192.168.0.13}:${VALKEY_MNG_HOST_PORT:-26379}:${VALKEY_PORT:-6379}`, `127.0.0.1:${POSTGRES_HOST_PORT:-25432}:${POSTGRES_PORT:-5432}`이다. (출처: `infra/04-data/mng-db/docker-compose.yml`의 `mng-valkey`, `mng-valkey-exporter`, `mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-windows-reader-provision`, `mng-pg-exporter` 서비스)

#### Usage

##### Prerequisites

런타임은 `infra/04-data/mng-db/docker-compose.yml`의 `mng-valkey`, `mng-valkey-exporter`, `mng-pg`, `mng-pg-init`, `mng-pg-monitor-provision`, `mng-pg-windows-reader-provision`, `mng-pg-exporter` 서비스로 정의되며, 이미지와 태그는 해당 Compose 선언이 소유한다. 활성화 프로파일은 `bi`, `contract-testing`, `core`, `data-science`, `dev`, `local`, `mlops`, `mng`, `windows-db-readers`이다.

##### Selected Start

###### Usage
<!-- core-payload-level:4 -->

```bash
docker compose --env-file .env.example --profile mng config --quiet
docker compose --env-file .env.example --profile mng config --services
```

저장소 루트에서 실행하십시오. leaf 전용 Compose 명령은 사용하지 마십시오.

#### Checks

##### Readiness

루트에서 `HYHOME_COMPOSE_PROFILES`를 지정해 `scripts/validation/validate-docker-compose.sh`로 구성을 검증한다. 개별 leaf Compose는 루트 network와 secret 선언에 의존하므로 leaf 단독으로 검증하지 않는다(`infra/README.md` 참조).

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

이 서비스의 런북은 다음과 같다.

- RUN-0028: `docs/05.operations/03.runbooks/05.databases-and-storage/0028-management-database.md`

###### Related Documents
<!-- core-payload-level:4 -->

[문서 진입점](../../../docs/README.md)을 사용해 Stage 05 subject
`docs/05.operations/01.guides/05.databases-and-storage/0028-management-database.md`, 백업 subject `docs/05.operations/01.guides/10.platform-and-backup/0021-backup-and-restore.md`
(POL/GDE/RUN-0021)을 찾으십시오. 공식 소스:
[PostgreSQL backup](https://www.postgresql.org/docs/current/backup.html),
[upgrade](https://www.postgresql.org/docs/current/upgrading.html),
[Valkey persistence](https://valkey.io/topics/persistence/),
[pgBackRest user guide](https://pgbackrest.org/user-guide.html).

###### Observability and Recovery
<!-- core-payload-level:4 -->

PostgreSQL 복구는 pgBackRest(물리 백업, WAL archive, point-in-time
restore)를 사용합니다. Valkey 복구는 RDB export를 사용합니다. 둘 다 호스트
백업 job에서 실행되며 먼저 격리된 target에만 복원합니다. queue 상태를
재생하기 전에는 workflow owner 승인을 받으십시오. synthetic rehearsal은
`HYHOME_BACKUP_REHEARSAL=1 python3 -m unittest tests.validation.test_compose_baseline_gates.BackupRestoreRehearsalTests`입니다.

## 적용과 확인

### 적용 방법

아래 역할 본문의 절차나 탐색 순서에 따라 사용합니다.

### 확인 기준

해당 문서에 선언된 확인 기준과 한계만 적용하며 실행·검증·인수를 구분합니다.

## 관계와 출처

### 관련 문서

현재 소유자와 의존 문서의 연결은 아래 역할 본문의 링크가 소유합니다.

### 외부 근거

외부 출처와 적용 한계는 아래 역할 본문에 선언된 범위이며 권한을 부여하지 않습니다.
