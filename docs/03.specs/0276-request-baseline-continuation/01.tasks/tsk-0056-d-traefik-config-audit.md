---
title: "D-TRAEFIK Current Configuration Audit Task"
version: "0.5.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0056"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-11"
---

# D-TRAEFIK Current Configuration Audit Task

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the task payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Scope

##### Objective and Parent

Own AC-0066 and W65 in the [Spec](../spec.md) and [Plan](../plan.md): task prompt package v20 `docker/08_D-TRAEFIK`, task T06 with the static (T02) and dynamic (T03) judgments it needs. Every current Traefik setting leaf gets a disposition (`KEEP`, `CHANGE`, `DEFER` or `N/A`), its official Traefik v3.8 page, a verification state and a recovery method. The part 1 changes of TSK-0047 (E21 to E23) are reused, not repeated.

##### Inputs and Authority

The owner asked for this audit on 2026-12-11 and bound a request brief that allows this Task, the Plan, the Spec and the package README. This Task reads source and records recommendations; it changes no Traefik setting, Compose file or running container. A `CHANGE` row is a recommendation for the owner, not an applied change. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Census and reconciliation (2026-12-11)

Leaves were recomputed from `main` `e62ce3221` (worktree `docs/v20-traefik-leaf-audit`) by flattening each YAML document to scalar paths, as the v20 package census did (E01):

| Kind | Source | Current | Census at `576580c09` |
| --- | --- | --- | --- |
| Static | `infra/01-gateway/traefik/config/traefik.yml` | 29 | 29 |
| Compose | `traefik` service and `x-tier-label` in `infra/01-gateway/traefik/docker-compose.yml` (its six `traefik.*` labels count here) | 86 | 86 |
| File provider | the 7 files in `infra/01-gateway/traefik/dynamic/` (`providers.file.directory: /dynamic`, bound from `./dynamic`) | 159 | 159 |
| Labels | `traefik.*` labels on the other services of the root include closure (28 enabled services, 30 with `traefik.enable=false`) | 255 | 255 |
| Total | | 529 | 529 |

Difference: none. All 529 keys match the census; its 17 differing values differ only in YAML quote escaping (E02), and no Traefik file or included Compose file changed between `576580c09` and `e62ce3221` (E02). The census `disposition` column is a placeholder and is not used. Outside the count: `compose.window-ca.override.yml` is outside the root include and only swaps the image to the 3.7.13 rollback pin; its pairing with 3.8.0 stays with D-UPGRADE (`N/A` here). Router counts by provider (34 label, 9 file) are unchanged from TSK-0047.

###### Verification states and recovery

Each row keeps three states apart:

- **S** source reviewed in this Task (all 529 leaves: done).
- **I** isolated test recorded: only `asDefault` and `queryParameters.defaultMode` have one (TSK-0047 E21, E22); every other row is `NOT_RUN` here.
- **L** applied live: the running `traefik` container started 2026-12-07 03:21 UTC on the pinned 3.8.0 digest, with the main checkout's `traefik.yml` and `dynamic/` bound read-only (E03). The two part 1 static changes merged after that start, so they are **not live**; their recreate is planned for 2026-12-12 04:35 KST. For every other leaf the live value was not observed per leaf here (`UNKNOWN`); earlier route acceptance stays in its own Tasks (for example TSK-0038, TSK-0051).

Recovery by kind:

- **R-static**: revert the commit, then recreate Traefik (`docker compose up -d --no-deps --force-recreate traefik`); static settings load only at start.
- **R-file**: revert the file in the main checkout; the watched `/dynamic` directory reloads without a restart.
- **R-compose**: revert, then the same Traefik recreate; for the image, the rollback overlay as its header states.
- **R-label**: revert, then recreate only the labelled service; Docker labels are read from the container.

###### Official sources (Traefik v3.8, read 2026-12-11)

All under `https://doc.traefik.io/traefik/v3.8/reference/`; each page title was checked to rule out the site's soft 404 (E04).

| Ref | Page |
| --- | --- |
| P01 | `install-configuration/configuration-options/` |
| P02 | `install-configuration/entrypoints/` |
| P03 | `install-configuration/providers/docker/` |
| P04 | `install-configuration/providers/others/file/` |
| P05 | `install-configuration/api-dashboard/` |
| P06 | `install-configuration/observability/logs-and-accesslogs/` |
| P07 | `install-configuration/observability/healthcheck/` |
| P08 | `install-configuration/observability/metrics/` |
| P09 | `install-configuration/observability/tracing/` |
| P10 | `routing-configuration/other-providers/docker/` |
| P11 | `routing-configuration/http/routing/router/` |
| P12 | `routing-configuration/http/routing/rules-and-priority/` |
| P13 | `routing-configuration/http/load-balancing/service/` |
| P14 | `routing-configuration/http/load-balancing/serverstransport/` |
| P15 | `routing-configuration/http/tls/tls-certificates/` |
| P16 | `routing-configuration/http/middlewares/ipallowlist/` |
| P17 | `routing-configuration/http/middlewares/buffering/` |
| P18 | `routing-configuration/http/middlewares/ratelimit/` |
| P19 | `routing-configuration/http/middlewares/retry/` |
| P20 | `routing-configuration/http/middlewares/circuitbreaker/` |
| P21 | `routing-configuration/http/middlewares/forwardauth/` |
| P22 | `routing-configuration/http/middlewares/errorpages/` |
| P23 | `routing-configuration/http/middlewares/basicauth/` |
| P24 | `routing-configuration/http/middlewares/chain/` |
| P25 | `routing-configuration/http/middlewares/headers/` |

Compose-only keys (profiles, extends, ports, volumes, healthcheck, networks, secrets) are Docker Compose syntax, not Traefik options; their row names the Traefik page the key serves, or `-`.

###### Static configuration (29 leaves)

| Leaves | n | Disp. | Reason | Doc | S / I / L | Recovery |
| --- | --- | --- | --- | --- | --- | --- |
| `global.checkNewVersion`, `global.sendAnonymousUsage` = false | 2 | KEEP | No outbound calls from the gateway; versions come from the digest pin | P01 | done / NOT_RUN / UNKNOWN | R-static |
| `entryPoints.web`: `address :80`, `http.aliasHeadersStrategy delete`, `redirections.entryPoint.to websecure`, `scheme https`, `permanent true` | 5 | KEEP | Plain HTTP only redirects to 443; alias header stripping on every entry point | P02 | done / NOT_RUN / UNKNOWN | R-static |
| `entryPoints.websecure`: `address :443`, `http.aliasHeadersStrategy delete`, `http.tls true` | 3 | KEEP | TLS on every websecure router by default | P02, P15 | done / NOT_RUN / UNKNOWN | R-static |
| `entryPoints.websecure.asDefault` = true | 1 | KEEP | A router that names no entry point lands on 443, never on `web` or `metrics` (P02: with one `asDefault`, only it is in the default list); existing routers keep naming `websecure` | P02 | done / E21 PASS / not live (recreate 2026-12-12 04:35 KST) | R-static |
| `entryPoints.metrics`: `address 10.250.46.2:8082`, `http.aliasHeadersStrategy delete` | 2 | KEEP | Metrics and ping bind on `traefik_metrics_net` only (SPEC-0267) | P02 | done / NOT_RUN / UNKNOWN | R-static |
| `providers.docker.endpoint` = `unix:///var/run/docker.sock` | 1 | KEEP | Needed by the Docker provider; see the socket judgment below | P03 | done / NOT_RUN / UNKNOWN | R-static |
| `providers.docker.exposedByDefault` = false, `network` = `edge_net` | 2 | KEEP | Only labelled containers route; services on a dedicated ingress network override with `traefik.docker.network` | P03 | done / NOT_RUN / UNKNOWN | R-static |
| `providers.file.directory` = `/dynamic`, `watch` = true | 2 | KEEP | Directory bind keeps watch working across file renames (EXT-N04) | P04 | done / NOT_RUN / UNKNOWN | R-static |
| `api.dashboard` = true, `api.insecure` = false | 2 | KEEP | Dashboard only through the `dashboard` router with basic auth | P05 | done / NOT_RUN / UNKNOWN | R-static |
| `log.level` = INFO | 1 | KEEP | No debug noise or payloads | P06 | done / NOT_RUN / UNKNOWN | R-static |
| `accessLog.fields.queryParameters.defaultMode` = drop | 1 | KEEP | Query strings (search terms, identifiers) leave the access log; headers already default to drop in 3.8 (P06) | P06 | done / E22 PASS / not live (recreate 2026-12-12 04:35 KST) | R-static |
| `ping.entryPoint` = metrics | 1 | KEEP | Health probe stays on the internal entry point | P07 | done / NOT_RUN / UNKNOWN | R-static |
| `metrics.prometheus`: `entryPoint metrics`, `addRoutersLabels`, `addServicesLabels` | 3 | KEEP | Per-router and per-service series; labels carry router and service names, not user input | P08 | done / NOT_RUN / UNKNOWN | R-static |
| `tracing.serviceName`, `tracing.otlp.grpc.endpoint tempo:4317`, `insecure true` | 3 | KEEP | Internal Tempo hop without TLS is the recorded design choice (comment fixed in part 1); no new encryption requirement | P09 | done / NOT_RUN / UNKNOWN | R-static |

###### Compose declaration of `traefik` (86 leaves)

| Leaves | n | Disp. | Reason | Doc | S / I / L | Recovery |
| --- | --- | --- | --- | --- | --- | --- |
| `x-tier-label.hy-home.tier`, merged `labels.hy-home.tier` | 2 | KEEP | Tier label for inventory | - | done / NOT_RUN / UNKNOWN | R-compose |
| `profiles` core, dev, local | 3 | KEEP | Gateway starts in every HOME profile | - | done / NOT_RUN / UNKNOWN | R-compose |
| `extends.file`, `extends.service` (`template-infra-readonly-med`) | 2 | KEEP | Read-only root, dropped capabilities, `no-new-privileges` (observed live, E03) | - | done / NOT_RUN / observed E03 | R-compose |
| `image` `traefik:v3.8.0@sha256:00c9734983e7…` | 1 | KEEP | Digest pin; the running container uses this exact reference (E03) | P01 | done / NOT_RUN / observed E03 | R-compose (overlay to 3.7.13) |
| `container_name`, `hostname` | 2 | KEEP | Stable name for operations and logs | - | done / NOT_RUN / UNKNOWN | R-compose |
| `group_add` cert and secrets GIDs | 2 | KEEP | Read access to certificate and secret files without root-readable copies | - | done / NOT_RUN / UNKNOWN | R-compose |
| `ports` 80 and 443 on `HOST_LAN_BIND_IP` (default Linux .13) | 2 | KEEP | Only 80/443 are published, on the LAN address; metrics stay internal | P02 | done / NOT_RUN / UNKNOWN | R-compose |
| `environment`: `DEFAULT_URL`, `HOST_LAN_BIND_IP`, `BLOG_EXPORT_RECEIVER_IP`, `OPENCLAW_OTLP_SOURCE_IP`, `HERMES_OTLP_SOURCE_IP`, `HERMES_WEBHOOK_SOURCE_IP`, `OAUTH2_PROXY_PORT` | 7 | KEEP | Read by `dynamic/*.yml` templates; a change needs a recreate, not a file reload | P04 | done / NOT_RUN / UNKNOWN | R-compose |
| `volumes[0]` `/var/run/docker.sock:/var/run/docker.sock:ro` | 1 | KEEP | See the socket judgment below; mount observed `RW=false` (E03) | P03 | done / NOT_RUN / observed E03 | R-compose |
| `volumes[1..4]` cert, key, root CA and OpenBao CA binds: `type`, `source`, `target`, `read_only`, `bind.create_host_path` each | 20 | KEEP | Read-only single-file binds that fail instead of creating an empty path | P15, P14 | done / NOT_RUN / observed E03 (sources) | R-compose |
| `volumes[5]` `./dynamic:/dynamic:ro`, `volumes[6]` `./config/traefik.yml:…:ro` | 2 | KEEP | Directory bind for watched dynamic files; single-file static bind loads at start only | P04 | done / NOT_RUN / observed E03 | R-compose |
| `command` `--configFile=/etc/traefik/traefik.yml` | 1 | KEEP | One static source; no CLI overrides | P01 | done / NOT_RUN / UNKNOWN | R-compose |
| `labels`: `traefik.enable` and the `dashboard` router (`rule`, `entrypoints`, `tls`, `service api@internal`, `middlewares dashboard-auth@file,gateway-standard-chain@file`) | 6 | KEEP | Dashboard behind basic auth and the standard chain | P05, P10 | done / NOT_RUN / UNKNOWN | R-compose |
| `healthcheck`: `test` (4 items), `interval 15s`, `timeout 30s`, `retries 5`, `start_period 15s` | 8 | KEEP | `traefik healthcheck --ping` against the internal ping | P07 | done / NOT_RUN / UNKNOWN | R-compose |
| `networks`: `edge_net` (`ipv4_address 10.250.1.2`, two aliases), 18 attach-only networks (`obs_net`, `blog_export_net`, 16 `*_ingress_net`), `traefik_metrics_net` (`ipv4_address`, alias) | 23 | KEEP | Fixed proxy address trusted by oauth2-proxy and Airflow; one internal ingress network per SSO backend (SPEC-0266) | P03, P10 | done / NOT_RUN / UNKNOWN | R-compose |
| `secrets` (4 htpasswd and basic-auth files) | 4 | KEEP | Files for the basic-auth middlewares; values not read | P23 | done / NOT_RUN / UNKNOWN | R-compose |

###### File provider (159 leaves)

| Leaves | n | Disp. | Reason | Doc | S / I / L | Recovery |
| --- | --- | --- | --- | --- | --- | --- |
| `blog-export.yml`: routers `blog-export-read` (7), `blog-export-ack` (8), `blog-attestation` (8), `blog-attestation-defer` (8), `blog-attestation-read` (7): `rule`, `entryPoints`, `tls`, `middlewares[]`, `service` | 38 | KEEP | Method- and UUID-path-exact rules; source allowlist first, then standard chain, rate, body | P11, P12 | done / NOT_RUN / UNKNOWN | R-file |
| `blog-export.yml`: `blog-export-windows`, `blog-attestation-host` (`sourceRange`, `ipStrategy.depth 0`) | 4 | KEEP | .22 receiver and .13 attester by TCP peer; no forwarded header trusted | P16 | done / NOT_RUN / UNKNOWN | R-file |
| `blog-export.yml`: `blog-export-small-body` 16384 (ACK 16 KiB), `blog-attestation-body` 262144 (attestation 256 KiB) | 2 | KEEP | Bounds match the ACK and attestation payload contracts; no 100 MiB buffering | P17 | done / NOT_RUN / UNKNOWN | R-file |
| `blog-export.yml`: three `rateLimit` (`average`, `period`, `burst`) | 9 | KEEP | 120/min read, 6/min attest, 60/min queue read per route | P18 | done / NOT_RUN / UNKNOWN | R-file |
| `blog-export.yml`: service `blog-ingestion-export` URL | 1 | KEEP | Gateway API `blog-ingestion:8787` | P13 | done / NOT_RUN / UNKNOWN | R-file |
| `blog-receiver-otlp.yml`: router (8), source (2), rate (3), body 65536 (1), service (1) | 15 | KEEP | Receiver signal 64 KiB, `POST /v1/metrics` only, machine chain without retry or breaker; reuses `HERMES_OTLP_SOURCE_IP` because the receiver runs on the same .22 host | P11, P16, P17, P18 | done / NOT_RUN / UNKNOWN | R-file |
| `hermes-otlp.yml`, `openclaw-otlp.yml`: router (8), source (2), rate (3), body 4194304 (1), service (1) each | 30 | KEEP | Agent OTLP 4 MiB, three OTLP paths, machine chain, one Alloy receiver each | P11, P16, P17, P18 | done / NOT_RUN / UNKNOWN | R-file |
| `hermes-webhook.yml`: router (9, with `priority 1000`), source (2), body 1048576 (1), rate (3) | 15 | KEEP | Webhook 1 MiB; outranks the `n8n` label router, which also excludes the path | P11, P12, P17 | done / NOT_RUN / UNKNOWN | R-file |
| `middleware.yml`: `oauth2-proxy-svc` URL with port validation | 1 | KEEP | Template fails on an invalid port instead of routing elsewhere | P13 | done / NOT_RUN / UNKNOWN | R-file |
| `middleware.yml`: `sso-auth` (`address`, `maxResponseBodySize 65536`, `trustForwardHeader false`, 3 `authResponseHeaders`) | 6 | KEEP | ForwardAuth judgment below | P21 | done / NOT_RUN / UNKNOWN | R-file |
| `middleware.yml`: `sso-errors` (`status 403`, `service`, `query`) | 3 | KEEP | Only a refused session gets the sign-in page; 401 stays 401 for machine clients | P22 | done / NOT_RUN / UNKNOWN | R-file |
| `middleware.yml`: `sso-protected-chain` (3 members) | 3 | CHANGE | No live router uses it (labels list the same three middlewares directly); only a test fixture in `test_compose_baseline_gates.py` does. Owner decides adopt or retire | P24 | done / NOT_RUN / not referenced live | R-file |
| `middleware.yml`: `dashboard-auth`, `prometheus-api-auth`, `searxng-api-auth` (`usersFile`, `headerField`, `removeHeader`), `qdrant-api-auth` (`usersFile`, `removeHeader`) | 7 | KEEP | Separate credentials per machine API; SearXNG passes only the verified user name | P23 | done / NOT_RUN / UNKNOWN | R-file |
| `middleware.yml`: `large-body` (`maxRequestBodyBytes 104857600`) | 1 | CHANGE | Referenced by no router or test; a 100 MiB buffer must not be attached by accident. Removed in source on the owner's decision (2026-12-11) | P17 | done / NOT_RUN / not referenced live | R-file |
| `middleware.yml`: `req-rate-limit` (`average 100`, `period 1s`, `burst 200`, `sourceCriterion.ipStrategy.depth 0`) | 4 | KEEP | Per router and TCP peer; never trusts X-Forwarded-For | P18 | done / NOT_RUN / UNKNOWN | R-file |
| `middleware.yml`: `req-retry` (`attempts 2`, `initialInterval 100ms`) | 2 | DEFER | Retry judgment below: semantics are safe, but the implicit 2 MB `maxRequestBodyBytes` on upload routes is unverified | P19 | done / NOT_RUN / UNKNOWN | R-file |
| `middleware.yml`: `req-circuit-breaker` (`NetworkErrorRatio() > 0.30`) | 1 | KEEP | On UI and standard routes only; machine routes left it after a gate 504 opened it (TSK-0044) | P20 | done / NOT_RUN / UNKNOWN | R-file |
| `middleware.yml`: `gateway-standard-chain` (3), `gateway-machine-chain` (1) | 4 | KEEP | Machine chain is rate limit only, so no retry or breaker sits in front of non-idempotent gate calls | P24 | done / NOT_RUN / UNKNOWN | R-file |
| `middleware.yml`: `openclaw-secure-headers` (6 header options) | 6 | CHANGE | Referenced by no router or test. Removed in source on the owner's decision (2026-12-11) | P25 | done / NOT_RUN / not referenced live | R-file |
| `tls.yaml`: certificate (`certFile`, `keyFile`, `stores`), default store certificate (2), `openbao-tls` (`serverName`, `rootCAs`) | 7 | KEEP | Local CA certificate as default; OpenBao upstream verified by exact CA and server name, no `insecureSkipVerify` | P14, P15 | done / NOT_RUN / UNKNOWN | R-file |

###### Service labels (255 leaves)

Per router the labels are `rule`, `entrypoints websecure`, `tls true`, `middlewares`, an optional `service` and `priority`, plus one `loadbalancer.server.port` per service; `traefik.docker.network` names the service's ingress network where it has one. Doc refs for every label row: P10, P11, P12, plus the middleware pages they name. Recovery for every label row: R-label. State for every label row: S done, I `NOT_RUN`, L `UNKNOWN` (not re-observed here).

| Service (file) | n | Routers and notable labels | Disp. | Reason |
| --- | --- | --- | --- | --- |
| 30 services with `traefik.enable=false` (dev-db 8, mng-db 6, firecrawl internals 7, n8n sandbox 3, crawl4ai and its egress 2, grafana/mlflow/pact-broker provisioners 3, wiremock 1) | 30 | none | KEEP | Explicit opt-out on top of `exposedByDefault=false` |
| keycloak | 6 | `keycloak`, standard chain | KEEP | App-native login; `KC_PROXY_HEADERS=xforwarded` |
| oauth2-proxy | 8 | `oauth2-proxy` `auth.` + `/oauth2`, `docker.network edge_net`, service `oauth2-proxy-svc` | KEEP | Sign-in endpoint for ForwardAuth |
| openbao | 8 | `openbao`, `scheme https`, `serverstransport openbao-tls@file` | KEEP | Verified TLS to the upstream |
| neo4j, seaweedfs-s3, kafbat-ui, airflow-apiserver, grafana | 6, 6, 6, 6, 19 | one router each; grafana also `grafana-static` (priority 200) and `grafana-static-deny` to `noop@internal` (priority 201) | KEEP | App-native auth (Kafbat and Grafana OAuth, Airflow behind fixed proxy IP); see the retry body note for `s3` |
| n8n | 7 | `n8n`, excludes `/metrics` and the Hermes webhook paths | KEEP | Webhook path owned by the file router |
| gatus | 6 | `gatus` `status.`, excludes `/metrics` | KEEP | Gatus native OIDC (`config.oidc.yaml`) |
| prometheus | 12 | `prometheus` (SSO) and `prometheus-api` (`/api/v1/`, Basic, `prometheus-api-auth`) | KEEP | Browser SSO and machine API kept apart |
| qdrant | 11 | `qdrant` (SSO) and `qdrant-api` (exact `vault-notes` paths, `blog-export-windows`, `qdrant-api-auth`) | KEEP | Machine API limited to .22 and one collection |
| redisinsight | 16 | `redisinsight-static` (200), `redisinsight` (100), `redisinsight-admin-ip` allowlist | KEEP | SSO plus admin CIDR allowlist |
| dozzle | 7 | `dozzle`, `dozzle-admin-ip` allowlist | KEEP | Dozzle native OIDC plus admin CIDR allowlist |
| loki, tempo, alloy, cadvisor, pyroscope, alertmanager, pushgateway, flower, mlflow, searxng, mailpit | 7 each (77) | one SSO router each (standard chain, `sso-errors`, `sso-auth`), own ingress network | KEEP | SSO-only backends (SPEC-0266) |
| crawl4ai-gate | 8 | `crawl4ai-api` `POST /crawl`, machine chain, `crawl4ai-api-body` 65536 | KEEP | Gate owns budgets and deadlines; no Traefik retry |
| firecrawl-gate | 8 | `firecrawl-api` `/v2/`, machine chain, `firecrawl-api-body` 32768 | KEEP | Same |
| searxng-gate | 8 | `searxng-api` `/search` + Basic, machine chain, `searxng-api-auth` | KEEP | Same |

Label total: 30 + 6 + 8 + 8 + 43 + 7 + 6 + 12 + 11 + 16 + 7 + 77 + 8 + 8 + 8 = 255.

###### Specific judgments

- **Docker socket `:ro`** (KEEP, documentation rule). The `:ro` bind (observed `RW=false`, E03) stops writes to the socket file, not Docker API calls: a process that can connect can still call write methods. The provider needs read and watch only (P03; EXT-N03), so the gap is real but not new; no repository text claims API-level read-only (checked `infra/01-gateway/traefik/README.md`). Recommendation: keep the existing approval and do not add a socket proxy without a concrete gap (DDELTA-R04); any future wording must not call the mount read-only API access.
- **`forwardedHeaders.trustedIPs`** (not set; KEEP). No proxy sits in front of Traefik, so no forwarded header is trusted and the .22 client is never a trusted proxy (DDELTA-R01; P02: `insecure` defaults to false). The RFC 7239 `Forwarded` header is a separate question: whether Traefik strips it is not shown on P02, and which backends read it is known only for Keycloak (`xforwarded`, so it ignores `Forwarded`) and Airflow (`--proxy-headers`, `FORWARDED_ALLOW_IPS=10.250.1.2`). DEFER: an isolated 3.8.0 test with a forged `Forwarded` header, then a per-route Headers rule only where a backend reads it.
- **readTimeout / writeTimeout** (not set; KEEP). P02 defaults in 3.8: `readTimeout` 60 s (request read), `writeTimeout` 0 (no limit), `idleTimeout` 180 s; 0 means no timeout. Gate deadlines from source: Firecrawl `DEADLINES` search 12, scrape 75, map 35, crawl 15, status 10 s (`firecrawl_gate.py`); Crawl4AI profiles `static` 30 s and `render` 45 s (`crawl4ai_gate.py`). Bodies are capped at 32 KiB and 64 KiB, so the 60 s read limit is not reached, and with no write limit a 75 s scrape response is not cut by the entry point. ServersTransport response-header timeout is also unset (P14). The Crawl4AI 504 at 30 s (TSK-0048 E18) matches the gate's own `static` deadline and `GateError(504, …, "UNKNOWN_OUTCOME")`, not a Traefik limit (inference from source; D-TUNE owns it). No global short `writeTimeout` is recommended.
- **`retryNonIdempotentMethod`** (not set; KEEP). P19: default false, retries only when the backend does not answer, `status` default empty. So `req-retry` never resends POST (webhook, ACK, attestation) and does not retry 5xx. Gate routes use the machine chain and have no Traefik retry, so nothing nests with the gates' own budgets. Open point (DEFER on `req-retry`): P19 lists `maxRequestBodyBytes` default 2 MB but does not say what happens above it. Routes on the standard chain that may carry larger bodies (`s3`, `qdrant`, `mlflow`) are affected if it refuses; result `UNKNOWN` until an isolated 3.8.0 test sends a body above 2 MB through `req-retry`. If refused, recommend an explicit per-route value or the machine chain for upload routes.
- **ForwardAuth `trustForwardHeader: false`** (KEEP). P21 marks the option deprecated; the explicit false keeps oauth2-proxy from trusting client-sent `X-Forwarded-*`. Do not flip it to true. Switch condition for the next major version: verify entry point sanitization and the real `X-Forwarded-Prefix`, scheme, host and source chain at the same time. `maxResponseBodySize` 65536 and the three identity headers stay.
- **Body limits** (KEEP, all present): webhook 1 MiB (1048576), ACK 16 KiB (16384), attestation 256 KiB (262144), agent OTLP 4 MiB (4194304, Hermes and OpenClaw), receiver signal 64 KiB (65536); gate labels add Firecrawl 32 KiB and Crawl4AI 64 KiB. No route gets 100 MiB buffering (the unused `large-body` is a CHANGE row).
- **`tracing.sampleRate`** (not set; DEFER). P09: default 1.0, parent-based, so spans with a parent follow the parent's decision; `safeQueryParams` defaults to `[]` (all query values redacted in spans), a rule separate from the access log drop. No same-load comparison of 1.0 against a lower rate exists; the change waits for D-TUNE or D-OBS data on Tempo volume.
- **Access log `OriginStatus` vs `DownstreamStatus`** (not set; DEFER). P06: `OriginStatus` is the backend's code (or Traefik's 502/504 when unreachable), `DownstreamStatus` is the code sent after the middleware chain. The current format is the default `common` text line; which of the two it prints is not stated on P06 and was not tested (`UNKNOWN`). A JSON format would carry both but needs the Alloy parser and dashboards changed in the same change; recommend an isolated test with a middleware-generated 429 first.

###### Disposition totals

| Kind | Leaves | KEEP | CHANGE | DEFER | N/A |
| --- | --- | --- | --- | --- | --- |
| Static | 29 | 29 | 0 | 0 | 0 |
| Compose | 86 | 86 | 0 | 0 | 0 |
| File provider | 159 | 147 | 7 | 5 | 0 |
| Labels | 255 | 255 | 0 | 0 | 0 |
| Total | 529 | 517 | 7 | 5 | 0 |

Rows reviewed: 529 of 529 (source). Rows with an isolated test: 2. Rows confirmed live per leaf here: 0 (image, mounts and socket flag observed, E03). The four unset-option judgments (`trustedIPs`, timeouts, `sampleRate`, access log format) are not leaves and are outside the count.

###### Owner decision and sso-protected-chain removal (2026-12-12)

The owner accepted the per-leaf table and the recommendation for the three DEFER leaves: `sso-protected-chain` is removed from `middleware.yml`. No live router used it (the Prometheus, Loki, Tempo and other SSO routers list `gateway-standard-chain@file`, `sso-errors@file` and `sso-auth@file` directly); the SSO test fixture now lists the same three middlewares, and the router chain test asserts the wrapper is absent. POL-0013 R8 and its body no longer name the wrapper. The file provider watches the main checkout, so the removal is live on merge with no router change. The isolated 3.8.0 cases stay `NOT_RUN` as recorded.

###### Isolated v3.8.0 cases (2026-12-12 21:5x KST)

Run on `traefik:v3.8.0` (the deployed tag) with a file provider, an internal-only Docker network, a Python echo backend and a probe container; all removed afterwards (0 containers, 0 networks left). Retry values as in `gateway-standard-chain` (`attempts 2`, `initialInterval 100ms`).

- Retry body above 2 MB: a 3 MiB `PUT` and `POST` through the retry router both returned 200 and the backend received all 3,145,728 bytes, the same as without retry. The default 2 MB `maxRequestBodyBytes` does not refuse a larger body; the routes that can carry large bodies (`s3`, `qdrant`, `mlflow`) are unaffected. `req-retry` stays KEEP; no per-route value is needed.
- Forged headers: `Forwarded: for=203.0.113.9;proto=http` reached the backend unchanged, while `X-Forwarded-For` was replaced with the real peer. Traefik does not strip the RFC 7239 header. No current backend reads it (Keycloak uses `xforwarded`, Airflow's proxy handling and uvicorn read `X-Forwarded-*`), so there is no live exposure; a backend that starts reading `Forwarded` needs a per-route Headers rule that removes it. DEFER stays, now with the observed behaviour.
- Access log: a middleware 429 is printed as `"GET /limited HTTP/1.1" 429 17 … "limited@file" "-" 0ms`. The default `common` line prints the status sent to the client (DownstreamStatus), and the backend column is `-` when no backend answered, so a middleware refusal is distinguishable without the JSON format. The `OriginStatus` question is closed; the JSON format change is not needed for this.

###### Forwarded removed in the shared chains (2026-12-12)

Owner decision in this session, 2026-12-12 22:3x KST (option A): `strip-forwarded` (`headers.customRequestHeaders.Forwarded: ""`) is added to `gateway-standard-chain` and `gateway-machine-chain`, so every router with middlewares drops a client's RFC 7239 `Forwarded` header before the backend; `X-Forwarded-*` handling is unchanged. An isolated `traefik:v3.8.0` run first showed the empty value removes the header (backend received none). No current backend reads `Forwarded`, so nothing changes in behaviour; a new backend that reads it is covered without a per-route rule. POL-0013 R8 and its body name the middleware. Dynamic file: live on merge, no Traefik recreate; rollback removes the middleware from both chains.

###### Owner decision 2026-12-15

Source: user

In chat on 2026-12-15 the owner, @buenhyden, directed that the Stage 03 records lagging finished work are closed. Every criterion this Task decides is accepted and every Plan pair it holds has PASS evidence, so it is completed; the open items under Remaining Conditions move to the durable owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0056 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0056 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0056 | in-progress | completed | #owner-decision-2026-12-15 |

##### Blockers and Decisions

- The owner chose on 2026-12-11 to remove the two unused middlewares (`large-body`, `openclaw-secure-headers`); they are removed from `middleware.yml` in this change. The file provider watches the main checkout, so the removal takes effect when main is pulled; no router used either, so no route changes. 176 tests of `test_compose_baseline_gates` and `test_quality_observability` pass (25 opt-in skips). `sso-protected-chain` stays DEFER. No other setting changed.
- The 2026-12-12 04:35 KST recreate applies `asDefault` and the query drop; the live check of both belongs to that window (D-TRAEFIK T05).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0066 | W65 | automated | `main` `e62ce3221`: `traefik.yml`, Traefik Compose file, `dynamic/*.y*ml`, root `include` list | Python 3.12 (.venv), PyYAML | Flatten each document to scalar paths; count by kind | 0 | PASS | static 29, Compose 86, file 159, labels 255, total 529 | true | - |
| E02 | AC-0066 | W65 | automated | E01 rows and `TRAEFIK_CONFIG_ITEMS.csv` (census at `576580c09`) | Python 3.12, git | Key and value comparison; `git diff --stat 576580c09 HEAD` over the Traefik folder, root Compose and its includes | 0 | PASS | 0 keys only in census, 0 only current; 17 values differ in quote escaping only; empty diff | true | - |
| E03 | AC-0066 | W65 | observation | Linux .13 `traefik` container, 2026-12-11 | docker | `docker inspect traefik` (image, start time, mounts, socket `RW`, read-only root, cap drop) | 0 | PASS | pinned 3.8.0 digest; started 2026-12-07 03:21 UTC; socket `RW=false`; read-only root; `CapDrop [ALL]`; `no-new-privileges` | true | - |
| E04 | AC-0066 | W65 | review | 25 Traefik v3.8 reference pages (P01 to P25) | curl, WebFetch | Page title check against soft 404; option defaults read for entry points, retry, access log, tracing | 0 | PASS | defaults as cited in the judgments | true | - |
| E05 | AC-0066 | W65 | automated | Branch `chore/owner-decisions-1212` | Python 3.12 (.venv) unittest, Compose validation | `RouteAuthContractTests` RED then GREEN; `test_compose_baseline_gates` (150 run, 25 skipped); `validate-docker-compose.sh` | 0 | PASS | Wrapper absent; SSO fixture direct; no live router referenced it | true | - |
| E06 | AC-0066 | W65 | automated | `traefik:v3.8.0`, internal Docker network, 2026-12-12 21:5x KST | docker, Python 3.13 (alpine) echo backend and probe | `run.sh` (scratch): retry router 1 KiB and 3 MiB PUT/POST, plain 3 MiB PUT, forged `Forwarded` and `X-Forwarded-For`, rate limit 1/min twice; access log | 0 | PASS | 3 MiB passes with retry; `Forwarded` passes, XFF replaced; common line prints 429 with backend `-`; cleanup complete | true | - |
| E07 | AC-0066 | W65 | automated | Branch `chore/agent-n8n-na-forwarded`; isolated `traefik:v3.8.0` | Python 3.12 (.venv) unittest, docker | `RouteAuthContractTests` RED then GREEN; `test_compose_baseline_gates` and `test_interface_policy` (165 run, 25 skipped); route tests; Compose; isolated header run | 0 | PASS | Both chains end with `strip-forwarded`; empty value removes the header | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0066 | accept | accepted | E01,E02,E03,E04,E05 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Owner acceptance of the per-leaf table at `e62ce3221`.
- Done 2026-12-12: the owner accepted the table and the CHANGE leaves; the 3 `sso-protected-chain` leaves are removed.
- Done 2026-12-12 (E06): the three isolated 3.8.0 cases ran; only the `Forwarded` pass-through stays a DEFER item for a backend that may read it.
- Live: the 2026-12-12 04:35 KST recreate and its synthetic query check (T05); `sampleRate` waits for same-load data.
- 2026-12-15 (#owner-decision-2026-12-15): Superseded: the owner acceptance of the per-leaf table (done 2026-12-12) and the `Forwarded` pass-through DEFER item (`strip-forwarded` on both gateway chains since the 2026-12-12 owner decision, E07; POL-0013 R8 names it).
- 2026-12-15 (#owner-decision-2026-12-15): Live: the `sampleRate` decision once same-load data exists belongs to [RUN-0013](../../../05.operations/03.runbooks/02.gateway-and-networking/0013-traefik.md), owner @buenhyden.

#### Handoff

##### Promotion Receipt

Per-leaf audit of 529 current leaves at `main` `e62ce3221`, source only.

##### Next Owner

@buenhyden for AC-0066 and the CHANGE decisions; D-UPGRADE for the 3.7.13 rollback overlay; D-TUNE for the Crawl4AI 30 s deadline and `sampleRate` data.

None in this package since 2026-12-15: RUN-0013 owns the remaining Traefik settings.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
