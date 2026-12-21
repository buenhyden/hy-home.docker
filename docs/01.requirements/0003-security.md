---
title: "Security Tier (03-security) Requirements"
version: "2.2.0"
type: "sdlc/requirement"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-21"
layer: "requirements"
artifact_id: "REQ-0003"
created: "2026-03-26"
---

# Security Tier (03-security) Requirements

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

The `03-security` tier stores eligible consumer secrets centrally and delivers
them to services as rendered files. When secrets are scattered across files,
environment variables and manual steps, exposure risk and audit gaps grow.
Secrets must not appear in source or in plaintext environment values, every
access must be auditable, and recovery must not depend on the service being
recovered: bootstrap, recovery and independent backup credentials keep their
separate custody.

##### Stakeholders

- **Security administrator**: sets fine-grained access policies, holds unseal
  custody and reviews audit logs.
- **Infrastructure engineer**: keeps the server available and grants each
  service only the secret paths it needs.
- **Service developer**: receives secrets as rendered files at startup instead
  of environment variables, with no secret-handling code in the service.

The owner, @buenhyden, writes, reviews and accepts this package.

#### Scope

##### In Scope

- The secrets server and its storage, the delivery agent that
  renders secrets into files for consumers, access policies, unseal and recovery
  custody, and audit logging.

##### Constraints and Exclusions

- **Out of scope**: managing the external identity provider (Auth tier) and
  issuing browser-facing certificates (Gateway tier).

**Assumptions.**

- Machine consumers authenticate with a role-scoped machine identity; operators
  authenticate through the central identity provider.
- Per-service secret paths and their access policies are declared in source and
  reviewed before change.

**Risks.**

- The server runs as a single node: if it is down or sealed, secret delivery to
  new or restarting consumers stops.
- A lost or wrongly held unseal share or recovery credential can make the
  stored secrets unrecoverable.

#### Requirements

| Requirement ID | Statement | Rationale | Acceptance | Priority |
| --- | --- | --- | --- | --- |
| REQ-0003-FR-0001 | Secrets must be kept in durable integrated storage. The current deployment is a single node; expanding to a replicated quorum is a separate, planned transition. | Scattered secrets raise exposure risk and audit gaps, so eligible consumer secrets are stored centrally. | The declared deployment renders with zero failures and zero storage or port overlaps across its selected profiles, using synthetic inputs; a static render never proves live health. | must |
| REQ-0003-FR-0002 | Operator user-interface and API access must pass through the gateway over TLS, and service-to-server paths must use validated TLS. No new public endpoint is granted. | This package records no rationale for this requirement. | Consumers start with secrets delivered as files and need no secret in their own configuration; operator access reaches the server only through the gateway over TLS. | must |
| REQ-0003-FR-0003 | Unsealing must be a manual, threshold-based operator procedure whose shares and recovery credentials stay in their approved separate custody. | Recovery must not depend on the service being recovered, and a lost or wrongly held unseal share or recovery credential can make stored secrets unrecoverable. | Bounded positive and negative checks without real credentials admit zero unauthorized token, issuer, custody or restore actions; no new rekey or credential issuance is inferred. | must |
| REQ-0003-FR-0004 | Every request to the secrets server must be written to an audit log that does not contain secret values in plaintext. | Every access must be auditable, and the security administrator reviews audit logs. | Audit logging is enabled on the deployed server and required rotation and failure detections succeed; a rotation not yet observed stays pending in the service Task. | must |
| REQ-0003-NFR-0005 | the impact of a single-node failure must be detectable, and the stored secrets must be restorable from a snapshot into empty storage; measure: successful isolated restoration and elapsed recovery time in seconds, on the exact image and snapshot identity, against a recovery-time target the operator sets before the authorized run. A synthetic pass does not accept recovery of the home deployment. | The server runs as a single node, so a failure or seal stops secret delivery, and recovery must not depend on the service being recovered. | A single-node failure is detected, and a snapshot restores into empty storage in an isolated run on the exact image and snapshot identity within the operator's recovery-time target; a synthetic pass does not accept the home deployment's recovery. | must |
| REQ-0003-NFR-0006 | stored secrets must be encrypted at rest with an authenticated cipher of at least 256-bit key strength; measure: the server's documented storage encryption for the deployed version, checked at each version change. | This package records no rationale for this requirement beyond the declaration itself. | The deployed server version's documented storage encryption is an authenticated cipher with at least 256-bit key strength, and the check is repeated at each version change. | must |
| REQ-0003-NFR-0007 | secret lookup latency must suit each consumer's workload; measure: latency distribution in milliseconds under a named load, sample count and tool, against a threshold the consumer owner sets before measurement. No global threshold or caching guarantee is made; no baseline is recorded. | This package records no rationale for this requirement beyond the declaration itself. | Each consumer's lookup latency distribution, in milliseconds under a named load, sample count and tool, meets the threshold its owner set before measurement; a consumer with no threshold stays unjudged. | must |

| Requirement ID | Attribute | Measure | Unit | Environment | Criterion |
| --- | --- | --- | --- | --- | --- |
| REQ-0003-NFR-0005 | Recoverability | Successful isolated restoration and elapsed recovery time, on the exact image and snapshot identity. | seconds | An isolated, operator-authorized run on the exact image and snapshot identity; a synthetic pass does not accept recovery of the home deployment. | Restoration succeeds within the recovery-time target the operator sets before the authorized run. |
| REQ-0003-NFR-0006 | Confidentiality | The server's documented storage encryption for the deployed version, checked at each version change. | The package records no unit for this measure. | The deployed server version. | An authenticated cipher of at least 256-bit key strength. |
| REQ-0003-NFR-0007 | Performance | Latency distribution under a named load, sample count and tool. | milliseconds | Each consumer's workload under a named load; no baseline is recorded. | Meets the threshold the consumer owner sets before measurement; no global threshold is made. |

##### Functional Requirements

- **REQ-0003-FR-0001**: Secrets must be kept in durable integrated storage. The
  current deployment is a single node; expanding to a replicated quorum is a
  separate, planned transition.
- **REQ-0003-FR-0002**: Operator user-interface and API access must pass through
  the gateway over TLS, and service-to-server paths must use validated TLS. No
  new public endpoint is granted.
- **REQ-0003-FR-0003**: Unsealing must be a manual, threshold-based operator
  procedure whose shares and recovery credentials stay in their approved
  separate custody.
- **REQ-0003-FR-0004**: Every request to the secrets server must be written to
  an audit log that does not contain secret values in plaintext.

##### Quality Requirements

- **REQ-0003-NFR-0005 — Recoverability**: the impact of a single-node failure
  must be detectable, and the stored secrets must be restorable from a snapshot
  into empty storage; measure: successful isolated restoration and elapsed
  recovery time in seconds, on the exact image and snapshot identity, against a
  recovery-time target the operator sets before the authorized run. A synthetic
  pass does not accept recovery of the home deployment.
- **REQ-0003-NFR-0006 — Confidentiality**: stored secrets must be encrypted at
  rest with an authenticated cipher of at least 256-bit key strength; measure:
  the server's documented storage encryption for the deployed version, checked
  at each version change.
- **REQ-0003-NFR-0007 — Performance**: secret lookup latency must suit each
  consumer's workload; measure: latency distribution in milliseconds under a
  named load, sample count and tool, against a threshold the consumer owner
  sets before measurement. No global threshold or caching guarantee is made;
  no baseline is recorded.

#### Traceability

##### Sources

- Quality references: [ISO/IEC 25010](https://www.iso.org/standard/78176.html),
  [ISO/IEC 25023](https://www.iso.org/standard/35747.html),
  [ISO/IEC 25030](https://www.iso.org/standard/72116.html).

##### Verification Links

###### Acceptance Conditions
<!-- core-payload-level:4 -->

These are local acceptance measures that apply ISO/IEC 25010, 25023 and 25030
concepts; they are not a certification claim.

- **REQ-0003-FR-0001**: The declared deployment renders with zero failures and
  zero storage or port overlaps across its selected profiles, using synthetic
  inputs. A static render never proves live health.
- **REQ-0003-FR-0002**: Consumers start with secrets delivered as files and
  need no secret in their own configuration; operator access reaches the server
  only through the gateway over TLS.
- **REQ-0003-FR-0003**: Bounded positive and negative checks without real
  credentials admit zero unauthorized token, issuer, custody or restore
  actions; no new rekey or credential issuance is inferred.
- **REQ-0003-FR-0004**: Audit logging is enabled on the deployed server and
  required rotation and failure detections succeed; a rotation not yet observed
  stays pending in the service Task.
- **REQ-0003-NFR-0005**: A single-node failure is detected, and a snapshot
  restores into empty storage in an isolated run on the exact image and
  snapshot identity, within the recovery-time target the operator set before
  the authorized run. A synthetic pass does not accept recovery of the home
  deployment.
- **REQ-0003-NFR-0006**: The deployed server version's documented storage
  encryption is an authenticated cipher with at least 256-bit key strength, and
  the check is repeated at each version change.
- **REQ-0003-NFR-0007**: Each consumer's lookup latency distribution, in
  milliseconds under a named load, sample count and tool, meets the threshold
  its owner set before measurement. A consumer with no threshold set stays
  unjudged.

###### Verification Method
<!-- core-payload-level:4 -->

Use synthetic inputs for rendered-output and positive and negative control
checks. Deployed audit rotation, the exact approved snapshot rehearsal and
consumer latency need their respective operator-authorized observations.
Keep credentials out of all evidence records and leave an unobserved
condition open. Record each result in the applicable Task. The operator or
consumer owner sets any unspecified threshold before measurement.
@buenhyden judges the conditions and accepts the requirement when they are met.

Open obligation, carried forward on 2026-12-16 and reduced on 2026-12-21: the secret store's recovery contract is not yet closed. Host cold boot with a fresh agent process, and the first backup after it, remain open, with the natural audit rotation and capacity observation. Closed since: independent custody with a restore from off-host values only (2026-12-17 and 2026-12-21), an accepted real snapshot restore with a manual unseal (195 seconds, 2026-12-21), and the native TLS endpoint and CA contract for the store, its agent, metrics, operational clients and the gateway backend (the agent's metrics-only listener stays plain HTTP as a bounded exception), verified with fresh inputs (wrong CA and SAN, expiry and denial, sealing, restricted snapshot-token issuance and renewal, HMAC audit and audit failure); [the OpenBao policy](../05.operations/02.policies/04.security-and-secrets/0085-openbao.md) holds that contract. Expansion of consumers onto the store stays blocked until the rest passes. The owner, @buenhyden, judges it from the observations the [OpenBao maintenance window runbook](../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#unverified-conditions) records.

###### Downstream Links
<!-- core-payload-level:4 -->

- Service integration and security
- [OpenBao policy](../05.operations/02.policies/04.security-and-secrets/0085-openbao.md)
- [OpenBao runbook](../05.operations/03.runbooks/04.security-and-secrets/0085-openbao.md)
- Retired domain Spec (security): replaced by the security guides,
  policies and runbooks under `docs/05.operations/`.
- Retired requirement (security optimization hardening): retired before the
  P17 cutover because every clause named an implementation artifact; its
  implementation contract lives in the security operations policies and its
  documentation traceability clause moved to REQ-0017-FR-0011.
- Retired Spec (OpenBao native TLS): implemented PROD-ADR-0024 and was accepted
  on 2026-12-21; its contract lives in the OpenBao policy and the maintenance
  window runbook.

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
