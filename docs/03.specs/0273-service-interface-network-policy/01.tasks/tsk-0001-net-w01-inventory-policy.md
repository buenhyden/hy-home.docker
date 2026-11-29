---
title: "NET-W01 Inventory and Interface Policy Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-29"
layer: "specs"
artifact_id: "SPEC-0273-TSK-0001"
parent_ids:
- "SPEC-0273-PLAN-0001"
created: "2026-11-29"
---

# NET-W01 Inventory and Interface Policy Task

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

Own AC-0001 to AC-0005 and W1 to W5 in the [Spec](../spec.md) and [Plan](../plan.md): prompt NET-W01 of the v10 task package (`_workspace/workspace_task_prompts_20261129_v10/`), work units NET-W01-T01 to NET-W01-T05.

##### Inputs and Authority

On 2026-11-29 the user asked to run `prompts/active/NET-W01_inventory_policy.md` in this workspace, limited to its scope, through commit, push, PR and merge, without rerunning completed prompts. Work ran in the primary checkout on branch `feat/net-w01-interface-policy` from `main` `e369b945f` (remote default `main`); brief `net-w01-interface-policy` bound the changed files. No `.env`, secret file or interpolated Compose output was read; one `docker compose config` run without `--no-interpolate` returned an empty default-profile model in memory and printed nothing. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Change |
| --- | --- |
| Baseline (T01) | Root closure: 84 services, 51 networks; all services are profile-gated. Runtime project `hy-home-infra`: 56 containers, 28 declared services not running (jobs, provisioners, optional profiles), none running undeclared. Engine 29.9.2, Compose 5.6.1, firewall backend iptables, Traefik 3.8.0. Non-root definitions (LAB, templates, examples) are `scopes` rules |
| Sources (T02) | 13 network sources added to RES-0002-m0005 with the installed versions; existing Compose network and port-publishing rows reused |
| SPEC-0271 (T02) | Spec, Plan and ADR-0064 now say `ollama-exporter` stays and reads server B, matching the owner decision in its completed TSK-0001; the native Ollama route split and the `ollama-api` retirement are unchanged |
| Ledger (T03) | `interface-policy.json`: 149 rows (84 internal, 37 label routers, 7 file routers, 21 host publications); classes internal-only 84, lan-traefik-http 40, restricted-direct 19, inactive-optional 6 |
| Checker (T03) | `check-interface-policy.py` joins tracked source and the ledger; `test_interface_policy` covers the refusals; registered in the manifest and the workflow contract |
| Server B use (T04) | Each router row names its auth and B function. Blog-export read and ACK and the OpenClaw OTLP route stay B-only; attestation and the Hermes webhook stay A-only; qdrant-api stays vault-notes only. ADR-0061 holds: every SSO-only backend is on its own ingress network; qdrant stays on `edge_net` because it has its own API key |
| Flows and handoffs (T05) | FL-01 to FL-12 and NET-W02-H01 to H05, NET-W03-H01 and H02, NET-W04-H01 and H02; POL-0111 owns the rules |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0273-TSK-0001 | draft | ready | #inputs-and-authority |
| SPEC-0273-TSK-0001 | ready | in-progress | #work-performed |
| SPEC-0273-TSK-0001 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The LAN-bound Loki, Tempo, Alloy OTLP and mng-valkey ports have a real consumer, `hy-home.k8s` by host address (its ADR-0046), so they stay `restricted-direct`; restricting their sources is NET-W02-H02.
- `192.168.0.14` is A's second `enp4s0` address and the k8s router (`hy-home.k8s` ADR-0043), which explains the server B Ollama firewall entry (CNET-15).
- `gateway-standard-chain` retries every route, including non-idempotent writes; NET-W02-H03 reviews it.
- 25 services sit on an internal network and a non-internal data network; NET-W02-H04 decides which data networks become internal.
- `*:6443`, `*:10250` and UDP `8472` on A belong to `hy-home.k8s`, recorded in `outside_owner`.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001 | W1 | observation | HOME, 2026-11-29 | docker | `docker compose --profile '*' config --no-interpolate` in memory; `docker inspect` of running containers (name, compose labels, ports, networks) | 0 | PASS | 84 declared, 56 running, 0 undeclared; published ports match the declarations | true | - |
| E02 | AC-0003 | W1 | observation | Server A, 2026-11-29 | ss, ip | `ss -Hltnu`; `ip -4 -o addr` | 0 | PASS | Non-loopback listeners are Traefik, Alloy, Loki, Tempo, mng-valkey on 192.168.0.13, node-exporter on 10.250.5.1, Hermes on 10.250.1.128:9119, k8s and SSH; 192.168.0.14 is on enp4s0 | true | - |
| E03 | AC-0003 | W1 | observation | hy-home.k8s `main` cbde9cd1 | git grep | `git grep` for the host ports and addresses | 0 | PASS | ADR-0046 external services by host address; ADR-0043 router 192.168.0.14 | true | - |
| E04 | AC-0001,AC-0003 | W3 | automated | Branch | Python 3 | `python3 -m unittest tests.validation.test_interface_policy` | 0 | PASS | 7 tests | true | - |
| E05 | AC-0001,AC-0003 | W3 | automated | Branch | Python 3 | `python3 scripts/validation/check-interface-policy.py` | 0 | PASS | services=84 interfaces=149 violations=0 | true | - |
| E09 | AC-0004 | W5 | automated | Branch | Python 3 | `python3 scripts/validation/check-interface-policy.py` | 0 | PASS | Every flow and handoff reference resolves; violations=0 | true | - |
| E10 | AC-0002 | W4 | automated | Branch | Python 3 | `python3 scripts/validation/check-interface-policy.py` | 0 | PASS | Every router row has auth and b_access; violations=0 | true | - |
| E06 | AC-0002 | W4 | observation | Branch labels and dynamic files | review | Router middlewares and source allowlists against the router rows | - | PASS | Auth and B use match source; A-only and B-only limits unchanged | true | - |
| E07 | AC-0001 | W3 | automated | Branch | Python 3 | `check-script-manifest.py`; `python3 -m unittest tests.lib.test_surface_ownership` | 0 | PASS | Manifest valid; surface ownership 8 tests OK | true | - |
| E08 | AC-0005 | W2 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-document-corpus-lifecycle.py`; `check-operations-catalog.py` | 0 | PASS | No violation | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, approved SPEC-0273 and its Plan and accepted AC-0001 to AC-0016 in chat on 2026-11-30 after PR #1347 merged (`79d3359ab`).

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | accept | accepted | E01,E04,E05,E07,E08 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0002 | accept | accepted | E06,E10 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0003 | accept | accepted | E02,E03,E04,E05 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0004 | accept | accepted | E09 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0005 | accept | accepted | E08 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None. The handoffs NET-W02-H01 to H05, NET-W03-H01 to H04 and NET-W04-H01 and H02 are closed in TSK-0002 to TSK-0004.

#### Handoff

##### Promotion Receipt

POL-0111 and `infra/09-platform-ops/service-integration/interface-policy.json` hold the policy; `check-interface-policy.py` enforces it.

##### Next Owner

None; AC-0001 to AC-0005 are accepted and this Task is completed.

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
