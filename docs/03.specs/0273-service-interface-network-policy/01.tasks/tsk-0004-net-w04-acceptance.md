---
title: "NET-W04 Integrated Acceptance Task"
version: "0.1.0"
type: "sdlc/task"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-30"
layer: "specs"
artifact_id: "SPEC-0273-TSK-0004"
parent_ids:
- "SPEC-0273-PLAN-0001"
created: "2026-11-30"
---

# NET-W04 Integrated Acceptance Task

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

Own AC-0013 to AC-0016 and W13 to W16 in the [Spec](../spec.md) and [Plan](../plan.md): prompt NET-W04 of the v10 task package, work units NET-W04-T01 to NET-W04-T05, and handoffs NET-W04-H01 and H02.

##### Inputs and Authority

On 2026-11-30 the user asked to run `prompts/active/NET-W04_acceptance_delivery.md`, limited to its scope, through merge. Asked in this chat, the user approved four live tests on server A: stopping oauth2-proxy for about a minute, recreating Traefik, restarting the Hermes and OpenClaw node services, and stopping the LAN dnsmasq (owner-run with sudo). The user ran the server B steps and pasted their output. Work ran on branch `feat/net-w04-acceptance` from `main` `4ba5714f3`. No secret was read or printed; the B script sends only the dummy pair `probe:wrong`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Result |
| --- | --- |
| Baseline (T01) | `main` `4ba5714f3`; Traefik v3.8.0, Keycloak 26.8.2-0, Alloy v1.22.0, local oauth2-proxy build; 56 running containers in `hy-home-infra`; the ledger joins 84 services and 149 interfaces with 0 violations; 6 routers are `inactive-optional` (404 because the optional profiles are off); LAB, template and example definitions stay `excluded-docs-only` scopes. SPEC-0271 and ADR-0064 already state the kept `ollama-exporter` (TSK-0001), and Prometheus scrapes it (`up` 1) |
| Normal paths (T02) | `b-acceptance.ps1` on server B: every routed FQDN resolves to 192.168.0.13 through the LAN DNS and answers its expected status with default TLS validation (SSO routes 302 to Keycloak; native logins 200, 302, 307 or 401; s3 403; inactive 404). Clients from B: blog-data index update through qdrant-api, an MCP session through storybook-mcp, OpenClaw OTLP; on A, Hermes OTLP, SearXNG, crawl4ai and the attestation reads (TSK-0003) |
| Refusals (T03) | From B: wrong credentials on searxng-api, prometheus-api and qdrant-api 401; B-only routes stop at authentication (401); A-only attestation, attestation-read and the Hermes webhook 403, also with a forged `X-Forwarded-For`; no AAAA; no recursion; of 16 ports only 80 and 443 answer. From A: a forged `X-Forwarded-For` of B on blog-export-read stays 403 |
| Failure and recovery (T04) | oauth2-proxy stopped: SSO routes 500, never open; started: 302 again. Traefik recreated: routes, allowlists and the dashboard auth unchanged. Hermes and OpenClaw node restarted: both active with the same endpoints, Alloy receivers `hermes` and `openclaw` keep accepting spans. LAN dnsmasq stopped: B times out on lookup instead of falling back to public DNS; started: B resolves again. Reboot of server A was not run |
| Defects fixed (T05) | The B script reported 22 false FAILs because `Invoke-WebRequest -MaximumRedirection 0` throws on a redirect; it now uses `HttpClient` with redirects off, and the coverage test keeps every file and machine-API router in it |
| Open | OpenClaw web search on B did not reach searxng-api after the owner set the provider (NET-W03-H04). The hy-home.k8s consumer check after the port guard stays with its owner (TSK-0002 E12). H04 network decision stays with the owner |

##### Blockers and Decisions

- No third LAN host exists, so "any other LAN host is refused" is shown only from server B.
- Restart of the clients on server B and a reboot of server A were not run.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0013 | W13 | automated | `main` 4ba5714f3 and branch | Python 3 | `check-interface-policy.py`; `python3 -m unittest tests.validation.test_interface_policy tests.validation.test_lan_access` | 0 | PASS | 84 services, 149 interfaces, 0 violations; tests OK | true | - |
| E02 | AC-0013 | W13 | observation | Server A, 2026-11-30 | docker, Prometheus | Running containers and images; `up{job="ollama-exporter"}`; unauthenticated answer of every route from A | 0 | PASS | 56 running; exporter up 1; every route answers as its row expects from A | true | - |
| E03 | AC-0014 | W14 | observation | Server B, 2026-11-30 02:09 KST, first run with the Invoke-WebRequest version | PowerShell 7 | `pwsh -File .\b-acceptance.ps1` | 0 | FAIL | 41 PASS, 22 FAIL; the 22 are redirecting routes reported as InvalidOperationException; the Traefik log shows their expected 302 and 307 | true | - |
| E04 | AC-0014 | W14 | observation | Server B, 2026-11-30 02:35 KST, after the HttpClient fix | PowerShell 7 | `pwsh -File .\b-acceptance.ps1` | 0 | PASS | 63 PASS, 0 FAIL | true | E03 |
| E05 | AC-0015 | W15 | observation | Server B and server A, 2026-11-30 | PowerShell 7, curl | Refusal rows of `b-acceptance.ps1`; forged `X-Forwarded-For` of B from A on blog-export-read | 0 | PASS | All refusal rows PASS; forged header from A 403 | true | - |
| E06 | AC-0014 | W14 | observation | Traefik log 2026-11-30 02:12 to 02:16 KST, source 192.168.0.22, after owner use | docker logs | Requests by router and status | 0 | PASS | qdrant-api GET 200, POST 200 x15, PUT 200 x25; storybook-mcp POST 200 x11, 202 x4, GET 200 x7, DELETE 200 x2 after OAuth 401; openclaw-otlp 200; blog-export-read 200. No searxng-api call from OpenClaw | true | - |
| E07 | AC-0016 | W16 | observation | Server A 02:01 KST, owner-approved | docker, curl | Stop and start oauth2-proxy; prometheus, loki and searxng before, during and after | 0 | PASS | 302, then 500 while stopped, then 302 after healthy | true | - |
| E08 | AC-0016 | W16 | observation | Server A 02:02 KST, owner-approved | docker compose, curl | `docker compose --profile core up -d --no-deps --force-recreate traefik`; five routes before and after | 0 | PASS | Same answers before and after; Traefik healthy | true | - |
| E09 | AC-0016 | W16 | observation | Server A 02:02 KST, owner-approved | systemctl, Prometheus | `systemctl --user restart hermes-gateway openclaw-node`; configs; accepted spans by receiver in 5 minutes | 0 | PASS | Both active; same endpoints; hermes about 62 and openclaw about 12 spans after the restart | true | - |
| E10 | AC-0016 | W16 | observation | Server A and server B, 2026-11-30 02:10 to 02:11 KST, owner-run | systemctl, PowerShell | Stop `dnsmasq-hy-home-lan`; `Resolve-DnsName` on B; start; `Resolve-DnsName` | 0 | PASS | Timeout while stopped, no public fallback; A 192.168.0.13 after the start | true | - |

##### Resolution Links

E04 resolves E03.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0013 | accept | pending | E01,E02 | #remaining-conditions | - | @buenhyden | - |
| AC-0014 | accept | pending | E03,E04,E06 | #remaining-conditions | - | @buenhyden | - |
| AC-0015 | accept | pending | E05 | #remaining-conditions | - | @buenhyden | - |
| AC-0016 | accept | pending | E07,E08,E09,E10 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

Open before full operational acceptance: NET-W03-H04 (OpenClaw search on B through searxng-api), TSK-0002 E12 (hy-home.k8s consumers after the port guard), and the owner decisions on H04 and on accepting SPEC-0273.

#### Handoff

##### Promotion Receipt

`b-acceptance.ps1`, RUN-0111 step 13 and the ledger handoff status hold the acceptance route.

##### Next Owner

@buenhyden for NET-W03-H04 on server B, the hy-home.k8s check, H04 and SPEC-0273 acceptance.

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
