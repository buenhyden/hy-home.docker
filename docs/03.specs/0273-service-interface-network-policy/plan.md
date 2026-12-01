---
title: 'Service Interface Network Policy Plan'
version: 0.6.0
type: sdlc/plan
status: approved
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-12-01'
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
| W6 | Gateway, TLS, retry, forwarded-header and peer review (NET-W02-T01 to T03) | W5 | TSK-0002 | Ledger handoff status, RES-0002-m0005 | AC-0006 | C-04 |
| W7 | LAN DNS configuration and RUN-0111 (NET-W02-T02) | W6 | TSK-0002 | `infra/01-gateway/lan-access/`, RUN-0111, POL-0111 | AC-0007 | C-03, C-05 |
| W8 | LAN direct-port guard and egress analysis (NET-W02-T04) | W6 | TSK-0002 | `infra/01-gateway/lan-access/lan-port-guard.sh`, `infra/01-gateway/lan-access/`, test, manifest, workflow contract | AC-0008 | C-05 |
| W9 | Owner-run host application and server B checks | W7, W8 | TSK-0002 | Server A host files (owner) | AC-0009 | C-06 |
| W10 | Client inventory and ledger `clients` (NET-W03-T01, T02) | W6 | TSK-0003 | Ledger, checker and test | AC-0010 | C-01, C-07 |
| W11 | Hermes on A function and refusal checks (NET-W03-T03 to T05) | W10 | TSK-0003 | None on the host | AC-0011 | C-07 |
| W12 | Server B client steps and their run (NET-W03-T03, T04) | W10, W9 | TSK-0003 | RUN-0111 steps 9 to 12 (owner runs on server B) | AC-0012 | C-06 |
| W13 | Acceptance baseline and completeness (NET-W04-T01) | W12 | TSK-0004 | None | AC-0013 | C-01, C-08 |
| W14 | Normal paths from server B and clients (NET-W04-T02) | W13 | TSK-0004 | `b-acceptance.ps1`, RUN-0111 step 13 | AC-0014 | C-08 |
| W15 | Refusals (NET-W04-T03) | W13 | TSK-0004 | `b-acceptance.ps1` | AC-0015 | C-08 |
| W16 | Failure, regression and recovery (NET-W04-T04, T05) | W13 | TSK-0004 | None (owner-approved live tests) | AC-0016 | C-08 |
| W17 | Reserve `10.250.0.0/24` for hy-home.k8s `k3d-hyhome` and guard it | None | TSK-0005 | AD-0026, GDE-0077, `tests/validation/test_compose_baseline_gates.py` | AC-0017 | C-03, C-09 |

##### Dependency Edges

W1 first; W2 and W3 in either order; W4 after W3; W5 after W4; W6 after W5; W7 and W8 in either order; W9 run by the owner; W10 after W6; W11 after W10; W12 after W9 and W10; W13 after W12; W14, W15 and W16 after W13; W17 independent. Rollback is reverting the delivery commit; no runtime changes.

#### Verification Plan

##### Selected Checks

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
