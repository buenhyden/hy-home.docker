---
title: "Dedicated Ingress for SSO-Only Backends"
version: "2.0.0"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-16"
artifact_id: "PROD-ADR-0021"
parent_ids:
- "PROD-AD-0001"
- "PROD-AD-0022"
created: "2026-11-07"
---

# PROD-ADR-0021: Dedicated Ingress for SSO-Only Backends

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the architecture-decision payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 개발 맥락과 제약

##### Context

###### Problem and Drivers
<!-- core-payload-level:4 -->

PROD-ADR-0017 segments the root Compose into per-flow networks and states that a
compromised container reaches only the peers it is wired to. Traefik reaches
almost every routed backend over one shared network, `edge_net`, so every
backend is wired to every other. A backend whose only access control is the
gateway `sso-auth` middleware is therefore reachable without SSO by every
`edge_net` member through its service name. The 2026-11-07 render found
seventeen such backends among 38 `edge_net` members. The Traefik v3.7 Docker
provider makes no isolation claim; its `network` option only picks the network
Traefik uses. Two backends already avoid the problem: Storybook shares an
internal ingress network only with Traefik, and RedisInsight binds its
listener to its Traefik-only ingress address.

- SSO at the gateway must not be bypassable from a neighbouring backend.
- Keep PROD-ADR-0017's explicit, internal, per-flow networks.
- Change only what lacks its own authentication.
- Stay within Compose, without a service mesh or extra proxy.

###### Sources
<!-- core-payload-level:5 -->

- [PROD-ADR-0017](0017-segmented-per-flow-networks.md)
- [PROD-AD-0022](../01.descriptions/0022-standardize-infra-net.md)
- [PROD-AD-0001](../01.descriptions/0001-gateway-architecture.md)

###### Decision Scope
<!-- core-payload-level:4 -->

This decision covers routed backends whose only access control is the gateway
`sso-auth` middleware. Backends with their own login, OIDC or API credential
stay on `edge_net`.

#### 검토한 기술 대안

##### Options

###### Considered Options
<!-- core-payload-level:4 -->

- Keep the shared `edge_net` and accept the risk: rejected; one compromised
  backend opens every SSO-only one.
- Add application credentials to each backend: rejected as the general fix;
  many of these services have no built-in authentication, and those that do
  differ in mechanism.
- Group backends on a few ingress networks: rejected; backends in a group can
  still reach one another.
- Bind each listener to a fixed ingress address (the RedisInsight pattern):
  kept only for a backend that also needs `edge_net` for outbound calls,
  because it needs a fixed address and an application bind setting.
- One internal ingress network per SSO-only backend, shared only with Traefik:
  selected.

###### Trade-offs
<!-- core-payload-level:4 -->

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Keep the shared `edge_net` and accept the risk | The ADR records no benefit for this option. | One compromised backend opens every SSO-only one. | Rejected; one compromised backend opens every SSO-only one. |
| Add application credentials to each backend | The ADR records no benefit for this option. | Many of these services have no built-in authentication, and those that do differ in mechanism. | Rejected as the general fix for that reason. |
| Group backends on a few ingress networks | The ADR records no benefit for this option. | Backends in a group can still reach one another. | Rejected; backends in a group can still reach one another. |
| Bind each listener to a fixed ingress address (the RedisInsight pattern) | Lets a backend keep `edge_net` for outbound calls while its listener is reachable only on the ingress address. | It needs a fixed address and an application bind setting. | Kept only for a backend that also needs `edge_net` for outbound calls. |
| One internal ingress network per SSO-only backend, shared only with Traefik | A compromised backend no longer reaches an SSO-only backend unless a declared flow connects them, and the network graph states each backend's real peers. | Traefik joins one more network per SSO-only backend, each consuming a `/24` in `10.250.0.0/16`; each moved backend needs a `traefik.docker.network` label, and a missing label shows up as a broken route. | Selected; gateway SSO must not be bypassable from a neighbouring backend, staying within Compose without a service mesh or extra proxy. |

- Trade-off: Traefik joins one more network per SSO-only backend, and each one
  consumes a `/24` in `10.250.0.0/16`.
- Trade-off: each moved backend needs a `traefik.docker.network` label, and a
  missing label shows up as a broken route.

#### 선택과 근거

##### Decision

###### Chosen Option
<!-- core-payload-level:4 -->

1. Each routed backend whose only access control is `sso-auth` is attached to
   one internal ingress network that only Traefik shares, and sets
   `traefik.docker.network` to that network.
2. Such a backend is not on `edge_net`. If it needs `edge_net` for its own
   outbound calls, it keeps `edge_net` only when its listener can bind to the
   ingress address alone.
3. A flow that today exists only through `edge_net` moves to a named network
   that carries only that flow's peers.
4. Backends with their own login, OIDC or API credential stay on `edge_net`.
5. PROD-ADR-0017's rules for subnets, `internal: true` and GDE-0077 updates apply to
   every new network.

###### Authority and Effect
<!-- core-payload-level:4 -->

Decided by the owner, @buenhyden; status `accepted`. The owner accepted this
decision on 2026-11-07 together with the Spec and Plan that implemented it. Effective
from 2026-11-07.

#### 운영 영향 및 이관 대상

##### Consequences

###### Impacts
<!-- core-payload-level:4 -->

- Positive: a compromised backend no longer reaches an SSO-only backend unless
  a declared flow connects them.
- Positive: the network graph states each backend's real peers.

###### Follow-up
<!-- core-payload-level:4 -->

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

The implementing Spec confirmed the backend list and flows, implemented the networks
and applied the change in HOME under its own approval; it was completed and retired
before the P17 cutover. This record and the Compose network declarations hold what
remains current.

###### Compliance
<!-- core-payload-level:5 -->

A render test in `tests/validation/test_p02_service_contracts.py` fails when an
SSO-only backend is on `edge_net` or shares a network with anything other than
Traefik and its declared flow peers.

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
