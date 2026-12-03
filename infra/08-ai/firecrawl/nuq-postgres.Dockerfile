# Firecrawl NuQ PostgreSQL 17 with pg_cron (SPEC-0276 TSK-0034, D-FIRE).
# Dedicated to Firecrawl; nuq.sql comes from commit 7666c1f (tag v2.11.162).
# Its ALTER SYSTEM tuning (16 GB WAL and more) is overridden by the -c flags
# in Compose, which take precedence over postgresql.auto.conf.
ARG FIRECRAWL_COMMIT=7666c1f9ae8720a6bba271e0f60b6a217f8a5210

FROM node:22-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS source
ARG FIRECRAWL_COMMIT
ADD --keep-git-dir=false "https://github.com/firecrawl/firecrawl.git#${FIRECRAWL_COMMIT}" /src

FROM postgres:17@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends postgresql-17-cron; \
    rm -rf /var/lib/apt/lists/*
RUN set -eux; \
    conf_sample="/usr/share/postgresql/17/postgresql.conf.sample"; \
    sed -ri "s/^#?shared_preload_libraries\s*=.*/shared_preload_libraries = 'pg_cron'/" "$conf_sample"; \
    printf "\n# Added for pg_cron\ncron.database_name = 'postgres'\n" >> "$conf_sample"
COPY --from=source /src/apps/nuq-postgres/nuq.sql /docker-entrypoint-initdb.d/010-nuq.sql
LABEL org.opencontainers.image.source="https://github.com/firecrawl/firecrawl" \
      org.opencontainers.image.revision="7666c1f9ae8720a6bba271e0f60b6a217f8a5210" \
      org.opencontainers.image.licenses="AGPL-3.0"
