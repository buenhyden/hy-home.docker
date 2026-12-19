#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="$(git rev-parse --show-toplevel)"
cd "$BASE_DIR"

usage() {
  cat <<'EOF'
Usage: bash scripts/validation/validate-docker-compose.sh [--preflight]

Modes:
  default      CI-safe structural validation. May create temporary .env and
               dummy secret files, then remove files it created. Renders every
               declared profile and the named HOME selection, and fails when a
               selection publishes the same host port from multiple services.
  --preflight  Real local prerequisite check. Does not create .env, secret
               files, cert files, or dummy data.

Environment:
  HYHOME_COMPOSE_PROFILES  Space- or comma-separated profile names to validate
                           as one selection. When unset, the default mode
                           validates every profile Compose declares and
                           preflight uses `core`.
EOF
}

MODE="validate"
if [ "$#" -gt 1 ]; then
  usage >&2
  exit 2
fi
case "${1-}" in
"")
  ;;
--preflight)
  MODE="preflight"
  ;;
--help | -h)
  usage
  exit 0
  ;;
*)
  usage >&2
  exit 2
  ;;
esac

ok() {
  echo "[OK] $1"
}

warn() {
  echo "[WARN] $1"
}

fail() {
  echo "FAIL: $1"
  FAILED=1
}

check_file() {
  local path="$1"
  if [ -f "$path" ]; then
    ok "file exists: $path"
  else
    fail "missing file: $path"
  fi
}

check_dir() {
  local path="$1"
  if [ -z "$path" ]; then
    fail "required directory variable is empty"
    return
  fi
  if [ -d "$path" ]; then
    ok "dir exists: $path"
    if [ -w "$path" ]; then
      ok "dir writable: $path"
    else
      warn "dir is not writable by current user: $path"
    fi
  else
    fail "missing dir: $path"
  fi
}

is_optional_secret() {
  local path="$1"
  case "$path" in
  ./secrets/db/neo4j/neo4j_password.txt)
    return 0
    ;;
  *)
    return 1
    ;;
  esac
}

compose_secret_files() {
  docker compose "${PROFILE_ARGS[@]}" config 2>/dev/null |
    sed -nE 's/^[[:space:]]*file:[[:space:]]*//p' |
    sed -E 's/[[:space:]]+#.*$//; s/^["'"'"']|["'"'"']$//g' |
    while IFS= read -r secret_file; do
      case "$secret_file" in
      "$BASE_DIR"/*)
        printf './%s\n' "${secret_file#"$BASE_DIR"/}"
        ;;
      *)
        printf '%s\n' "$secret_file"
        ;;
      esac
    done |
    sort -u
}

profile_args_from() {
  local names="$1"
  local profile
  PROFILE_ARGS=()
  for profile in ${names//,/ }; do
    if [ -n "$profile" ]; then
      PROFILE_ARGS+=(--profile "$profile")
    fi
  done
}

# Preflight keeps its historical default so a local prerequisite check does not
# start demanding the secrets of every optional stack.
PREFLIGHT_PROFILES="${HYHOME_COMPOSE_PROFILES:-core}"

# Resolving every declared profile renders the model, which needs a usable
# .env. Validate mode creates one first, so the enumeration happens there.
resolve_validate_selections() {
  if [ -n "${HYHOME_COMPOSE_PROFILES:-}" ]; then
    SELECTION_MODE="named"
    VALIDATE_SELECTIONS=("$HYHOME_COMPOSE_PROFILES")
    HOME_SELECTION=""
  else
    SELECTION_MODE="every-declared"
    mapfile -t VALIDATE_SELECTIONS < <(docker compose config --profiles | sed '/^[[:space:]]*$/d')
    HOME_SELECTION="$(resolve_home_selection)"
    VALIDATE_SELECTIONS+=("$HOME_SELECTION")
  fi

  if [ "${#VALIDATE_SELECTIONS[@]}" -eq 0 ]; then
    echo "No Docker Compose profiles resolved for validation."
    exit 1
  fi
}

resolve_home_selection() {
  python3 - "$BASE_DIR/docs/05.operations/02.policies/01.common/0078-compose-profile-vocabulary.md" <<'PY'
import pathlib
import re
import sys

path = pathlib.Path(sys.argv[1])
header = ()
home_rows = []
for line in path.read_text(encoding="utf-8").splitlines():
    stripped = line.strip()
    if not stripped.startswith("|"):
        header = ()
        continue
    cells = tuple(cell.strip() for cell in stripped.strip("|").split("|"))
    if cells and cells[0].lower() == "named selection":
        header = tuple(cell.lower() for cell in cells)
        continue
    if header and cells and cells[0] == "HOME":
        fields = dict(zip(header, cells, strict=False))
        home_rows.append(fields.get("profiles", ""))

if len(home_rows) != 1:
    raise SystemExit("POL-0078 must define exactly one HOME named selection")
raw = home_rows[0]
names = re.findall(r"`([A-Za-z0-9][A-Za-z0-9_.-]*)`", raw)
if not names or raw != ", ".join(f"`{name}`" for name in names):
    raise SystemExit("POL-0078 HOME Profiles cell is malformed")
print(" ".join(names))
PY
}

# Every service a single profile selects must publish a distinct host port.
# Compose only reports a collision at `up`, so the check is static here.
report_port_collisions() {
  python3 -c '
import collections, ipaddress, json, sys

model = json.load(sys.stdin)
bindings = collections.defaultdict(list)
invalid = []
for name, body in (model.get("services") or {}).items():
    for port in (body.get("ports") or []):
        published = port.get("published")
        if published:
            raw_host = port.get("host_ip")
            protocol = str(port.get("protocol") or "tcp").lower()
            hosts = (
                ("0.0.0.0", "::")
                if raw_host is None or raw_host == ""
                else (str(raw_host),)
            )
            for host in hosts:
                try:
                    address = ipaddress.ip_address(host)
                    address = getattr(address, "ipv4_mapped", None) or address
                except ValueError:
                    invalid.append((name, host, str(published), protocol))
                    continue
                bindings[(str(published), protocol)].append((address, name))


def display(address):
    return f"[{address}]" if address.version == 6 else str(address)


collisions = []
for (published, protocol), entries in sorted(bindings.items()):
    entries = sorted(
        entries, key=lambda item: (item[0].version, item[0].packed, item[1])
    )
    for index, (left, left_name) in enumerate(entries):
        for right, right_name in entries[index + 1 :]:
            if left.version != right.version:
                continue
            if not (left.is_unspecified or right.is_unspecified or left == right):
                continue
            hosts = sorted({display(left), display(right)})
            label = hosts[0] if len(hosts) == 1 else " overlaps ".join(hosts)
            collisions.append(
                (published, protocol, label, tuple(sorted((left_name, right_name))))
            )

for name, host, published, protocol in sorted(invalid):
    print(f"invalid host IP {host!r} for {name}: {published}/{protocol}")
for published, protocol, host, names in collisions:
    print(f"{host}:{published}/{protocol} <- {", ".join(names)}")
sys.exit(1 if invalid or collisions else 0)
'
}

# Named bind volumes own one host directory each. An empty path variable, two
# volumes on one directory, or one volume inside another lets one service
# initialize or overwrite another's data, and Compose only notices at `up`.
# Preflight passes "realpath" so symlink aliases resolve to the real target.
report_storage_overlaps() {
  STORAGE_RESOLVE="${1:-}" python3 -c '
import json, os, sys

model = json.load(sys.stdin)
resolve = os.path.realpath if os.environ["STORAGE_RESOLVE"] else os.path.normpath
devices, problems = {}, []
for name, body in sorted((model.get("volumes") or {}).items()):
    device = ((body or {}).get("driver_opts") or {}).get("device")
    if device is None:
        continue
    path = resolve(device) if os.path.isabs(str(device)) else ""
    # A top-level path such as /dev-pg is what an empty data-root variable leaves.
    if path.count("/") < 2:
        problems.append(f"volume {name}: device {device!r} is empty, relative or top-level")
        continue
    devices[name] = path
items = sorted(devices.items(), key=lambda item: item[1])
for index, (left, left_path) in enumerate(items):
    for right, right_path in items[index + 1 :]:
        if right_path == left_path:
            problems.append(f"volumes {left} and {right} share {left_path}")
        elif right_path.startswith(left_path + "/"):
            problems.append(f"volume {right} is nested inside volume {left}")
print("\n".join(problems))
sys.exit(1 if problems else 0)
'
}

run_preflight() {
  echo "Running Docker Compose preflight checks..."
  echo "Preflight mode does not create .env, secret files, cert files, or dummy data."

  FAILED=0

  if [ ! -f .env ]; then
    fail "missing .env (copy from .env.example first)"
  else
    ok "file exists: .env"
    # Compose parses .env itself (quotes, spaces, interpolation). Sourcing it as
    # shell fails on unquoted values with spaces, so read only the data roots.
    local key value
    while IFS='=' read -r key value; do
      case "$key" in
        DEFAULT_MOUNT_VOLUME_PATH | DEFAULT_AUTH_DIR | DEFAULT_DATA_DIR | \
          DEFAULT_MESSAGE_BROKER_DIR | DEFAULT_OBSERVABILITY_DIR)
          export "$key=$value"
          ;;
      esac
    done < <(docker compose config --environment 2>/dev/null)
  fi

  profile_args_from "$PREFLIGHT_PROFILES"

  check_file "secrets/certs/rootCA.pem"
  check_file "secrets/certs/cert.pem"
  check_file "secrets/certs/key.pem"

  mapfile -t SECRET_FILES < <(compose_secret_files)

  local secret_file
  for secret_file in "${SECRET_FILES[@]}"; do
    if is_optional_secret "$secret_file"; then
      if [ -f "$secret_file" ]; then
        ok "optional file exists: $secret_file"
      else
        warn "optional file missing (only required for optional stacks): $secret_file"
      fi
    else
      check_file "$secret_file"
    fi
  done

  check_dir "${DEFAULT_MOUNT_VOLUME_PATH:-}"
  check_dir "${DEFAULT_AUTH_DIR:-}"
  check_dir "${DEFAULT_DATA_DIR:-}"
  check_dir "${DEFAULT_MESSAGE_BROKER_DIR:-}"
  check_dir "${DEFAULT_OBSERVABILITY_DIR:-}"

  local overlaps selection_model
  if ! selection_model="$(docker compose "${PROFILE_ARGS[@]}" config --format json)"; then
    fail "Compose configuration did not render; named volume paths not checked"
  elif overlaps="$(printf '%s\n' "$selection_model" | report_storage_overlaps realpath)"; then
    ok "named volume host paths are distinct and not nested"
  else
    fail "named volume host paths overlap"
    printf '  %s\n' "$overlaps"
  fi

  local net
  for net in project_net kind; do
    if docker network inspect "$net" >/dev/null 2>&1; then
      ok "external network exists: $net"
    else
      warn "external network not found (optional for core boot): $net"
    fi
  done

  if [ "$FAILED" -ne 0 ]; then
    echo "Preflight checks failed."
    exit 1
  fi

  echo "Preflight checks passed."
}

if [ "$MODE" = "preflight" ]; then
  run_preflight
  exit 0
fi

echo "Validating Docker Compose configuration..."

CREATED_FILES=()
CLEANUP_ENV=false

cleanup() {
  local file
  for file in "${CREATED_FILES[@]}"; do
    rm -f "$file"
  done
  if [ "$CLEANUP_ENV" = true ]; then
    rm -f .env
  fi
}
trap cleanup EXIT

if [ ! -f .env ]; then
  cp .env.example .env
  CLEANUP_ENV=true
fi

resolve_validate_selections
echo "Selection mode: $SELECTION_MODE"
echo "Selections: ${VALIDATE_SELECTIONS[*]}"

# Discover secrets across every selection at once, so a stack validated later
# in the loop does not fail on a secret file the earlier scan never saw.
profile_args_from "${VALIDATE_SELECTIONS[*]}"

mapfile -t SECRET_FILES < <(compose_secret_files)

for secret_file in "${SECRET_FILES[@]}"; do
  if [ ! -f "$secret_file" ]; then
    mkdir -p "$(dirname "$secret_file")"
    printf 'dummy\n' >"$secret_file"
    CREATED_FILES+=("$secret_file")
  fi
done

# Render and validate every resolved selection in parallel inside one Python
# controller, avoiding 3x per-selection interpreter startups while preserving
# deterministic output and exit semantics.
python3 - "$HOME_SELECTION" "${VALIDATE_SELECTIONS[@]}" <<'PY'
import collections
import concurrent.futures
import ipaddress
import json
import os
import subprocess
import sys

home_selection = sys.argv[1]
selections = sys.argv[2:]


def check_port_collisions(model: dict) -> list[str]:
    bindings: dict[tuple[str, str], list[tuple[object, str]]] = collections.defaultdict(
        list
    )
    invalid: list[tuple[str, str, str, str]] = []
    for name, body in (model.get("services") or {}).items():
        for port in (body.get("ports") or []):
            published = port.get("published")
            if published:
                raw_host = port.get("host_ip")
                protocol = str(port.get("protocol") or "tcp").lower()
                hosts = (
                    ("0.0.0.0", "::")
                    if raw_host is None or raw_host == ""
                    else (str(raw_host),)
                )
                for host in hosts:
                    try:
                        address = ipaddress.ip_address(host)
                        address = getattr(address, "ipv4_mapped", None) or address
                    except ValueError:
                        invalid.append((name, host, str(published), protocol))
                        continue
                    bindings[(str(published), protocol)].append((address, name))

    def display(address) -> str:
        return f"[{address}]" if address.version == 6 else str(address)

    collisions = []
    for (published, protocol), entries in sorted(bindings.items()):
        entries = sorted(
            entries, key=lambda item: (item[0].version, item[0].packed, item[1])
        )
        for index, (left, left_name) in enumerate(entries):
            for right, right_name in entries[index + 1 :]:
                if left.version != right.version:
                    continue
                if not (left.is_unspecified or right.is_unspecified or left == right):
                    continue
                hosts = sorted({display(left), display(right)})
                label = hosts[0] if len(hosts) == 1 else " overlaps ".join(hosts)
                collisions.append(
                    (published, protocol, label, tuple(sorted((left_name, right_name))))
                )

    lines = [
        f"invalid host IP {host!r} for {name}: {published}/{protocol}"
        for name, host, published, protocol in sorted(invalid)
    ]
    lines.extend(
        f"{host}:{published}/{protocol} <- {', '.join(names)}"
        for published, protocol, host, names in collisions
    )
    return lines


def check_storage_overlaps(model: dict) -> list[str]:
    devices: dict[str, str] = {}
    problems: list[str] = []
    for name, body in sorted((model.get("volumes") or {}).items()):
        device = ((body or {}).get("driver_opts") or {}).get("device")
        if device is None:
            continue
        path = os.path.normpath(device) if os.path.isabs(str(device)) else ""
        if path.count("/") < 2:
            problems.append(
                f"volume {name}: device {device!r} is empty, relative or top-level"
            )
            continue
        devices[name] = path
    items = sorted(devices.items(), key=lambda item: item[1])
    for index, (left, left_path) in enumerate(items):
        for right, right_path in items[index + 1 :]:
            if right_path == left_path:
                problems.append(f"volumes {left} and {right} share {left_path}")
            elif right_path.startswith(left_path + "/"):
                problems.append(f"volume {right} is nested inside volume {left}")
    return problems


def validate_selection(selection: str) -> tuple[bool, int, list[str]]:
    label = "HOME" if home_selection and selection == home_selection else selection
    profile_args: list[str] = []
    for profile in selection.replace(",", " ").split():
        if profile:
            profile_args.extend(["--profile", profile])
    proc = subprocess.run(
        ["docker", "compose", *profile_args, "config", "--format", "json"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        err_lines = [line for line in proc.stderr.splitlines() if line.strip()]
        return False, 0, [
            *err_lines,
            f"FAIL: {label}: Compose configuration did not render.",
        ]
    try:
        model = json.loads(proc.stdout)
    except ValueError:
        return False, 0, [f"FAIL: {label}: Compose JSON model is invalid."]
    selection_count = len(model.get("services") or {})
    if selection_count == 0:
        return False, 0, [f"FAIL: {label}: resolved service count is 0."]
    collisions = check_port_collisions(model)
    if collisions:
        return False, 0, [
            f"FAIL: {label}: two selected services publish the same host port.",
            *(f"  {line}" for line in collisions),
        ]
    overlaps = check_storage_overlaps(model)
    if overlaps:
        return False, 0, [
            f"FAIL: {label}: named volume host paths overlap.",
            *(f"  {line}" for line in overlaps),
        ]
    return True, selection_count, [f"[OK] {label}: services={selection_count}"]


worker_count = min(4, max(1, os.cpu_count() or 2), max(1, len(selections)))
if worker_count > 1:
    with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as pool:
        outcomes = list(pool.map(validate_selection, selections))
else:
    outcomes = [validate_selection(selection) for selection in selections]

validation_failed = False
service_total = 0
for ok, count, lines in outcomes:
    for line in lines:
        print(line)
    if ok:
        service_total += count
    else:
        validation_failed = True

if validation_failed:
    print("Docker Compose validation failed.")
    sys.exit(1)

print(
    f"Docker Compose validation passed. selections={len(selections)} services_total={service_total}"
)
PY
