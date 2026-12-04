# Firecrawl Playwright rendering service (SPEC-0276 TSK-0034, D-FIRE).
# Source of commit 7666c1f (tag v2.11.162) with the reviewed patches in
# patches/playwright, then the upstream apps/playwright-service-ts steps.
# Chromium runs with the upstream --no-sandbox flags; the container is
# non-root and read-only, which is not Chromium's own sandbox.
ARG FIRECRAWL_COMMIT=7666c1f9ae8720a6bba271e0f60b6a217f8a5210

FROM node:22-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS source
ARG FIRECRAWL_COMMIT
RUN apt-get update && apt-get install -y --no-install-recommends patch \
    && rm -rf /var/lib/apt/lists/*
ADD --keep-git-dir=false "https://github.com/firecrawl/firecrawl.git#${FIRECRAWL_COMMIT}" /src
COPY patches/playwright /patches
WORKDIR /src
RUN for p in /patches/*.patch; do patch -p1 --forward --batch < "$p"; done

FROM node:22-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb
ENV PNPM_HOME="/pnpm"
ENV PATH="$PNPM_HOME:$PATH"
ENV CI=true
RUN corepack enable && corepack prepare pnpm@11.4.0 --activate
WORKDIR /usr/src/app
COPY --from=source /src/apps/playwright-service-ts/package.json /src/apps/playwright-service-ts/pnpm-lock.yaml /src/apps/playwright-service-ts/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY --from=source /src/apps/playwright-service-ts/ ./
ENV PLAYWRIGHT_BROWSERS_PATH=/usr/local/share/playwright
RUN pnpm exec playwright install chromium --with-deps
RUN pnpm run build
RUN chown -R node:node /usr/src/app \
  && chmod -R a+rX /usr/local/share/playwright
LABEL org.opencontainers.image.source="https://github.com/firecrawl/firecrawl" \
      org.opencontainers.image.revision="7666c1f9ae8720a6bba271e0f60b6a217f8a5210" \
      org.opencontainers.image.licenses="AGPL-3.0"
ENV PORT=3000
EXPOSE 3000
USER node
# node directly: "pnpm start" makes corepack fetch pnpm for the runtime user,
# which has no network but the egress proxy.
CMD [ "node", "dist/api.js" ]
