---
title: "D-N8N Search Tools Integration Task"
version: "0.1.3"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-06"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0046"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-06"
---

# D-N8N Search Tools Integration Task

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

Own AC-0050 and W49 in the [Spec](../spec.md) and [Plan](../plan.md): stage 1 of the v13 `docker/09_D-N8N` prompt, the general n8n integration of SearXNG, Firecrawl and Crawl4AI and reusable workflows.

##### Inputs and Authority

On 2026-12-06 (KST) the owner entered the v13 package prompt `prompts/docker/09_D-N8N.md` in this chat. In that prompt A is Windows .22 and B is Linux .13; existing IDs keep their letters. Native Hermes and OpenClaw belong to D-CLIENT; Wiki dispatch to D-WIKI and D-ACCEPT. Stage 1 covers T01 to T03 in source and read-only observation and the T04/T05 plan. No n8n workflow or credential was imported into production and no production container was restarted: the D-STORAGE window runs to 2026-12-07 10:08 KST, and n8n moves to 3.4.4 in W3 (TSK-0042, draft PR #1492, earliest 2026-12-11 17:19 KST). Throwaway `n8nt-` containers ran with no network and were removed. Direct user authorization is the authority; this record is not.

Owner decisions of 2026-12-06 in this chat:

- "Firecrawl는 로컬에 구현된 self-hosted Firecrawl을 사용하도록 한다." — superseded the same day by:
- "클라우드 API 키를 두되, 로컬 self-hosted Firecrawl을 우선하여 사용하도록 한다." The self-hosted gate is always called first with the `n8n` consumer token; a Firecrawl cloud credential may exist and is used only on a fallback branch after a self-hosted availability failure, never after an auth or policy refusal, a target failure, `UNKNOWN_OUTCOME` or 499, never for private content, and only within the free credits.
- Decision K: one Firecrawl free-plan cloud API key, owned by the owner, is shared by all clients; n8n keeps its own local budget counter on the cloud fallback branch for its share of the free allowance, with a margin (`CLOUD_CREDIT_LIMIT` in the `Budget Check` node, counted in Data Table `firecrawl_cloud_usage`); the key enters n8n only as the owner-created credential `hyhome-firecrawl-cloud`.

#### Execution Log

##### Work Performed

###### T01 Mode, service and consumer table (observed 2026-12-06, `main` `ef906eed8`)

| Mode | Runs in | SearXNG | Firecrawl | Crawl4AI | Network to the gates | Credential | Disposition and owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Assistant (instance AI) | main | raw `http://searxng:8080` on `search_net` (`N8N_INSTANCE_AI_SEARXNG_URL`), bypassing the gate | none | none | `search_net` only | none | D-SEARX/D-N8N: NO_CHANGE in stage 1 (the gate listens only on its ingress network, so main cannot set the consumer header); gap recorded below |
| Manual, Schedule and production Webhook executions | worker (`EXECUTIONS_MODE=queue`, `OFFLOAD_MANUAL_EXECUTIONS_TO_WORKERS=true` on 2.49.7) | none before this change | none | none | worker has no `search_net` and no `edge_net` | none | D-N8N: this change |
| HTTP Request tool / sub-workflow | worker | through `Search Tools: SearXNG Search` | through `Search Tools: Firecrawl Scrape` | through `Search Tools: Crawl4AI Crawl` | Traefik HTTPS at `HOST_LAN_BIND_IP` | per-service n8n credential (binding.json) | D-N8N |
| Code node | runner (`n8n-task-runner-worker`, `n8n_worker_runner_net` only) | none | none | none | none | none | NO_CHANGE: no backend network or service credential added |
| Code sandbox | `n8n-sandbox-api` and runner | none | none | none | none | none | NO_CHANGE |
| Existing workloads | worker | — | — | — | — | — | Hermes blog ingestion and Wiki dispatch keep their owners, credentials and networks |

Observed in both main and worker before the change: `firecrawl.hy.home.arpa` and `crawl4ai.hy.home.arpa` did not resolve (`EAI_AGAIN`; the host resolves them through `/etc/hosts` and the LAN dnsmasq, which Docker's embedded DNS does not consult) and no container trusted the HOME root CA (`NODE_EXTRA_CA_CERTS` unset; `UNABLE_TO_VERIFY_LEAF_SIGNATURE` on `searxng.hy.home.arpa`). A TLS handshake only (no HTTP request) to 192.168.0.13:443 with each SNI and the public HOME root CA verified (TLSv1.3) from both main and worker. The gates: `searxng-gate` binds only its `searxng_api_ingress_net` address, so the consumer header comes from Traefik Basic; `firecrawl-gate` and `crawl4ai-gate` sit on their ingress networks. Consumers: Firecrawl `n8n` is active in AI-021 (expires 2027-03-04); the owner's names-only listing of AI-016 (2026-12-06) shows Crawl4AI consumers `hermes`, `openclaw` and `n8n`, all active, operations `crawl`, profiles `static` and `render`, so n8n needs no new Crawl4AI consumer (token value owner-held); SearXNG Basic has users `hermes` and `openclaw` only.

###### T02 Wiring (draft PR #1508)

- n8n main and worker mount `${DEFAULT_CERT_DIR}/rootCA.pem` read-only at `/etc/ssl/certs/hy-home-rootCA.pem` with `NODE_EXTRA_CA_CERTS` (the existing pattern of Kafka, Grafana, Airflow and Dozzle), and map only `searxng`, `firecrawl` and `crawl4ai` under `DEFAULT_URL` to `HOST_LAN_BIND_IP` with `extra_hosts`. No new network, secret or environment for runners or the sandbox; no gate joins an n8n network.
- Credentials are n8n credential objects created by the owner and bound at import; the public JSON holds none.

###### T03 Workflows (draft PR #1508, `infra/07-workflow/n8n/workloads/search-tools/`)

Four inactive workflows on n8n 3.4.4 node versions (`executeWorkflowTrigger` 1.1, `httpRequest` 4.2, `code` 2, `if` 2.2, `executeWorkflow` 1.2, `dataTable` 1.1): SearXNG search, Firecrawl scrape with the guarded cloud fallback, Crawl4AI crawl (profile `static`, per-result checks), and search-and-collect (at most three public URLs on distinct hosts, one chosen crawler, a failed search stops with its reason). Every HTTP node has a fixed origin, a timeout longer than the gate deadline (20 s, 80 s, 35 s), no redirects, no automatic resend, and one reply classifier that keeps the diagnostic ID, `error_origin`, `failure_class` and `Retry-After`. The cloud API is reachable only from the `Use Cloud` true branch after a Data Table credit reservation (`firecrawl_cloud_usage`, limit `CLOUD_CREDIT_LIMIT` 400 by default, stop on 402). Firecrawl crawl and map with bounded polling are not included in stage 1.

###### T04/T05 Acceptance plan (after W3 and the owner's credentials)

| Mode × service | Normal | Refused | Duplicate | Fault | Recovery |
| --- | --- | --- | --- | --- | --- |
| Manual (worker) × SearXNG | `Search Tools: SearXNG Search` with a public query → `ok`, results normalized, diagnostic ID matches `consumer=n8n` in the gate log | wrong Basic password → 401 `refused`, no resend | — | gate stopped → connection error, no fallback | gate back → next run `ok` |
| Manual × Firecrawl | `https://example.com/` → `ok`, markdown, diagnostic ID matches `consumer=n8n op=scrape` | revoked token → 401; private target → 400 `local_policy`; no cloud call in either | same URL twice → two scrapes, both accounted | gate stopped with `allow_cloud: true` → cloud call, credit row +1; with `false` → `unavailable` | credit row at limit → `CLOUD_BUDGET_EXHAUSTED`, no cloud call |
| Manual × Crawl4AI | one public URL → per-result `ok` | wrong token → 401 | — | page slower than 30 s → 504 `unknown`, no resend | — |
| Schedule and Webhook × the integration flow | one natural run per mode, execution ID and worker recorded | — | — | — | worker restart keeps CA and credentials |
| Regression | Hermes blog ingestion, Wiki dispatch inactive, runner broker and metrics, sandbox, SearXNG Assistant | | | | |

Owner prerequisites: SearXNG Basic user `n8n` (htpasswd, RUN-0110 step 6) and whether `n8n` gets its own gate share; the Firecrawl `n8n` token value into an n8n credential; the existing Crawl4AI `n8n` token value into an n8n credential (the AI-016 entry already exists); the shared free-plan Firecrawl cloud key as the n8n credential `hyhome-firecrawl-cloud` and n8n's share of the free allowance (minus a margin) for `CLOUD_CREDIT_LIMIT`; the Data Table; approval to merge #1508 and recreate main and worker after W3.

Consumer contract for D-CLIENT and D-WIKI: the gates, typed errors and timeouts above; diagnostic IDs for correlation; no automatic resend after `unknown`; the cloud fallback rule.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0046 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0046 | ready | in-progress | #work-performed |

##### Blockers and Decisions

- **Gap (D-SEARX/D-N8N):** the main Assistant reaches SearXNG directly on `search_net`, outside the gate and its per-user budget. Moving it behind the gate needs an n8n Basic user and a supported Assistant setting; stage 2.
- **Owner:** the prerequisites above; #1508 stays a draft until W3.
- **Decisions 2026-12-06** (owner's standing instruction "결정이 필요한 것에 대해서는 검토하여 권장사항으로 진행", recommendations adopted):
  - SearXNG for n8n: a Basic user `n8n` is created in stage 2 and uses the gate's default share (6/min) under the global 15/min cap; no separate share, since the global bucket keeps the upstream total at 15.
  - Firecrawl cloud: `CLOUD_CREDIT_LIMIT` for n8n is 150 credits a month (decision K split, unchanged by the final split Hermes 400, OpenClaw 200, n8n 150, agents pooled 50 under the 80 % guard; SPEC-0276 TSK-0047 decision 7).
  - The main Assistant's direct SearXNG call on `search_net` stays an open condition until stage 2 routes it through the gate as user `n8n`.
  - Stage-2 owner prerequisites, after W3 (n8n 3.4.4): htpasswd user `n8n`; n8n credentials for the Firecrawl `n8n` token, the Crawl4AI `n8n` token and the cloud key `hyhome-firecrawl-cloud`; Data Table `firecrawl_cloud_usage`; then merge #1508 and recreate n8n main and worker with approval.
  - 2026-12-06: the owner accepted AC-0050 (direct message, "AC-0050(D-N8N 1단계) 수용"); stage-2 items stay as listed.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0050 | W49 | observation | HOME `main` `ef906eed8`, 2026-12-06 | docker compose YAML read, docker exec node (DNS lookup and TLS handshake only) | Compose services, networks, env names; `dns.lookup` and `tls.connect` with and without the HOME CA from `n8n` and `n8n-worker` | 0 | PASS | T01 table | true | - |
| E02 | AC-0050 | W49 | automated | Draft branch `feat/d-n8n-stage1` | Python 3.12 unittest, node | `python -m unittest tests.validation.test_n8n_search_tools` | 0 | PASS | 9 tests OK: hosts, call boundaries, cloud only from the fallback branch after the budget, fallback rules, budget stop, classifier | true | - |
| E03 | AC-0050 | W49 | automated | Draft branch | official `n8nio/n8n:3.4.4` image (digest from #1492), no network, throwaway key | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_n8n_search_tools.IsolatedImport` | 0 | PASS | all four flows import and export inactive; no container left | true | - |
| E04 | AC-0050 | W49 | automated | Draft branch | docker compose, hardening, metadata, links, markdownlint, ruff | `validate-docker-compose.sh`; `check-all-hardening.sh`; metadata check-changed; changed-document links; markdownlint; ruff; `tests.lib.test_surface_ownership` | 0 | PASS | 60 selections and 288 services valid; hardening passed; metadata 0 violations; links no failure; markdownlint 0; ruff clean; ownership OK | true | - |

##### Resolution Links

None: no earlier non-PASS row.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0050 | accept | accepted | E01,E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Merge #1508 after W3 (n8n 3.4.4) with owner approval, then recreate `n8n` and `n8n-worker` at the merged SHA.
- The owner prerequisites in the acceptance plan.
- Stage 2: registration, the acceptance matrix, Firecrawl crawl and map with bounded polling, the Assistant gap.
- 2026-12-06: the owner accepted AC-0050; stage 2 follows W3 as listed above.

#### Handoff

##### Promotion Receipt

Draft PR #1508: n8n Compose wiring, the `search-tools` workload (four flows, binding, README) and `tests/validation/test_n8n_search_tools.py`.

##### Next Owner

@buenhyden for the prerequisites, the merge after W3 and AC-0050; D-CLIENT and D-WIKI for the consumer contract.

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
