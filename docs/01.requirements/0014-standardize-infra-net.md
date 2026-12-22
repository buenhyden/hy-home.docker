---
title: "Compose Network Segmentation Requirements"
version: "2.0.2"
type: "sdlc/requirement"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "requirements"
artifact_id: "REQ-0014"
created: "2026-04-01"
---

# Compose Network Segmentation Requirements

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

All services once shared one `infra_net` mesh and could reach each other, and
some had no declared network or an ambiguous subnet. That made inter-service
communication hard to reason about and to troubleshoot. This package requires
that the HOME composition split network membership by traffic flow and give
each repository-owned network a predictable address block.

##### Stakeholders

- **Infrastructure engineer**: needs each service limited to the peers it uses,
  to keep the structure clear and resolve communication issues.
- **DevOps engineer**: needs a standard network and a predictable address block
  when adding a service.
- **Operator**: needs removed external integrations (k3d) kept off every
  service.

The owner, @buenhyden, writes, reviews and accepts this package.

#### Scope

##### In Scope

- Every service in the root composition and its included service
  files; the subnets of repository-owned networks.

##### Constraints and Exclusions

- **Out of scope**: networks the repository does not own (for example
  `project_net`); each LAB's own isolated network, which follows the LAB
  isolation requirement in REQ-0012; service logic inside containers.

**Assumptions.**

- The root composition merges every included service file into one model.

**Risks.**

- A manually assigned address can collide when a subnet changes.

#### Requirements

| Requirement ID | Statement | Rationale | Acceptance | Priority |
| --- | --- | --- | --- | --- |
| REQ-0014-FR-0001 | Every active service connects only to networks with peers it actually uses, and uses the composition's default network when it has no peer. | All services once shared one `infra_net` mesh, which made inter-service communication hard to reason about and troubleshoot; the infrastructure engineer needs each service limited to the peers it uses. | In the rendered root composition, each service's networks match its declared traffic flow. | must |
| REQ-0014-FR-0002 | Each repository-owned network declares a `10.250.x.0/24` subnet in the root composition. Exception: a small, leaf-owned internal network that only isolates one service's egress may declare a narrower subnet in its own service file and must be named here. The exceptions are `crawl4ai_egress_net` (`10.250.200.0/29`) and `firecrawl_egress_net` (`10.250.201.0/29`). | Some services had an ambiguous subnet, and the DevOps engineer needs a standard network and a predictable address block when adding a service. | Each repository-owned network's address setting is its declared `10.250.x.0/24` block, or, for a named exception, the subnet its service file declares. | must |
| REQ-0014-FR-0003 | No service connects to the `k3d-hyhome` network (k3d integration removed by owner decision on 2026-09-23). | The operator needs removed external integrations kept off every service; k3d integration was removed by owner decision on 2026-09-23. | No service in the rendered root composition lists `k3d-hyhome`. | must |
| REQ-0014-FR-0004 | A secondary listener without its own authentication (metrics, management, profiling or broker) accepts connections only from its declared consumers, on an internal network that only those consumers share. Exception: a listener that is not yet bound to a consumer-only address stays as it is and is recorded here with its owner, until it is bound. The recorded exceptions, owned by @buenhyden, are the Registry debug listener `:5001`, reachable by every `obs_net` peer, and the SeaweedFS master, volume and filer metrics on `9324` to `9326`, reachable by `seaweed_internal` peers. | The infrastructure engineer needs each service limited to the peers it actually uses, so inter-service communication is clear and troubleshootable. | Each such listener binds to a fixed address on an internal network whose members are only the listener's service and its declared consumers, and a peer outside that network is refused; the recorded exceptions are excluded. | must |

##### Functional Requirements

- **REQ-0014-FR-0001**: Every active service connects only to networks with
  peers it actually uses, and uses the composition's default network when it
  has no peer.
- **REQ-0014-FR-0002**: Each repository-owned network declares a
  `10.250.x.0/24` subnet in the root composition. Exception: a small,
  leaf-owned internal network that only isolates one service's egress may
  declare a narrower subnet in its own service file and must be named here.
  The exceptions are `crawl4ai_egress_net` (`10.250.200.0/29`) and
  `firecrawl_egress_net` (`10.250.201.0/29`).
- **REQ-0014-FR-0003**: No service connects to the `k3d-hyhome` network (k3d
  integration removed by owner decision on 2026-09-23).
- **REQ-0014-FR-0004**: A secondary listener without its own authentication
  (metrics, management, profiling or broker) accepts connections only from its
  declared consumers, on an internal network that only those consumers share.
  Exception: a listener that is not yet bound to a consumer-only address stays
  as it is and is recorded here with its owner, until it is bound. The
  recorded exceptions, owned by @buenhyden, are the Registry debug listener
  `:5001`, reachable by every `obs_net` peer, and the SeaweedFS master, volume
  and filer metrics on `9324` to `9326`, reachable by `seaweed_internal` peers.

##### Quality Requirements

This package declares no quality requirement and records no reason why none applies.

#### Traceability

##### Sources

This package records the owner's requirements for standardized infrastructure networks; no upstream document governs it.

##### Verification Links

###### Acceptance Conditions
<!-- core-payload-level:4 -->

- **REQ-0014-FR-0001**: In the rendered root composition, each service's
  networks match its declared traffic flow.
- **REQ-0014-FR-0002**: Each repository-owned network's address setting is its
  declared `10.250.x.0/24` block, or, for a named exception, the subnet its
  service file declares.
- **REQ-0014-FR-0003**: No service in the rendered root composition lists
  `k3d-hyhome`.
- **REQ-0014-FR-0004**: In the rendered root composition, each such listener
  binds to a fixed address on an internal network whose members are only the
  listener's service and its declared consumers, and a peer outside that
  network is refused. The recorded exceptions are excluded.

###### Verification Method
<!-- core-payload-level:4 -->

Use the rendered root composition to check declared membership, addresses and
bindings. For REQ-0014-FR-0004, record refusal of a connection from outside
the named network in a separately authorized isolated check for the applicable
listener. The recorded exceptions remain excluded. Static evidence leaves
that runtime claim open. The egress isolation exception of REQ-0014-FR-0002 is
recorded in PROD-AD-0022. Record each observation in the applicable Task.
@buenhyden judges the conditions and accepts the requirement when they are met.

###### Downstream Links
<!-- core-payload-level:4 -->

- **Current owner**: [Service Interface Network Policy](../05.operations/02.policies/02.gateway-and-networking/0111-service-interface-network.md)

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
