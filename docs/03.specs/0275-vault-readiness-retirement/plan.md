---
title: 'Vault Retirement from the Readiness Rig Plan'
version: 0.2.0
type: sdlc/plan
status: approved
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-11-30'
layer: specs
artifact_id: 'SPEC-0275-PLAN-0001'
parent_ids:
- 'SPEC-0275'
created: '2026-11-30'
---

# Vault Retirement from the Readiness Rig Plan

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the plan payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Outcome

Delivers [SPEC-0275](spec.md): the compose-core-readiness rig and the sample delivery rehearsal carry no HashiCorp Vault component, the readiness Traefik digest follows Renovate PR #1342, and the remaining documents stop describing a Vault component.

##### Constraints

- Fact: no Vault container, image, volume or host data tree exists on HOME; the data tree was disposed of on 2026-09-25 (POL-0021).
- Fact: the rig's runtime model does not render against the current root Compose, so its scenarios cannot run before or after this change; only static and stubbed tests exercise it.
- Fact: Renovate's new Traefik index differs from the reviewed one only in its riscv64 entry; the amd64 manifest `sha256:2e288bd4…` and its configuration `sha256:01cfccde…` are unchanged.
- Authority: the owner decided on 2026-11-30 in chat to retire the Vault parts only and to keep the rig's render defect open for a separate decision.

#### Dependencies

##### Prerequisites

ADR-0028 and REQ-0025 for the rig's purpose; POL-0021 for the disposed data; SPEC-0182's earlier decision, which this package supersedes for the rig.

##### Shared Resources

`tests/lib/ops/_support.py` is shared by the library and validation tests; the sample delivery rehearsal consumes the readiness handoff shape, so both change in W1.

#### Work Breakdown

##### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Remove `vault`, `vault-agent`, their material, port 18200 and the `vault-restart-recovery` scenario from the rig, its runner and tests, and move the sample delivery rehearsal to the `startup-readiness` handoff | None | TSK-0001 | `examples/operations/compose-core-readiness/`, `scripts/lib/ops/compose-core-readiness.sh`, `scripts/operations/check-compose-core-readiness.sh`, `scripts/operations/rehearse-sample-service-delivery.sh`, `examples/operations/sample-service-delivery/readiness-verdict.json`, the readiness tests | AC-0001 | C-01, C-02 |
| W2 | Refresh the readiness Traefik digest to the one Renovate proposed and close PR #1342 as superseded | W1 | TSK-0001 | The rig override, library identity list and test support | AC-0002 | C-01, C-03 |
| W3 | Correct AD-0003, the security README and the sample service comment, and record the rig's render defect open | W1 | TSK-0001 | `docs/02.architecture/01.descriptions/0003-security-architecture.md`, `infra/03-security/README.md`, `examples/sample-web-service/.env.example`, this package, the Stage 03 index, the Registry | AC-0003 | C-04 |
| W4 | Render only the rig's services, merge the root networks, volumes and secrets, supply the required inputs with distinct group IDs, reset root reservations, and run the rig in a linked worktree | W1 | TSK-0002 | The rig override, environment example, library and tests | AC-0004 | C-01, C-05 |

##### Dependency Edges

W1, then W2 and W3; W4 after W1. Rollback is reverting the merge commit; no runtime state changes.

#### Verification Plan

##### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | The reduced rig contract holds | Readiness library and validation tests, sample delivery rehearsal tests, shellcheck | Static source and stubbed shells; not a runtime run | After each change | Automated |
| C-02 | No active Vault reference remains | Repository search for HashiCorp Vault terms outside terminal records and history | Text search | Before delivery | Automated |
| C-03 | The new Traefik digest keeps the reviewed amd64 image | Registry index and manifest inspection of the old and new digests | Registry metadata, not a pulled image run | Before the digest changes | Observation |
| C-05 | The rig runs on the current root Compose | `check-compose-core-readiness.sh --preflight` and `--scenario startup-readiness`/`negative-timeout` from a linked worktree | Isolated project on loopback ports; not HOME | After the repair | Observation |
| C-04 | Documents match the change | Document metadata, links and corpus lifecycle checks | Document structure | After the documents change | Automated |

##### Evidence Plan

Static checks run at commit and in hosted CI; the registry observation is recorded in the Task. A rig runtime run is out of scope until the render defect is decided.

#### Promotion Map

##### Durable Owners

- The rig's service and scenario contract: the library, runner and tests named in W1.
- Where secrets live: AD-0003 and ADR-0050.

##### Consumer Updates

The sample delivery rehearsal and its fixture follow in W1; TSK-0001's Promotion Receipt records the commit.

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
