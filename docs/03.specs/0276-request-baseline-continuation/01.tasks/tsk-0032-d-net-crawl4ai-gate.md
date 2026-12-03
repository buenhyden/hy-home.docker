---
title: "D-NET v11 Crawl4AI Gate Task"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-04"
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

- `crawl4ai-gate` on `crawl4ai_net` and a new internal `crawl4ai_ingress_net` (`10.250.54.0/24`); Traefik router `crawl4ai-api` matches only `Host(crawl4ai.<domain>) && Path(/crawl) && Method(POST)` and uses `gateway-machine-chain` (rate limit only: no retry, no circuit breaker) plus a 64 KiB body limit; the shared peer-keyed `req-rate-limit` is the only limiter (POL-0013-R8 now names this chain).
- Authentication by SHA-256 of the caller's own bearer against `crawl4ai_allowed_consumers` (id, hash, active or revoked, operations, profiles); the upstream `crawl4ai_api_token` stays in the gate; caller Authorization and identity headers are never forwarded.
- Request shape: `urls` (1 to 5 distinct public http(s) URLs on 80 or 443) and a server-owned `profile_id` (`static`, `render`); caller config, hooks, cookies, headers, proxies and JS are refused; private, loopback, metadata, `.arpa`, IPv6 and non-standard ports are refused before the crawler, and the existing egress gateway still decides every real connection, redirect and subresource.
- Load bounds in the gate: every authenticated attempt is charged against the consumer's page rate before any wait, and in-flight pages only once the host locks are held; idle host-lock entries and expired cooldowns are evicted. Limits: at most 10 pages in flight in total, 5 per consumer (a full request still fits) and 30 pages a minute per consumer, refused with 429 `DEFERRED` and `Retry-After` rather than queued; Traefik keeps only the shared peer limiter (POL-0013).
- No retry anywhere: a refused connection is `TRANSIENT_NETWORK` (nothing sent); a lost reply is `UNKNOWN_OUTCOME` and is never resent. Fails closed with 503 when the consumer list or upstream token cannot be read.

###### Shared error contract and access profiles (D-NET-T07)

`infra/09-platform-ops/service-integration/web-access-error.schema.json` (`web-access-error/1`) is the single owner of `error_origin` and `failure_class` for the Crawl4AI gate, SearXNG and Firecrawl adapters. The gate classifies each URL: challenge pages (`cf-mitigated: challenge` or challenge markers on a short or 403/429/503 page) are `CHALLENGE_REQUIRED`, target 401 `AUTH_REQUIRED`, 403 `UPSTREAM_BLOCKED`, 429 `UPSTREAM_RATE_LIMITED` with a bounded `Retry-After` and a shared per-host cooldown, empty 2xx `EMPTY_UNCLASSIFIED`; per-host concurrency is one. A technical page that only mentions Cloudflare stays a success. Sessions, cookies, header profiles, `CRAWL4AI_HOOKS_ENABLED`, stealth and undetected modes and outside proxies are not enabled: no domain session, cookie profile or proxy credential is approved, `playwright_stealth` imports in the image but its effect is unmeasured, and with one static upstream token every request shares the `operator` browser partition, which is acceptable only while no state is kept. These are NOT_CONFIGURED until an approved profile exists. On 2026-12-04 the owner confirmed that no domain is approved for sessions or cookies, so `CRAWL4AI_HOOKS_ENABLED` also stays off (hooks would add attack surface with no profile to use them) and the session expiry and recovery case of the prompt is NOT_RUN. Stealth and a JS-disabled profile both need a browser signature other than the warm default, whose cold start (about 45 s on HOME) exceeds the gate deadline; the owner chose to hand them to the crawler owner, who must first provide a pre-warmed browser for that signature and measure its effect.

###### Security review and fixes

An automated review of the first commit found that a replaced consumer file could keep serving the old list and that an over-long digit header or a non-string `profile_id` raised an uncaught error. Fixed in `6041a1079`: the cache keys on inode, size and nanosecond mtime, the runbook requires an in-place edit or a gate recreate, digits are bounded before `int()`, nested JSON and non-string profiles are refused, and any other error returns a classified 500 that logs the type only. RED on the previous gate and GREEN after were both observed. A second review found that a non-canonical IPv4 host such as `127.1` or `0x7f.0.0.1` passed the hostname branch although browsers read it as an address; the last label must now be an alphabetic TLD or an IDN label. RED (`127.1` got 200) and GREEN were observed; the egress gateway's own pinning still applies behind it.

###### Policy and inventory

POL-0091-R9 forbade any route; the confirmed Q07 decision supersedes it, so R9 now allows only `crawl4ai-api` and R26 to R28 add the consumer, request and no-retry rules. GDE-0091, RUN-0091, the service README, POL-0078 and the m0021 inventory list the gate; the README's "no service consumes it" was stale and is corrected. The consumer-list secret was renamed to `crawl4ai_allowed_consumers` because the scanner read the sorted pair of secret names as a token value; the scanner allowlist was not widened.

###### HOME application

On 2026-12-03, as the owner approved: the owner inserted the AI-016 metadata row and generated the three consumer tokens and the hash list (the agent read neither). `crawl4ai-gate` started after a dry run naming only it and its network; `traefik` was recreated at 12:56:33Z after a dry run naming only it and was healthy at 12:57:20Z on 19 networks including `crawl4ai_ingress_net`. Route codes before and after matched (searxng, grafana, keycloak, prometheus and storybook 302; n8n 200). The first authorized crawl missed the 30 s deadline (504 `UNKNOWN_OUTCOME`; the crawl finished later and was not resent, as designed). Two causes were found in the logs and fixed in `9d66503f7`: the profiles' own `browser_config` made the crawler cold-start a new browser (full Chromium failed after about 25 s, then headless-shell fetched in 15.8 s), and `req-circuit-breaker` counted the gate's 504, opened for 10 s and answered the next caller with a plain-text 503. Profiles now set crawler options only, so both run page JavaScript on the warm default browser like Hermes' loopback path (`057dae296` records this trade-off), and the machine chain is rate limit only. After a gate restart the authorized probes passed in 0.4 to 2.5 s. A target 404 is returned as `FAILED`/`UNCLASSIFIED` with `upstream_status` 404. The crawler image's full Chromium launch failure predates this work (four times in 96 hours) and is a crawler owner item.

The `DOCKER-USER` guard could not be read from the agent shell (`sudo` needs a terminal), so the owner read it on 2026-12-04 (E22): `DOCKER-USER` jumps from `enp4s0` to `HYHOME-LAN-GUARD`, which drops new LAN connections to `192.168.0.13` on 3100, 3200, 4317, 4318, 4322 and 26379 and then returns, and `lan-port-guard.sh verify` reports the chain active. This matches SPEC-0204 TSK-0030 E08; this work publishes no port and adds only the internal `crawl4ai_ingress_net`.

On 2026-12-04 the owner asked to try `networkidle` in the `render` profile. The owner measured five public pages through Traefik before and after (E24, E25): `networkidle` returned the same markdown length on every page, timed out `svelte.dev` at the 30 s page timeout and slowed `excalidraw.com` from 0.9 s to 14 s. It was reverted (`64782fa50`, reverted by `a76d59ef8`), and only `crawl4ai-gate` was restarted for each step (20:56:35Z with `networkidle`, 20:59:54Z back on `load`, healthy both times, code equal to `main`). The timed-out page came back as `TRANSIENT_NETWORK`, which the contract allows for a timeout but which a retry would not fix; a page-timeout class is left to a later contract version if a consumer needs it.

###### Supply-chain ledger

Hosted CI on `f6c201997` refused the SEC01 ledger: the new root service had no row and the `crawl4ai` and `traefik` Compose hashes moved. `crawl4ai-gate` runs the exact `python:3.15.2-alpine` pin of `crawl4ai-loopback`, so its ledger row, 2026-11-11 review, 2026-11-30 round entry and empty public-observation relation were copied from that row (they assess the shared image) with every artifact field left UNKNOWN or NOT_RUN; `ledger_rebind` then re-bound five rows and three include inputs, and its refresh record names the added service. No registry, signature, SBOM or scan was run for the pin; criterion 105 of SPEC-0212 keeps owning that.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0032 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0032 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0032 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- 2026-12-03: the user chose HOME application.
- 2026-12-04: the owner accepted AC-0033 with conditions, confirmed that no domain is approved for sessions or cookies, asked to try `networkidle` in `render` (measured and reverted) and chose to hand stealth to the crawler owner.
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
| E08 | AC-0033 | W32 | observation | HOME, 2026-12-03 12:56Z | Docker Compose, curl | Dry runs naming only `crawl4ai-gate` and `traefik`, then `up -d --no-deps` of each; route codes of six existing hosts before and after | 0 | PASS | Gate healthy on `crawl4ai_net` and `crawl4ai_ingress_net`; Traefik healthy after 47 s; all route codes unchanged | true | - |
| E09 | AC-0033 | W32 | observation | HOME through Traefik with verified TLS | curl | Unauthenticated probes of `crawl4ai.hy.home.arpa`: no, wrong and forged-header credentials; `/monitor`, `/token`, `/health`, `/`, `/crawl/stream`, `/execute_js`, `GET /crawl`; 100 KB body; LAN and loopback `11235` | 0 | PASS | 401 `ingress_auth`; 404 for every other path; 413; LAN 11235 refused; loopback 200; gate log carries IDs and classes only | true | - |
| E10 | AC-0033 | W32 | observation | HOME, gate `5b4ac5efa`..`e49a87db8` profiles | Owner-run `probe_gate.py` (prints status and classes only) | `python3 probe_gate.py` (ten authorized cases) | 1 | FAIL | 504 `UNKNOWN_OUTCOME` after 30 035 ms; the next request got Traefik's plain-text 503 from the opened circuit breaker | true | - |
| E11 | AC-0033 | W32 | observation | HOME, gate `9d66503f7` | Owner-run `probe_gate.py` (prints status and classes only) | `python3 probe_gate.py` (ten authorized cases) | 0 | PASS | hermes, openclaw (`render`) and n8n `SUCCEEDED` in 0.4 to 2.5 s; private, metadata and `.arpa` URLs, caller hooks and `browser_config` 400; unknown profile 403; target 404 `FAILED` | true | E10 |
| E12 | AC-0033 | W32 | observation | Host, 2026-12-03 | systemctl, journalctl, `lan-port-guard.sh plan` | Unit state and planned rules read without root; live chain from SPEC-0204 TSK-0030 E08 | 0 | PASS | Unit active; planned and owner-verified chain both cover the six restricted-direct ports including 4322; no port added here | true | - |
| E13 | AC-0033 | W32 | automated | PR #1452 head `9ba57ae71` | GitHub Actions `candidate-core` | `python -m unittest tests.validation.test_compose_baseline_gates` | 1 | FAIL | Hosted: three route contract failures (Grafana service coverage, POL-0013 chain, SSO exemption map) | true | - |
| E14 | AC-0033 | W32 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_compose_baseline_gates` | 0 | PASS | 148 tests; POL-0013-R8 names `gateway-machine-chain`, `crawl4ai-api` is in the exemption map and GDE-0079, Grafana covers the gate, the extra limiter is gone | true | E13 |
| E15 | AC-0033 | W32 | automated | Candidate | Python 3.12 (.venv) unittest | The test modules of the seven selected operations, contract and integrity leaves (131 modules) | 1 | FAIL | 2,276 tests, 15 failures all in `test_secret_metadata_sync`, which fails identically on `main` on this host; the hosted 3.14.8 run is the authority (the local gate refuses this toolchain) | false | - |
| E16 | AC-0033 | W32 | automated | Gate on `a40966c6f` then candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_crawl4ai_gate` | 0 | PASS | 16 tests; the cap test errors on the gate without caps and passes after; pages over the per-consumer rate, the per-consumer in-flight ceiling or the global ceiling get 429 `DEFERRED`, a full five-URL request still fits, and counters return to zero | true | - |
| E17 | AC-0033 | W32 | automated | Candidate | Python 3.12 (.venv) unittest and a throwaway threaded smoke | `python -m unittest tests.validation.test_crawl4ai_gate` | 0 | PASS | 17 tests, including deferred attempts counting against the rate and empty host-lock tables; 40 concurrent requests over three hosts all returned 200 with no stuck thread and empty lock and page tables | true | - |
| E18 | AC-0033 | W32 | automated | PR #1452 head `f6c201997` | GitHub Actions `candidate-core` | `python -m unittest tests.lib.supply_chain.test_update_gates` | 1 | FAIL | Hosted: seven failures, the missing `crawl4ai-gate` ledger row and review and the stale `crawl4ai` and `traefik` Compose hashes | true | - |
| E19 | AC-0033 | W32 | automated | Candidate | Python 3.12 (.venv) | `python -m unittest tests.lib.supply_chain.test_update_gates` | 0 | PASS | 43 tests; all 147 supply-chain tests pass; `ledger_rebind` reports no drift; `check-supply-chain-policy.py --check` passes | true | E18 |
| E20 | AC-0033 | W32 | automated | PR #1452 head `4969a041f` | GitHub Actions `candidate-core` | `python -m unittest tests.lib.gate.test_github_workflow_contract` | 1 | FAIL | Hosted: the pinned module list of `leaf.compose-baseline-regressions` lacked `test_crawl4ai_gate` | true | - |
| E21 | AC-0033 | W32 | automated | Candidate | Python 3.12 (.venv) | `python -m unittest tests.lib.gate.test_github_workflow_contract` | 0 | PASS | All 203 gate-contract tests pass with the module listed | true | E20 |
| E05 | AC-0033 | W32 | automated | Candidate | Python 3.12 | `check-interface-policy.py`; `validate-docker-compose.sh` (crawl4ai); `check-template-security-baseline.sh`; `check-all-hardening.sh`; `check-operations-catalog.py` | 0 | PASS | 85 services, 152 interfaces, 0 violations; Compose 4 services; 0 findings; hardening and catalog pass | true | - |
| E22 | AC-0033 | W32 | observation | HOME host, 2026-12-04 | iptables (owner, root) | `sudo infra/01-gateway/lan-access/lan-port-guard.sh verify`; `sudo iptables -S DOCKER-USER` | 0 | PASS | `DOCKER-USER -i enp4s0 -j HYHOME-LAN-GUARD`; the guard drops new connections to `192.168.0.13` on 3100, 3200, 4317, 4318, 4322 and 26379; verify reports the chain active | true | - |
| E23 | AC-0033 | W32 | automated | PR #1452 head `b4a28fc30` and merge `05bb36352` | GitHub Actions | `CI Quality Gates` run 47123172617; `Push on main` | 0 | PASS | Hosted gates pass on the final head and on `main` after the merge | true | - |
| E24 | AC-0033 | W32 | observation | HOME through Traefik, gate on `main` (`load`), 2026-12-04 | Owner-run probe (prints outcome, class, markdown length and time only) | `python3 probe_render.py load` (five public pages, `render`, consumer `openclaw`) | 0 | PASS | All five `SUCCEEDED` in 0.4 to 1.2 s; markdown 953, 18221, 25654, 5319 and 624 characters | true | - |
| E25 | AC-0033 | W32 | observation | HOME through Traefik, gate `64782fa50` (`networkidle`), 2026-12-04 | Owner-run probe (prints outcome, class, markdown length and time only) | `python3 probe_render.py networkidle` (same five pages) | 1 | FAIL | Same markdown on four pages, `svelte.dev` `FAILED`/`TRANSIENT_NETWORK` after 30 s, `excalidraw.com` 14 s; the change was reverted in `a76d59ef8` | false | - |

##### Resolution Links

E04 resolves E03 with the same check. E11 resolves E10 with the same probe after `9d66503f7`. E14 resolves E13 with the same suite. E19 resolves E18 with the same suite. E21 resolves E20 with the same suite.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0033 with the conditions below in chat on 2026-12-04.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0033 | accept | accepted | E01,E02,E04,E05,E06,E07,E08,E09,E11,E12,E14,E16,E17,E19,E21,E22,E23,E24 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

AC-0033 is accepted for the gate, the route, the policy and the HOME application. These conditions stay open with their owners:

- D-CLIENT (`D-NET-H01`): the server B run of `b-acceptance.ps1`, the Hermes and OpenClaw moves to `crawl4ai-api` and then the loopback removal.
- D-N8N (`D-NET-H02`): the n8n worker path and its credential.
- The owner: a live revoked-consumer probe (unit-tested only) and real-target 401, 403, challenge and 429 cases (unit-tested with a fake crawler only).
- Crawler owner: stealth and a JS-disabled profile, after a pre-warmed browser for their signature; the full Chromium launch failure in the crawler image.
- NOT_CONFIGURED until a domain is approved: sessions, cookies, `CRAWL4AI_HOOKS_ENABLED` and per-consumer browser partitions; outside proxies and solvers until a credential and budget exist.

#### Handoff

##### Promotion Receipt

`web-access-error/1`, the gate and its tests, the ledger rows and handoffs, POL-0091 R9 and R26 to R28, GDE/RUN-0091 and the inventories.

##### Next Owner

@buenhyden for the consumer token files; then D-SEARX and D-FIRE consume `web-access-error/1`, and D-N8N and D-CLIENT the route and handoffs.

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
