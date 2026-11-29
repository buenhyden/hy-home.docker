---
title: 'Service Interface Network Policy Plan'
version: 0.1.0
type: sdlc/plan
status: draft
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-11-29'
layer: specs
artifact_id: 'SPEC-0273-PLAN-0001'
parent_ids:
- 'SPEC-0273'
created: '2026-11-29'
---

# Service Interface Network Policy Plan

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

Delivers [SPEC-0273](spec.md): the interface policy ledger, its checker, POL-0111, the handoffs and the SPEC-0271 wording fix.

##### Constraints

- Fact: on 2026-11-29 the root closure declares 84 services; 56 run in project `hy-home-infra` and the other 28 are jobs or optional profiles; no running container is undeclared.
- Fact: the LAN-bound host ports are Traefik 80 and 443, Alloy 4317 and 4318, Loki 3100, Tempo 3200 and mng-valkey 26379; `hy-home.k8s` consumes the last five by host address (its ADR-0046), and `192.168.0.14` on `enp4s0` is its k8s router (its ADR-0043).
- Assumption: the values of `ADMIN_UI_ALLOWED_CIDRS`, `BLOG_EXPORT_RECEIVER_IP` and `OPENCLAW_OTLP_SOURCE_IP` are as their routes document; they were not read.
- Authority: the user's 2026-11-29 request to run NET-W01 through merge.

#### Dependencies

##### Prerequisites

`scripts/lib/supply_chain/latest_version_gate.expected_from_root` and the bounded Compose reader that `port_inventory` already uses.

##### Shared Resources

`.github/workflow-contract.yml`, `scripts/manifest.yaml` and `docs/99.templates/registry.json`; no other change touches them in this delivery.

#### Work Breakdown

##### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Baseline, source and runtime inventory (NET-W01-T01) | None | TSK-0001 | This package | AC-0001, AC-0003 | C-01 |
| W2 | External sources against installed versions; SPEC-0271 and ADR-0064 exporter wording (NET-W01-T02) | W1 | TSK-0001 | RES-0002-m0005, SPEC-0271 Spec and Plan, ADR-0064 | AC-0005 | C-03 |
| W3 | Interface ledger, checker and test (NET-W01-T03) | W1 | TSK-0001 | `infra/09-platform-ops/service-integration/`, `scripts/validation/check-interface-policy.py`, `tests/validation/test_interface_policy.py`, manifest, workflow contract | AC-0001, AC-0003 | C-01 |
| W4 | Server B use and route limits per router (NET-W01-T04) | W3 | TSK-0001 | Ledger router rows | AC-0002 | C-01, C-02 |
| W5 | Minimum flows, handoffs and POL-0111 (NET-W01-T05) | W4 | TSK-0001 | Ledger flows and handoffs, POL-0111, operations README | AC-0004 | C-01, C-03 |

##### Dependency Edges

W1 first; W2 and W3 in either order; W4 after W3; W5 last. Rollback is reverting the delivery commit; no runtime changes.

#### Verification Plan

##### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | Ledger and tracked source match and every rule holds | `check-interface-policy.py`, `test_interface_policy` | Static source; not listener, firewall or B use | After each ledger or source change | Automated |
| C-02 | Router auth and server B use match the middlewares in source | Review of labels and dynamic files against the rows | Reviewer reading; not a live login | Before delivery | Observation |
| C-03 | Documents meet their profiles and links | Metadata, link and lifecycle checks | Static structure | After document changes | Automated |

##### Evidence Plan

C-01 and C-03 run locally and in hosted CI; C-02 and the runtime inventory are recorded once in the Task.

#### Promotion Map

##### Durable Owners

POL-0111 owns the rules and vocabulary; the ledger owns the per-interface decisions; the checker enforces them.

##### Consumer Updates

The service-integration README, the gateway policy index and the Stage 03 index list the new owners.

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
