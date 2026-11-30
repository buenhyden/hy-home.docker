---
title: "Security Tier Architecture Description"
version: "3.0.1"
type: "sdlc/architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-11-30"
layer: "architecture"
artifact_id: "AD-0003"
parent_ids:
- "REQ-0003"
created: "2026-03-26"
---

# Security Tier Architecture Description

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

- **OpenBao:** single-node integrated Raft storage, AppRole Agent rendering,
  native Keycloak OIDC for humans, and a Traefik UI route on
  `gateway-standard-chain@file`.
- **Storage:** Raft snapshots protect stored state; Shamir unseal or recovery
  custody protects access to it.
- **Independent custody:** unseal shares, the CA key and backup recovery
  material follow the current single-administrator policy. Backup and R2
  credentials and account recovery are not ordinary OpenBao consumer
  migrations.
- **Credentials:** root tokens, unseal shares, AppRole RoleID and SecretID,
  Agent tokens, the OIDC client secret and rendered values stay outside Git and
  evidence.
- **Non-goals:** automatic credential generation, a completed Vault-to-OpenBao
  data migration, and multi-node Raft HA.

###### Purpose and Readers
<!-- core-payload-level:4 -->

`03-security` owns machine-secret storage and rendering. OpenBao plus
`openbao-agent` is the HOME implementation; Vault and `vault-agent` were
removed in SPEC-0180 S08. Security operators own seal and unseal custody,
policy, authentication methods, snapshots and migration; consumer tiers own the
least-privilege paths they request. Bootstrap, recovery and backup custody stay
independent of OpenBao so services can be restored without it.

###### Context
<!-- core-payload-level:4 -->

Humans authenticate to OpenBao through native Keycloak OIDC; `openbao-agent` authenticates by AppRole and renders secret files that consumer tiers read. Traefik serves the UI route on `gateway-standard-chain@file`.

##### Constraints

Credentials (root tokens, unseal shares, AppRole RoleID and SecretID, Agent tokens, the OIDC client secret and rendered values) stay outside Git and evidence. Access fails closed on auth, seal or CA failure, and TLS validation is never disabled. Multi-node Raft HA and automatic credential generation are non-goals.

#### Structure

##### Building Blocks

```mermaid
flowchart LR
  Human -->|native OIDC| Keycloak
  Keycloak --> OpenBao
  Agent[openbao-agent] -->|AppRole| OpenBao
  OpenBao --> Raft[(OpenBao Raft data)]
  Agent --> Rendered[Agent-rendered secret file]
  Consumer --> Rendered
```

`openbao-agent` (`infra/03-security/openbao/config/agent.hcl`) reads AppRole
material from mounted secret files, obtains a renewable token and writes the
approved templates to the declared output volume. Its own listener serves only
`/agent/v1/metrics`. Human OIDC group claims map to narrow policies under
`config/policies/`; root is break-glass. The initial and temporary recovery
roots are revoked only after a working non-root administrative path, Agent
rendering, a protected snapshot and denial tests exist.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Native Keycloak OIDC for humans | Keycloak | OpenBao | Human OIDC group claims mapped to policies under `config/policies/` | Access fails closed on auth failure. |
| AppRole authentication | OpenBao | `openbao-agent` | `infra/03-security/openbao/config/agent.hcl` | Access fails closed on auth or seal failure. |
| Agent-rendered secret files | `openbao-agent` | Consumer tiers | Approved templates in `infra/03-security/openbao/config/agent.hcl` written to the declared output volume | An OpenBao outage stops new renders until it is unsealed. |
| `/agent/v1/metrics` listener | `openbao-agent` | The description names no consumer for this interface. | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Raft snapshot API `sys/storage/raft/snapshot` | OpenBao | Protected operator custody | Policy `backup-snapshot.hcl` | The description records no failure handling for this interface. |
| `openbao` scrape job | OpenBao | Prometheus | `infra/06-observability/prometheus/config/prometheus.dev.yml` | The description records no failure handling for this interface. |
| Traefik UI route | OpenBao | Traefik | `gateway-standard-chain@file` | The description records no failure handling for this interface. |

`openbao-agent` serves only `/agent/v1/metrics` on its own listener. Snapshots use the authenticated Raft API (`sys/storage/raft/snapshot`, policy `backup-snapshot.hcl`); human OIDC group claims map to policies under `config/policies/`; Prometheus declares an `openbao` scrape job.

#### Runtime Behavior

##### Normal Flow

###### Runtime View
<!-- core-payload-level:4 -->

An operator or the Agent authenticates, policy limits the KV paths, and the
Agent writes only declared templates to the consumer volume. Snapshots flow
from the authenticated Raft API (`sys/storage/raft/snapshot`, policy
`backup-snapshot.hcl`) to protected operator custody; unseal shares follow a
separate path and never enter a snapshot. The renderer issuer, backup snapshot
token and administrative access have different capabilities, and their source
fixtures keep denial, no-overwrite, publication-race and uncertain-cleanup
checks. A token-operation test is not a deployed credential ceremony, and a
valid Raft snapshot is not an isolated semantic restore.

###### Deployment View
<!-- core-payload-level:4 -->

`openbao` and `openbao-agent` (`infra/03-security/openbao/docker-compose.yml`)
are selected by `core`, `dev`, `local`, `security` or `secrets` and join
`secrets_net` and `obs_net`; `openbao` also joins `edge_net`. The root Compose
project owns shared networks, secrets and selection, so leaf-only Compose
execution is not root-stack readiness evidence. The former Vault data tree
was disposed of on 2026-09-25 (POL-0021), and the isolated readiness rig no
longer runs Vault (SPEC-0275), so no Vault component remains. Prometheus declares
an `openbao` scrape job (`infra/06-observability/prometheus/config/prometheus.dev.yml`);
scrape success is not asserted here.

##### Failure and Recovery

Single-node Raft is not HA: an OpenBao outage stops new renders until it is unsealed, and a sealed restart needs independent unseal custody (see Risks below). Recovery uses authenticated Raft snapshots restored on isolated storage; unseal shares never enter a snapshot.

#### Quality Scenarios

##### Scenarios

###### Quality Attributes
<!-- core-payload-level:4 -->

- **Security:** fail closed on auth, seal or CA failure; trust the Keycloak CA;
  never disable TLS validation or expose unauthenticated generate-root on the
  ordinary listener.
- **Reliability:** health, unsealed status, Agent authentication, token
  renewal, render output and consumer acceptance are separate evidence.
- **Recoverability:** take authenticated Raft snapshots and rehearse restore on
  isolated new storage with consumers and egress disabled. A snapshot restores
  the token state present at capture, so recovered root tokens must be
  rechecked.
- **Measurement:** REQ-0003's measures separate source render, isolated
  security tests, audit observations and timed recovery; the owning Task
  records the results.

###### Risks
<!-- core-payload-level:4 -->

Single-node Raft is not HA: an OpenBao outage stops new renders until it is
unsealed. A sealed restart needs the independent unseal custody.

##### Trade-offs

- OpenBao runs single-node integrated Raft and multi-node Raft HA is a
  non-goal (Constraints); the accepted cost is that an OpenBao outage stops
  new renders until it is unsealed and a sealed restart needs the independent
  unseal custody (Risks).
- Bootstrap, recovery and backup custody stay independent of OpenBao so
  services can be restored without it (Purpose and Readers); unseal shares
  follow a separate path and never enter a snapshot.
- Access fails closed on auth, seal or CA failure rather than degrading
  (Quality Attributes).
- Cluster expansion needs a separate design with failure-domain evidence
  (Evolution).

#### Decisions and Adoption

##### Decisions

- [ADR-0050 OpenBao as secrets manager](../02.decisions/0050-openbao-as-secrets-manager.md)

##### Adoption Boundaries

###### Requirement Mapping
<!-- core-payload-level:4 -->

- [REQ-0003 Security requirements](../../01.requirements/0003-security.md)

###### Currentness and Lineage
<!-- core-payload-level:4 -->

- [OpenBao custody policy](../../05.operations/02.policies/04.security-and-secrets/0085-openbao.md)
- [OpenBao operations](../../05.operations/01.guides/04.security-and-secrets/0085-openbao.md)
- [Derived Compose image projection](../../../infra/tech-stack.versions.json)

###### Evolution
<!-- core-payload-level:4 -->

Cluster expansion needs a separate design with failure-domain evidence.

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
