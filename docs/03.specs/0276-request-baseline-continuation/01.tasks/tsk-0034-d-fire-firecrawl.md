---
title: "D-FIRE Firecrawl Task"
version: "0.8.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-05"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0034"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-04"
---

# D-FIRE Firecrawl Task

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

Own AC-0035, AC-0037, AC-0039, W34, W36 and W38 in the [Spec](../spec.md) and [Plan](../plan.md). Stage 1 (D-FIRE-T01, T02, T04, T05; AC-0035) is merged in #1456; stage 2 (T03 gate and the T05 route; AC-0037) follows; stage 3 (T07 and T06; AC-0039) is recorded below.

##### Inputs and Authority

On 2026-12-04 (KST) the user asked, in this chat, to run `prompts/docker/05_D-FIRE.md` of the workspace task prompt package v11, limited to that prompt, through commit, push, PR and merge. In this chat the user then chose: build, start and measure on HOME; consumers Hermes, OpenClaw and n8n; file-based tokens with expiry; staged PRs (① T01, T02, T04, T05; ② T03; ③ T07, T06). After a review of the shared stores the user kept the dedicated `firecrawl-nuq-postgres` and `firecrawl-redis` ("1단계의 전용 firecrawl-nuq-postgres, firecrawl-redis 구성을 그대로 진행"), required RedisInsight to see `firecrawl-redis` and approved recreating RedisInsight, chose to restart the builds one at a time under watch ("하나씩 지금 + 감시") and to start and measure after the build ("빌드 끝나면 기동하고 실측 진행"). D-SEARX (TSK-0033) is merged at `77c7f518d`. Work runs on branch `feat/d-fire-stage1`. On 2026-12-05 the user ran `prompts/docker/02_D-FIRE.md` of package v13, limited to that prompt, through commit, push, PR and merge, without re-running merged work; stage 3 runs on branch `feat/d-fire-stage3`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Version and build (D-FIRE-T01)

The official self-host guide's verified tag `v2.11.162` is an annotated tag (`ebfe595`) for commit `7666c1f`; no image is published for it, so the API, Playwright and NuQ PostgreSQL images are built from that commit with BuildKit `ADD git#<commit>` and the reviewed patches, on digest-pinned bases (`d338c3325`). The native Rust crate failed to build because its git dependencies (`nodesig`, `calamine`) had moved after the tag; `1a963b9d0` pins them to the revisions current at the tag. Playwright restarted in a loop because `pnpm start` made corepack fetch pnpm with no network; `3fcfdb1fa` starts `node dist/api.js`. The images are `hyhome/firecrawl-api:2.11.162-local` (`561df409`), `-playwright` (`2f64b90e`) and `-nuq-postgres` (`1c896ebb`).

The first builds ran on the Docker root's HDD and saturated it: an Airflow PostgreSQL commit stalled for about 28 minutes and RedisInsight was down from 00:06 to 00:14Z while it was recreated. The builds were stopped and rerun one at a time on a temporary `docker-container` buildx builder (`fcssd`) whose state is on the SSD, under an IO-pressure watchdog that aborts at `avg60` over 50 for three minutes; none aborted. The builder is removed at the end of D-FIRE.

###### Patches (D-FIRE-T02, T05)

`patches/api`: target TLS verification defaults to on (`skipTlsVerification ?? false`); built-in search failures are typed (`SearchUpstreamError`: blocked, rate limited, unavailable, timeout, network, cancelled), the DuckDuckGo search stops at two pages with no anti-bot retry, the v2 search has a 10 s deadline that aborts on client close and answers 502 `SEARCH_UPSTREAM_*`, 502 `SEARCH_NETWORK` or 504 `SEARCH_TIMEOUT`; `safeFetch` exempts only the exact egress proxy address and port and bounds redirects at 10; logs drop secret keys and reduce URLs to scheme and host. `patches/playwright` logs origins only. `SEARXNG_ENDPOINT` and `FIRE_ENGINE_BETA_URL` stay unset so the second search stage does not share SearXNG's failure (Q04).

###### Stack (D-FIRE-T04)

Six services under profile `firecrawl`, none with a host port or Traefik route: the API (harness: API, queue, extract, one NuQ worker, prefetch and reconciler), Playwright (one page at a time), a dedicated NuQ PostgreSQL with pg_cron, a dedicated valkey (noeviction, AOF, ACL file of SHA-256 hashes), RabbitMQ and a separate instance of the Crawl4AI egress gateway. Networks: `firecrawl_data_net`, `firecrawl_browser_net`, `firecrawl_egress_net` (`10.250.201.0/29`) and `firecrawl_inspect_net` are internal; only the egress joins `firecrawl_outbound_net`, and it answers the API's and Playwright's DNS. Secrets are four files under `secrets/tools/firecrawl/` created by an owner-run script that prints no value. RedisInsight reads `firecrawl-redis` as `fcinspector` over `firecrawl_inspect_net` (`527b08aa4`); the owner approved its recreation.

The official-source review of 2026-12-04 found `rabbitmq:4.2-alpine` at 4.2.9, below the fixed 4.2.12 and 4.2.13 of several advisories; `4845dd5a5` moves to `rabbitmq:4.4.1-alpine`, upgraded in place after enabling all feature flags.

###### Documents and ledgers

GDE, POL and RUN-0113 (`0113-firecrawl.md`) are added and link the Compose file and Dockerfiles instead of repeating pins; POL-0078 gains the `firecrawl` profile, the m0021 inventory and the Grafana coverage table list the services, the interface ledger classifies six internal rows and the RedisInsight peer, the SEC01 ledger adds six rows with `sec01_fresh_review_20261204` (official release and advisory lookups; artifact fields UNKNOWN or NOT_RUN), the secret catalog adds AI-017 to AI-020, and `test_firecrawl_stack` pins the declarations.

###### Stage 2: consumer gate and route (D-FIRE-T03, T05, v12)

On 2026-12-04 the user ran `prompts/docker/02_D-FIRE.md` of package v12 (finish the running D-FIRE and add only the real v12 differences), chose a dedicated PostgreSQL role and schema for the gate's receipt ledger ("전용 PG role/schema") and to apply on HOME right after the implementation ("구현 후 바로 적용"). Work runs on branch `feat/d-fire-stage2`.

`firecrawl-gate` (`c1de45cf4`, standard library plus hash-locked pg8000 1.31.6 on the pinned Python base) is the only route to Firecrawl: `firecrawl.hy.home.arpa/v2/` on `gateway-machine-chain` (no retry) with a 32 KiB body cap, over its own `firecrawl_api_ingress_net` (`10.250.56.0/24`). It checks each consumer's expiring bearer against a SHA-256 list (hermes, openclaw, n8n; 90 days), admits `POST /v2/search|scrape|map|crawl` and the caller's own `GET`/`DELETE /v2/crawl/{id}`, rebuilds every body from an allowlist (target TLS verification on, `proxy` basic, `storeInCache` false, `maxAge` 0: T04-1 and T04-6), refuses headers, cookies, actions, webhooks, stealth, private or `.arpa` targets and oversize limits, forces the 10 s search deadline, and holds 20 requests a minute and 2 in flight per consumer (4 in total). A crawl needs an `Idempotency-Key`; the `firecrawl_gate` schema keeps receipts (digest, state, job ID) and job owners, so the same key replays, a changed body is 409 and a lost answer stays `UNKNOWN_OUTCOME`. A security review of the commit found decoded replies could exceed the 128 MiB cap; `37e582936` relays success bodies as bytes and decodes only replies up to 64 KiB. On HOME the server process could not read the secret for `pg_read_file`, so `cf4887255` moves the password to `gate-ledger-password.psql`, which the owner runs. The ledger, interface rows (handoffs D-FIRE-H01 to H03), SEC01 row and round `sec01_fresh_review_20261204_gate`, secret catalog AI-021 and AI-022, POL-0113 R12 to R16, GDE/RUN-0113, GDE-0079, POL-0078, m0021, the Grafana table and the B acceptance cases follow.

Stage 3 (v13, D-FIRE-T07, T06). Intake (T01, T02): `main` `43ee448e4` declares seven Firecrawl services, the same seven run on HOME, and the running gate file matches `main` (SHA-256 `7e5df00e…`), so nothing was rebuilt. On HOME the API answered a scrape with the gate's `proxy` basic of a target that returned 401, 403, 429 or 503 as 200 `success: true` with the target status only in `data.metadata.statusCode` (E27), so the gate relayed refusals and challenge pages as content. With `proxy` auto the API instead retried with a stealth proxy and failed with `SCRAPE_RETRY_LIMIT`; the gate already forces basic. `firecrawl-gate` now reads the target status from the relayed bytes without decoding them, answers 401 `AUTH_REQUIRED`, 403 `UPSTREAM_BLOCKED`, 5xx `UPSTREAM_UNAVAILABLE` and challenge markers (`challenge_type` cloudflare, recaptcha or hcaptcha, checked on short pages or 403, 429 and 503) as 502 `upstream_target` without the page, and a target 429 as 429 `UPSTREAM_RATE_LIMITED` with a 60 s `Retry-After` (the API does not pass the target's), during which every consumer's scrape, map or crawl to the host that answered is refused without calling the API. That host is the final URL's (`metadata.url`, after redirects), not the one asked for, and nothing is held when it is absent or ambiguous; a security review of `139bab025` found that holding the requested host let one consumer hold another site for everyone through a redirect. Firecrawl error codes are typed: `SCRAPE_TIMEOUT` 504 `TRANSIENT_NETWORK`; DNS, TLS, site, all-engines and retry-limit codes 502 `upstream_target`; `unsafe_domain_blocked` 403 `POLICY_DENIED`. A 404 page is still an answer. POL-0113 R17 and the guide state it. T06: the harness metrics answer on 3006 (worker), 3007 (prefetch) and 3008 (reconciler), and no Prometheus or Alloy job collects them (E30).

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0034 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0034 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0034 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- 2026-12-04: the owner chose the dedicated stores, RedisInsight inspection, the watched one-at-a-time rebuild and HOME measurement (see Inputs and Authority).
- The `secrets/` directory and `.env` are not read by the agent; the owner created the secrets and added the public registry rows AI-017 to AI-020 with an owner-run script that printed only a row count.
- 2026-12-04 (stage 2): the owner chose the dedicated PostgreSQL ledger and the HOME apply; the owner created the gate secrets and ran the password step and the probe, since a command that reads a secret is refused to the agent.
- 2026-12-04: the agent edited `infra/common-optimizations.exceptions.json` (`744d23a97`) with a shell script although the brief did not list it, and reported this; the owner then approved `infra/secret-file-support.json` and that file as in scope.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0035 | W34 | observation | HOME, first builds on the HDD, up to 2026-12-04 00:14Z | PSI, docker ps, PostgreSQL activity | Watch IO pressure and dependent services | 1 | FAIL | IO saturated; Airflow PostgreSQL commit stalled about 28 min; RedisInsight down 00:06 to 00:14Z; builds stopped | true | - |
| E02 | AC-0035 | W34 | observation | Builder `fcssd` on the SSD, `1a963b9d0` and `3fcfdb1fa` | docker buildx with the IO watchdog | One build at a time | 0 | PASS | Three images built; watchdog never fired | true | - |
| E03 | AC-0035 | W34 | observation | HOME, 00:53Z | docker exec curl (API loopback) | `example.com` scrape; built-in search; search with a 1 ms deadline; metadata, proxy, store and loopback targets; expired and self-signed TLS | 0 | PASS | Scrape and search 200 via egress; 504 `SEARCH_TIMEOUT` in 10 ms; `169.254.169.254` failed, internal names refused 400; both TLS targets failed | true | - |
| E04 | AC-0035 | W34 | observation | HOME, 00:53Z | docker logs, docker inspect, psql `SHOW` | Query and URL path in API logs; Playwright log; PostgreSQL settings; users, read-only roots, ports | 0 | PASS | 0 queries, 0 paths; origins only; 128MB, 1GB, 128MB, 8MB, 4MB, 60 applied, 36 cron jobs; five services non-root and read-only (PostgreSQL uses the official entrypoint); no host port | true | - |
| E05 | AC-0035 | W34 | observation | HOME | RedisInsight CLI API as `fcinspector` | Read commands, then SET, FLUSHALL, CONFIG GET, ACL WHOAMI | 0 | PASS | Reads succeed; every write and admin command NOPERM | true | - |
| E06 | AC-0035 | W34 | observation | HOME | curl, docker restart | Start a crawl, restart the stores and the API | 0 | PASS | The job resumed and completed after the restarts | true | - |
| E07 | AC-0035 | W34 | observation | HOME, 01:18 to 01:39Z, RabbitMQ 4.4.1 | rabbitmqctl, docker exec curl and node | Feature flags, upgrade, scrape and search; ports 3006 to 3012 | 0 | PASS | 4.4.1 healthy; scrape 200 in 0.65 s and search 200; harness metrics on 3006 (worker), 3007 (prefetch) and 3008 (reconciler), 3011 and 3012 unused | true | - |
| E08 | AC-0035 | W34 | automated | Branch head | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_firecrawl_stack` | 0 | PASS | Services, profile, ports, pins, patch steps, networks, stores, settings, secrets, patch markers | true | - |
| E09 | AC-0035 | W34 | automated | Branch head | Python 3.12 (.venv) | Supply-chain, tech-stack, compose-baseline, p02, interface-policy and workflow-contract suites; `check-interface-policy.py`; `check-operations-catalog.py`; `check-supply-chain-policy.py --check`; document metadata and links | 0 | PASS | 326 tests (31 opt-in skips NOT_RUN); 92 services, 159 interfaces, 0 violations; catalog PASS; metadata 0 violations | true | - |
| E10 | AC-0035 | W34 | automated | Branch head before the owner's registry rows | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_secret_catalog_contract` | 1 | FAIL | `catalog_public_source_drift`: AI-017 to AI-020 not yet in the public registry | true | - |
| E11 | AC-0035 | W34 | automated | PR #1456 head `cfe8bfca4` | GitHub Actions `CI Quality Gates` run 47247899440 | `candidate-core` | 1 | FAIL | Compose controls: `firecrawl-nuq-postgres` had `cap_add` without an exception and no secrets group | true | - |
| E12 | AC-0035 | W34 | automated | Branch with the group and the exception | `check-template-security-baseline.sh` (compose controls) | `bash scripts/validation/check-template-security-baseline.sh` | 0 | PASS | 18 scopes, 248 services, 0 findings | true | - |
| E13 | AC-0035 | W34 | observation | HOME, 02:19Z | Docker Compose | Dry run, then `up -d --no-deps firecrawl-nuq-postgres`; scrape | 0 | PASS | Healthy with group 1000; the API restarted with it and answered a scrape 200 | true | - |
| E14 | AC-0035 | W34 | automated | PR #1456 head `744d23a97` | GitHub Actions `CI Quality Gates` run 47251135833 | `candidate-core` | 1 | FAIL | `test_service_runtime_compatibility`: `POSTGRES_PASSWORD_FILE` of `hyhome/firecrawl-nuq-postgres` missing from `infra/secret-file-support.json` | true | - |
| E15 | AC-0035 | W34 | automated | Branch with the support row | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_service_runtime_compatibility tests.lib.ops.test_secret_catalog` | 0 | PASS | The secret-file key matrix matches the rendered services | true | - |
| E16 | AC-0035 | W34 | automated | Branch after the owner added AI-017 to AI-020 to the public registry | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_secret_catalog_contract` | 0 | PASS | Catalog, schema and public view agree for the four Firecrawl secrets | true | E10 |
| E17 | AC-0035 | W34 | automated | PR #1456 head `78323e0ec` | GitHub Actions `CI Quality Gates` job 144790326620 | `candidate-core` (`git diff --check`) | 2 | FAIL | Single-space context lines in the five Firecrawl patches reported as trailing whitespace | true | - |
| E18 | AC-0035 | W34 | automated | Branch with blank context lines | git, GNU patch | `git diff --check origin/main`; each patch applied in order to an export of `7666c1f`, compared with the trees from the previous patch files | 0 | PASS | No whitespace finding; all patches apply; the patched API and Playwright trees are identical to the previous ones, so the images are unchanged | true | - |
| E19 | AC-0037 | W36 | automated | New gate tests before `firecrawl_gate.py` existed | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_firecrawl_gate` | 1 | FAIL | Witnessed RED: the module is missing | true | - |
| E20 | AC-0037 | W36 | automated | `cf4887255` | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_firecrawl_gate` | 0 | PASS | 12 tests: tokens and fail-closed, paths and methods, scope, refused bodies, normalization, search deadline, receipts and ownership, lost answer, ledger failure, rate, logs, declarations | true | E19 |
| E21 | AC-0037 | W36 | automated | Branch head | Python 3.12 (.venv) | Compose validation, hardening, compose controls, `check-interface-policy.py`, `check-operations-catalog.py`, SEC01, catalog, runtime-compatibility, compose-baseline and workflow-contract suites, document metadata and links | 0 | PASS | compose-controls 0 findings; 93 services, 161 interfaces, 0 violations; catalog PASS; ledger tests OK | true | - |
| E22 | AC-0037 | W36 | observation | HOME, 05:00Z, first ledger apply | psql | `gate-ledger.sql` with `pg_read_file` | - | FAIL | Permission denied on the secret (psql exit not captured: piped through tail); the role was created without a password and the script stopped | true | - |
| E23 | AC-0037 | W36 | observation | HOME, 05:06 to 05:08Z | Docker Compose, curl | Dry runs; recreate `firecrawl-nuq-postgres`; schema SQL; start `firecrawl-gate`; recreate `traefik`; route codes of seven hosts before and after; no or wrong token; `/v1`, `/v0`, `/admin` | 0 | PASS | Gate and Traefik healthy; codes unchanged; 401 `AUTH_REQUIRED`; 404 unrouted; one `n8n@docker` error at Traefik start only | true | - |
| E24 | AC-0037 | W36 | observation | HOME through Traefik with verified TLS, after the owner set the role password | Owner-run probe with the three consumer tokens (status, class and counts only) | `python3 probe_firecrawl_gate.py` | 0 | PASS | scrape 200 (4.2 s), search 200 (3 results, 1.2 s), map 200; TLS-off, private, `.arpa`, headers 400; oversize 413; crawl 200, same key replayed the same job, changed body 409, no key 400; own status and cancel 200, another consumer's 403; rate 429 from the 20th call | true | - |
| E25 | AC-0037 | W36 | observation | HOME, same window | docker logs, psql | Search the gate log for targets and query words; read the receipt and job tables | 0 | PASS | No query, URL or address in the log; one SUBMITTED receipt and one n8n job | true | - |
| E26 | AC-0037 | W36 | observation | HOME | - | Revoked and expired tokens and a lost crawl answer through the route | - | NOT_RUN | Would need editing the live token file or stopping the API mid-request; covered by E20 only | false | - |
| E27 | AC-0039 | W38 | observation | HOME, `firecrawl-api` loopback, 2026-12-05 04:5x Z, `https://httpbin.org/status/{401,403,429,503}` | docker exec curl, status and metadata only | v2 scrape with `proxy` auto, then with the gate's `proxy` basic, `storeInCache` false and `maxAge` 0 | 0 | PASS | Auto: 401 500 `SCRAPE_ALL_ENGINES_FAILED`, 403 and 429 500 `SCRAPE_RETRY_LIMIT` after a stealth-proxy and document retry, 503 200 with `statusCode` 503. Basic: all four 200 `success: true`, empty markdown, `metadata.statusCode` equal to the target status | true | - |
| E28 | AC-0039 | W38 | automated | New T07 tests before the gate change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_firecrawl_gate` | 1 | FAIL | Witnessed RED: the per-host wait state is missing, so every case errors | true | - |
| E29 | AC-0039 | W38 | automated | Branch `feat/d-fire-stage3` after the gate change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_firecrawl_gate` | 0 | PASS | Three runs, 17 tests each: target 401, 403 and 503 typed without page text and 404 relayed; challenge pages typed and a long page naming a marker relayed; a target 429 holds the host for another consumer without an API call, and a redirected 429 holds only the host that answered; six Firecrawl codes typed without the target URL; earlier cases unchanged | true | E28 |
| E30 | AC-0039 | W38 | observation | HOME, 2026-12-05 | docker ps, docker exec curl, git grep | Declared against running services; gate file hash; sample lines on 3006, 3007, 3008; Firecrawl jobs under `infra/06-observability` | 0 | PASS | Seven declared, seven running and healthy; running gate equals `main`; 94, 3 and 43 sample lines; no Prometheus or Alloy job (only a Grafana README row) | true | - |
| E31 | AC-0039 | W38 | automated | Branch head | Python 3.12 (.venv) | `test_firecrawl_stack`, `test_crawl4ai_gate`, `test_interface_policy`; `check-interface-policy.py`; document metadata | 0 | PASS | 35 tests OK; interface policy 0 violations; metadata 0 violations | true | - |
| E32 | AC-0039 | W38 | observation | HOME, `main` `08b791134`, after the owner approved the rebuild | Docker Compose, sha256sum, curl | `build firecrawl-gate`, `up -d --no-deps firecrawl-gate`; running file hash; scrape without a token through Traefik | 0 | PASS | Healthy; running gate SHA-256 `491dda5a…` equals `main` (was `7e5df00e…`); 401 `AUTH_REQUIRED` | true | - |
| E33 | AC-0039 | W38 | observation | HOME through Traefik with verified TLS, same window | Owner-run probe with the hermes and openclaw tokens (status, class, upstream status, `Retry-After` and seconds only) | `python3 probe_firecrawl_t07.py`, eight scrapes | 0 | PASS | `example.com` 200; target 404 200 with `upstream_status` 404; 401 502 `AUTH_REQUIRED`; 403 502 `UPSTREAM_BLOCKED`; 503 502 `UPSTREAM_UNAVAILABLE`; 429 429 `UPSTREAM_RATE_LIMITED` with `Retry-After` 60; openclaw to the same host then 429 with `Retry-After` 59 in 0.01 s and no upstream status (no API call); openclaw to another host 200 | true | - |
| E34 | AC-0039 | W38 | observation | HOME, same window | docker logs | Count gate lines and search them for target names and paths | 0 | PASS | Nine lines with consumer, operation, status, origin and class only; zero target names or paths | true | - |
| E35 | AC-0035 | W34 | observation | HOME, 2026-12-05 06:02 to 06:11Z: the three Firecrawl images rebuilt with `--no-cache` one at a time on a recreated SSD-state builder `fcssd` (cache-only output, the running images untouched), re-running the check of E01 with the owner's approval | PSI, docker ps, PostgreSQL activity | Watch IO pressure and dependent services | 0 | PASS | 33 samples every 15 s: IO some avg60 at most 26.2 before, 40.0 during the API build (5 min 6 s with the Rust crate), 18.3 for Playwright, 20.0 for NuQ PostgreSQL and 18.4 after; full avg60 at most 19.1; zero unhealthy containers; `mng-pg` longest active query 1 s; RedisInsight healthy throughout; the abort at avg60 over 50 for three minutes never fired; all three builds exit 0. A first try at 05:58Z completed from the SSD cache in seconds and is not counted. The builder and its volume were removed after; the SSD cache directory stays | true | E01 |
| E36 | AC-0039 | W38 | observation | HOME, `firecrawl-api` loopback, 2026-12-05 05:5x Z, with the gate's `proxy` basic | docker exec curl, status, title and marker names only | v2 scrape of `https://www.indeed.com/` | 0 | PASS | 200 `success: true` with `metadata.statusCode` 403, title `Just a moment...` and the cloudflare marker `just a moment...`, so a live Cloudflare challenge reaches the gate as success | true | - |
| E37 | AC-0039 | W38 | observation | HOME through Traefik with verified TLS, after E36 | Owner-run probe with the hermes token (status, class, upstream status and seconds only) | `python3 probe_firecrawl_t07.py https://www.indeed.com/` | 0 | PASS | 502 `CHALLENGE_REQUIRED`, `challenge_type` cloudflare, `upstream_status` 403, 1.25 s; no page text relayed | true | - |
| E38 | AC-0035 | W34 | automated | PR #1456 final head `78ec997f5`, after E11 and E14 | GitHub Actions `CI Quality Gates` run 47260348879 | `candidate-core` | 0 | PASS | The hosted check that failed in E11 and E14 passed on the merged head | true | E11,E14 |
| E39 | AC-0035 | W34 | automated | PR #1456 final head `78ec997f5`, after E17 | GitHub Actions `CI Quality Gates` job 144798979856 | `candidate-core` (`git diff --check`) | 0 | PASS | The hosted job that failed in E17 passed on the merged head | true | E17 |
| E40 | AC-0037 | W36 | observation | HOME `firecrawl-nuq-postgres` (PostgreSQL 17.12), 2026-12-05, after the ledger procedure of `cf4887255` (`gate-ledger.sql`, then the owner-run `gate-ledger-password.psql`), replacing E22 | psql, read-only transaction rolled back, no password value read | Read the role, schema, table owners, privileges and row counts of the gate ledger | 0 | PASS | Role `firecrawl_gate` can log in, has a password set, is not superuser, cannot create databases or roles, does not inherit, connection limit 8; schema `firecrawl_gate` owned by it with no PUBLIC access; `receipts` and `jobs` owned by it; no NuQ table readable or writable; one `SUBMITTED` receipt and one job (E24); no open session. Wider than the SQL comment says: the PostgreSQL default PUBLIC grant leaves USAGE on the empty `public` schema (36 caller-rights functions, none SECURITY DEFINER) and TEMP on the database; `cron` objects are not reachable without schema USAGE | true | E22 |
| E41 | AC-0037 | W36 | review | `rules-engineer` independent review, read-only, of branch `feat/sdlc-replaced-procedure-resolution` (second pass, after its blocking findings were fixed), 2026-12-05 | Claude subagent `rules-engineer`, Read/Grep/Glob only | Confirm that E40 replaces E22 under the SDLC replacement path | 0 | PASS | E22's procedure is gone (`pg_read_file` absent from `infra/`; the repository records `cf4887255` as the change, which the controller confirmed by `git show`); same method and Work Unit; the declaration names E40 before ` replaces ` and E22 and the hash after; E40 shows at least what a successful E22 would have, plus the PUBLIC `public` USAGE and TEMP gap kept as a known limit. The reviewer did not observe HOME itself | true | - |

##### Resolution Links

E01 (HDD saturation) was repaired by moving the builds to the SSD builder under a watchdog, observed in E02; the procedure differs, so it is not a formal resolution. E35 resolves E01 by re-running the same check during a no-cache build of the three images. E20 resolves E19 and E29 resolves E28 with the same suite. E40 replaces E22: `cf4887255` removed the server-side `pg_read_file` step, so E22's Check cannot run again, and E40 confirms on HOME the role, password, schema and isolation that the ledger apply was meant to leave (SDLC replacement path, SPEC-0276 AC-0040); E41 is the independent confirmation that the replacement keeps E22's guarantee. E22 (password read) was repaired by `cf4887255`; E24 alone is not a formal resolution of it, E40 is (above). E16 resolves E10 with the same suite after the owner's registry rows. E38 resolves E11 and E14, and E39 resolves E17, with the hosted rerun of the same check on PR #1456's merged head; E12, E15 and E18 are the local checks behind them.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0035 | accept | accepted | E02,E03,E04,E05,E06,E07,E08,E09,E12,E13,E15,E16,E18,E35,E38,E39 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0037 | accept | accepted | E20,E21,E23,E24,E25,E40,E41 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0039 | accept | accepted | E27,E29,E30,E31,E32,E33,E34,E36,E37 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Stage 2 hosted CI and merge are added to this record; E26 stays NOT_RUN. Consumers connect through D-CLIENT (Hermes, OpenClaw) and D-N8N; until then the tokens are unused.
- Stage 3 (AC-0039) runs on HOME since the owner-approved rebuild (E32); the owner's probe through Traefik observed every typed refusal and the cross-consumer host wait (E33). A live Cloudflare challenge was observed through the gate as 502 `CHALLENGE_REQUIRED` (E36, E37). The gate already refuses metadata, private and `.arpa` targets with a typed 400 (E24); a public name that resolves to a private address is refused by the egress, which the API reports as `SCRAPE_ALL_ENGINES_FAILED`, now typed `upstream_target` but not told apart from other site failures. Crawl status pages carry per-page statuses and are not reclassified. The target's own `Retry-After` is not passed on by the API, so the host wait is a fixed 60 s.
- D-OBS (D-FIRE-H03): collect 3006 (worker), 3007 (prefetch) and 3008 (reconciler), which no job scrapes today (E30); gate logs carry diagnostic ID, consumer, operation, status, origin and class only; backup and restore order of the NuQ PostgreSQL (queue and `firecrawl_gate` receipts) before Valkey and RabbitMQ.
- D-CLIENT (H01, Hermes on B and OpenClaw on B as separate consumers) and D-N8N (H02): the supported API is v2 search, scrape, map, crawl and own status and cancel, with the typed errors of POL-0113 R14 and R17; a 401, 403 or challenge stops that source, a 429 waits for `Retry-After`, and `UNKNOWN_OUTCOME` or 409 is reconciled by status, never resent. NOT_RUN: load beyond one page, artifact scans of the local images.
- 2026-12-05: the owner decided to accept AC-0035, AC-0037 and AC-0039 in this chat ("셋 다 수용"), with these known limits kept open and not blocking: load beyond one page and artifact scans of the local images (AC-0035), live revoked, expired and lost-answer cases (E26, AC-0037), (AC-0039 had a live challenge page, since observed in E37). AC-0039 is recorded accepted, and AC-0035 since E35 re-ran E01's check with a PASS and E38 and E39 record the hosted CI passes that close E11, E14 and E17. AC-0037 is recorded accepted since the owner chose a narrow SDLC change (SPEC-0276 TSK-0037, AC-0040) that lets E40, a declared replacement citing `cf4887255`, resolve E22, whose procedure no longer exists. The `public` schema USAGE and TEMP that PostgreSQL grants to PUBLIC by default stay as a known limit, and the `gate-ledger.sql` comment "sees only its own schema" overstates the isolation; revoking them and correcting the comment is a separate live change owned by @buenhyden, not yet approved. The D-OBS, D-CLIENT and D-N8N handoffs above belong to those prompts, not to these criteria.
- The temporary buildx builder `fcssd` was removed on 2026-12-05 with the owner's approval, as planned for the end of D-FIRE.

#### Handoff

##### Promotion Receipt

The Firecrawl Compose stack, Dockerfiles and patches, RedisInsight inspection, GDE/POL/RUN-0113, POL-0078, m0021, the Grafana table, the interface, SEC01 and secret ledgers and `test_firecrawl_stack`.

##### Next Owner

The Task is completed: W34, W36 and W38 have PASS evidence and AC-0035, AC-0037 and AC-0039 are accepted. The open items move with their owners: D-CLIENT (H01, Hermes and OpenClaw on B), D-N8N (H02) and D-OBS (H03, metrics on 3006 to 3008, logs, backup and restore order) as stated under Remaining Conditions; @buenhyden for the separate live revoke of PUBLIC `public` USAGE and TEMP. D-FIRE has no further stage.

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
