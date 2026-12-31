---
title: "Backup and Restore Runbook"
version: "2.6.21"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: "operations"
artifact_id: "RUN-0021"
parent_ids:
- "GDE-0021"
created: "2026-09-22"
next_review_at: "2027-05-13"
---

# Backup and Restore Runbook

## Trigger and Scope

### Trigger

pgBackRest, Restic, SQLite export, R2 오프사이트 사본의 설정·실행·검증·복구 절차를 다룬다. 공유 에이전트 memory 저장소는 백업 대상이 아니며 그 운영은 [harness maintenance](../../../00.workspace/06.maintenance/0001-harness-maintenance.md)가 소유한다. 정책은 [POL-0021](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md), 설명은 [GDE-0021](../../01.guides/10.platform-and-backup/0021-backup-and-restore.md)이 소유한다.

backup repository를 준비하거나, `mng-pg`를 pgBackRest image로 전환하거나,
backup을 실행/검증하거나, PostgreSQL을 isolation 환경에서 특정 시점으로
복원하거나, Restic에서 파일을 복원하거나, 오래된 snapshot을 삭제하거나,
R2 오프사이트 사본을 설정하거나 그 사본에서 복원할 때 사용한다.

### Targets

- Guide: [GDE-0021](../../01.guides/10.platform-and-backup/0021-backup-and-restore.md); Policy: [POL-0021](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md)
- Alerts: [host backup rules](../../../../infra/06-observability/prometheus/config/alert_rules/alert_rules.local.infra.yml)
- Runtime pins: [Restic Compose](../../../../infra/09-platform-ops/restic/docker-compose.yml)
  and the [`mng-pg` image](../../../../infra/04-data/mng-db/pg/backup/Dockerfile)
- Rehearsal: `HYHOME_BACKUP_REHEARSAL=1 python3 -m unittest tests.validation.test_compose_baseline_gates.BackupRestoreRehearsalTests tests.validation.test_mng_pg_backup_without_archive`

- [pgBackRest user guide](https://pgbackrest.org/user-guide.html)
- [Restic: preparing a repository](https://restic.readthedocs.io/en/stable/030_preparing_a_new_repo.html)
- [Restic: removing snapshots](https://restic.readthedocs.io/en/stable/060_forget.html)

## Preflight

### Authority

service를 재시작하거나 repository에 쓰거나 snapshot을 삭제하는
모든 단계는 target을 명시한 별도의 approval이 필요하다.

### Environment

실행 중인 checkout의 repository root에서 command를 실행한다. secret 파일이나
rendered Compose model을 절대 출력하지 않는다.

## Procedure

### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 1. `.env` sync와 secret 생성, backup 디렉터리와 key를 준비한다 | `.env`에 `BACKUP_STATE_REPO_DIR`, `BACKUP_HOST_REPO_DIR`, `BACKUP_STATE_MAX_GIB`, `POSTGRES_ARCHIVE_TIMEOUT`가 추가되고 디렉터리가 나열된 owner로 존재하며 BKP-001/BKP-002 파일이 존재한다 | 경로에 만들지 않은 데이터가 있으면 중단한다 |
| 2 | 2. `mng-pg`를 pgBackRest image로 전환하기 전에 logical dump를 만든다(공유 DB 중단 승인 필요) | dump의 성공 종료/hash/도구·server version만 보호된 evidence에 기록한다 | 실패/빈 결과는 복구 지점이 아니며 소유한 불완전 artifact를 보존하고 중단한다 |
| 3 | 3. Restic을 초기화하고 systemd timer를 설치한다(1회) | `init`은 이미 있는 repository는 건너뛰고 re-key하지 않는다 | 실패 시 Stop Conditions에 따라 중단하고 @buenhyden에게 escalation |
| 4 | 4. backup을 실행하거나 확인한다 | exit 0, 새 pgBackRest backup, 새 Restic snapshot 세 개(state, host, library), `restic check` no errors, 빈 `staging/` | exit 75는 다른 run의 lock, exit 64는 디렉터리 누락/여유 20 GiB 미만/repository 위치 문제로 판단하고 중단한다 |
| 5 | 5. `mng-pg`를 격리 환경에서 시점 복원한다 | `pg_is_in_recovery()`가 false이고 timeline이 원본보다 크며 `recovery stopping` 로그가 있다 | `target_before_backup_stop`/`backup_info`/`target_not_reached`/`target_evidence_unreadable`/`clone_exited`로 FAIL하며 재시도·승격하지 않고 scratch를 보존한다 |
| 6 | 5a. Selected-backup immediate consistency rehearsal을 수행한다 | 문서에 기록 없음 | 실패 시 Stop Conditions에 따라 중단하고 @buenhyden에게 escalation |
| 7 | 6. Restic에서 파일을 복원한다 | hash/mode/UID와 원래 application recovery point를 확인한다 | `latest`를 자동 선택하지 않으며 복사는 별도 승인을 받고 불명확하면 중단한다 |
| 8 | 7. 오래된 snapshot을 삭제한다(되돌릴 수 없음, 승인 필요) | 세트당 daily 30, weekly 13, monthly 12 snapshot이 유지된다 | 승인 없이 진행하지 않고 중단하여 @buenhyden에게 escalation |
| 9 | 8. 로컬 Restic repository를 Cloudflare R2로 offsite copy한다 | 원격 RPO는 하루이며 state set 크기는 `BACKUP_STATE_MAX_GIB`에 포함된다 | 실패 시 Stop Conditions에 따라 중단하고 @buenhyden에게 escalation |
| 10 | 8.1 Owner가 R2 bucket, lock rule, API token을 1회 설정한다(새 credential과 첫 업로드 승인 필요) | 문서에 기록 없음 | 승인 없이 진행하지 않고 중단하여 @buenhyden에게 escalation |
| 11 | 8.2 매일의 offsite 동작을 확인한다 | 로컬 Restic backup/check 성공 뒤 `restic-offsite copy`가 실행되고 `.env` 키가 비어 있으면 `offsite copy not configured`로 skip된다 | 로컬 Restic backup/check 실패 시 `offsite copy skipped`이며 unit exit 1과 성공 timestamp 부재를 유지한다 |
| 12 | 8.3 R2에서 host/state snapshot을 scratch로 복원한다 | wrapper의 `restore` action이 set별 결과를 내고 R2에 아무것도 쓰지 않는다 | `latest`와 기본 `/tmp`를 쓰지 않고 uid 0 실행은 거부된다 |
| 13 | 8.4 offsite 검증 항목을 확인한다 | `R2 latest snapshots:` 줄, `restic-offsite snapshots`의 두 set, lock rule 네 개를 확인한다 | 복원 리허설(8.3)을 기록하기 전에는 오프사이트 복구를 검증했다고 말하지 않는다 |
| 14 | 8.5 원격 forget-prune을 owner가 실행한다(원격 삭제 승인 필요) | 문서에 기록 없음 | 승인 없이 진행하지 않고 중단하여 @buenhyden에게 escalation |
| 15 | 8.6 R2 비용과 무료 한도를 검토한다 | 문서에 기록 없음 | 실패 시 Stop Conditions에 따라 중단하고 @buenhyden에게 escalation |

#### 1. Prepare `.env`, directories and keys (once, before the change is checked out on the host)

먼저 `.env`를 sync한다. `BACKUP_STATE_REPO_DIR`를 설정하기 전에는
`mng-pg`를 재생성하면 repository 경로가 없어 실패한다.

```bash
bash scripts/operations/gen-secrets.sh --sync-metadata
bash scripts/operations/gen-secrets.sh
state=/home/hyunyoun/backups                 # the BACKUP_STATE_REPO_DIR value (SSD)
host=/home/hyunyoun/storage/backups          # the BACKUP_HOST_REPO_DIR value (data disk)
sudo install -d -o 70 -g 70 -m 0750 "$state/pgbackrest"
sudo install -d -o 70 -g 70 -m 0750 "$state/dev-pgbackrest"
install -d -m 0700 "$state/restic" "$state/restic-library" "$state/staging" "$host/restic"
install -d -m 0750 /home/hyunyoun/storage/wiki-library   # Wiki library source
install -d -m 0755 "$state/metrics"          # before node-exporter is (re)created
```

Expected: `.env`에 `BACKUP_STATE_REPO_DIR`, `BACKUP_HOST_REPO_DIR`,
`BACKUP_STATE_MAX_GIB`, `POSTGRES_ARCHIVE_TIMEOUT`가 기존 값은 그대로 둔 채
추가된다. 디렉터리는 나열된 owner로 존재하고 BKP-001/BKP-002 파일도
존재한다. 첫 backup 전에 두 key 값을 offline custody로 복사한다. 경로에
이미 자신이 만들지 않은 데이터가 있으면 중단한다.

#### 2. Switch `mng-pg` to the pgBackRest image (approval: interrupts shared management-DB access)

전제 조건: owner가 공유 DB interruption, image 호환성, cipher custody와 복구 지점을 승인한다. consumer 자동 재시작을 기대하지 않는다. 최소 20 GiB preflight만으로 dump/scratch 용량을 충족한다고 가정하지 않는다. Logical dump는 기존 파일을 덮어쓰지 않는 새 소유 파일에 만든다. 아래는 승인된 운영 예시이며 W4에서 실행하지 않았다.

```bash
umask 077
dump_file="$(mktemp -p "${DUMP_ROOT:?approved private data-disk directory}" pre-pgbackrest.XXXXXXXX.sql)" || exit 1
test "$(stat -c '%a:%u' "$dump_file")" = "600:$(id -u)" || exit 1
if ! docker exec mng-pg sh -c 'pg_dumpall -U "$POSTGRES_USER"' > "$dump_file"; then
  echo 'dump failed; preserve owned incomplete artifact and stop' >&2
  exit 1
fi
test -s "$dump_file" && test "$(stat -c '%a:%u' "$dump_file")" = "600:$(id -u)" || exit 1
```

실패·빈 결과는 복구 지점이 아니다. SQL 내용은 출력하지 않고 성공 종료·hash·도구/server version만 보호된 evidence에 기록한다.

```bash
docker compose build mng-pg
docker compose up -d --no-deps mng-pg
docker exec -u postgres mng-pg pgbackrest --stanza=mng stanza-create
docker exec -u postgres mng-pg pgbackrest --stanza=mng check
```

기대 결과: `mng-pg`가 healthy이고, `stanza-create`와 `check`가 `completed
successfully`로 끝나며, `SHOW archive_mode`가 `on`을 반환한다.
`stanza-create`가 성공하기 전처럼 일반적인 archive 실패에서는 WAL이
`pg_wal`에 남는다. 그러나
`archive-push-queue-max`를 넘으면 pgBackRest는 disk 고갈을 피하려고 WAL을
폐기하고 archive 성공을 보고할 수 있다. 이 경우 연속 WAL chain이 끊어져
point-in-time recovery에 공백이 생긴다. Queue 한도는 [pgBackRest 설정](../../../../infra/04-data/mng-db/pg/backup/pgbackrest.conf)이 소유한다.
Drop은 `pg_stat_archiver.failed_count`에 나타나지 않는다. 확인 신호는 pgBackRest가
PostgreSQL log(Loki로 수집)에 남기는 queue 초과 WARN과 `pgbackrest info`의 WAL
범위 공백이다.
WAL drop/queue 초과가 확인되면 해당 chain의 복구 가능성 판정을 중단하고
증거를 보존해 @buenhyden에게 escalation한다. Archive 성공만으로 연속성을
주장하지 않으며 원인 수정 후 새로운 유효 backup과 그 이후의 연속 WAL을
검증하기 전까지 새 PITR 기준점으로 인정하지 않는다.
Rollback은 원래 PG major/extension와 data format 호환성을 확인한 image/config에 한해 별도 승인한다. Git revert가 data downgrade를 수행하지 않는다. repository를 사용할 수 없고 WAL 공간 위험이 있으면 RUN-0035로 전달하며 `archive_mode=off` 변경은 archive 중단과 RPO 손실을 승인받은 경우에만 한다.

#### 3. Initialize Restic and install the timer (once)

```bash
docker compose --profile backup run --rm --no-deps restic init
sudo install -m 0644 infra/09-platform-ops/restic/systemd/hyhome-backup.service /etc/systemd/system/
sudo install -m 0644 infra/09-platform-ops/restic/systemd/hyhome-backup.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now hyhome-backup.timer
```

`init`은 이미 있는 repository는 건너뛰고 절대 re-key하지 않는다.

#### 4. Run or verify a backup

```bash
sudo systemctl start hyhome-backup.service
journalctl -u hyhome-backup.service -n 80 --no-pager
docker exec -u postgres mng-pg pgbackrest --stanza=mng info
docker compose --profile backup run --rm --no-deps restic snapshots
```

Expected: exit 0, 새 pgBackRest backup, 새 Restic snapshot 세 개(state, host, library), `restic
check` "no errors were found", 빈 `staging/`. exit 75는 다른 run이 lock을
쥐고 있다는 뜻이고, exit 64는 디렉터리 누락, 20 GiB 미만의 여유 공간, 또는
repository가 source와 같은 filesystem 위에 있거나 그 내부에 있다는 뜻이다.
"over the 8 GiB budget; Restic backup skipped"를 로그에 남기는 run은 exit 1로
끝난다. 이때 pgBackRest는 완료되고 Restic은 건드리지 않는다. 기록된 크기를 검토하고
승인된 `forget-prune`(step 7) 또는 더 큰 budget을 요청한다. "Wiki library ... backup skipped"는
자료 폴더의 문제이고 나머지 backup과 R2 복사는 끝난 것이다. 폴더가 없었다면 파일을 복원한 뒤 표시 파일
`.hyhome-folder-was-missing`을 지우고, 크기가 문제라면 자료를 줄이거나 owner에게 예산을 요청한다. unit은 4시간 후
정지하는데 그래도 staging은 비워진다. 실행 중인 Restic 프로세스가 없을 때
stale Restic lock을 해제한다. `cmd unlock`은 거부되므로 `docker compose --profile backup run --rm --no-deps --entrypoint restic -e RESTIC_REPOSITORY=/repo/state restic unlock`으로 실행한다(host set은 `/repo/host`, library set은 `/repo/library`).

`mng-valkey` RDB 내보내기는 컨테이너 안에서 300초 제한으로 실행한다. 제한을
넘기거나 실패하면 "mng-valkey RDB export failed or timed out; export dropped"를
남기고 불완전한 파일을 지운 뒤 나머지 단계와 Restic을 계속 진행하며, run은
exit 1로 끝난다.

`dev-valkey`도 같은 방식으로 `devadmin` ACL 사용자가 300초 제한 안에서 RDB를
내보낸다. DEV가 꺼져 있으면 건너뛰고, 실패하면 "dev-valkey RDB export failed or
timed out; export dropped"를 남긴 뒤 run을 exit 1로 끝낸다. RDB는 내보낸 시점의
일관된 snapshot이므로 그 뒤에 들어온 queue 항목은 잃는다.

Valkey 복구는 별도 project의 새 container에서 먼저 시험한다. Restic에서 꺼낸
RDB를 빈 data 디렉터리에 `dump.rdb`로 두고 `--save ''`, `--appendonly no`로
기동한 뒤 key 수와 stream 길이를 확인한다. 소비자 group의 미확인(pending)
항목은 RDB에 남으므로, 새 소비자가 `XAUTOCLAIM`으로 넘겨받아 다시 처리한다.
따라서 복구된 queue는 최소 한 번(at-least-once) 재처리되며 소비자는 멱등이어야
한다. 2026-10-08 합성 데이터로 시험했을 때 key, stream 2건, pending 1건이 그대로
돌아왔고 `XAUTOCLAIM`이 pending 항목을 넘겨받았다. HOME 복구는 별도 승인이다.

Open WebUI는 2026-11-10 독립 LAB으로 옮겨 HOME backup 대상이 아니다. 이전 snapshot에서 복구할 때는
세 부분을 함께 복구해야 한다. `webui.db`는 SQLite online backup
export로, `uploads/`와 `.webui_secret_key`는 state 허용 목록으로 백업했다. 이 key가
없으면 기존 session과 key로 암호화된 값을 쓸 수 없다. 이전에는 key가 container
layer에 생성돼 재생성마다 바뀌었다. 이제 `WEBUI_SECRET_KEY_FILE`이 data volume을
가리킨다. 퇴역한 Spec 적용 때 실행 중이던 key를 먼저 volume에 복사했으므로 key는
바뀌지 않았고 재로그인도 필요 없었다. 그 뒤로도 재생성 때 유지된다.

OpenBao는 Raft snapshot으로 백업합니다. 최초 snapshot-only periodic token 발급은
[RUN-0105 Maintenance Window Plan의 W1·W2](../04.security-and-secrets/0105-openbao-maintenance-window.md#maintenance-window-plan)가
소유합니다. 독립 검토된 helper가 실제 root identity, 고정 gateway CA·cluster,
정확한 정책과 ordinary-secret denial·renewal을 확인하며, 기존 token을 덮지 않고
`secrets/backup/openbao/snapshot_token.txt`에 0600 single-link로 전달합니다.
정책은 snapshot read와 자기 lookup·renew·revoke만 허용하고 default policy를 붙이지
않습니다. root와 발급 응답은 보호된 custody 밖으로 출력하지 않습니다.

이전 inline 발급 블록은 정책을 무조건 덮고 실패 뒤 발급 identity를 남기며 대상 파일을
강제로 교체할 수 있어 제거했습니다. 파일 삭제는 서버 credential 폐기가 아닙니다.
현재 token·issuance lock이 있거나 결과가 불확실하면 보존하고 실제 identity부터
확인합니다. 재발급과 원래 token 폐기는 같은 작업으로 취급하지 않습니다.

매 run은 token을 stdin으로 넘겨 갱신한 뒤 snapshot을 staging에 받는다. token
파일이 없으면 "OpenBao snapshot token absent: snapshot failed (recovery gap)"을
남기고 이 백업 단위를 실패 처리한다(`status=1`). 시작할 때 이전 staging
snapshot을 제거하므로 오래된 파일을 이번 성공으로 사용할 수 없다. sealed,
잘못된 token, 300초 초과나 빈 snapshot도 실패 처리하며 불완전한 snapshot을
제거한다. 다른 백업 단계는 계속될 수 있지만 최종 실행은 exit 1이며 전체
복구 지점으로 수용하지 않는다. run이 30일 넘게 멈추면 token이 만료되므로 다시 만든다.

snapshot은 barrier 암호화된 상태라 원래 unseal key 없이는 열 수 없다. 따라서
unseal key가 필요하다. 1인 관리자 결정으로 share는 host와 host 백업에 함께 있다. 복구는 새로 초기화한 OpenBao에서
`bao operator raft snapshot restore -force`로 하고, 복구 직후 sealed가 되면 원래
unseal key로 연다. 2026-10-08 격리 시험에서 이 순서로 합성 secret과 원래 root
token이 돌아왔다. HOME 복구는 별도 승인이다.

SeaweedFS가 실행 중이면 run은 vacuum도 일시 정지하고 filer metadata를
export한다. `weed shell`이 오류 텍스트를 내거나, export가 비었거나, master와 filer 중 하나만
실행 중이면 run은 exit 1로 끝난다(RUN-0024).

exit 0으로 끝난 run만 `$state/metrics/hyhome_backup.prom`에
`hyhome_backup_last_success_timestamp_seconds`를 쓴다. node-exporter는 이
디렉터리를 read-only로 mount하고, Compose는 디렉터리를 만들지 않으므로 없으면
node-exporter가 시작되지 않는다. 이때는 step 1의 `install -d`를 host user로
실행한다. timestamp를 쓰지 못한 run은 "backup succeeded but its success
timestamp was not written"을 남기고 exit 1로 끝난다.

| Alert | 조건 | 대응 |
| --- | --- | --- |
| `HyhomeBackupStale` | 마지막 성공 후 26시간 경과, 또는 metric이 26시간 동안 없음 | `systemctl list-timers hyhome-backup.timer`와 서비스 결과를 보고, journal의 상태 줄로 멈춘 단계를 찾는다. 원인을 고친 뒤 이 step으로 한 번 실행한다. |
| `HostSystemDiskLow` | `/` 여유 공간 25 GiB 미만이 15분 지속 | 20 GiB 아래에서는 다음 run이 exit 64로 멈춘다. `/`(SSD)를 쓰는 `BACKUP_STATE_REPO_DIR`와 Prometheus·Tempo 데이터의 크기를 먼저 확인하고, 승인을 받아 정리한다. Docker 이미지와 빌드 캐시는 HDD에 있어(POL-0102) 지워도 `/` 여유는 늘지 않는다. |

#### 5. Point-in-time restore of `mng-pg` into isolation

이 절차의 action readiness는 **BLOCKED**다. 2026-10-30 독립 stateful recovery 검토는 REQUEST_CHANGES 후 수정 범위 재검토에서 APPROVE_WITH_NOTES였다. 실행은 **NOT_RUN**이며 @buenhyden의 별도 실행 승인 전에는 실행하지 않는다. 실행 전에 정확한 source backup label, recovery timestamp(명시적 UTC offset 포함), 연속 WAL 범위, 원래 PostgreSQL major/extension/pgBackRest와의 image 호환성, 빈 target과 충분한 data-disk capacity를 owner가 확인한다. script는 실행 중인 `mng-pg`의 image ID를 쓰며 원래 backup image와 같다고 추정하지 않으므로 호환성은 owner가 검토한다.

소유자 실행 command는 5a와 같은 `scripts/operations/mng-pg-immediate-restore-rehearsal.py`에 `--target-time`을 더한 형태다. 이 옵션이 없으면 5a(`--type=immediate`)이고, 있으면 아래 time-target 모드이며 출력 필드와 container 이름(`hyhome-pitr-*`)·label(`hy.rehearsal=mng-pg-pitr-5`)이 5a와 겹치지 않아 cleanup이 5a artifact를 건드리지 않는다.

```bash
SCRATCH_ROOT=<승인된 data-disk scratch 경로>   # /tmp 아님, 비어 있고 소유자 소유, mode 0700
install -d -m 0700 "$SCRATCH_ROOT/mng-pg-pitr-20261030"
python3 scripts/operations/mng-pg-immediate-restore-rehearsal.py \
  --label 20261024-184214F_20261029-221825D \
  --scratch-root "$SCRATCH_ROOT/mng-pg-pitr-20261030" \
  --heartbeat app_db.debezium_heartbeat.heartbeat \
  --dbt app_db.analytics.hyhome_dbt_connectivity \
  --count-table mlflow.public.experiments \
  --count-table mlflow.public.runs \
  --count-table mlflow.public.metrics \
  --count-table mlflow.public.params \
  --count-table mlflow.public.tags \
  --target-time '2026-10-29 22:20:00+00'
```

`--target-time`은 명시적 UTC offset(`+00`, `+00:00`, `+09:00` 등)이 붙은 ISO 시각만 받는다. offset이 없는 시각, `latest`, `now` 같은 별칭은 실행 전에 거부한다(exit 2). 위 label의 backup 종료는 2026-10-29 22:18:29 UTC이고 archive는 그 뒤 WAL까지 이어지므로 `2026-10-29 22:20:00+00`을 권장 target으로 삼는다. 다른 시각이면 backup 종료 이후이면서 archive 범위 안인지 먼저 확인한다.

script가 하는 일은 다음 순서와 같다(검증·scratch·lock·probe·cleanup은 5a와 동일하다).

1. 입력을 거부 기준(label, `/tmp` 등 금지 경로, 비어 있지 않거나 소유자 소유가 아닌 target, Docker context)으로 검사하고, backup scheduler host lock을 잡은 뒤 `pgbackrest verify --set=<label>`가 exit 0인 경우에만 계속한다. 원본 `mng-pg`에서는 읽기 전용 catalog 조회로 system ID, DB 목록, timeline만 읽는다.
2. 같은 image·secret-aware entrypoint·read-only repository와 cipher secret을 쓰고 scratch data를 read-only로 연결한 `--network none` container에서 `pgbackrest info --stanza=mng --set=<label> --output=json`으로 선택한 set의 backup 종료 시각을 읽는다. target이 종료 시각보다 **엄격히 뒤**가 아니면 복원하지 않고 `target_before_backup_stop`으로 FAIL한다. info를 읽거나 해석하지 못하면 `backup_info`로 FAIL한다.
3. 별도 `--network none` restore container가 `gosu postgres pgbackrest`로 `--stanza=mng`, `--set=<label>`, `--type=time`, `--target=<UTC로 정규화한 시각>`, `--target-action=promote`, `--archive-mode=off`를 사용해 새 scratch PGDATA에 복원한다. 실패하면 재시도·승격하지 않는다.
4. clone도 `--network none`(host port 없음)이며 `postgres -c archive_mode=off`로 archive 재유입을 막는다. recovery 메시지를 남기기 위해 이 모드에서만 `logging_collector=on`, `log_directory=log`, `log_filename=postgresql.log`를 추가해 scratch PGDATA의 `log/`에 서버 로그를 쓴다(image 기본 설정은 stderr 전용이다).
5. clone이 promote되면 host lock을 풀고 target 도달을 확인한다. `pg_is_in_recovery()`가 false이고, 현재 WAL 파일명에서 읽은 timeline이 원본 timeline보다 크며(`pg_control_checkpoint()`의 end-of-recovery checkpoint는 promote 직후에 늦게 기록될 수 있어 쓰지 않는다), 서버 로그에 `recovery stopping` 줄이 있고 `recovery ended before configured recovery target was reached`가 없어야 한다. 하나라도 아니면 `target_not_reached`로 FAIL한다. timeline 조회나 로그 읽기가 실패하거나 `log/`에 파일이 없으면 증거를 읽지 못한 것이므로 `target_evidence_unreadable`로 FAIL한다. 로그 줄은 출력하지 않고 true/false만 낸다. target에 도달하지 못해 clone이 종료되면 `clone_exited`로 FAIL하며, 근거는 보존된 scratch의 `log/`다.
6. 이후 identity, DB 목록, 필수 객체, count 안정성, SCRAM probe는 5a와 같고, `selected new timeline`만으로 시점 정합성을 인정하지 않는다. dump·row·credential은 출력하지 않는다.
7. 성공과 실패 모두 정확히 소유한 container(info, restore, clone)만 이름과 ID를 대조해 멈추고 제거한다. scratch PGDATA와 `log/`는 mode 0700으로 보존하고 증거 수집 시점부터 7일 안에 @buenhyden가 검토한다. 삭제는 별도 identity·owner 승인이다. source·backup은 보존하며 live cutover는 별도 승인된 절차다.

기대 출력은 5a의 고정 필드 뒤에 다음 필드가 붙는다. 행, 비밀값, 원문 log는 없다.

```text
recovery_type=time
target_time=2026-10-29 22:20:00+00
target_after_backup_stop=true
target_reached=true
promoted=true
```

`result=FAIL`이면 `reason`이 `target_before_backup_stop`, `backup_info`, `target_not_reached`, `target_evidence_unreadable`, `clone_exited` 또는 5a의 reason 중 하나이며 이후 필드는 `NOT_RUN`(또는 해당 boolean `false`)이다. 이 모드의 실행 결과는 승인과 독립 검토 전까지 증거로 쓰지 않는다.

MLflow tracking 표 4개를 더한 것은 퇴역한 Spec의 MLflow 격리 복원 중 DB 부분이다. 동일 snapshot에서 두 번 같았던 각 count 값은 출력하지 않고 scratch root의 `count-observations.json`(0600)에만 남는다. 이 값은 2026-10-30 원본 읽기 전용 count(experiments 2, runs 2, metrics 1, params 1, tags 8)와 비교해 기록한다. 서로 다른 시점의 비교가 성립하는 것은 MLflow에 2026-09-25 이후 쓰기가 없었기 때문이다(count 불변). 쓰기가 생겼다면 같다고 가정하지 않는다. artifact 부분은 [RUN-0088](../13.analytics-and-data-quality/0088-mlflow.md)의 격리 복원 증거 절차다.

2026-10-30 읽기 전용 `pg_stat_archiver` 확인에서 `last_archived_wal`은 `0000000100000027000000B1`(2026-10-30 08:34:35 UTC)로 권장 target보다 한참 뒤이므로 archive는 target 너머까지 이어진다. 그 사이 WAL의 연속성은 실행 자체가 증명하며, 끊겨 있으면 recovery가 일찍 끝나 `clone_exited`로 FAIL한다. `db_list_match`는 선택한 set 당시가 아니라 원본의 **현재** DB 목록과 비교하므로 5a와 같은 한계가 있다.

#### 5a. Selected-backup immediate consistency rehearsal

이 즉시 일관성 rehearsal 분기(퇴역한 Spec Task가 제안, 삭제됨)는 step 5의 time-target PITR(`--target-time`)와 별개다. 실행은 별도 소유자 승인 전 **BLOCKED**이고, 백업 종료 뒤의 WAL 시점·5분 RPO·관리 앱 복구를 증명하지 않는다. 승인된 현재 backup set에 대해 `pgbackrest verify --set=<label>`가 exit 0인 후에만 같은 set을 `--type=immediate --target-action=promote --archive-mode=off`로 새 격리 target에 복원한다. 원본 repository와 BKP-001 secret은 기존 bind를 read-only로 소비한다. backup scheduler의 host lock, 정확한 scratch identity, image/PG major/pgBackRest 호환성, Docker context, 자원·시간 상한, 실패 보존을 먼저 검토한다.

Clone은 `--network none`, host port 없음, 원본 PGDATA와 분리된 scratch만 사용하고 archive를 끈다. 선택 set의 DB 목록과 원본 cluster system ID는 clone과 정확히 같아야 하며 `app_db`, `mlflow`, 추적된 heartbeat·dbt 객체는 존재해야 한다. 복구된 local socket 관리 연결은 `docker exec --user 70`과 복원된 관리자 role을 사용하고 실패하면 중단한다. Clone 안에 직접 grant와 membership이 `CONNECT,TEMP`뿐인 일회성 LOGIN을 만들고, `app_db`·`public` schema·시험 객체의 유효 `PUBLIC` 권한이 영속 객체 변경을 허용하면 중단한다. `mng-pg`의 `pg_hba.conf`는 loopback을 trust로 두므로, 복원된 clone의 scratch `pg_hba.conf` 맨 앞에만 probe 전용 SCRAM 규칙 `host app_db <일회성 role> 127.0.0.1/32 scram-sha-256` 한 줄을 UID 70으로 추가하고 reload한 뒤 `pg_hba_file_rules`에서 1번 규칙·오류 없음을 확인한다(원본 `mng-pg`는 건드리지 않으며 scratch는 검토용으로 보존하므로 되돌리지 않고 `clone_hba_probe_rule=added`로 기록한다). 틀린 비밀번호가 거부되고 맞는 비밀번호가 내부 loopback `127.0.0.1:5432` TCP로 실제 인증되어야 한다. 이 role은 `app_db`의 임시 테이블 생성·합성 행 insert·count 1·rollback을 확인한 뒤 임시 객체와 LOGIN 모두 부재를 확인한다. 비밀번호 평문은 프로세스 밖에 보존하지 않는다. 실제 행·비밀값·원문 로그는 증거에 남기지 않는다. 지정된 관리 테이블 count는 동일 snapshot에서 두 번 동일한 비음수 값을 반환해야 하며 원본의 다른 시점 count와 같다고 가정하지 않는다. Extension과 sequence inventory는 관측값으로 기록하고 backup 시점 비교 자료가 없으면 같음을 주장하지 않는다. Clone이 일관성 상태에 도달하면 host lock을 해제하고, 성공과 실패 모두 정확히 소유한 임시 container 이름과 생성 ID를 대조해 멈추고 제거한다. 실패 경로에서는 아직 보유한 lock도 해제한다. scratch PGDATA는 mode 0700으로 보존하고 증거 수집 시점부터 7일 안에 @buenhyden이 검토한다. 기한을 넘기면 owner에게 상향 보고하며 삭제는 별도 identity·owner 승인이 필요하다. HOME cutover·서비스 중단·time-target PITR는 이 분기의 범위 밖이다.

소유자 실행 script는 `scripts/operations/mng-pg-immediate-restore-rehearsal.py`다. 2026-10-30 독립 stateful recovery 재검토는 APPROVE_WITH_NOTES였고 실행은 **NOT_RUN**이다. 별도 실행 승인 전에는 실행하지 않는다. script는 Docker 외 도구를 쓰지 않고 `.env`와 `secrets/`를 읽지 않는다. `mng-pg` container의 `docker inspect`에서 image ID, repository bind, cipher secret bind, 관리자 role 이름을 읽는다.

```bash
SCRATCH_ROOT=<승인된 data-disk scratch 경로>   # /tmp 아님, 비어 있고 소유자 소유, mode 0700
install -d -m 0700 "$SCRATCH_ROOT/mng-pg-5a-20261030"
python3 scripts/operations/mng-pg-immediate-restore-rehearsal.py \
  --label 20261024-184214F_20261029-221825D \
  --scratch-root "$SCRATCH_ROOT/mng-pg-5a-20261030" \
  --heartbeat app_db.debezium_heartbeat.heartbeat \
  --dbt app_db.analytics.hyhome_dbt_connectivity \
  --count-table mlflow.public.experiments
```

`--heartbeat`와 `--dbt`는 `DB.SCHEMA` 또는 `DB.SCHEMA.RELATION`, `--count-table`은 반복 가능한 `DB.SCHEMA.TABLE`이다. 위 값은 2026-10-30 `mng-pg`에서 읽기 전용 catalog 조회로 확인한 실제 객체다(`app_db`의 `debezium_heartbeat.heartbeat` table과 `analytics.hyhome_dbt_connectivity` view, `mlflow`의 `public.experiments`). 실행 전에 다시 바뀌었는지 확인한다. 없는 객체는 FAIL이다. script는 `latest`, 형식이 다른 label, `/tmp`·`/var/tmp`·`/dev/shm`, 비어 있지 않거나 소유자 소유가 아닌 target, symlink 경로를 실행 전에 거부한다(exit 2). backup scheduler lock(`$BACKUP_STATE_REPO_DIR/.hyhome-backup.lock`)이 사용 중이면 exit 75다.

기대 출력은 아래 고정 필드뿐이다. 행, 비밀값, 원문 log는 없다. 안정된 count 값은 scratch root의 `count-observations.json`(0600)에만 있다. `extension_count`와 `sequence_count`는 관측값이며 이름 목록은 scratch root의 `inventory-observations.json`(0600)에만 있고 원본과 같다고 주장하지 않는다. `elapsed_seconds`는 실행마다 다르다.

```text
result=PASS
reason=none
verify_rc=0
restore_rc=0
elapsed_seconds=<number>
system_id_match=true
db_list_match=true
app_db_present=true
mlflow_present=true
heartbeat_present=true
dbt_present=true
count_stable=true
extension_count=<number>
sequence_count=<number>
probe_result=PASS
clone_hba_probe_rule=added
scratch_mode_0700=true
cleanup_status=removed
```

`result=FAIL`이면 `reason`이 멈춘 단계(`verify`, `restore`, `identity_mismatch`, `required_object_missing`, `count_unstable`, `probe_privileges`, `probe_auth_not_enforced`, `probe_session`, `probe_cleanup` 등)를 말하고 이후 필드는 `NOT_RUN`이다. `cleanup_status`가 `removed`나 `none_created`가 아니면 이름과 ID가 맞지 않은 container를 건드리지 않았다는 뜻이므로 소유자가 직접 확인한다. 통과해도 scratch PGDATA(UID 70 소유, mode 0700)는 남고 증거 수집 시점부터 7일 안에 @buenhyden가 검토한다. 삭제는 별도 identity·owner 승인이다.

#### 6. Restore files from Restic

승인 전 정확한 Restic snapshot ID, host/tag/time/source revision, 암호 키 custody, include 경로와 대상 owner를 선택한다. `latest`를 자동 선택하지 않는다. state와 host는 같은 성공 실행에 속하는 snapshot pair인지 확인한다. 일반 restore container는 data-disk의 새 소유 scratch, local repository read-only, `--network none`을 사용한다. hardened backup job은 ownership 재적용 권한이 없으므로 restore 도구와 UID/mode 복원 계약을 별도로 검토한다.

Restic의 `restore <reviewed-snapshot-id> --target <owned-scratch>`로 승인된 include만 추출한다. state export는 `/src/state/exports`, host repository의 `.env`·secret과 LLM Wiki의 철회 기록(`wiki-revocations`)은 `/src/host` 아래다. LLM Wiki 자료 폴더의 파일은 library repository(`cmd library snapshots`, tag `hyhome-library`)의 `/src/library` 아래이며 R2에는 없다. 파일 하나는 `docker compose --profile backup run --rm --no-deps restic cmd library dump <snapshot-id> /src/library/<file> > <owned-scratch>/<file>`로 꺼낸다. 철회 기록은 DB와 같은 날의 것이 아니라 남아 있는 가장 새 것을 쓰고, 서버의 원본이 살아 있으면 백업본으로 덮지 않는다. hash·mode·UID와 원래 application recovery point를 확인하고 검토된 파일만 별도 승인으로 복사한다. scratch도 secret artifact이며0600 파일과 제한된 디렉터리 권한을 유지한다.

SeaweedFS는 같은 state snapshot의 `/src/state/volumes/data/seaweedfs`와 `/src/state/exports/seaweedfs-filer.meta`를 함께 복원한다. `loki-bucket`·`tempo-bucket`과 filer 변경 이력(`_meta`) collection의 volume file은 snapshot에 없으므로 손실된 object 이력은 이 복원에서 돌아오지 않는다. Loki와 Tempo가 새 telemetry를 수집하는지 별도로 확인한다. [RUN-0024](../05.databases-and-storage/0024-seaweedfs.md)의 빈 filer store, volume/master tree, `fs.meta.load` 계약을 따른다. restore 실패·identity 충돌·include 부재는 중단하며 자동 cleanup하지 않는다.

#### 7. Delete old snapshots (approval: irreversible)

```bash
docker compose --profile backup run --rm --no-deps \
  -e HYHOME_PRUNE_CONFIRM=delete-old-snapshots restic forget-prune
```

세트당 daily 30개, weekly 13개, monthly 12개의 snapshot을 유지한다. 볼륨이 늘면서
백업 경로 목록이 바뀌므로 host와 tag로만 묶는다(`--group-by host,tags`). 경로까지 묶으면
세트가 경로 목록마다 작은 묶음으로 나뉘고, restic은 묶음마다 하루·주·월의 최신과 가장
오래된 snapshot을 따로 남기므로 2026-11-19에는 아무것도 지우지 못했다. 지우기 전에
set마다 `docker compose --profile backup run --rm --no-deps --entrypoint restic -e RESTIC_REPOSITORY=/repo/state restic forget --dry-run --group-by host,tags --tag hyhome-state --keep-daily 30 --keep-weekly 13 --keep-monthly 12`로
지울 목록을 확인한다(host set은 `/repo/host`, `hyhome-host`, library set은 `/repo/library`, `hyhome-library`).
pgBackRest는 자체 backup을 `repo1-retention-full=2`로 만료시킨다.

#### 8. Offsite copy (R2)

`restic-offsite`는 로컬 Restic repository 두 개의 snapshot을 Cloudflare R2의
Restic repository 하나로 복사한다. state set에 `pgbackrest/`가
들어 있으므로 PostgreSQL도 이 경로로 오프사이트에 가며 원격 RPO는 하루다. `mng` stanza의 WAL segment는
빠지므로 이 사본에서는 마지막 성공한 backup이 끝난 시점으로만 복구한다. 그 사이의 시점은 SSD의 원래 저장소에서만
고르며, full backup 두 개를 보존하므로 약 1~2주 전까지다. `mng` backup이 실패한 날의 state set은 WAL segment도
담는다. 그 snapshot은 수백 MB에서 1 GB를 더하므로 R2 복사가 상한에 걸려 이후 snapshot까지 모두 거부될 수 있다.
pgBackRest의 S3 repository는 따로 두지 않는다. state set은
`forget-prune` 전까지 본 pgBackRest backup 파일을 모두 담고 이 크기는
`BACKUP_STATE_MAX_GIB`에 포함되므로, 로그의 크기를 지켜본다.

#### 8.1 Owner 1회 설정 (approval: 새 credential과 첫 업로드)

Cloudflare dashboard에서:

1. **R2 → Create bucket**: 이름은 예를 들어 `hyhome-restic`, location은
   automatic, storage class는 Standard로 한다(Infrequent Access는 최소 보관
   기간과 읽기에 요금을 매긴다).
2. **Bucket → Settings → Bucket lock rules → Add rule**: 보관 기간 30일의
   규칙을 prefix `data/`, `snapshots/`, `keys/`, `config`에 하나씩 만든다.
   `locks/`에는 걸지 않는다. Restic이 자기 lock 파일을 지워야 한다. `index/`에도
   걸지 않는다. 8.5의 `prune`은 옛 index 파일을 지우고 새로 쓰는데, 지우지 못한
   index가 이미 지운 pack을 가리키면 이후 copy가 그 데이터를 올리지 않고 건너뛸 수
   있다. index를 잃어도 `restic repair index`가 pack에서 다시 만든다.
3. **R2 → Manage API tokens → Create Account API token**: 사람 계정에 묶인 User
   API token은 그 사용자가 계정에서 빠지면 멈추므로, 계정에 묶인 Account API
   token을 쓴다. 권한은 **Object Read & Write**, 적용 대상은 그 bucket 하나,
   Admin 권한은 주지 않는다. 이 token은
   bucket을 관리하거나 지우지 못하고, bucket lock은 잠긴 object의 삭제를
   거부한다. Access Key ID와 Secret Access Key(한 번만 표시된다), S3 endpoint
   `https://<account-id>.r2.cloudflarestorage.com`의 account ID를 적어 둔다.

host의 repository root에서, 값을 출력하지 않고:

```bash
umask 077
bash scripts/operations/gen-secrets.sh --sync-metadata   # .env에 BACKUP_OFFSITE_R2_* 키 추가
bash scripts/operations/gen-secrets.sh                   # BKP-003 restic_offsite_password.txt 생성
IFS= read -rs r2 && printf '%s' "$r2" > secrets/backup/restic/r2_access_key_id.txt; unset r2       # BKP-004
IFS= read -rs r2 && printf '%s' "$r2" > secrets/backup/restic/r2_secret_access_key.txt; unset r2   # BKP-005
```

`.env`에 `BACKUP_OFFSITE_R2_ACCOUNT_ID`(16진수 32자)와
`BACKUP_OFFSITE_R2_BUCKET`을 넣는다. BKP-003, BKP-004, BKP-005, account ID,
bucket 이름을 BKP-002와 함께 [RUN-0105](../04.security-and-secrets/0105-openbao-maintenance-window.md#1인-관리자-custody-절차) 1인 관리자 custody의 계정 A에
복사한다. 이 중 하나라도 회전하면 계정 A의 사본도 바꾸고 RUN-0105 custody 기록을 새로 남긴다([POL-0085](../../02.policies/04.security-and-secrets/0085-openbao.md#existing-custody-decision-and-missing-closure) 변경 사건). BKP-001은 host `secrets/`에 있어 host 백업으로 함께 복구된다. host를 잃은
뒤의 복구가 OpenBao에 기대면 안 되므로 OpenBao에는 절대 두지 않는다. 그다음
state repository의 chunker 설정으로 원격을 초기화하고 첫 copy를 한다:

```bash
docker compose --profile backup run --rm --no-deps restic-offsite init
docker compose --profile backup run --rm --no-deps restic-offsite copy
docker compose --profile backup run --rm --no-deps restic-offsite check
```

`init`은 이미 초기화된 repository를 건너뛴다. Rollback: `.env`의 두 키를
비우면 매일의 run이 오프사이트 단계를 건너뛴다.

#### 8.2 매일의 동작

`.env` 키 중 하나라도 비어 있으면 orchestrator는 `offsite copy not
configured (BACKUP_OFFSITE_R2_*); skipped`를 남기고 unit 결과는 바뀌지 않는다.
설정되면 로컬 Restic backup과 check가 성공한 뒤(staging을 비우고 SeaweedFS
vacuum을 재개한 다음) `restic-offsite copy`를 실행한다. 매일의
local backup과 offsite copy는 공유 기억을 담지 않는다. copy는 원격에 없는 snapshot만
올리고 측정한 크기를 `R2 repository size:` 줄로 남긴다. orchestrator는 run이 실패해도 확인된 크기를 별도 파일
`hyhome_backup_offsite.prom`에 `hyhome_backup_offsite_repo_bytes`로 쓴다. 일요일에는 원격에
`restic check --read-data-subset 10%`도 실행한다. copy나 check가 실패하면
`offsite copy to R2 failed` 또는 `offsite check of R2 failed`를 남기고 다른 단계의
실패처럼 unit이 exit 1로 끝난다. 로컬 snapshot의 전체 export 포함 여부는 별도 확인한다. 로컬 Restic backup/check가 실패하면 `offsite copy skipped`다. 그러나 앞선 pgBackRest/globals/Valkey/SQLite/SeaweedFS 실패는 `restic_ok`를 내리지 않아 partial snapshot과 원격 copy가 진행될 수 있다. 이는 전체 복구 세트 성공이 아니며 unit exit1과 성공 timestamp 부재를 유지한다. 기존 shell producer에서 원격이
초기화되지 않았거나 닿지 않으면 exit 65다. 일일 unit은 공유 기억을 백업하지 않는다.

R2 repository는 10 GB를 절대 넘지 않는다(owner 2026-10-20). `copy`와 `artifact`는
올리기 전에 지금 저장된 byte(사용하지 않는 pack 포함)에 이번에 올릴 수 있는 최대량의
105%를 더해 보고, 8.5 GB를 넘을 수 있으면 아무것도 올리지 않는다. 그때는
`refused: up to … bytes after this upload, cap 8500000000`과 exit 66을 남기고 unit이
실패한다. 105%가 pack header, index, 추정 오차 몫이다. 상한은 2026-11-25 owner가
9 GB에서 7.5 GB로 낮췄고, 2026-12-24 owner가 8.5 GB로 올렸다. 2026-11-25에 8.5절의 원격 `forget-prune`은 30일 lock에 거부됐고,
공간은 8.5의 `prune`과, 모자라면 owner가 승인한 날짜의 `trim`으로 되찾는다. 30일 bucket lock 때문에 올린
것은 그 안에 지울 수 없으므로 미리 막는다. 거부된 동안에는 새 원격 사본이 없다. 8.5로 lock이
풀린 snapshot이나 쓰이지 않는 pack을 정리해 8.5 GB 아래로 내려야 다시 올라간다. POL-0021에 기록된 새 owner 결정 없이 상한을 올리지 않고 lock을
약화하지 않는다. `cmd`는 읽기 명령(`snapshots`, `stats`, `ls`, `cat`, `find`, `check`, `diff`,
`dump`, `list`, `version`)만 넘긴다. 이 상한은 이 repository의 파일만 센다. 같은 계정의
다른 R2 사용은 8.6에서 따로 확인한다.

#### 8.3 R2에서 복원

host를 잃은 뒤에는 Docker·보존 source revision과 image identity, 계정 A의 BKP-002~005와 account/bucket(BKP-001은 host 백업에서 복구) 외에 root Compose 렌더링에 필요한 non-secret inputs 및 명시적 directory/mount 준비가 필요하다. `.env` 두 키만으로 root Compose bootstrap이 된다고 가정하지 않는다. 복원한 private 설정은 출력하지 않는다.

승인된 새 data-disk scratch에 먼저 원격 snapshot 목록의 metadata만 조사한다. 원격 snapshot ID는 local과 다르므로 host/tag/time과 전체 성공 실행 기록으로 host/state pair를 고정한다. 원격 접근에 필요한 전용 network와 R2 credential을 최소 범위로 제공하고, 기본 bridge·전체 secret 디렉터리 공유를 암묵적으로 사용하지 않는다.

`restic restore <host-id> --tag hyhome-host --target <owned-host-scratch>`와 `restic restore <state-id> --tag hyhome-state --target <owned-state-scratch>`의 정확한 ID를 검토한 후 실행한다. `latest`와 기본 `/tmp`는 사용하지 않는다. host의 `/src/host`에서 설정/custody를 복원하고 state의 `/src/state/pgbackrest`는 별도 승인된 repository 경로에 owner70:70/mode0750로 준비한다. 사본에는 `mng`의 WAL segment가 없으므로 step5의 연속 WAL 조건과 시점 target은 적용되지 않는다. 마지막 backup을 그 시점으로 복원한다:

```bash
pgbackrest --stanza=mng --set=<label> --type=immediate --target-action=promote --archive-mode=off restore
```

고른 label의 `backup/mng/<label>/pg_data/pg_wal/`에 segment 파일이 있어야 한다. 없으면 `--archive-copy` 없이 만든 backup이라 WAL이 빠진
snapshot에서는 복원되지 않는다. snapshot의 `archive/mng/<id>/`에 segment 디렉터리가 있으면(변경 전이거나 backup이 실패한 날)
`--type=immediate` 없이 그 WAL의 끝까지, 또는 step5의 조건으로 고른 시점까지 복원할 수 있다.

WAL segment를 담은 snapshot을 지울 때는 다음을 지킨다.

- R2에 있는 마지막 것: 위 조건을 갖춘 backup이 한 번 성공하고 R2에 올라간 뒤에만 `trim`한다.
- backup이 실패한 날의 것으로 로컬에만 있고 R2 복사를 막는 것: 더 새로운 로컬 snapshot이 위 조건을 갖춘 backup을 담고
  `restic check`가 통과했으면 owner 승인으로 그 snapshot 하나를 로컬에서 지울 수 있다.
 합성 데이터 시험은 `tests/validation/test_mng_pg_backup_without_archive.py`이고, 실제 R2 사본의 복원은 아직 하지 않았다.
같은 날 최신 로컬 snapshot에서 `_meta` 파일을 뺀 SeaweedFS 데이터는 격리 복원에서 네 bucket의 객체가 모두 일치했다.

R2 scratch 복원 리허설은 wrapper의 `restore` action으로만 한다. 이 action은 R2에 lock을 포함해 아무것도 쓰지 않는다. host와 state snapshot ID 한 쌍(8~64자 소문자 hex)과 `/restore`에 연결한 빈 scratch를 요구하고, 각 ID가 `hyhome-host`·`hyhome-state` tag를 가졌는지 먼저 확인하며, uid 0으로는 실행을 거부한다. 결과로 set별 exit code, 초, 파일 수, byte만 출력한다. container는 root로 실행되지만 `DAC_READ_SEARCH` 외의 capability가 없어 소유자가 다른 0700 scratch에 쓸 수 없으므로, scratch 소유자로 실행한다.

```bash
cd ~/data/hy-home.docker
mkdir -p ~/storage/backups/r2-restore-scratch
SCR=$(mktemp -d -p ~/storage/backups/r2-restore-scratch r2-restore-XXXXXX)
docker compose --profile backup run --rm --no-deps \
  --user "$(id -u):$(id -g)" -v "$SCR:/restore" \
  restic-offsite restore <host-id> <state-id>; echo "rc=$?"
```

host snapshot은 `$SCR/host`, state snapshot은 `$SCR/state`에 복원된다. 소유권은 복원하지 않는다. 결과 줄과 소요 시간을 기록한 뒤, 정확히 그 `$SCR`만 별도 승인을 받아 지운다.

로컬 repository를 다시 만드는 경우에도 빈 target과 원격 snapshot scope를 검토한다. `restic init --copy-chunker-params --from-repo` 후 승인된 ID를 `copy`하며, 기존 repository를 덮어쓰거나 전체 tag를 무조건 복사하지 않는다. encrypted snapshot 존재만으로 key custody와 application restore가 검증되지는 않는다. 실패 artifact는 보존하고 cleanup/cutover는 별도 승인한다.

#### 8.4 Verification

- `journalctl -u hyhome-backup.service`에 오늘 날짜의 state 줄과 host 줄이 있는
  `R2 latest snapshots:`가 보이고 unit이 exit 0으로 끝났다.
- `docker compose --profile backup run --rm --no-deps restic-offsite snapshots`가
  두 set을 모두 나열한다. 일요일 run에는 원격의 `no errors were found`가 있다.
- dashboard에 bucket lock rule 네 개(`data/`, `snapshots/`, `keys/`, `config`)와
  token의 단일 bucket 범위가 보인다.
- 오프사이트 복구를 검증했다고 말하기 전에, R2에서 scratch 디렉터리로의 복원
  리허설(8.3)을 소요 시간과 함께 기록한다.
- 원격 snapshot 삭제는 8.5의 확인 절차로만 한다. 매일의 run은 지우지 않는다.

#### 8.5 원격 forget-prune (owner-run, approval: 원격 삭제)

R2에는 로컬의 `forget-prune`이 닿지 않으므로, 이 단계 없이는 올린 것이 계속
쌓인다. 로컬 state 디렉터리는 2026-09-23 429 MiB에서 2026-09-30 1679 MiB로
하루 약 180 MiB 늘었다. 원격도 비슷하게 늘면 1.5~2개월이면 무료 한도
10 GB를 넘는다. 한 달에 한 번, 또는 `HyhomeOffsiteRepoNearFreeTier`가 뜨면
실행한다:

```bash
docker compose --profile backup run --rm --no-deps \
  -e HYHOME_PRUNE_CONFIRM=delete-old-remote-snapshots restic-offsite forget-prune
```

최근 30일의 snapshot은 모두 두고, 그보다 오래된 것은 한 달에 하나씩 12개월치만
남긴다(`--keep-within 30d --keep-monthly 12`, host와 tag별). RUN-0105의 OpenBao 복구
artifact(`hy-home-openbao-w3` tag)는 이 정책으로 줄이지 않고 모두 남긴다(`--keep-tag`). prune은
`--max-repack-size 0`으로 일부만 쓰이는 pack을 다시 쓰지 않고, 통째로 쓰이지 않는 pack만
지운다. lock 아래에서 repack이 저장량을 늘리지 못하게 하려는 것이다. 이는 snapshot timestamp 기준이며 object 생성 시각·R2 lock 만료와 같지 않다. remote prune/lock 조합은 현재 미검증이다. 삭제/repack이 잠금에 거부되면 중단하고 owner에게 전달하며 다음 달 자동 해소나 index 안전을 가정하지 않는다. 잠금을 약화하거나 object 일부를 직접 삭제하지 않는다. 성공 후에도 `restic-offsite check`로 `no errors were found`를 확인한다.
로컬에는 daily 30·weekly 13개가 남으므로, 여기서 지운 snapshot이 로컬에 있으면 다음 `copy`가 다시 올리고
30일 lock도 새로 시작한다. 계속 줄이려면 아래 `trim`을 로컬과 R2에 같은 날짜로 쓴다.
Evidence에는 실행 시각, 지운 snapshot 수, 전후 `R2 repository size`를 적는다.

현재 용량과 다음 실행(소유자 결정, 2026-12-22): 2026-12-22 03:52 KST 백업 뒤 R2는 7,326,094,643 byte이고 하루 약
66.6 MB 늘어난다. 모든 R2 snapshot이 아직 30일 보존 기간 안이라 `prune`으로 줄지 않았다.
상한에 닿으면 R2 copy가 거부되고 로컬 백업은 계속된다. `forget-prune`은 2026-12-28에 실행한다.

거부는 예상(2026-12-25쯤)보다 이른 2026-12-23 03:54 KST 백업에서 시작됐다. 업로드 뒤 최대 7,519,936,559 byte로
추정돼 당시 상한 7,500,000,000 byte를 넘었다. 이 추정치는 직전 크기보다 약 194 MB 커서 평균 증가량만으로는 거부 시점을 예상할 수
없다. 공간을 비울 때까지 백업 unit은 exit 1로 끝날 수 있고 `HyhomeBackupStale` 경보가 울린다. `forget-prune`이 30일 lock 아래에서
충분한 공간을 비우는지는 아직 확인되지 않았다.

2026-12-24 백업도 03:40 KST에 최대 7,708,460,021 byte로 추정돼 거부됐다. 같은 날 owner가 상한을 8,500,000,000 byte로 올렸다.
그 추정치 기준 여유는 약 790 MB이다. 평균 증가량(하루 약 66.6 MB)이면 12일쯤이지만, 거부된 두 추정치의 하루 차이(약 189 MB)가
이어지면 4일쯤이다. 상한 인상은 공간을 비우지 않으므로
2026-12-28의 `forget-prune`은 그대로 실행한다.

새 상한에서 첫 복사는 2026-12-24 12:05 KST에 성공했고 R2는 7,765,348,221 byte가 됐다. 이틀 치가 약 439 MB라, 같은 속도면
12-27이나 12-28 백업부터 다시 거부될 수 있다.

2026-12-29에 owner가 승인한 날짜 2026-11-29로 양쪽에서 `trim`을 실행했다. 로컬은 대상 18개를 모두 지웠다. R2는 대상 20개 중
8개만 지웠고 12개는 30일 lock에 거부됐다. R2 크기는 8,453,045,895에서 8,453,041,690 byte로 거의 그대로다. 쓰이지 않는
2.107 GiB가 아직 쓰는 데이터와 같은 pack에 있거나 lock 아래에 있어서, `--max-repack-size 0`으로는 비워지지 않는다. 이어진
`check`는 `no errors were found`였다. 같은 날 owner는 상한 8.5 GB를 유지하기로 했다. 남은 여유가 약 47 MB라 다음 백업부터
업로드가 거부될 수 있고, 그동안 로컬 백업은 이어진다. lock이 풀린 pack을 조금씩 다시 싸는 방법은 아래 `repack`이다.

2026-12-30 03:57~03:59 KST 백업은 성공했다. SeaweedFS의 `_meta` 변경 이력과 `pg_wal`은 백업에 없었고, 로컬에는 25 MB가 새로 저장됐다.
R2 업로드도 끝나 저장소는 8,465,851,074 byte, 상한까지 약 34 MB가 남았다.

2026-12-31 03:34 KST 백업은 로컬에 저장되고 로컬 `check`도 `no errors were found`였지만, R2 복사는 최대 8,597,930,383 byte로 추정돼 거부됐고 unit은 exit 1로 끝났다.
R2의 마지막 사본은 2026-12-30 것이다. 같은 날 04:21에 확인 값 없이 뽑은 목록에서 2026-12-01 이전 snapshot은 로컬 4개, R2 16개이고, 그중 12개는 2026-12-29에 lock이 거부한 것이다.
`repack` 계획은 33 MB만 비워 부족하다.

snapshot은 그대로 두고 어떤 snapshot도 쓰지 않는 pack만 지우려면 owner가 `prune`을 실행한다(approval:
원격 삭제). `forget-prune`이 lock에 거부된 snapshot 때문에 prune에 닿지 못할 때, 또는 상한에 가까울 때 쓴다:

```bash
docker compose --profile backup run --rm --no-deps \
  -e HYHOME_PRUNE_CONFIRM=delete-unused-remote-packs restic-offsite prune
```

`--max-repack-size 0`이라 새 pack을 쓰지 않는다. 마지막 줄 `R2 repository size: <전> -> <후> bytes`를
Evidence에 적는다. 아직 30일 lock 아래의 pack은 R2가 거부해 남는다. restic은 `unable to remove`를
남기고도 exit 0으로 끝날 수 있으므로 전후 크기와 그 경고를 함께 본다. 남은 pack은 어떤 index에도
없는 상태로 남아 lock이 풀린 뒤의 `prune`이 지운다. 끝나면 `restic-offsite check`로 `no errors were found`를 확인한다.

2026-11-25 첫 `prune`은 새 index를 쓴 뒤 옛 index 파일 삭제에서 "The object is locked by the
bucket policy"로 멈췄다(pack은 지우지 않음, 이어진 check는 `no errors were found`와 중복 index 경고).
8.1과 달리 `index/`가 lock 아래에 있다는 뜻이다. owner가 Cloudflare의 bucket lock 규칙에서
`index/`를 덮는 규칙(빈 prefix나 bucket 전체 규칙 포함)을 지운 뒤에야 `prune`·`forget-prune`·`trim`이
끝까지 간다. 그 전에는 다시 실행하지 않는다.

쓰이지 않는 byte가 쓰는 데이터와 같은 pack에 있으면 `prune`으로는 비워지지 않는다. 이때 owner가 `repack`을 실행한다(approval: 원격 삭제). snapshot은 지우지 않는다. 새 pack을 먼저 올리고 옛 pack을 나중에 지우므로, 한 번에
다시 싸는 양은 상한까지 남은 공간의 95%를 넘지 않는다. 확인 값 없이 실행하면 계획만 출력하고 exit 64로 끝난다:

```bash
docker compose --profile backup run --rm --no-deps restic-offsite repack
# 계획의 "to repack"과 "total prune"을 승인한 뒤 실행한다
docker compose --profile backup run --rm --no-deps \
  -e HYHOME_REPACK_CONFIRM=repack-below-the-cap restic-offsite repack
```

- `index/`를 덮는 lock 규칙이 없어야 한다(위 2026-11-25 기록). 2026-12-29의 `trim`은 옛 index를 지우고 끝까지 갔다.
- restic은 낭비가 큰 pack이 아니라 작은 pack부터 고른다. 작은 pack은 최근에 올라간 것이 많아 아직 lock 아래일 수 있으므로,
  남은 공간이 적을수록 거부될 가능성이 크다. 거부된 pack은 다섯 개씩 약 15분 동안 재시도하므로 수가 많으면 몇 시간이 걸린다.
- 실행 전에 `trim`과 같이 `hyhome-backup.timer`를 멈추고 `hyhome-backup.service`가 `inactive`인지 확인한다.
- 마지막 줄 `R2 repository size: <전> -> <후> bytes`와 restic의 `unable to remove`, `unused size after prune`을 함께 본다. 크기는
  약 1 MB 단위로만 보이므로 작은 단계는 그대로인 것처럼 보일 수 있다.
- `unable to remove`가 나오면 멈춘다. 고른 pack이 30일 lock 아래에 있어, 쓰는 부분이 lock이 풀린 뒤의 `prune`까지 두 번 저장된다.
- 며칠 치 업로드가 들어갈 공간이 생기면 멈춘다. 공간이 늘수록 한 단계도 커져서, lock 아래의 pack을 고르면 그 공간을
  다시 다 쓸 수 있다. `-e BACKUP_OFFSITE_MAX_BYTES=<더 작은 byte>`를 더하면 단계가 작아진다.
- restic은 쓰이지 않는 부분이 약 5% 남으면 더 다시 싸지 않는다. 2.1 GiB가 모두 비워지지는 않는다.
- 중간에 멈춘 run은 배타 lock을 남긴다. 아래 `trim`의 `restic unlock` 절차를 따른다.
- 남은 공간이 pack 하나(22 MB)보다 적으면 `refused`와 exit 66으로 끝나고 아무것도 바꾸지 않는다.
- index를 새로 쓰는 동안 크기가 잠깐 상한을 조금 넘을 수 있다. 10 GB 한도에는 닿지 않는다.
- 끝나면 `restic-offsite check`로 `no errors were found`를 확인하고 타이머를 다시 켠다.

2026-12-29 12:07 KST에 R2에서 한 단계를 실행했다. 작은 pack 137개(40.8 MiB)를 다시 싸 21.8 MiB를 비울 계획이었으나, 옛 pack
삭제가 lock에 거부되기 시작해 다음 단계는 실행하지 않았다. 15:45에 끝났고 64개를 지우고 73개가 거부되어 14 MB만 비었다
(8,453,041,690 → 8,438,977,140 bytes). `check`는 `no errors were found`였다.

오래된 snapshot을 날짜 기준으로 지우려면 owner가 로컬과 R2에 **같은 날짜**로 `trim`을 실행한다
(approval: 로컬과 원격 삭제). 날짜는 UTC 기준이다. 03:30 KST 백업은 전날 18:30Z쯤의 snapshot이므로
목록의 전체 시각(`Z`)을 보고 고른다. 오늘 이후 날짜는 거부한다. 일일 run과 겹치지 않도록 실행 전에
`hyhome-backup.timer`를 멈추고 `hyhome-backup.service`가 `inactive`인지 확인한다. R2만 지우면 다음 `copy`가 로컬에 남은 snapshot을 다시 올린다. 각 set의
가장 새로운 snapshot과 RUN-0105 OpenBao artifact(`hy-home-openbao-w3` tag)는 고르지 않는다. 확인 값
없이 실행하면 지울 목록만 출력하고 exit 64로 끝나므로 먼저 목록을 검토한다:

```bash
docker compose --profile backup run --rm --no-deps restic trim 2026-10-27
docker compose --profile backup run --rm --no-deps restic-offsite trim 2026-10-27
# 목록을 승인한 뒤 같은 날짜를 확인 값에 넣어 실행한다
docker compose --profile backup run --rm --no-deps \
  -e HYHOME_TRIM_CONFIRM=delete-snapshots-before-2026-10-27 restic trim 2026-10-27
docker compose --profile backup run --rm --no-deps \
  -e HYHOME_TRIM_CONFIRM=delete-snapshots-before-2026-10-27 restic-offsite trim 2026-10-27
```

로컬 `trim`은 지운 뒤 `prune`(repack 포함)을, R2 `trim`은 `prune --max-repack-size 0`을 실행한다.
R2에서 아직 lock 아래인 snapshot은 거부되고, restic이 나머지 삭제도 멈출 수 있으므로 run이
0이 아닌 값으로 끝나면 확인 값 없이 다시 실행해 남은 목록을 본다. 30일 lock은 snapshot 시각이 아니라
R2에 올라간 시각(다시 올린 `copy` 포함)부터 센다. 2026-11-25에는 `snapshots/`가 lock 아래에 있어
restic이 거부된 snapshot을 끝없이 다시 시도하며 끝나지 않았다. 컨테이너 로그에 "locked by the bucket
policy"가 이어지면 run을 멈춘다. 멈춘 run은 배타 lock을 남기고, 당시 restic은 30분이 지나도 이를
스스로 무시하지 않았다(현재 pin에서는 미확인). `cmd unlock`은 거부되므로, 다른 restic 프로세스가 없고
`hyhome-backup.service`가 `inactive`임을 확인한 뒤 owner 승인으로 `offsite.sh`의 환경 설정 부분을
읽은 셸에서 `restic unlock`(`--remove-all` 없이)을 한 번 실행하고, 이어서 `prune`을 실행한다. Evidence에는 날짜,
목록의 개수, 전후 `R2 repository size`와 로컬 budget 크기를 적고 `restic-offsite check`를 확인한다.

#### 8.5.1 예전 memory export 사본 (완료)

공유 에이전트 memory 저장소는 백업 대상이 아니다. 2026-11-18 이전에 만든 R2 snapshot에 남아 있던
`/src/state/exports/agent-memory.sqlite3`는 제거됐다. 2026-12-22에 아래 읽기 전용 확인이 대상 0개를 돌려줬다.
`prune`은 repack하지 않으므로(`--max-repack-size 0`) 암호화된 byte가 참조 없이 다른 데이터와 같은 pack에 남을 수
있으며, owner는 이를 완료 기준에 넣지 않았다.

```bash
docker compose --profile backup run --rm --no-deps restic-offsite memory-export-targets
# 기대: "memory-export targets: 0 sha256=<빈 목록의 hash>"
```

0이 아니면 새 snapshot에 export가 다시 들어간 것이므로 백업 경로를 먼저 고치고 owner에게 넘긴다. 원격 삭제
(`memory-export-rewrite`)는 `infra/09-platform-ops/restic/offsite.sh`의 계약과 별도 승인을 따른다.

#### 8.6 R2 비용과 무료 한도 검토

2026-09-30 확인한 [R2 pricing](https://developers.cloudflare.com/r2/pricing/)
기준: 무료 한도는 계정 단위로 Standard storage 10 GB-month, Class A 100만,
Class B 1000만 건이다. storage는 날마다의 최대값을 한 달 평균한 값으로 매긴다.
Infrequent Access에는 무료 한도가 없다. `DeleteObject`와
`AbortMultipartUpload`는 무료다.

| 항목 | 예상 사용량 | 관리 |
| --- | --- | --- |
| Storage | 2026-10-20 owner가 bucket을 비우고 재초기화(저장소 `f6973d0274`)한 뒤 2026-10-21 03:36 copy 후 5,552,354,483 byte(registry 제외) | 8.5 GB에서 업로드 거부(8.2); 7 GB에서 `HyhomeOffsiteRepoNearFreeTier`; 8.5 |
| Class A (PutObject, ListObjects 등) | 하루 copy 한 번에 pack, index, snapshot, lock 업로드와 list 수십 건, 한 달 수천 건 | 실측 operation과 계정 전체 사용량 검토 |
| Class B (GetObject, HeadObject 등) | copy의 index 읽기, 일요일 check의 10% pack 읽기, 한 달 수천 건 | 실측 operation과 계정 전체 사용량 검토 |

Cloudflare에는 사용을 멈추는 지출 상한이 없다. 대신 다음을 지킨다:

1. bucket의 storage class는 Standard로 두고, Infrequent Access로 옮기는
   lifecycle rule을 만들지 않는다.
2. object를 나이로 지우는 lifecycle rule을 만들지 않는다. Restic repository의
   일부만 지우면 repository가 깨진다. 새 bucket에 기본으로 있는 "multipart
   upload 7일 뒤 중단" 규칙은 그대로 둔다.
3. **Manage Account → Billing → Billable Usage → Create budget alert**에서
   허용되는 가장 낮은 금액(예: 1 USD)으로 budget alert를 만든다. 이 알림은 계정
   전체의 사용량 기반 요금이 그 금액을 넘으면 email을 한 번 보낼 뿐, 사용을
   멈추지 않는다. Pay-as-you-go 계정에서만 쓸 수 있다.
4. 한 달에 한 번 bucket의 **Metrics** 탭에서 storage와 operation 수를 보고, 8.5의
   Evidence 옆에 적는다.

#### 개발 PostgreSQL 편입 및 복구 전제

1. 승인된 Docker context/프로젝트·정확한 image ID·새 PGDATA·별도
   `${BACKUP_STATE_REPO_DIR}/dev-pgbackrest` identity와 용량을 확인합니다.
   source bind의 `create_host_path: false` 때문에 디렉터리를 미리 승인된 범위로
   준비해야 하며, 관리 repository를 개발 경로에 다시 연결하지 않습니다.
2. `dev_pgbackrest_cipher_pass`의 읽기 전용 secret mount와 보관 책임자를
   확인합니다. 활성화는 아래 순서로만 합니다. 순서를 바꾸면 archive-push가
   stanza 없이 실패하고 WAL이 `pg_wal`에 쌓입니다.
   1. repository 최상위 디렉터리를 `70:70`, `0750`으로 둡니다. r2 이미지
      entrypoint가 시작할 때 이 한 디렉터리만 맞추며, 기존 컨테이너에서는
      `docker exec -u 0 dev-pg sh -c 'chown postgres:postgres /var/lib/pgbackrest && chmod 0750 /var/lib/pgbackrest'`로
      맞춥니다. 소유자와 mode가 모두 맞아야 read-only로 mount하는 복구 컨테이너가
      시작합니다.
   2. `archive_mode=off`인 상태에서
      `docker exec -u postgres dev-pg pgbackrest --stanza=dev stanza-create`를
      실행합니다.
   3. `archive_mode=on` 소스로 `dev-pg`를 다시 만들고
      `pgbackrest --stanza=dev check`가 통과하는지 확인합니다.
   4. `pgbackrest --stanza=dev --type=full backup`으로 최초 full을 만듭니다. 그
      뒤에야 예약 백업의 incremental이 기준을 가집니다.
   5. 아래 4번의 격리 restore canary를 실행하고 label·WAL 범위·종료 코드를
      Task에 남깁니다.
   online check 실패를 우회하거나 synthetic offline 결과로 대체하지 않습니다.
3. 기존 scheduler는 개발 check 후 backup, globals/schema export와 image/infra
   revision metadata를 생성합니다. globals는 자격 증명 hash를 포함할 수 있으므로
   출력하지 않으며 기존0700 staging·종료 cleanup과 encrypted Restic에만 둡니다.
   첫 incremental은 기존 full이 필요하므로 최초 full 준비 없이 일정을 켜지 않습니다.
4. 복구 대상 backup label과 WAL 범위를 고정하고 별도 project/volume·network none,
   정확히 호환되는 개발 이미지 및 `dev_pgbackrest_cipher_pass` read-only mount를
   검토합니다. dev entrypoint의 기본 credential 소비 경로를 유지하며 명령은
   `pgbackrest --stanza=dev --set=<approved-label> restore` 형태로 승인된 빈 target에만
   실행합니다. `latest`, management stanza, 기존 PGDATA 재사용은 금지합니다.
   restore는 `postgresql.auto.conf`의 `restore_command`에 자신의
   `--config-include-path`를 기록합니다. 복구 컨테이너에서도 entrypoint와 같은
   `/tmp/pgbackrest/conf.d`를 쓰지 않으면 복원된 인스턴스가 WAL을 읽지 못해
   시작하지 못합니다. repository는 read-only로 mount하며, r2 entrypoint는 이미
   `70:70 0750`인 repository를 바꾸지 않습니다.
   복구 컨테이너는 `0640` cipher secret을 읽도록 group 1000에 들어가야 하고,
   복원한 서버는 `dev-pg`와 같은 `max_connections=100`, `max_wal_senders=4`,
   `max_replication_slots=4`로 시작해야 합니다. 이미지 기본값(연결 25)으로
   시작하면 `insufficient parameter settings`로 recovery가 중단됩니다.
   연속 WAL 범위로 선택 시점을 복원해 확인하기 전에는 PITR를 주장하지 않습니다.
5. physical catalog의 extension version과 migration 이력, 별도 globals/schema,
   외부 앱 migration source revision을 대조하고 runtime/reader 권한 거절·업무
   기능을 검증합니다. 성공 label/WAL 범위·image·시간·종료 코드만 기록합니다.
   rollback은 source revert와 운영 중단/cutover 승인을 구분하며 실패 scratch와
   원본 repository는 보존합니다. cleanup·데이터 삭제는 별도 승인입니다.

HOME stanza·WAL·첫 full·격리 복원 canary는 2026-10-08 통과했고 2026-10-29 수용됐습니다. HOME PITR과 R2 복구는 NOT_RUN입니다. 합성 scheduler shim은
분기와 실패 전달만 검증합니다. 별도로 2026-10-04 새 합성 DB를 정지해 offline
full backup하고 현재 Restic state chain으로 snapshot/복원한 repository에서
선택 label을 새 빈 볼륨에 복구했습니다. row·extension·migration·role 비교와
reader 읽기 허용/쓰기·DDL 거절이 통과했으며 missing source exit3·unknown label
exit75도 거절했습니다. 이 결과는 WAL/PITR·HOME·R2 복구나 RPO/RTO가 아닙니다.

#### 설치된 unit 갱신

소스 경로를 `09-platform-ops`로 이전해도 호스트에 복사해 설치한
`hyhome-backup.service`는 예전 ExecStart 경로를 유지할 수 있습니다. 운영 배포 시
다음 예약 백업에 의존하기 전에 소유자가 기존 설치 절차에 따라 정확한 unit을
갱신하고 daemon-reload 적용을 확인해야 합니다. timer 이름·일정과 사용자·그룹은
그대로 유지하며, 활성화·catch-up 실행·수동 백업은 별도 승인 대상입니다.
이 저장소 변경은 설치된 unit 갱신이나 실제 백업 성공을 뜻하지 않습니다.

#### P01 OpenBao failure and trust increment

OpenBao snapshot은 native TLS·검증된 CA를 쓰는 container CLI를 재사용한다. token은
stdin으로만 전달하며 snapshot-only 정책과 주기 갱신을 유지한다. token 부재·실패
처리는 step 4가 소유하며, 다른 engine backup이 성공했다고 OpenBao 복구 지점이 있다고
표시하지 않는다. 실제 token 발급/첫 snapshot은 별도
실행 증거다. 빈 대상 restore/unseal은 원본 share와 독립 offsite key, 선정 snapshot의
identity/checksum·일관성·용량·rollback 경계가 확인된 후만 실행한다. P01 synthetic
restore는 HOME/offsite custody를 대신하지 않는다.

#### Workspace 도구 운영 이관 (2026-11-19)

공유 에이전트 memory 저장소, 세션 수집, 세션 예약 분석, 작업 예측, 병렬 작업 실행,
관측 보고의 운영 절은 제품 백업 절차가 아니므로
[harness maintenance](../../../00.workspace/06.maintenance/0001-harness-maintenance.md)로
옮겼다. 명령·저장 경로·상한·종료 코드는 그 문서와 각 스크립트가
소유한다. P05에서 검토한 active maintenance guide(현재
`ws-maintenance-guide` profile)가 해당 일곱 memory·분석·예측·병렬 실행·관측 script manifest 항목의 문서
소유자로 등록됐다. 세션 수집의 agent 정책 소유자는 유지한다. 이 등록은 명령 실행
권한이나 도구 인수를 뜻하지 않는다. 제품 백업·복원, PostgreSQL 복원 리허설,
관측 보고가 가리키는 `hyhome-backup.service` 실패와 아래 공유 기억 백업 제외는
이 Runbook이 계속 소유한다.

#### 공유 기억 백업 제외 (2026-11-18)

소유자 결정으로 공유 기억(`.workspace-memory`)은 백업에서 제외한다. 일일
`hyhome-backup.service`는 기억 저장소를 export하거나 staging·Restic snapshot에 넣지
않는다. 로컬 state snapshot과 원장은 2026-11-18에 정리됐다. 2026-11-18 이전에
만든 R2 copy의 `/src/state/exports/agent-memory.sqlite3`도 제거됐으며, 2026-12-22에 참조하는 snapshot이 0개임을
확인했다(위 "예전 memory export 사본" 절).
R2의 30일 bucket lock 아래 object는 lock이 끝나기 전에는 지울 수 없다. 기억 백업
명령(`backup`, `restore`, `backup-run`)과 그 용량 승인 경로는 제거되었고, 원장은
백업 snapshot을 계산하지 않는다.

### Stop Conditions

중단 조건은 아래 항목에 기록한다.

#### Execution and stop boundary

대상: `restic`, `restic-offsite`, `backup-sqlite-export`. 운영 checkout의 repository root와 승인된 Docker context를 확인한다. static source 점검만 승인된 경우 모든 runtime command는 NOT_RUN이다. raw log, rendered Compose, SQL/문서/벡터 payload, credential URI는 evidence에 붙이지 않고 결과·시간·target·source revision·종료 코드만 요약한다.

기동/정지는 [GDE-0099](../../01.guides/01.common/0099-system-operations.md#selection-and-readiness)와 [POL-0006](../../02.policies/01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary)의 consumer 영향·graceful shutdown 계약을 적용한다. 아래 재기동 예시는 정확한 daemon과 의존성 정상 상태를 owner가 승인했을 때만 사용한다. init/key-generator/provisioning job은 DDL·cluster identity·bucket policy를 변경하므로 routine restart 대상에서 제외한다. `--no-deps`는 이미 준비된 dependency를 유지할 때만 쓰며 최초 provisioning을 대신하지 않는다.

Upgrade/config 변경은 declared image/build/entrypoint와 mount를 비교하고 release 호환성·보존된 recovery point를 승인받은 뒤 대상만 적용한다. Git/image rollback은 schema/data/credential rollback이 아니다. 예상 health와 실제 사용자 기능이 다르거나 data/backup/ownership/credential이 불명확하면 중단하고 @buenhyden에게 scope·실패 신호·다음 검토를 전달한다. 실패한 복원 target과 증거는 보존하며 cleanup은 원래 기록한 identity를 확인한 소유 artifact만 별도 승인한다. 새로운 restore executor·client·network를 즉석에서 만들지 않는다.

## Verification

### Expected Results

각 단계의 `Expected:` 결과와 일치해야 한다. 예를 들어 backup 실행 단계는 exit 0, 새 pgBackRest backup, 새 Restic snapshot 세 개(state, host, library)를 기대한다.

#### Evidence

command, exit status, pgBackRest backup label, Restic snapshot ID, 복원된 row
count 또는 file hash, 소요 시간을 기록한다. key 값, dump 내용, rendered
configuration은 절대 기록하지 않는다.

원격 정리(8.5의 `forget-prune`·`prune`·`trim`과 그 하위 절의 예전 export 사본 제거)는 owner가 실행하며, 실행 날짜, 대상 snapshot 개수,
전후 `R2 repository size`, 로컬 budget 크기, `restic-offsite check` 결과가 소유 Task에 기록될 때만 완료다.
lock 해제 날짜가 지났거나 계획·문서가 생긴 것은 완료 증거가 아니다. 매일 실행은 아무것도 지우지 않고,
`trim`은 로컬과 R2에 같은 날짜로 실행하며, [POL-0021](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md)의 R2 상한·업로드 거부 기준과 30일 lock은
정리를 이유로 완화하지 않는다.

### Unverified Conditions

이 런북이 아직 관찰하지 못한 항목은 다음과 같다. 문서는 static source 점검만 승인된 경우 모든 runtime command가 `NOT_RUN`이라고 기록하며, 2단계 예시는 W4에서 실행하지 않았다고 밝힌다.

- 5/5a단계 PITR 격리 복원과 6단계 Restic 복원: 소유 scratch에서 target 도달, DB 목록, count 안정성 확인이 필요하다.
- 7단계 old snapshot 삭제와 8.5 원격 forget-prune(되돌릴 수 없음, 승인 필요): 승인 기록과 실행 결과가 필요하다.
- 8단계 R2 offsite copy와 8.3 R2 복원 리허설: 8.4 검증 항목과 소요 시간 기록이 필요하며, 이 문서는 오프사이트 복구 검증을 기록하지 않는다.
- 설치된 unit 갱신: 문서는 이 저장소 변경이 설치된 unit 갱신이나 실제 백업 성공을 뜻하지 않는다고 밝히며, 호스트에서 갱신과 daemon-reload 적용 확인이 필요하다.

## Escalation

### Next Owner

restore rehearsal이 실패하거나, 두 disk 모두 오류를 보고하거나, key를
잃어버렸을 때 @buenhyden에게 escalation한다.

### Recovery or Forward Repair

- `archive_command` 실패: `pgbackrest --stanza=mng check`가 원인을 보여준다.
  `pg_wal`이 disk를 채우기 전에 repository 경로나 ownership을 고치거나,
  approval을 받아 `archive_mode=off`를 설정한다([RUN-0035](../05.databases-and-storage/0035-storage-exhaustion.md)).
- 잘못되었거나 잃어버린 key: pgBackRest `info`가 `status: error`를 보고하고
  Restic은 `wrong password or no key found`를 보고한다. offline custody에서
  key를 복구한다. repository를 읽을 다른 방법은 없다.
- 중단된 Restic run: 다시 실행한다. 다른 Restic 프로세스가 실행 중이 아닌지
  확인한 뒤에만 위의 unlock 명령을 쓴다.
