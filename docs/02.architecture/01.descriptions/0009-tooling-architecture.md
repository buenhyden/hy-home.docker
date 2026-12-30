---
title: "Platform Operations and Software Verification Architecture Description"
version: "4.1.0"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-30"
artifact_id: "PROD-AD-0009"
parent_ids:
- "REQ-0010"
created: "2026-03-26"
---

# Platform Operations and Software Verification Architecture Description

## 설계 대상과 제품 경계

- **Owns:** OpenTofu (IaC CLI helper);
  Registry (private images); Renovate (manual dependency updates); Restic,
  `restic-offsite` and the SQLite export job (cross-platform backup); k6 (the
  default load tool); Conftest and Mailpit.
- **Consumes:** `02-auth` Keycloak through ForwardAuth (Mailpit UI);
  `06-observability` for k6 and Registry metrics.
- **Does not own:** business application services, the monitoring stack, or
  live-service routing (Gateway).
- **Not in this tier:** SonarQube (`labs/sonarqube`), Locust (`labs/locust`),
  dbt (`labs/dbt`), WireMock (`labs/wiremock`), Pact Broker (`labs/pact-broker`),
  and Terrakube (`labs/terrakube`) are standalone LABs outside root Compose; dbt
  belongs to Analytics.

### Purpose and Readers

This description covers platform operations in `09-platform-ops` and software
verification in `11-quality`: infrastructure automation, backup orchestration,
image storage, dependency updates, load, contract, API-mock and policy tests,
and development mail capture. Public admin UIs sit behind the gateway SSO
boundary, and only services that need it use the data tier.

### Context

Public admin UIs (Mailpit) sit behind the gateway SSO boundary through ForwardAuth. The tier consumes Keycloak (`02-auth`) and `06-observability` for k6 and Registry metrics. Pact Broker and WireMock operate as standalone LABs outside this tier.

### Constraints

Only services that need it use the data tier, and each tool uses its own database or schema. Capabilities other than Registry are not activated implicitly, and SonarQube, Locust and dbt remain standalone LABs.

## 컴포넌트 및 데이터 흐름

### Building Blocks

- **Profile-selected services:** Registry (`tooling` or `registry`) and Mailpit
  (`dev`, `local` or `mail-dev`, routed behind `gateway-standard-chain`,
  `sso-errors` and `sso-auth`). WireMock and Pact Broker moved to standalone
  LABs (`labs/wiremock`, `labs/pact-broker`) on 2026-12-26.
- **Job tools:** OpenTofu, Renovate, Restic, k6 and Conftest run for named
  operations; peerless job tools share the project default network as their
  trust boundary.

Directories under `infra/09-platform-ops/` without a Compose file
(`project-registration`, `resource-optimization`, `security-updates`,
`service-integration`) hold no service.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Mailpit UI route | Mailpit | The description names no consumer for this interface. | ForwardAuth chain with Keycloak (`02-auth`) | The description records no failure handling for this interface. |
| Registry loopback publication | Registry | The description names no consumer for this interface. | `127.0.0.1:${REGISTRY_PORT:-5000}` with no gateway route | The description records no failure handling for this interface. |
| k6 per-run OTLP | k6 | Authenticated Alloy receiver, then Prometheus (`06-observability`) | OTLP | The description records no failure handling for this interface. |

The Mailpit UI uses the ForwardAuth chain; Registry has no gateway route and publishes only on `127.0.0.1:${REGISTRY_PORT:-5000}`. k6 sends per-run OTLP to an authenticated Alloy receiver. Terrakube (`labs/terrakube/`), Pact Broker (`labs/pact-broker/`), and WireMock (`labs/wiremock/`) run as standalone LABs with no HOME gateway route and no HOME network attachment.

### Runtime Behavior

#### Normal Flow

```text
IaC configuration -> OpenTofu plan -> approved apply
k6 run -> per-run OTLP ingress -> authenticated Alloy receiver -> Prometheus
backup job -> restic local snapshots -> encrypted R2 offsite sync
```

Registry and the OpenTofu workspace use local persistence. Contract testing
(`labs/pact-broker`) and API mocking (`labs/wiremock`) run in their own LAB
projects with isolated state outside `mng-pg`.

#### Failure and Recovery

SeaweedFS and PostgreSQL on one host are not independent failure domains, so a host failure breaks continuity (see Quality Attributes and Risks below). The description records no failure boundary beyond the linked operations documents.

## 배포·운영 토폴로지

The root `docker-compose.yml` includes every leaf; a profile selects the
service. `tooling` and `registry` select Registry, published only on
`127.0.0.1:${REGISTRY_PORT:-5000}` (host exposure acceptable only while the host
is trusted); `iac` selects OpenTofu; `dependency-update` selects Renovate;
`backup` selects Restic, `restic-offsite` and the SQLite export job; `testing`
selects k6; `policy-check` selects Conftest; `dev`, `local` and `mail-dev`
select Mailpit. WireMock and Pact Broker moved to standalone LABs
(`labs/wiremock` and `labs/pact-broker`) on 2026-12-26 and are no longer root
packages; Terrakube runs in `labs/terrakube/`. Static hardening checks run via
`scripts/hardening/check-all-hardening.sh 09-platform-ops 11-quality` and the CI
`infrastructure-hardening` job; these prove configuration only, not running
services. Membership in the root project does not indicate which profiles are
active.

## 지속 운영 문서 승격 계획

- [OpenTofu operations](../../05.operations/01.guides/10.platform-and-backup/0082-opentofu.md)
- [Pact Broker LAB operations](../../05.operations/01.guides/15.labs/0093-pact-broker.md)
- [Tooling optimization hardening guide](../../05.operations/01.guides/10.platform-and-backup/0063-tooling-optimization-hardening.md)
- [Tooling optimization hardening policy](../../05.operations/02.policies/10.platform-and-backup/0063-tooling-optimization-hardening.md)
- [Tooling optimization hardening runbook](../../05.operations/03.runbooks/10.platform-and-backup/0063-tooling-optimization-hardening.md)
- [Derived Compose image projection](../../../infra/tech-stack.versions.json)
- Planned hardening tracks OpenTofu plan/apply gates and state locking/backup, Registry image signing/scan blocking, and k6 baseline comparison.
- Consolidated and retired the former Platform Operations and Quality Optimization Hardening Architecture Description (`PROD-AD-0020`) into this description on 2026-12-30.

Promoting SonarQube, Locust or dbt back into a root tier is an owner decision
under the LAB promotion contract.

## Quality Attributes

- **Security:** the Mailpit UI
  uses the ForwardAuth chain. Registry has no gateway route.
- **Reliability:** IaC state stays in the declared backend. SeaweedFS and
  PostgreSQL on one host are not independent failure domains, so a host failure
  breaks continuity; backup and isolated recovery need separate evidence.
- **Scalability:** no auto-scaling is implemented.

### Risks

Restic, the only cross-platform backup path, runs only when `backup` is
selected; Compose declares no schedule for it.

### Trade-offs

- SeaweedFS and PostgreSQL run on one host and are not independent failure
  domains, so a host failure breaks continuity; backup and isolated recovery
  need separate evidence (Quality Attributes).
- Restic, the only cross-platform backup path, runs only when `backup` is
  selected and Compose declares no schedule for it (Risks).
- No auto-scaling is implemented (Quality Attributes).
- Capabilities other than Registry are not activated implicitly, and
  SonarQube, Locust and dbt stay standalone LABs (Constraints).

## Related Documents

### Decisions

- [PROD-ADR-0022 HOME Membership and Planned LABs](../02.decisions/0022-home-lab-membership.md)

### Requirement Mapping

- [REQ-0010 Tooling requirements](../../01.requirements/0010-tooling.md)
