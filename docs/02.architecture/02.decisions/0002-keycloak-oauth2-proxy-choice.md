---
title: "Choice of Keycloak and OAuth2 Proxy for IAM and SSO"
version: "3.0.0"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-16"
artifact_id: "PROD-ADR-0002"
parent_ids:
- "PROD-AD-0002"
created: "2026-03-26"
---

# PROD-ADR-0002: Choice of Keycloak and OAuth2 Proxy for IAM and SSO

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

This document covers the technical background for choosing Keycloak and OAuth2 Proxy as the authentication scheme for `hy-home.docker`. It is a choice made for standard OIDC protocol compliance, support for various authentication methods, and implementation of a ForwardAuth architecture that protects existing services without client-side code changes.

We need an authentication system that is:

1. Centrally managed.
2. Protocol-standard (OIDC, SAML).
3. Easily integrable with Traefik.
4. Capable of protecting "dumb" upstream services that don't have built-in auth.

###### Sources
<!-- core-payload-level:5 -->

The confirming evidence for this decision is limited to the Architecture Description, Spec, and Operations documents linked below, and the current repository configuration. It makes no claim about runtime state without separate execution evidence.

- **PRD**: [../../01.requirements/0002-auth.md](../../01.requirements/0002-auth.md)
- **Architecture Description**: [../descriptions/0002-auth-architecture.md](../01.descriptions/0002-auth-architecture.md)

###### Decision Scope
<!-- core-payload-level:4 -->

Explicit non-goals:

- This ADR does not change runtime behavior.
- This ADR does not rewrite historical decision evidence.
- Implementation details remain in linked specs, plans, and tasks.

#### 검토한 기술 대안

##### Options

###### Considered Options
<!-- core-payload-level:4 -->

- **Authelia**: A lightweight alternative. While good, it lacks the advanced identity provider features and wide community support of Keycloak.
- **Casdoor**: Another IAM. Less "enterprise-proven" compared to Keycloak in our assessment.
- **App-level Auth**: Implementing auth in each app. Rejected due to high maintenance and lack of unified security policy.

###### Trade-offs
<!-- core-payload-level:4 -->

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| Authelia | A lightweight alternative that the ADR describes as good. | It lacks the advanced identity provider features and wide community support of Keycloak. | Not chosen because it lacks the advanced identity provider features and wide community support of Keycloak. |
| Casdoor | The ADR records no benefit for this option. | Less enterprise-proven compared to Keycloak in the project's assessment. | Not chosen because it is less enterprise-proven in the project's assessment. |
| App-level Auth | The ADR records no benefit for this option. | High maintenance and lack of a unified security policy. | Rejected due to high maintenance and lack of a unified security policy. |
| Keycloak as Identity/OIDC Provider with OAuth2 Proxy as ForwardAuth middleware | Robust, standard-based, zero-trust ready and a unified UI; enforces authentication at the Traefik ingress without modifying internal applications. | Higher resource consumption (Keycloak is Java/Quarkus-based) and increased complexity in managing realms and clients. | Keycloak is the industry standard for open-source IAM with SSO, Identity Brokering and MFA, and the combination integrates natively with Traefik via the ForwardAuth middleware pattern. |

Authelia lacks the advanced identity provider features and wide community support of Keycloak. Casdoor is less enterprise-proven in our assessment. App-level auth was rejected due to high maintenance and lack of unified security policy.

#### 선택과 근거

##### Decision

###### Chosen Option
<!-- core-payload-level:4 -->

We decided to use:

- **Keycloak**: As the primary Identity/OIDC Provider.
- **OAuth2 Proxy**: As the ForwardAuth middleware provider.

###### Rationale
<!-- core-payload-level:5 -->

- **Keycloak** is the industry standard for open-source IAM, offering rich features like SSO, Identity Brokering, and MFA out of the box.
- **OAuth2 Proxy** allows us to enforce authentication at the ingress layer (Traefik) without modifying the source code of internal applications.
- This combination is well-supported, highly configurable, and integrates natively with our Traefik gateway via the ForwardAuth middleware pattern.

###### Authority and Effect
<!-- core-payload-level:4 -->

Decided by the owner, @buenhyden; status `accepted`. No separate approval record is linked. Effective from 2026-03-26.

#### 운영 영향 및 이관 대상

##### Consequences

###### Impacts
<!-- core-payload-level:4 -->

- **Pros**: Robust, standard-based, zero-trust ready, unified UI for users.
- **Cons**: higher resource consumption (Keycloak is Java/Quarkus-based), increased complexity in managing realms and clients.

###### AI Agent Guidance
<!-- core-payload-level:5 -->

Agents must use the OIDC discovery endpoint provided by Keycloak (`/realms/hy-home.realm/.well-known/openid-configuration`) to obtain token information.

###### Follow-up
<!-- core-payload-level:4 -->

On 2026-11-17 the owner, @buenhyden, directed an in-place amendment of this
record: its sections moved line for line to the core decision form, and the
options table under Trade-offs was derived from the options it records. The
decision text is unchanged.

No follow-up work is recorded in this decision; implementation details remain in linked specs, plans, and tasks.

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
