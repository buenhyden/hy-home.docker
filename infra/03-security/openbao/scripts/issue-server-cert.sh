#!/bin/sh
# Offline OpenBao server certificate issuance (RUN-0105 Server Certificate Rotation, POL-0085).
#
#   issue-server-cert.sh issue [--owner UID:GID] ROOT_CERT ROOT_KEY MATERIAL_DIR STAGING_DIR
#     Issue a new server key and a one-year certificate from the shared root
#     into STAGING_DIR (which must not exist; its parent must not be writable
#     by group or others), with a copy of the live ca.pem and, under
#     STAGING_DIR/rollback/, byte copies of the live server.pem and
#     server-key.pem. The live MATERIAL_DIR is only read. A failure removes the
#     staging directory it created. Keep STAGING_DIR outside the git checkout.
#   issue-server-cert.sh install-staged [--owner UID:GID] MATERIAL_DIR STAGING_DIR
#     Re-verify a staged set without the root key, confirm the rollback copies
#     still equal the live files, then replace the live pair through fresh
#     temporary files. Any failure after the first replacement restores both
#     files from the rollback copies; check names ending in -rolled-back mean
#     the live pair was restored, rollback-failed means it was not.
#
# The owner runs it on the HOME host outside every container. It makes no
# network or OpenBao call, never copies or writes the root key, refuses an
# encrypted root key (no passphrase is ever read), uses a random serial (no
# .srl file) and prints only check names. The default owner 100:1000 is the
# server's native user; installing into the live directory needs root. The
# staged set must be installed within about 15 days of issue (the 350-day
# lifetime floor). Rolling back after a successful install is a manual copy
# of STAGING_DIR/rollback/* (RUN-0105), because the old certificate is already
# inside the 30-day look-ahead.
set +x
set -eu
umask 077
fail() { printf 'TLS_ISSUE FAIL check=%s\n' "$1"; exit 1; }
run() { timeout 30 "$@" >/dev/null 2>&1; }
quiet() { "$@" >/dev/null 2>&1; }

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
# A directory nobody but its owner can write: no planted names or renames.
private_dir() {
  [ -d "$1" ] && [ ! -L "$1" ] || fail "$2"
  [ -z "$(find "$1" -maxdepth 0 -perm /022 2>/dev/null)" ] || fail "$2"
}

# Checks shared by both modes: chain and SANs against the given root, exact SAN
# and EKU, key match, a one-year lifetime and the POL-0085-R118 look-ahead thresholds.
verify_set() {
  ca=$1/ca.pem
  cert=$1/server.pem
  key=$1/server-key.pem
  for f in "$ca" "$cert" "$key"; do [ -f "$f" ] && [ ! -L "$f" ] && [ -s "$f" ] || return 1; done
  run openssl x509 -in "$ca" -checkend 15552000 -noout || { failed="ca-expiry"; return 1; }
  run openssl x509 -in "$cert" -checkend 2592000 -noout || { failed="server-expiry"; return 1; }
  run openssl x509 -in "$cert" -checkend 30240000 -noout || { failed="lifetime"; return 1; }
  ! run openssl x509 -in "$cert" -checkend 31708800 -noout || { failed="lifetime"; return 1; }
  run openssl verify -CAfile "$ca" -purpose sslserver -verify_hostname openbao "$cert" || { failed="chain-san"; return 1; }
  run openssl verify -CAfile "$ca" -purpose sslserver -verify_ip 127.0.0.1 "$cert" || { failed="loopback-san"; return 1; }
  san=$(timeout 30 openssl x509 -in "$cert" -noout -ext subjectAltName 2>/dev/null | sed -n 2p | tr -d ' ')
  [ "$san" = "DNS:openbao,IPAddress:127.0.0.1" ] || { failed="san"; return 1; }
  eku=$(timeout 30 openssl x509 -in "$cert" -noout -ext extendedKeyUsage 2>/dev/null | sed -n 2p | tr -d ' ')
  [ "$eku" = "TLSWebServerAuthentication" ] || { failed="eku"; return 1; }
  cert_public=$(timeout 30 openssl x509 -in "$cert" -pubkey -noout 2>/dev/null) || { failed="cert-public"; return 1; }
  key_public=$(timeout 30 openssl pkey -in "$key" -pubout -passin pass: 2>/dev/null) || { failed="key-public"; return 1; }
  [ -n "$cert_public" ] && [ "$cert_public" = "$key_public" ] || { failed="key-match"; return 1; }
  unset san eku cert_public key_public
}
check_set() { failed="material-file"; verify_set "$1" || fail "$failed"; }

# The key is group-readable by the server's group; certificates are public.
set_modes() {
  quiet chmod 0644 "$1" && quiet chmod 0640 "$2" || return 1
  quiet chown "$owner" "$1" "$2" || quiet chgrp "$group" "$1" "$2" || return 1
  [ "$(stat -c %g "$2" 2>/dev/null)" = "$group" ]
}

case "$mode" in
issue)
  [ "$#" -eq 4 ] || fail arguments
  root_cert=$1 root_key=$2 material=$3 staging=$4
  for p in "$root_cert" "$root_key" "$material" "$staging"; do absolute "$p"; done
  regular "$root_cert" root-file
  regular "$root_key" root-file
  [ -d "$material" ] && [ ! -L "$material" ] || fail material-directory
  [ ! -e "$staging" ] && [ ! -L "$staging" ] || fail staging-exists
  private_dir "$(dirname "$staging")" staging-parent
  run openssl pkey -in "$root_key" -passin pass: -noout || fail root-key-encrypted
  root_public=$(timeout 30 openssl x509 -in "$root_cert" -pubkey -noout 2>/dev/null) || fail root-public
  key_public=$(timeout 30 openssl pkey -in "$root_key" -pubout -passin pass: 2>/dev/null) || fail root-public
  [ "$root_public" = "$key_public" ] || fail root-key-match
  unset root_public key_public
  cmp -s "$root_cert" "$material/ca.pem" || fail root-not-live-ca
  regular "$material/server.pem" material-file
  regular "$material/server-key.pem" material-file

  quiet mkdir -m 0700 "$staging" || fail staging
  work=$(mktemp -d 2>/dev/null) || { rmdir "$staging" 2>/dev/null; fail staging; }
  done_ok=0
  # On any failure remove what this run created; never touch the live directory.
  cleanup() {
    rm -f "$work/server.csr" "$work/ext.cnf" 2>/dev/null
    rmdir "$work" 2>/dev/null || true
    [ "$done_ok" -eq 1 ] || rm -r -- "$staging" 2>/dev/null || true
  }
  trap cleanup 0
  trap 'exit 1' HUP INT TERM
  quiet mkdir -m 0700 "$staging/rollback" || fail staging
  for name in server.pem server-key.pem; do
    quiet cp -p "$material/$name" "$staging/rollback/$name" || fail rollback
    cmp -s "$material/$name" "$staging/rollback/$name" || fail rollback
  done
  quiet cp "$material/ca.pem" "$staging/ca.pem" && quiet chmod 0644 "$staging/ca.pem" || fail staging
  run openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$staging/server-key.pem" || fail keygen
  run openssl req -new -key "$staging/server-key.pem" -subj /CN=openbao -out "$work/server.csr" || fail csr
  printf '%s\n' basicConstraints=critical,CA:FALSE keyUsage=critical,digitalSignature \
    extendedKeyUsage=serverAuth subjectAltName=DNS:openbao,IP:127.0.0.1 >"$work/ext.cnf" || fail csr
  serial=0x01$(od -An -N18 -tx1 /dev/urandom 2>/dev/null | tr -d ' \n')
  [ "${#serial}" -eq 40 ] || fail serial
  run openssl x509 -req -in "$work/server.csr" -CA "$root_cert" -CAkey "$root_key" -passin pass: \
    -set_serial "$serial" -days 365 -sha256 -extfile "$work/ext.cnf" -out "$staging/server.pem" || fail sign
  set_modes "$staging/server.pem" "$staging/server-key.pem" || fail owner
  check_set "$staging"
  # The owner's non-root preflight reads the staged set through the group.
  quiet chgrp "$group" "$staging" "$staging/rollback" && quiet chmod 0750 "$staging" "$staging/rollback" || fail staging
  done_ok=1
  printf 'TLS_ISSUE PASS mode=staged checks=root-key,rollback,lifetime,expiry,chain,SAN,EKU,key-match\n'
  ;;
install-staged)
  [ "$#" -eq 2 ] || fail arguments
  material=$1 staging=$2
  absolute "$material"
  absolute "$staging"
  private_dir "$material" material-directory
  check_set "$staging"
  cmp -s "$staging/ca.pem" "$material/ca.pem" || fail ca-changed
  for name in server.pem server-key.pem; do
    regular "$staging/rollback/$name" rollback
    cmp -s "$staging/rollback/$name" "$material/$name" || fail live-changed
  done
  # Fresh names created by mktemp (O_EXCL): nothing planted is written through.
  new_cert=$(mktemp "$material/.server.pem.XXXXXX" 2>/dev/null) || fail install
  new_key=$(mktemp "$material/.server-key.pem.XXXXXX" 2>/dev/null) || { rm -f "$new_cert"; fail install; }
  touched=0
  restore() {
    for name in server.pem server-key.pem; do
      back=$(mktemp "$material/.$name.rollback.XXXXXX" 2>/dev/null) || return 1
      { cat "$staging/rollback/$name" >"$back" && cmp -s "$staging/rollback/$name" "$back" &&
        quiet chmod --reference="$staging/rollback/$name" "$back" &&
        { quiet chown --reference="$staging/rollback/$name" "$back" || quiet chgrp "$group" "$back"; } &&
        quiet mv -f "$back" "$material/$name"; } || { rm -f "$back"; return 1; }
    done
    for name in server.pem server-key.pem; do
      cmp -s "$staging/rollback/$name" "$material/$name" || return 1
    done
  }
  abort() {
    rm -f "$new_cert" "$new_key" 2>/dev/null
    if [ "$touched" -eq 1 ]; then
      if restore; then fail "$1-rolled-back"; else fail rollback-failed; fi
    fi
    fail "$1"
  }
  trap 'abort interrupted' HUP INT TERM
  { cat "$staging/server.pem" >"$new_cert" && cat "$staging/server-key.pem" >"$new_key"; } 2>/dev/null || abort install
  cmp -s "$staging/server.pem" "$new_cert" && cmp -s "$staging/server-key.pem" "$new_key" || abort install
  set_modes "$new_cert" "$new_key" || abort owner
  touched=1
  quiet mv -f "$new_key" "$material/server-key.pem" || abort install
  quiet mv -f "$new_cert" "$material/server.pem" || abort install
  failed="material-file"
  verify_set "$material" || abort "installed-$failed"
  trap - HUP INT TERM
  printf 'TLS_ISSUE PASS mode=installed checks=staged-set,rollback-equal,installed-set\n'
  ;;
*) fail arguments ;;
esac
