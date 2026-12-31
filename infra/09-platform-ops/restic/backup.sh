#!/bin/sh
# Restic entrypoint for the local repositories.
#   state: allowlisted data-disk trees, consistent exports and the pgBackRest
#          repository                                        -> BACKUP_STATE_REPO_DIR
#   host:  secrets/ and .env on the system disk              -> BACKUP_HOST_REPO_DIR
#   library: files the owner gives the LLM Wiki; never copied to R2 (POL-0021-R53)
#                                                            -> BACKUP_STATE_REPO_DIR
# Usage: backup.sh {snapshots|init|backup|library|check|forget-prune|trim <YYYY-MM-DD>|cmd <state|host|library> <restic args...>}
set -eu

# The daily backup and check, the trim that is paired with R2, and offsite.sh use
# these two sets only.
SETS="state host"
LOCAL_SETS="$SETS library"
SETS_DIR=/opt/hyhome/sets

repo_for() {
    case "$1" in
        state | host | library) printf '/repo/%s' "$1" ;;
        *) echo "unknown set: $1" >&2; exit 64 ;;
    esac
}

initialized() {
    RESTIC_REPOSITORY="$(repo_for "$1")" restic cat config >/dev/null 2>&1
}

require_initialized() {
    if ! initialized "$1"; then
        echo "repository '$1' is not initialized; run: backup.sh init" >&2
        exit 65
    fi
}

# Snapshots older than $1 (a UTC date, YYYY-MM-DD), one "id time host tags" line
# each; a date after today is refused. The
# newest snapshot of every host/tag set and every RUN-0105 OpenBao artifact
# (tag hy-home-openbao-w3) are never selected.
trim_list() {
    json="$(restic snapshots --no-lock --json)" || { echo "snapshot listing failed" >&2; exit 65; }
    printf '%s' "$json" | jq -r --arg before "$1" '
        if $before > (now | strftime("%Y-%m-%d")) then error("trim date is in the future") else . end
        | group_by([.hostname, ((.tags // []) | join(","))])
        | map(sort_by(.time) | .[:-1]) | add // []
        | map(select(.time < $before and ((.tags // []) | index("hy-home-openbao-w3") | not)))
        | sort_by(.time) | .[] | "\(.id) \(.time) \(.hostname) \((.tags // []) | join(","))"' ||
        { echo "trim list failed" >&2; exit 64; }
}

# trim needs a date and the matching confirmation; without it, only the list.
trim_gate() {
    case "${1:-}" in
        [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]) ;;
        *) echo "trim needs a date: trim YYYY-MM-DD" >&2; exit 64 ;;
    esac
}

action="${1:-snapshots}"
[ "$#" -gt 0 ] && shift


case "$action" in
    snapshots)
        for set in $LOCAL_SETS; do
            if initialized "$set"; then
                RESTIC_REPOSITORY="$(repo_for "$set")" restic snapshots --compact
            else
                echo "repository '$set' is not initialized"
            fi
        done
        ;;
    init)
        # Never re-initialize: an existing repository keeps its key and data.
        for set in $LOCAL_SETS; do
            if initialized "$set"; then
                echo "repository '$set' already initialized; skipped"
            else
                RESTIC_REPOSITORY="$(repo_for "$set")" restic init
            fi
        done
        ;;
    backup)
        for set in $SETS; do
            require_initialized "$set"
        done
        # state: only allowlisted file-safe trees plus the export staging;
        # host: the whole secrets/ and .env mount.
        list=/tmp/state-paths
        : >"$list"
        grep -v -e '^#' -e '^$' "$SETS_DIR/state-include.txt" | while read -r rel; do
            case "$rel" in /* | *..*) echo "invalid include: $rel" >&2; exit 64 ;; esac
            case "$rel" in
            *) src=/src/state/volumes/$rel ;;
            esac
            if [ -e "$src" ]; then
                printf '%s\n' "$src" >>"$list"
            else
                echo "include not present, skipped: $rel"
            fi
        done
        echo /src/state/exports >>"$list"
        echo /src/state/pgbackrest >>"$list"
        echo /src/state/dev-pgbackrest >>"$list"
        # WAL segments of mng-pg are 70 to 90 MB a day. hyhome-backup.sh sets this after
        # a backup that carries its own WAL; any other run keeps them.
        set --
        if [ "${HYHOME_MNG_WAL_IN_BACKUP:-}" = 1 ]; then
            set -- --exclude '/src/state/pgbackrest/archive/mng/*/[0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F]'
        fi
        RESTIC_REPOSITORY="$(repo_for state)" restic backup \
            --host hy-home --tag hyhome-state \
            --exclude-file "$SETS_DIR/state-exclude.txt" --exclude-caches "$@" \
            --files-from-verbatim "$list"
        RESTIC_REPOSITORY="$(repo_for host)" restic backup \
            --host hy-home --tag hyhome-host \
            --exclude-file "$SETS_DIR/host-exclude.txt" /src/host
        ;;
    library)
        # Its own step after the offsite copy. The limits run inside the container,
        # so that restic ends there, removes its lock and leaves the unit time.
        require_initialized library
        RESTIC_REPOSITORY="$(repo_for library)"
        export RESTIC_REPOSITORY
        timeout 3600 restic backup --host hy-home --tag hyhome-library /src/library
        timeout 1800 restic check
        ;;
    check)
        for set in $SETS; do
            require_initialized "$set"
            RESTIC_REPOSITORY="$(repo_for "$set")" restic check
        done
        ;;
    forget-prune)
        # Deletes snapshots and data. Runs only with an explicit, separately
        # approved confirmation (RUN-0021).
        if [ "${HYHOME_PRUNE_CONFIRM:-}" != "delete-old-snapshots" ]; then
            echo "forget-prune needs HYHOME_PRUNE_CONFIRM=delete-old-snapshots" >&2
            exit 64
        fi
        for set in $LOCAL_SETS; do
            require_initialized "$set"
            RESTIC_REPOSITORY="$(repo_for "$set")" restic forget --prune --group-by host,tags \
                --tag "hyhome-$set" --keep-daily 30 --keep-weekly 13 --keep-monthly 12
        done
        ;;
    trim)
        # Deletes local snapshots older than the date in both sets, then their
        # unused data. Owner-run, with the date repeated in the confirmation, and
        # paired with offsite.sh trim on the same date (RUN-0021 8.5).
        trim_gate "${1:-}"
        confirmed=false
        [ "${HYHOME_TRIM_CONFIRM:-}" = "delete-snapshots-before-$1" ] && confirmed=true
        status=0
        for set in $SETS; do
            require_initialized "$set"
            export RESTIC_REPOSITORY
            RESTIC_REPOSITORY="$(repo_for "$set")"
            list="$(trim_list "$1")"
            [ -z "$list" ] || printf '%s\n' "$list"
            echo "trim: $(printf '%s' "$list" | grep -c .) $set snapshots before $1"
            [ "$confirmed" = true ] || continue
            # shellcheck disable=SC2046 # one argument per snapshot ID.
            [ -z "$list" ] || restic forget $(printf '%s\n' "$list" | cut -d' ' -f1) || status=$?
            restic prune || status=$?
        done
        if [ "$confirmed" != true ]; then
            echo "listed only; to delete them set HYHOME_TRIM_CONFIRM=delete-snapshots-before-$1" >&2
            exit 64
        fi
        exit "$status"
        ;;
    cmd)
        set_name="${1:?cmd needs a set}"
        shift
        # Mutations go through their owned entrypoint, never generic cmd.
        case "${1:-}" in
            snapshots | stats | ls | cat | find | check | diff | dump | list | version) ;;
            *)
                echo "cmd runs read-only commands only; use the owned operation" >&2
                exit 64
                ;;
        esac
        RESTIC_REPOSITORY="$(repo_for "$set_name")" exec restic --no-lock "$@"
        ;;
    *)
        echo "unknown action: $action" >&2
        exit 64
        ;;
esac
