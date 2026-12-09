---
title: "D-N8N Search Tools Integration Task"
version: "0.2.8"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-09"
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

Own AC-0050 and W49 in the [Spec](../spec.md) and [Plan](../plan.md): stage 1 of the v13 `docker/09_D-N8N` prompt, the general n8n integration of SearXNG, Firecrawl and Crawl4AI and reusable workflows. Also own AC-0060 and W59: the v15 `docker/09_D-N8N` Gmail label ingestion and the research report email delivery.

##### Inputs and Authority

On 2026-12-06 (KST) the owner entered the v13 package prompt `prompts/docker/09_D-N8N.md` in this chat. In that prompt A is Windows .22 and B is Linux .13; existing IDs keep their letters. Native Hermes and OpenClaw belong to D-CLIENT; Wiki dispatch to D-WIKI and D-ACCEPT. Stage 1 covers T01 to T03 in source and read-only observation and the T04/T05 plan. No n8n workflow or credential was imported into production and no production container was restarted: the D-STORAGE window runs to 2026-12-07 10:08 KST, and n8n moves to 3.4.4 in W3 (TSK-0042, draft PR #1492, earliest 2026-12-11 17:19 KST). Throwaway `n8nt-` containers ran with no network and were removed. Direct user authorization is the authority; this record is not.

Owner decisions of 2026-12-06 in this chat:

- "Firecrawl는 로컬에 구현된 self-hosted Firecrawl을 사용하도록 한다." — superseded the same day by:
- "클라우드 API 키를 두되, 로컬 self-hosted Firecrawl을 우선하여 사용하도록 한다." The self-hosted gate is always called first with the `n8n` consumer token; a Firecrawl cloud credential may exist and is used only on a fallback branch after a self-hosted availability failure, never after an auth or policy refusal, a target failure, `UNKNOWN_OUTCOME` or 499, never for private content, and only within the free credits.
- Decision K: one Firecrawl free-plan cloud API key, owned by the owner, is shared by all clients; n8n keeps its own local budget counter on the cloud fallback branch for its share of the free allowance, with a margin (`CLOUD_CREDIT_LIMIT` in the `Budget Check` node, counted in Data Table `firecrawl_cloud_usage`); the key enters n8n only as the owner-created credential `hyhome-firecrawl-cloud`.

On 2026-12-09 (KST) the owner entered the v15 package prompt `prompts/docker/09_D-N8N.md` ("이번 입력은 docker/09_D-N8N.md의 업무 범위로 제한한다"). In v15 A is Linux .13 for Hermes and blog-data documents; this Task keeps its letters. Owner answers in this chat:

- Input: "내가 라벨 붙인 메일만 (Recommended)" — only mail the owner labels.
- Reading: "새 readonly credential (Recommended)" — a new Google OAuth2 API credential with `gmail.readonly` on the same Google account and OAuth app, polled by Schedule + HTTP Request instead of the Gmail Trigger.
- Attachments: "처리 안 함 (Recommended)" — never downloaded; the count only.
- Gateway producer: "새 생산자 gmail (Recommended)".
- SMTP: "N8N에 SMTP를 등록했다. 이를 사용할 수 있도록 하고, 테스트 및 발송 실패시 대안을 고려한다.", used for "연구 보고서 이메일 발송" — the research report email delivery (the A n8n email channel of the Hermes handoff) over the registered SMTP, tested with Mailpit, with a fallback for a failed send.
- CI registration: "추가 허용 (Recommended)".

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

###### Stage 2 entry (v15, 2026-12-09): Gmail and research mail (W59)

Findings (read-only, HOME `main` `c63037b6a`, n8n 2.49.7; E05, E06):

- The n8n credential `Gmail account` (`gmailOAuth2`, created 2026-10-31) exists; only an archived template workflow (Gmail Trigger 1) uses it. Its OAuth scopes are fixed by the credential type in both 2.49.7 and 3.4.4: `mail.google.com`, `gmail.modify`, `gmail.compose`, `gmail.labels` and two add-on scopes, so it cannot be least-privilege. The generic `Google OAuth2 API` credential takes an owner-set scope, and `users.messages.list`/`get` accept `gmail.readonly` (a Google restricted scope). Its OAuth status and refresh state are encrypted and were not read.
- `SMTP account` (`smtp`, 2026-12-07) and `mailpit-internal-only` exist. `Hermes Blog Ingestion` is active with `versionId` `a291e3f5…` and `activeVersionId` `10fa35ec…`: the saved draft differs from the published version, recorded for the W3 version-preservation check, not changed.
- n8n saves only error executions today (two Task Runner warm-up errors in the table), so a webhook 201 is visible only in Traefik.
- Gmail Trigger polls; in queue mode timers and pollers run on main (leader only), while executions run on workers. Gmail push needs a Pub/Sub topic, a watch renewed at least every 7 days and `history.list` with a cursor that can expire (404 → full sync). Push is not adopted: labelled mail every 15 minutes needs no Pub/Sub resource.
- The Code runner allows no Node built-in (`NODE_FUNCTION_ALLOW_BUILTIN` empty), so hashing runs in PostgreSQL (`sha256()`) and in the Crypto node.
- The Gateway `ingestion-v1` schema needs `run_id` or `fire_id`; its Attester queue is per producer, so a `gmail` report is never signed or exported and stays for review.

Design (`infra/07-workflow/n8n/workloads/research-mail/`, both `active:false`, no bound credential, no saved execution data):

- Gmail label ingestion: every 15 minutes, labels `hy-ingest-news`, `hy-ingest-devops`, `hy-ingest-business-idea` and `hy-ingest-infrastructure` (the label sets the item kind), `newer_than:2d`, spam and trash excluded, at most 10 messages a run. A message is claimed in the ledger by `SHA-256('gmail:'||id)` before its body is read; Gmail 429/5xx releases it; the normalizer keeps plain text (HTML stripped of script, style and head), the subject and the first public HTTPS URL, rejects over 1 MiB or 32,768 characters, and counts attachments without downloading. The sender must be a single mailbox authenticated by Gmail (Gmail's own first `Authentication-Results`, parsed by clause, with the authserv-id `mx.google.com` and one `dmarc=pass` clause whose `header.from` is the sender's domain, or the account's own `SENT` mail) and is then checked against owner-kept SHA-256 digests in the ledger, then the payload goes to `POST /v1/ingestions` as producer `gmail` with `run_id` and idempotency key from the message hash. Gateway 200/201 `persisted` completes it; 4xx rejects; `RESTORE_HOLD` releases; 5xx, timeout or no answer is `unknown` and never resent automatically.
- Research report email: every 10 minutes the cursor advances past final ledger rows, `GET /v1/deliveries` lists complete reports (503 ends the run), each is claimed once per `(channel, report_id)` or recorded `not_configured` when its job has no enabled destination (no default recipient, no backfill: the owner sets the cursor to the current maximum on enabling). `GET /v1/deliveries/{id}` is called again just before sending and only 200 sends; 404 marks it `not_eligible` until it reappears with a larger `delivery_seq`. The `sending` intent with content and destination digests is written before the SMTP call. Accepted → `sent`; SMTP 5xx → `failed`; a definite failure before the server took the message (connect, DNS, TLS, greeting, login, 4xx) tries the owner-enabled fallback SMTP once, otherwise `deferred` (failed after three attempts); a timeout or a dropped connection after DATA is `unknown`, never resent.
- Research report Telegram (owner "권장안대로", 2026-12-09): the same steps on the same ledger with its own `telegram_channel` cursor and `telegram_destination` chat per job and its own `delivery_read` credential. A Switch sends each report to its job's bot node (news `6eabd835f969`, DevOps `25674fbc0bf3`, business ideas `8d0925bc571d`; each bot credential bound at import); any other job is recorded `failed` with no provider call. Plain text, no attribution, cut by whole lines under 4,096 characters. ok → `sent`; 400/401/403/404 → `failed`; 429 or a failure before the connection → `deferred` (failed after 3 attempts); timeout, 5xx or a dropped connection → `unknown`, never resent. A failure on one channel never touches the other's row.
- `ledger.sql`: schema `research_mail` in a dedicated mng-pg database (owner applies).

Production prerequisites, all after W3 and owner approval: the `gmail.readonly` credential; a Gateway `gmail` ingest credential and `route_producers.ingest` += `gmail`; a Gateway `delivery_read` credential and the schema 7 image (#1357 `26fed33d` or later); the ledger database and its Postgres credential; the SMTP credential (and an optional fallback SMTP); the allowlist, destinations and cursor rows; import, a one-mail and Mailpit test, then activation.

###### Rev 10 restore-generation check (owner "진행한다.", 2026-12-09)

Rev 10 B asks that a restore never resends. Already covered: `RESTORE_HOLD` 503 ends a run before any claim (E21), the detail GET before sending refuses on 404, 503, a dropped connection or a timeout (E23–E27), `sending` and `unknown` rows are never claimed again, reports acknowledged before `activated_at` are `backfill`, and only a `claimed` row older than an hour is taken back. Added: a report already `sent` by email, or `unknown` on Telegram, that a restore renumbers to a larger `delivery_seq` is not claimed again (ledger cases R1, R2; E28). Added (owner prompt item 5): channel `generation` and `enabled` as restore generation and hold, the generation recorded on every ledger row, `Mark Sending` as the fence and late hold (no row means no provider call and the row is left as it is), `Join Message` passing only rows `Mark Sending` moved, an older-generation `claimed` row taken back at once, the drain and reconcile procedure in the README (E30–E33). Independent review of the first fence (E30–E33) then added (E34–E37): the run's generation bound in `Mark Sending`, a claim only while the channel is enabled, a fence (`Fallback Intent`) before the fallback SMTP, a cursor that ignores open rows it will never list again, and a ledger-restore procedure that sets `last_seq` to the Gateway maximum and `activated_at` to now so rows lost by the restore become `backfill` instead of being sent again. The flows stay `active:false`.

###### Rev 10 operator prompt: hold, drain, fence and restore generation (2026-12-09)

Source re-checked against the #1574 merge: the email and Telegram delivery flows keep their hashes and `active=false`; delivery uses the channel-only `delivery_read` credential, one ledger row per `(channel, report_id)`, a cursor and `activated_at` per channel, a detail read just before sending (only 200 proceeds; 404 `not_eligible`; 503 or no answer `deferred`; zero provider calls), and `unknown` after a provider call is never sent again, including on the SMTP fallback. New evidence the prompt asks for is not produced yet and stays NOT_RUN: a hold that blocks every provider call when a restore starts, draining runs already in flight, a fence that stops an earlier run generation from calling a provider again, a restore generation identifier, and an isolated restore with work left just before a credential or provider call showing zero external calls and consistent ledger and cursor per channel; a restore point that lost ledger rows holds sending until provider results are reconciled. Independent review follows that run. The first natural report per channel (provider accepted, delivered, no duplicate) is recorded only after the research and delivery acceptance cards and the operator's approval; 12-11 17:19 KST is the earliest reported W3 time and does not activate anything by itself.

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
| E05 | AC-0060 | W59 | observation | HOME `main` `c63037b6a`, n8n 2.49.7, 2026-12-09 | psql read-only on the n8n database (no `data` column) | `credentials_entity` id, name, type, timestamps; `workflow_entity` active, `versionId`, `activeVersionId`, node types; `execution_entity` count | 0 | PASS | `Gmail account` `gmailOAuth2` used only by an archived template; `SMTP account` and `mailpit-internal-only` present; `Hermes Blog Ingestion` `versionId` ≠ `activeVersionId`; only error executions saved | true | - |
| E06 | AC-0060 | W59 | observation | Official pages fetched 2026-12-09 (Gmail Trigger, Gmail node, Google credentials, queue mode, `users.watch`, push, `history.list`, scopes); `n8nio/n8n:2.49.7` and `3.4.4` (`239af82b…`) with no network | web fetch; `grep` of the installed `n8n-nodes-base` | credential scopes, node versions, Postgres `queryReplacement` handling, runner built-ins | 0 | PASS | `gmailOAuth2` scopes fixed and include `mail.google.com`; `googleOAuth2Api` scope owner-set; Gmail Trigger 1–1.4; Postgres 2.8+ binds one value per expression; no Node built-in in the Code runner | true | - |
| E07 | AC-0060 | W59 | automated | Branch `feat/d-n8n-research-mail`, tests written with the workflows | Python 3.12 (.venv) unittest, node | `python -m unittest tests.validation.test_n8n_research_mail` | 1 | FAIL | `connect ECONNREFUSED 10.0.0.1:587` was read as an SMTP 5xx (the port matched the reply-code pattern) | true | - |
| E08 | AC-0060 | W59 | automated | Same branch; `postgres:18.7-alpine`, `hy-home/blog-ingestion-verify:26fed33d…`, `n8nio/n8n:3.4.4@sha256:239af82b…`, all `--network none` | Python 3.12 (.venv) unittest, docker | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_n8n_research_mail.LedgerSql tests.validation.test_n8n_research_mail.GatewayContract tests.validation.test_n8n_research_mail.IsolatedImport` | 1 | FAIL | Ledger SQL and import passed; the Gateway refused the payload 400 `INVALID_REQUEST`: no `run_id` (schema `anyOf run_id/fire_id`, seen with the image's own validator) | true | - |
| E09 | AC-0060 | W59 | automated | Same branch after the fixes: an SMTP reply code must open the message or follow ": " and be followed by a space or '-'; `run_id` = `gmail-` + 32 hex of the message hash | Python 3.12 (.venv) unittest, node | `python -m unittest tests.validation.test_n8n_research_mail` | 0 | PASS | 15 tests OK, 3 integration classes skipped without the variable (NOT_RUN there): fixed origins, 20 s timeouts, no redirect or retry, bound SQL values, Gateway call only after the sender screen and the source hash, provider call only after the intent, fallback only after the primary; label queries, the 10-message cap, the normalizer (HTML, URL filter, limits, no sender in failures), payload, Gateway classes, the send decision and escaping, SMTP classes and `pairedItem` matching | true | E07 |
| E10 | AC-0060 | W59 | automated | Same branch; `postgres:18.7-alpine`, `hy-home/blog-ingestion-verify:26fed33d…`, `n8nio/n8n:3.4.4@sha256:239af82b…`, all `--network none`, removed after | Python 3.12 (.venv) unittest, docker | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_n8n_research_mail.LedgerSql tests.validation.test_n8n_research_mail.GatewayContract tests.validation.test_n8n_research_mail.IsolatedImport` | 0 | PASS | The workflow SQL on `ledger.sql`: claim once, release and reclaim, sender allow and reject, stale-state guards, `not_configured`, deferral holds the cursor, `sending` never reclaimed, `not_eligible` back with a larger sequence. The Gateway takes the payload as producer `gmail` (201 `persisted`, then 200 `duplicate`, same ID). Both flows import inactive with 17 and 20 nodes. No container left | true | E08 |
| E11 | AC-0060 | W59 | automated | Same branch | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_github_workflow_contract tests.lib.test_surface_ownership` | 0 | PASS | 72 tests OK: the module is in the Compose baseline leaf, its three integration classes are optional runtime skips (34) and the changed-path selector routes the test and the workload folder | true | - |
| E12 | AC-0060 | W59 | automated | Branch after `b7f9973d5`: the automated security review of the push found a forgeable sender (a display name carrying a second, quoted address picked by the parser; no sender authentication); new cases written first | Python 3.12 (.venv) unittest, node | `python -m unittest tests.validation.test_n8n_research_mail` | 1 | FAIL | Witnessed RED: `test_normalize_failures` errored, the forged sender reached the screen | true | - |
| E13 | AC-0060 | W59 | automated | Same branch after the fix: one `@` in From, and Gmail's first `Authentication-Results` (from `mx.google.com`) must show `dmarc=pass` with `header.from` equal to the sender domain, unless the account sent the message itself (label `SENT`) | Python 3.12 (.venv) unittest, node | `python -m unittest tests.validation.test_n8n_research_mail` | 0 | PASS | 16 tests OK (3 integration classes skipped); with `HYHOME_INTEGRATION=1` the Gateway contract and the n8n 3.4.4 import pass again | true | E12 |
| E14 | AC-0060 | W59 | automated | Branch after `146e3492d`: the second automated security review found the DMARC check matched `dmarc=pass` and `header.from` anywhere in the header (a comment or another clause could satisfy it); new cases written first | Python 3.12 (.venv) unittest, node | `python -m unittest tests.validation.test_n8n_research_mail` | 1 | FAIL | Witnessed RED: `test_normalize_failures` errored on the forged clauses | true | - |
| E15 | AC-0060 | W59 | automated | Same branch after the fix: comments removed, `;` clauses, the authserv-id exactly `mx.google.com`, exactly one `dmarc` clause that passes with its own `header.from` equal to the sender domain | Python 3.12 (.venv) unittest, node | `python -m unittest tests.validation.test_n8n_research_mail` | 0 | PASS | 16 tests OK (3 integration classes skipped); with `HYHOME_INTEGRATION=1` the Gateway contract passes again | true | E14 |
| E16 | AC-0060 | W59 | automated | Hosted CI run 48194363416 on `b7f9973d5` (`candidate-core`) | GitHub Actions, `run-ci-gate.py --profile changed` | `python -m unittest tests.validation.test_p03_runner_consumers` | 1 | FAIL | `test_every_public_code_node_uses_no_environment_or_module_import` pins the public Code-node workflows; the two new workflows were not in the set | true | - |
| E17 | AC-0060 | W59 | automated | Same branch with the two workflows added to the reviewed set (owner: "추가 허용 (Recommended)") | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_p03_runner_consumers` | 0 | PASS | Both workflows pass the rule (no `$env`, `process.env`, `require` or import); with the runner boundaries, workflow contract and ownership suites 119 tests OK | true | E16 |
| E18 | AC-0060 | W59 | automated | Branch `feat/d-n8n-research-telegram` from `83ad36b3a` (owner: "권장안대로" for Telegram as a follow-up on the same ledger) | Python 3.12 (.venv) unittest, node | `python -m unittest tests.validation.test_n8n_research_mail` | 0 | PASS | 19 tests OK (3 integration classes skipped): each job bot reachable only from its Route Job output after the intent, plain text (no `parse_mode`), no attribution, no `email` table in the Telegram SQL; Telegram classes (sent, 400/403 refused, 429 and connect deferred then failed at 3, timeout/5xx unknown), `pairedItem` within the job, `No Bot`, the 4,096-character cut by whole lines. Tests written with the flow; no RED is claimed | true | - |
| E19 | AC-0060 | W59 | automated | Same branch; the E10 images, `--network none`, removed after | Python 3.12 (.venv) unittest, docker | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_n8n_research_mail.LedgerSql tests.validation.test_n8n_research_mail.GatewayContract tests.validation.test_n8n_research_mail.IsolatedImport` | 0 | PASS | Telegram SQL on `ledger.sql`: a report already `sent` by email is claimed on Telegram, the intent returns the job and chat, `unknown` is never reclaimed, the Telegram cursor moves on its own (email `sent`, Telegram `unknown`); the Gateway contract passes; all three flows import inactive. With the P03, workflow contract and ownership suites OK | true | - |
| E20 | AC-0060 | W59 | observation | `main` `ce993b1ce` | isolated live run: `--internal` network; `n8nio/n8n:3.4.4@sha256:239af82b…` (`n8n start` once to seed the deployment key, then `import:credentials`, `import:workflow`, `execute` of a test copy with a Manual Start node and test credentials bound), `postgres:18.7-alpine` ledger, `hy-home/blog-ingestion-verify:26fed33d…` on snapshot `62443c72` (72 deliveries), two `axllent/mailpit:v1.34.1` SMTP servers, a fake Telegram API; scratch harness `e2e_delivery.py` (session scratchpad, not committed: it needs this host's backup snapshot) | 9 scenarios: hold, normal, not_configured, Telegram, duplicate, restore, failure, unknown, fallback | 1 | FAIL | Two defects: a restored Gateway renumbers every delivery, so all 66 unsent historical reports came back above the cursor and were sent (backfill); n8n's Telegram node sends `parse_mode: Markdown` when it is empty, so a title with `_` or `*` would be refused | true | - |
| E21 | AC-0060 | W59 | observation | Branch `fix/research-mail-backfill-telegram-html`: channel `activated_at`, claim state `backfill` for a report acknowledged before it, Telegram `parse_mode` HTML with escaped text | isolated live run: `--internal` network; `n8nio/n8n:3.4.4@sha256:239af82b…` (`n8n start` once to seed the deployment key, then `import:credentials`, `import:workflow`, `execute` of a test copy with a Manual Start node and test credentials bound), `postgres:18.7-alpine` ledger, `hy-home/blog-ingestion-verify:26fed33d…` on snapshot `62443c72` (72 deliveries), two `axllent/mailpit:v1.34.1` SMTP servers, a fake Telegram API; scratch harness `e2e_delivery.py` (session scratchpad, not committed: it needs this host's backup snapshot) | 9 scenarios: hold, normal, not_configured, Telegram, duplicate, restore, failure, unknown, fallback | 0 | PASS | Hold: no call, no row. Normal: 4 emails in Mailpit (DevOps not_configured), 6 Telegram calls through the three job bots, HTML. Duplicate rerun: 0 new calls. Restore with every delivery renumbered: 0 resends, 20 old reports backfill. Primary SMTP down and Telegram 500: email deferred, Telegram unknown, independent. Unknown rerun: 0 calls. Fallback enabled: 4 emails through the fallback SMTP. No container left; no contact outside the internal network | true | E20 |
| E22 | AC-0060 | W59 | automated | Same branch | Python 3.12 (.venv) unittest, node, docker | `python -m unittest tests.validation.test_n8n_research_mail`; `HYHOME_INTEGRATION=1 … LedgerSql` | 0 | PASS | 19 tests OK (3 integration classes skipped) plus LedgerSql: HTML mode and escaping, `acknowledged_at` carried to the claim, `backfill` for a report acknowledged before activation; P03, workflow contract and ownership suites OK | true | - |
| E23 | AC-0060 | W59 | observation | `main` `e61dccab2` (owner approval of the boundary run, 2026-12-09: "권장안대로") | isolated live run on an `--internal` network: the E20 images, plus a proxy (`python:3.15.2-alpine@sha256:0f9552bb…`) holding the Gateway name that forwards to the schema 7 Gateway except `GET /v1/deliveries/{id}`, which it answers per case; scratch harness `e2e_boundary.py` (session scratchpad, not committed) | 4 cases after the list and before sending: 404, 503 `RESTORE_HOLD`, dropped connection, 30 s delay against the 20 s node timeout; each from a fresh ledger | 1 | FAIL | 404 → `not_eligible` and 503 → `deferred` with 0 provider calls; a dropped connection or a timeout also made 0 provider calls but aborted the n8n run and left the rows `claimed`: `neverError` covers HTTP statuses only | true | - |
| E24 | AC-0060 | W59 | observation | Branch `fix/research-mail-network-errors`: every HTTP node `onError: continueRegularOutput` | isolated live run on an `--internal` network: the E20 images, plus a proxy (`python:3.15.2-alpine@sha256:0f9552bb…`) holding the Gateway name that forwards to the schema 7 Gateway except `GET /v1/deliveries/{id}`, which it answers per case; scratch harness `e2e_boundary.py` (session scratchpad, not committed) | 4 cases after the list and before sending: 404, 503 `RESTORE_HOLD`, dropped connection, 30 s delay against the 20 s node timeout; each from a fresh ledger | 0 | PASS | All four cases: 0 SMTP and 0 Telegram calls on both channels, 10 rechecks; 404 → `not_eligible:gateway_404`; 503 → `deferred:recheck_503`; dropped connection and timeout → `deferred:recheck_no_response`; runs exit 0; no container left | true | E23 |
| E25 | AC-0060 | W59 | automated | Same branch, new contract assertion before the flow change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_n8n_research_mail` | 1 | FAIL | Witnessed RED: the HTTP contract test fails while any HTTP node lacks `continueRegularOutput` | true | - |
| E26 | AC-0060 | W59 | automated | Same branch after regenerating the three flows | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_n8n_research_mail` | 0 | PASS | All tests OK (3 integration classes skipped without the variable); the Gmail flow's Gateway call now records a network failure as `unknown` instead of leaving `admitted` | true | E25 |
| E27 | AC-0060 | W59 | automated | Same branch; `postgres:18.7-alpine`, `--network none` (blog-data question, 2026-12-09: is a row left `claimed` by a dead run processed again) | Python 3.12 (.venv) unittest, docker | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_n8n_research_mail.LedgerSql` | 0 | PASS | A claim older than an hour is claimed again by the next run; a claim under an hour old is not taken twice; open claims hold the cursor below the lowest one, so the report is listed again | true | - |
| E28 | AC-0060 | W59 | automated | Branch `feat/rev10-schema7-and-restore-checks` from `main` `827fb39f9`; `postgres:18.7-alpine` throwaway container (Rev 10 B: renumbered sent or unknown report) | Python 3.12 (.venv) unittest, docker | `HYHOME_INTEGRATION=1 python3 -m unittest tests.validation.test_n8n_research_mail.LedgerSql` | 0 | PASS | R1 and R2 return no row: the sent and the unknown report are not claimed again after the renumbering; all earlier ledger cases still pass | true | - |
| E29 | AC-0060 | W59 | observation | Running n8n on A, database `n8n` on `mng-pg`, one `BEGIN READ ONLY` transaction rolled back, 2026-12-09 (owner prompt item 1: news automation inventory) | psql (container) | `SELECT id, name, active, trigger node types, send node types, credential aliases FROM workflow_entity` | 0 | PASS | 12 workflows: 2 active (`HermesBlogIngest` webhook, `TaskRunnerWarmUp` schedule), 10 inactive templates and drafts; no news automation and no Telegram node exist, so no row qualifies for the migration table; the research-mail flows are not imported. Credential aliases were read, never values | true | - |
| E30 | AC-0060 | W59 | automated | Branch `docs/rev10-item2-item1` from `e545b7f8e`; `postgres:18.7-alpine` throwaway container, `--network none` (owner prompt item 5: hold, drain, fence, restore generation) | Python 3.12 (.venv) unittest, node, docker | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_n8n_research_mail.Contract tests.validation.test_n8n_research_mail.RestoreFenceSql` | 0 | PASS | Static: both `Mark Sending` queries carry `c.enabled` and `l.generation = c.generation`, both `Claim Delivery` queries record and refresh the generation, no provider node is reachable when `Mark Sending` is removed from the graph, `Join Message` drops any item that is not a moved row, the README carries the exact reconcile statement. Postgres: (a) held channel, `Mark Sending` returns no row, row stays `claimed`, cursor does not move; (b) claimed under gen 1, bump to gen 2 with `enabled=true`, `Mark Sending` returns no row, re-claim refreshes to gen 2 and then sends; (c) a gen 1 `sending` row is not claimed again, the reconcile turns it `unknown`, a second reconcile and a late `Record Send` change nothing; (d) the email hold and bump leave the Telegram row, generation and cursor as they were; re-running `ledger.sql` on a ledger without the columns adds 3 columns and 3 checks | true | - |
| E31 | AC-0060 | W59 | observation | Same branch; `--internal` Docker network: `n8nio/n8n:3.4.4@sha256:239af82b…`, `postgres:18.7-alpine`, Gateway verify image `26fed33d…` on the nightly snapshot copy (schema 7, 72 deliveries), two Mailpit `v1.34.1`, a mock Telegram API; synthetic tokens; no external provider | scratch harness `e2e_restore_fence.py` (copy of the E20 harness): real flows imported into n8n and run with `n8n execute`; a harness trigger in the throwaway ledger applies the operator statement the moment the last claim of a channel is written, so it lands after every claim and before any `Mark Sending` of the same execution | `python3 e2e_restore_fence.py` | 0 | PASS | S1 hold + gen 2 after the claims: provider calls 0 email, 0 Telegram, rows stay `claimed` gen 1, cursors unmoved, a further run does nothing; S2 `enabled=true` with gen 2 (older generation): calls 0/0, rows `claimed` gen 1; S2b the next runs re-claim them under gen 2 and send each report once (4 mails, 6 Telegram), cursor advances; S3 only email held: 0 mails while Telegram sends 6 under gen 1, email rows and cursor untouched; S4 gen 1 `sending` rows (one per channel) are not claimed or sent again after a resume without reconcile; S4b the reconcile turns exactly those 2 rows `unknown`, no further call; S5 a ledger without records and a held channel: 0 calls, 0 rows. 8 scenarios PASS, no container left | true | - |
| E32 | AC-0060 | W59 | automated | Same branch after regenerating the two delivery flows from the generator (the Gmail flow regenerated byte for byte: SHA-256 `8bf29aef…` unchanged) | Python 3.12 (.venv) unittest, docker, ruff | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_n8n_research_mail`; `ruff check`; `ruff format --check` | 0 | PASS | 27 tests OK in 217 s (all integration classes: LedgerSql, RestoreFenceSql, GatewayContract, IsolatedImport into n8n 3.4.4 with both delivery flows and the Gmail flow still `active:false`); ruff check clean, ruff format unchanged. Hashes: `research-email-delivery.json` `d0013489…`, `research-telegram-delivery.json` `aa466c26…`, `ledger.sql` `86b49445…` | true | - |
| E33 | AC-0060 | W59 | observation | Same branch | scope statement | what E30 and E31 simulate | 0 | PASS | Simulated, not real: the operator statement is applied by a trigger at the chosen instant instead of by a person; a `sending` row is set by an SQL update instead of by killing an execution between `Mark Sending` and the provider (`n8n execute` cannot be paused there). Real: the flow JSON, n8n 3.4.4, the Postgres node, the Gateway reads and the two mock providers. NOT_RUN: a hold set between `Mark Sending` and the provider call (that call cannot be recalled; the README drain step waits for it), a ledger DB restored from a real backup, the independent review of a real restore, production import or activation, any real provider | true | - |
| E34 | AC-0060 | W59 | automated | Branch `docs/rev10-item2-item1` after `26cdd5708`; independent review findings HIGH-1, MEDIUM-1 to 3, LOW-1, LOW-3; `postgres:18.7-alpine` throwaway container, `--network none` | Python 3.12 (.venv) unittest, node, docker | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_n8n_research_mail.Contract tests.validation.test_n8n_research_mail.DeliveryLogic tests.validation.test_n8n_research_mail.LedgerSql tests.validation.test_n8n_research_mail.RestoreFenceSql` | 0 | PASS | Static: `Mark Sending` binds the run's generation (`l.generation = $3::bigint`) besides the channel's, `Claim Delivery` inserts only from an enabled channel and returns the generation, `Advance Cursor` counts only open rows ahead of `last_seq`, `Fallback Intent` carries the state, enabled and generation predicates and is a cut point (Send Email (Fallback) is unreachable without it), `Join Fallback` passes only the rows it answered for, the README holds the exact hold, reset, reconcile and close statements. Postgres: a held channel claims nothing; a run of generation 1 gets no row from `Mark Sending` after another run re-claimed the row under generation 2, the generation 2 run does; the fallback guard returns no row for another run generation, a held channel, a moved-on channel or a row that is not `sending`, and leaves the row; an open row behind the cursor no longer freezes it (12 to 20) while one ahead still holds it (29); the close statement shuts only the unreachable old-generation row and a listable `deferred` row stays re-claimable; ledger restore with lost rows: control claims a lost report again, after hold, generation `GREATEST(…)+1` and the cursor reset the same reports are `backfill`, `Mark Sending` returns no row and a later report is claimed; the second `ledger.sql` run leaves 3 columns and 3 CHECKs, an older ledger gains them | true | - |
| E35 | AC-0060 | W59 | observation | Same branch; the E31 isolated network and images; synthetic tokens; no external provider | scratch harness `e2e_restore_fence.py` (real flows in n8n 3.4.4, `n8n execute`; a trigger in the throwaway ledger applies the operator statement at the chosen instant, now also when a row first becomes `sending`) | `python3 e2e_restore_fence.py` | 0 | PASS | 11 scenarios PASS, no container left. S1 to S5 as in E31 with the changed flows (provider calls 0/0 under a late hold and under an older generation; the same reports then sent once under generation 2; email hold leaves Telegram sending; old `sending` rows reconciled to `unknown`; a held empty ledger sends nothing). S6a control: rows lost, no restore statement, the same 4 mails and 6 Telegram messages are sent again (8, 12). S6b the README hold, generation and cursor statements (`last_seq` = Gateway maximum, `activated_at` = now): 0 calls while held and 0 after resume (the cursor is past every listed report, so no row is claimed; the backfill claim is covered by E34). S7a control: primary SMTP down, fallback enabled: 4 mails through `Fallback Intent` and the fallback SMTP, once each. S7b generation bumped when the first row became `sending`: the other rows are blocked at `Mark Sending` (left `claimed` generation 1), the first reaches no fallback SMTP (0 fallback mail) and stays `sending` | true | - |
| E36 | AC-0060 | W59 | automated | Same branch after regenerating the two delivery flows from the generator (the Gmail flow byte for byte: SHA-256 `8bf29aef…` unchanged); README 1.5.0 | Python 3.12 (.venv) unittest, docker, ruff | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_n8n_research_mail`; `ruff check`; `ruff format --check` | 0 | PASS | 30 tests OK in 279 s (all integration classes: LedgerSql, RestoreFenceSql, GatewayContract, IsolatedImport into n8n 3.4.4 with all three flows still `active:false`, the email flow now 22 nodes); ruff check clean, ruff format unchanged. Hashes: `research-email-delivery.json` `2aa4830f…`, `research-telegram-delivery.json` `9ebcec1c…`, `ledger.sql` `86b49445…` unchanged | true | - |
| E37 | AC-0060 | W59 | observation | Same branch | scope statement | what E34 and E35 simulate | 0 | PASS | Simulated, not real: the operator statement is applied by a trigger at the chosen instant; a `sending` row in S4 is set by an SQL update (`n8n execute` cannot be paused after `Mark Sending`); a lost-rows ledger restore is a `DELETE` of the rows, not a restore from a backup. Real: the flow JSON, n8n 3.4.4, the Postgres node, the Gateway reads, both mock providers and both SMTP servers. NOT_RUN: a hold set after the provider call has started (the call cannot be recalled; the README drain step waits for it), a ledger restored from a real backup, the independent review of a real restore, production import or activation, any real provider. Residual risk: with a restore that lowers Gateway `delivery_seq` below ledger rows, `Advance Cursor` can still move the cursor to the ledger maximum; the reset statement sets `last_seq` but a later advance reads the ledger | true | - |

##### Resolution Links

None: no earlier non-PASS row.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0050 | accept | accepted | E01,E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0060 | accept | pending | E05,E06,E09,E10,E11,E13,E15,E17,E18,E19,E21,E22,E24,E26,E27,E28,E29,E30,E31,E32,E33,E34,E35,E36,E37 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

- Merge #1508 after W3 (n8n 3.4.4) with owner approval, then recreate `n8n` and `n8n-worker` at the merged SHA.
- The owner prerequisites in the acceptance plan.
- Stage 2: registration, the acceptance matrix, Firecrawl crawl and map with bounded polling, the Assistant gap.
- 2026-12-06: the owner accepted AC-0050; stage 2 follows W3 as listed above.
- AC-0060 (W59): owner acceptance of the inactive candidates. Real Gmail OAuth, a labelled test mail, filter refusal, duplicate suppression, the durable receipt, recovery after a restart, Mailpit and SMTP delivery and the Hermes webhook regression are NOT_RUN until W3 and the owner's credentials (the production prerequisites in the stage 2 entry).

#### Handoff

##### Promotion Receipt

Draft PR #1508: n8n Compose wiring, the `search-tools` workload (four flows, binding, README) and `tests/validation/test_n8n_search_tools.py`. W59: the `research-mail` workload (two inactive flows, `ledger.sql`, README) and `tests/validation/test_n8n_research_mail.py`.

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
