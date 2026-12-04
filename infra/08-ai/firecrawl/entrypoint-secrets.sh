#!/bin/sh
# Firecrawl API entrypoint (SPEC-0276 TSK-0034). Firecrawl reads no *_FILE
# variables, so this reads the three Docker secrets, builds the connection
# URLs in the environment and execs the harness. Values never reach argv or a
# log line. A missing, empty or non-alphanumeric secret stops the start.
set -eu

read_secret() {
  file="/run/secrets/$1"
  if [ ! -r "$file" ]; then
    echo "firecrawl: secret $1 is missing or unreadable" >&2
    exit 64
  fi
  value=$(tr -d '\r\n' < "$file")
  case "$value" in
    '' | *[!A-Za-z0-9]*)
      echo "firecrawl: secret $1 must be a non-empty alphanumeric value" >&2
      exit 64
      ;;
  esac
  printf '%s' "$value"
}

db=$(read_secret firecrawl_nuq_db_password)
mq=$(read_secret firecrawl_rabbitmq_password)
rd=$(read_secret firecrawl_redis_password)

export POSTGRES_PASSWORD="$db"
export NUQ_DATABASE_URL="postgresql://postgres:${db}@firecrawl-nuq-postgres:5432/postgres"
export NUQ_DATABASE_URL_LISTEN="$NUQ_DATABASE_URL"
export NUQ_RABBITMQ_URL="amqp://firecrawl:${mq}@firecrawl-rabbitmq:5672"
export REDIS_URL="redis://default:${rd}@firecrawl-redis:6379"
export REDIS_RATE_LIMIT_URL="$REDIS_URL"
export REDIS_EVICT_URL="$REDIS_URL"
unset db mq rd value

exec "$@"
