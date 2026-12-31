---
title: "Backup and Restore Policy"
version: "2.6.16"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: "operations"
artifact_id: "POL-0021"
parent_ids:
- "REQ-0004"
created: "2026-06-04"
next_review_at: "2027-05-13"
---

# Backup and Restore Policy

## Purpose and Scope

### Objective

이 policy는 현재 source configuration을 data protection, security, resource,
lifecycle, 독립적으로 검증 가능한 operator control에 묶는다.

이 policy는 보존되는 모든 HOME state owner에 recoverability method를 배정한다.
Compose volume은 backup이 아니고, 단일 host 상의 replication은 host availability가
아니며, 성공적인 export가 restore evidence는 아니다. 날짜가 기록된 rehearsal
report가 달리 입증하기 전까지 모든 restore는 계획된 절차로 남는다.

`${DEFAULT_*}`로 시작하는 경로는 resolved host 값이 private operator state로
남는 bind-backed named volume이다.

#### Authority

- Artifact: `POL-0021`; parent: `REQ-0004`.
- Runtime authority는 연결된 Compose/source 파일에 남는다; 정확한 pin도 그 파일에 있다.

- Runtime sources: [Restic Compose](../../../../infra/09-platform-ops/restic/docker-compose.yml), [pgBackRest image](../../../../infra/04-data/mng-db/pg/backup/Dockerfile) and the [derived image projection](../../../../infra/tech-stack.versions.json)
- [Data hardening policy](../05.databases-and-storage/0030-data-optimization-hardening.md)

### Applies To

이 policy는 현재 source-backed package와 그 보존 state에 적용된다.

#### HOME state-owner matrix

| 소유자와 data 분류 | 현재 상태가 저장되는 곳 | 필수 backup 방식과 저장 대상 | 암호화와 보존 | 계획 목표 | rehearsal·복구 소유자 |
| --- | --- | --- | --- | --- | --- |
| Management PostgreSQL: `${POSTGRES_DEFAULT_DB}`(기본 `postgres`), `n8n`, `keycloak`, `airflow`, `sonarqube`(init script), MLflow DB(MLflow provisioning), 기존 `app_db`(현재 소비자 없음, rollback 보류) | `mng-pg-data` → `${DEFAULT_MANAGEMENT_DIR}/pg`; role과 grant는 cluster-wide | server image 내 pgBackRest: 일요일 full backup, 그 외 날은 incremental(직전 backup 이후 변경분), 지속적인 WAL archive(`archive_timeout`)를 system SSD의 `${BACKUP_STATE_REPO_DIR}/pgbackrest`로(예산은 control 2); globals-only export와 pgBackRest repository는 WAL segment를 빼고 state Restic set에 들어가 R2로 간다(control 1). 각 backup이 일관성에 필요한 WAL을 함께 담으므로(`--archive-copy`) 이 사본에서는 마지막 성공한 backup 시점으로만 복구한다(owner 2026-12-29). backup이 실패한 날은 WAL segment도 set에 넣는다; live `PGDATA` tree는 절대 복사하지 않는다 | BKP-001로 `aes-256-cbc` repository; full backup 두 개와 그 WAL 보존; Restic daily 30 / weekly 13 / monthly 12 | WAL archive 기준 RPO 5분, RTO 4시간은 planning target; 2026-09-25 격리 PITR에서 선택 시점과 약 8분 18초를 관측했으나 지속 보장은 미검증 | Synthetic full/diff/PITR rehearsal(2026-09-22)과 실제 HOME pgBackRest 저장소의 격리 PITR(2026-09-25) 통과. 후자는 선택 backup/WAL과 제한된 MLflow·dbt·heartbeat count만 검증했다; 현재 backup, 전체 앱, offsite, 실제 cutover 증거는 아니다. 절차: [RUN-0021](../../03.runbooks/10.platform-and-backup/0021-backup-and-restore.md); service recovery: [RUN-0028](../../03.runbooks/05.databases-and-storage/0028-management-database.md) |
| Development PostgreSQL: `dev-pg`와 승인된 외부 프로젝트 database | `dev-pg-data` → `${DEFAULT_DATA_DIR}/dev-pg`; management `app_db`는 비어 있는 legacy 기본값이며 개발 프로젝트 공용 database가 아니다 | `${BACKUP_STATE_REPO_DIR}/dev-pgbackrest`의 별도 stanza `dev`: 연속 WAL archive(`archive_mode=on`, `archive_timeout=300`, `archive-push-queue-max=2GiB`), management와 같은 야간 scheduler(일요일 full, 그 외 `check` 후 incremental), globals/schema export, Restic 포함; live `PGDATA` tree는 절대 복사하지 않는다 | `dev_pgbackrest_cipher_pass`는 별개의 secret reference; `repo1-retention-full=2`, `repo1-retention-diff=6`과 해당 WAL; Restic 보존은 state set과 동일 | 계획 목표일 뿐: archive가 성공하는 동안 WAL archive가 손실 구간을 약 5분으로 제한한다; RTO는 측정되지 않았다 | 합성 offline 복구는 2026-10-04 통과. HOME stanza, WAL 활성화, 첫 full backup, 격리 복원 canary는 2026-10-08 HOME에서 통과했고 소유자가 2026-10-29 수용했다(삭제됨). HOME PITR과 offsite(R2) 복구는 `NOT_RUN`이며, 그 검증은 이 정책이 소유한다. |
| Management Valkey: OAuth2 Proxy session과 Airflow/n8n broker/cache | `mng-valkey-data` → `${DEFAULT_MANAGEMENT_DIR}/valkey`; AOF 활성화 | Point-in-time RDB stream(`valkey-cli --rdb -`)을 export staging으로, 이후 Restic snapshot; live AOF 디렉터리는 제외; queued work를 replay할지 discard할지 기록 | BKP-002로 Restic encryption; daily 30 / weekly 13 / monthly 12 | RPO 24시간, RTO 4시간; queued-job semantics는 incident 승인 필요 | Synthetic RDB export/reload rehearsal 2026-09-22; HOME-data restore 없음. Recovery: [RUN-0028](../../03.runbooks/05.databases-and-storage/0028-management-database.md) |
| DEV Valkey: queue와 cache | `dev-valkey` | 실행 중이면 RDB stream(`valkey-cli --rdb -`)을 export staging으로, 이후 Restic snapshot; 정지 상태면 건너뛴다 | BKP-002로 Restic encryption; daily 30 / weekly 13 / monthly 12 | 별도 목표 없음(일일 export) | 기록 없음 |
| Firecrawl NuQ queue와 gate 원장 | `firecrawl-nuq-postgres`의 `postgres` database, `nuq`·`firecrawl_gate` schema | 실행 중이면 `pg_dump -Fc`를 export staging으로, 이후 Restic snapshot; `pg_cron` job은 포함하지 않는다 | BKP-002로 Restic encryption; daily 30 / weekly 13 / monthly 12 | 별도 목표 없음(일일 export) | 2026-12-22 격리 복원과 운영 복원 통과([RUN-0113](../../03.runbooks/09.ai-and-search/0113-firecrawl.md)) |
| OpenBao secrets와 Raft state | `openbao-data` → `${DEFAULT_SECURITY_DIR}/openbao/data` | 일일 run이 scoped token으로 Raft snapshot을 받아 state Restic set에 넣고 R2로 복사; seal/recovery material은 해당 security runbook을 따른다 | Barrier encryption은 encrypted backup custody를 대체하지 않는다; daily 30 / weekly 13 / monthly 12 | RPO 24시간, RTO 4시간; planning target, 미검증 | 2026-12-21 격리 복원 수용(195초, 목표 1800초). HOME cold boot는 미실행([RUN-0105](../../03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md)). OpenBao security operations가 recovery를 소유한다. `openbao-agent-data`와 `openbao-agent-out`은 생성된 secret material을 담으며 일반 archive 밖에 있다. |
| OpenBao Agent 생성 auth/render state | `openbao-agent-data` → `${DEFAULT_SECURITY_DIR}/openbao/agent`; `openbao-agent-out` → `${DEFAULT_SECURITY_DIR}/openbao/out` | rendered secret output은 일반적으로 backup하지 않는다. agent를 재인증하고 restore된 OpenBao에서 다시 render해 recovery한다; non-secret template source는 별도로 보존한다 | Output은 secret을 담고 source-at-rest encryption은 미검증; 일반 retention 없음 | derived output에는 data RPO가 적용되지 않는다; recovery target 4시간, 미검증 | No rehearsal. Security operations가 재인증, template 검증, stale output의 안전한 폐기를 소유한다. |
| Open WebUI application state | 2026-11-10 LAB 이전으로 HOME 백업 대상 아님; `${LAB_DATA_DIR}/open-webui/data` | HOME Restic·`backup-sqlite-export`에서 제외. HOME volume `${DEFAULT_MOUNT_VOLUME_PATH}/ai/open-webui`는 퇴역 승인 전 최종 일관 backup이 필요([RUN-0057](../../03.runbooks/15.labs/0057-open-webui.md#home-retirement-steps)) | 이전 snapshot은 BKP-002 Restic 보존 정책을 따름 | 해당 없음 | 2026-09-22 synthetic export rehearsal은 이력 |
| SeaweedFS object와 filer metadata | `seaweedfs-{master,volume,filer}` → `${DEFAULT_DATA_DIR}/seaweedfs/{master,volume,filer}` | Orchestrator가 vacuum을 일시 중지하고, `fs.meta.save`로 filer metadata를 export하며, Restic이 volume과 master tree를 읽고, 종료 시 vacuum을 재개한다; live leveldb2 filer store는 file-copy하지 않는다 | BKP-002로 Restic encryption; daily 30 / weekly 13 / monthly 12; 8 GiB state budget에 포함; `loki-bucket`·`tempo-bucket`·`_meta`(filer 변경 이력) collection volume file은 제외 | RPO 24시간, RTO 8시간; planning target | Isolated rehearsal 2026-09-22: 빈 store로의 restore가 동일한 object를 반환; 아직 HOME data 없음. GDE/RUN-0024가 validation을 소유한다. |
| Blog ingestion Gateway (ACK 상태 원본) | `${DEFAULT_WORKFLOW_DIR}/blog-ingestion/data`; WAL mode SQLite | 실행 중인 Gateway 자체의 online `backup` 명령으로 컨테이너 tmpfs에 복사해 꺼내고, host에서 읽기 전용 `integrity_check`가 통과한 사본만 남긴 뒤 Restic. 같은 밤 snapshot에 Gateway `config.json`을 함께 넣는다 | BKP-002로 Restic encryption; daily 30 / weekly 13 / monthly 12 | RPO 24시간, RTO 4시간; planning target | 2026-12-08 복원 연습: Gateway image로 사본을 새 폴더에서 열고 `checkSequences` 통과. 읽기 전용 open은 WAL `-shm` 때문에 실패하므로 쓰기 가능한 data 폴더로 복원한다. |
| Gatus availability history | `gatus-data` → `${DEFAULT_OBSERVABILITY_DIR}/gatus`; WAL mode의 `/data/gatus.db`에 SQLite | uncheckpointed WAL page를 포함한 `backup-sqlite-export` Online Backup API 복사, 이후 Restic | BKP-002로 Restic encryption; daily 30 / weekly 13 / monthly 12 | RPO 24시간, RTO 4시간; planning target, 미검증 | Synthetic WAL export rehearsal 2026-09-22; HOME-data restore 없음. Gatus operations subject가 validation을 소유한다. |
| 공유 에이전트 memory 저장소(Claude·Codex) | main checkout의 `.workspace-memory/memory.sqlite3`; rollback journal의 SQLite, Git이 무시 | 백업 대상이 아니다(소유자 결정 2026-11-18). `hyhome-backup.sh`는 기억을 export하거나 staging·Restic snapshot에 넣지 않으며, 기억 백업 명령과 그 용량 승인 경로는 제거됐다. 운영은 [harness maintenance](../../../00.workspace/06.maintenance/0001-harness-maintenance.md)가 소유한다. | 해당 없음. 2026-11-18 이전 state snapshot과 R2 copy의 `agent-memory.sqlite3`는 제거됐다(2026-12-22 확인, 참조 0개). | 해당 없음: 백업 복원 목표를 두지 않는다 | 2026-11-28~2026-12-01 일일 run에 기억 줄이 없고 state snapshot에 export가 없음을 확인했다. 제외와 잔여 정리 절차는 [RUN-0021](../../03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)의 공유 기억 백업 제외 절이 소유한다. |
| Grafana database, plugin, mutable state | `grafana-data` → `${DEFAULT_OBSERVABILITY_DIR}/grafana`; 현재 Compose는 external PostgreSQL을 구성하지 않는다 | `grafana.db`의 `backup-sqlite-export` Online Backup API 복사, 이후 Restic; plugin은 provisioning과 plugin list로부터 rebuild 가능; provisioning 파일은 tracked source로 남는다 | BKP-002로 Restic encryption; daily 30 / weekly 13 / monthly 12 | RPO 24시간, RTO 4시간; planning target, 미검증 | Synthetic export rehearsal 2026-09-22; HOME-data restore 없음. Grafana operations subject가 validation을 소유한다. |
| Keycloak theme, provider, runtime configuration | `keycloak-themes` → `${DEFAULT_AUTH_DIR}/keycloak/themes`; `keycloak-providers` → `${DEFAULT_AUTH_DIR}/keycloak/providers`; `keycloak-config` → `${DEFAULT_AUTH_DIR}/keycloak/conf`; 서비스가 read-only로 mount | 가능하면 versioned source/build artifact에 quiesced file snapshot과 hash manifest를 더함; `keycloak` PostgreSQL database, 별도 custody된 secret과 pair | at-rest encryption 미선언; 어떤 backup이든 암호화; weekly 90일, upgrade 전 | RPO 7일, RTO 8시간; planning target, 미검증 | No rehearsal. Auth operations는 provider/theme 호환성과 restore된 database state 대비 realm login을 검증해야 한다. |
| Airflow schedule과 metadata | `airflow-config`, `airflow-dags`, `airflow-logs`, `airflow-plugins`, PostgreSQL database `airflow`, management Valkey | scheduler/worker 일시 중지 이후 조정된 PostgreSQL logical dump와 file snapshot; DAG/plugin/config 보존; log는 operational retention을 따른다 | Encrypted destination 필수; metadata/파일 daily 30일, log 14일 | RPO 24시간, RTO 8시간; planning target, 미검증 | No rehearsal. Airflow operations가 application validation과 Fernet/key custody를 소유한다. |
| n8n workflow, credential, runner | `n8n-data`, `infra/07-workflow/n8n/custom`, PostgreSQL database `n8n`, management Valkey | producer/worker 일시 중지; 조정된 PostgreSQL dump와 file snapshot; encryption key는 별도 보존; Valkey restore 전에 queue replay 여부 결정 | Encrypted destination 필수; daily 30일 | RPO 24시간, RTO 8시간; planning target, 미검증 | No rehearsal. n8n operations가 workflow, credential, runner validation을 소유한다. |
| Ollama local model store | 서버 B 로컬 저장소(HOME에 `ollama-data` 없음) | HOME restic은 Ollama model catalog를 백업하지 않는다. 모델은 서버 B에서 이름으로 다시 받고 digest를 비교한다 | source-at-rest encryption 미검증; custom input weekly 90일 | Rebuild target 24시간; reproducibly sourced된 다운로드 blob은 data-loss RPO가 없다 | Catalog 격리 복원만 시험. Blob re-pull 미시험. Rebuild 예외는 source, version, license, hash evidence가 필요하다. |
| Qdrant vector collection | `qdrant-data` → `${QDRANT_DATA_DIR:-${DEFAULT_DATA_DIR}/qdrant/data}`(SSD로 옮긴 뒤에는 snapshot을 HDD에 둔다, [POL-0102](0102-host-storage-placement.md)) | Qdrant collection/full-storage snapshot을 별도 target으로 복사; live directory 복사를 snapshot으로 취급하지 않는다 | source-at-rest encryption 미검증; encrypted destination 필수; daily 30일 | RPO 24시간, RTO 8시간; planning target, 미검증 | No rehearsal. Qdrant operations가 isolated snapshot restore를 소유한다. |
| Prometheus metrics | `prometheus-data` → `${PROMETHEUS_DATA_DIR:-${DEFAULT_OBSERVABILITY_DIR}/prometheus}`(HOME은 SSD, [POL-0102](0102-host-storage-placement.md)) | 지원되면 engine snapshot, 아니면 stopped filesystem snapshot; tracked scrape/rule configuration은 source에서 restore | source-at-rest encryption 미검증; encrypted destination 필수; daily 7일 | RPO 24시간, RTO 8시간; planning target, 미검증 | No rehearsal. Prometheus operations가 TSDB validation을 소유한다. |
| Loki logs | WAL/cache/rule용 `loki-data` → `${DEFAULT_OBSERVABILITY_DIR}/loki`, 그리고 SeaweedFS `loki-bucket` | SeaweedFS `loki-bucket` collection은 Restic state set에서 제외한다(owner 2026-10-10). 보존 7일 telemetry이므로 손실 시 복원하지 않고 새로 수집한다 | 해당 없음(백업하지 않음) | 복원 대상 아님 | No rehearsal. Loki operations와 [RUN-0024](../../03.runbooks/05.databases-and-storage/0024-seaweedfs.md)가 validation을 공유한다. |
| Tempo trace(HOME 서비스, 보존되는 bucket state) | WAL/cache용 `tempo-data` → `${TEMPO_DATA_DIR:-${DEFAULT_OBSERVABILITY_DIR}/tempo}`(HOME은 SSD, POL-0102), 그리고 SeaweedFS `tempo-bucket` | SeaweedFS `tempo-bucket` collection은 Restic state set에서 제외한다(owner 2026-10-10). 손실 시 trace는 복원하지 않고 새로 수집한다 | 해당 없음(백업하지 않음) | 복원 대상 아님 | No rehearsal. Tempo operations와 [RUN-0024](../../03.runbooks/05.databases-and-storage/0024-seaweedfs.md)가 validation을 공유한다. |
| Alertmanager silence/state | `alertmanager-data` → `${DEFAULT_OBSERVABILITY_DIR}/alertmanager` | Stopped 또는 application-consistent snapshot; tracked routing configuration은 source에서 restore | source-at-rest encryption 미검증; encrypted destination 필수; daily 7일 | RPO 24시간, RTO 4시간; planning target, 미검증 | No rehearsal. Alertmanager operations가 silence와 route validation을 소유한다. |
| Open Notebook·SurrealDB application state | 2026-12-05 독립 LAB `labs/open-notebook` 이동으로 HOME 백업 대상 아님; `${LAB_DATA_DIR}/open-notebook/{data,surrealdb}` | HOME Restic state set에 넣지 않는다. LAB 복구는 앱 data, SurrealDB data, 맞는 encryption key를 한 복구 지점에서 함께 다룬다. HOME에 남은 이전 data의 export·삭제는 이 이동과 별개로 별도 승인한다 | 이전 snapshot은 BKP-002 Restic 보존 정책을 따름 | 해당 없음 | LAB runbook이 소유한다 |
| Alloy ingestion cursor/WAL | `alloy-data` → `${DEFAULT_OBSERVABILITY_DIR}/alloy` | 중복 또는 누락된 ingestion이 허용되지 않을 때 stopped snapshot; 그렇지 않으면 loss window를 기록하고 tracked config로부터 rebuild | source-at-rest encryption 미검증; 보존 시 encrypted destination 필수; 7일 | RPO 24시간, RTO 4시간; planning target, 미검증 | No rehearsal. Rebuild는 telemetry gap을 수용할 때만 허용된다. |
| LLM Wiki 자료 폴더(사용자가 넣는 PDF와 웹 페이지 파일) | `/home/hyunyoun/storage/wiki-library`(data disk) | Restic `library` set: 매일 R2 복사 다음에 `${BACKUP_STATE_REPO_DIR}/restic-library`(system SSD)로 backup과 check. R2로 복사하지 않는다(`POL-0021-R53`) | BKP-002 encrypted; `forget-prune`에서 daily 30, weekly 13, monthly 12 | RPO 24시간, RTO 8시간; planning target, 미검증. host를 통째로 잃으면 복구할 수 없다 | No rehearsal. 복원은 RUN-0021 6절이 소유한다. |

## Rules

### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0021-R1 | 항상 | 필수: 전체 export·백업·검증 성공을 유효 복구 세트의 조건으로 한다 | none | none |
| POL-0021-R2 | 실패 처리 | 필수: 종료 1·성공 timestamp 부재를 실패로 유지한다 | none | none |
| POL-0021-R3 | 항상 | 금지: snapshot 존재를 성공으로 승격 | none | none |
| POL-0021-R4 | 항상 | 필수: destination은 source volume 밖에 둔다 | orchestrator가 자신의 source와 같은 filesystem에 있거나 그 안에 있는 repository를 거부 | none |
| POL-0021-R5 | 항상 | 필수: destination은 다른 physical disk에 둔다(물리 매핑 검증은 별도 필수) | 수동 | none |
| POL-0021-R6 | 항상 | 필수: `BACKUP_STATE_REPO_DIR`(system SSD)에는 data-disk state의 복사본을, `BACKUP_HOST_REPO_DIR`(data disk)에는 `secrets/`와 `.env`, LLM Wiki 철회 기록의 복사본을 둔다 | none | none |
| POL-0021-R7 | 로컬 backup과 check 성공 후 | 필수: `restic-offsite`가 두 Restic repository의 snapshot을 state set 안의 pgBackRest repository까지 포함해 bucket lock이 걸린 Cloudflare R2 repository 하나로 복사한다 | none | RUN-0021의 R2 설정과 첫 copy 성공 |
| POL-0021-R8 | 항상 | 필수: R2 repository는 10 GB를 절대 넘지 않는다 | none | none |
| POL-0021-R9 | 올린 뒤 저장 byte가 8.5 GB를 넘을 수 있을 때 | 필수: 업로드를 거부하고 run을 실패시킨다 | 업로드 거부와 run 실패 | none |
| POL-0021-R10 | 원격 보존 | 필수: owner가 매달 `forget-prune`(최근 30일 전부와 월 1개씩 12개월)을 실행하고, 상한에 가까우면 snapshot을 지우지 않는 `prune`으로 쓰이지 않는 pack을, `repack`으로 일부만 쓰이는 pack의 빈 부분을 상한 아래의 남은 공간 안에서 비우며, 그래도 넘으면 owner가 승인한 날짜보다 오래된 snapshot을 로컬과 원격에서 같은 날짜로 `trim`한다 | 수동 | none |
| POL-0021-R11 | 같은 계정의 다른 R2 사용 | 필수: 상한이 이 repository의 파일만 세므로 따로 확인한다(RUN-0021 8.2, 8.5, 8.6) | 수동 | none |
| POL-0021-R12 | SSD repository 예산 | 필수: SSD repository 크기를 `BACKUP_STATE_MAX_GIB`(8 GiB) 예산 안에 둔다 | none | none |
| POL-0021-R13 | pgBackRest와 export 이후 검사에서 예산 초과 | 필수: run을 실패시키고 해당 Restic 단계를 건너뛴다 | pgBackRest와 export 이후 크기 검사 | none |
| POL-0021-R14 | 항상 | 금지: 예산을 맞추려고 snapshot 자동 삭제 | none | none |
| POL-0021-R15 | 항상 | 필수: Backup key BKP-001과 BKP-002, R2 secret BKP-003~005는 이 host 밖에 offline 사본을 둔다 | 수동 | none |
| POL-0021-R16 | 항상 | 금지: BKP-001/002와 BKP-003~005를 OpenBao에 둠 | none | none |
| POL-0021-R17 | 항상 | 필수: backup을 소유하는 scheduler는 host의 `hyhome-backup.timer` 하나뿐이다 | none | none |
| POL-0021-R18 | 항상 | 금지: Airflow와 다른 scheduler가 backup 실행 | none | none |
| POL-0021-R19 | Snapshot 삭제 | 필수: `forget-prune`는 별도 승인을 받는 manual procedure로 한다 | 수동 | none |
| POL-0021-R20 | 항상 | 필수: engine이 지원하는 export 또는 snapshot method를 사용한다 | none | none |
| POL-0021-R21 | 항상 | 금지: active PostgreSQL, SQLite, Valkey, SeaweedFS, Qdrant, Loki, Tempo storage의 raw 복사본을 승인된 backup artifact로 취급 | none | none |
| POL-0021-R22 | SeaweedFS volume tree를 live로 읽을 때 | 허용: needle이 append-only이고 vacuum이 일시 중지되며 filer metadata가 먼저 export될 때만 한다 | none | none |
| POL-0021-R23 | 항상 | 필수: service, engine/source version, timestamp, scope, 의미 있는 경우 object/file count, byte size, cryptographic hash를 담은 manifest를 기록한다 | none | none |
| POL-0021-R24 | 항상 | 금지: password, unseal material, database dump, workflow credential, secret-rendered agent output을 Git이나 generic evidence tree에 둠 | none | none |
| POL-0021-R25 | Destructive recovery, cutover, cleanup, credential rotation, live service 변경 | 필수: 별도로 승인된 task를 갖춘다 | 수동 | none |
| POL-0021-R26 | 항상 | 금지: 이 policy를 destructive recovery, cutover, cleanup, credential rotation, live service 변경의 승인으로 사용 | none | none |
| POL-0021-R27 | 개발 pgBackRest 편입 | 필수: 기존 state set과 예산·실패 경보를 재사용한다 | none | none |
| POL-0021-R28 | 항상 | 필수: `dev-pgbackrest/`를 read-only source로 두며 관리 stanza/key/PGDATA와 독립으로 유지한다 | none | none |
| POL-0021-R29 | 개발 backup/check 실패·서버 중단·export 실패 | 금지: 전체 성공 timestamp 기록 | none | none |
| POL-0021-R30 | 항상 | 금지: 부분 snapshot/copy를 복구 PASS로 간주 | none | none |
| POL-0021-R31 | 연속 WAL archive | 필수: `dev` stanza가 먼저 만들어진 뒤에만 켠다 | none | none |
| POL-0021-R32 | 보존 정책 축소, offsite 쓰기, 실제 cutover restore | 필수: 별도 구체적 승인을 받는다 | 수동 | none |
| POL-0021-R33 | 항상 | 금지: Restic이 `security/vault`를 포함 | none | none |
| POL-0021-R34 | `${DEFAULT_REGISTRY_DIR}` 복구 | 필수: Restic이 아니라 다시 pull하거나 다시 빌드하여 복구한다 | none | none |
| POL-0021-R35 | 재빌드 예외 | 필수: 기록된 source evidence를 갖춘다 | none | none |
| POL-0021-R36 | Rehearsal | 필수: isolated target, 호환되는 engine version, disposable credential을 사용한다 | none | 날짜가 기록된 rehearsal report |
| POL-0021-R37 | Rehearsal | 필수: application-level read/write를 증명한다 | none | 날짜가 기록된 rehearsal report |
| POL-0021-R38 | Rehearsal | 필수: planning RTO 대비 경과 시간을 기록하고 관찰된 recovery point를 명시한다 | none | 날짜가 기록된 rehearsal report |
| POL-0021-R39 | Rehearsal 이후 | 필수: test copy를 폐기하거나 안전하게 보관한다 | none | none |
| POL-0021-R40 | Production 교체 | 필수: rollback을 갖춘 별도로 승인된 cutover로 한다 | 수동 | none |
| POL-0021-R41 | 항상 | 필수: 문서의 정적 검증과 runtime 운영 승인을 분리한다 | none | none |
| POL-0021-R42 | service image/profile/port/secret/mount, DDL·init, capacity 또는 backup 범위 변경 | 필수: 이 Policy와 linked Guide/Runbook을 함께 검토한다 | none | none |
| POL-0021-R43 | 항상 | 필수: engine secret/certificate는 이 subject의 credential 계약을, 앱 인증 연동은 `POL-0079`를, source 반영·재기동은 `POL-0006`을, 보존·삭제는 `POL-0021`의 적용 통제를 따른다 | none | none |
| POL-0021-R44 | 소유 artifact·복구 지점·expiry가 불명확할 때 | 필수: 삭제/재생성을 중단한다 | none | none |
| POL-0021-R45 | 항상 | 금지: 기존 Exceptions 외의 새 예외를 승인된 것으로 간주 | none | none |
| POL-0021-R46 | offsite 상한 override | 금지: 새 owner 결정 없이 R2 상한을 올린다. `BACKUP_OFFSITE_MAX_BYTES`는 상한을 낮추기만 하며, `offsite.sh`의 기본값을 고치는 것도 같은 결정이 필요하다 | none | none |
| POL-0021-R47 | offsite 실행 중 저장 크기를 읽을 수 없을 때 | 필수: 업로드하지 않고 exit 65로 실패한다(fail closed) | none | none |
| POL-0021-R48 | WAL 수준 원격 RPO(`repo2-type=s3`) 필요 | 필수: 새 owner 결정을 이 정책에 기록한 뒤에만 도입한다 | 수동 | none |
| POL-0021-R49 | OpenBao unseal에 cloud KMS 선택 | 필수: 그 KMS가 R2 provider 계정을 공유하는지 먼저 결정한다 | 수동 | none |
| POL-0021-R50 | 제외 범위 | 필수: 제외는 SeaweedFS `loki-bucket`·`tempo-bucket`·`_meta` collection volume file과 `mng` stanza의 WAL segment뿐이며 다른 SeaweedFS state·운영 state는 계속 백업한다. WAL은 같은 run의 backup이 `--archive-copy`로 성공했을 때만 뺀다 | `tests.validation.test_mng_pg_backup_without_archive` | none |
| POL-0021-R51 | offsite egress와 R2 자격 증명 | 필수: egress는 `restic_offsite_net`의 `restic-offsite`만 가지며, R2 자격 증명은 `secrets/backup/` 파일(Docker Secret)과 host 밖 offline 사본에만 두고 OpenBao 일반 consumer 이관 대상으로 삼지 않는다 | none | none |
| POL-0021-R52 | 원격 정리 완료 판정 | 금지: 달력 도달, 계획 작성, 문서 인수를 실제 원격 `forget-prune`·`prune`·`repack`·`trim` 실행과 정리 증거로 취급한다 | none | none |
| POL-0021-R53 | LLM Wiki 자료 폴더(`library` set) | 필수: 이 host의 별도 repository에만 두고 `restic-offsite`에 연결하지 않는다. 크기 예산은 state와 따로 20 GiB이고 SSD에 25 GiB를 남길 수 있을 때만 쓴다. R2 복사 뒤에 실행하며, 이 단계의 실패는 run을 실패시키지만 다른 set과 원격 복사를 막지 않는다. 금지: owner 승인 없이 원본 파일을 host 밖으로 복사한다. Wiki가 뽑아 DB에 넣은 글은 이 규칙의 대상이 아니며 `dev-pg` backup과 함께 암호화되어 R2로 간다 | `tests.validation.test_wiki_library_backup` | none |

전체 export·백업·검증 성공이 유효 복구 세트의 필수 조건이다. 현재 `restic_ok`는 Restic backup/check만 gate하므로 앞선 pgBackRest/globals/Valkey/SQLite/SeaweedFS 실패에도 partial snapshot/copy가 생길 수 있다. 종료1·성공 timestamp 부재를 실패로 유지하고 snapshot 존재로 승격하지 않는다. 자동 skip 강화는 별도 구현 사항이다. `archive_timeout`의 5분은 segment 전환 설정이며 성공 archive RPO 보장이 아니다.

제외는 SeaweedFS `loki-bucket`·`tempo-bucket` collection, filer 변경 이력인 `_meta` collection, `mng` stanza의 WAL segment에만 적용된다. 이력은 98일에 2.75 GB였고 filer metadata export에 들어 있지 않아 복원해도 읽을 수 없으며, WAL은 하루 70~90 MB로 R2 증가량의 대부분이었다. 다른 bucket, master tree, filer metadata export와 Prometheus·Alertmanager·Grafana 등 나머지 운영 state는 위 matrix대로 백업하며, 이 제외는 telemetry 수집 흐름을 바꾸지 않는다. 원격 정리(`forget-prune`, `prune`, `repack`, `trim`)는 owner가 실행하고 그 결과를 기록해야 완료다. 달력 날짜가 지났거나 계획·문서가 생겼다고 완료로 처리하지 않으며, 기존 lock·보존·backup·복구 조건을 그 이유로 완화하지 않는다.

1. destination은 source volume 밖에, 다른 physical disk에 있어야 한다.
   `BACKUP_STATE_REPO_DIR`(system SSD)는 data-disk state의 복사본을,
   `BACKUP_HOST_REPO_DIR`(data disk)는 `secrets/`와 `.env`, LLM Wiki 철회 기록의 복사본을 담는다. 철회 기록은 dev-pg의 WAL을 담는 state set보다 나중에 저장해야 하므로 host set에만 둔다;
   orchestrator는 자신의 source와 같은 filesystem에 있거나 그 안에 있는
   repository를 거부한다. 서로 다른 filesystem이 같은 physical disk일 수 있으므로 물리 매핑 검증은 별도 필수다. 오프사이트(선택 이유는 아래 "원격 사본을 Cloudflare R2에 둔 이유"): 로컬 backup과 check가
   성공하면 `restic-offsite`가 두 Restic repository의 snapshot을, state
   set 안의 pgBackRest repository까지 포함해 bucket lock이 걸린 Cloudflare R2
   repository 하나로 복사한다. host의 token은 object를 쓸 수 있지만 bucket을
   관리하거나 지우지 못한다. R2 설정과 일일 copy는
   동작 중이다. 전체 export 성공과 격리 restore를 별도로 확인하기 전 recoverability는 미검증이며 원격 RPO 하루는 계획 목표다. R2
   repository는 10 GB를 절대 넘지 않는다(owner 2026-10-20). 올린 뒤 저장 byte가
   8.5 GB(2026-12-24 owner가 7.5 GB에서 상향)를 넘을 수 있으면 업로드를 거부하고 run이 실패한다. 그동안 원격 RPO는 지켜지지
   않는다. bucket은 30일 lock을 유지하고 매일 실행은 아무것도 지우지 않으며, 올림 여부는 저장 byte에 5%를 더해 추정한다. 원격 보존은 owner가 매달 실행하는 `forget-prune`(최근 30일 전부와 월 1개씩
   12개월)이고, 상한에 가까우면 snapshot을 지우지 않는 `prune`으로 쓰이지 않는 pack을 지우고 `repack`으로 일부만 쓰이는 pack의 빈 부분을 비운다. 상한은 이 repository의 파일만 세므로 같은 계정의 다른 R2 사용은 따로
   확인한다(RUN-0021 8.2, 8.5, 8.6). 전체 host/state 복원
   리허설(RUN-0021 8.3)은 아직 기록이 없어 offsite recovery는 검증되지 않았다.
2. SSD repository의 크기 예산은 `BACKUP_STATE_MAX_GIB`(8 GiB, owner 2026-10-10; 이전 5 GiB, 2026-09-22)
   이다. pgBackRest와 export 이후 검사에서 초과하면 run이 실패하고 해당 Restic 단계를 건너뛴다. 실행 중 quota는 아니며 후속 쓰기로 초과할 수 있다;
   예산을 맞추려고 snapshot을 자동으로 삭제하지도 않는다. 같은 disk의 `library` repository는 이 크기에서
   빼고 20 GiB 예산을 따로 둔다. owner `@buenhyden`이 2026-12-31에 이 set을 host 안에만 두기로 했다:
   저작권이 있는 책이나 개인 문서가 들어갈 수 있고 R2가 상한에 가깝다. 대신 host 손실은 막지 못한다. 파일에서 뽑은 글은 Wiki DB에 그대로 있어 암호화된 `dev-pg` backup과
   함께 R2로 가며, owner가 같은 날 이를 받아들였다.
3. Backup key BKP-001과 BKP-002, R2 secret BKP-003~005는 이 host 밖에
   offline 사본을 두고 OpenBao에는 절대 두지 않는다. Restic의 host
   repository는 key를 담지만 열려면 BKP-002가 필요하고, R2 repository는
   BKP-003이 필요하다.
4. backup을 소유하는 scheduler는 하나뿐이다: host의 `hyhome-backup.timer`.
   Airflow와 다른 scheduler는 backup을 실행하지 않는다. Snapshot 삭제
   (`forget-prune`)는 별도 승인을 받는 manual procedure다.
5. engine이 지원하는 export 또는 snapshot method를 사용한다. active
   PostgreSQL, SQLite, Valkey, SeaweedFS, Qdrant, Loki, Tempo storage의
   raw 복사본은 승인된 backup artifact가 아니다. SeaweedFS volume tree는
   needle이 append-only이고 vacuum이 일시 중지되며 filer metadata가 먼저
   export되기 때문에만 live로 읽는다. 그 set의 restore는 rehearsal을 거쳤다
   (GDE-0024); Restic이 읽는 동안 변경된 object는 그 set에서 누락될 수 있다
   (POL-0024).
6. service, engine/source version, timestamp, scope, 의미 있는 경우
   object/file count, byte size, cryptographic hash를 담은 manifest를
   기록한다.
7. password, unseal material, database dump, workflow credential, 또는
   secret-rendered agent output을 Git이나 generic evidence tree에 두지
   않는다.
8. Destructive recovery, cutover, cleanup, credential rotation, live service
   변경은 별도로 승인된 task가 필요하다. 이 policy는 이를 승인하지 않는다.

#### 원격 사본을 Cloudflare R2에 둔 이유

로컬 repository는 source와 다른 disk에 있지만 모두 한 host에 있다. host 도난·화재·침수·전원
사고, 두 disk의 동시 손상, host를 암호화하는 ransomware가 일어나면 모든 사본을 잃는다.
원격 사본은 host를 잃어도 복구할 수 있고, client에서 암호화해 원격에는 암호문만 보이며,
host와 함께 사라지는 OpenBao에 의존하지 않고, 새 credential이 적고 무인으로 돌며,
ransomware나 실수로 지울 수 없고, owner 상한 10 GB를 넘지 않아야 한다. 소유자
`@buenhyden`이 정했으며 2026-11-06부터 적용한다(10 GB 상한은 2026-10-20 결정).

| 선택 | 결과 | 이유 |
| --- | --- | --- |
| Cloudflare R2에 Restic repository 하나 | 채택 | 10 GB까지 무료 구간이 있고 egress가 무료이며 bucket 하나로 좁힌 token을 쓴다. 무인 timer로 host 손실을 막는다 |
| Backblaze B2 | 선택하지 않음 | 쓸 수 있는 안이었다. R2를 고른 차이는 따로 기록되어 있지 않다 |
| Wasabi, S3 Glacier Instant Retrieval | 거절 | 작은 repository에 Wasabi는 1 TB 최소 과금이, Glacier는 `check`·`prune`의 retrieval 비용이 맞지 않는다 |
| 두 번째 로컬 disk 또는 USB 교대 | 거절 | 연결해 둔 disk는 host 사고를 함께 겪고 교대는 끊기기 쉽다 |
| 다른 장비의 SFTP·rest-server | 거절 | 상대 장비의 가용성·신뢰와 새 network 경로에 의존한다 |
| 미루기 | 거절 | host를 잃으면 모두 잃는다 |

받아들인 비용은 다음과 같다. 상한에 닿으면 owner가 정리할 때까지 업로드가 멈추고 원격
사본은 낡는다. 원격 사본은 `secrets/` 전체와 OpenBao unseal share(SEC-003)를 BKP-003 하나로
담으므로 BKP-003과 R2 접근이 함께 새면 모든 secret이 노출된다. R2 계정은 원격 사본의 새
단일 장애점이다.

업로드 거부 상한은 낮출 수 있지만 새 owner 결정 없이 올리지 않는다. 채택 때 9 GB였고,
2026-11-25에 7.5 GB로 낮췄다. 2026-12-24에는 업로드가 거부되고 2026-12-22의 `prune`이 30일
lock 아래에서 아무것도 비우지 못해 8.5 GB로 올렸다.

다시 볼 때: WAL 수준의 원격 RPO가 필요해지거나(`POL-0021-R48`), OpenBao unseal에 cloud
KMS를 고르거나(`POL-0021-R49`), owner가 정리해도 상한 때문에 업로드가 계속 거부될 때.

#### Development backup chain

개발 pgBackRest 편입은 기존 state set과 예산·실패 경보를 재사용합니다.
`dev-pgbackrest/`는 read-only source이며 관리 stanza/key/PGDATA와 독립입니다.
개발 backup/check 실패·서버 중단·export 실패 시 전체 성공 timestamp를 기록하지
않습니다. 부분 snapshot/copy는 복구 PASS가 아닙니다. 연속 WAL archive는 `dev`
stanza가 먼저 만들어진 뒤에만 켭니다. stanza가 없거나 `archive_mode=off`이면
`check`가 실패하고 그 밤의 백업 실행 전체가 실패로 남습니다. archive가 계속
실패하면 `archive-push-queue-max=2GiB`를 넘는 WAL은 버려지고 그 구간은 PITR
공백입니다. 보존 정책 축소, offsite 쓰기, 실제 cutover restore는 별도 구체적
승인 대상입니다.

#### Retired state

보존되던 MinIO data와 보존되던 Vault tree
(`${DEFAULT_MOUNT_VOLUME_PATH}/security/vault`)는 퇴역한 Spec Task에 따라
2026-09-25에 폐기되었고 이로써 퇴역한 Spec rollback path가 종료되었다.
Restic은 더 이상 `security/vault`를 포함하지 않는다; 이를 담은 기존
snapshot은 위의 Restic retention에 따라 age out된다.

#### Rebuild exception: loopback registry

`${DEFAULT_REGISTRY_DIR}`은 2026-10-20부터 state set에 없다.
2.9 GiB의 보관 이미지가 SSD repository를 예산 밖으로 밀어냈기 때문이다. 복구는
Restic이 아니라 다시 pull하거나 다시 빌드하는 것이고, RPO는 "재빌드 또는 재pull"이다.
19개 repository의 source evidence는 다음과 같다.

| Archive | Source evidence | 복구 |
| --- | --- | --- |
| upstream 이미지 11개 | `alpine:3.22`, `couchdb:3.5.2`, `curlimages/curl:8.22.0`, `ghcr.io/hadolint/hadolint:v2.14.0`, `ghcr.io/zalando/spilo-17:4.0-p3`, `haproxy:3.4.4`, `mongo-express:1-18-alpine3.19`, `openpolicyagent/conftest:v0.70.1`, `opensearchproject/opensearch-dashboards:3.8.0`, `quay.io/coreos/etcd:v3.7.1`, `sonarqube:26.9.0.129388-community` (2026-10 SSD 이전 때 multi-platform index가 single-platform manifest로 저장된 이미지) <!-- runtime-version-exception: history — tags archived and removed locally during the 2026-10 SSD move, not the current Compose pins --> | 같은 태그를 다시 pull한다. image ID는 원래와 다르다 |
| `hy-home/storybook`, `hy-home/storybook-mcp` | 옛 태그 5개가 가리키는 commit은 2026-12-16 이력 초기화로 없다 | 복구하지 않는다. source는 2026-12-30에 삭제했다 |
| `hy-home/dbt-postgres` | 추적되는 Dockerfile | 다시 빌드한다 |
| `hy-home/stalwart-config` | 보관한 옛 태그의 Compose와 Dockerfile은 2026-12-16 이력 초기화로 없다 | 옛 태그는 복구하지 않는다. 현재 pin으로 빌드한다 |
| `hy/gatus` 6개 태그, `hy-home-lab-opensearch-*` 3개 | 기록된 source commit이 없다 | 복구하지 않는다. 디스크를 잃으면 사라진다 |

마지막 행은 source evidence가 없어 재빌드 예외가 아니다. owner가 2026-10-20에 그
손실을 수용했다. storybook과 stalwart-config의 옛 태그도 이력 초기화 뒤 같은 상태다. 2026-12-22 owner 지시로
같은 분류로 두어, HDD registry에 남기되 디스크를 잃으면 복구하지 않는다. 보관 후 로컬 사본은 지워졌으므로 HDD registry가
host의 유일한 사본이다.

#### Restore acceptance

Rehearsal은 isolated target, 호환되는 engine version, disposable credential을
사용한다. application-level read/write를 증명하고, planning RTO 대비
경과 시간을 기록하며, 관찰된 recovery point를 명시하고, 이후 test copy를
폐기하거나 안전하게 보관한다. Production 교체는 rollback을 갖추고 별도로
승인된 cutover다.

#### Accountable lifecycle boundary

적용 identity: `restic`, `restic-offsite`, `backup-sqlite-export`. 문서의 정적 검증과 runtime 운영 승인을 분리한다. @buenhyden이 named consumer·target·중단 영향·보존 기간과 예외를 소유한다. service image/profile/port/secret/mount, DDL·init, capacity 또는 backup 범위 변경 시 이 Policy와 linked Guide/Runbook을 함께 검토한다. engine secret/certificate는 이 subject의 credential 계약을, 앱 인증 연동은 적용되는 [POL-0079](../03.identity-and-access/0079-application-auth-integration.md)를, source 반영·재기동은 [POL-0006](../01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary), 보존·삭제는 [POL-0021](0021-backup-and-restore.md)의 적용 통제를 따른다. exporter와 stateless job 자체에는 database restore가 없지만 설정·credential와 그 작업이 변경하는 upstream state는 제외되지 않는다. 소유 artifact·복구 지점·expiry가 불명확하면 삭제/재생성을 중단한다. 기존 Exceptions 외의 새 예외는 승인된 것으로 간주하지 않는다.

### Exceptions

HOME state owner; rebuildable exception은 기록된 source evidence가 필요하다.
Exception은 runtime mutation, plaintext secret, active storage의 raw 복사,
또는 same-host availability 주장을 승인하지 않는다.

#### Approval and Review

profile, image, volume, credential, consumer, retention, 또는 upstream
lifecycle 변경 이후, 그리고 보존되는 동안 최소 연 1회 검토한다.

## Enforcement

### Mechanisms

root configuration과 scoped static policy check를 검증한 다음, promotion
또는 cutover 전에 application-level acceptance를 갖춘 isolated compatible
restore를 요구한다. 미검증 runtime 속성은 명시적으로 기록한다.

### Limits

정책은 정적 정책 검사와 격리 restore 수용을 요구하지만 규칙별로 지정하지 않으며, 현재 상태에 대해 아래 항목은 입증되지 않았거나 수동에 의존한다.

- 유효 복구 세트(POL-0021): R1-R3에는 정책이 지정한 검사가 없다.
- repository와 offsite(POL-0021): R5, R10-R11은 수동 검토나 승인에 의존한다; R6-R8, R12, R14에는 정책이 지정한 검사가 없다.
- key와 scheduler(POL-0021): R15, R19은 수동 검토나 승인에 의존한다; R16-R18에는 정책이 지정한 검사가 없다.
- backup 방식과 기록(POL-0021): R25은 수동 검토나 승인에 의존한다; R20-R24, R26에는 정책이 지정한 검사가 없다.
- 개발 backup chain(POL-0021): R32은 수동 검토나 승인에 의존한다; R27-R31, R33-R35에는 정책이 지정한 검사가 없다.
- restore 수용과 lifecycle(POL-0021): R40은 수동 검토나 승인에 의존한다; R36-R39, R41-R45에는 정책이 지정한 검사가 없다.
- 날짜가 기록된 rehearsal report가 입증하기 전까지 모든 restore는 계획된 절차이며 recoverability는 미검증이다.
- `restic_ok`는 Restic backup/check만 gate하므로 앞선 단계 실패에도 partial snapshot/copy가 생길 수 있고 자동 skip 강화는 별도 구현 사항이다.
- 서로 다른 filesystem이 같은 physical disk일 수 있어 물리 매핑 검증은 별도 필수이며 이 정책은 검사를 지정하지 않는다.
- 오프사이트 복사와 원격 RPO 하루는 계획 목표이며, 전체 host/state 복원 리허설(RUN-0021 8.3)이 기록되기 전에는 offsite recovery가 검증되지 않았다.
- SSD repository 크기 예산은 실행 중 quota가 아니어서 후속 쓰기로 초과할 수 있다.
- `archive_timeout` 5분은 성공 archive RPO를 보장하지 않는다.
- 미검증 runtime 속성은 명시적으로 기록해야 한다.
- offsite 상한과 실패 방식(POL-0021): R48-R49는 수동 검토나 승인에 의존한다; R46-R47에는 정책이 지정한 검사가 없고 구현은 `infra/09-platform-ops/restic/offsite.sh`가 소유한다.
- offsite 경계·원격 정리 판정(POL-0021): R51-R52에는 정책이 지정한 검사가 없다. R50의 검사는 WAL 제외 조건만 본다.

## Ownership

### Owner

책임 소유자는 frontmatter `owner`인 **@buenhyden**이다.

### Review Triggers

- WAL 수준 원격 RPO(`repo2-type=s3`) 도입 또는 OpenBao unseal용 cloud KMS 선택은 새 owner 결정과 이 정책 갱신을 요구한다(R48-R49).
- [Backup and Restore Guide](../../01.guides/10.platform-and-backup/0021-backup-and-restore.md) and [Runbook](../../03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)
- [Storage exhaustion runbook](../../03.runbooks/05.databases-and-storage/0035-storage-exhaustion.md)
- [PostgreSQL backup and restore](https://www.postgresql.org/docs/current/backup.html)
- [SQLite Online Backup API](https://sqlite.org/backup.html) and [backup-copy hazards](https://sqlite.org/howtocorrupt.html)
- [Valkey persistence](https://valkey.io/topics/persistence/)
- [Qdrant snapshots](https://qdrant.tech/documentation/concepts/snapshots/)
- [Grafana backup guidance](https://grafana.com/docs/grafana/latest/administration/back-up-grafana/)
- [OpenBao Raft operator commands](https://openbao.org/docs/commands/operator/raft/)
- [pgBackRest user guide](https://pgbackrest.org/user-guide.html) and [command reference](https://pgbackrest.org/command.html)
- [Restic repository preparation](https://restic.readthedocs.io/en/stable/030_preparing_a_new_repo.html) and [snapshot removal](https://restic.readthedocs.io/en/stable/060_forget.html)
