---
title: "Administration and Experimentation Requirements"
version: "2.1.1"
type: "sdlc/requirement"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "requirements"
artifact_id: "REQ-0012"
created: "2026-03-26"
---

# Administration and Experimentation Requirements

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the requirement payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Problem and Outcome

When service access points, container state, data store debugging tools and
notebook-style experiment tools are scattered, operators waste time on status
checks and incident response. This package keeps the former Laboratory
obligations across capability tiers: RedisInsight (data), Dozzle
(observability), MLflow (AI), and JupyterLab and Open Notebook with SurrealDB
as isolated LABs. It states how administrators, developers and AI agents find
and safely use these tools, and how an isolated LAB is kept apart from HOME
until the owner promotes it. The retired Laboratory directory does not retire
these requirements.

##### Stakeholders

- **System administrator**: monitors container state and logs (Dozzle).
- **Backend developer**: inspects and debugs Redis data (RedisInsight).
- **AI agent**: finds service access points and configuration.
- **Researcher**: runs notebook-style work and experiments (Open Notebook,
  JupyterLab) and tracks models (MLflow).

The owner, @buenhyden, writes, reviews and accepts this package.

#### Scope

##### In Scope

- RedisInsight, Dozzle, Open Notebook with SurrealDB, MLflow and
  JupyterLab; the isolation and promotion readiness of every LAB.

##### Constraints and Exclusions

- **Out of scope**: admin UIs of individual business applications.
- **Non-goals**: hardware-level monitoring, owned by the observability tier;
  one aggregated dashboard, which is not provided.

**Assumptions.**

- The shared SSO (Keycloak) is available for SSO-protected routes.
- No LAB is promoted now; each promotion is a separate, owner-approved change.

**Risks.**

- Dozzle reads the Docker socket. A read-only mount does not restrict Docker
  API reads, so native OIDC and the gateway allowlist are its boundary.
- These tools see Docker, Redis/Valkey, provider APIs and notebook content, so
  a weak boundary exposes the whole host.

#### Requirements

| Requirement ID | Statement | Rationale | Acceptance | Priority |
| --- | --- | --- | --- | --- |
| REQ-0012-FR-0001 | Every administration and experimentation tool must have one documented access point that an operator or agent can find from the shared operations navigation. | Scattered access points waste operators' time on status checks and incident response; an AI agent finds service access points and configuration. | Each tool in scope has a guide in the operations catalog that names its access point. | must |
| REQ-0012-FR-0002 | Every admin tool route must keep its approved gateway, authentication and allowlist boundary: RedisInsight uses SSO with a gateway allowlist; Dozzle uses native OIDC with a gateway allowlist; the MLflow browser route uses SSO. Direct network and API paths need separate access evidence. JupyterLab and Open Notebook, as LABs, have no gateway route; they are reachable only on the LAB host address (loopback by default), and JupyterLab always requires its server token and Open Notebook its own password. | These tools see Docker, Redis/Valkey, provider APIs and notebook content, so a weak boundary exposes the whole host. | RedisInsight, Dozzle and MLflow keep their declared gateway and authentication controls, Open Notebook publishes only on the LAB host address, and JupyterLab refuses to start with a missing or short token; a gateway check does not prove that peer-network access is denied. | must |
| REQ-0012-FR-0004 | Root composition validation must cover the selections `admin` (Dozzle and RedisInsight) and `mlops` and `data-science` (each MLflow and its database provisioner). JupyterLab and Open Notebook are outside root validation; each renders on its own and selects no root service. | This package records no rationale for this requirement. | Root validation renders each listed selection without failure, and the JupyterLab and Open Notebook LABs each render alone; this is not evidence of a running service. | must |
| REQ-0012-FR-0005 | These capabilities are optional and outside the always-on HOME set; their absence must not affect core traffic. Each LAB keeps its own project, network, endpoint inputs, data root and secret copies, and declares where and how it would be promoted. A LAB is promoted only when the owner approves it and a fail-closed readiness report passes, judged on declared resource reservations; an unmeasured value is not a pass. | The package states how an isolated LAB is kept apart from HOME until the owner promotes it; each promotion is a separate, owner-approved change. | Every LAB passes the LAB isolation check, and no LAB is promoted without an owner-approved readiness report whose criteria all pass. | must |

##### Functional Requirements

- **REQ-0012-FR-0001**: Every administration and experimentation tool must have
  one documented access point that an operator or agent can find from the
  shared operations navigation.
- **REQ-0012-FR-0002**: Every admin tool route must keep its approved gateway,
  authentication and allowlist boundary: RedisInsight uses SSO with a gateway
  allowlist; Dozzle uses native OIDC with a gateway allowlist; the MLflow
  browser route uses SSO. Direct network and API paths need separate access
  evidence. JupyterLab and Open Notebook, as LABs, have no gateway route; they
  are reachable only on the LAB host address (loopback by default), and
  JupyterLab always requires its server token and Open Notebook its own password.
- **REQ-0012-FR-0004**: Root composition validation must cover the selections
  `admin` (Dozzle and RedisInsight) and `mlops` and `data-science` (each MLflow
  and its database provisioner). JupyterLab and Open Notebook are outside root
  validation; each renders on its own and selects no root service.
- **REQ-0012-FR-0005**: These capabilities are optional and outside the
  always-on HOME set; their absence must not affect core traffic. Each LAB keeps
  its own project, network, endpoint inputs, data root and secret copies, and
  declares where and how it would be promoted. A LAB is promoted only when the
  owner approves it and a fail-closed readiness report passes, judged on
  declared resource reservations; an unmeasured value is not a pass.

##### Quality Requirements

This package declares no quality requirement and records no reason why none applies.

#### Traceability

##### Sources

This package records the owner's requirements for the laboratory tier; no upstream
document governs it.

##### Verification Links

###### Acceptance Conditions
<!-- core-payload-level:4 -->

- **REQ-0012-FR-0001**: Each tool in scope has a guide in the operations catalog
  that names its access point.
- **REQ-0012-FR-0002**: RedisInsight, Dozzle and MLflow keep their
  declared gateway and authentication controls, Open Notebook publishes only on
  the LAB host address, and JupyterLab refuses to start
  with a missing or short token. A gateway check does not prove that
  peer-network access is denied.
- **REQ-0012-FR-0004**: Root validation renders each listed selection without
  failure, and the JupyterLab and Open Notebook LABs each render alone; this is not evidence of a
  running service.
- **REQ-0012-FR-0005**: Every LAB passes the LAB isolation check, and no LAB is
  promoted without an owner-approved readiness report whose criteria all pass.

###### Verification Method
<!-- core-payload-level:4 -->

Review the catalog guides, the named root selections and the standalone LAB
isolation checks. Record migration or rendering results in the current Task. Verify each running access control in an authorized
observation of the named target. Record a promotion's reservation-based
readiness result and owner approval in its applicable Task under the
[LAB promotion](../05.operations/02.policies/15.labs/0107-lab-promotion.md) contract (POL-0107). @buenhyden judges the conditions and accepts the
requirement once they are met.

###### Downstream Links
<!-- core-payload-level:4 -->

- **Current owner**: [LAB Promotion Policy](../05.operations/02.policies/15.labs/0107-lab-promotion.md)
- **Lineage**: the LAB migration and LAB promotion contract Specs were retired before
  the P17 cutover; POL-0107 owns the promotion contract.
- **Policy**: [LAB promotion](../05.operations/02.policies/15.labs/0107-lab-promotion.md)
- **Retired ADR** (laboratory services): deleted on 2026-11-04; its
  surviving tool selection is summarized in PROD-AD-0011 Traceability.
- **Retired domain Spec** (laboratory): replaced by the laboratory
  guides, policies and runbooks in the operations catalog under
  `docs/05.operations/`.
- **Retired requirement** (laboratory optimization hardening): retired
  under a retired Spec because every clause named an implementation artifact; its
  contract lives in the laboratory operations policy, and its documentation
  traceability clause moved to REQ-0017-FR-0011.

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
