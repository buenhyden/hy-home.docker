---
title: "Restic Backup Jobs"
version: "2.1.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
---

# Restic Backup Jobs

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

HOME 상태를 서로 다른 물리 디스크에 있는 두 개의 암호화된 Restic 저장소로
스냅샷하고, 두 저장소를 오프사이트의 Cloudflare R2 저장소 하나로 복사하는
1회성 작업입니다(PROD-ADR-0018). `mng-pg`와 `dev-pg`의 pgBackRest도 함께 구동하는 호스트
오케스트레이터와 타이머를 포함합니다.

###### Audience
<!-- core-payload-level:4 -->

백업을 실행·검증·복구하는 운영자와 백업 경계를 검토하는 담당자.

###### Scope
<!-- core-payload-level:4 -->

범위 내: [`sets/state-include.txt`](sets/state-include.txt)에 allowlist로
등록된 파일 안전 data-disk 트리, 일관된 내보내기 결과(PostgreSQL globals,
Valkey RDB, SQLite 데이터베이스 두 개(Grafana, Gatus)와 blog-ingestion Gateway의 online backup(정상 사본이면 정수 수량과 `integrity=ok`만 journal에 한 줄로 남김), Firecrawl NuQ의 `nuq`·`firecrawl_gate` schema dump, dev-pg globals·schema, dev-valkey RDB, OpenBao Raft snapshot, SeaweedFS filer metadata), Hermes attester 상태,
`secrets/`와 `.env`.
범위 외: allowlist에 없는 모든 것, 특히 POL-0021에 별도 방식이 정의된 live
엔진 디렉터리. pgBackRest 저장소는 state Restic 저장소에 담겨 R2로 갑니다
(원격 RPO 하루). pgBackRest가 S3로 직접 보내는 저장소는 없습니다.

###### Structure
<!-- core-payload-level:4 -->

```text
restic/
├── docker-compose.yml     # restic, restic-offsite, backup-sqlite-export (profile backup)
├── backup.sh              # 조회·초기화·검사·승인된 처분, host coordinator의 내부 backup
├── offsite.sh             # R2 조회·검사·승인된 처분/복구, host coordinator의 내부 copy
├── export_sqlite.py       # Online Backup API copies with integrity check
├── sets/                  # state-include, state-exclude, host-exclude
├── bin/hyhome-backup.sh   # host orchestrator (lock, disk preflight, order)
└── systemd/               # hyhome-backup.service and .timer
```

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| 로컬 Restic 저장소 `/repo/state`, `/repo/host` (`BACKUP_STATE_REPO_DIR`, `BACKUP_HOST_REPO_DIR`) | `restic` | `restic-offsite` (읽기 전용 `DAC_READ_SEARCH`) | `restic_password`로 암호화된 두 저장소이며 `create_host_path: false`를 사용한다. | 같은 파일시스템이면 종료 코드 64, 잠금 사용 중이면 75, `BACKUP_STATE_MAX_GIB` 이상이면 Restic 단계를 실패 처리한다. |
| R2 저장소 `s3:https://<BACKUP_OFFSITE_R2_ACCOUNT_ID>.r2.cloudflarestorage.com/<BACKUP_OFFSITE_R2_BUCKET>` | `restic-offsite` (`restic_offsite_net`) | Cloudflare R2 오프사이트 저장소 | `restic copy --no-lock --from-repo`로 복사하며 R2 키는 환경 변수로만 넘긴다. | 원격이 7.5 GB를 넘을 수 있으면 exit 66으로 끝나고 실패하면 unit도 실패한다. |
| 지표 `hyhome_backup_offsite_repo_bytes` | 호스트 오케스트레이터 `bin/hyhome-backup.sh` | 이 README는 소비자를 기록하지 않는다. | `copy`가 남긴 원격 저장 byte 수를 기록한다. | run이 실패해도 기록하며 복구는 RUN-0021을 따른다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

- 프로필 `backup` (분류는 automation이며 HOME이 아님). `restic`은 기본값이
  `snapshots`이므로 `up`을 실행해도 아무것도 바뀌지 않습니다.
- `restic`은 `DAC_OVERRIDE`만 가진 root로 실행되며 `network_mode: none`이고
  모든 소스는 읽기 전용으로 마운트됩니다. `/repo/state`와 `/repo/host`만
  쓰기 가능합니다. 저장소와 staging은 `create_host_path: false`를 사용합니다.
- `backup-sqlite-export`는 WAL 리더가 `-shm` 파일을 필요로 하기 때문에만
  Grafana와 Gatus 데이터 디렉터리를 쓰기 가능하게 마운트하며
  UID 1000이 소유하는 0600 복사본을 staging에 씁니다.
- `restic`은 저장소 인덱스와 tmpfs 캐시에 `mem_limit: 1g`를 가지며, 측정 전이므로
  reservation은 limit과 같다(POL-0107). `cmd`는 읽기 명령만 전달하고
  `--no-lock`으로 저장소의 잠금 객체도 만들지 않습니다. 삭제는 확인 값이 필요한
  `forget-prune`과 `trim`을 통해서만 실행됩니다.
- 환경 변수 키: `BACKUP_STATE_REPO_DIR`, `BACKUP_HOST_REPO_DIR`,
  `BACKUP_STATE_MAX_GIB`,
  `DEFAULT_MOUNT_VOLUME_PATH`, `DEFAULT_OBSERVABILITY_DIR`,
  `BACKUP_OFFSITE_R2_ACCOUNT_ID`, `BACKUP_OFFSITE_R2_BUCKET`,
  `SECRETS_GID`. Secret: `restic_password` (BKP-002).
- 오케스트레이터는 경로를 `docker compose config`에서 읽고 `.env`를 직접
  소싱하지 않으며 `flock` 잠금을 사용합니다(사용 중이면 종료 코드 75).
  여유 공간이 20 GiB 미만이거나 저장소가 소스와 같은 파일시스템을
  공유(또는 그 안에 위치)하면 종료 코드 64를 반환하고 pgBackRest 만료 이후
  `BACKUP_STATE_REPO_DIR`가 `BACKUP_STATE_MAX_GIB`(8) 이상이면 Restic 단계를
  건너뛰고 실패 처리하며 종료 시 항상 staging을 비웁니다.
- `restic-offsite`만 외부로 나가는 네트워크(`restic_offsite_net`)를 가진
  백업 작업입니다. 로컬 저장소 두 개만 읽기 전용(`DAC_READ_SEARCH`)으로
  마운트하고, `restic copy --no-lock --from-repo`로
  `s3:https://<BACKUP_OFFSITE_R2_ACCOUNT_ID>.r2.cloudflarestorage.com/<BACKUP_OFFSITE_R2_BUCKET>`에
  복사합니다. secret은 `restic_password`(원본), `restic_offsite_password`
  (BKP-003), `r2_access_key_id`(BKP-004), `r2_secret_access_key`(BKP-005)이며,
  스크립트는 R2 키를 출력하지 않고 환경 변수로만 넘깁니다. `BACKUP_OFFSITE_R2_ACCOUNT_ID`나
  `BACKUP_OFFSITE_R2_BUCKET`이 비어 있으면 오케스트레이터는 이 단계를 건너뜁니다. 로컬 backup과 check가
  성공한 뒤 `copy`를 실행하고, 일요일에는 `check --read-data-subset 10%`도
  실행합니다. 실패하면 unit도 실패합니다. `copy`와 `artifact`는 올린 뒤 원격이
  7.5 GB를 넘을 수 있으면 아무것도 올리지 않고 exit 66으로 끝납니다(owner 상한 10 GB,
  RUN-0021 8.2). `copy`는 원격의 저장 byte 수를 남기고, 오케스트레이터는 run이
  실패해도 이를 `hyhome_backup_offsite_repo_bytes`로 기록합니다. `cmd`는 읽기
  명령만 넘깁니다.
  원격 삭제는 owner가 확인 값과 함께 실행하는 `forget-prune`(매달)과,
  snapshot을 지우지 않고 쓰이지 않는 pack만 지우는 `prune`, 승인한 날짜보다
  오래된 snapshot을 로컬과 같은 날짜로 지우는 `trim`, 예전 memory export를
  담은 snapshot만 목록 SHA-256 확인 값으로 다시 쓰는 `memory-export-rewrite`뿐입니다
  (`memory-export-targets`는 읽기 전용 목록; RUN-0021 8.5, 무료 한도 관리는 8.6).
- `mng-pg`는 로컬 빌드이며 레지스트리가 없습니다. pull에는
  `docker compose pull --ignore-buildable`을 사용합니다.
- 2026-11-18 owner 결정으로 공유 기억(`.workspace-memory`)은 백업에서 제외합니다.
  매일의 run은 기억을 export하거나 staging·snapshot에 넣지 않습니다. 이전
  snapshot에 남은 기억 export와 수동 백업의 제거는 RUN-0021 "공유 기억 백업
  제외"를 따릅니다.

###### Security Boundary
<!-- core-payload-level:4 -->

`restic`은 `network_mode: none`과 읽기 전용 소스 마운트로 실행하고, 외부 네트워크는 `restic-offsite`(`restic_offsite_net`)만 가진다. 사용하는 secret은 `restic_password`, `restic_offsite_password`, `r2_access_key_id`, `r2_secret_access_key`이며 R2 키는 출력하지 않는다.

#### Usage

##### Prerequisites

Restic과 Python 이미지는 [`docker-compose.yml`](docker-compose.yml)에 고정되어
있으며 pgBackRest는
[`mng-pg` 이미지](../../04-data/mng-db/pg/backup/Dockerfile)에
고정되어 있습니다.

##### Selected Start

새 소스를 추가할 때는 먼저 일관된 방식을 결정합니다. 파일 안전 트리는
allowlist 한 줄을 추가하고, live 엔진은 `bin/hyhome-backup.sh`에 내보내기
단계를 추가하며 안전하게 복사할 수 있게 되기 전까지는 줄을 추가하지
않습니다. 삭제는 `forget-prune`과 `trim`의 확인 값 뒤에 유지합니다. 설정, 실행,
복구는 백업 Runbook을 따릅니다.

소스 경로를 `09-platform-ops`로 이전해도 호스트에 복사해 설치한
`hyhome-backup.service`는 예전 ExecStart 경로를 유지할 수 있습니다. 운영 배포 시
다음 예약 백업에 의존하기 전에 소유자가 기존 설치 절차에 따라 정확한 unit을
갱신하고 daemon-reload 적용을 확인해야 합니다. timer 이름·일정과 사용자·그룹은
그대로 유지하며, 활성화·catch-up 실행·수동 백업은 별도 승인 대상입니다.
이 저장소 변경은 설치된 unit 갱신이나 실제 백업 성공을 뜻하지 않습니다.

#### Checks

##### Readiness

```bash
python3 -m unittest tests.validation.test_compose_baseline_gates.BackupContractTests
HYHOME_BACKUP_REHEARSAL=1 python3 -m unittest tests.validation.test_compose_baseline_gates.BackupRestoreRehearsalTests
systemd-analyze verify infra/09-platform-ops/restic/systemd/hyhome-backup.service infra/09-platform-ops/restic/systemd/hyhome-backup.timer
```

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

[documentation entry point](../../../docs/README.md)를 통해 Stage 05 대상
`10.platform-and-backup/0021-backup-and-restore`(GDE/POL/RUN-0021)로 이동합니다. 오프사이트
대상 결정은 `docs/05.operations/02.policies/10.platform-and-backup/0021-backup-and-restore.md`(백업·복구 정책)를 참고합니다.

- [10-platform-and-backup runbooks](../../../docs/05.operations/03.runbooks/10.platform-and-backup/README.md): RUN-0021 backup-and-restore

###### Observability and Recovery
<!-- core-payload-level:4 -->

오케스트레이터는 run이 실패해도 `hyhome_backup_offsite_repo_bytes`를 기록하고, 저장소가 소스와 같은 파일시스템이면 종료 코드 64, 잠금 사용 중이면 75, 원격 용량 초과 위험이면 66으로 중단한다. 복구 절차는 [10-platform-and-backup runbooks](../../../docs/05.operations/03.runbooks/10.platform-and-backup/README.md)의 RUN-0021 백업·복구 Runbook을 따른다.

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
