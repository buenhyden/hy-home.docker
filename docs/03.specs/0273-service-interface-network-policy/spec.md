---
title: 'Service Interface Network Policy'
version: 0.6.0
type: sdlc/spec
status: approved
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-12-01'
layer: specs
artifact_id: 'SPEC-0273'
parent_ids:
- 'AD-0026'
created: '2026-11-29'
---

# Service Interface Network Policy

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the spec payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Goal

Give every root Compose service, Traefik router, host publication and file-provider router one classified interface row with its consumers, authentication, server B use, direct-access exception and handoff, as prompt NET-W01 of the v10 task package asks. It makes the network membership rules of [AD-0026](../../02.architecture/01.descriptions/0026-standardize-infra-net.md) concrete per interface, keeps [ADR-0061](../../02.architecture/02.decisions/0061-dedicated-ingress-for-sso-only-backends.md), and lets NET-W02, NET-W03 and NET-W04 take single, owned items.

##### Consumers

The repository owner; the NET-W02 (server, Traefik, DNS, firewall), NET-W03 (host clients) and NET-W04 (integrated acceptance) work; [POL-0111](../../05.operations/02.policies/02.gateway-and-networking/0111-service-interface-network.md); `scripts/validation/check-interface-policy.py`.

#### Scope

##### In Scope

- The interface policy ledger `infra/09-platform-ops/service-integration/interface-policy.json`, its checker and test, and POL-0111.
- The minimum connection graph and the NET-W02, NET-W03 and NET-W04 handoffs in the ledger.
- The SPEC-0271 and ADR-0064 wording that still says `ollama-exporter` is removed, aligned with the owner's decision to keep it.
- External network sources in RES-0002-m0005.
- NET-W04: the integrated acceptance from server B, failure and recovery tests on servers A and B, and the server B acceptance script.
- NET-W03: the Docker-external client contracts in the ledger `clients`, their evidence, and the server B client steps in RUN-0111.
- NET-W02: the gateway, TLS, retry, forwarded-header and peer findings; the LAN DNS instance and the LAN direct-port guard as tracked host configuration, a script and RUN-0111; the egress-network analysis.
- The reservation of `10.250.0.0/24` for the external hy-home.k8s k3d network `k3d-hyhome` in AD-0026 and GDE-0077, and its Compose subnet guard (TSK-0005).

##### Out of Scope

- Running root steps on server A: the owner runs RUN-0111.
- Client settings on servers A and B; NET-W03 owns them.
- Switching a data network to `internal: true`; the owner decides from the NET-W02 analysis.
- Reading `.env`, secret files or interpolated Compose output.
- LAB runtimes, which stay `excluded-docs-only`.

#### Behavior Contract

##### Inputs and Outputs

- Input: the root include closure and `infra/01-gateway/traefik/dynamic/*.yml` as tracked source; a value-free runtime observation of running containers, published ports and host listeners on 2026-11-29.
- Output: a ledger row per derived interface and a checker that exits 0 only when rows and source match.
- Invariant: no row widens an A-only or B-only route; no host publication lacks an exception.

##### Failure Behavior

- A new service, router, port or file router without a row, a stale row, a duplicate ID, an unknown class or handoff, a router without auth or server B use, or a host publication without a complete exception: the checker exits 1 and names each violation.
- A fact that needs a live read (DNS, firewall, peer address, B use): the row stays `NOT_RUN` or `HANDOFF` with its owner.

#### Acceptance Criteria

##### Criteria

- **AC-0001**: Every root service, router, host publication and file router has exactly one classified ledger row and the checker reports no violation (C-01).
- **AC-0002**: Every router row states its authentication and the function server B may use, and the A-only and B-only routes keep their source, method and path limits (C-01, C-02).
- **AC-0003**: Every host publication has a direct-access exception, and the LAN-bound ones are handed to NET-W02 and NET-W04 (C-01).
- **AC-0004**: The ledger holds the minimum connection graph and single-owner NET-W02, NET-W03 and NET-W04 handoffs (C-01).
- **AC-0005**: SPEC-0271 and ADR-0064 state that `ollama-exporter` stays and reads server B (C-03).
- **AC-0006**: Gateway TLS, forwarded-header trust, retry behaviour and the peer address on each source-allowlisted route are checked against source and official documentation, with a recorded decision (C-04).
- **AC-0007**: A LAN DNS configuration answers only `hy.home.arpa` with server A's address, no AAAA and no other name, and its install and rollback are documented (C-05).
- **AC-0008**: A guard script and unit restrict the LAN direct ports to traffic that does not enter on the LAN interface, with plan, apply, verify and rollback, and a test that ties its ports to the ledger (C-05).
- **AC-0009**: The root steps on server A and the deny from server B are recorded after the owner runs RUN-0111 (C-06).
- **AC-0010**: Each Docker-external consumer found (Hermes and the OpenClaw node on A; OpenClaw, blog-data and MCP clients on B) has a ledger `clients` entry naming its runtime, trust, interfaces, status and evidence, and the checker validates the references (C-01, C-07).
- **AC-0011**: Hermes on A completes its search, telemetry, crawl, attestation-read and dashboard functions over the recorded endpoints with TLS verified, and the A-side refusals hold (C-07).
- **AC-0012**: Server B's NRPT, CA and per-runtime trust steps are documented with rollback, and their result on server B is recorded once run (C-06).
- **AC-0013**: The acceptance baseline (commits, images, runtime, ledger join) is fixed and every interface has a classification, owner and expected result (C-01, C-08).
- **AC-0014**: From server B, every routed FQDN gives its expected answer with LAN DNS and verified TLS, and the external clients complete their functions (C-08).
- **AC-0015**: From server B, wrong credentials, A-only paths, a forged forwarded header, AAAA, recursion and direct ports are refused (C-08).
- **AC-0016**: Authentication, gateway, DNS and client restarts or outages fail closed and recover with the same policy (C-08).
- **AC-0017**: AD-0026 and GDE-0077 record `10.250.0.0/24` as reserved for hy-home.k8s `k3d-hyhome`, no Compose network in the root include closure overlaps it, and a guard test fails on an overlapping subnet (C-03, C-09).

##### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | Ledger and tracked source match and every rule holds | `check-interface-policy.py`, `test_interface_policy` | Static source; not listener, firewall or B use | After each ledger or source change | Automated |
| C-02 | Router auth and server B use match the middlewares in source | Review of labels and dynamic files against the rows | Reviewer reading; not a live login | Before delivery | Observation |
| C-03 | Documents meet their profiles and links | Metadata, link and lifecycle checks | Static structure | After document changes | Automated |
| C-04 | Gateway behaviour matches the decision | Certificate, label and access-log reads on server A; official Traefik docs | Server A view; not server B | Before delivery | Observation |
| C-05 | The DNS configuration and the guard behave as designed | `test_lan_access`, `dnsmasq --test`, a loopback DNS probe, `lan-port-guard.sh plan` | Not applied on the host | After each change | Automated |
| C-06 | The host change works on server A and server B | RUN-0111 step results | Owner-run | After the owner applies RUN-0111 | Observation |
| C-08 | Integrated acceptance from server B and failure and recovery on server A | `b-acceptance.ps1` on server B; owner-approved stop, recreate and restart on server A; Traefik log and Prometheus | One B host and one A host; no third LAN host | Before NET-W04 acceptance | Observation |
| C-07 | Clients reach their interfaces with verified TLS and the refusals hold | Calls from server A as the client account; Traefik log and Alloy receiver metrics | Server A view; server B only through server-side records | Before delivery | Observation |
| C-09 | No Compose network takes the k3d-reserved subnet | `test_no_compose_network_takes_the_k3d_reserved_subnet` | Static root include closure; not live Docker networks | After a Compose network change | Automated |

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
