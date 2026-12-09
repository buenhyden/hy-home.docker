---
title: "Host Ownership Realignment Task"
version: "0.1.0"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-09"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0053"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-09"
---

# Host Ownership Realignment Task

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

Own AC-0061 and W60 in the [Spec](../spec.md) and [Plan](../plan.md): hy-home.docker's share of the 2026-12-09 ownership realignment after Hermes and blog-data moved to Windows B (192.168.0.22) while A (Linux 192.168.0.13) keeps Traefik, n8n, the blog-data Gateway, the Attester, Prometheus, Alloy and Restic. It builds on [TSK-0036](tsk-0036-hermes-windows-move.md), [TSK-0044](tsk-0044-d-obs.md), [TSK-0046](tsk-0046-d-n8n.md), TSK-0047 and [TSK-0052](tsk-0052-attester-queue-fairness-producer-auth.md) without changing their records; AC-0056 stays accepted and is not reopened.

##### Inputs and Authority

On 2026-12-09 (KST) the owner pasted "hy-home.docker — Infrastructure Ownership Transfer & Research Delivery Refactoring" (work A to J) and answered "권장안대로" twice: first to a new follow-up Task with a read-only status audit (A, and I's Publisher check) before any change, then to (1) this Task, (2) work D (ingest Hermes only, Publisher off by default) and (3) fixing the document contradictions the audit found. Source and documents only: the live Gateway configuration, credentials, routes, n8n activation, Windows accounts and any real send stay separate owner steps.

#### Execution Log

##### Work Performed

###### A: status audit (read-only, `main` `ce993b1ce`, 2026-12-09)

| Component | Audit state | Basis |
| --- | --- | --- |
| Hermes producer plugin source | SOURCE_APPLIED (canonical here; runs on B) | `hermes-blog-ingestion/hermes-plugin/`; 0.4.7 TESTED (TSK-0036 E59, E60); B install not recorded; 0.4.8 TESTED in source (TSK-0052 E10); AC-0038 pending |
| n8n webhook ingress and its B-only Traefik route | LIVE_APPLIED | TSK-0047 E07; the live workflow's draft `versionId` differs from `activeVersionId` (TSK-0046 E05) |
| Gateway `95320feb`, schema 6, `route_producers` (SPEC-0167 a–d) | LIVE_APPLIED | TSK-0052 E11 |
| Gateway schema 7 (`26fed33d`) | NOT_RUN live; TESTED on copies | TSK-0046 E10, E21 |
| Attester `e2349ab8`, systemd timer, queue cursor, deferral, textfile metrics | LIVE_APPLIED | TSK-0044 E22, E24; TSK-0052 E11 |
| Publisher | NOT_RUN: never installed on A | `systemctl`, cron, processes and containers show none (E01); TSK-0036 E07 |
| Research mail (email, Telegram, ledger) | TESTED, inactive; production NOT_RUN | TSK-0046 E10–E22; AC-0060 pending |
| Backup of the Gateway copy, its config and Attester state | TESTED | TSK-0044 E19–E21, E25; snapshot `62443c72` holds all three (Hermes reply §7-2) |
| Research and Attester alerts | LIVE_APPLIED, except `HermesResearchJobsMissing` (no reload recorded) | TSK-0044 E23–E29 |

The Attester runs through `publisher/cli.py`, which imports most `publisher/` modules (`trust`, `outbox`, `gateway_*`, `private_records` and others), so retiring the Publisher removes only its install path, route and documents; the `publisher/` folder stays.

###### Ownership matrix

| Component | Source owner | Runtime operator |
| --- | --- | --- |
| Hermes producer plugin, prompts, Windows-native code, cron and research skill | Hermes workspace after the move (C); until then this repository stays canonical | B |
| Blog-data API, attestation contract, Receiver, Windows Vault | blog-data | B (Receiver, Vault) |
| Gateway runtime, its configuration and credentials | hy-home.docker | A |
| Attester runtime: deployed code, systemd unit and timer, signing key custody, logs and metrics | hy-home.docker | A |
| n8n ingress, email and Telegram delivery, Traefik routes | hy-home.docker | A |

The GitHub repository owner and each component operator are separate roles; `.github/CODEOWNERS` keeps its single owner rule.

###### D: Hermes-only ingest, Publisher off

`deploy/route-producers.json` sets `ingest` to `["hermes"]` like every other scope, and the Publisher route is `disabled` (no router, no credential, not in `gateway_route_producers`). The Gateway enforces it at startup: a configuration holding any Publisher credential no longer starts, and a request body naming another producer is refused (E03). Live rollout (owner step): confirm the live configuration has no Publisher credential, back it up, apply the map, recreate `blog-ingestion`, check health and one Hermes submission; rollback restores the backed-up configuration and recreates.

###### Document corrections

The Hermes ingestion README now names the live selection (`95320feb`, schema 6, `route_producers` applied), states that the Publisher was never installed on A and is off, and dates the B-only webhook route. TSK-0036 and AC-0038 still say the Publisher "stays on A"; this Task records the correction instead of editing them. `deploy/update-hermes-plugin.sh` targets a Linux Hermes and is kept only until C moves the plugin.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0053 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0053 | ready | in-progress | #work-performed |

##### Blockers and Decisions

- **Owner steps:** applying the route map live; the B cutover of research delivery (TSK-0046 prerequisites, after W3).
- **Other workspaces:** C (plugin move, Hermes), F (Receiver signature check, blog-data), G (Windows accounts, Hermes and blog-data).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0061 | W60 | observation | HOME `main` `ce993b1ce`, 2026-12-09; Task, README, deploy and backup documents | read-only document audit; `systemctl list-unit-files`, `list-timers`, `crontab -l`, `pgrep`, `docker ps` | status classification above; Publisher runtime check | 0 | PASS | Only `hermes-attester` units exist; no Publisher unit, cron, process or container; five document contradictions found | true | - |
| E02 | AC-0061 | W60 | automated | Branch `feat/host-ownership-realignment` | Python 3.12 (.venv) unittest | `python -m unittest discover -s tests -p 'test_*.py'` in the workload folder | 0 | PASS | Map test: every scope admits `hermes` only; the disabled Publisher route has no router and is not allowed; blog-data classes skipped without `HYHOME_BLOGDATA_ROOT` (NOT_RUN there) | true | - |
| E03 | AC-0061 | W60 | automated | Same branch; blog-data `dev` `26fed33db3ebe2ccee5d0a0bc158e196d8c7bd86` checkout, locked `site/web` dependencies with install scripts off, loopback | Python 3.12 (.venv) unittest, node | `HYHOME_BLOGDATA_ROOT=<checkout> python -m unittest discover -s tests -p test_route_producers.py` | 0 | PASS | 7 tests OK: a stray Publisher ingest credential stops startup; a Publisher credential on a Hermes scope stops startup; a Hermes body naming `publisher` gets 403; the Hermes ingest token is refused on the queue, request, Export and ACK routes; Hermes keeps its routes. The live Gateway runs `95320feb`; this ran the schema 7 code | true | - |

##### Resolution Links

None: no earlier non-PASS row.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0061 | accept | pending | E01,E02,E03 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

- Owner: apply the route map live with the pre-check and rollback above.
- Next in this Task: Attester ownership and contract notes (E), the research delivery cutover runbook with per-step rollback (B), integrated metrics by `job_id` and `run_id` (H), research mail in the interface policy and route-auth documents (J), handoff plans for C, F and G.

#### Handoff

##### Promotion Receipt

The status audit, the ownership matrix, the Hermes-only route map with its tests and the README corrections.

##### Next Owner

@buenhyden for AC-0061 and the live route map; Hermes for C; blog-data for F; both for G.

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
