---
title: "D-SEARX v11 SearXNG Gate Task"
version: "0.5.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0033"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-04"
---

# D-SEARX v11 SearXNG Gate Task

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

Own AC-0034 and W33 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-04 (KST) the user asked, in this chat, to run `prompts/docker/04_D-SEARX.md` of the workspace task prompt package v11 against the current workspace, limited to that prompt, through commit, push, PR and merge. In this chat the user then chose: apply the Compose pin on HOME and measure there ("pin 적용 후 측정"); a small search gate for per-consumer budgets and result classification ("작은 search gate"); set the operator contact in `.env` themselves ("`.env`에 직접 설정"); and apply the gate on HOME now ("지금 적용"), which covers recreating `searxng`, starting `searxng-gate` and recreating `traefik`. D-NET (TSK-0032, `web-access-error/1`) is merged at `31ef8eb1c`. Q03 (Traefik as the default path for Hermes and OpenClaw, loopback removed after the switch) is confirmed and not asked again. Work runs on branch `feat/d-searx-v11`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Current settings and engines (D-SEARX-T01)

HOME ran `searxng/searxng:2026.11.9-57ff753ad`, created 2026-11-29, while Compose had pinned `2026.11.30-ac80ddb03` since `f39aca964`; the running image was not the declared one. Read without changes (E01): 86 enabled engines, of which 12 in `general`; `request_timeout` 6 s, `max_request_timeout` 10 s, `pool_connections` 100, `retries` 0, TLS verification on, limiter off; suspension 180 s for access denied, 3600 s for CAPTCHA and 180 s for too many requests. Prometheus counted about 63 searches a day; reliability was 100 for bing and yahoo, 95 wikipedia, 85 google cse, 60 brave and 10 duckduckgo, and engine errors clustered daily at 22:00 UTC (07:00 KST, the Hermes run). Granian writes no access line, so per-consumer counts are not observable from SearXNG.

The pin's source, read in a network-less container (E02): every engine request goes through curl_cffi with `impersonate="chrome"` by default, so browser compatibility needs no YAML key; `outgoing.pool_connections` becomes each engine network's curl `max_clients` and there is no global total; `retries` stays 0 and the network loop retries once without counting on a first server disconnect; `retry_on_http_error` is off unless set per engine. The pin raises the default suspension for access denied and CAPTCHA to 86 400 s and for too many requests to 3600 s, DuckDuckGo raises its CAPTCHA with `suspended_time=0` so it is called on every search, and Wikipedia and Wikidata refuse to load without `general.contact_url`. `format` missing from `search.formats` is a 403 from SearXNG itself; `unresponsive_engines` lists `[engine, text]` pairs, with "Suspended: " for suspended engines.

###### Measurement (D-SEARX-T02)

A one-off script sent 14 public queries (Korean and English, general and technical, a mixed-language query, code identifiers, a nonsense zero-result query and an `engines=duckduckgo` engine-failure query) to `127.0.0.1:8890`, at concurrency 1 and 2, with CPU and memory read by `docker stats`. Relevance is the share of the top five results whose title or snippet contains a query word.

| Run | Concurrency 1 p50 / p95 | Concurrency 2 p50 / p95 | Results per query (c1) | Top-five relevance (c1) |
| --- | --- | --- | --- | --- |
| 2026.11.9, 6 s (E03) | 985 / 1164 ms | not run | 37.6 | 60/60 |
| Pin, no contact (E04) | 699 / 900 ms | not run | 28.1 | 53/60 |
| A: pin, 6 s (E05) | 1614 / 4503 ms | 791 / 6008 ms | 27.2 | 56/65 |
| B: pin, 4 s (E06) | 933 / 4007 ms | 1072 / 4011 ms | 28.6 | 55/65 |
| C: pin, 3 s (E07) | 1171 / 2431 ms | 1220 / 1851 ms | 11.8 | 43/60 |

In every run DuckDuckGo returned CAPTCHA on every query and Qwant denied access, and neither contributed a result; the `engines=duckduckgo` query came back as 200 with zero results, an all-engine failure shown as a normal zero. On the pin the slow tail was Wikidata timing out or answering 429. From the second B run Google CSE answered 429 and DuckDuckGo moved to access denied: about 100 searches in four minutes (20 to 25 a minute) exceeded what the engines allow this host, so the quality drop in B at concurrency 2 and in C comes from Google CSE being suspended and C cannot be judged. Measurement stopped there; concurrency 4 was not run. CPU stayed under 1 % and memory between 82 and 140 MiB of 512 MiB. The baseline A at concurrency 1 was run twice by mistake (14 extra searches); the file keeps the second run.

Decisions: keep `request_timeout` 4 s (`max_request_timeout` 10 s), because B matched A's results and relevance with p95 bounded at 4 s; do not adopt 3 s. Leave `pool_connections` at its default: one search sends one request per engine, so at concurrency up to 4 no engine pool is ever near 4, let alone 100, and a change would not be observable. Make DuckDuckGo, Qwant, Brave and Google `inactive`, since `disabled` alone is bypassed by `engines=` and bangs (a `engines=brave` probe reached Brave on the pin, which answered 429). Keep the suspension times HOME ran with (180, 3600, 180 s) explicitly, since the pin's defaults would silently raise them to a day. Lower the proposed budget of 30 a minute to 10 a minute per consumer, burst 5, 2 at once, below the observed 429 threshold.

###### Settings and pin on HOME (D-SEARX-T03)

`e88168a3a` pins the suspension times and passes `SEARXNG_CONTACT_URL` from `.env` (empty in `.env.example`); the owner set the value and the agent read only its length. `searxng` was recreated on the pin at 21:22Z after a dry run naming only it, and again at 21:29Z with the contact (Wikipedia, Wikidata and OpenStreetMap loaded; only the Tor engines ahmia and torch stay unregistered, as before). The first apply of the inactive engine set failed to start (E09): the stock `qwant news/images/videos` and `brave.images/videos/news` engines use the qwant and brave networks, and SearXNG raised `KeyError: 'qwant'` in `initialize_network`; it restarted for about a minute (21:36 to 21:37:08Z) until the committed settings were restored. The fix also makes those six engines inactive; the candidate was initialised in a network-less container first (E10) and applied at 21:38:38Z. Probes then showed `engines=duckduckgo`, `engines=brave` and `!ddg` answered by bing and yahoo only (E08). `94c9bf0dd` records the settings and replaces the 2026-11-19 contract test with one for the engine set, network peers, timeouts, `retries` and non-zero suspension.

###### Search gate (D-SEARX-T03, T04, T06)

Traefik keeps one limiter (`req-rate-limit`, POL-0013), so per-consumer budgets and classification live in a small stdlib gate, as Q07's Crawl4AI gate does (`b0c1847d7`):

- `searxng-api` (unchanged rule, Basic header required) now ends at `searxng-gate` on `gateway-machine-chain` (no retry or circuit breaker, so the gate's classified 503 reaches the caller). `searxng-api-auth` puts the verified htpasswd user name in `X-Searxng-Consumer`, overwriting any caller copy, and removes the credential.
- The gate has its own Traefik-only network, `searxng_api_ingress_net` (`10.250.55.0/24`), and calls SearXNG as an admitted `search_net` consumer, so `searxng_ingress_net` stays Traefik-only for the SSO UI (`SsoOnlyIngressContractTests`).
- `GET /search` only; `q`, `format=json`, `pageno`, `language`, `time_range` and `safesearch` pass, anything else (including `engines` and `categories`) is dropped and `categories` is fixed to `general`; one SearXNG call, 15 s deadline, no retry.
- Budget per consumer: 10 a minute, burst 5, 2 at once; over it, 429 `DEFERRED` with `Retry-After`, not queued.
- Results: `SUCCEEDED`, `PARTIAL_SUCCESS` with `engine_failures`, or `NO_RESULTS` when a web engine (from SearXNG `/config`: bing, yahoo, google cse) answered with nothing. When every web engine failed, 503 `upstream_engine` with the worst class (`CHALLENGE_REQUIRED`, `UPSTREAM_RATE_LIMITED`, `UPSTREAM_BLOCKED`, `UPSTREAM_UNAVAILABLE`), `Retry-After` and `retry_not_before` from the suspension times; internal 403 is `POLICY_DENIED`, a SearXNG 429 is `DEFERRED` with the numeric or date `Retry-After`, a broken connection 502 and a lost reply 504 `TRANSIENT_NETWORK`. Logs carry the diagnostic ID, consumer, status and classes, never the query.

Two automated security reviews of the commits found real gaps, fixed with witnessed RED and GREEN (E12, E13): the gate listened on `search_net` too, so n8n could set the consumer header (`10fdc418f` binds it to its fixed `10.250.55.2`; n8n now gets connection refused, E17); SearXNG parses `<N` timeout and `!` bang tokens anywhere in `q`, so a caller could steer engines or force every engine to time out and start the shared cooldown for everyone (`10fdc418f` refuses such tokens with 400; `9cfefa6d7` matches SearXNG's `str.isdigit()` so Unicode digits count); and the shared cooldown now needs every failed web engine to have refused (CAPTCHA, 429 or access denied), so a timeout answers only that call.

Hermes and OpenClaw consume the base URL `https://searxng.hy.home.arpa` with the endpoint `/search`; Hermes appends `/search` to `SEARXNG_URL` itself, so it gets the base URL only (H04). Firecrawl's second stage keeps its built-in DuckDuckGo and does not join `search_net`; `SEARXNG_ENDPOINT` stays unset (D-FIRE). The four-stage fallback and its 50 s budget stay with D-CLIENT; this service adds no outside provider, and `NO_RESULTS`, `AUTH_*`, `POLICY_DENIED` and `DEFERRED` are documented as no reason to move to the next stage.

###### HOME application

As the owner approved: `searxng-gate` started at 22:01:38Z and `traefik` was recreated (healthy six seconds after start) after dry runs naming only them; route codes of seven hosts were the same before and after (E15). The gate started before `searxng` had its new labels, so Traefik saw `searxng-api` defined on both containers, logged "router defined multiple times" and dropped it: a wrong credential got the SSO 302 instead of 401 from 22:01:38 to 22:07:33Z, when `searxng` was recreated with the new labels (E16). The Traefik access log shows no `/search` request from another host in that window. RUN-0110 step 8 now applies `searxng`, `searxng-gate` and `traefik` together. After the fixes the gate runs `9cfefa6d7` (restarted at 22:08:40Z): wrong credential 401, no credential 302, forged consumer header without credential 302, and n8n cannot connect to the gate (E17).

###### Documents and ledgers (D-SEARX-T05)

POL-0110 gains R13 to R17 (gate, budget, result states, consumer interpretation, measured engines and timeouts) and makes loopback 8890 transitional (R3, R6). GDE-0110 separates base URL and endpoint and tabulates each response; RUN-0110 adds the joint apply, engine-block recovery with the official SSH SOCKS procedure (loopback tunnel only, dedicated temporary browser profile, same public exit, cleanup, no guarantee for account-level blocks) and the measurement procedure. POL-0013-R8, GDE-0079, POL-0078, the m0021 inventory, the Grafana coverage table, the service README, the interface ledger (`searxng-gate/internal`, `searxng-gate/router/searxng-api`, handoffs D-SEARX-H01 to H03, owner `D-OBS` added to the checker), `b-acceptance.ps1` and the SEC01 ledger (`searxng-gate` copied from `crawl4ai-gate`, same image, every artifact field UNKNOWN or NOT_RUN) follow. The measurement and probe scripts are deleted after their numbers moved here.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0033 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0033 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0033 | in-progress | completed | #owner-decision-2026-12-16 |

###### Owner decision 2026-12-16

Source: user

On 2026-12-16 (about 09:45 KST) the owner, @buenhyden, answered the P17 decisions with "D1 A, D2 A, D3 A, D4 as recommended, D5 as recommended, D6 accept". D5 for AC-0034 is: re-run E09's check live, record the resolving row and accept AC-0034 if nothing else required is open. The live recreate ran on HOME from 00:40:44Z to 00:41:43Z (E25) and resolves E09. Every other required non-PASS row of AC-0034 is resolved (E12 by E13, E16 by E24, E18 by E19); E04 and E07 are optional. The owner accepted AC-0034 on 2026-12-15 subject to E09 and again on 2026-12-16, so AC-0034 is accepted, W33 has PASS rows, and this Task is completed.

##### Blockers and Decisions

- 2026-12-04: the owner chose pin-then-measure, the search gate, an `.env` contact and the HOME gate apply (see Inputs and Authority).
- No proxy credential or budget is approved, so proxy, `source_ips` and rotation profiles are NOT_CONFIGURED; the SearXNG limiter stays off (it needs Valkey, a trusted proxy and machine-call acceptance first).
- The `secrets/` directory and `.env` are not read by the agent; the owner runs the authorized probe.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0034 | W33 | observation | HOME `searxng` 2026.11.9, 2026-12-03 21:1xZ | docker exec (read-only Python), docker logs, Prometheus API | Effective settings and loaded engines; error-type counts without queries; `searxng_engines_*` | 0 | PASS | 86 engines (12 general), 6/10 s, pool 100, retries 0, suspension 180/3600/180 s, about 63 searches a day, DuckDuckGo reliability 10 | true | - |
| E02 | AC-0034 | W33 | observation | Pin `2026.11.30-ac80ddb03` | `docker run --network none` reading the image source | `settings_defaults.py`, `network/network.py`, `network/client.py`, `webapp.py`, `webutils.py`, `query.py`, engine modules | 0 | PASS | curl_cffi `impersonate=chrome`, per-engine `max_clients`, disconnect retry, default suspension 86400/86400/3600 s, DuckDuckGo `suspended_time=0`, contact URL required | true | - |
| E03 | AC-0034 | W33 | observation | HOME 2026.11.9, 21:21Z | One-off measurement script, loopback 8890 | 14 public queries, concurrency 1 | 0 | PASS | p50 985 ms, p95 1164 ms, 37.6 results, relevance 60/60 | true | - |
| E04 | AC-0034 | W33 | observation | HOME pin without contact, 21:23Z | Same script | Same queries, concurrency 1 | 1 | FAIL | Wikipedia and Wikidata not loaded (contact URL missing); 28.1 results, relevance 53/60 | false | - |
| E05 | AC-0034 | W33 | observation | HOME pin, 6 s, contact set, 21:29Z | Same script | Same queries, concurrency 1 and 2 | 0 | PASS | 1614/4503 ms and 791/6008 ms; 27.2 results; relevance 56/65; slow tail Wikidata | true | - |
| E06 | AC-0034 | W33 | observation | HOME pin, 4 s, 21:31Z | Same script | Same queries, concurrency 1 and 2 | 0 | PASS | 933/4007 ms and 1072/4011 ms; 28.6 results; relevance 55/65; Google CSE 429 from the second run | true | - |
| E07 | AC-0034 | W33 | observation | HOME pin, 3 s, 21:32Z | Same script | Same queries, concurrency 1 and 2 | 1 | FAIL | Not judgeable: Google CSE suspended by measurement load; 11.8 results, relevance 43/60; not adopted | false | - |
| E08 | AC-0034 | W33 | observation | HOME pin with the inactive set, 21:38Z | curl, loopback 8890 | `engines=duckduckgo`, `engines=brave`, `!ddg` once each | 0 | PASS | Answered by bing and yahoo only; no inactive engine called | true | - |
| E09 | AC-0034 | W33 | observation | HOME, first inactive set, 21:36Z | Docker Compose | `up -d --force-recreate searxng` | 1 | FAIL | Restart loop, `KeyError: 'qwant'` in `initialize_network`; about one minute down until the committed settings were restored | true | - |
| E10 | AC-0034 | W33 | automated | Candidate settings | `docker run --network none` with the candidate mounted | `searx.search.initialize(check_network=False)` | 0 | PASS | Initialises with the six network peers inactive; then applied on HOME, healthy at 21:38:38Z | true | - |
| E11 | AC-0034 | W33 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_p02_service_contracts` | 0 | PASS | Engine set, network peers, 4/10 s, no `retries`, non-zero suspension; gate router, network and consumer list | true | - |
| E12 | AC-0034 | W33 | automated | Gate on `b0c1847d7` | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_searxng_gate` | 1 | FAIL | Witnessed RED: query-syntax, timeout-cooldown and mixed-refusal tests fail on the previous gate (two review rounds) | true | - |
| E13 | AC-0034 | W33 | automated | Gate on `9cfefa6d7` | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_searxng_gate` | 0 | PASS | 15 tests: ingress, parameters, success, partial, true zero, all-engine failure and cooldown, refusals, Retry-After, network, budget, concurrency, declarations | true | E12 |
| E14 | AC-0034 | W33 | automated | Candidate | Python 3.12 (.venv) | `check-interface-policy.py`; compose-baseline, p02, interface-policy, gate, supply-chain, workflow-contract and surface-ownership suites; `ledger_rebind`; `check-supply-chain-policy.py --check`; `check-operations-catalog.py`; template and hardening checks; Compose validation; document metadata and links | 0 | PASS | 86 services, 153 interfaces, 0 violations; 327 tests (29 opt-in skips NOT_RUN); no hash drift; catalog PASS; metadata 0 violations | true | - |
| E15 | AC-0034 | W33 | observation | HOME, 22:01Z | Docker Compose, curl | Dry runs, then `up -d --no-deps searxng-gate` and `traefik`; seven route codes before and after | 0 | PASS | Gate healthy; Traefik healthy; searxng, grafana, keycloak, prometheus, storybook 302, n8n 200, crawl4ai 404 before and after | true | - |
| E16 | AC-0034 | W33 | observation | HOME through Traefik, 22:06Z | curl, Traefik log | Wrong credential on `/search` | 1 | FAIL | 302 instead of 401: "router defined multiple times" (old `searxng` labels), 22:01:38 to 22:07:33Z; no other-host request in that window | true | - |
| E17 | AC-0034 | W33 | observation | HOME through Traefik, 22:07 to 22:09Z, gate `9cfefa6d7` | curl, `docker exec n8n wget` | Wrong credential; no credential; forged consumer header; n8n to the gate | 0 | PASS | 401; 302; 302; connection refused | true | - |
| E18 | AC-0034 | W33 | automated | PR #1454 head `74c5e3a92` | GitHub Actions `CI Quality Gates` run 47219219878 | `candidate-core` | 1 | FAIL | Hosted: the derived tech-stack registry lacked the `searxng-gate` image | true | - |
| E19 | AC-0034 | W33 | automated | PR #1454 head `9d03635ea` | GitHub Actions `CI Quality Gates` run 47220471865 | `candidate-core` | 0 | PASS | All candidate, CodeQL and GitGuardian checks pass after `sync-tech-stack-versions.sh --write` | true | E18 |
| E20 | AC-0034 | W33 | observation | HOME through Traefik with verified TLS, `main` `41d95ba5b`, 2026-12-04 | Owner-run probe with the `AI-011` Basic credential (prints status and classes only) | `python3 probe_searxng_gate.py` (ten cases) | 0 | PASS | English, Korean and dropped-`engines` searches 200 `PARTIAL_SUCCESS` (17 results; Google CSE 429-suspended, Wikidata timeout as `engine_failures`); `!ddg`, `<1` and `format=html` 400 `POLICY_DENIED` in 12 to 14 ms without a search; the sixth admitted search 429 `DEFERRED` with `Retry-After` 2 | true | - |
| E21 | AC-0034 | W33 | observation | HOME `searxng-gate` log, same window | docker logs | Count gate log lines by field | 0 | PASS | Ten lines with diagnostic ID, consumer, status and class or result count only; no query text | true | - |
| E22 | AC-0034 | W33 | observation | HOME Traefik and `searxng-gate` logs, 2026-12-05 02:58 to 03:05Z, three Hermes research jobs on server B started together at 12:00 KST | docker logs, queries stripped | Count `searxng-api` statuses and gate lines | 0 | PASS | Six 429 from `192.168.0.22` between 03:01:11 and 03:01:23Z, each answered in 3 to 8 ms; the gate logged all six as `consumer=searxng-api status=429 origin=local_policy class=DEFERRED`. Traefik's own `req-rate-limit` (100/s, burst 200) did not fire. About eight searches passed in the 20 s before, so mostly the token bucket ran out; the logs could not tell the rate limit from the concurrency limit, and Hermes and OpenClaw share the one `searxng-api` user | true | - |
| E23 | AC-0034 | W33 | automated | Branch `feat/searxng-gate-admission-wait` | Python 3.12 (.venv) unittest against the fake SearXNG (no shared budget used) | `python -m unittest tests.validation.test_searxng_gate`, eight runs | 0 | PASS | RED first: five new cases failed. A search over budget now waits up to 6 s (`ADMIT_WAIT_SECONDS`) for a token or a slot, at most four waiters per consumer (`MAX_WAITERS`), then gets 429 `DEFERRED` with `detail` `consumer_rate`, `consumer_concurrency` or `admission_queue_full` and a matching `Retry-After`; every response carries `X-Diagnostic-Id`; logs add `limit=`, `retry_after=` and `waited_ms=`. Each admitted search still spends one token, so the upstream rate is unchanged. 19 tests OK in eight runs after a test race was fixed (the gate frees a slot just after it answers) | true | - |
| E24 | AC-0034 | W33 | observation | HOME through Traefik, 2026-12-15 12:21:19Z, `main` `eaf0076bd`; re-run of E16 | curl 8, Traefik log | Wrong credential on `/search` | 0 | PASS | `http=401 ssl_verify=0 ip=192.168.0.13`; Traefik access log `GET /search` 401 through `searxng-api@docker` in 2 ms; no "router defined multiple times" line in the window | true | E16 |
| E25 | AC-0034 | W33 | observation | HOME, committed settings on `main`, 2026-12-16 00:40:44Z to 00:41:43Z, run by the controlling agent session; re-run of E09 | Docker Compose, `docker compose --profile searxng up -d --no-deps --force-recreate searxng`; container log and health; `searxng-gate` to `http://searxng:8080/healthz` | `up -d --force-recreate searxng` | 0 | PASS | Healthy about 60 s after the recreate, restart count 0; no `KeyError: 'qwant'` and no Traceback in the log; the gate reached `/healthz` with 200. The log also shows `ahmia` and `torch` "can't register engine (loading engine failed)" (the Tor engines, unregistered before as well) and a botdetection header notice; neither is part of E09's check | true | E09 |

##### Resolution Links

E13 resolves E12 with the same suite. E19 resolves E18 with the same hosted check. E09 (failed start) was repaired by E10, which initialised the corrected settings before applying them, and E16 (dropped router) by recreating `searxng` with the new labels, observed in E17; their checks differ, so they are not formal resolutions.

E24 resolves E16 with the same wrong-credential observation on 2026-12-15. E09 stayed open until 2026-12-16: its check is a live `up -d --force-recreate searxng`, which needed a separately approved runtime window, and E10 is a different check.

E25 resolves E09 with the same Method, Command and Work Unit, run live on HOME on 2026-12-16.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0034 | accept | accepted | E01,E02,E03,E05,E06,E08,E10,E11,E13,E14,E15,E17,E19,E20,E21,E22,E23,E24,E25 | #owner-decision-2026-12-16 | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- The owner's probe passed (E20). The nonsense query still returned ten Bing results, so a live `NO_RESULTS` was not observed; that state is covered by the gate tests only.
- Each consumer has its own budget only once the owner adds per-consumer htpasswd users (hermes, openclaw) to `INFRA-008`; today one user shares one budget.
- 2026-12-05 owner decision: POL-0110-R14 changes from refusing at once to a bounded wait (E23), so research jobs that start together are paced. It takes effect only after `searxng-gate` is recreated, which needs its own approval. The caller side of the correlation (server B's proxy logging `X-Diagnostic-Id` and `Retry-After`) belongs to the OpenClaw owner on B.
- D-CLIENT (`D-SEARX-H01`): Hermes and OpenClaw on `searxng-api`, then the loopback 8890 removal. D-N8N (`D-SEARX-H02`): the n8n worker path; n8n main still reaches SearXNG on `search_net` without the gate. D-OBS (`D-SEARX-H03`): metrics and gate logs.
- NOT_CONFIGURED: proxy and rotation profiles, SearXNG limiter. NOT_RUN: concurrency 4, an observed SSH SOCKS CAPTCHA recovery, the Hermes 07:00 KST run on the new settings (SearXNG writes no access log; engine errors after 22:07:33Z were zero). The small-sample p95 is not a service level.
- Owner acceptance of AC-0034 is pending.
- 2026-12-15: Owner accepted on 2026-12-15 subject to E09; recorded as pending because an accepted criterion needs PASS evidence and no unresolved required observation (SDLC acceptance), and E09 stays FAIL with no resolving row. E24 resolved E16 on 2026-12-15. Re-running E09 is a live `up -d --force-recreate searxng` on HOME that needs its own approved window; a PASS of that exact check, resolving E09, lets the acceptance be recorded.
- 2026-12-16: E25 is that PASS and resolves E09, so the owner's acceptance is recorded (#owner-decision-2026-12-16). The items above that are not AC-0034's checks (per-consumer htpasswd users, the gate's bounded-wait recreate, the D-CLIENT, D-N8N and D-OBS handoffs, the NOT_CONFIGURED and NOT_RUN items) stay with the owners named in them.

#### Handoff

##### Promotion Receipt

`searxng-gate` and its tests, the measured `settings.yml`, the gate network and route, the interface and SEC01 ledger rows, POL-0110 R13 to R17, GDE/RUN-0110, POL-0013-R8, GDE-0079 and the inventories.

##### Next Owner

@buenhyden for the per-consumer htpasswd users and acceptance; then D-CLIENT, D-N8N and D-OBS for their handoffs, and D-FIRE keeps Firecrawl off `search_net`.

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
