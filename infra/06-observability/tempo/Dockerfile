FROM grafana/tempo:3.1.2@sha256:9864b014568ad47fb5e8aab0a7b177c93fd4c0de73d80b2d7375a17cf0b0a731 AS upstream

FROM alpine:3.25.0@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc

RUN apk add --no-cache busybox wget ca-certificates \
    && addgroup -S -g 10001 observability \
    && adduser -S -D -H -u 10001 -G observability observability

COPY --from=upstream /tempo /usr/bin/tempo
COPY --chmod=0755 docker-entrypoint.sh /docker-entrypoint.sh

USER 10001:10001

ENTRYPOINT ["/docker-entrypoint.sh"]
CMD ["-config.file=/etc/tempo.yaml", "-config.expand-env=true"]
