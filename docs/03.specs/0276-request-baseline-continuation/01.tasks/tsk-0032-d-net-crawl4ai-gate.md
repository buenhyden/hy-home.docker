---
title: "D-NET v11 Crawl4AI Gate Task"
version: "0.1.0"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-03"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0032"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-03"
---

# D-NET v11 Crawl4AI Gate Task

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

Own AC-0033 and W32 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to run `prompts/docker/03_D-NET.md` of the workspace task prompt package v11 against the current workspace, limited to that prompt, through commit, push, PR and merge. Asked whether to apply on HOME, the user chose, in this chat, "HOME 적용까지 진행": create the consumer tokens and hash list, start `crawl4ai-gate` and recreate `traefik`. User decisions Q03 to Q10 are already answered; Q07 approves an authenticated Traefik API for Crawl4AI with monitor, UI and the internal browser kept private. The precondition is TSK-0031 merged at `b92a39f6d`. SPEC-0273, which owns NET-W01 to W04, stays unchanged: its accepted criteria are reused and its Spec is a listed temporary-source reference whose content cannot change. Work runs on branch `feat/d-net-crawl4ai-gate`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Census on the current tree (D-NET-T01)

`check-interface-policy.py` on `b92a39f6d`: 84 root services, 150 interfaces, 0 violations, matching the package census. NET-W01 to W04 stay accepted and are not re-run. The 21 inherited templates and two optional overlays are declarations, not running services. After this change the root closure has 85 services and 152 interfaces (new: `crawl4ai-gate/internal`, `crawl4ai-gate/router/crawl4ai-api`; changed: `traefik/internal` peers and the `crawl4ai-loopback` exception, now `HANDOFF` to D-CLIENT). No interface was removed. Firecrawl does not exist yet; its route and access gate are D-FIRE's PLANNED_OUTPUT, and `firecrawl.hy.home.arpa` already resolves only because the LAN zone is a wildcard.

###### DNS, CA and boundaries (D-NET-T02)

From server A (Linux `192.168.0.13`), read-only: the LAN resolver on `.13:53` answers `crawl4ai`, `searxng`, `firecrawl` and any other name under `hy.home.arpa` with `192.168.0.13` (wildcard zone) and refuses `example.com` (rcode 5). The Traefik certificate covers `*.hy.home.arpa`, expires 2028-12-17 and verifies against the host trust store. `192.168.0.13:11235` refuses connections; `127.0.0.1:11235` answers. Docker's firewall backend is iptables; reading `DOCKER-USER` needs root and was not run. The restricted-direct ports are unchanged and nothing new is published. The Windows host (`192.168.0.22`) checks, the OpenClaw and Hermes CA paths and n8n trust belong to D-CLIENT and D-N8N; `b-acceptance.ps1` now probes `crawl4ai-api` (401 with a wrong bearer) and the unrouted `/monitor` and `/token` (404) for the owner's next run.

###### Crawl4AI machine API (D-NET-T03, T04)

The 0.9.6 `AuthGateMiddleware` passes `/health`, `/token`, `/`, the exact `/monitor` redirect and the UI prefixes without a token (read from the running image), so the Compose comment claiming "every endpoint except GET /health" was wrong and is corrected. No existing validator could serve per-consumer bearers (Traefik OSS has no API-key middleware, and Basic users files would expose the single upstream token), so a small stdlib gate was added:

- `crawl4ai-gate` on `crawl4ai_net` and a new internal `crawl4ai_ingress_net` (`10.250.54.0/24`); Traefik router `crawl4ai-api` matches only `Host(crawl4ai.<domain>) && Path(/crawl) && Method(POST)` and uses `gateway-machine-chain` (rate limit and circuit breaker, no retry) plus a 64 KiB body limit and 30/min rate.
- Authentication by SHA-256 of the caller's own bearer against `crawl4ai_allowed_consumers` (id, hash, active or revoked, operations, profiles); the upstream `crawl4ai_api_token` stays in the gate; caller Authorization and identity headers are never forwarded.
- Request shape: `urls` (1 to 5 distinct public http(s) URLs on 80 or 443) and a server-owned `profile_id` (`static`, `render`); caller config, hooks, cookies, headers, proxies and JS are refused; private, loopback, metadata, `.arpa`, IPv6 and non-standard ports are refused before the crawler, and the existing egress gateway still decides every real connection, redirect and subresource.
- No retry anywhere: a refused connection is `TRANSIENT_NETWORK` (nothing sent); a lost reply is `UNKNOWN_OUTCOME` and is never resent. Fails closed with 503 when the consumer list or upstream token cannot be read.

###### Shared error contract and access profiles (D-NET-T07)

`infra/09-platform-ops/service-integration/web-access-error.schema.json` (`web-access-error/1`) is the single owner of `error_origin` and `failure_class` for the Crawl4AI gate, SearXNG and Firecrawl adapters. The gate classifies each URL: challenge pages (`cf-mitigated: challenge` or challenge markers on a short or 403/429/503 page) are `CHALLENGE_REQUIRED`, target 401 `AUTH_REQUIRED`, 403 `UPSTREAM_BLOCKED`, 429 `UPSTREAM_RATE_LIMITED` with a bounded `Retry-After` and a shared per-host cooldown, empty 2xx `EMPTY_UNCLASSIFIED`; per-host concurrency is one. A technical page that only mentions Cloudflare stays a success. Sessions, cookies, header profiles, `CRAWL4AI_HOOKS_ENABLED`, stealth and undetected modes and outside proxies are not enabled: no domain session, cookie profile or proxy credential is approved, `playwright_stealth` imports in the image but its effect is unmeasured, and with one static upstream token every request shares the `operator` browser partition, which is acceptable only while no state is kept. These are NOT_CONFIGURED until an approved profile exists.

###### Security review and fixes

An automated review of the first commit found that a replaced consumer file could keep serving the old list and that an over-long digit header or a non-string `profile_id` raised an uncaught error. Fixed in `6041a1079`: the cache keys on inode, size and nanosecond mtime, the runbook requires an in-place edit or a gate recreate, digits are bounded before `int()`, nested JSON and non-string profiles are refused, and any other error returns a classified 500 that logs the type only. RED on the previous gate and GREEN after were both observed. A second review found that a non-canonical IPv4 host such as `127.1` or `0x7f.0.0.1` passed the hostname branch although browsers read it as an address; the last label must now be an alphabetic TLD or an IDN label. RED (`127.1` got 200) and GREEN were observed; the egress gateway's own pinning still applies behind it.

###### Policy and inventory

POL-0091-R9 forbade any route; the confirmed Q07 decision supersedes it, so R9 now allows only `crawl4ai-api` and R26 to R28 add the consumer, request and no-retry rules. GDE-0091, RUN-0091, the service README, POL-0078 and the m0021 inventory list the gate; the README's "no service consumes it" was stale and is corrected. The consumer-list secret was renamed to `crawl4ai_allowed_consumers` because the scanner read the sorted pair of secret names as a token value; the scanner allowlist was not widened.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0032 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0032 | ready | in-progress | #work-performed |

##### Blockers and Decisions

- 2026-12-03: the user chose HOME application.
- The `secrets/` directory is denied to the agent, so the owner runs the AI-016 metadata row insertion and the token generator; the agent never reads either file.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0033 | W32 | automated | `b92a39f6d` | Python 3.12 | `python3 scripts/validation/check-interface-policy.py` | 0 | PASS | 84 services, 150 interfaces, 0 violations before the change | true | - |
| E02 | AC-0033 | W32 | observation | LAN DNS and Traefik on server A, 2026-12-03 | Python socket, OpenSSL, curl | Read-only DNS queries, certificate read, `POST /crawl` before the route, `11235` on LAN and loopback | 0 | PASS | Wildcard answers, recursion refused, SAN covers the name, 404 before the route, LAN 11235 refused | true | - |
| E03 | AC-0033 | W32 | automated | Gate on `d8222ec6b` | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_crawl4ai_gate` | 1 | FAIL | Witnessed RED: the two new hostile-input and replaced-list tests fail on the previous gate | true | - |
| E04 | AC-0033 | W32 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_crawl4ai_gate` | 0 | PASS | 15 gate tests | true | E03 |
| E06 | AC-0033 | W32 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_crawl4ai_egress tests.validation.test_interface_policy tests.lib.test_surface_ownership` | 0 | PASS | Egress, ledger and surface suites; 6 opt-in rehearsals skipped (NOT_RUN) | true | - |
| E07 | AC-0033 | W32 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_crawl4ai_gate.GateTests.test_caller_config_and_private_targets_are_refused` | 0 | PASS | Non-canonical IPv4 hosts and numeric TLDs refused with 400 after a witnessed RED on the previous gate | true | - |
| E05 | AC-0033 | W32 | automated | Candidate | Python 3.12 | `check-interface-policy.py`; `validate-docker-compose.sh` (crawl4ai); `check-template-security-baseline.sh`; `check-all-hardening.sh`; `check-operations-catalog.py` | 0 | PASS | 85 services, 152 interfaces, 0 violations; Compose 4 services; 0 findings; hardening and catalog pass | true | - |

##### Resolution Links

E04 resolves E03 with the same check.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0033 | accept | pending | E01,E02,E04,E05,E06,E07 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

HOME application is NOT_RUN until the owner creates the secret files: then start `crawl4ai-gate`, recreate `traefik` and probe the route (401, 404, success, refusals). Windows-side checks, the Hermes and OpenClaw moves and the loopback removal stay with D-CLIENT (`D-NET-H01`), the n8n worker path with D-N8N (`D-NET-H02`). Owner acceptance of AC-0033 is pending.

#### Handoff

##### Promotion Receipt

`web-access-error/1`, the gate and its tests, the ledger rows and handoffs, POL-0091 R9 and R26 to R28, GDE/RUN-0091 and the inventories.

##### Next Owner

@buenhyden for the secret files and acceptance; then D-SEARX and D-FIRE consume `web-access-error/1`, and D-N8N and D-CLIENT the route and handoffs.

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
