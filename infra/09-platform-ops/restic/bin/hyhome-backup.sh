#!/usr/bin/env bash
# Daily HOME backup orchestrator (run by systemd/hyhome-backup.service).
#   1. single-run lock and cross-disk preflight
#   2. pgBackRest physical backup of mng-pg and dev-pg (full on Sunday, else incremental)
#   3. consistent exports: PostgreSQL globals, Valkey RDB, SQLite stores,
#      SeaweedFS filer metadata (vacuum paused until the run ends); the
#      shared agent memory store is excluded from backups (owner, 2026-11-18)
#   4. Restic backup and check of both repositories
#   5. remove the plaintext exports from staging, on success or failure
#   6. offsite: restic copy of both repositories to Cloudflare R2 once the
#      owner has set BACKUP_OFFSITE_R2_* (POL-0021); weekly remote check
#   7. the Wiki library, in a repository that stays on this host
# Paths come from the rendered Compose model; .env is never sourced.
set -euo pipefail
umask 077

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
cd "$repo_root"
compose=(docker compose --profile backup)

rendered="$("${compose[@]}" config --format json restic restic-offsite)"
mount_source() {
    python3 -c 'import json,sys
cfg = json.loads(sys.stdin.read())
for volume in cfg["services"]["restic"]["volumes"]:
    if volume["target"] == sys.argv[1]:
        print(volume["source"]); break
else:
    raise SystemExit("mount not found: " + sys.argv[1])' "$1" <<<"$rendered"
}
state_repo="$(dirname "$(mount_source /repo/state)")"
host_repo="$(dirname "$(mount_source /repo/host)")"
volumes_root="$(mount_source /src/state/volumes)"
max_gib="$(python3 -c 'import json,sys
print(json.loads(sys.stdin.read())["services"]["restic"]["environment"]["BACKUP_STATE_MAX_GIB"])' <<<"$rendered")"
[[ "$max_gib" =~ ^[1-9][0-9]*$ ]] || { echo "invalid BACKUP_STATE_MAX_GIB" >&2; exit 64; }
staging="$state_repo/staging"

device_of() { stat -c %d -- "$1"; }
for dir in "$state_repo/restic" "$state_repo/pgbackrest" "$state_repo/dev-pgbackrest" "$host_repo/restic" "$staging"; do
    [[ -d "$dir" && ! -L "$dir" ]] || { echo "missing backup directory: $dir" >&2; exit 64; }
done
# A repository inside a backed-up source would snapshot itself and grow
# without bound, so refuse any such layout.
inside() { [[ "$(realpath -m -- "$1")/" == "$(realpath -m -- "$2")/"* ]]; }
for pair in "$state_repo:$volumes_root" "$state_repo:$repo_root/secrets" \
            "$host_repo:$volumes_root" "$host_repo:$repo_root/secrets"; do
    if inside "${pair%%:*}" "${pair#*:}"; then
        echo "backup repository ${pair%%:*} is inside backed-up source ${pair#*:}" >&2
        exit 64
    fi
done

if [[ "$(device_of "$state_repo")" == "$(device_of "$volumes_root")" ]]; then
    echo "state repository shares a filesystem with the data volumes" >&2
    exit 64
fi
if [[ "$(device_of "$host_repo")" == "$(device_of "$repo_root/secrets")" ]]; then
    echo "host repository shares a filesystem with secrets/" >&2
    exit 64
fi

min_free_kb=$((20 * 1024 * 1024))
free_kb="$(df -Pk -- "$state_repo" | awk 'NR==2 {print $4}')"
if (( free_kb < min_free_kb )); then
    echo "less than 20 GiB free under $state_repo; backup not started" >&2
    exit 64
fi

exec 9>"$state_repo/.hyhome-backup.lock"
flock -n 9 || { echo "another backup run holds the lock" >&2; exit 75; }

# Exports are plaintext; never leave them behind, even after a failure or a
# timeout. The encrypted snapshots hold them once Restic succeeds.
running() { [[ "$(docker inspect -f '{{.State.Running}}' "$1" 2>/dev/null)" == true ]]; }
# A failed weed shell command may still exit 0, so its output is checked too.
# Ports are the Compose defaults (SEAWEEDFS_MASTER_HTTP_PORT, _FILER_HTTP_PORT).
seaweed_shell() {
    local out
    out="$(docker exec -i seaweedfs-master /bin/sh /opt/hyhome/hyhome-seaweedfs.sh shell \
        -master=localhost:9333 -filer=seaweedfs-filer:8888 2>&1)" || { printf '%s\n' "$out" >&2; return 1; }
    if grep -qiE 'error|fail' <<<"$out"; then
        printf '%s\n' "$out" >&2
        return 1
    fi
}
seaweed_vacuum_paused=false
cleanup() {
    if [[ "$seaweed_vacuum_paused" == true ]]; then
        printf 'lock\nvolume.vacuum.enable\nunlock\n' | seaweed_shell >/dev/null ||
            echo "SeaweedFS vacuum could not be re-enabled; run volume.vacuum.enable" >&2
        seaweed_vacuum_paused=false
    fi
    find "$staging" -mindepth 1 -delete
}
trap cleanup EXIT

status=0
# Wiki revocation record: a missing folder would keep Compose from starting the
# whole Restic job, so an empty one takes its place and the run fails instead.
wiki_revocations="$(mount_source /src/host/wiki-revocations)"
if [[ ! -f "$wiki_revocations/revocations.jsonl" ]]; then
    echo "Wiki revocation record is missing: $wiki_revocations/revocations.jsonl" >&2
    mkdir -p "$wiki_revocations" || true
    status=1
fi
# Wiki library: files the owner gives the LLM Wiki (POL-0021-R53). A missing
# folder or repository would keep Compose from starting the whole Restic job, so
# an empty one takes its place, this step is skipped and the run fails. A marker
# in the new source folder keeps it failing until the owner has looked.
library_source="$(mount_source /src/library)"
library_repo="$(mount_source /repo/library)"
library_marker="$library_source/.hyhome-folder-was-missing"
library_ready=true
if [[ ! -d "$library_source" ]]; then
    mkdir -p "$library_source" && : >"$library_marker" || true
fi
if [[ ! -d "$library_source" || -e "$library_marker" ]]; then
    echo "Wiki library folder was missing: $library_source; restore it, then delete ${library_marker##*/}" >&2
    library_ready=false
fi
if [[ ! -d "$library_repo" ]]; then
    echo "Wiki library repository is missing: $library_repo" >&2
    mkdir -p "$library_repo" || true
    library_ready=false
fi
if [[ "$library_ready" == true && "$(device_of "$library_source")" == "$(device_of "$library_repo")" ]]; then
    echo "Wiki library repository shares a filesystem with its source" >&2
    library_ready=false
fi
[[ "$library_ready" == true ]] || status=1

mng_wal_in_backup=0
if running mng-pg; then
    type="incr"
    [[ "$(date +%u)" == 7 ]] && type="full"
    # --archive-copy: the backup carries the WAL that it needs to become consistent.
    # Only after such a backup may the state set leave the WAL archive out.
    if docker exec -u postgres mng-pg pgbackrest --stanza=mng --type="$type" --archive-copy backup; then
        mng_wal_in_backup=1
    else
        echo "mng-pg backup failed: the state set keeps its WAL archive, and R2 may refuse the larger copy" >&2
        status=1
    fi
    docker exec -u postgres mng-pg sh -c 'pg_dumpall --globals-only -U "$POSTGRES_USER"' \
        >"$staging/mng-pg-globals.sql" || status=1
else
    echo "mng-pg not running: physical backup and globals skipped" >&2
    status=1
fi

# Development backup contract. `check` proves WAL archiving reaches the `dev`
# stanza before a backup runs; a missing stanza or archive_mode=off fails it.
rm -f "$staging"/dev-pg-{globals,schema}.sql "$staging"/dev-pg-{image-id,infra-revision}.txt
if running dev-pg; then
    dev_type="incr"
    [[ "$(date +%u)" == 7 ]] && dev_type="full"
    if docker exec -u postgres dev-pg timeout 300 pgbackrest --stanza=dev check &&
        docker exec -u postgres dev-pg timeout 1800 pgbackrest --stanza=dev --type="$dev_type" backup; then
        for export in globals schema; do
            option="--globals-only"
            [[ "$export" == schema ]] && option="--schema-only"
            if ! docker exec -u postgres dev-pg sh -c \
                'exec timeout 300 pg_dumpall "$1" -U "$POSTGRES_USER"' sh "$option" \
                >"$staging/dev-pg-$export.sql"; then
                rm -f "$staging/dev-pg-$export.sql"
                echo "dev-pg $export export failed; partial export dropped" >&2
                status=1
            fi
        done
        # Image identity and source revision are metadata, never secret values.
        if ! docker inspect -f '{{.Image}}' dev-pg >"$staging/dev-pg-image-id.txt"; then
            rm -f "$staging/dev-pg-image-id.txt"
            status=1
        fi
        if ! git rev-parse HEAD >"$staging/dev-pg-infra-revision.txt"; then
            rm -f "$staging/dev-pg-infra-revision.txt"
            status=1
        fi
    else
        echo "dev-pg check or physical backup failed; exports skipped" >&2
        status=1
    fi
else
    echo "dev-pg not running: physical backup and exports skipped" >&2
    status=1
fi

if running mng-valkey; then
    # The export normally takes seconds; a stalled one held every run until the
    # unit timeout (2026-09-26 to 09-29), so Restic never ran. The limit runs
    # inside the container so the export ends there too, and a partial file is
    # dropped rather than backed up.
    docker exec mng-valkey sh -c \
        'REDISCLI_AUTH="$(cat /run/secrets/mng_valkey_password)" timeout 300 valkey-cli --no-auth-warning --rdb -' \
        >"$staging/mng-valkey.rdb" || {
        echo "mng-valkey RDB export failed or timed out; export dropped" >&2
        rm -f "$staging/mng-valkey.rdb"
        status=1
    }
else
    echo "mng-valkey not running: RDB export skipped" >&2
    status=1
fi

# dev-valkey holds DEV queues and caches; the same bounded RDB export gives a
# point-in-time snapshot, and a DEV that is not running is not a backup failure.
if running dev-valkey; then
    docker exec dev-valkey sh -c \
        'REDISCLI_AUTH="$(tr -d "\n" </run/secrets/dev_valkey_admin_password)" timeout 300 valkey-cli --no-auth-warning --user devadmin --rdb -' \
        >"$staging/dev-valkey.rdb" || {
        echo "dev-valkey RDB export failed or timed out; export dropped" >&2
        rm -f "$staging/dev-valkey.rdb"
        status=1
    }
else
    echo "dev-valkey not running: RDB export skipped"
fi

# Firecrawl NuQ queue and gate ledger: the `nuq` and
# `firecrawl_gate` schemas of the `postgres` database, as a bounded custom-format
# dump. pg_cron jobs are recreated by the image init and are not kept. Firecrawl
# is an optional profile, so a stopped Firecrawl is not a backup failure; a
# failed or partial dump is dropped and fails the run.
rm -f "$staging/firecrawl-nuq.dump"
if running firecrawl-nuq-postgres; then
    docker exec firecrawl-nuq-postgres sh -c \
        'exec timeout 300 pg_dump -U postgres -d postgres -Fc -n nuq -n firecrawl_gate' \
        >"$staging/firecrawl-nuq.dump" || {
        echo "firecrawl-nuq-postgres export failed or timed out; export dropped" >&2
        rm -f "$staging/firecrawl-nuq.dump"
        status=1
    }
else
    echo "firecrawl-nuq-postgres not running: NuQ export skipped"
fi

# OpenBao Raft snapshot. The scoped token (policy backup-snapshot: read on
# sys/storage/raft/snapshot only) goes in on stdin, never in argv. It is a
# periodic token, renewed by each run, so it lapses only if runs stop for a
# whole period. The snapshot stays barrier-encrypted: restoring it needs the
# original unseal keys.
# A killed previous run must not supply this run's snapshot to Restic/offsite.
rm -f "$staging/openbao-raft.snap"
bao_token="$repo_root/secrets/backup/openbao/snapshot_token.txt"
if [[ ! -s "$bao_token" ]]; then
    echo "OpenBao snapshot token absent: snapshot failed (recovery gap)" >&2
    status=1
elif ! running openbao; then
    echo "openbao not running: snapshot skipped" >&2
    status=1
elif ! docker exec -i openbao sh -ec \
    'BAO_TOKEN="$(tr -d "\r\n")"; export BAO_TOKEN; trap "rm -f /tmp/hyhome.snap" EXIT
     bao token renew >/dev/null
     timeout 300 bao operator raft snapshot save /tmp/hyhome.snap >/dev/null; cat /tmp/hyhome.snap' \
    <"$bao_token" >"$staging/openbao-raft.snap" || [[ ! -s "$staging/openbao-raft.snap" ]]; then
    echo "OpenBao snapshot failed (sealed, token or timeout); snapshot dropped" >&2
    rm -f "$staging/openbao-raft.snap"
    status=1
fi

"${compose[@]}" run --rm --no-deps backup-sqlite-export || status=1

# Blog ingestion Gateway: the Gateway's own online backup (RUN-0053 row 50)
# into a private folder in the container's tmpfs, streamed out; the host opens
# the copy read-only for an integrity check. A stopped Gateway is skipped; a
# failed, empty or corrupt copy is dropped and fails the run.
# The command's JSON summary travels on stderr, apart from the copy on stdout,
# and a sound run logs only its integer counts and integrity.
rm -f "$staging/blog-ingestion.sqlite3" "$staging/blog-ingestion.summary"
if running blog-ingestion; then
    if ! docker exec blog-ingestion sh -ec \
        'd="$(mktemp -d)"; trap "rm -rf \"$d\"" EXIT
         timeout 300 node scripts/ops/ingestion-gateway.mjs backup \
             --config /run/config.json --output "$d/b.sqlite3" >&2
         cat "$d/b.sqlite3"' >"$staging/blog-ingestion.sqlite3" \
        2>"$staging/blog-ingestion.summary" ||
        [[ ! -s "$staging/blog-ingestion.sqlite3" ]] ||
        ! python3 -c 'import sqlite3, sys
db = sqlite3.connect("file:" + sys.argv[1] + "?mode=ro", uri=True)
sys.exit(db.execute("pragma integrity_check").fetchone()[0] != "ok")' \
            "$staging/blog-ingestion.sqlite3" 2>/dev/null; then
        echo "blog-ingestion Gateway backup failed; copy dropped" >&2
        rm -f "$staging/blog-ingestion.sqlite3"
        status=1
    else
        python3 - "$staging/blog-ingestion.summary" <<'PY' || true
import json, sys
def flat(value, prefix=""):
    for key, item in value.items():
        name = prefix + str(key)
        if isinstance(item, dict):
            yield from flat(item, name + ".")
        elif isinstance(item, int) and not isinstance(item, bool):
            yield f"{name}={item}"
        elif name == "integrity" and item == "ok":
            yield "integrity=ok"
for line in reversed(open(sys.argv[1], encoding="utf-8").read().splitlines()):
    try:
        summary = json.loads(line)
    except ValueError:
        continue
    if isinstance(summary, dict):
        print("blog-ingestion Gateway backup summary:", " ".join(flat(summary)))
        break
PY
    fi
    rm -f "$staging/blog-ingestion.summary"
else
    echo "blog-ingestion not running: Gateway backup skipped"
fi

# SeaweedFS: needles are append-only, so filer metadata saved before Restic
# reads the volume files refers to bytes the snapshot contains, except objects
# overwritten or deleted inside the Restic window (RUN-0024). Vacuum, which
# rewrites .dat files, stays off until the EXIT trap; a SIGKILLed run leaves it
# off until volume.vacuum.enable or a master restart.
if running seaweedfs-master && running seaweedfs-filer; then
    # A leftover export from a killed run must never pass as this run's.
    docker exec seaweedfs-master rm -f /tmp/filer.meta || status=1
    if printf 'lock\nvolume.vacuum.disable\nunlock\n' | seaweed_shell; then
        seaweed_vacuum_paused=true
        if printf 'fs.meta.save -o /tmp/filer.meta /\n' | seaweed_shell &&
            docker exec seaweedfs-master sh -c 'test -s /tmp/filer.meta && cat /tmp/filer.meta' \
                >"$staging/seaweedfs-filer.meta" && [[ -s "$staging/seaweedfs-filer.meta" ]]; then
            :
        else
            echo "SeaweedFS filer metadata export failed" >&2
            status=1
        fi
        docker exec seaweedfs-master rm -f /tmp/filer.meta || true
    else
        echo "SeaweedFS vacuum could not be paused; metadata export skipped" >&2
        status=1
    fi
elif running seaweedfs-master || running seaweedfs-filer; then
    echo "SeaweedFS is partly running: filer metadata export skipped" >&2
    status=1
else
    echo "SeaweedFS not running: filer metadata export skipped"
fi

# Size budget, measured after pgBackRest has expired old backups. Above it the
# Restic step adds nothing; deleting snapshots stays a separate approval.
# Repository contents belong to UID 70 (pgBackRest) and root (Restic), so the
# host user measures through a read-only, networkless container.
restic_image="$(python3 -c 'import json,sys
print(json.loads(sys.stdin.read())["services"]["restic"]["image"])' <<<"$rendered")"
size_kib() {
    docker run --rm --network none -v "$1:/m:ro" --entrypoint du "$restic_image" -sk /m | cut -f1
}
# Everything in the state folder except the Wiki library, which has its own
# budget below, so that its files never stop the state set.
state_size_kib() {
    # shellcheck disable=SC2016 # the container's shell expands these.
    docker run --rm --network none -v "$state_repo:/m:ro" --entrypoint /bin/sh "$restic_image" -ec \
        'all="$(du -sk /m)"; library="$(du -sk /m/restic-library 2>/dev/null)" || library=0
         echo $(( ${all%%[!0-9]*} - ${library%%[!0-9]*} ))'
}
if ! state_kib="$(state_size_kib)"; then
    echo "cannot measure $state_repo; Restic backup skipped" >&2
    state_kib=$((max_gib * 1024 * 1024))
    status=1
fi
restic_ok=true
if (( state_kib >= max_gib * 1024 * 1024 )); then
    echo "BACKUP_STATE_REPO_DIR uses $((state_kib / 1024)) MiB, at or over the ${max_gib} GiB budget; Restic backup skipped" >&2
    status=1
    restic_ok=false
else
    "${compose[@]}" run --rm --no-deps -e HYHOME_MNG_WAL_IN_BACKUP="$mng_wal_in_backup" restic backup || { status=1; restic_ok=false; }
fi
"${compose[@]}" run --rm --no-deps restic check || { status=1; restic_ok=false; }

# Size trend for capacity review (journal): repositories grow with retained
# changes only; pgBackRest is bounded by retention, Restic until forget-prune.
echo "repository sizes: state=$(( $(state_size_kib) / 1024 ))MiB (budget ${max_gib}GiB) host=$(( $(size_kib "$host_repo/restic") / 1024 ))MiB" || true

# Offsite (POL-0021). Staging is emptied and vacuum resumed first, so neither
# waits for the upload. Unconfigured: logged and skipped. Configured: a failed
# copy or check fails the unit like any other step, local results stay valid.
cleanup
offsite_configured="$(python3 -c 'import json,sys
env = json.loads(sys.stdin.read())["services"]["restic-offsite"]["environment"]
print("yes" if env.get("BACKUP_OFFSITE_R2_ACCOUNT_ID") and env.get("BACKUP_OFFSITE_R2_BUCKET") else "no")' <<<"$rendered")"
if [[ "$offsite_configured" != yes ]]; then
    echo "offsite copy not configured (BACKUP_OFFSITE_R2_*); skipped"
elif [[ "$restic_ok" == true ]]; then
    offsite_log="$("${compose[@]}" run --rm --no-deps restic-offsite copy)" || { echo "offsite copy to R2 failed" >&2; status=1; }
    printf '%s\n' "${offsite_log:-}"
    offsite_bytes="$(sed -n 's/^R2 repository size: \([0-9][0-9]*\) bytes$/\1/p' <<<"${offsite_log:-}")"
    # The R2 size feeds the free-tier alert on every run that measured it,
    # failed or refused ones included (POL-0021; owner cap 10 GB).
    if [[ -n "$offsite_bytes" ]]; then
        offsite_dir="$state_repo/metrics"
        if ! { mkdir -p "$offsite_dir" && chmod 0755 "$offsite_dir" &&
            printf '%s\n' \
                '# HELP hyhome_backup_offsite_repo_bytes Stored size of the R2 Restic repository at the last offsite run.' \
                '# TYPE hyhome_backup_offsite_repo_bytes gauge' \
                "hyhome_backup_offsite_repo_bytes $offsite_bytes" >"$offsite_dir/.hyhome_backup_offsite.tmp" &&
            chmod 0644 "$offsite_dir/.hyhome_backup_offsite.tmp" &&
            mv -f "$offsite_dir/.hyhome_backup_offsite.tmp" "$offsite_dir/hyhome_backup_offsite.prom"; }; then
            echo "R2 size metric was not written" >&2
            status=1
        fi
        # Older runs wrote the size into hyhome_backup.prom; one series in two
        # files fails the textfile collector, success timestamp included.
        success_file="$offsite_dir/hyhome_backup.prom"
        if [[ -f "$success_file" ]] && grep -q hyhome_backup_offsite_repo_bytes "$success_file"; then
            if ! { grep -v hyhome_backup_offsite_repo_bytes "$success_file" >"$offsite_dir/.hyhome_backup.strip" &&
                chmod 0644 "$offsite_dir/.hyhome_backup.strip" &&
                mv -f "$offsite_dir/.hyhome_backup.strip" "$success_file"; }; then
                echo "old R2 size line was not removed from $success_file" >&2
                status=1
            fi
        fi
    fi
    if [[ "$(date +%u)" == 7 ]]; then
        "${compose[@]}" run --rm --no-deps restic-offsite check || { echo "offsite check of R2 failed" >&2; status=1; }
    fi
else
    echo "local Restic backup or check failed; offsite copy skipped" >&2
fi

# Wiki library, last: it runs after the offsite copy, with staging already
# empty, and backup.sh limits its time. The other backups share its disk, so it
# must fit its budget and leave them at least 25 GiB (HostSystemDiskLow).
library_max_kib=$((20 * 1024 * 1024))
library_floor_kib=$((25 * 1024 * 1024))
if [[ "$library_ready" != true ]]; then
    echo "Wiki library backup skipped" >&2
elif ! library_kib="$(size_kib "$library_repo")" || ! source_kib="$(size_kib "$library_source")"; then
    echo "cannot measure the Wiki library; backup skipped" >&2
    status=1
else
    new_kib=$((source_kib > library_kib ? source_kib - library_kib : 0))
    free_kb="$(df -Pk -- "$library_repo" | awk 'NR==2 {print $4}')"
    echo "Wiki library sizes: source=$((source_kib / 1024))MiB repository=$((library_kib / 1024))MiB (budget 20GiB)"
    if (( library_kib + new_kib >= library_max_kib || free_kb - new_kib < library_floor_kib )); then
        echo "Wiki library would pass its 20 GiB budget or leave less than 25 GiB free; backup skipped" >&2
        status=1
    else
        "${compose[@]}" run --rm --no-deps restic library || { echo "Wiki library backup or check failed" >&2; status=1; }
    fi
fi

# Root CA expiry for the OpenBao look-ahead alert (POL-0085-R118):
# read from the host file the running server's ca.pem mount points at and
# written to its own file on every run. It never changes the backup status; a missing or stale series has
# its own alert (OpenBaoRootExpiryMetricMissing).
root_ca="$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/openbao/tls/ca.pem"}}{{.Source}}{{end}}{{end}}' openbao 2>/dev/null)" || root_ca=""
root_end=""
if [[ -n "$root_ca" && -r "$root_ca" ]]; then
    root_end="$(openssl x509 -in "$root_ca" -noout -enddate 2>/dev/null | sed -n 's/^notAfter=//p')" || root_end=""
fi
# An empty string would parse as today's midnight, so only a real date counts.
root_not_after=""
[[ -n "$root_end" ]] && { root_not_after="$(date -d "$root_end" +%s 2>/dev/null)" || root_not_after=""; }
if [[ "$root_not_after" =~ ^[0-9]+$ ]] && {
    root_dir="$state_repo/metrics"
    mkdir -p "$root_dir" && chmod 0755 "$root_dir" &&
        printf '%s\n' \
            '# HELP hyhome_openbao_root_not_after_seconds notAfter of the root CA the OpenBao server trusts.' \
            '# TYPE hyhome_openbao_root_not_after_seconds gauge' \
            "hyhome_openbao_root_not_after_seconds $root_not_after" >"$root_dir/.hyhome_openbao_root.tmp" &&
        chmod 0644 "$root_dir/.hyhome_openbao_root.tmp" &&
        mv -f "$root_dir/.hyhome_openbao_root.tmp" "$root_dir/hyhome_openbao_root.prom"
} 2>/dev/null; then
    :
else
    echo "OpenBao root expiry metric was not written; backup status unchanged" >&2
fi

# Only a clean run, offsite included, records its time; HyhomeBackupStale
# alerts on every other end, including a timeout that kills this script.
# node-exporter reads the directory read-only and ignores the
# temporary name.
if (( status == 0 )); then
    metrics_dir="$state_repo/metrics"
    metrics_tmp="$metrics_dir/.hyhome_backup.tmp"
    if mkdir -p "$metrics_dir" && chmod 0755 "$metrics_dir" &&
        printf '%s\n' \
            '# HELP hyhome_backup_last_success_timestamp_seconds End of the last hyhome-backup run that exited 0.' \
            '# TYPE hyhome_backup_last_success_timestamp_seconds gauge' \
            "hyhome_backup_last_success_timestamp_seconds $(date +%s)" >"$metrics_tmp" &&
        chmod 0644 "$metrics_tmp" &&
        mv -f "$metrics_tmp" "$metrics_dir/hyhome_backup.prom"; then
        :
    else
        echo "backup succeeded but its success timestamp was not written" >&2
        status=1
    fi
fi
exit "$status"
