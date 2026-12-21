#!/usr/bin/env bash
# Probe battery for the OpenBao native TLS contract (RUN-0105 "Native TLS probes").
#   native-tls-probes.sh tls            three trust paths, IP-SAN, wrong CA, wrong name, expiry, denial
#   native-tls-probes.sh audit-failure  a scratch server refuses requests once its only audit device fails
# It handles no token, share or key of HOME. "tls" sends only unauthenticated requests to the
# live server; the scratch server has no network and its data is gone when it exits. Output is
# "PROBE PASS|FAIL <name>" lines; exit 0 only when every probe passes.
set +x
set -uo pipefail
umask 077

GATEWAY=openbao.hy.home.arpa
CONNECT_IP=${CONNECT_IP:-192.168.0.13}
pass() { echo "PROBE PASS $1"; }
fail() { echo "PROBE FAIL $1"; : >"$work/failed"; }
# expect <name> <text the output must hold> <command...>: a refusal counts only with its exact reason.
# Probes run side by side, because each client container takes seconds to start.
expect() {
  local name=$1 text=$2 out
  shift 2
  {
    out="$("$@" 2>&1)" # a refused client exits nonzero, so only its text decides
    if grep -qE -- "$text" <<<"$out"; then pass "$name"; else fail "$name"; fi
  } &
  probes+=("$!")
}
probes=()

usage() { echo "usage: $0 tls|audit-failure" >&2; exit 2; }
[ "$#" -eq 1 ] || usage
unset DOCKER_HOST DOCKER_CONTEXT DOCKER_CONFIG
case "$1" in tls | audit-failure) ;; *) usage ;; esac
image="$(docker inspect -f '{{.Image}}' openbao)" || exit 1
work="$(mktemp -d)" || exit 1
server_pid=
trap '[ -z "$server_pid" ] || kill "$server_pid" 2>/dev/null; rm -r -- "$work"' EXIT

case "$1" in
tls)
  ca="$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/openbao/tls/ca.pem"}}{{.Source}}{{end}}{{end}}' openbao)"
  mkdir "$work/ca" && cp -- "$ca" "$work/ca/ca.pem" || exit 1
  # Throwaway material: another CA, and an expired leaf from it.
  { openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 2 -subj /CN=probe-other-ca \
      -keyout "$work/other.key" -out "$work/ca/other.pem" &&
    openssl req -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -subj /CN=openbao \
      -keyout "$work/old.key" -out "$work/old.csr" &&
    printf 'subjectAltName=DNS:openbao\n' >"$work/san" &&
    : >"$work/index" && echo 01 >"$work/serial" && printf '[ca]\ndefault_ca=c\n[c]\ndatabase=%s/index\nnew_certs_dir=%s\nserial=%s/serial\npolicy=p\n[p]\ncommonName=supplied\n' \
      "$work" "$work" "$work" >"$work/ca.cnf" &&
    openssl ca -batch -config "$work/ca.cnf" -in "$work/old.csr" -cert "$work/ca/other.pem" -keyfile "$work/other.key" \
      -md sha256 -startdate 20200101000000Z -enddate 20200102000000Z -extfile "$work/san" -notext -out "$work/old.pem"; } \
    >/dev/null 2>&1 || { echo "throwaway certificates failed" >&2; exit 1; }
  mkdir "$work/empty"
  chmod 755 "$work" "$work/ca" && chmod 644 "$work"/ca/*.pem || exit 1
  # The same image as a client: in the server's own network namespace, or as a peer.
  peer="$(docker network ls --format '{{.Name}}' | grep -x secrets_net)" || { echo "secrets_net not found" >&2; exit 1; }
  # shellcheck disable=SC2317 # called through expect
  client() {
    docker run --rm --pull never --read-only --cap-drop ALL --security-opt no-new-privileges --network "$1" \
      -v "$work/ca:/ca:ro" --entrypoint /usr/bin/bao "$image" status "${@:2}"
  }
  ok='^Sealed +false'
  other='signed by unknown authority'
  name='certificate is valid for .*not wrong\.invalid'
  local_url=https://127.0.0.1:8200 peer_url=https://openbao:8200
  expect loopback-name-openbao "$ok" client container:openbao -address=$local_url -tls-server-name=openbao -ca-cert=/ca/ca.pem
  expect loopback-ip-san "$ok" client container:openbao -address=$local_url -ca-cert=/ca/ca.pem
  expect loopback-wrong-ca "$other" client container:openbao -address=$local_url -tls-server-name=openbao -ca-cert=/ca/other.pem
  expect loopback-wrong-name "$name" client container:openbao -address=$local_url -tls-server-name=wrong.invalid -ca-cert=/ca/ca.pem
  expect network-name-openbao "$ok" client "$peer" -address=$peer_url -ca-cert=/ca/ca.pem
  expect network-wrong-ca "$other" client "$peer" -address=$peer_url -ca-cert=/ca/other.pem
  expect network-wrong-name "$name" client "$peer" -address=$peer_url -tls-server-name=wrong.invalid -ca-cert=/ca/ca.pem
  # --capath: curl otherwise also trusts the host's CA directory, which may hold this root.
  # shellcheck disable=SC2317 # called through expect
  web() {
    /usr/bin/curl -q -sS -m 10 --noproxy '*' --proto =https --cacert "$work/ca/$1" --capath "$work/empty" \
      --resolve "$2:443:$CONNECT_IP" "https://$2/v1/$3"
  }
  expect gateway-name '"sealed":false' web ca.pem "$GATEWAY" sys/seal-status
  expect gateway-wrong-ca 'unable to get (local )?issuer certificate|self.signed certificate' web other.pem "$GATEWAY" sys/seal-status
  expect gateway-wrong-name 'no alternative certificate subject name' web ca.pem wrong.invalid sys/seal-status
  expect denied-without-token '"errors":\["permission denied"\]' web ca.pem "$GATEWAY" sys/policies/acl
  # Expiry: a real handshake with the expired leaf, trusted CA and right name.
  port=$((20000 + RANDOM % 20000))
  openssl s_server -accept "127.0.0.1:$port" -cert "$work/old.pem" -key "$work/old.key" -www >/dev/null 2>&1 &
  server_pid=$!
  sleep 1
  expect expired-certificate-refused 'certificate has expired' \
    /usr/bin/curl -q -sS -m 10 --noproxy '*' --cacert "$work/ca/other.pem" --capath "$work/empty" --resolve "openbao:$port:127.0.0.1" "https://openbao:$port/"
  wait "${probes[@]}"
  ;;
audit-failure)
  # The audit device sits on a 64 KiB tmpfs, so ordinary requests fill it.
  cat >"$work/config.json" <<'JSON'
{"disable_mlock":true,"storage":{"inmem":{}},"listener":[{"tcp":{"address":"127.0.0.1:8200","tls_disable":true}}],
 "audit":[{"type":"file","path":"probe","options":{"file_path":"/audit/audit.json","mode":"0600"}}]}
JSON
  cat >"$work/run.sh" <<'SH'
set -u
export BAO_ADDR=http://127.0.0.1:8200 HOME=/tmp
bao server -config=/probe/config.json >/tmp/log 2>&1 &
n=0; until bao status 2>/dev/null | grep -q '^Initialized'; do n=$((n + 1)); [ "$n" -lt 40 ] || exit 1; sleep 0.25; done
bao operator init -key-shares=1 -key-threshold=1 >/tmp/init || exit 1
key="$(sed -n 's/^Unseal Key 1: //p' /tmp/init)"
bao operator unseal "$key" >/dev/null || exit 1
export BAO_TOKEN="$(sed -n 's/^Initial Root Token: //p' /tmp/init)"
n=0; until bao token lookup >/dev/null 2>&1; do n=$((n + 1)); [ "$n" -lt 40 ] || exit 1; sleep 0.25; done
echo before=served
grep -q 'failed to audit request' /tmp/log || echo log=clean-before
n=0; while bao token lookup >/dev/null 2>/tmp/err; do n=$((n + 1)); [ "$n" -lt 400 ] || { echo after=served; exit 1; }; done
if bao token lookup >/dev/null 2>/tmp/err; then echo after=served; else echo after=refused; fi
grep -q 'failed to audit request: path=auth/token/lookup-self' /tmp/log && echo log=audit-refused-the-request
bao status | grep -q '^Sealed *false' && echo server=unsealed
SH
  chmod 755 "$work" && chmod 644 "$work/config.json" "$work/run.sh" || exit 1
  out="$(timeout 120 docker run --rm --pull never --read-only --cap-drop ALL --security-opt no-new-privileges --network none \
    --user 100:1000 --tmpfs /tmp:size=8m,mode=1777 --tmpfs /audit:size=64k,mode=1777 -v "$work:/probe:ro" \
    --entrypoint /bin/sh "$image" /probe/run.sh 2>/dev/null)"
  for want in before=served log=clean-before after=refused log=audit-refused-the-request server=unsealed; do
    if grep -qx "$want" <<<"$out"; then pass "audit-$want"; else fail "audit-$want"; fi
  done
  ;;
esac
[ ! -e "$work/failed" ] || exit 1
echo "PROBES PASS $1"
