---
title: "Experience Tier Architecture Description"
version: "2.0.0"
type: "sdlc/architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-10"
layer: "architecture"
artifact_id: "AD-0032"
parent_ids:
- "REQ-0027"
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

#### Context and Boundaries

##### System Boundary

- **Since 2026-12-10 the tier runs nothing in HOME.** The owner moved the whole
  Storybook (static origin, `packages/ui`, docs MCP, Compose and documents) to
  the standalone LAB `labs/storybook` (SPEC-0276 TSK-0054). The root include,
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
<!-- core-payload-level:4 -->

The `13-experience` tier name stays as the promotion target of the Storybook
LAB ([promotion manifest](../../../labs/storybook/promotion.yaml), `kind: add`).
Stakeholders are UI developers, design reviewers and infrastructure operators.

###### Context
<!-- core-payload-level:4 -->

LAB operators reach the static origin on the LAB bind address; other workspaces
call `storybook-mcp` through an operator-provided HTTPS front with a Keycloak
bearer token. The LAB depends on Keycloak only for MCP token verification.

##### Constraints

Both images are pinned to one commit with `pull_policy: never`; the static
origin has no SSO, so the bind address is its access control; the MCP
authorizes by token alone; and static validation infers no runtime, TLS or
browser result. A promotion back to HOME restores the gateway route contract
of [POL-0101](../../05.operations/02.policies/15.labs/0101-storybook.md) R7 to R12.

#### Structure

##### Building Blocks

```mermaid
flowchart LR
  Operator -->|LAB bind address| Storybook[storybook static origin]
  Client[Other workspace] -->|HTTPS front, Keycloak bearer| MCP[storybook-mcp]
  MCP --> Keycloak
```

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `${LAB_HOST_BIND_IP}:${LAB_STORYBOOK_HOST_PORT}` static origin | `storybook` on `lab_storybook_net` | LAB operators | [Storybook policy](../../05.operations/02.policies/15.labs/0101-storybook.md) | Both images use `pull_policy: never`, so a missing image fails the start. |
| `storybook-mcp` `/mcp` and protected-resource metadata path | `storybook-mcp` on `lab_storybook_net` | Other workspaces with Keycloak bearer tokens from the `/admins` group | [Storybook policy](../../05.operations/02.policies/15.labs/0101-storybook.md) | The MCP rejects a token with the wrong signature, issuer, audience, lifetime or group, and any other Host. |
| Keycloak token verification | Keycloak | `storybook-mcp` | The description links no contract for this interface. | The description records no failure handling for this interface. |

- `storybook-mcp` serves `docs-list`, `docs-show` and `docs-show-story`.
- Both services use the `lab-storybook` profile.

#### Runtime Behavior

##### Normal Flow

###### Runtime View
<!-- core-payload-level:4 -->

The LAB is stopped by default. When started, operators read the static origin on
the LAB bind address, and other workspaces call `storybook-mcp` with a Keycloak
token; the server verifies the signature, issuer, audience, lifetime and group
before it returns results.

###### Deployment View
<!-- core-payload-level:4 -->

`labs/storybook/docker-compose.yml` is a separate Compose project
(`hy-home-lab-storybook`) never included by the root. Both images are pinned to
the same commit with `pull_policy: never`.

##### Failure and Recovery

A missing image fails the start. The MCP rejects a bad token and any other Host. Recovery is stopping the LAB and returning to the earlier image tag; HOME is restored only by a promotion.

#### Quality Scenarios

##### Scenarios

###### Quality Attributes
<!-- core-payload-level:4 -->

Delivery is reproducible from one commit. The static origin serves content only
to administrators, and the MCP authorizes by token alone. Static validation
infers no runtime, TLS or browser result.

###### Risks
<!-- core-payload-level:4 -->

A build whose commit differs between the two images, or a token accepted for
another audience, would break the contracts that POL-0101 defines.

##### Trade-offs

- Both images are pinned to one commit with `pull_policy: never`, which makes
  delivery reproducible but means a missing image fails the start (Deployment
  View, Failure and Recovery).
- The MCP authorizes by token alone, without cookie-based `sso-auth`; a token
  accepted for another audience would break the POL-0101 contracts (Quality
  Attributes, Risks).
- The tier is optional and outside the default HOME selection, and static
  validation infers no runtime, TLS or browser result (Constraints).

#### Decisions and Adoption

##### Decisions

No ADR is linked to this description. POL-0101 and its operations documents, linked under Currentness and Lineage, define the contracts.

##### Adoption Boundaries

###### Requirement Mapping
<!-- core-payload-level:4 -->

- [REQ-0027](../../01.requirements/0027-home-development-host.md)

###### Currentness and Lineage
<!-- core-payload-level:4 -->

- SPEC-0219 (retired; version history)
- [Storybook guide](../../05.operations/01.guides/15.labs/0101-storybook.md)
- [Storybook policy](../../05.operations/02.policies/15.labs/0101-storybook.md)
- [Storybook runbook](../../05.operations/03.runbooks/15.labs/0101-storybook.md)
- [Experience tier packages](../../../infra/13-experience/README.md)
- [AD-0031](0031-home-development-host.md)

###### Evolution
<!-- core-payload-level:4 -->

Changes to the build, routes or token checks follow POL-0101 and its
operations documents; this description changes only when the structure does.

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
