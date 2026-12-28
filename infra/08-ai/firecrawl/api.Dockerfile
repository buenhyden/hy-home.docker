# Firecrawl API and harness.
# Built from the official self-host guide's verified tag v2.11.162, whose
# annotated tag object ebfe595 points at commit 7666c1f. No published image
# carries that tag, so the source is fetched by commit, the reviewed patches in
# patches/api are applied, and the upstream apps/api/Dockerfile steps follow.
# The runtime runs as the image's unprivileged node user.
ARG FIRECRAWL_COMMIT=7666c1f9ae8720a6bba271e0f60b6a217f8a5210

FROM node:26.15.1-slim@sha256:a74d637856659a6f5bb7e8e815a0c9c0be1901711ae0d0279c1e8a53e8d0c27e AS source
ARG FIRECRAWL_COMMIT
RUN apt-get update && apt-get install -y --no-install-recommends patch \
    && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false "https://github.com/firecrawl/firecrawl.git#${FIRECRAWL_COMMIT}" /src
COPY patches/api /patches
WORKDIR /src
RUN for p in /patches/*.patch; do patch -p1 --forward --batch < "$p"; done

FROM node:26.15.1-slim@sha256:a74d637856659a6f5bb7e8e815a0c9c0be1901711ae0d0279c1e8a53e8d0c27e AS base
ENV PNPM_HOME="/pnpm"
ENV PATH="$PNPM_HOME:$PATH"
ENV CI=true
# Node.js 26 comes without corepack.
RUN npm install --global --ignore-scripts pnpm@11.4.0

FROM golang:1.27@sha256:69a66737734b5ce5a8fd0d5f4a6f2cfa052d4c5771d9617947b0603680551deb AS go-build
WORKDIR /app
COPY --from=source /src/apps/api/sharedLibs/go-html-to-md ./sharedLibs/go-html-to-md
RUN cd sharedLibs/go-html-to-md && \
    go mod download && \
    go build -o libhtml-to-markdown.so -buildmode=c-shared html-to-markdown.go

FROM base AS build
WORKDIR /app
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    build-essential \
    pkg-config \
    python3 \
    && rm -rf /var/lib/apt/lists/*
ARG FDB_VERSION=7.3.63
RUN ARCH=$(dpkg --print-architecture) && \
    case "$ARCH" in arm64) FDB_ARCH=aarch64 ;; *) FDB_ARCH=$ARCH ;; esac && \
    curl -fsSL -o /tmp/fdb-clients.deb \
      "https://github.com/apple/foundationdb/releases/download/${FDB_VERSION}/foundationdb-clients_${FDB_VERSION}-1_${FDB_ARCH}.deb" && \
    dpkg -i /tmp/fdb-clients.deb && rm /tmp/fdb-clients.deb
ENV RUSTUP_HOME=/usr/local/rustup \
    CARGO_HOME=/usr/local/cargo \
    PATH=/usr/local/cargo/bin:$PATH
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --no-modify-path \
    && chmod -R a+w $RUSTUP_HOME $CARGO_HOME
COPY --from=source /src/apps/api/pnpm-lock.yaml /src/apps/api/pnpm-workspace.yaml /src/apps/api/package.json ./
COPY --from=source /src/apps/api/patches ./patches
COPY --from=source /src/apps/api/native ./native
RUN --mount=type=cache,id=pnpm,target=/pnpm/store \
    --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/app/native/target \
    pnpm install --frozen-lockfile
COPY --from=source /src/apps/api/ ./
ARG FIRECRAWL_COMMIT
RUN rm -rf dist && pnpm run build
RUN test -s dist/src/harness.js && \
    test -s dist/src/controllers/v0/crawl-status.js && \
    printf '%s\n' "$FIRECRAWL_COMMIT" > BUILD_SHA
RUN pnpm prune --prod --ignore-scripts

FROM base AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    procps \
    curl \
    && rm -rf /var/lib/apt/lists/*
ARG FDB_VERSION=7.3.63
RUN ARCH=$(dpkg --print-architecture) && \
    case "$ARCH" in arm64) FDB_ARCH=aarch64 ;; *) FDB_ARCH=$ARCH ;; esac && \
    curl -fsSL -o /tmp/fdb-clients.deb \
      "https://github.com/apple/foundationdb/releases/download/${FDB_VERSION}/foundationdb-clients_${FDB_VERSION}-1_${FDB_ARCH}.deb" && \
    dpkg -i /tmp/fdb-clients.deb && rm /tmp/fdb-clients.deb
WORKDIR /app
ARG FIRECRAWL_COMMIT
ENV FIRECRAWL_BUILD_SHA=$FIRECRAWL_COMMIT
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
COPY --from=build /app/native ./native
COPY --from=build /app/BUILD_SHA ./BUILD_SHA
COPY --from=go-build /app/sharedLibs/go-html-to-md/libhtml-to-markdown.so ./sharedLibs/go-html-to-md/
RUN node -e 'const fs = require("fs"); for (const p of ["dist/src/harness.js", "dist/src/controllers/v0/crawl-status.js", "BUILD_SHA"]) { if (!fs.statSync(p).size) throw new Error(`${p} missing or empty`); }'
LABEL org.opencontainers.image.source="https://github.com/firecrawl/firecrawl" \
      org.opencontainers.image.revision="7666c1f9ae8720a6bba271e0f60b6a217f8a5210" \
      org.opencontainers.image.licenses="AGPL-3.0"
USER node
CMD ["node", "dist/src/harness.js", "--start-docker"]
