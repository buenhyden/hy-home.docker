#!/bin/sh
# Offline OpenBao server certificate issuance (SPEC-0003 W1, PROD-ADR-0024).
#
#   issue-server-cert.sh issue [--owner UID:GID] ROOT_CERT ROOT_KEY MATERIAL_DIR STAGING_DIR
#     Issue a new server key and a one-year certificate from the shared root
#     into STAGING_DIR (which must not exist), with copies of the live ca.pem
#     and, under STAGING_DIR/rollback/, the live server.pem and server-key.pem.
#     The live MATERIAL_DIR is only read.
#   issue-server-cert.sh install-staged [--owner UID:GID] MATERIAL_DIR STAGING_DIR
#     Re-verify a staged set without the root key, confirm the rollback copies
#     still equal the live files, then replace the live pair file by file.
#
# The owner runs it on the HOME host outside every container. It makes no
# network or OpenBao call, never copies or writes the root key, refuses an
# encrypted root key (no passphrase is ever read), uses a random serial (no
# .srl file) and prints only check names. The default owner 100:1000 is the
# server's native user; installing into the live directory needs root.
set +x
set -eu
umask 077
fail() { printf 'TLS_ISSUE FAIL check=%s\n' "$1"; exit 1; }
run() { timeout 30 "$@" >/dev/null 2>&1; }

command -v openssl >/dev/null 2>&1 || fail openssl
command -v timeout >/dev/null 2>&1 || fail timeout
[ "$#" -ge 1 ] || fail arguments
mode=$1
shift
owner=100:1000
if [ "${1:-}" = --owner ]; then
  [ "$#" -ge 2 ] || fail arguments
  owner=$2
  shift 2
fi
case "$owner" in *[!0-9:]* | :* | *: | *:*:*) fail owner ;; *:*) ;; *) fail owner ;; esac
group=${owner#*:}

absolute() { case "$1" in /*) ;; *) fail absolute-path ;; esac; }
regular() { [ -f "$1" ] && [ ! -L "$1" ] && [ -s "$1" ] || fail "$2"; }

# Checks shared by both modes: chain and SANs against the given root, exact SAN
# and EKU, key match, a one-year lifetime and the ADR look-ahead thresholds.
verify_set() {
  ca=$1/ca.pem
  cert=$1/server.pem
  key=$1/server-key.pem
  for f in "$ca" "$cert" "$key"; do regular "$f" material-file; done
  run openssl x509 -in "$ca" -checkend 15552000 -noout || fail ca-expiry
  run openssl x509 -in "$cert" -checkend 2592000 -noout || fail server-expiry
  run openssl x509 -in "$cert" -checkend 30240000 -noout || fail lifetime
  ! run openssl x509 -in "$cert" -checkend 31708800 -noout || fail lifetime
  run openssl verify -CAfile "$ca" -purpose sslserver -verify_hostname openbao "$cert" || fail chain-san
  run openssl verify -CAfile "$ca" -purpose sslserver -verify_ip 127.0.0.1 "$cert" || fail loopback-san
  san=$(timeout 30 openssl x509 -in "$cert" -noout -ext subjectAltName 2>/dev/null | sed -n 2p | tr -d ' ') || fail san
  [ "$san" = "DNS:openbao,IPAddress:127.0.0.1" ] || fail san
  eku=$(timeout 30 openssl x509 -in "$cert" -noout -ext extendedKeyUsage 2>/dev/null | sed -n 2p | tr -d ' ') || fail eku
  [ "$eku" = "TLSWebServerAuthentication" ] || fail eku
  unset san eku
  cert_public=$(timeout 30 openssl x509 -in "$cert" -pubkey -noout 2>/dev/null) || fail cert-public
  key_public=$(timeout 30 openssl pkey -in "$key" -pubout -passin pass: 2>/dev/null) || fail key-public
  [ -n "$cert_public" ] && [ "$cert_public" = "$key_public" ] || fail key-match
  unset cert_public key_public
}

# The key is group-readable by the server's group; certificates are public.
set_modes() {
  chmod 0644 "$1/$2" && chmod 0640 "$1/$3" || fail mode
  chown "$owner" "$1/$2" "$1/$3" 2>/dev/null ||
    chgrp "$group" "$1/$2" "$1/$3" 2>/dev/null || fail owner
  [ "$(stat -c %g "$1/$3")" = "$group" ] || fail owner
}

case "$mode" in
issue)
  [ "$#" -eq 4 ] || fail arguments
  root_cert=$1 root_key=$2 material=$3 staging=$4
  for p in "$root_cert" "$root_key" "$material" "$staging"; do absolute "$p"; done
  regular "$root_cert" root-file
  regular "$root_key" root-file
  [ -d "$material" ] && [ ! -L "$material" ] || fail material-directory
  [ ! -e "$staging" ] || fail staging-exists
  run openssl pkey -in "$root_key" -passin pass: -noout || fail root-key-encrypted
  root_public=$(timeout 30 openssl x509 -in "$root_cert" -pubkey -noout 2>/dev/null) || fail root-public
  key_public=$(timeout 30 openssl pkey -in "$root_key" -pubout -passin pass: 2>/dev/null) || fail root-public
  [ "$root_public" = "$key_public" ] || fail root-key-match
  unset root_public key_public
  cmp -s "$root_cert" "$material/ca.pem" || fail root-not-live-ca

  mkdir -m 0750 "$staging" "$staging/rollback" || fail staging
  work=$(mktemp -d) || fail staging
  trap 'rm -f "$work/server.csr" "$work/ext.cnf"; rmdir "$work" 2>/dev/null || true' 0 HUP INT TERM
  for name in server.pem server-key.pem; do
    regular "$material/$name" material-file
    cp -p "$material/$name" "$staging/rollback/$name" || fail rollback
    cmp -s "$material/$name" "$staging/rollback/$name" || fail rollback
  done
  cp "$material/ca.pem" "$staging/ca.pem" && chmod 0644 "$staging/ca.pem" || fail staging
  run openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$staging/server-key.pem" || fail keygen
  run openssl req -new -key "$staging/server-key.pem" -subj /CN=openbao -out "$work/server.csr" || fail csr
  printf '%s\n' basicConstraints=critical,CA:FALSE keyUsage=critical,digitalSignature \
    extendedKeyUsage=serverAuth subjectAltName=DNS:openbao,IP:127.0.0.1 >"$work/ext.cnf" || fail csr
  serial=0x01$(od -An -N18 -tx1 /dev/urandom | tr -d ' \n') || fail serial
  run openssl x509 -req -in "$work/server.csr" -CA "$root_cert" -CAkey "$root_key" -passin pass: \
    -set_serial "$serial" -days 365 -sha256 -extfile "$work/ext.cnf" -out "$staging/server.pem" || fail sign
  set_modes "$staging" server.pem server-key.pem
  verify_set "$staging"
  printf 'TLS_ISSUE PASS mode=staged checks=root-key,rollback,lifetime,expiry,chain,SAN,EKU,key-match\n'
  ;;
install-staged)
  [ "$#" -eq 2 ] || fail arguments
  material=$1 staging=$2
  absolute "$material"
  absolute "$staging"
  [ -d "$material" ] && [ ! -L "$material" ] || fail material-directory
  verify_set "$staging"
  cmp -s "$staging/ca.pem" "$material/ca.pem" || fail ca-changed
  for name in server.pem server-key.pem; do
    cmp -s "$staging/rollback/$name" "$material/$name" || fail live-changed
  done
  cp "$staging/server.pem" "$material/.server.pem.new" || fail install
  cp "$staging/server-key.pem" "$material/.server-key.pem.new" || fail install
  set_modes "$material" .server.pem.new .server-key.pem.new
  mv -f "$material/.server-key.pem.new" "$material/server-key.pem" || fail install
  if ! mv -f "$material/.server.pem.new" "$material/server.pem"; then
    # Keep the live pair consistent: put the previous key back.
    cp -p "$staging/rollback/server-key.pem" "$material/server-key.pem" || true
    fail install-rolled-back
  fi
  verify_set "$material"
  printf 'TLS_ISSUE PASS mode=installed checks=staged-set,rollback-equal,installed-set\n'
  ;;
*) fail arguments ;;
esac
