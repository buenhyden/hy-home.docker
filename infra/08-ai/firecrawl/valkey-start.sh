#!/bin/sh
# Firecrawl queue store (SPEC-0276 TSK-0034). The ACL holds only the SHA-256
# of the firecrawl_redis_password secret; queue keys must never be evicted,
# so noeviction with append-only persistence under the container cap.
set -eu
file=/run/secrets/firecrawl_redis_password
[ -r "$file" ] || { echo 'firecrawl-redis: secret missing' >&2; exit 64; }
password=$(tr -d '\r\n' < "$file")
case "$password" in
  '' | *[!A-Za-z0-9]*) echo 'firecrawl-redis: secret must be alphanumeric' >&2; exit 64 ;;
esac
umask 077
hash=$(printf '%s' "$password" | sha256sum | cut -d ' ' -f 1)
unset password
printf 'user default on #%s ~* &* +@all\n' "$hash" > /tmp/users.acl
exec valkey-server --aclfile /tmp/users.acl --dir /data --appendonly yes \
  --maxmemory 192mb --maxmemory-policy noeviction --save ''
