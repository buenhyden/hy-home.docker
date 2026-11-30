---
title: 'Vault Retirement from the Readiness Rig'
version: 0.2.0
type: sdlc/spec
status: approved
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-11-30'
layer: specs
artifact_id: 'SPEC-0275'
parent_ids:
- 'REQ-0025'
- 'AD-0028'
- 'ADR-0028'
created: '2026-11-30'
---

# Vault Retirement from the Readiness Rig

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

Remove the last HashiCorp Vault components from this repository. Production secrets moved to OpenBao, and the former Vault data tree was disposed of on 2026-09-25 (POL-0021), but the isolated compose-core-readiness rig of [ADR-0028](../../02.architecture/02.decisions/0028-local-isolated-readiness-evidence.md) still started `vault` and `vault-agent` and offered a `vault-restart-recovery` scenario, kept on Vault by an earlier owner decision (SPEC-0182). On 2026-11-30 the owner reversed that decision: Vault is retired, not replaced. The rig keeps its `startup-readiness` and `negative-timeout` scenarios within [REQ-0025](../../01.requirements/0025-operational-readiness-closure.md) and [AD-0028](../../02.architecture/01.descriptions/0028-operational-readiness-closure.md).

##### Consumers

The readiness library and runner, the sample service delivery rehearsal that consumes the readiness handoff, their tests and the CI gates that run them, the security architecture description, and Renovate, whose digest PR #1342 touched the rig's Vault image.

#### Scope

##### In Scope

- The rig's override, environment example, library, runner and tests: `vault`, `vault-agent`, their volumes, secrets, configuration, port 18200, image identities and the `vault-restart-recovery` scenario and recovery exit class.
- The sample delivery rehearsal's expected readiness handoff and its fixture.
- The readiness Traefik digest refresh from Renovate PR #1342, which the same file carries; the amd64 configuration ID is unchanged.
- The stale AD-0003 sentence about a preserved Vault data path and the sample service's environment comment.
- The rig's render and start against the current root Compose (owner decision 2026-11-30, TSK-0002): it rendered the whole root `core` profile, replaced the root networks, volumes and secrets, lacked inputs root Compose now requires, and inherited a Keycloak memory reservation above its own cap.

##### Out of Scope

- Production OpenBao, which keeps its own recovery runbook (RUN-0085, RUN-0103).
- Terminal Task records and historical decisions that name Vault, which stay as history; non-HashiCorp uses of the word, such as the Obsidian vault of blog-data.

#### Behavior Contract

##### Inputs and Outputs

- Input: the rig's two remaining scenarios, `startup-readiness` and `negative-timeout`.
- Output: a readiness verdict with schema version 2 whose `recovery_status` is always `not_applicable`, over the services `keycloak`, `oauth2-proxy` and `traefik` and the endpoints `keycloak-ready`, `oauth2-proxy-ping` and `traefik-ping`.
- Invariant: no tracked active file starts, configures, pins or expects a HashiCorp Vault image or service.

##### Failure Behavior

- A request for `--scenario vault-restart-recovery` is a usage error (exit 2).
- A readiness verdict that still names Vault services or the recovery scenario fails the sample delivery rehearsal's handoff check.

#### Acceptance Criteria

##### Criteria

- **AC-0001**: The rig and the sample delivery rehearsal carry no Vault service, image, secret, configuration, port or scenario, and their tests pass with the reduced contract (C-01, C-02).
- **AC-0002**: The readiness Traefik image uses the digest Renovate proposed, with its amd64 configuration ID confirmed unchanged, and PR #1342 is closed as superseded (C-01, C-03).
- **AC-0004**: The rig renders exactly its three services on the current root Compose and an isolated `startup-readiness` run in a linked worktree reaches `ready` with cleanup passed, while `negative-timeout` still classifies an unreachable target as timed out (C-01, C-05).
- **AC-0003**: AD-0003 and the sample service comment no longer describe a Vault component, and the rig's render defect is recorded open with its causes (C-04).

##### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | The reduced rig contract holds | Readiness library and validation tests, sample delivery rehearsal tests, shellcheck | Static source and stubbed shells; not a runtime run | After each change | Automated |
| C-02 | No active Vault reference remains | Repository search for HashiCorp Vault terms outside terminal records and history | Text search | Before delivery | Automated |
| C-03 | The new Traefik digest keeps the reviewed amd64 image | Registry index and manifest inspection of the old and new digests | Registry metadata, not a pulled image run | Before the digest changes | Observation |
| C-05 | The rig runs on the current root Compose | `check-compose-core-readiness.sh --preflight` and `--scenario startup-readiness`/`negative-timeout` from a linked worktree | Isolated project on loopback ports; not HOME | After the repair | Observation |
| C-04 | Documents match the change | Document metadata, links and corpus lifecycle checks | Document structure | After the documents change | Automated |

Static checks run at commit and in hosted CI; the registry observation is recorded in the Task.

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
