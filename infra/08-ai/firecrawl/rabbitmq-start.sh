#!/bin/sh
# Firecrawl NuQ prefetch broker (SPEC-0276 TSK-0034). Renders rabbitmq.conf on
# tmpfs with a dedicated user (no guest), an absolute memory watermark below
# the 512 MiB container cap and a disk floor, then starts the broker. The
# password is read from the Docker secret and never reaches argv or a log.
set -eu
file=/run/secrets/firecrawl_rabbitmq_password
[ -r "$file" ] || { echo 'firecrawl-rabbitmq: secret missing' >&2; exit 64; }
password=$(tr -d '\r\n' < "$file")
case "$password" in
  '' | *[!A-Za-z0-9]*) echo 'firecrawl-rabbitmq: secret must be alphanumeric' >&2; exit 64 ;;
esac
umask 077
cat > /tmp/rabbitmq.conf <<EOF
listeners.tcp.default = 5672
default_user = firecrawl
default_pass = ${password}
loopback_users.guest = true
vm_memory_high_watermark.absolute = 320MiB
disk_free_limit.absolute = 1GB
EOF
unset password
export RABBITMQ_CONFIG_FILE=/tmp/rabbitmq.conf
exec rabbitmq-server
