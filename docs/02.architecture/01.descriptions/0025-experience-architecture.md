---
title: "Experience Tier Architecture Description"
version: "3.0.1"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-AD-0025"
parent_ids:
- "REQ-0018"
created: "2026-10-29"
---

# Experience Tier Architecture Description

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the architecture-description payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 설계 대상과 제품 경계

##### Context and Boundaries

###### System Boundary
<!-- core-payload-level:4 -->

- **Since 2026-12-10 the tier runs nothing in HOME.** The owner moved the whole
  Storybook (static origin, `packages/ui`, docs MCP, Compose and documents) to
  the standalone LAB `labs/storybook`. The root include,
  both HOME routes and `experience_ingress_net` are gone.
- **storybook (LAB):** an unprivileged, read-only static origin on the LAB's own
  `lab_storybook_net`, published only on `LAB_HOST_BIND_IP`, with no gateway
  route, secret or persistent volume.
- **storybook-mcp (LAB):** a read-only docs MCP over the manifests of the same
  build, on the same LAB network and bind address. It accepts only Keycloak
  bearer tokens for its own https resource URL from the `/admins` group; the
  resource host, issuer and CA file are LAB inputs, and an HTTPS front for
  remote clients is the operator's.
- **Selection:** both services use the `lab-storybook` profile and the
  `hy-home.tier: lab` label; `scripts/operations/lab.py` starts them on request.
- **Non-goals:** this tier owns no business application, and static validation
  proves no running service, login or client acceptance.

###### Purpose and Readers
<!-- core-payload-level:5 -->

The `13-experience` tier name stays as the promotion target of the Storybook
LAB ([promotion manifest](../../../labs/storybook/promotion.yaml), `kind: add`).
Stakeholders are UI developers, design reviewers and infrastructure operators.

###### Context
<!-- core-payload-level:5 -->

LAB operators reach the static origin on the LAB bind address; other workspaces
call `storybook-mcp` through an operator-provided HTTPS front with a Keycloak
bearer token. The LAB depends on Keycloak only for MCP token verification.

###### Constraints
<!-- core-payload-level:4 -->

Both images are pinned to one commit with `pull_policy: never`; the static
origin has no SSO, so the bind address is its access control; the MCP
authorizes by token alone; and static validation infers no runtime, TLS or
browser result. A promotion back to HOME restores the gateway route contract
of [POL-0101](../../05.operations/02.policies/15.labs/0101-storybook.md) R7 to R12.

#### 컴포넌트 및 데이터 흐름

##### Structure

###### Building Blocks
<!-- core-payload-level:4 -->

```mermaid
flowchart LR
  Operator -->|LAB bind address| Storybook[storybook static origin]
  Client[Other workspace] -->|HTTPS front, Keycloak bearer| MCP[storybook-mcp]
  MCP --> Keycloak
```

###### Interfaces
<!-- core-payload-level:4 -->

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `${LAB_HOST_BIND_IP}:${LAB_STORYBOOK_HOST_PORT}` static origin | `storybook` on `lab_storybook_net` | LAB operators | [Storybook policy](../../05.operations/02.policies/15.labs/0101-storybook.md) | Both images use `pull_policy: never`, so a missing image fails the start. |
| `storybook-mcp` `/mcp` and protected-resource metadata path | `storybook-mcp` on `lab_storybook_net` | Other workspaces with Keycloak bearer tokens from the `/admins` group | [Storybook policy](../../05.operations/02.policies/15.labs/0101-storybook.md) | The MCP rejects a token with the wrong signature, issuer, audience, lifetime or group, and any other Host. |
| Keycloak token verification | Keycloak | `storybook-mcp` | The description links no contract for this interface. | The description records no failure handling for this interface. |

- `storybook-mcp` serves `docs-list`, `docs-show` and `docs-show-story`.
- Both services use the `lab-storybook` profile.

##### Runtime Behavior

###### Normal Flow
<!-- core-payload-level:4 -->

###### Runtime View
<!-- core-payload-level:5 -->

The LAB is stopped by default. When started, operators read the static origin on
the LAB bind address, and other workspaces call `storybook-mcp` with a Keycloak
token; the server verifies the signature, issuer, audience, lifetime and group
before it returns results.

###### Failure and Recovery
<!-- core-payload-level:4 -->

A missing image fails the start. The MCP rejects a bad token and any other Host. Recovery is stopping the LAB and returning to the earlier image tag; HOME is restored only by a promotion.

#### 배포·운영 토폴로지

##### Deployment View

`labs/storybook/docker-compose.yml` is a separate Compose project
(`hy-home-lab-storybook`) never included by the root. Both images are pinned to
the same commit with `pull_policy: never`.

#### 지속 운영 문서 승격 계획

- [Storybook guide](../../05.operations/01.guides/15.labs/0101-storybook.md)
- [Storybook policy](../../05.operations/02.policies/15.labs/0101-storybook.md)
- [Storybook runbook](../../05.operations/03.runbooks/15.labs/0101-storybook.md)
- [Experience tier packages](../../../infra/13-experience/README.md)
- [PROD-AD-0024](0024-home-development-host.md)

##### Evolution

Changes to the build, routes or token checks follow POL-0101 and its
operations documents; this description changes only when the structure does.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

#### Quality Attributes

Delivery is reproducible from one commit. The static origin serves anyone who
can reach the LAB bind address, and the MCP authorizes by token alone. Static validation
infers no runtime, TLS or browser result.

#### Risks

A build whose commit differs between the two images, or a token accepted for
another audience, would break the contracts that POL-0101 defines.

#### Trade-offs

- Both images are pinned to one commit with `pull_policy: never`, which makes
  delivery reproducible but means a missing image fails the start (Deployment
  View, Failure and Recovery).
- The MCP authorizes by token alone, without cookie-based `sso-auth`; a token
  accepted for another audience would break the POL-0101 contracts (Quality
  Attributes, Risks).
- The tier is optional and outside the default HOME selection, and static
  validation infers no runtime, TLS or browser result (Constraints).

## 관계와 출처

### 관련 문서

#### Decisions

No ADR is linked to this description. POL-0101 and its operations documents, linked under 지속 운영 문서 승격 계획, define the contracts.

#### Requirement Mapping

- [REQ-0018](../../01.requirements/0018-home-development-host.md)

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
