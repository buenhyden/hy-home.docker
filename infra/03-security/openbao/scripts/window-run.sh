#!/usr/bin/env bash
# RUN-0105 window driver: the snapshot, restore and TLS battery window (no server upgrade) in
# order, through the bootstrap's hash-checked script copies. Run it from the approved commit:
#   p01_run <approved commit> infra/03-security/openbao/scripts/window-run.sh <approved commit> [start step]
# It reads no secret value. Shares and operator tokens go only to the hidden /dev/tty
# prompts of owner-window.sh, and sudo asks for its own password. Every step must exit 0;
# the first failure stops the driver and prints the RUN-0105 abort rules. Nothing is
# retried. Start steps: prep w0 boot w1 sweep w1c silence writers w3 w3b w3a resume agent
# probes w6 w7 alerts finish. "writers" stops the hy-home.k8s OpenBao writers and "resume"
# starts them again; both run with the operator's kubectl access.
set +x
set -uo pipefail
umask 077

# Owner inputs. operator_tools, issuance_journal and agent_volume default to the retired Spec task
# 2026-11-24 W0 record; the two paths below are new per window. Export a variable before
# p01_run only to change it, and record the W3 path in the current Task afterwards.
operator_tools=${operator_tools:-/home/hyunyoun/.local/share/hy-home-openbao-tools}
issuance_journal=${issuance_journal:-/home/hyunyoun/.local/share/hy-home-openbao-journal}
agent_volume=${agent_volume:-hy-home-infra_openbao-agent-data}
# On a resume the values prep recorded win, except a new W3 path.
w3_dir_given=${P01_W3_DIR:-}
P01_W3_DIR=${P01_W3_DIR:-/home/hyunyoun/storage/ops-snapshots/openbao-p01-$(date +%Y%m%d)}
P01_EVIDENCE_DIR=${P01_EVIDENCE_DIR:-$HOME/p01-evidence/$(date +%Y%m%d)-openbao-window}
# The approval reference for this window and its cluster stop, as recorded in the Task.
P01_WINDOW_APPROVAL=${P01_WINDOW_APPROVAL:-}
RESTORE_TARGET_SECONDS=1800   # owner, 2026-12-21: w3a start to RESTORE_ACCEPTED
P01_RETIRE_TOKEN=${P01_RETIRE_TOKEN:-}   # optional: a leftover p01-operator.token to retire in W0

# Facts this window was reviewed against (RUN-0105).
HOME_ROOT=/home/hyunyoun/data/hy-home.docker
IMAGE=sha256:240e4a8870b2732eb24c3851611f3c5bda296e25ae4521691023f169afbdf8fa
VERSION=2.7.3+hyhome.go1.27.4.net0.62.0.r1
ES_COUNT=8   # k8s-writers.sh pins the same number; a test keeps them equal
CLUSTER_ID=51fbfa38-a715-7dca-629f-3f07233749f4
RAFT_ID=2064/115612005
SILENCE='alertname=~"OpenBao(Sealed|MetricsScrapeFailing|AgentMetricsScrapeFailing|AgentAuthFailure)"'
STEPS=(prep w0 boot w1 sweep w1c silence writers w3 w3b w3a resume agent probes w6 w7 alerts finish)
CURRENT=start

usage() { echo "usage: $0 <40-hex approved commit> [${STEPS[*]}]" >&2; exit 2; }
[ "$#" -ge 1 ] || usage
[ "$#" -le 2 ] || usage
C=$1
START=${2:-prep}
case "$C" in *[!0-9a-f]*) usage ;; esac
[ "${#C}" = 40 ] || usage
start_index=-1
for i in "${!STEPS[@]}"; do [ "${STEPS[i]}" = "$START" ] && start_index=$i; done
[ "$start_index" -ge 0 ] || usage
: "${XDG_RUNTIME_DIR:?}"
STATE="$XDG_RUNTIME_DIR/p01-window-run.state"   # T0, silence ID and audit size; no secret
export P01_EXPECTED_ES="$XDG_RUNTIME_DIR/p01-expected-es.json"   # names only, written and confirmed in w0
# The clean window shell has neither: kubectl is a root-owned link in /usr/local/bin, and as a
# k3s link it reads the root-only server file unless KUBECONFIG names the operator's own.
export PATH="$PATH:/usr/local/bin" KUBECONFIG="${KUBECONFIG:-$HOME/.kube/config}"
unset COMPOSE_FILE DOCKER_HOST DOCKER_CONTEXT DOCKER_CONFIG
cd "$HOME_ROOT" || exit 1

# The RUN-0085 Reviewed Script Runner, verbatim; a test keeps the two equal.
p01_git() {
  /usr/bin/env -i PATH=/usr/bin:/bin GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_NO_REPLACE_OBJECTS=1 \
    /usr/bin/git --git-dir=/home/hyunyoun/data/hy-home.docker/.git "$@"
}
p01_run() {  # p01_run <40자리 commit> <저장소 경로> <인자…>
  local h=/home/hyunyoun/data/hy-home.docker c b f r
  unset LD_PRELOAD LD_LIBRARY_PATH PYTHONHOME PYTHONPATH BASH_ENV ENV
  case "$1" in *[!0-9a-f]*) return 1 ;; esac; [ "${#1}" = 40 ] || return 1
  [ "$h" = "$(/usr/bin/realpath -e -- "$h")" ] && [ ! -L "$h/.git" ] &&
    [ "$(/usr/bin/stat -c '%d:%i:%u' -- "$h" "$h/.git" | /usr/bin/paste -sd ' ')" = '64512:4338469:1000 64512:4338470:1000' ] &&
    [ "$(/usr/bin/stat -c '%u:%a' -- "${XDG_RUNTIME_DIR:?}")" = "$(/usr/bin/id -u):700" ] &&
    [ "$(/usr/bin/findmnt -n -T "$XDG_RUNTIME_DIR" -o FSTYPE)" = tmpfs ] || return 1
  c="$(p01_git rev-parse --verify "$1^{commit}")" && [ "$c" = "$1" ] || return 1
  b="$(p01_git rev-parse --verify "$1:$2")" || return 1
  f="$(umask 077; /usr/bin/mktemp "$XDG_RUNTIME_DIR/p01-run.XXXXXX")" || return 1
  # Re-hash the copy: a changed blob behind the same tree entry does not run.
  p01_git show --no-textconv "$1:$2" >"$f" && [ -s "$f" ] &&
    [ "$(p01_git hash-object --no-filters -- "$f")" = "$b" ] &&
    /usr/bin/bash "$f" "${@:3}"; r=$?
  /usr/bin/rm -f -- "$f"; return "$r"
}

say() { printf '\n=== %s: %s ===\n' "$CURRENT" "$*"; }
note() { printf '%s=%q\n' "$1" "$2" >>"$STATE"; }
ask() {
  local answer
  read -rp "$1 [yes/no] " answer </dev/tty
  [ "$answer" = yes ]
}
abort_help() {
  cat >&2 <<HELP

STOPPED at $CURRENT. Do not rerun a step that ended in exit 2 (INDETERMINATE).
RUN-0105 "Abort and Cleanup Rules" decide what follows:
  - K8s writers, if "writers" ran and "resume" did not: after the window record is loaded (below),
                   PATH="\$PATH:/usr/local/bin" KUBECONFIG="\$HOME/.kube/config" P01_K8S_STATE="\$P01_K8S_STATE" \\
                     bash "\$P01_SCRIPT_DIR/k8s-writers.sh" restore   (expect WRITERS_RESTORED)
  - backup timer:  sudo systemctl start hyhome-backup.timer
  - silence:       record ALERTS, then docker exec alertmanager amtool --alertmanager.url=http://127.0.0.1:9093 silence expire ${SILENCE_ID:-<id>}
  - in your shell: . "\$XDG_RUNTIME_DIR/p01-window.vars"   (sets P01_SCRIPT_DIR and the window paths)
  - root, if W1 ran: follow the runbook (unsealed: token w7, check-token w7, revoke-root after the
                   p01-op-proof OIDC check; W1 exit 2 or sealed: attempt cancel and cleanup --discard-root)
  - then:          bash "\$P01_SCRIPT_DIR/owner-window.sh" evidence "$P01_EVIDENCE_DIR"; ... cleanup (runbook options)
  - Agent stopped in W3, server unsealed (record it as down otherwise):
                   issuer_commit=$C operator_tools=$operator_tools agent_volume=$agent_volume \\
                     issuance_journal=$issuance_journal bash "\$P01_SCRIPT_DIR/owner-window.sh" agent-restart
After fixing a cause that left no effect, resume with: p01_run $C infra/03-security/openbao/scripts/window-run.sh $C <step>
To leave the window early once "writers" has run, start at "resume": it starts the writers and the
Agent again, then finishes with the root revocation. A second try of w3 needs a new directory:
export P01_W3_DIR=<new path> first.
HELP
}
die() {
  printf '\nSTOP: %s\n' "$*" >&2
  abort_help
  exit 1
}
trap 'die "interrupted"' INT TERM HUP
run() { "$@" || die "exit $? from: $*"; }
ow() {
  [ -n "${P01_SCRIPT_DIR:-}" ] || die "P01_SCRIPT_DIR unset: run the boot step first"
  bash "$P01_SCRIPT_DIR/owner-window.sh" "$@"
}
minutes() { echo $(( ($(date +%s) - T0) / 60 )); }
before() { [ "$(minutes)" -lt "$1" ] || die "T+$1 passed before $2 started"; }
server() { docker exec openbao bao status -format=json 2>/dev/null | jq -r "$1"; }
prom() { docker exec prometheus wget -qO- "http://127.0.0.1:9090/api/v1/query?query=$1"; }
agent_healthy() {
  local h
  for _ in $(seq 1 24); do
    h="$(docker inspect -f '{{.State.Health.Status}}' openbao-agent 2>/dev/null)"
    [ "$h" = healthy ] && return 0
    sleep 5
  done
  return 1
}
targets_up() {
  # up{job=~"openbao.*"}; both jobs must read 1 within two minutes.
  for _ in $(seq 1 24); do
    [ "$(prom 'up%7Bjob%3D~%22openbao.%2A%22%7D' | jq '[.data.result[] | select(.value[1] == "1")] | length')" = 2 ] && return 0
    sleep 5
  done
  return 1
}
audit_size() { docker exec openbao stat -c %s /openbao/audit/audit.json; }

step_prep() {
  say "1. checkout, backup timer, issuer helper"
  local dirty
  [ -n "$P01_WINDOW_APPROVAL" ] || die "export P01_WINDOW_APPROVAL (the approval reference recorded in the Task)"
  command -v kubectl >/dev/null || die "kubectl is not on this shell's PATH"
  # w3 creates it after the writers stop, so a bad path must show up now.
  [ ! -e "$P01_W3_DIR" ] && [ -w "$(dirname -- "$P01_W3_DIR")" ] || die "snapshot path $P01_W3_DIR exists or its parent is not writable"
  note P01_WINDOW_APPROVAL "$P01_WINDOW_APPROVAL"
  note P01_W3_DIR "$P01_W3_DIR"
  note P01_EVIDENCE_DIR "$P01_EVIDENCE_DIR"
  dirty="$(p01_git --work-tree="$HOME_ROOT" status --porcelain)" || die "git status failed"
  [ -z "$dirty" ] || die "checkout is not clean"
  [ "$(p01_git rev-parse HEAD)" = "$C" ] || die "checkout HEAD is not $C"
  [ ! -e docker-compose.override.yml ] || die "docker-compose.override.yml present"
  # Stop the timer first so no run starts after the check. A oneshot backup reads
  # "activating" while it runs and "failed" after a failed run; only those block.
  run sudo systemctl stop hyhome-backup.timer
  [ "$(systemctl is-active hyhome-backup.timer)" = inactive ] || die "backup timer still active"
  case "$(systemctl is-active hyhome-backup.service)" in
    activating | active | reloading) die "a backup run is in progress; wait for it" ;;
  esac
  if [ ! -f "$operator_tools/$C/issue-renderer-secret-id.sh" ]; then
    run p01_run "$C" infra/03-security/openbao/scripts/install-renderer-issuer.sh "$HOME_ROOT" "$C" "$operator_tools/$C"
  fi
  [ -z "$P01_RETIRE_TOKEN" ] || run p01_run "$C" infra/03-security/openbao/scripts/owner-window.sh retire-token "$P01_RETIRE_TOKEN"
}

step_w0() {
  say "2. W0 preflight"
  local tls image
  tls="$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/openbao/tls/ca.pem"}}{{.Source}}{{end}}{{end}}' openbao)"
  image="$(sed -n 's/^    image: //p' infra/03-security/openbao/docker-compose.yml | sort -u)"
  [ "$(printf '%s\n' "$image" | wc -l)" = 1 ] || die "expected one pinned OpenBao image"
  run sh infra/03-security/openbao/scripts/check-tls-material.sh "${tls%/ca.pem}" "$image"
  run bash infra/03-security/openbao/scripts/owner-window.sh preflight
  ask "preflight: R2 stored bytes plus 1.05x the snapshot stay under 7,500,000,000?" || die "R2 headroom not confirmed"
  [ "$(docker inspect -f '{{.Image}}' openbao)" = "$IMAGE" ] || die "openbao does not run the reviewed image"
  [ "$(server .sealed)" = false ] || die "server is sealed"
  [ "$(server .version)" = "$VERSION" ] || die "server is not $VERSION"
  [ "$(server .cluster_id)" = "$CLUSTER_ID" ] || die "cluster ID is not $CLUSTER_ID"
  [ "$(docker exec openbao /bin/stat -c '%d/%i' /openbao/data)" = "$RAFT_ID" ] || die "Raft mount is not $RAFT_ID"
  agent_healthy || die "openbao-agent is not healthy"
  local shm
  shm="$(findmnt -n -o FSTYPE,OPTIONS /dev/shm)" || die "/dev/shm not mounted"
  case "$shm" in tmpfs\ *) ;; *) die "/dev/shm is not a tmpfs" ;; esac
  case ",${shm#* }," in *,noexec,*) die "/dev/shm is noexec" ;; esac
  [ "$(docker inspect -f '{{.Image}}' traefik)" = "$(docker image inspect -f '{{.Id}}' "$(docker compose --profile core config --images traefik)")" ] ||
    die "traefik does not run its Compose pin"
  docker exec traefik test -f /openbao-ca/ca.pem || die "traefik lacks /openbao-ca/ca.pem"
  docker inspect -f '{{range .Mounts}}{{.Destination}} {{end}}' prometheus | grep -q /etc/prometheus/openbao-ca.pem ||
    die "prometheus lacks the OpenBao CA mount"
  # W0 needs a passing last backup; W2 is skipped only while its snapshot token still works.
  [ "$(systemctl show hyhome-backup.service -p Result --value)" = success ] || die "the last HOME backup failed (RUN-0105 W0)"
  local journal
  journal="$(journalctl -u hyhome-backup.service --since '-1 day' --no-pager)" || die "backup journal unreadable"
  [ -n "$journal" ] || die "no backup journal for the last day"
  ! grep -qi 'snapshot token' <<<"$journal" ||
    die "the last backup reported a snapshot token problem: W2 is needed, which this driver does not run"
  # The operator reviews the live set; k8s-writers.sh then requires exactly this file and count.
  p01_run "$C" infra/03-security/openbao/scripts/k8s-writers.sh discover |
    jq -s '.[0] | map({namespace, name, store: {kind: .store.kind, name: .store.name}})' >"$P01_EXPECTED_ES" || die "ExternalSecret discovery failed"
  jq -r '.[] | "\(.namespace)/\(.name)"' "$P01_EXPECTED_ES"
  [ "$(jq length "$P01_EXPECTED_ES")" = "$ES_COUNT" ] || die "the cluster does not hold the reviewed $ES_COUNT ExternalSecrets"
  ask "are these exactly the intended ExternalSecrets, and may their controllers stop for this window?" || die "ExternalSecret set not accepted"
  T0=$(date +%s)
  note T0 "$T0"
  echo "T0 $(date -d "@$T0" '+%F %T %Z'): T+15 W1 done, T+45 W3b, T+55 W3a"
}

step_boot() {
  say "3a. W1 source bootstrap"
  run p01_run "$C" infra/03-security/openbao/scripts/p01-bootstrap.sh "$C"
}

step_w1() {
  say "3b. W1 root ceremony"
  echo "OpenBao UI: sign in with OIDC, Copy token, and stay signed in."
  run ow token w1
  local checked
  checked="$(ow check-token w1)" || die "check-token w1 failed"
  printf '%s\n' "$checked"
  grep -q '"started":false' <<<"$checked" || die "a generate-root attempt is already open"
  run ow w1
}

step_sweep() {
  say "3c. previous root sweep and audit/mount list"
  run ow root-sweep
  run ow audit-list
  ask "the audit, secrets and auth lists above hold nothing the isolated restore cannot open?" ||
    die "W3a gate: review the HOME audit and mount list"
  before 15 "W1c"
}

step_w1c() {
  say "4. W1c renderer policy and token roles"
  run ow roles-plan
  run ow roles-diff
  ask "accept every difference shown above (record it in the current Task)?" || die "W1c differences not accepted"
  run ow roles-apply
  agent_healthy || die "openbao-agent unhealthy after W1c"
}

step_silence() {
  say "5. W2 skipped; Alertmanager silence for the expected OpenBao alerts"
  SILENCE_ID="$(docker exec alertmanager amtool --alertmanager.url=http://127.0.0.1:9093 silence add "$SILENCE" \
    --duration="$((120 - $(minutes)))m" --comment="RUN-0105 window" --author=buenhyden)" || die "silence not created"
  note SILENCE_ID "$SILENCE_ID"
  echo "silence $SILENCE_ID"
}

step_writers() {
  say "5b. hy-home.k8s writers stopped (Argo CD controllers, then External Secrets)"
  run env P01_K8S_WINDOW_APPROVED="$P01_WINDOW_APPROVAL" P01_ES_SET_APPROVAL="$P01_WINDOW_APPROVAL" \
    bash "$P01_SCRIPT_DIR/k8s-writers.sh" stop
}

step_w3() {
  say "6. W3 Agent stopped and snapshot into $P01_W3_DIR"
  # The writer check inside "ow w3" needs the state that "writers" recorded.
  [ -n "${P01_K8S_STATE:-}" ] || die "P01_K8S_STATE unset: run the writers step first"
  echo "W3a HOME read token: sign in again now; no new login from here until W3a ends."
  run ow token w3a
  run docker stop openbao-agent
  run ow lease-start
  note SNAPSHOT_START "$(date +%s)"
  run ow w3 "$P01_W3_DIR" "$VERSION"
  run ow lease-bind
}

step_w3b() {
  say "7. W3b R2 artifact custody"
  before 45 "W3b"
  run ow w3b
}

step_w3a() {
  say "8. W3a isolated semantic restore"
  before 55 "W3a"
  run env issuer_commit="$C" operator_tools="$operator_tools" bash "$P01_SCRIPT_DIR/owner-window.sh" w3a-inputs
  local start end
  start=$(date +%s)
  run ow w3a
  end=$(date +%s)
  note RESTORE_SECONDS "$((end - start))"
  note SNAPSHOT_TO_RESTORE_SECONDS "$((end - SNAPSHOT_START))"
  echo "restore: $((end - start)) s from w3a start (target $RESTORE_TARGET_SECONDS), $((end - SNAPSHOT_START)) s from snapshot start"
  [ "$((end - start))" -le "$RESTORE_TARGET_SECONDS" ] || echo "restore target MISSED: record it; the restore itself is accepted"
}

step_resume() {
  say "9. hy-home.k8s writers started again and the ESO gate"
  local k8s=(env P01_K8S_STATE="${P01_K8S_STATE:?}" P01_ES_SET_APPROVAL="$P01_WINDOW_APPROVAL" bash "$P01_SCRIPT_DIR/k8s-writers.sh") target
  local rc=0
  if [ -e "$P01_K8S_STATE/restored" ]; then
    # A rerun keeps the first finish time, so refreshes already forced still count.
    "${k8s[@]}" finish-wait || rc=$?
  else
    "${k8s[@]}" finish || rc=$?
  fi
  [ "$rc" != 0 ] || return 0
  [ -e "$P01_K8S_STATE/restored" ] || die "K8s writers were not restored"
  [ "$rc" != 3 ] || die "the ESO gate could not read the cluster API; the writers are back"
  # External Secrets keeps a target it refreshed less than its interval ago, so the first
  # gate can fail on refresh time alone.
  ask "writers are back but the gate failed. Force one refresh of every ExternalSecret listed in W0?" ||
    die "ESO gate not passed: investigate (RUN-0105 Forced Refresh Fallback)"
  while read -r target; do
    if [ -e "$P01_K8S_STATE/refreshed-${target%%/*}-${target#*/}" ]; then
      echo "$target: already asked once, not asked again (its own hourly refresh follows)"
      continue
    fi
    run env P01_FORCE_REFRESH_APPROVAL="$P01_WINDOW_APPROVAL" "${k8s[@]}" force-refresh "${target%%/*}" "${target#*/}" </dev/null
  done < <(jq -r '.[] | "\(.namespace)/\(.name)"' "$P01_EXPECTED_ES")
  run "${k8s[@]}" finish-wait
}

step_agent() {
  say "10. Agent SecretID reissue and restart"
  echo "agent-restart asks for a fresh OIDC operator credential."
  run env issuer_commit="$C" operator_tools="$operator_tools" agent_volume="$agent_volume" \
    issuance_journal="$issuance_journal" bash "$P01_SCRIPT_DIR/owner-window.sh" agent-restart
  agent_healthy || die "openbao-agent unhealthy after agent-restart"
  targets_up || die "up{job=~\"openbao.*\"} is not 1 for both jobs"
}

step_probes() {
  say "11a. SPEC-0003 W8 battery (about two minutes)"
  # A failed probe is a result to record, not a reason to keep the root: go on to W7.
  local bad=""
  bash "$P01_SCRIPT_DIR/native-tls-probes.sh" tls || bad="$bad tls"
  bash "$P01_SCRIPT_DIR/native-tls-probes.sh" audit-failure || bad="$bad audit-failure"
  ow snapshot-probe || bad="$bad snapshot-probe"
  ow hmac-probe || bad="$bad hmac-probe"
  note PROBES_FAILED "${bad:- none}"
  [ -z "$bad" ] || echo "PROBES FAILED:$bad (record them; the window continues to the root revocation)"
}

step_w6() {
  say "11b. W6 audit device"
  [ "$(docker exec openbao stat -c '%a %u %g' /openbao/audit/audit.json)" = "600 100 1000" ] || die "audit.json is not 0600 100:1000"
  docker exec openbao stat -c 'audit.json device/inode %d/%i' /openbao/audit/audit.json
  AUDIT_SIZE="$(audit_size)" || die "audit.json unreadable"
  note AUDIT_SIZE "$AUDIT_SIZE"
  echo "audit.json size $AUDIT_SIZE"
}

step_w7() {
  say "12. W7 post check and root revocation"
  local firing
  agent_healthy || die "openbao-agent unhealthy (its health check covers every rendered template)"
  targets_up || die "openbao targets are not up"
  firing="$(prom 'ALERTS%7Balertname%3D~%22OpenBao.%2A%22%2Calertstate%3D%22firing%22%7D')" || die "Prometheus alert query failed"
  jq -r '.data.result[].metric.alertname' <<<"$firing" || die "Prometheus alert answer unreadable"
  ask "no unexpected OpenBao alert is firing (list above)?" || die "alerts need review before root revocation"
  echo "Sign in with OIDC once more for the W7 credential."
  run ow token w7
  run ow check-token w7
  [ -n "${AUDIT_SIZE:-}" ] || die "no W6 audit size: run w6 first"
  [ "$(audit_size)" -gt "$AUDIT_SIZE" ] || die "audit.json did not grow after an audited request"
  run ow revoke-root
}

step_alerts() {
  say "13a. record window alerts, then expire the silence"
  local seen
  mkdir -p "$P01_EVIDENCE_DIR" || die "no evidence directory"
  seen="$(prom "max_over_time(ALERTS%7Balertname%3D~%22OpenBao.%2A%22%7D%5B$(( $(minutes) + 5 ))m%5D)")" ||
    die "Prometheus alert query failed; the silence stays until the alerts are recorded"
  jq -r '.data.result[].metric | "\(.alertname) \(.alertstate)"' <<<"$seen" | sort -u >"$P01_EVIDENCE_DIR/window-alerts.txt" ||
    die "alert answer unreadable"
  cat "$P01_EVIDENCE_DIR/window-alerts.txt"
  [ -n "${SILENCE_ID:-}" ] || die "no silence ID recorded"
  run docker exec alertmanager amtool --alertmanager.url=http://127.0.0.1:9093 silence expire "$SILENCE_ID"
}

step_finish() {
  say "13b. evidence, cleanup, backup timer"
  mkdir -p "$P01_EVIDENCE_DIR" || die "no evidence directory"
  run ow evidence "$P01_EVIDENCE_DIR"
  # The contract, lease and receipts; the bundle is a repository copy and stays behind.
  # A window left before lease-start has none.
  [ -z "${P01_INPUTS:-}" ] || mkdir -p "$P01_EVIDENCE_DIR/inputs" || die "no evidence inputs directory"
  [ -z "${P01_INPUTS:-}" ] || for f in "$P01_INPUTS"/*.json "$P01_INPUTS"/w3a-accepted; do
    [ ! -f "$f" ] || run cp -p "$f" "$P01_EVIDENCE_DIR/inputs/"
  done
  run ow cleanup
  run sudo systemctl start hyhome-backup.timer
  echo "restore seconds: ${RESTORE_SECONDS:-unrecorded} (target $RESTORE_TARGET_SECONDS); from snapshot start: ${SNAPSHOT_TO_RESTORE_SECONDS:-unrecorded}"
  echo "probes failed:${PROBES_FAILED:- not run}"
  rm -f "$STATE" "$P01_EXPECTED_ES"
  echo "Window finished. Record the status lines, P01_SNAPSHOT_DIRECTORY=$P01_W3_DIR and $P01_EVIDENCE_DIR in the current Task."
}

if [ "$START" != prep ]; then
  [ -f "$STATE" ] || die "no $STATE: start from prep"
  [ -z "$w3_dir_given" ] || note P01_W3_DIR "$w3_dir_given"
else
  : >"$STATE"
fi
for step in "${STEPS[@]:start_index}"; do
  CURRENT=$step
  # Reload at top level before every step: declare -p lines sourced inside a function would
  # be local, and each owner-window.sh call can add paths to these files.
  # shellcheck disable=SC1090
  . "$STATE"
  # Until W0's preflight clears it, the record may still hold a previous window's paths.
  if [ "$step" != prep ] && [ "$step" != w0 ] && [ -f "$XDG_RUNTIME_DIR/p01-window.vars" ]; then
    # shellcheck disable=SC1091
    . "$XDG_RUNTIME_DIR/p01-window.vars"
  fi
  "step_$step"
done
