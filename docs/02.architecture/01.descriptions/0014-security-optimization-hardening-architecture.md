---
title: "Security Optimization and Hardening Architecture"
version: "3.0.0"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-16"
artifact_id: "PROD-AD-0014"
parent_ids:
- "REQ-0003"
created: "2026-03-28"
---

# Security Optimization and Hardening Architecture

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

- OpenBao owns KV-v2 secret storage and lookup.
- OpenBao Agent owns AppRole authentication, the token sink, and per-service
  template rendering.
- The gateway owns external TLS termination and routing, and does not own the
  internal OpenBao secret lifecycle.
- Per-application configuration parsing and external KMS/HSM operation are
  outside this architecture.

###### Purpose and Readers
<!-- core-payload-level:5 -->

This document describes the OpenBao and OpenBao Agent boundary implemented in
`infra/03-security/`. The maintainer, service owner, and operator must clearly
separate ownership of the source secret, the rendered output, health, and the
recovery procedure.

###### Context
<!-- core-payload-level:5 -->

Traefik provides the external boundary, and OpenBao Agent provides minimum-scope rendered output to consuming services.

###### Constraints
<!-- core-payload-level:4 -->

Plaintext secrets and placeholder paths are rejected and least privilege is kept. Raft 3-node, auto-unseal, and a remote audit sink are not the current implementation. The source secret and the rendered output maintain separate access boundaries.

Runtime pins are owned by Compose/Dockerfile declarations; the [derived Compose image projection](../../../infra/tech-stack.versions.json) supplies Compose-image drift verification.

#### 컴포넌트 및 데이터 흐름

##### Structure

###### Building Blocks
<!-- core-payload-level:4 -->

The current HOME implementation consists of `openbao` and `openbao-agent` from
`infra/03-security/openbao/docker-compose.yml`, the policy, configuration, and
template files, and a persistent volume. Traefik provides the external
boundary, and OpenBao Agent provides only minimum-scope output to consuming
services.

###### Interfaces
<!-- core-payload-level:4 -->

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| AppRole authentication and token sink | The description names no producer for this interface. | OpenBao Agent | Token state at `/openbao/agent/token` | The description records no failure handling for this interface. |
| Rendered output | OpenBao Agent | Consuming services | `/openbao/out/<service>/`, bind-mounted from `${DEFAULT_SECURITY_DIR}/openbao/out` | The description records no failure handling for this interface. |
| External TLS termination and routing | Traefik (gateway) | The description names no consumer for this interface. | The description links no contract for this interface. | The description records no failure handling for this interface. |

- OpenBao Agent authenticates with AppRole and keeps token state at `/openbao/agent/token`.
- Rendered output is published under `/openbao/out/<service>/`, bind-mounted from `${DEFAULT_SECURITY_DIR}/openbao/out`, for consuming services.

##### Runtime Behavior

###### Normal Flow
<!-- core-payload-level:4 -->

###### Runtime View
<!-- core-payload-level:5 -->

The source secret is stored in OpenBao KV-v2. OpenBao Agent authenticates with
AppRole, keeps restricted token state at `/openbao/agent/token`, and then
renders template output under `/openbao/out/<service>/`, bind-mounted from
`${DEFAULT_SECURITY_DIR}/openbao/out`. The source secret
and the rendered output maintain separate access boundaries.

###### Failure and Recovery
<!-- core-payload-level:4 -->

Healthchecks, persistent data and an explicit recovery procedure keep reliability; health and rendering results must be checkable without exposing the secret value. The recovery procedure is owned by the linked [OpenBao runbook](../../05.operations/03.runbooks/04.security-and-secrets/0085-openbao.md).

#### 배포·운영 토폴로지

##### Deployment View

The current HOME deployment is a single Docker Compose-based OpenBao and
OpenBao Agent structure. The registered hardening and Compose validators check the tracked
configuration. Raft 3-node, auto-unseal, and a remote audit sink
are not the current implementation, and are not treated as the current
topology without a separately approved Requirement and ADR.

#### 지속 운영 문서 승격 계획

- [PROD-AD-0003 Security architecture](0003-security-architecture.md)

The description reflects the current tree at its `updated` date and history lives in Git.

Operations documents: [OpenBao policy](../../05.operations/02.policies/04.security-and-secrets/0085-openbao.md) and [OpenBao runbook](../../05.operations/03.runbooks/04.security-and-secrets/0085-openbao.md).

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

#### Quality Attributes

- **Security**: rejects plaintext secrets and placeholder paths, and keeps
  least privilege.
- **Reliability**: keeps healthchecks, persistent data, and an explicit
  recovery procedure.
- **Observability**: health and rendering results must be checkable without
  exposing the secret value.
- **Operability**: configuration, the Operations procedure, and validation
  results must describe the same current topology.

#### Trade-offs

- The current HOME deployment is a single Docker Compose-based OpenBao and
  OpenBao Agent structure; Raft 3-node, auto-unseal and a remote audit sink are
  not the current implementation and are not treated as the current topology
  without a separately approved Requirement and ADR (Constraints, Deployment
  View).
- The source secret and the rendered output keep separate access boundaries,
  and the Agent provides only minimum-scope output to consuming services
  (Constraints, Building Blocks).

## 관계와 출처

### 관련 문서

#### Decisions

- [PROD-ADR-0013](../02.decisions/0013-openbao-as-secrets-manager.md), which supersedes a retired ADR

#### Requirement Mapping

- [REQ-0003](../../01.requirements/0003-security.md)

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
