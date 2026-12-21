#!/bin/sh
# Compare one HMAC field of a COPIED OpenBao audit record with the value
# sys/audit-hash computes (RUN-0105 Native TLS Probes, the tampered-HMAC check).
#
#   bao write -field=hash sys/audit-hash/p01-file input=... |
#     audit-hmac-check.sh RECORD_COPY JQ_FIELD
#
# RECORD_COPY is one JSON line copied out of audit.json into a private file;
# the live audit log is never opened by this script and never modified.
# JQ_FIELD is a jq path such as .auth.accessor. The expected hash arrives on
# stdin so it is never an argument. Output is AUDIT_HMAC MATCH or MISMATCH (or
# FAIL check=...) and never contains a value. Exit 0 only on MATCH.
set +x
set -eu
umask 077
fail() { printf 'AUDIT_HMAC FAIL check=%s\n' "$1"; exit 2; }

[ "$#" -eq 2 ] || fail arguments
record=$1 field=$2
command -v jq >/dev/null 2>&1 || fail jq
[ -f "$record" ] && [ ! -L "$record" ] && [ -s "$record" ] || fail record-file
case "$field" in .[A-Za-z_]*) ;; *) fail field ;; esac
case "$field" in *[!A-Za-z0-9_.]*) fail field ;; esac

expected=$(head -c 512 | tr -d '\r\n')
case "$expected" in hmac-sha256:*) ;; *) fail expected ;; esac
[ "$(wc -l <"$record")" -le 1 ] || fail one-record
actual=$(jq -r "$field // empty" <"$record" 2>/dev/null) || fail record-json
case "$actual" in hmac-sha256:*) ;; *) fail field-not-hmac ;; esac

if [ "$actual" = "$expected" ]; then
  unset actual expected
  printf 'AUDIT_HMAC MATCH\n'
  exit 0
fi
unset actual expected
printf 'AUDIT_HMAC MISMATCH\n'
exit 1
