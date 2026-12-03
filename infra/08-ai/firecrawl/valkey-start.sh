#!/bin/sh
# Firecrawl queue store (SPEC-0276 TSK-0034). The ACL holds only SHA-256
# hashes: the default user is Firecrawl's, and fcinspector is RedisInsight's
# read-only user (the same grants as mnginspector on mng-valkey). Queue keys
# must never be evicted, so noeviction with append-only persistence.
set -eu

hash_of() {
  file="/run/secrets/$1"
  [ -r "$file" ] || { echo "firecrawl-redis: secret $1 missing" >&2; exit 64; }
  value=$(tr -d '\r\n' < "$file")
  case "$value" in
    '' | *[!A-Za-z0-9]*) echo "firecrawl-redis: secret $1 must be alphanumeric" >&2; exit 64 ;;
  esac
  [ "${#value}" -ge 16 ] || { echo "firecrawl-redis: secret $1 is too short" >&2; exit 64; }
  printf '%s' "$value" | sha256sum | cut -d ' ' -f 1
}

umask 077
default_hash=$(hash_of firecrawl_redis_password)
inspector_hash=$(hash_of firecrawl_redis_inspector_password)
[ "$default_hash" != "$inspector_hash" ] || { echo 'firecrawl-redis: passwords must differ' >&2; exit 64; }
{
  printf 'user default on #%s ~* &* +@all\n' "$default_hash"
  printf 'user fcinspector on #%s ~* resetchannels -@all +@read +@connection -@dangerous +info\n' "$inspector_hash"
} > /tmp/users.acl
exec valkey-server --aclfile /tmp/users.acl --dir /data --appendonly yes \
  --maxmemory 192mb --maxmemory-policy noeviction --save ''
