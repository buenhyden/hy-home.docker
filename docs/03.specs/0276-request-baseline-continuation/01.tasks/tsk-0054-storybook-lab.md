---
title: "D-STORYBOOK-LAB Storybook Move Task"
version: "0.5.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-11"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0054"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-10"
---

# D-STORYBOOK-LAB Storybook Move Task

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

Own AC-0064 and W63 in the [Spec](../spec.md) and [Plan](../plan.md): task prompt package v18 `docker/14_D-STORYBOOK-LAB`. The owner decided the whole Storybook (app, `packages/ui`, docs MCP, Compose, CI, documents) moves from HOME to a LAB; keeping only the UI package in HOME is not an option.

##### Inputs and Authority

On 2026-12-10 the owner wrote "Storybook stop and move labs" in this chat after the proposal to stop the two HOME containers `storybook` and `storybook-mcp` (shared networks, `docker compose down`, data and images untouched). Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### T01 Inventory

- Runtime before the stop: `storybook` (`9ee29ffbb734`, up 6 hours, healthy) and `storybook-mcp` (`f8e134fb23fa`, up 4 days, healthy), both image `6c63490790d6`, project `hy-home-infra`, restart `unless-stopped`, routes from Docker labels.
- Source: `projects/storybook/nextjs` (app, `packages/ui`, `mcp/`, Dockerfile, npm lockfile), `infra/13-experience/storybook` (Compose, README), the root include, `experience_ingress_net` and Traefik's membership of it, CI routes and selectors, Renovate npm rules, the interface ledger (four interfaces, FL-11, client CL-AGENTS-B), the SEC01 update ledger and GDE/POL/RUN-0101.
- Traefik's access log showed a client on 192.168.0.22 calling `storybook-mcp` `/mcp` right up to the stop: the Windows MCP client still auto-connects.

###### T05 HOME stop

- 2026-12-10 15:25:49 KST: `docker stop storybook storybook-mcp`; both exited (143 and 0). `storybook.hy.home.arpa` and `storybook-mcp.hy.home.arpa` then answered 404 through Traefik. With `unless-stopped` a stopped container stays stopped after a daemon restart.
- 2026-12-10 18:18:07 KST, owner instruction "Leftovers delete": `docker rm storybook storybook-mcp`; `docker rmi` of all 20 local Storybook tags (five source revisions × two images × the local and `127.0.0.1:5000/` names, about 1.7 GB); `docker network disconnect experience_ingress_net traefik` and `docker network rm experience_ingress_net`. Traefik kept running (healthy; other routes answered as before). Copies stored inside the local registry were not deleted. A LAB start now needs `storybook_image.py build` first.
- 2026-12-10 evening, owner instruction "The Keycloak client storybook-mcp-client and scope storybook-mcp DELETE": the owner ran two scratch scripts (`kcadm.sh` inside the `keycloak` container, admin password read from its mounted file and never printed). Client `storybook-mcp-client` (`aba85a82-2617-4915-9587-dc35997463fa`) and client scope `storybook-mcp` (`4f326706-8196-44ce-8e6d-3ff2403b3f53`) were deleted from `hy-home.realm`; the first run stopped before the scope because the container has no `awk`, and a follow-up checked the name before deleting by id. A LAB MCP would need both re-created (GDE-0101 steps 1 and 2) and an HTTPS front.

###### T02 to T04 Move, paths, CI and update policy

- `git mv` keeps history: `labs/storybook/nextjs` (app, `packages/ui`, `mcp/`, Dockerfile), `labs/storybook/README.md` (the service README, rewritten as the LAB contract), `labs/storybook/docker-compose.yml`; the old project README was folded into it.
- LAB Compose: project `hy-home-lab-storybook`, network `lab_storybook_net`, profile `lab-storybook`, `traefik.enable: 'false'`, ports only on `LAB_HOST_BIND_IP` (18100, 18101), the read-only low template (0.5 CPU, 256 MiB). The MCP server refuses a non-https resource and any other Host, so `LAB_STORYBOOK_MCP_HOST`, `LAB_STORYBOOK_MCP_ISSUER` and `LAB_STORYBOOK_CA_FILE` are required LAB inputs and its health sends that Host. `promotion.yaml` is `kind: add` back to `infra/13-experience/storybook/` with the `experience` profile.
- HOME: the root include, `experience_ingress_net` and Traefik's membership are removed; `infra/13-experience` keeps only its README (as tiers 10 and 12 do).
- Paths updated in the image and design-export scripts, the Storybook contract check, CI adapters and workflow contract, metadata version owners, `.gitignore` and tests. A `labs/` path now also selects the LAB and document suites; the routing tests were updated to that, without a Storybook exception.
- Tier-13 hardening now checks the LAB source (no gateway, LAB network, bind-address port, health). The HOME ingress rehearsal `StorybookIngressRehearsalTests` was retired with the HOME route; `test_storybook_is_not_in_home` replaces the ingress test, and the LAB contract tests replace the HOME ones.
- Renovate: `labs/**` stays ignored, so the Storybook npm rules were removed and Storybook gets no automatic updates (POL-0086 R5 to R7, R27, R38); the updater contract test now refuses any Storybook npm target.
- Ledgers: the interface ledger drops the four Storybook interfaces, FL-11 and CL-AGENTS-B (its only use was `storybook-mcp`; its 2026-11-26 to 11-30 evidence stays in git history), 154 to 150 interfaces. The SEC01 update ledger moves both rows to `historical_lab_entries` (`current_scope: lab`) and a source refresh bound to `797569a4e` records `removed_services`.

###### T06 Documents

SPEC-0219 citations in the design export, its script and tests now name POL-0101 with SPEC-0219 as history; source comments inside the image context stay unchanged so the moved source matches the pinned image. The Windows acceptance script expects 404 for both retired hosts. The UI package README now follows the package README contract and is registered with the LAB READMEs in the Stage 99 registry. GDE/POL/RUN-0101 moved to `15.labs` and describe the LAB; the HOME browser route contract stays as POL-0101 R7 to R12 for a promotion. ADR-0062 membership, the architecture description 0032, the network description 0026, POL-0078 (`lab-storybook` replaces `experience`), the Traefik guide and README, the infra, labs, projects and tier READMEs, the Grafana README, the m0021 service inventory and the role indexes were updated. Stage 03 and Stage 90 history was not rewritten.

###### v19 and v20 D-STORYBOOK-LAB recheck (2026-12-11)

The move is reused as accepted (AC-0064). HOME has no Storybook container, no service in the root render and no gateway reference; the LAB file keeps `traefik.enable: 'false'`, its profiles, the loopback `${LAB_HOST_BIND_IP:-127.0.0.1}` port and `pull_policy: never` (E09). No LAB service was started. The single remaining item was the Windows .22 MCP client entry for Storybook. On 2026-12-11 the owner reported it removed from that host's MCP client configuration (E10); no repository surface still names Storybook as a HOME service, so this Task is complete. AC-0064 is not reopened.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0054 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0054 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0054 | in-progress | completed | #work-performed |

##### Blockers and Decisions

- **Decision:** the HOME rows of the ledgers are kept as LAB history, not deleted.
- **Not done here:** the LAB was not started, and the registry's stored Storybook copies stay.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0064 | W63 | observation | HOME, 2026-12-10 15:25 KST | docker, curl | `docker stop storybook storybook-mcp`; `docker ps -a`; HTTPS GET of both hosts through Traefik on 192.168.0.13 | 0 | PASS | both containers exited; both hosts 404 | true | - |
| E02 | AC-0064 | W63 | automated | Branch `feat/storybook-lab` | Python 3.12 unittest | `test_lab_layout`, `test_lab_isolation`, `test_infra_tier_layout`, `test_compose_baseline_gates` (Storybook and ingress), `test_ci_gate_plan`, `test_p08_ci_routing`, `test_tech_stack_version_contract`, `test_storybook_image`, `test_p02_service_contracts`, `test_sec01_version_contract`, `tests/lib/gate`, `tests/lib/supply_chain`, `tests/lib/document_governance/metadata` | 0 | PASS | all OK | true | - |
| E03 | AC-0064 | W63 | automated | Branch `feat/storybook-lab` | Python 3.12, bash | `check-operations-catalog.py`; `check-interface-policy.py`; `check-supply-chain-policy.py --check`; `check-all-hardening.sh 13-experience` | 0 | PASS | catalog PASS; interfaces 150, 0 violations; supply chain pass; tier 13 all checks passed | true | - |
| E04 | AC-0064 | W63 | automated | `labs/storybook/nextjs` on branch `feat/storybook-lab` | npm, Node 24 | `npm ci`; `npm run typecheck`; `npm run lint`; `npm run build-storybook` (UI build, static build, stamp, artifact and MCP tests) with `--prefix labs/storybook/nextjs` | 0 | PASS | static build at the new path; no server started; outputs ignored by git | true | - |
| E05 | AC-0064 | W63 | automated | Branch `feat/storybook-lab` | bash, Python 3.12 | `check-storybook-contract.sh`; `check-document-metadata.py --mode check-changed` | 0 | PASS | contract check exit 0; metadata 0 violations | true | - |
| E06 | AC-0064 | W63 | observation | HOME, 2026-12-10 18:18 KST | docker, curl | `docker ps -a`, `docker images`, `docker network ls` filtered for Storybook; HTTPS GET of `grafana` and `storybook` through Traefik | 0 | PASS | 0 containers, 0 image tags, no `experience_ingress_net`; Traefik healthy, `grafana` 302, `storybook` 404 | true | - |
| E07 | AC-0064 | W63 | automated | `labs/storybook/nextjs` at `9cf347278` | npm 11, Node 24 | `npm audit`; `npm ci`; `npm run typecheck`; `npm run lint`; `npm run build-storybook` | 0 | PASS | CI's dependency audit flagged cross-spawn (critical), ws (high) and minimatch (low) once the lockfile path changed; `npm audit fix` and a `cross-spawn` override (`^7.1.2`, released 2026-11-29) leave 0 vulnerabilities and the build passes; LAB image pins and the tech stack registry now name `9cf347278` | true | - |
| E08 | AC-0064 | W63 | observation | `hy-home.realm`, 2026-12-10 evening, owner-run | kcadm.sh in the `keycloak` container | get, delete and re-read of client `storybook-mcp-client` and client scope `storybook-mcp` | 0 | PASS | client query empty; no `storybook-mcp` scope | true | - |
| E09 | AC-0064 | W63 | observation | Linux .13, 2026-12-11 KST, read-only | docker, git grep | `docker ps -a` filtered for storybook; `docker compose config --services`; `git grep storybook` over the root and gateway Compose; the LAB Compose `profiles`, `traefik.enable`, port and `pull_policy` lines | 0 | PASS | Containers 0; root services 0; gateway references 0; LAB defaults intact | true | - |
| E10 | AC-0064 | W63 | observation | Owner report, Windows .22, 2026-12-11 KST | n/a | Owner report | 0 | PASS | Storybook MCP client entry removed on Windows .22; other MCP servers and credentials kept | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0064 | accept | accepted | E01,E02,E03,E04,E05,E06,E07,E08 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- 2026-12-10: the owner accepted AC-0064 in this chat ("Accept AC-0064").
- The Windows client on 192.168.0.22 that auto-connected to `storybook-mcp` needs its MCP entry removed or repointed to a LAB HTTPS front (owner or Hermes).
- D-TRAEFIK and D-ACCEPT consume only the rows changed here (four interfaces, FL-11, CL-AGENTS-B, one network), not a full re-census.

#### Handoff

##### Promotion Receipt

The Storybook LAB at `labs/storybook`, the HOME stop at 15:25:49 KST and the ledger history rows.

##### Next Owner

The .22 client owner removes the `hyhome-storybook` / `hyhome_storybook` MCP entries (GDE-0101 shows the original settings).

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
