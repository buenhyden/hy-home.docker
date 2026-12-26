#!/usr/bin/env bash
# Unified Infrastructure Hardening Verification Script
# Consolidates checks for all 13 tiers into a single execution and report.

set -euo pipefail

_verified_repository_root() {
  local entrypoint direct_root candidate direct_identity candidate_identity
  entrypoint="$(readlink -f -- "${BASH_SOURCE[0]}" 2>/dev/null || true)"
  if [[ -z "$entrypoint" || ! -f "$entrypoint" ]] ||
    ! direct_root="$(cd "$(dirname "$entrypoint")/../.." && pwd -P)"; then
    printf '%s\n' "FAIL: invalid HYHOME_CI_GATE_ROOT" >&2
    return 2
  fi
  if [[ -z "${HYHOME_CI_GATE_ROOT+x}" ]]; then
    printf '%s\n' "$direct_root"
    return 0
  fi
  candidate="$HYHOME_CI_GATE_ROOT"
  if [[ ! "$candidate" =~ ^/proc/self/fd/(0|[1-9][0-9]*)$ ]]; then
    printf '%s\n' "FAIL: invalid HYHOME_CI_GATE_ROOT" >&2
    return 2
  fi
  direct_identity="$(stat -Lc '%d:%i' -- "$direct_root" 2>/dev/null || true)"
  candidate_identity="$(stat -Lc '%d:%i' -- "$candidate" 2>/dev/null || true)"
  if [[ -z "$direct_identity" || "$candidate_identity" != "$direct_identity" || ! -d "$candidate" ]]; then
    printf '%s\n' "FAIL: invalid HYHOME_CI_GATE_ROOT" >&2
    return 2
  fi
  printf '%s\n' "$candidate"
}

REPO_ROOT="$(_verified_repository_root)"
SCRIPT_DIR="${REPO_ROOT}/scripts/hardening"
LIB_PATH="${SCRIPT_DIR}/../lib/hardening-lib.sh"
TECH_STACK_REGISTRY="${REPO_ROOT}/infra/tech-stack.versions.json"

if [[ ! -f "$LIB_PATH" ]]; then
  echo "Error: Hardening library not found at $LIB_PATH"
  exit 1
fi

# shellcheck source=../lib/hardening-lib.sh
source "$LIB_PATH"

registry_component_image() {
  if (( $# < 1 || $# > 2 )); then
    printf '%s\n' "FAIL: registry_component_image expects one component and optional compose source" >&2
    return 2
  fi
  local component="$1"
  local compose_source="${2:-}"

  python3 - "$TECH_STACK_REGISTRY" "$component" "$compose_source" "$#" <<'PY'
import json
import pathlib
import sys

registry_path = pathlib.Path(sys.argv[1])
component = sys.argv[2]
compose_source = sys.argv[3] if sys.argv[4] == "2" else None
registry = json.loads(registry_path.read_text(encoding="utf-8"))
matches = [
    entry
    for entry in registry.get("entries", [])
    if entry.get("component") == component
]
if len(matches) != 1:
    raise SystemExit(
        f"FAIL: expected exactly one {component} entry in {registry_path}"
    )
images = matches[0].get("images")
if (
    not isinstance(images, list)
    or not images
    or any(not isinstance(image, str) or not image for image in images)
    or len(set(images)) != len(images)
):
    raise SystemExit(
        f"FAIL: invalid {component} images in {registry_path}"
    )
if compose_source is None:
    if len(images) != 1:
        raise SystemExit(
            f"FAIL: expected exactly one {component} image in {registry_path}"
        )
    print(images[0])
    raise SystemExit(0)


def valid_compose_source(value):
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    path = pathlib.PurePosixPath(value)
    return (
        not path.is_absolute()
        and path.as_posix() == value
        and all(part not in ("", ".", "..") for part in path.parts)
        and value.endswith((".yml", ".yaml"))
    )


if not valid_compose_source(compose_source):
    raise SystemExit("FAIL: invalid registry compose source")
sources = matches[0].get("sources")
if not isinstance(sources, list):
    raise SystemExit(f"FAIL: invalid {component} sources in {registry_path}")
validated = []
for source in sources:
    if not isinstance(source, dict) or not valid_compose_source(source.get("compose_file")):
        raise SystemExit(f"FAIL: malformed {component} source in {registry_path}")
    source_images = source.get("images")
    if (
        not isinstance(source_images, list)
        or len(source_images) != 1
        or not isinstance(source_images[0], str)
        or not source_images[0]
        or source_images[0] not in images
    ):
        raise SystemExit(f"FAIL: malformed {component} source image in {registry_path}")
    validated.append(source)
selected = [source for source in validated if source["compose_file"] == compose_source]
if len(selected) != 1:
    raise SystemExit(
        f"FAIL: expected exactly one {component} source {compose_source} in {registry_path}"
    )
print(selected[0]["images"][0])
PY
}

compose_service_image() {
  local compose_file="$1"
  local service="$2"

  python3 - "$compose_file" "$service" <<'PY'
import os
import re
import stat
import sys

MAX_COMPOSE_BYTES = 1024 * 1024
FAILURE = "FAIL: invalid compose service image contract"
SERVICE_NAME_RE = re.compile(r"[A-Za-z0-9_.-]+\Z")
SERVICE_KEY_RE = re.compile(
    r"""^  (?:(?P<plain>[A-Za-z0-9_.-]+)|"""
    r"""'(?P<single>[A-Za-z0-9_.-]+)'|"""
    r'''"(?P<double>[A-Za-z0-9_.-]+)")[ \t]*:[ \t]*(?:#.*)?$'''
)
IMAGE_RE = re.compile(
    r"(?=.{1,255}\Z)"
    r"(?:[a-z0-9]+(?:[._-][a-z0-9]+)*(?::[0-9]{1,5})?/)*"
    r"[a-z0-9]+(?:[._-][a-z0-9]+)*"
    r"(?::[A-Za-z0-9_][A-Za-z0-9_.-]{0,127})?(?:@sha256:[0-9a-f]{64})?"
    r"\Z"
)


def reject() -> None:
    print(FAILURE, file=sys.stderr)
    raise SystemExit(2)


def service_key(line):
    if not line.strip() or line.lstrip().startswith("#"):
        return None
    if line.startswith("    "):
        return None
    if not line.startswith("  "):
        reject()
    match = SERVICE_KEY_RE.fullmatch(line)
    if match is None:
        reject()
    return next(value for value in match.groupdict().values() if value is not None)


compose_path = sys.argv[1]
service = sys.argv[2]
if not SERVICE_NAME_RE.fullmatch(service):
    reject()

flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
try:
    descriptor = os.open(compose_path, flags)
except OSError:
    reject()

try:
    metadata = os.fstat(descriptor)
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_COMPOSE_BYTES:
        reject()
    payload = bytearray()
    while len(payload) <= MAX_COMPOSE_BYTES:
        chunk = os.read(
            descriptor,
            min(65536, MAX_COMPOSE_BYTES + 1 - len(payload)),
        )
        if not chunk:
            break
        payload.extend(chunk)
    if len(payload) > MAX_COMPOSE_BYTES or b"\0" in payload:
        reject()
finally:
    os.close(descriptor)

try:
    lines = bytes(payload).decode("utf-8").splitlines()
except UnicodeDecodeError:
    reject()

top_level_services_re = re.compile(
    r"""^(?:services|'services'|"services")[ \t]*:"""
)
exact_services_re = re.compile(r"^services:[ \t]*(?:#.*)?$")
services_keys = [
    index
    for index, line in enumerate(lines)
    if top_level_services_re.match(line)
]
if len(services_keys) != 1:
    reject()
services_index = services_keys[0]
if not exact_services_re.fullmatch(lines[services_index]):
    reject()

services_end = len(lines)
for index in range(services_index + 1, len(lines)):
    line = lines[index]
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    if not line.startswith(" "):
        services_end = index
        break

service_keys = [
    (index, key)
    for index in range(services_index + 1, services_end)
    if (key := service_key(lines[index])) is not None
]
service_names = [key for _index, key in service_keys]
if len(service_names) != len(set(service_names)):
    reject()
target_keys = [index for index, key in service_keys if key == service]
if len(target_keys) != 1:
    reject()
target_index = target_keys[0]

target_end = services_end
for index, _key in service_keys:
    if index > target_index:
        target_end = index
        break

image_key_re = re.compile(r"""^    (?:image|'image'|"image")[ \t]*:""")
exact_image_re = re.compile(r"^    image:(.*)$")
image_keys = [
    index
    for index in range(target_index + 1, target_end)
    if image_key_re.match(lines[index])
]
if len(image_keys) != 1:
    reject()
image_match = exact_image_re.fullmatch(lines[image_keys[0]])
if image_match is None:
    reject()

scalar = image_match.group(1).lstrip(" ")
if not scalar or scalar.startswith("#"):
    reject()
quoted = scalar[0] in {"'", '"'}
if quoted:
    quote = scalar[0]
    closing_index = scalar.find(quote, 1)
    if closing_index == -1:
        reject()
    image = scalar[1:closing_index]
    trailer = scalar[closing_index + 1 :]
    if not re.fullmatch(r"[ \t]*(?:#.*)?", trailer):
        reject()
else:
    scalar_match = re.fullmatch(r"([^ \t#]+)[ \t]*(?:#.*)?", scalar)
    if scalar_match is None:
        reject()
    image = scalar_match.group(1)
    if (
        image.lower() in {"null", "true", "false"}
        or image == "~"
        or re.fullmatch(
            r"[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)",
            image,
        )
    ):
        reject()

if not IMAGE_RE.fullmatch(image):
    reject()
print(image)
PY
}

resolve_compose_service_image_cli() {
  if [[ "$#" -ne 2 ]]; then
    echo "FAIL: invalid compose service image contract" >&2
    return 2
  fi
  compose_service_image "$1" "$2"
}

usage() {
  cat <<'EOF'
Usage: bash scripts/hardening/check-all-hardening.sh [TIER...]

Run infrastructure hardening checks.

Without arguments, all supported tiers are checked. With arguments, only the
requested tiers are checked.

Supported tiers:
  01-gateway, 02-auth, 03-security, 04-data, 05-messaging,
  06-observability, 07-workflow, 08-ai, 09-platform-ops,
  10-communication, 11-quality, 12-analytics, 13-experience
EOF
}

# --- Tier 01: Gateway ---
check_01_gateway() {
  local tier="01-gateway"
  start_tier "$tier"

  local traefik_compose="infra/01-gateway/traefik/docker-compose.yml"
  local traefik_middleware="infra/01-gateway/traefik/dynamic/middleware.yml"

  check_file "$traefik_compose"
  check_file "$traefik_middleware"

  check_contains "$traefik_compose" "service: template-infra-readonly-med" "traefik compose template mismatch"
  check_contains "$traefik_compose" "traefik.http.routers.dashboard.middlewares: dashboard-auth@file,gateway-standard-chain@file" "traefik dashboard middleware chain mismatch"
  check_contains "$traefik_middleware" "gateway-standard-chain:" "missing gateway-standard-chain"
  check_contains "$traefik_middleware" "average: 100 # requests per second" "gateway rate limit average mismatch"
  check_contains "$traefik_middleware" "burst: 200" "gateway rate limit burst mismatch"
  check_contains "$traefik_middleware" "          - req-rate-limit" "gateway-standard-chain rate limiter missing"
}

# --- Tier 02: Auth ---
check_02_auth() {
  local tier="02-auth"
  start_tier "$tier"

  local keycloak_compose="infra/02-auth/keycloak/docker-compose.yml"
  local oauth_full_compose="infra/02-auth/oauth2-proxy/docker-compose.yml"
  local oauth_dockerfile="infra/02-auth/oauth2-proxy/Dockerfile"
  local oauth_dev_dockerfile="infra/02-auth/oauth2-proxy/dev.Dockerfile"
  local oauth_entrypoint="infra/02-auth/oauth2-proxy/docker-entrypoint.sh"
  local oauth_dev_entrypoint="infra/02-auth/oauth2-proxy/docker-entrypoint.dev.sh"
  local oauth_cfg="infra/02-auth/oauth2-proxy/config/oauth2-proxy.cfg"
  local keycloak_image
  local keycloak_compose_image

  check_file "$TECH_STACK_REGISTRY"
  check_file "$keycloak_compose"
  check_file "$oauth_full_compose"
  check_file "$oauth_dockerfile"
  check_file "$oauth_dev_dockerfile"
  check_file "$oauth_entrypoint"
  check_file "$oauth_dev_entrypoint"
  check_file "$oauth_cfg"
  keycloak_image="$(registry_component_image "Keycloak")"
  keycloak_compose_image="$(compose_service_image "$keycloak_compose" "keycloak")"

  check_contains "$keycloak_compose" "service: template-infra-high" "keycloak compose template mismatch"
  if [[ "$keycloak_compose_image" != "$keycloak_image" ]]; then
    fail "keycloak image tag mismatch"
  fi
  check_contains "$keycloak_compose" "KC_DB_PASSWORD_FILE: /run/secrets/keycloak_db_password" "keycloak db password secret file missing"
  check_contains "$keycloak_compose" "/run/secrets/keycloak_admin_password" "keycloak admin secret injection mismatch"
  check_contains "$keycloak_compose" "/run/secrets/keycloak_db_password" "keycloak db secret injection mismatch"
  check_contains "$keycloak_compose" "traefik.http.routers.keycloak.middlewares: gateway-standard-chain@file" "keycloak gateway chain mismatch"
  check_service_network "$keycloak_compose" "keycloak" "edge_net"
  check_service_network "$keycloak_compose" "keycloak" "mng_data_net"

  check_contains "$oauth_full_compose" "service: template-infra-readonly-med" "root-active oauth2-proxy compose template mismatch"
  check_contains "$oauth_full_compose" 'dockerfile: ${OAUTH2_PROXY_DOCKERFILE:-dev.Dockerfile}' "root-active oauth2-proxy must default to the dev Dockerfile"
  check_contains "$oauth_full_compose" 'OAUTH2_PROXY_REDIS_CONNECTION_URL=redis://${OAUTH2_PROXY_VALKEY_HOST:-mng-valkey}:${VALKEY_PORT:-6379}' "root-active oauth2-proxy must follow the shared valkey listener contract"
  check_contains "$oauth_full_compose" '- ${OAUTH2_PROXY_VALKEY_SECRET:-mng_valkey_oauth2_proxy_password}' "root-active oauth2-proxy named mng valkey secret missing"
  check_contains "$oauth_full_compose" "traefik.http.routers.oauth2-proxy.middlewares: gateway-standard-chain@file" "root-active oauth2-proxy gateway chain mismatch"
  check_service_network "$oauth_full_compose" "oauth2-proxy" "edge_net"
  check_not_contains "$oauth_full_compose" "v7.14.2" "root-active oauth2-proxy stale image reference"

  local oauth_source_image oauth_dev_source_image
  oauth_source_image="$(awk '$1 == "FROM" && $NF == "src" {print $2}' "$oauth_dockerfile")"
  oauth_dev_source_image="$(awk '$1 == "FROM" && $NF == "src" {print $2}' "$oauth_dev_dockerfile")"
  if [[ ! "$oauth_source_image" =~ ^quay.io/oauth2-proxy/oauth2-proxy:v[0-9]+\.[0-9]+\.[0-9]+@sha256:[0-9a-f]{64}$ ]] ||
    [[ "$oauth_dev_source_image" != "$oauth_source_image" ]]; then
    fail "oauth2-proxy build sources must agree on an explicit upstream pin"
  fi
  check_contains "$oauth_dockerfile" "addgroup -S -g 101 oauth2proxy" "oauth2-proxy production group identity mismatch"
  check_contains "$oauth_dockerfile" "adduser -S -D -H -u 100 -s /sbin/nologin -G oauth2proxy oauth2proxy" "oauth2-proxy production user identity mismatch"
  check_contains "$oauth_dockerfile" "USER 100:101" "oauth2-proxy production non-root identity mismatch"
  check_contains "$oauth_dev_dockerfile" "USER oauth2proxy:oauth2proxy" "oauth2-proxy dev non-root user missing"
  check_contains "$oauth_entrypoint" "oauth2proxy:mng_valkey_oauth2_proxy_password|:mng_valkey_password" "oauth2-proxy alternative image valkey secret selection mismatch"
  check_contains "$oauth_dev_entrypoint" "oauth2proxy:mng_valkey_oauth2_proxy_password|:mng_valkey_password" "oauth2-proxy root-active valkey secret selection mismatch"
  check_contains "$oauth_full_compose" 'OAUTH2_PROXY_VALKEY_USERNAME=${OAUTH2_PROXY_VALKEY_USERNAME-oauth2proxy}' "root-active oauth2-proxy must default to the named valkey role"
  check_not_contains "$oauth_full_compose" "- mng_valkey_password" "root-active oauth2-proxy must not mount the shared valkey admin secret by default"
  local oauth_script
  for oauth_script in "$oauth_entrypoint" "$oauth_dev_entrypoint"; do
    check_contains "$oauth_script" 'read_secret "/run/secrets/$valkey_secret"' "oauth2-proxy valkey secret must be read from the selected secret file"
    check_contains "$oauth_script" 'export OAUTH2_PROXY_REDIS_USERNAME="$valkey_user"' "oauth2-proxy must pass the named valkey username"
  done
  check_contains "$oauth_entrypoint" "set -- --config /etc/oauth2-proxy.cfg" "oauth2-proxy default config argument missing"
  check_contains "$oauth_dev_entrypoint" "set -- --config /etc/oauth2-proxy.cfg" "oauth2-proxy dev default config argument missing"

  check_contains "$oauth_cfg" "cookie_secure = true" "oauth2-proxy cookie_secure missing"
  check_contains "$oauth_cfg" "cookie_httponly = true" "oauth2-proxy cookie_httponly missing"
  check_contains "$oauth_cfg" "cookie_samesite = \"lax\"" "oauth2-proxy cookie_samesite mismatch"
  check_contains "$oauth_cfg" "client_secret_file = \"/run/secrets/oauth2_proxy_client_secret\"" "oauth2-proxy client secret file missing"
  check_contains "$oauth_cfg" "cookie_secret_file = \"/run/secrets/oauth2_proxy_cookie_secret\"" "oauth2-proxy cookie secret file missing"
  check_contains "$oauth_cfg" "allowed_groups = [\"/admins\"]" "oauth2-proxy must allow only the /admins group"

  check_service_healthcheck "$keycloak_compose" "keycloak"
  check_service_healthcheck "$oauth_full_compose" "oauth2-proxy"
  check_service_healthcheck "$oauth_full_compose" "oauth2-proxy"
}

# --- Tier 03: Security ---
check_03_security() {
  local tier="03-security"
  start_tier "$tier"

  local compose_file="infra/03-security/openbao/docker-compose.yml"
  local agent_hcl="infra/03-security/openbao/config/agent.hcl"
  local templates_dir="infra/03-security/openbao/config/templates"
  local requirement_file="docs/01.requirements/0003-security.md"

  local openbao_image
  local openbao_compose_image

  check_file "$compose_file"
  check_file "$agent_hcl"
  check_file "$requirement_file"

  check_contains "$compose_file" "service: template-stateful-med" "openbao compose template inheritance missing"
  openbao_image="$(registry_component_image "OpenBao")"
  openbao_compose_image="$(compose_service_image "$compose_file" "openbao")"
  if [[ "$openbao_compose_image" != "$openbao_image" ]]; then
    fail "openbao image tag mismatch"
  fi
  check_contains "$compose_file" "openbao-agent:" "openbao-agent service missing"
  check_contains "$compose_file" "openbao-agent-out:" "openbao-agent output volume missing"
  check_contains "$compose_file" "openbao-agent-out:/openbao/out" "openbao-agent output mount missing"
  check_contains "$compose_file" "traefik.http.routers.openbao.middlewares: gateway-standard-chain@file" "openbao gateway chain mismatch"
  check_service_network "$compose_file" "openbao" "secrets_net"
  check_service_network "$compose_file" "openbao-agent" "secrets_net"
  check_contains "$compose_file" '"storage":{"raft"' "openbao raft storage missing"
  check_contains "$compose_file" '"disable_mlock":true' "openbao mlock runtime contract mismatch"
  check_contains "$compose_file" '"tls_disable":false' "openbao native TLS listener missing"
  check_contains "$compose_file" '"tls_cert_file"' "openbao TLS certificate missing"
  check_not_contains "$compose_file" '"tls_disable":true' "openbao plaintext listener forbidden"
  check_contains "$compose_file" '"prometheus_retention_time":"24h"' "openbao telemetry retention mismatch"
  check_contains "$agent_hcl" "role_id_file_path" "openbao-agent AppRole role_id path missing"
  check_contains "$agent_hcl" "secret_id_file_path" "openbao-agent AppRole secret_id path missing"
  check_contains "$agent_hcl" 'destination = "/openbao/out' "openbao-agent output destination missing"
  check_contains "$agent_hcl" 'static_secret_render_interval = "5m"' "openbao-agent static secret render interval mismatch"
  check_not_contains "$agent_hcl" "secret/data/example" "openbao-agent placeholder secret path"
  check_contains "$requirement_file" "../05.operations/02.policies/04.security-and-secrets/0085-openbao.md" "tier 03 requirement trace link missing"

  # hy-home.k8s policies stay read-only on secret/platform/*; no wildcard anywhere.
  local policy_file
  for policy_file in infra/03-security/openbao/config/policies/{eso-read-platform,k8s-bootstrap}.hcl; do
    check_file "$policy_file"
    check_not_contains "$policy_file" '"update"' "openbao k8s policy must be read-only"
    check_not_contains "$policy_file" '"create"' "openbao k8s policy must be read-only"
    check_not_contains "$policy_file" '"delete"' "openbao k8s policy must be read-only"
    check_not_contains "$policy_file" '"sudo"' "openbao k8s policy must be read-only"
  done
  for policy_file in infra/03-security/openbao/config/policies/*.hcl; do
    check_not_contains "$policy_file" '*"' "openbao policy must not use a path wildcard"
  done

  local template_file
  for template_file in "$templates_dir"/*.ctmpl; do
    check_file "$template_file"
    check_not_contains "$template_file" "secret/data/example" "openbao template placeholder secret path"
  done

  check_service_healthcheck "$compose_file" "openbao"
  check_service_healthcheck "$compose_file" "openbao-agent"
}

# --- Tier 04: Data ---
check_04_data() {
  local tier="04-data"
  start_tier "$tier"

  local valkey_compose="infra/04-data/dev-db/docker-compose.yml"

  check_file "$valkey_compose"

  check_contains "$valkey_compose" "common-optimizations.yml" "valkey template inheritance missing"

  check_service_healthcheck "$valkey_compose" "dev-valkey"

  local redisinsight_compose="infra/04-data/redisinsight/docker-compose.yml"
  check_file "$redisinsight_compose"
  if [[ "$(compose_service_image "$redisinsight_compose" "redisinsight")" != "$(registry_component_image "RedisInsight")" ]]; then
    fail "redisinsight registry drift"
  fi
  check_contains "$redisinsight_compose" "traefik.http.routers.redisinsight.middlewares: gateway-standard-chain@file,redisinsight-admin-ip@docker,sso-errors@file,sso-auth@file" "redisinsight middleware chain mismatch"

  local neo4j_compose="labs/neo4j/docker-compose.yml"
  check_file "$neo4j_compose"
  # LAB since 2026-12-26: no gateway route; HTTP Browser and Bolt bind on the LAB address only.
  check_contains "$neo4j_compose" "traefik.enable: 'false'" "neo4j LAB must have no gateway route"
  check_contains "$neo4j_compose" "\${LAB_HOST_BIND_IP:-127.0.0.1}:\${LAB_NEO4J_HTTP_HOST_PORT:-18102}:7474" "neo4j LAB HTTP must bind the LAB address"
  check_contains "$neo4j_compose" "\${LAB_HOST_BIND_IP:-127.0.0.1}:\${LAB_NEO4J_BOLT_HOST_PORT:-18103}:7687" "neo4j LAB Bolt must bind the LAB address"
  check_contains "$neo4j_compose" "target: neo4j_password" "neo4j LAB password secret target missing"
  check_service_network "$neo4j_compose" "neo4j" "lab_neo4j_net"
  check_service_healthcheck "$neo4j_compose" "neo4j"
  check_contains "$redisinsight_compose" "traefik.http.routers.redisinsight-static.middlewares: gateway-standard-chain@file,redisinsight-admin-ip@docker,sso-errors@file,sso-auth@file" "redisinsight static middleware chain mismatch"
  check_service_network "$redisinsight_compose" "redisinsight" "mng_data_net"

  check_service_healthcheck "$redisinsight_compose" "redisinsight"
}

# --- Tier 05: Messaging ---
check_05_messaging() {
  local tier="05-messaging"
  start_tier "$tier"

  local kafka_compose="infra/05-messaging/kafka/docker-compose.yml"

  check_file "$kafka_compose"

  check_contains "$kafka_compose" "gateway-standard-chain@file" "kafka gateway chain missing"
  check_contains "$kafka_compose" "KAFBAT_OAUTH_CLIENT_ID" "kafbat native oauth client id missing"
  check_contains "$kafka_compose" "traefik.http.routers.kafka-ui.middlewares: gateway-standard-chain@file" "kafbat native oidc gateway chain mismatch"
}

# --- Tier 06: Observability ---
check_06_observability() {
  local tier="06-observability"
  start_tier "$tier"

  local compose_file="infra/06-observability/docker-compose.yml"
  check_file "$compose_file"
  check_contains "$compose_file" "gateway-standard-chain@file,sso-errors@file,sso-auth@file" "observability sso middleware chain mismatch"
  check_contains "$compose_file" "condition: service_healthy" "observability health-gated dependency missing"
  check_contains "$compose_file" 'traefik.http.routers.prometheus-api.rule: Host(`prometheus.${DEFAULT_URL}`) && PathPrefix(`/api/v1/`) && HeaderRegexp(`Authorization`, `^Basic `)' "prometheus API route must stay limited to Basic-authenticated /api/v1/ requests"
  check_contains "$compose_file" "traefik.http.routers.prometheus-api.middlewares: gateway-machine-chain@file,prometheus-api-auth@file" "prometheus API route auth missing"
  check_contains "infra/01-gateway/traefik/dynamic/middleware.yml" 'usersFile: "/run/secrets/traefik_prometheus_api_htpasswd"' "prometheus API basic auth middleware missing"
  local dozzle_compose="infra/06-observability/dozzle/docker-compose.yml"
  local dozzle_image dozzle_compose_image
  check_file "$dozzle_compose"
  dozzle_image="$(registry_component_image "Dozzle")"
  dozzle_compose_image="$(compose_service_image "$dozzle_compose" "dozzle")"

  check_contains "$dozzle_compose" "/var/run/docker.sock:/var/run/docker.sock:ro" "dozzle socket must be read-only"
  check_contains "$dozzle_compose" "traefik.http.routers.dozzle.middlewares: gateway-standard-chain@file,dozzle-admin-ip@docker" "dozzle gateway/IP boundary missing"
  check_contains "$dozzle_compose" "DOZZLE_AUTH_PROVIDER: oidc" "dozzle native authentication missing"
  check_contains "$dozzle_compose" 'DOZZLE_AUTH_OIDC_CLIENT_SECRET_FILE: ${DOZZLE_CLIENT_SECRET_FILE:-/run/secrets/dozzle_client_secret}' "dozzle OIDC secret grant missing"
  if [[ "$dozzle_compose_image" != "$dozzle_image" ]]; then
    fail "dozzle image tag mismatch"
  fi
  check_service_network "$dozzle_compose" "dozzle" "edge_net"

  check_service_healthcheck "$dozzle_compose" "dozzle"
}

# --- Tier 07: Workflow ---
check_07_workflow() {
  local tier="07-workflow"
  start_tier "$tier"

  local airflow_compose="infra/07-workflow/airflow/docker-compose.yml"
  local n8n_compose="infra/07-workflow/n8n/docker-compose.yml"

  check_file "$airflow_compose"
  check_file "$n8n_compose"

  check_contains "$airflow_compose" "airflow.providers.keycloak.auth_manager.keycloak_auth_manager.KeycloakAuthManager" "airflow keycloak auth manager missing"
  check_contains "$airflow_compose" "traefik.http.routers.airflow.middlewares: gateway-standard-chain@file" "airflow native oidc gateway chain mismatch"
  check_not_contains "$airflow_compose" "traefik.http.routers.airflow.middlewares: gateway-standard-chain@file,sso-errors@file,sso-auth@file" "airflow double-auth middleware must not be enabled"
  local mng_valkey_acl="infra/04-data/mng-db/valkey/scripts/render-acl.sh"
  check_file "$mng_valkey_acl"
  check_contains "$airflow_compose" "AIRFLOW_VALKEY_SECRET: '\${AIRFLOW_VALKEY_SECRET:-mng_valkey_airflow_password}'" "airflow broker must default to the named valkey role"
  check_contains "$airflow_compose" "- \${AIRFLOW_VALKEY_SECRET:-mng_valkey_airflow_password}" "airflow must mount only the selected broker secret"
  check_contains "$airflow_compose" "AIRFLOW__CELERY_BROKER_TRANSPORT_OPTIONS__GLOBAL_KEYPREFIX: 'airflow:'" "airflow broker keys must carry the airflow: prefix the ACL role allows"
  check_contains "$mng_valkey_acl" "role_line airflow" "mng-valkey must render the airflow broker role"
  check_contains "$mng_valkey_acl" "role_line oauth2proxy" "mng-valkey must render the oauth2-proxy session role"
  check_contains "$n8n_compose" 'N8N_VALKEY_SECRET: ${N8N_VALKEY_SECRET:-mng_valkey_n8n_password}' "n8n broker must default to the named valkey role"
  check_contains "$n8n_compose" "traefik.http.routers.n8n.middlewares: gateway-standard-chain@file" "n8n gateway chain mismatch"
  check_not_contains "$n8n_compose" "sso-auth@file" "n8n keeps its own login; gateway SSO must not return"
  check_contains "$n8n_compose" "!PathRegexp(\`(?i)^/metrics\`)" "n8n router must not publish /metrics in any letter case"
  check_contains "$n8n_compose" "!PathRegexp(\`(?i)^/webhook(-test)?/hermes-blog-ingestion\`)" "n8n router must exclude the Hermes webhook path in any letter case"
  check_contains "$n8n_compose" "N8N_OTEL_EXPORTER_OTLP_ENDPOINT: http://alloy:" "n8n tracing must target Alloy OTLP"
  check_contains "$n8n_compose" "N8N_INSTANCE_AI_SEARXNG_URL: http://searxng:8080" "n8n Assistant web search must use the internal searxng"
  check_contains "$n8n_compose" "N8N_SANDBOX_SERVICE_API_KEY_FILE: /run/secrets/n8n_sandbox_api_key" "n8n sandbox API key must come from a secret file"
  if [ "$(grep -c "^    privileged: true" "$n8n_compose")" != "1" ]; then fail "n8n compose must have exactly one privileged service (the sandbox runner)"; fi
}

# --- Tier 08: AI ---
check_08_ai() {
  local tier="08-ai"
  start_tier "$tier"

  # Open WebUI is a standalone LAB (PROD-ADR-0022 amendment 2026-11-10), checked
  # here from its labs/ folder.
  local webui_compose="labs/open-webui/docker-compose.yml"

  check_file "$webui_compose"

  check_not_contains "$webui_compose" "traefik.http" "open-webui LAB must not have a gateway route"
  check_contains "$webui_compose" '${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_OPEN_WEBUI_HOST_PORT:-18095}:8080' "open-webui LAB port must use the LAB bind address"
  check_not_contains "$webui_compose" "sso-auth" "open-webui double-auth middleware must not be enabled"
  check_not_contains "$webui_compose" "WEBUI_AUTH_TRUSTED_" "open-webui trusted-header auth must not be enabled"
  check_contains "$webui_compose" "OAUTH_CLIENT_ID: home-openwebui" "open-webui dedicated oidc client missing"
  check_contains "$webui_compose" "OAUTH_CODE_CHALLENGE_METHOD: S256" "open-webui pkce missing"
  check_contains "$webui_compose" "ENABLE_PASSWORD_AUTH: 'false'" "open-webui password auth must be disabled"
  check_contains "$webui_compose" "ENABLE_OAUTH_SIGNUP: 'false'" "open-webui oauth signup must be disabled"
  check_contains "$webui_compose" "OAUTH_MERGE_ACCOUNTS_BY_EMAIL: 'false'" "open-webui temporary email merge must be disabled"
  check_contains "$webui_compose" "ENABLE_OPENAI_API: 'false'" "open-webui direct OpenAI path must stay disabled"
  check_contains "$webui_compose" "target: openwebui_oidc_client_secret" "open-webui oidc secret missing"
  check_service_network "$webui_compose" "open-webui" "lab_open_webui_net"
  check_service_healthcheck "$webui_compose" "open-webui"
  local open_notebook_compose="labs/open-notebook/docker-compose.yml"
  check_file "$open_notebook_compose"
  # LAB since 2026-12-05: no gateway route, its own
  # password, UI and API on the LAB bind address only.
  check_contains "$open_notebook_compose" "traefik.enable: 'false'" "open-notebook LAB must have no gateway route"
  check_contains "$open_notebook_compose" "\${LAB_HOST_BIND_IP:-127.0.0.1}:\${LAB_OPEN_NOTEBOOK_HOST_PORT:-18098}:8502" "open-notebook LAB UI must bind the LAB address"
  check_contains "$open_notebook_compose" "\${LAB_HOST_BIND_IP:-127.0.0.1}:\${LAB_OPEN_NOTEBOOK_API_HOST_PORT:-18099}:5055" "open-notebook LAB API must bind the LAB address"
  check_not_contains "$open_notebook_compose" "OPEN_NOTEBOOK_WEB_URL" "open-notebook does not support a configurable web listener"
  check_contains "$open_notebook_compose" "condition: service_healthy" "open-notebook health-gated dependency missing"
  check_contains "$open_notebook_compose" "OPEN_NOTEBOOK_PASSWORD_FILE=/run/secrets/open_notebook_password" "open-notebook password secret file missing"
  check_contains "$open_notebook_compose" "OPEN_NOTEBOOK_ENCRYPTION_KEY_FILE=/run/secrets/open_notebook_encryption_key" "open-notebook encryption key secret file missing"
  check_service_network "$open_notebook_compose" "open_notebook" "lab_open_notebook_net"
  check_service_network "$open_notebook_compose" "surrealdb" "lab_open_notebook_net"

  check_service_healthcheck "$open_notebook_compose" "surrealdb"
  check_service_healthcheck "$open_notebook_compose" "open_notebook"
}

# --- Tier 09: Platform Operations ---
check_09_platform_ops() {
  local tier="09-platform-ops"
  start_tier "$tier"
  local package
  for package in opentofu registry renovate restic; do
    check_file "infra/09-platform-ops/$package/docker-compose.yml"
  done

  # Terrakube is a standalone LAB (PROD-ADR-0022 item 9),
  # checked here from its labs/ folder.
  local terrakube_compose="labs/terrakube/docker-compose.yml"
  check_file "$terrakube_compose"
  check_file "labs/terrakube/bindings/ca-certificates/type"
  check_not_contains "$terrakube_compose" "docker.sock" "terrakube LAB executor must not bind the Docker socket"
  check_not_contains "$terrakube_compose" "traefik.enable: 'true'" "terrakube LAB must have no gateway route"
  check_contains "$terrakube_compose" '${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_TERRAKUBE_API_HOST_PORT:-18096}:8080' "terrakube LAB API must use the LAB bind address"
  check_contains "$terrakube_compose" '${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_TERRAKUBE_UI_HOST_PORT:-18097}:8080' "terrakube LAB UI must use the LAB bind address"
  check_contains "$terrakube_compose" "SPRING_CONFIG_IMPORT: optional:configtree:/run/secrets/" "terrakube LAB secrets must load through configtree"
  check_not_contains "$terrakube_compose" "_FILE: /run/secrets/Datasource" "terrakube LAB must not rely on unsupported _FILE keys"
  check_contains "$terrakube_compose" "StorageType: LOCAL" "terrakube LAB state must stay LAB-local"
  local home_net
  for home_net in edge_net mng_data_net object_net terrakube_net; do
    check_not_contains "$terrakube_compose" "  $home_net:" "terrakube LAB must not join HOME network $home_net"
  done
}

# --- Tier 10: Communication ---
check_10_communication() {
  local tier="10-communication"
  start_tier "$tier"

  # Stalwart is a standalone LAB, checked here from its labs/ folder.
  local mail_compose="labs/stalwart/docker-compose.yml"
  check_file "$mail_compose"
  check_contains "$mail_compose" "service: template-infra-readonly-med" "stalwart template inheritance missing"
  # No relaying, secret only through the wrapper; the admin UI
  # is published on the LAB bind address only and SMTP stays on the LAB network.
  check_contains "$mail_compose" '${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_STALWART_HOST_PORT:-18093}:8080' "stalwart LAB admin UI must use the LAB bind address"
  check_not_contains "$mail_compose" ":25'" "stalwart must not publish SMTP"
  check_not_contains "$mail_compose" ":587'" "stalwart must not publish submission"
  check_contains "labs/stalwart/config/plan.ndjson" '"allowRelaying":{"else":"false"' "stalwart must refuse relaying"
  check_not_contains "$mail_compose" "STALWART_RECOVERY_ADMIN" "stalwart admin credential must come from the secret file"
  check_not_contains "$mail_compose" "traefik.http" "stalwart LAB must not have a gateway route"
  check_service_network "$mail_compose" "stalwart" "lab_stalwart_net"
  check_service_healthcheck "$mail_compose" "stalwart"
}

# --- Tier 11: Quality ---
check_11_quality() {
  local tier="11-quality"
  start_tier "$tier"

  local sonarqube_compose="labs/sonarqube/docker-compose.yml"
  check_file "$sonarqube_compose"
  # SonarQube is a standalone LAB without a gateway route.
  check_contains "$sonarqube_compose" '${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_SONARQUBE_HOST_PORT:-18094}:9000' "sonarqube LAB port must use the LAB bind address"
  check_not_contains "$sonarqube_compose" "traefik.http" "sonarqube LAB must not have a gateway route"

  local wiremock_compose="labs/wiremock/docker-compose.yml"
  check_file "$wiremock_compose"
  # LAB since 2026-12-26: no gateway route; function mode binds on the LAB address only.
  check_contains "$wiremock_compose" "traefik.enable: 'false'" "wiremock LAB must have no gateway route"
  check_contains "$wiremock_compose" '${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_WIREMOCK_HOST_PORT:-18088}:8080' "wiremock admin API publication must be loopback"
  check_service_network "$wiremock_compose" "wiremock" "lab_wiremock_net"

  local pact_compose="labs/pact-broker/docker-compose.yml"
  check_file "$pact_compose"
  # LAB since 2026-12-26: self-contained LAB PostgreSQL, loopback publication, no gateway route.
  check_contains "$pact_compose" "traefik.enable: 'false'" "pact-broker LAB must have no gateway route"
  check_contains "$pact_compose" '${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_PACT_BROKER_HOST_PORT:-19292}:9292' "pact-broker publication must be loopback"
  check_contains "$pact_compose" "PACT_BROKER_ALLOW_PUBLIC_READ: 'false'" "pact-broker public read must stay disabled"
  check_service_network "$pact_compose" "pact-broker" "lab_pact_broker_net"
  check_service_network "$pact_compose" "pact-broker-pg" "lab_pact_broker_net"
  check_service_healthcheck "$pact_compose" "pact-broker-pg"
  check_service_healthcheck "$pact_compose" "pact-broker"

  local mailpit_compose="infra/11-quality/mailpit/docker-compose.yml"
  check_file "$mailpit_compose"
  check_contains "$mailpit_compose" "traefik.http.routers.mailpit-ui.middlewares: gateway-standard-chain@file,sso-errors@file,sso-auth@file" "mailpit UI auth missing"
  check_contains "$mailpit_compose" '127.0.0.1:${MAILPIT_UI_HOST_PORT:-8025}' "mailpit UI publication must be loopback"
  check_contains "$mailpit_compose" '127.0.0.1:${MAILPIT_SMTP_HOST_PORT:-1025}' "mailpit SMTP publication must be loopback"
  check_service_healthcheck "$mailpit_compose" "mailpit"
  if ! python3 - "$mailpit_compose" <<'MAILPIT_HEALTH'
import sys
import yaml

try:
    with open(sys.argv[1], encoding="utf-8") as source:
        health = yaml.safe_load(source)["services"]["mailpit"]["healthcheck"]
    valid = health.get("test") == ["CMD", "/mailpit", "readyz"] and not health.get("disable", False)
except (OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError):
    valid = False
raise SystemExit(0 if valid else 1)
MAILPIT_HEALTH
  then
    fail "mailpit healthcheck must use native CMD /mailpit readyz"
  fi

}

# --- Tier 12: Analytics ---
check_12_analytics() {
  local tier="12-analytics"
  start_tier "$tier"
  # Analytics LAB sources, outside the root under labs/.
  # Lakehouse: an edited catalog key degrades silently at run
  # time, and the table identity must never gain policy or bucket deletion.
  local table_bucket="labs/lakehouse/seaweedfs-table-bucket.sh"
  check_file "$table_bucket"
  if grep -Eq 's3tables:(\*|PutTableBucketPolicy|DeleteTableBucket)' "$table_bucket"; then
    fail "lakehouse table bucket policy must not grant policy changes or bucket deletion"
  fi
  local spark_wrapper="labs/lakehouse/spark/hyhome-spark.sh"
  check_file "$spark_wrapper"
  check_contains "$spark_wrapper" "rest.auth.type sigv4" "spark catalog must sign with SigV4"
  check_contains "$spark_wrapper" "rest.signing-name s3" "spark catalog signing name must be s3"
  check_contains "$spark_wrapper" "s3.path-style-access true" "spark S3 must use path-style access"
  check_contains "$spark_wrapper" "io-impl org.apache.iceberg.aws.s3.S3FileIO" "spark must use S3FileIO"
  local lakehouse_compose="labs/lakehouse/docker-compose.yml"
  local trino_compose="$lakehouse_compose"
  local trino_catalog="labs/lakehouse/trino/catalog/lakehouse.properties"
  check_file "$trino_compose"
  check_file "$trino_catalog"
  check_contains "$trino_compose" '127.0.0.1:${LAB_TRINO_HOST_PORT:-18090}:8080' "trino unauthenticated HTTP API must be loopback"
  check_not_contains "$lakehouse_compose" "traefik.http" "lakehouse LAB must not have a gateway route"
  check_not_contains "$lakehouse_compose" "traefik.enable: 'true'" "lakehouse LAB must not enable a gateway route"
  check_contains "$trino_catalog" "iceberg.rest-catalog.security=SIGV4" "trino catalog must sign with SigV4"
  check_contains "$trino_catalog" "iceberg.rest-catalog.signing-name=s3" "trino catalog signing name must be s3"
  check_contains "$trino_catalog" 's3.aws-secret-key=${ENV:AWS_SECRET_ACCESS_KEY}' "trino S3 secret must come from the environment"
  local flink_compose="$lakehouse_compose"
  local flink_wrapper="labs/lakehouse/flink/hyhome-flink.sh"
  check_file "$flink_compose"
  check_file "$flink_wrapper"
  check_contains "$flink_compose" '127.0.0.1:${LAB_FLINK_HOST_PORT:-18091}:8081' "flink unauthenticated REST API must be loopback"
  check_contains "$flink_compose" "web.submit.enable=false" "flink must refuse JAR upload through the REST API"
  check_contains "$flink_wrapper" "'rest.auth.type' = 'sigv4'" "flink catalog must sign with SigV4"
  check_contains "$flink_wrapper" "'rest.signing-name' = 's3'" "flink catalog signing name must be s3"
  check_contains "$flink_wrapper" "'io-impl' = 'org.apache.iceberg.aws.s3.S3FileIO'" "flink must use S3FileIO"
  # The lakehouse file is shared with Trino/Flink (which publish ports) and
  # Spark (which also uses template-job-med), so read only the GX block.
  local gx_compose="$lakehouse_compose"
  check_service_contains "$gx_compose" great-expectations "GX_ANALYTICS_ENABLED: 'false'" "great-expectations must not send usage events"
  check_service_contains "$gx_compose" great-expectations "./great-expectations/suites:/opt/hyhome/suites:ro" "great-expectations suites must be read-only"
  check_service_not_contains "$gx_compose" great-expectations "ports:" "great-expectations must not publish a port"
  check_service_contains "$gx_compose" great-expectations "service: template-job-med" "great-expectations must use the read-only job template"
  # Superset: native Keycloak OIDC, secrets from files only.
  local superset_compose="labs/superset/docker-compose.yml"
  local superset_config="labs/superset/superset_config.py"
  check_file "$superset_compose"
  check_file "$superset_config"
  check_contains "$superset_config" "AUTH_TYPE = AUTH_OAUTH" "superset must log in through Keycloak OIDC"
  check_contains "$superset_config" 'AUTH_USER_REGISTRATION_ROLE = "Gamma"' "superset self-registration must grant no data access"
  check_contains "$superset_config" '"code_challenge_method": "S256"' "superset OIDC must use PKCE"
  check_contains "$superset_config" 'SECRET_KEY = _secret("superset_secret_key")' "superset signing key must come from a secret file"
  check_not_contains "$superset_compose" "SUPERSET_SECRET_KEY" "superset signing key must not be an environment variable"
  check_contains "$superset_compose" '${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_SUPERSET_HOST_PORT:-18092}:8088' "superset LAB port must use the LAB bind address"
  check_not_contains "$superset_compose" "traefik.http" "superset LAB must not have a gateway route"
  check_not_contains "$superset_compose" "sso-auth" "superset double-auth middleware must not be enabled"
  local dbt_compose="labs/dbt/docker-compose.yml"
  check_file "$dbt_compose"
  check_contains "$dbt_compose" "service: template-job-med" "dbt must use the read-only job template"
  check_contains "$dbt_compose" "./projects:/workspace:ro" "dbt project must remain read-only"
  check_contains "$dbt_compose" "./profiles:/config:ro" "dbt profiles must remain read-only"
}

# --- Tier 13: Experience ---
check_13_experience() {
  local tier="13-experience"
  start_tier "$tier"

  # Storybook is a standalone LAB since 2026-12-10,
  # checked here from its labs/ folder: no gateway route, no HOME network,
  # ports on the LAB bind address only.
  local compose_file="labs/storybook/docker-compose.yml"
  check_file "$compose_file"
  check_contains "$compose_file" "traefik.enable: 'false'" "storybook LAB must not join the gateway"
  check_not_contains "$compose_file" "traefik.http.routers" "storybook LAB must not declare a gateway route"
  check_contains "$compose_file" "'\${LAB_HOST_BIND_IP:-127.0.0.1}:\${LAB_STORYBOOK_HOST_PORT:-18100}:8080'" "storybook port must bind the LAB address"
  check_service_network "$compose_file" "storybook" "lab_storybook_net"
  check_service_network "$compose_file" "storybook-mcp" "lab_storybook_net"
  check_service_healthcheck "$compose_file" "storybook"
  check_service_healthcheck "$compose_file" "storybook-mcp"
}

run_tier() {
  local tier="$1"

  case "$tier" in
  01-gateway | gateway) check_01_gateway ;;
  02-auth | auth) check_02_auth ;;
  03-security | security) check_03_security ;;
  04-data | data) check_04_data ;;
  05-messaging | messaging) check_05_messaging ;;
  06-observability | observability | obs) check_06_observability ;;
  07-workflow | workflow) check_07_workflow ;;
  08-ai | ai) check_08_ai ;;
  09-platform-ops | platform-ops) check_09_platform_ops ;;
  10-communication | communication | comm) check_10_communication ;;
  11-quality | quality) check_11_quality ;;
  12-analytics | analytics) check_12_analytics ;;
  13-experience | experience) check_13_experience ;;
  -h | --help)
    usage
    exit 0
    ;;
  *)
    echo "Unknown hardening tier: $tier" >&2
    usage >&2
    exit 2
    ;;
  esac
}

main() {
  local exit_code=0

  if [[ "${1:-}" == "--resolve-compose-service-image" ]]; then
    shift
    resolve_compose_service_image_cli "$@"
    return
  fi

  if [[ "$#" -eq 0 ]]; then
    run_tier 01-gateway
    run_tier 02-auth
    run_tier 03-security
    run_tier 04-data
    run_tier 05-messaging
    run_tier 06-observability
    run_tier 07-workflow
    run_tier 08-ai
    run_tier 09-platform-ops
    run_tier 10-communication
    run_tier 11-quality
    run_tier 12-analytics
    run_tier 13-experience
  else
    local tier
    for tier in "$@"; do
      run_tier "$tier"
    done
  fi

  echo ""
  echo "-----------------------------------"
  if report_status; then
    exit_code=0
  else
    exit_code=1
  fi

  exit "$exit_code"
}

main "$@"
