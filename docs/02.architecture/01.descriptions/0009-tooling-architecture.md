---
title: "Platform Operations and Software Verification Architecture Description"
version: "4.0.0"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-16"
artifact_id: "PROD-AD-0009"
parent_ids:
- "REQ-0010"
created: "2026-03-26"
---

# Platform Operations and Software Verification Architecture Description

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

- **Owns:** OpenTofu (IaC CLI helper);
  Registry (private images); Renovate (manual dependency updates); Restic,
  `restic-offsite` and the SQLite export job (cross-platform backup); k6 (the
  default load tool); Pact Broker, WireMock, Conftest and Mailpit.
- **Consumes:** `04-data` `mng-pg` and SeaweedFS; `02-auth` Keycloak through
  ForwardAuth; `06-observability` for k6 and Registry metrics.
- **Does not own:** business application services, the monitoring stack, or
  live-service routing (Gateway).
- **Not in this tier:** SonarQube (`labs/sonarqube`), Locust (`labs/locust`)
  and dbt (`labs/dbt`) are standalone LABs; dbt belongs to Analytics.

###### Purpose and Readers
<!-- core-payload-level:5 -->

This description covers platform operations in `09-platform-ops` and software
verification in `11-quality`: infrastructure automation, backup orchestration,
image storage, dependency updates, load, contract, API-mock and policy tests,
and development mail capture. Public admin UIs sit behind the gateway SSO
boundary, and only services that need it use the data tier.

###### Context
<!-- core-payload-level:5 -->

Public admin UIs sit behind the gateway SSO boundary through ForwardAuth. The tier consumes `mng-pg` and SeaweedFS (`04-data`), Keycloak (`02-auth`), and `06-observability` for k6 and Registry metrics.

###### Constraints
<!-- core-payload-level:4 -->

Only services that need it use the data tier, and each tool uses its own database or schema. Capabilities other than Registry are not activated implicitly, and SonarQube, Locust and dbt remain standalone LABs.

#### 컴포넌트 및 데이터 흐름

##### Structure

###### Building Blocks
<!-- core-payload-level:4 -->

- **Profile-selected services:** Pact
  Broker, Registry, WireMock and Mailpit. WireMock serves requests while its
  profile is active.
- **Job tools:** OpenTofu, Renovate, Restic, k6 and Conftest run for named
  operations.

Directories under `infra/09-platform-ops/` without a Compose file
(`project-registration`, `resource-optimization`, `security-updates`,
`service-integration`) hold no service.

###### Interfaces
<!-- core-payload-level:4 -->

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Mailpit UI route | Mailpit | The description names no consumer for this interface. | ForwardAuth chain with Keycloak (`02-auth`) | The description records no failure handling for this interface. |
| Registry loopback publication | Registry | The description names no consumer for this interface. | `127.0.0.1:${REGISTRY_PORT:-5000}` with no gateway route | The description records no failure handling for this interface. |
| k6 per-run OTLP | k6 | Authenticated Alloy receiver, then Prometheus (`06-observability`) | OTLP | The description records no failure handling for this interface. |
| `mng-pg` databases | `mng-pg` (`04-data`) | Pact Broker | The description links no contract for this interface. | A host failure breaks continuity because SeaweedFS and PostgreSQL share one host. |

The Mailpit UI uses the ForwardAuth chain; Registry has no gateway route and publishes only on `127.0.0.1:${REGISTRY_PORT:-5000}`. k6 sends per-run OTLP to an authenticated Alloy receiver. Terrakube is the standalone LAB `labs/terrakube/` (PROD-ADR-0022 item 9) with its own PostgreSQL, Valkey and local state, no Traefik route and no HOME network.

##### Runtime Behavior

###### Normal Flow
<!-- core-payload-level:4 -->

###### Runtime View
<!-- core-payload-level:5 -->

```text
IaC configuration -> OpenTofu plan -> approved apply
k6 run -> per-run OTLP ingress -> authenticated Alloy receiver -> Prometheus
contract test -> Pact Broker (mng-pg)
```

Pact Broker provisions its own `mng-pg` database. Registry and the
OpenTofu workspace use local persistence. Each tool uses its own database or
schema.

###### Failure and Recovery
<!-- core-payload-level:4 -->

SeaweedFS and PostgreSQL on one host are not independent failure domains, so a host failure breaks continuity (see Quality Attributes and Risks below). The description records no failure boundary beyond the linked operations documents.

#### 배포·운영 토폴로지

##### Deployment View

The root `docker-compose.yml` includes every leaf; a profile selects the
service. `tooling` and `registry` select Registry, published only on
`127.0.0.1:${REGISTRY_PORT:-5000}`; `iac` selects OpenTofu; `dependency-update` selects Renovate; `backup` selects
Restic, `restic-offsite` and the SQLite export job; `testing` selects k6;
`contract-testing` selects Pact Broker and its provisioning job; `api-mock`
selects WireMock; `policy-check` selects Conftest; `dev`, `local` and
`mail-dev` select Mailpit. Pact Broker and WireMock are optional root
packages. Their standalone LAB moves are planned in PROD-ADR-0022; Terrakube has already moved to `labs/terrakube/`. Registry and
Mailpit remain in root Compose. Membership in the root project does not
indicate which profiles are active.

#### 지속 운영 문서 승격 계획

- [OpenTofu operations](../../05.operations/01.guides/10.platform-and-backup/0082-opentofu.md)
- [Pact Broker operations](../../05.operations/01.guides/12.testing-and-quality/0093-pact-broker.md)
- [Derived Compose image projection](../../../infra/tech-stack.versions.json)

##### Evolution

Promoting SonarQube, Locust or dbt back into a root tier is an owner decision
under the LAB promotion contract.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

#### Quality Attributes

- **Security:** the Mailpit UI
  uses the ForwardAuth chain. Registry has no gateway route.
- **Reliability:** IaC state stays in the declared backend. SeaweedFS and
  PostgreSQL on one host are not independent failure domains, so a host failure
  breaks continuity; backup and isolated recovery need separate evidence.
- **Scalability:** no auto-scaling is implemented.

#### Risks

Restic, the only cross-platform backup path, runs only when `backup` is
selected; Compose declares no schedule for it.

#### Trade-offs

- SeaweedFS and PostgreSQL run on one host and are not independent failure
  domains, so a host failure breaks continuity; backup and isolated recovery
  need separate evidence (Quality Attributes).
- Restic, the only cross-platform backup path, runs only when `backup` is
  selected and Compose declares no schedule for it (Risks).
- No auto-scaling is implemented (Quality Attributes).
- Capabilities other than Registry are not activated implicitly, and
  SonarQube, Locust and dbt stay standalone LABs (Constraints).

## 관계와 출처

### 관련 문서

#### Decisions

- [PROD-ADR-0022 HOME Membership and Planned LABs](../02.decisions/0022-home-lab-membership.md)

#### Requirement Mapping

- [REQ-0010 Tooling requirements](../../01.requirements/0010-tooling.md)

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
