---
title: "D-FIRE v11 Firecrawl Stage 1 Task"
version: "0.1.0"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-04"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0034"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-04"
---

# D-FIRE v11 Firecrawl Stage 1 Task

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

Own AC-0035 and W34 in the [Spec](../spec.md) and [Plan](../plan.md). This record covers stage 1 (D-FIRE-T01, T02, T04, T05); stage 2 (T03 access gate) and stage 3 (T07 and T06) extend it in later PRs.

##### Inputs and Authority

On 2026-12-04 (KST) the user asked, in this chat, to run `prompts/docker/05_D-FIRE.md` of the workspace task prompt package v11, limited to that prompt, through commit, push, PR and merge. In this chat the user then chose: build, start and measure on HOME; consumers Hermes, OpenClaw and n8n; file-based tokens with expiry; staged PRs (① T01, T02, T04, T05; ② T03; ③ T07, T06). After a review of the shared stores the user kept the dedicated `firecrawl-nuq-postgres` and `firecrawl-redis` ("1단계의 전용 firecrawl-nuq-postgres, firecrawl-redis 구성을 그대로 진행"), required RedisInsight to see `firecrawl-redis` and approved recreating RedisInsight, chose to restart the builds one at a time under watch ("하나씩 지금 + 감시") and to start and measure after the build ("빌드 끝나면 기동하고 실측 진행"). D-SEARX (TSK-0033) is merged at `77c7f518d`. Work runs on branch `feat/d-fire-stage1`. Direct user authorization is the authority; this record is not.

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

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0034 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0034 | ready | in-progress | #work-performed |

##### Blockers and Decisions

- 2026-12-04: the owner chose the dedicated stores, RedisInsight inspection, the watched one-at-a-time rebuild and HOME measurement (see Inputs and Authority).
- The `secrets/` directory and `.env` are not read by the agent; the owner created the secrets and added the public registry rows AI-017 to AI-020 with an owner-run script that printed only a row count.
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

##### Resolution Links

E01 (HDD saturation) was repaired by moving the builds to the SSD builder under a watchdog, observed in E02; the procedure differs, so it is not a formal resolution. E16 resolves E10 with the same suite after the owner's registry rows. E11, E14 and E17 wait for the hosted rerun of the same check; E12, E15 and E18 are the local checks behind them.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0035 | accept | pending | E02,E03,E04,E05,E06,E07,E08,E09,E12,E13,E15,E16,E18 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

- Stage 2 (T03): access gate with per-consumer file tokens and expiry, the gate ledger, the Traefik route on the retry-free chain; until then no consumer reaches Firecrawl.
- Stage 3 (T07, T06): result classification and profiles, the typed SSRF refusal (today the metadata target fails as `SCRAPE_ALL_ENGINES_FAILED`, not a policy refusal), consumer handoffs and closeout.
- D-OBS: metrics on 3006 to 3008, logs, backup and restore order. NOT_RUN: load beyond one page, artifact scans of the local images.
- Owner acceptance of AC-0035 is pending.

#### Handoff

##### Promotion Receipt

The Firecrawl Compose stack, Dockerfiles and patches, RedisInsight inspection, GDE/POL/RUN-0113, POL-0078, m0021, the Grafana table, the interface, SEC01 and secret ledgers and `test_firecrawl_stack`.

##### Next Owner

@buenhyden for acceptance; then stage 2 of this Task.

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
