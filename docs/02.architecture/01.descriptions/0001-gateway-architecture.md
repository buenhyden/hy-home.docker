---
title: "Gateway Tier Architecture Description"
version: "3.0.3"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-26"
artifact_id: "PROD-AD-0001"
parent_ids:
- "REQ-0001"
created: "2026-03-26"
---

# Gateway Tier Architecture Description

## 설계 대상과 제품 경계

- **Owns:** the `web` (80), `websecure` (443) and `metrics` (8082) entrypoints;
  TLS termination with the local certificate; routing to internal services; the
  file-provided middleware (rate limit, retry, circuit breaker, `Forwarded` stripping,
  ForwardAuth wiring). Admin IP allow lists are per-service Docker labels.
- **Consumes:** the Docker socket (read-only) for discovery, the local
  certificate files, OAuth2 Proxy for ForwardAuth, and Tempo for traces.
- **Does not own:** application logic, database connections, or Keycloak
  identity management.
- **Non-goals:** full payload logging and service-mesh control.

### Purpose and Readers

The Gateway tier is the single ingress of `hy-home.docker`. Traefik provides
Docker-label service discovery, TLS termination and shared middleware. The
former alternative Nginx leaf was retired on 2026-11-10. Requirement owners,
implementers and operators share this view.

### Context

Clients reach the tier over HTTPS from the LAN. Traefik discovers services through the read-only Docker socket, calls OAuth2 Proxy for ForwardAuth, and sends traces to Tempo.

### Constraints

The tier is the only ingress and has no state of its own. `dynamic/tls.yaml` explicitly configures `tls.options.default` with `minVersion: VersionTLS12` and PFS AEAD cipher suites (`POL-0013-R34`), and `config/traefik.yml` bounds `websecure` timeouts (`readTimeout: 60s`, `idleTimeout: 180s`) and OTLP trace sampling (`sampleRate: 0.1`). Full payload logging and service-mesh control are non-goals.

## 컴포넌트 및 데이터 흐름

### Building Blocks

- `traefik` (`infra/01-gateway/traefik/`) joins `edge_net`, `obs_net` and the
  dedicated ingress networks; its static config is `config/traefik.yml` and its
  file provider loads `dynamic/` (middleware, TLS, file routes).

Traefik is the only gateway leaf. The alternative Nginx leaf (selected only by
the `nginx` profile; `/oauth2/`, `/keycloak/` and SeaweedFS `/cdn/` paths) was
retired on 2026-11-10 by owner decision: no Nginx container existed in HOME and
the seven-day Traefik router metrics showed every live route on Traefik.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `web` (80) and `websecure` (443) entrypoints | Traefik | LAN clients over HTTPS | `config/traefik.yml` static config and Docker labels with the file-provided middleware under `dynamic/` | A Traefik outage affects every routed UI; the description records no other failure handling for this interface. |
| `metrics` (8082) entrypoint | Traefik | Prometheus | Prometheus metrics with router and service labels | The description records no failure handling for this interface. |
| OTLP traces to `tempo:4317` | Traefik | Tempo | OTLP | The description records no failure handling for this interface. |
| Docker socket (read-only) discovery | The description names no producer for this interface. | Traefik | Docker labels | The Docker provider adds and removes routes as containers change health and state. |
| ForwardAuth call | OAuth2 Proxy | Traefik | File-provided ForwardAuth middleware under `dynamic/` | The description records no failure handling for this interface. |
| Local certificate files | Local certificate mounts | Traefik | TLS configuration loaded by the file provider from `dynamic/` | The description records no failure handling for this interface. |

Traefik exposes the `web` (80), `websecure` (443) and `metrics` (8082) entrypoints. Routes come from Docker labels and the file-provided middleware under `dynamic/`; metrics go to Prometheus and OTLP traces to `tempo:4317`.

### Runtime Behavior

#### Normal Flow

```text
LAN client -> Traefik (TLS termination, middleware) -> service container
```

The gateway forwards or rewrites request metadata (headers, path) and does not
persist request bodies. Configuration and certificates arrive through mounts;
the gateway keeps no state of its own.

#### Failure and Recovery

A Traefik outage affects every routed UI (see Risks below). The Docker provider adds and removes routes as containers change health and state; the description records no other failure boundary.

## 배포·운영 토폴로지

The root Compose includes the Traefik leaf unconditionally; a profile decides
whether it starts. `traefik` is selected by `core`, `dev` or `local` and
publishes host ports 80/443. The Traefik image is pinned by digest.

## 지속 운영 문서 승격 계획

- [Derived Compose image projection](../../../infra/tech-stack.versions.json)

Traefik TLS minimum version (`VersionTLS12` with PFS AEAD cipher suites) and machine-chain routing are governed by [POL-0013](../../05.operations/02.policies/02.gateway-and-networking/0013-traefik.md) (`POL-0013-R8`, `POL-0013-R34`).

## Quality Attributes

- **Security:** rate limiting, retry, circuit breaking and `Forwarded`
  stripping come from `dynamic/middleware.yml`; request body limits are set per
  route. No HSTS header is configured. `dynamic/tls.yaml` sets `minVersion: VersionTLS12` with PFS AEAD cipher suites (`POL-0013-R34`).
- **Reliability:** the Docker provider adds and removes routes as containers
  change health and state.
- **Scalability:** a new service is routed by Docker labels only.
- **Observability:** Prometheus metrics on `metrics` with router and service
  labels; OTLP traces go directly to `tempo:4317`.
- **Operability:** the Traefik dashboard (`dashboard.${DEFAULT_URL}`) is behind
  `dashboard-auth@file`.

### Risks

- Traefik is the single ingress, so a Traefik outage affects every routed UI.

### Trade-offs

- Traefik is the single ingress and keeps no state of its own; the accepted cost
  (Risks) is that a Traefik outage affects every routed UI.
- `dynamic/tls.yaml` enforces `minVersion: VersionTLS12` with PFS AEAD cipher suites rather than `VersionTLS13`-only to preserve compatibility with LAN clients, while omitting HSTS for the private `.arpa` CA boundary (Constraints, Quality Attributes).
- Full payload logging and service-mesh control are non-goals (Constraints).

## Related Documents

### Decisions

- [PROD-ADR-0001 Traefik and Nginx hybrid](../02.decisions/0001-traefik-nginx-hybrid.md) (Nginx half retired 2026-11-10)

### Requirement Mapping

- [REQ-0001 Gateway requirements](../../01.requirements/0001-gateway.md)
