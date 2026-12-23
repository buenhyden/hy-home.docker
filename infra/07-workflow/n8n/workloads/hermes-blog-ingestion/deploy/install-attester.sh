#!/usr/bin/env bash
# Install the pinned attester release of buenhyden/hermes-producer-plugin and
# start its timer. The systemd units come from merged origin/main of this
# repository. To move to another release, change the three values below together;
# SHA256 is the line of hermes-attester-<tag>.tar in the release's SHA256SUMS.
# Run from the operator checkout:  sudo bash deploy/install-attester.sh [python]
# The unit's required /etc/hermes-attester/environment is written here from
# DEFAULT_URL in the repository .env; nothing goes to shell rc files.
# Rollback: RUN-0053, Attester deployment step 7. It uses the "rollback" lines
# printed below; releases are immutable and stay installed.
set -euo pipefail
TAG=v0.5.0
COMMIT=8cbbcc4fda227ccec63e883d49e728d64992d698
SHA256=942d7e73e4d79c650253d5a372af12cd840a2b0ff99774bb9718266b8f571dea

[[ $EUID -eq 0 && -n "${SUDO_USER:-}" ]] || { echo "run with sudo from your user" >&2; exit 1; }
as_user() { runuser -u "$SUDO_USER" -- "$@"; }

# Keep the archive at $1 only if it has the pinned bytes and names the pinned
# commit. Nothing from it runs before that.
fetch_release() {
  local url=https://github.com/buenhyden/hermes-producer-plugin/releases/download
  # Root writes the file, so no user process can change it after the check.
  as_user curl -q --fail --silent --show-error --location --proto '=https' \
    --max-time 120 --max-filesize 10000000 \
    "$url/$TAG/hermes-attester-$TAG.tar" | cat > "$1" || { rm -f "$1"; return 1; }
  if ! echo "$SHA256  $1" | sha256sum --check --status \
    || [[ "$(git get-tar-commit-id < "$1")" != "$COMMIT" ]]; then
    rm -f "$1"
    echo "release $TAG does not match its pin; nothing was installed" >&2
    return 1
  fi
}

PYTHON=${1:-/usr/bin/python3.12}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(as_user git -C "$HERE" rev-parse --show-toplevel)
WL=infra/07-workflow/n8n/workloads/hermes-blog-ingestion

as_user git -C "$REPO" fetch --quiet origin
UNITS=$(as_user git -C "$REPO" rev-parse origin/main)
echo "release: $TAG $COMMIT"
echo "units: $UNITS"

# Site values, read as data from .env (never sourced).
SITE=$(sed -n 's/^DEFAULT_URL=//p' "$REPO/.env" | tail -1 | tr -d "\"'")
[[ "$SITE" =~ ^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$ ]] || { echo "DEFAULT_URL missing or invalid in $REPO/.env" >&2; exit 1; }

# Root-owned archives in a root-only directory, as install.py requires. The
# installer comes from the pinned release. The units come from the merged commit
# in the operator's Git and are not covered by the pin.
umask 077
TAR=/root/hermes-attester-$COMMIT.tar
fetch_release "$TAR"
STAGE=$(mktemp -d /root/hermes-attester-stage.XXXXXX)
trap 'rm -rf "$STAGE"' EXIT
tar -xf "$TAR" -C "$STAGE" producer/attester/install.py
UNIT_FILES=("$WL/deploy/hermes-attester.service" "$WL/deploy/hermes-attester.timer")
mkdir "$STAGE/units"
as_user git -C "$REPO" archive --format=tar "$UNITS" -- "${UNIT_FILES[@]}" \
  | tar -xf - -C "$STAGE/units" "${UNIT_FILES[@]}"

PREVIOUS=$(readlink /opt/hermes-attester/current || true)
RELEASE=/opt/hermes-attester/releases/$COMMIT
[[ -d "$RELEASE" ]] || RELEASE=$(python3 -I "$STAGE/producer/attester/install.py" --role attester --archive "$TAR" --python "$PYTHON")
echo "installed: $RELEASE"

# What a rollback needs. When this version was installed before, `current` may
# already name it, and only the output of the first run has the one before it.
if [[ "$PREVIOUS" == "$RELEASE" ]]; then
  echo "rollback release: see the output of the first run of this version"
else
  echo "rollback release: ${PREVIOUS:-none}"
fi
OLD_UNITS=$(mktemp -d /root/hermes-attester-units.XXXXXX)
for unit in hermes-attester.service hermes-attester.timer; do
  [[ ! -f "/etc/systemd/system/$unit" ]] || cp -p "/etc/systemd/system/$unit" "$OLD_UNITS/"
done
echo "rollback units: $OLD_UNITS"

printf 'HERMES_GATEWAY_URL=https://blog-export.%s\nHERMES_INTERNAL_ZONE=%s\n' "$SITE" "$SITE" \
  > "$STAGE/environment"
echo "environment: $(tr '\n' ' ' < "$STAGE/environment")"
# The service account owns the directory, so root only places a finished file.
install -o root -g root -m 0644 "$STAGE/environment" /etc/hermes-attester/environment

install -o root -g root -m 0644 "${UNIT_FILES[@]/#/$STAGE/units/}" /etc/systemd/system/
systemctl daemon-reload

# Starting a unit that is already running waits for the old run, whose result
# says nothing about this release. Wait for it to end before the switch.
while [[ "$(systemctl is-active hermes-attester.service)" == activating ]]; do
  echo "waiting for the current run to end"
  sleep 5
done
ln -sfn "$RELEASE" /opt/hermes-attester/current

# One manual run first. On failure the timer is stopped so a broken release or
# environment never keeps running.
if systemctl start hermes-attester.service; then
  journalctl -u hermes-attester.service -n 3 --no-pager -o cat
  systemctl enable --now hermes-attester.timer
  systemctl list-timers hermes-attester.timer --no-pager
else
  journalctl -u hermes-attester.service -n 20 --no-pager -o cat
  systemctl disable --now hermes-attester.timer || true
  echo "manual run failed: timer stopped; use the rollback lines above" >&2
  exit 1
fi
