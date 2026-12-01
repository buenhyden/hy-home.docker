---
title: "k3d Subnet Reservation Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-01"
layer: "specs"
artifact_id: "SPEC-0273-TSK-0005"
parent_ids:
- "SPEC-0273-PLAN-0001"
created: "2026-12-01"
---

# k3d Subnet Reservation Task

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the task payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Scope

##### Objective and Parent

Own AC-0017 and W17 in the [Spec](../spec.md) and [Plan](../plan.md): reserve `10.250.0.0/24` inside the per-flow range of ADR-0055 for the external hy-home.k8s k3d network `k3d-hyhome`, and guard Compose subnets against it.

##### Inputs and Authority

On 2026-12-01 the user asked for the reservation after `k3d-hyhome` was auto-assigned `172.23.0.0/16` and hy-home.k8s pinned `subnet: "10.250.0.0/24"` in `infrastructure/k3d/k3d-cluster.yaml` (its SPEC-0248). The user chose this package for the Task and a prose rule in GDE-0077 with the table row in AD-0026. Work ran on branch `docs/k3d-subnet-reservation` from `main` `47645a441`; brief `k3d-subnet-reservation` bound the changed files. ADR-0055 is unchanged: its trade-off already names a local-network collision, and AD-0026 holds the current allocation. No Docker network or service was read or changed. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Change |
| --- | --- |
| AD-0026 | Networks row `k3d-hyhome` (external, reserved), `10.250.0.0/24`: created by hy-home.k8s k3d, nodes dynamic .2–.6, MetalLB pool .240–.250, k8s Traefik LoadBalancer 10.250.0.240; no Compose network takes it and no service joins it (REQ-0023-FR-0003) |
| GDE-0077 | Flow and membership rule: `10.250.0.0/24` is not available for a new Compose `/24` and no Compose service joins `k3d-hyhome` |
| Guard | `test_no_compose_network_takes_the_k3d_reserved_subnet` in `NetworkSegmentationContractTests` checks every `ipam.config[].subnet` in the root Compose file and its include closure for overlap with `10.250.0.0/24`, and asserts a synthetic overlapping network is caught |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0273-TSK-0005 | draft | ready | #inputs-and-authority |
| SPEC-0273-TSK-0005 | ready | in-progress | #work-performed |
| SPEC-0273-TSK-0005 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- On 2026-12-01 the hy-home.k8s SPEC-0248 change was still uncommitted on its branch `claude/k3d-subnet-pin` with no PR; the reference names the Spec only, and hy-home.k8s records the PR on its side.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0017 | W17 | automated | Branch | Python 3 | `python3 -m unittest tests.validation.test_compose_baseline_gates.NetworkSegmentationContractTests.test_no_compose_network_takes_the_k3d_reserved_subnet` | 0 | PASS | 1 test OK over the root file and 31 included files; no overlap | true | - |
| E02 | AC-0017 | W17 | automated | Branch, n8n Compose text with `10.250.210.0/24` replaced by `10.250.0.128/25` in memory | Python 3 | `_k3d_reserved_overlaps` on the mutated networks | 0 | PASS | `['n8n_sandbox_net']` reported: an overlapping subnet is caught | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0017 in chat on 2026-12-01 on commits `35d85deb5` and `a1422293a`.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0017 | accept | accepted | E01,E02 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None.

#### Handoff

##### Promotion Receipt

AD-0026 Networks and GDE-0077 hold the reservation; the guard test enforces it.

##### Next Owner

None; AC-0017 is accepted and this Task is completed.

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
