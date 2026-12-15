ARG N8N_VERSION=3.5.6

FROM alpine:3.25.0@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc AS font-builder
RUN apk add --no-cache \
  fontconfig=2.18.4-r0 \
  font-noto=2026.12.01-r0 \
  font-noto-cjk=0_git20220127-r1 \
  font-dejavu=2.37-r6 \
  font-liberation=2.1.5-r2 \
  font-liberation-sans-narrow=1.07.6-r2 \
  font-noto-emoji=2.051-r0 && \
  apk --no-network info -v > /font-builder-packages.txt && \
  fc-cache -f -v

# Latest stable Current builder; exact-image compatibility is separately verified.
FROM node:26.13.1-alpine3.24@sha256:6bd9ab43c0ec0190ca7b2d193906cb8b7edf6e7f4afa43ddeccd6452710bffb5 AS opsflow-builder
WORKDIR /build/opsflow
COPY ./workloads/manifest-outbox-notifier/nodes/OpsflowSmtp/package.json ./workloads/manifest-outbox-notifier/nodes/OpsflowSmtp/package-lock.json ./workloads/manifest-outbox-notifier/nodes/OpsflowSmtp/*.ts ./workloads/manifest-outbox-notifier/nodes/OpsflowSmtp/tsconfig.json ./
# One layer on purpose: pruning a node_modules tree written by an earlier layer
# forces an overlayfs copy-up that stalled BuildKit for 30-50 min on this host.
RUN npm ci --ignore-scripts --no-audit --no-fund --bin-links=false && \
  node node_modules/typescript/bin/tsc -p tsconfig.json && \
  npm prune --omit=dev --ignore-scripts --no-audit --no-fund --bin-links=false && \
  mkdir -p /artifact/opsflow && \
  cp package.json /artifact/opsflow/ && \
  cp -R dist node_modules /artifact/opsflow/ && \
  chmod -R a+rX,go-w /artifact/opsflow
WORKDIR /artifact/opsflow
RUN find package.json dist node_modules -type f -exec sha256sum '{}' ';' > /tmp/opsflow-hashes && \
  sort -k2 /tmp/opsflow-hashes > SHA256SUMS

FROM n8nio/n8n:${N8N_VERSION}@sha256:9a233a6b05e1265c17b6969e4e8514529981cb2b9711c8b8e3d5be2b6b44eb03
ARG N8N_VERSION=3.5.6

USER 0

COPY --from=opsflow-builder /artifact/opsflow /opt/hyhome/n8n-custom/opsflow

COPY --from=font-builder /usr/share/fonts /usr/share/fonts
COPY --from=font-builder /var/cache/fontconfig /var/cache/fontconfig
COPY --from=font-builder /etc/fonts /etc/fonts
COPY --from=font-builder /font-builder-packages.txt /usr/share/hy-home-font-builder-packages.txt

RUN mkdir -p /var/cache/fontconfig && \
  (if command -v fc-cache >/dev/null 2>&1; then fc-cache -f; fi || true)

RUN test "$(id -u node)" = "1000" && \
  test "$(id -g node)" = "1000"

USER 1000

ENV NODE_ENV=production
# Resolve the framework peer from the pinned n8n base after pruning build dependencies.
ENV NODE_PATH=/usr/local/lib/node_modules/n8n/node_modules
ENV GENERIC_TIMEZONE=Asia/Seoul

WORKDIR /home/node

RUN test "$(n8n --version)" = "${N8N_VERSION}" && \
  node -e "const assert = require('node:assert/strict'); const workflow = require('n8n-workflow'); const { OpsflowSmtp } = require('/opt/hyhome/n8n-custom/opsflow/dist/OpsflowSmtp.node.js'); const node = new OpsflowSmtp(); assert(node.description.name === 'opsflowSmtp'); assert(node.description.inputs[0] === workflow.NodeConnectionTypes.Main); assert.equal(require('/opt/hyhome/n8n-custom/opsflow/package.json').peerDependencies['n8n-workflow'], require('n8n-workflow/package.json').version);"

RUN mkdir -p /home/node/.n8n/custom && \
  chown -R node:node /home/node/.n8n

COPY --chown=node:node ./custom /home/node/.n8n/custom
COPY --chown=node:node ./docker-entrypoint.sh /home/node/docker-entrypoint.sh
RUN chmod 0755 /home/node/docker-entrypoint.sh

ENTRYPOINT ["./docker-entrypoint.sh"]
