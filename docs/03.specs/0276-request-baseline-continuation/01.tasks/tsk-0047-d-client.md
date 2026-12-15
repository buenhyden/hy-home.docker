---
title: "D-CLIENT Windows Client Task"
version: "0.10.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0047"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-06"
---

# D-CLIENT Windows Client Task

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

Own AC-0051 and W50 in the [Spec](../spec.md) and [Plan](../plan.md): stage 1 of the v13 `docker/10_D-CLIENT` prompt for the Windows Hermes and OpenClaw clients. Own AC-0062 and W61: stage 2, the v18 `docker/11_D-CLIENT` prompt (single provider policy, current client evidence, the Windows recovery work order).

##### Inputs and Authority

On 2026-12-06 (KST) the owner entered the v13 package prompt `prompts/docker/10_D-CLIENT.md` in this chat. That prompt names Windows .22 A and Linux .13 B; this repository uses the opposite letters, so rows are matched by `host_identity`. The current clients are `CL-HERMES-B` and `CL-OPENCLAW-B`; `CL-HERMES-A` is the Linux history; the Wiki principal `client-hermes-a` and its credential reference stay. Stage 1 is source, read-only observation and the Windows work order. No container restart, no request to a gate and no paid or free-credit provider call ran. Direct user authorization is the authority; this record is not.

Owner decisions in this chat on 2026-12-06, in order:

1. Tavily, Parallel and Exa may be used only within their free credits; no paid usage.
2. Exa joins step 3 after Tavily (option 가): step 3 calls Tavily basic first; when Tavily's free-credit guard stops it (local budget reached, or Tavily refuses with no credit), step 3 calls Exa within its free credit. This amends the order in the v13 reference `RESEARCH_FALLBACK.md` ("SearXNG → 독립 DDG를 사용하는 자체 호스팅 Firecrawl → Tavily Basic → Parallel Basic", Exa only as comparison history, Q10).
3. Firecrawl, first "self-hosted only", was revised the same day and the revision supersedes it: a Firecrawl cloud key may sit on the client, the self-hosted gate is always tried first, and the cloud is a free-credit fallback for availability failures only.
4. (K) Firecrawl cloud uses one free-plan API key owned by the owner and shared by all clients (Hermes, OpenClaw, n8n, agents), held in each client's own secret store; each client keeps its own local budget counter so the sum stays inside the free allowance.
5. (L) Real-call acceptance for the fallback providers is exactly one real call per provider (Firecrawl cloud, Tavily, Exa, Parallel), each within its free credit, proving connection, authentication and credit reporting only; every other fallback case is proven by offline stub tests.
6. Owner statement: `FIRECRAWL_API_KEY`, `TAVILY_API_KEY`, `EXA_API_KEY` and `PARALLEL_API_KEY` are set in the Linux `.env` of this repository and the same way on the Windows Hermes host (values not read). No tracked Compose file or script references these names (`git grep`, 2026-12-06), so no Linux service consumes them and the gate never calls the cloud (POL-0113-R3/R6); they are also not in `.env.example` or the secret catalog.
7. Decisions under the owner's standing instruction (2026-12-06): the free-credit guard stops at 80 % of each provider's free allowance; the shared Firecrawl cloud key is split Hermes 400, OpenClaw 200, n8n 150 and the agents pooled 50 credits a month (800 of 1,000, the 80 % line), each client's budget file `limit` set to its share.
8. Owner statement (2026-12-06): the Linux Hermes leftovers `~/backups/metrics/hermes_research.prom` and `~/.config/systemd/user/hermes-gateway.service.d/` were deleted with a user `daemon-reload`; both were confirmed absent.

Stage 2 authority: on 2026-12-10 (KST) the owner entered the v18 package prompt `prompts/docker/11_D-CLIENT.md` in this chat, after the eleven earlier prompts (00 to 10) were completed and merged. The v18 owner decision Q-02 (2026-12-09) supersedes decision 7 here: the guard stops at **90 %** of each verified recurring free allowance (not 80 %), paid usage stays forbidden, cloud Firecrawl and Exa are in the order, and the Firecrawl split 400/200/150/50 is kept with the extra 100 credits unallocated. This Task holds the policy (D-CLIENT owns provider order, amounts and request budgets); D-AGENT implements the helper, D-N8N the n8n adapter. Windows .22 work runs only through the Hermes agent and the owner.

#### Execution Log

##### Work Performed

###### T01 ledger reconciliation (interface-policy.json)

- `crawl4ai-api` and `firecrawl-api` consumers said "Hermes on A (CL-HERMES-A)"; now "Hermes on B (native Windows, CL-HERMES-B)".
- `searxng-api` consumers now name the Basic users (`openclaw`, `hermes`) instead of "Hermes on A after D-SEARX-H01".
- `blog-attestation` and `blog-attestation-read` named "Hermes plugin on server A"; their real caller is the Linux attester (`hermes-attester.timer`, publisher `attest-queue`), which keeps its host-A allowlist.
- `CL-HERMES-B` is no longer "installation in progress": OTLP, SearXNG and Crawl4AI uses are `VERIFIED` with evidence (E01, E02, TSK-0043 E07). Firecrawl stays `NOT_RUN`: the 04:19 UTC authenticated scrape passed auth but the client closed at 20 s (TSK-0036 E27), and the retest is 2026-12-07 05:00–05:10 UTC after the gate fix (#1499) is applied.
- `HERMES-MOVE-H01` status names what is left.
- FL-23 already matched and is unchanged.

###### HERMES-MOVE-H01 Linux leftovers

- **Webhook allowlist keeps `HOST_LAN_BIND_IP/32`.** Observed: No Hermes, Publisher or outbox on A (TSK-0036 E07); 0 webhook POSTs since Traefik started 2026-12-06 02:39 UTC (E03). Action: Draft PR #1506; Traefik watches the file, so merging is the live change and needs owner approval.
- **Loopback publications 8890, 4320, 11235.** Observed: Removed in source (TSK-0036, #1501). Action: Live after 2026-12-07 10:08 KST.
- **`~/backups/metrics/hermes_research.prom`.** Observed: 2,690 B, last written 2026-12-04 07:15 KST (E03). Action: deleted by the owner 2026-12-06, confirmed absent (decision 8).
- **`~/.config/systemd/user/hermes-gateway.service.d/umask.conf`.** Observed: drop-in with no unit (E03). Action: deleted by the owner 2026-12-06 with a user `daemon-reload`, confirmed absent (decision 8).

###### Where the fallback logic lives

Not in this repository. The repository holds the research-report plugin (`infra/07-workflow/n8n/workloads/hermes-blog-ingestion/hermes-plugin/`) and the publisher, whose Crawl4AI path uses the gate with profile `static` and a 60 s client timeout (`publisher/source_collection.py:28-32`). Public search (SearXNG through the local proxy 8889, Firecrawl, Tavily, Exa, Parallel) is the Hermes core web-search configuration on Windows .22. The order, guards and tests below are therefore a work order for that installation.

###### Free-credit terms (official pages, checked 2026-12-06)

| Provider | Free allowance | Unit cost used by the guard | When exhausted | Must stay off |
| --- | --- | --- | --- | --- |
| Tavily | 1,000 credits a month, no card ([docs](https://docs.tavily.com/documentation/api-credits)) | basic search 1 credit | refused by the API | pay-as-you-go ($0.008/credit) |
| Exa | Starter: $10 a month, reset on the 1st, plus a one-time $10 onboarding bonus, no payment method ([pricing](https://exa.ai/docs/reference/pricing), [billing](https://exa.ai/docs/reference/billing)) | `/search` lite or instant $4/1k, auto or fast $7/1k | `402 Payment Required`; a per-key budget also returns 402 | auto recharge; set a per-key budget |
| Parallel | $5 a month for an organization with a card on file ([blog](https://parallel.ai/blog/free-tier-parallel)) | Search basic $5/1k ($0.005) | **usage above $5 is billed to the card** | the local guard is the only stop |
| Firecrawl cloud | Free plan: 1,000 credits a month, no card ([billing](https://docs.firecrawl.dev/billing)) | scrape 1 credit/page; search 2 credits/10 results; map 1 credit; crawl 1 credit/page | `402`; a per-key spend limit also returns 402 | paid plan; crawl without a page `limit` |

###### Windows work order (Hermes core and the owner)

1. Keys (owner statement 6): verify without printing that Hermes and OpenClaw read the four fallback keys from their own secret store, that only the fallback path can use them, and that the free-credit guards and per-client budget counters are configured; nothing is delivered.
2. Inventory on .22, as the non-elevated run account: executables and versions of Hermes and OpenClaw, `HERMES_HOME` (or `%LOCALAPPDATA%\hermes`), plugin path, active search tools, how each starts after logon and restart, and the secret references (names only).
3. Trust: Python and Node each verify the HOME root CA (SHA-256 `25:32:26:DD:…:C1:F7:BF:FA`) from `C:\ProgramData\hy-home\rootCA.pem`; no `verify=False`; no credentials in base URLs; NRPT resolves `*.hy.home.arpa` to 192.168.0.13.
4. Base URLs set explicitly: SearXNG through the local proxy `127.0.0.1:8889` (user `hermes`) to `https://searxng.hy.home.arpa`; Firecrawl self-hosted `https://firecrawl.hy.home.arpa` (never empty: an empty base defaults to the cloud); Firecrawl cloud `https://api.firecrawl.dev` only inside the fallback path; Crawl4AI `https://crawl4ai.hy.home.arpa/crawl`. Remove any `127.0.0.1:8890` or other Linux loopback address.
5. Timeouts above the gate deadlines: Firecrawl search 12, scrape 75 (client ≥ 80), map 35, crawl 15, status 10 s; Crawl4AI static 30 (≥ 35), render 45 (≥ 50) s; the whole public search stays inside 50 s (15/10/10/10 s per step plus 5 s control) and a step that cannot finish in the remaining time does not start.
6. No automatic retry: one logical call per step; no SDK or transport retry; a 499 or `UNKNOWN_OUTCOME` is reconciled by diagnostic id, not resent; honour `Retry-After`.
7. Fallback order (owner-amended 2026-12-06), parallel racing forbidden, private Wiki queries, internal URLs, paths, source text and secrets never leave at any step:
   - Step 1 SearXNG. `SUCCEEDED` or `NO_RESULTS` ends; `PARTIAL_SUCCESS` keeps its results; 401, 403, challenge, policy, input or payment errors stop the task.
   - Step 2a self-hosted Firecrawl search (its independent DuckDuckGo engine). DuckDuckGo is the engine inside 2a, not a separate call, so it sits before 2b.
   - Step 2b Firecrawl cloud, free credit only, only when 2a failed for availability: connect failure, timeout before headers, 5xx or 503 `SERVICE_UNAVAILABLE`, a gate local-policy refusal meaning "not available now"; optionally an upstream challenge or block class. Never after an auth failure, a consumer-policy refusal, a malformed request or for private content. A 2a 499 or `UNKNOWN_OUTCOME` does not go to the cloud by default (the job may have run); only for idempotent search or scrape and with the owner accepting the duplicate cost. The gate itself never calls the cloud (POL-0113-R3/R6); the cloud key lives only on the client.
   - Step 3 Tavily basic (free credit); when Tavily's guard stops it, Exa within its free credit. At most one external step-3 call per query; a Tavily no-credit refusal is not billed and counts as a guard stop.
   - Step 4 Parallel Search basic, at most 1 call, free credit only.
   - After recovery, a new query starts again at step 1.
8. Free-credit guard, one per provider (Tavily, Exa, Parallel, Firecrawl cloud), in the existing single cost ledger, never a second one:
   - Reserve before the call; stop at 80 % of the free allowance (decision 7); state `RESERVED`, `CONFIRMED` or `UNKNOWN`; a lost response stays reserved.
   - Refuse and mark the provider exhausted for the month on 402, "payment required", "credit exhausted" or "plan exceeded"; never upgrade a plan, enable pay-as-you-go or auto recharge.
   - Firecrawl cloud budget split of the shared free key (decided, decision 7): Hermes 400, OpenClaw 200, n8n 150, agents pooled 50 of 800 (80 % of 1,000 credits a month); each client stops at its own share and all stop on a 402. The agent helper's in-share margin is hard-coded at 10 % (`BUDGET_MARGIN`, `scripts/lib/ops/agent_service_call.py:76`); stage 2 aligns it so the 80 % margin is applied once.
   - Parallel bills above $5 automatically: the local guard is the only stop, so its counter includes usage from other clients of the same organization and the month already spent on Linux.
   - Record each call: provider, step, credits or USD, provider request id, result class; never the query text or a secret.
   - A missing key or an unverifiable balance makes that step `NOT_READY`; the self-hosted steps still run.
   - Keyless fallbacks off: `web.keyless_fallback=false`, `web.keyless_rescue=false` or the installed equivalent; no provider auto-detection, managed search or anonymous route that could send a fifth request.
9. Firecrawl host guard: requests go only to `firecrawl.hy.home.arpa` or, through step 2b, `api.firecrawl.dev`; any other Firecrawl host is refused before sending.
10. Stub tests (offline, no provider call), each asserting the exact calls made:
    - step 1 OK → 0 further calls; step 1 transient and 2a OK → 0 cloud, 0 paid-tier calls;
    - 2a connect failure → one 2b call; 2a 401 or consumer-policy refusal → no 2b call; 2a `UNKNOWN_OUTCOME` → no 2b call (default);
    - steps 1 and 2 transient → one Tavily call, 0 Exa, 0 Parallel;
    - Tavily guard at its margin → no Tavily call, one Exa call; Tavily 402 → one Exa call; Exa guard exhausted and step 3 unavailable → one Parallel call; Parallel guard exhausted → stop with `NOT_READY`;
    - 0 results, permission denied, private query or source challenge → 0 forbidden follow-up calls;
    - empty Firecrawl base → configuration error before any request; a non-approved Firecrawl host → refused;
    - guard restart and two concurrent requests never exceed the margin.
11. Live acceptance: steps 1 and 2a on real traffic; per decision L exactly one real call per provider (Firecrawl cloud, Tavily, Exa, Parallel), inside the free credit, checking connection, authentication and credit reporting only, each recorded in the ledger; all other cases come from the stub tests.
12. Upcoming SearXNG share change after the D-STORAGE t1 (2026-12-07 10:08 KST), same 15/min total: hermes 9 → 7, openclaw 6 → 4, agents pooled 4; the clients only see a different `consumer_rate` 429 point.
13. 07:00 KST schedule: for one normal run record `scheduled_instant`, job and execution id, the webhook receipt, the Gateway persisted receipt and the research metric sample; A matches the receipt side by diagnostic id; then resume the other two schedules. Fix first: token-file ACL, Linux paths left in research prompts, the `qa-auditor` operator-owned settings.

###### Recommendations already sent to B (owner standing instruction, 2026-12-06)

Windows and owner actions; none runs on A:

- Re-pin the model of the Hermes research jobs.
- If OpenAI stays the provider, confirm a real provider-side monthly spend cap.
- At the 2026-12-07 07:00 KST slot run only the DevOps job, within the free model quota.
- Investigate why the 2026-12-06 07:00 KST jobs completed without calling `submit_research_report`.
- Retire the `hermes-report-structured-export` job (`84d3f689378b`): nothing reads its output, because the TSK-0022 Publisher was never installed and the current path is `submit_research_report` → n8n webhook → Gateway.

###### Stage 2 (v18): single provider policy

PLANNED_OUTPUT `infra/09-platform-ops/service-integration/search-provider-policy.json`, now created (policy version 1.0.0). It replaces the provider rules scattered in the work order above and in D-AGENT's text; the helper and n8n consume this one file. What it fixes:

- Order and branches: 1 SearXNG, 2a self-hosted Firecrawl, 2b cloud Firecrawl only after a 2a availability failure, 3a Tavily basic, 3b Exa only through Tavily's free-budget branch, 4 Parallel basic once. One billable call in step 3 at most; success, `NO_RESULTS` and `PARTIAL_SUCCESS` end the query.
- The availability set that may move on is the helper's existing `FALLBACK_OUTCOMES` (`TRANSIENT_NETWORK`, `UPSTREAM_UNAVAILABLE`, `UPSTREAM_ERROR`). 401, 403, policy, input, challenge, 429, 504 or timeout `UNKNOWN_OUTCOME`, private queries and payment demands stop the query. The test asserts the helper is not wider than step 2a.
- `NOT_READY` only before a call, with evidence the provider was not called; a 402 counts as free-credit exhaustion only when unbilled exhaustion is shown, otherwise `PAYMENT_REQUIRED`.
- Caps in integer units, `floor(allowance x 90 / 100)`: Firecrawl cloud 900 and Tavily 900 credits, Exa 9,000,000 and Parallel 4,500,000 micro-dollars; the real account, period, balance and card or overage state are UNVERIFIED from Linux, so every external step is `NOT_READY` until the consumer host verifies it.
- Firecrawl cloud shares: Hermes 400, OpenClaw 200, n8n 150, agents pooled 50 (one pool across both hosts), 100 unallocated; 90 % is applied once at the account cap. The n8n draft (#1508) already uses 150, not 400.
- Time: one absolute 50-second deadline, 12/14/8/8 (Tavily and Exa share 8)/6 seconds plus 2 for control; a step that cannot finish does not start; `DEADLINE_EXCEEDED` is not an availability failure. Collection keeps its own scrape 75-second gate and 80-second client deadline.
- Retry: one logical call per step; `Retry-After` as seconds or an HTTP-date; the gate's internal wait cap is 3,600 seconds and a longer origin value is kept as a persisted not-before; a defaulted wait is marked estimated. The Hermes webhook submission may repeat the same bytes with the same idempotency key.
- Ledger: `RESERVED`, `CONFIRMED`, `UNKNOWN` per request, account and real billing period, request and operation ids, maximum cost; UNKNOWN is never refunded or resent. These fields were PLANNED_OUTPUT for D-AGENT and D-N8N. Current state (2026-12-10, v4 §9): the D-AGENT helper ledger is done (#1599, Firecrawl 2a/2b only: atomic reserve, settle and `UNKNOWN`); the n8n Data Table ledger and the #1508 consumer path stay open under D-N8N; handing the old budget file over to the new format and checking the real account stay open.

Superseded in the stage 1 text above (kept as history): decision 7's 80 % line and the 800-of-1,000 framing; work order item 5's 15/10/10/10+5 split; item 6's blanket "no automatic retry" (now distinguishes the idempotent Hermes submission); item 7's optional cloud step after an upstream challenge or a 499 (never, per the helper set); item 8's 80 % guard and its plain 402 rule.

###### Stage 2: Windows recovery work order (T01, for the Hermes agent and the owner on .22)

The 2026-12-10 06:40, 07:00 and 07:20 KST runs sent nothing to Linux; the causes were on .22 (SPEC-0276 TSK-0053 E32). Hermes reported on 2026-12-10 that the news run stopped at its path and DACL precheck, DevOps at the search refusal and `source_unavailable`, and business at two `report_path_not_allowed` refusals; candidates `t_90fefe24` (paths and ACL, in QA) and `t_aa9fce9b` (cron run completion) are not applied. Recover the current installation, as the real Task Scheduler account, without waiting for the H-PRODUCER move:

1. SearXNG local proxy `127.0.0.1:8889` is the adapter to `https://searxng.hy.home.arpa` (Basic user `hermes`): find why nothing listens and its credential file is missing; restore it under the run account; keep its contract. Linux saw no SearXNG request since 2026-12-08 22:24 KST.
2. `collect_research_source` `source_unavailable` (0.01-0.02 s, before any network): find the branch (precheck, child process or transport) and fix the setting; Linux saw no Crawl4AI request after 2026-12-09 07:22 KST.
3. `report_path_not_allowed`: compare `HERMES_HOME`, the allowed report root, the actual output path, owner, reparse points and hard links; do not widen the allow list or run elevated.
4. cron session IDs in `local-` form leave `cron_job_id` NULL: restore the job and session correlation so a run's receipt names its job.
5. Model credits: the OpenAI account reports no credits and the run falls back; check the configured fallback without printing secrets; changing the default model or paying needs the owner, and the three Wiki model roles are not an approval to change Hermes's provider.
6. Acceptance: one natural scheduled run collects, writes inside the allowed root and submits with one idempotency key; Linux then reports the Gateway image and schema, HTTP status and `persisted`, the report id, the Attester signing time, the Export states and `delivery_seq` for that run.

###### Stage 2: what stays open

- T02 to T04 implementation: D-AGENT extends the helper ledger (planned fields, real periods, cross-host shares, atomic persistence, `Retry-After` HTTP-date and not-before) and D-N8N consumes the same policy in its Data Table; neither builds its own fallback.
- T05: blocked until H-PRODUCER delivers the install-switch receipt and the move manifest; the producer files stay on Linux until then (TSK-0053 C).
- Provider calls and account checks: none ran from Linux; the one real call per provider (decision L) runs only after the account is verified within the 90 % cap.

###### Host naming phase 1 (llm-wiki v6.11 P12-T05, D11, 2026-12-11)

The owner-approved names are A = HyHome Windows .22 and B = HyHomeLinux Linux .13 (D11; the reverse `package_alias` mapping is retired). Phase 1 changes the machine policies, their checkers and the policy that defines the vocabulary, in one revision (E14–E16):

- `interface-policy.json` schema 3: `hosts` and `host_identity` use the canonical keys without `package_alias`; every standalone host letter in its text is swapped by meaning (the file used A = Linux .13 throughout); `b_access` is renamed `a_access`; client host fields follow; client IDs (`CL-HERMES-B` active on A, `CL-HERMES-A` retired on B), principals, secret references, endpoints, IPs and ports do not change. Binding profiles become `windows-a-lan` and `linux-b-host`.
- The Wiki `access-policy.json`: route `from` and principal `hosts` swap by meaning (the provisioner and Wiki services on B, Hermes and OpenClaw principals on A); `client-hermes-a` keeps its name.
- `check-interface-policy.py` requires A = `windows-192.168.0.22` and B = `linux-192.168.0.13` and refuses `package_alias`; `check-wiki-access.py` keeps its rules with the letters swapped (A principals read only, jobs and admin stay B-only, only the provisioner on B manages).
- POL-0111 and the service-integration README follow, with a legend; `b-acceptance.ps1` keeps its file name until its Windows user renames it.

Not in phase 1: phase 2, the current operations documents and READMEs outside this policy (about 250 mentions in about 80 files, by meaning); phase 3, consumers in other repositories (Blog, k8s, the Wiki) and the Windows script name, by their owners. Task history keeps its original lettering.

###### v19 D-FIRE recheck (2026-12-11)

TSK-0034 and TSK-0050 are completed and reused; only the differences found against v19 prompt 02 are recorded here (E17, E18):

- T01, T02: NO_CHANGE. `firecrawl-api` and `firecrawl-gate` run `2.11.162-local` (image IDs `561df409d658`, `aeecba69b8d7`) as recorded. The gate routes only search, scrape, map and crawl plus the caller's own crawl status and delete; it limits formats to markdown, html, rawHtml and links (no screenshots or actions), allows `proxy` only `auto` or `basic` (no stealth), forces TLS verification and no cache. The binding's operations and deadlines (search 12, scrape 75, map 35, crawl 15, status 10 s) match the code.
- T03: CHANGE. The `firecrawl-gate.web` and `crawl4ai-gate.crawl` bindings named Hermes, OpenClaw and n8n but not the four agent consumers that hold gate credentials (TSK-0048 E14). They are added as callers with their real state (native calls `NOT_RUN`, one curl `IMPLEMENTED_UNVERIFIED`); listing them is not credential delivery or acceptance.
- T04 to T06: NO_CHANGE here. Search-quality fixtures and the provider chain stay with D-CLIENT and the search policy 1.0.0; throughput and resource settings stay with D-TUNE (seven recreates in TSK-0045 E18 reused); the error classes and receipt reconciliation are as accepted in TSK-0050 (E26 resolution kept).
- T07: bounded multi-page load and test cleanup to D-TUNE; local image scan to D-UPGRADE. The binding change is announced to D-N8N, D-AGENT and D-OBS through this ledger.

###### v19 D-WLAN recheck (2026-12-11)

TSK-0038 and TSK-0051 are completed and reused (Windows 70 PASS rows, DNS, CA, the Receiver signal of TSK-0053 E30, the `hermes` 8889 status 200 after the E32 refusal). No route, CA or credential changed since, so no row is retested (E19):

- T01: the LAN listeners on Linux .13 are Traefik 80/443 (also on .14), Loki 3100, Tempo 3200, Alloy 4317, 4318 and 4322, `mng-valkey` 26379, the LAN DNS 53, SSH 22, and hy-home.k8s 6443, 10250 and 6550. Every one but 6550 is a policy interface or an `outside_owner` row. LAB not running is not a fault.
- T03: Linux .13 Claude/Codex and Windows .22 program needs stay separate rows in `clients`; the 16 native rows stay `NOT_RUN` (D-AGENT). Natural Hermes runs and report paths stay with D-CLIENT and the producer owner; a consumer error that never reaches .13 is not a Traefik fault.
- T04 handoff to D-TRAEFIK (the single writer of the network policy): add `192.168.0.13:6550` (k3d API used by OpenBao, hy-home.k8s, `0096-k8s-integration`) to `outside_owner`; replace the POL-0111 counts (91 services, 36 label routers, 7 file routers, 152 interfaces) with the current 89, 34, 9 and 150 or with the checker's own report; the BLOG-RECEIVER-SIGNAL-H01 row is already live (`8ae45e77a`), with the token rotation at the BlogReceiverSvc switch and the first natural Export remaining.

###### v19 D-WDB recheck (2026-12-11)

TSK-0040 is completed and reused: DB-A01 (`win_opsflow_reader` on dev-pg `opsflow_dev`, schema `ops_flow`) and DB-A02 (`win_ops_reader` on seven mng-pg databases, `keycloak` refused) over the owner's SSH tunnel, the PUBLIC and TEMP revokes, connection limits 10 and 5, and the 2026-12-06 rotation (E10 to E13, E22, E24). No new program needs a database, so T03 does not open (E20).

- T01: CHANGE. The `mng-pg.read` binding named both servers. It is split into `mng-pg.read` (127.0.0.1:25432, `win_ops_reader`, its seven databases) and `dev-pg.read` (127.0.0.1:25433, `win_opsflow_reader`, `opsflow_dev`/`ops_flow`), each with its own secret path, provision job, rotation runbook (RUN-0028, RUN-0100), connection limit and refusal scope. The `mng-pg.read` id is kept for the management server, so no consumer id breaks.
- T02: `pg_stat_ssl` false over the tunnel is expected (SSH carries the encryption). `deadline_s` stays `UNVERIFIED`: the pgJDBC defaults are a 10-second connect timeout and no socket timeout, and the operator's DBeaver settings were not read. No grant is widened and no account is issued.
- T04: the network texts that still ask for a database TCP exposure go to D-TRAEFIK with the SSH decision.

###### v19 D-TRAEFIK part 1 (2026-12-11)

Concrete items of v19 prompt 08, each tested against the pinned `traefik:v3.8.0@sha256:00c9734983e7` in an isolated container (E21 to E23). The full per-leaf census of the 528 settings (T01, T06 table) is not done in this part.

- T06 access log: CHANGE. With the current `accessLog: {}` the default text log keeps query strings: an isolated request `GET /ping?MARKERQ=synthetic-value` was logged with the query under `keep` and as `GET /ping` under `queryParameters.defaultMode: drop` (E22). Search terms sent as query strings (for example `GET /search?q=`) are therefore in today's Traefik access log and its Loki stream. `traefik.yml` now sets `drop`; headers already default to `drop` in 3.8, and the line format is unchanged, so the Alloy parser needs no change.
- T02 entry points: CHANGE. `websecure` gets `asDefault: true`, so a future router that names no entry point lands on 443 and never on `web` or `metrics`; existing routers keep naming `websecure`. The loaded 3.8.0 defaults are `readTimeout` 60 s, `idleTimeout` 3 m and no `writeTimeout`, so long responses and streams are not cut; no timeout is changed.
- T06 tracing: the comment calling `insecure: true` to `tempo:4317` mandatory now calls it the current design choice; no behaviour change.
- T04 policy: `outside_owner` gains `192.168.0.13:6550` (k3d API, hy-home.k8s), the listener the D-WLAN census found unlisted; POL-0111 points its totals to the checker output (2026-12-11: 89 services, 34 label routers, 9 file routers, 18 host publications, 150 interfaces) and keeps the 2026-12-07 values as history; its loopback row now counts 10 publications (the SearXNG one was removed).
- Apply: `traefik.yml` is a single-file read-only bind from the main checkout and static settings load only at start, so a merge changes nothing at runtime. The apply is one Traefik recreate (`docker compose up -d --no-deps --force-recreate traefik`, a short interruption of every route) in an agreed window, then a synthetic query request to confirm the log line. Not run here.

###### v20 D-FIRE reuse and caller status (2026-12-11)

The running Firecrawl API, gate, Playwright and NuQ PostgreSQL images are the `2.11.162-local` builds E17 recorded, so the E17 operation, format, proxy and deadline reconciliation is reused and no install check is rebuilt (`NO_CHANGE` for the gate and its resources). The one stale item was the agent caller status: the `claude-b` uses and the Firecrawl and Crawl4AI caller lines still described only the 2026-12-07 owner curl probe. They now carry the native Claude Code run of TSK-0048 E18: SearXNG and Firecrawl `VERIFIED`, Crawl4AI `BLOCKED` on the 30 s 504 that D-TUNE owns; the other three agent consumers stay `NOT_RUN` (D-AGENT owns their runs). Throughput and bounded load tests stay with D-TUNE and the local image scan with D-UPGRADE.

###### v20 D-WLAN and D-WDB reuse and handoff (2026-12-11)

D-WLAN: the DNS, CA, Windows trust and 70 accepted rows (TSK-0038 E10, TSK-0051) and the 12 bindings are reused; no source or certificate behind them changed. The Traefik query drop and `websecure.asDefault` (#1621) are merged but not applied: the recreate is in the 2026-12-12 04:35 window, and the consumer regression of the changed routes follows it there. The native agent results of TSK-0048 E18 are taken per program (E24); they do not stand for other clients or hosts. Stale network text handed to D-TRAEFIK, which owns the policy:

1. HERMES-MOVE-H01 still reads "open … draft PR #1506"; #1506 merged on 2026-12-07.
2. POL-0111-R4 still waits for the HERMES-MOVE-H01 move.
3. The `dev-pg` and `mng-pg` loopback exceptions (the POL-0111 loopback row and the policy `alternative`) still name a D-WDB TLS route; D-WLAN-H01 closed on the accepted SSH tunnel.
4. The `deadline_s` and `lifecycle` fields marked `UNVERIFIED` need their owners' evidence, not defaults.

D-WDB: `mng-pg.read` (`127.0.0.1:25432`, `win_ops_reader`) and `dev-pg.read` (`127.0.0.1:25433`, `win_opsflow_reader`) stay as accepted (TSK-0040, #1617); no new non-SSH program exists, so no LAN route is designed. GDE-0100 no longer says Windows uses SSH "until a LAN route is published": the SSH tunnel is the route, and a LAN route is designed only for a named program that cannot use SSH. The two `deadline_s` stay `UNVERIFIED` until the owner reports the DBeaver connect, socket and query timeouts; pgJDBC defaults are not taken as the operator's settings.

###### v20 D-TRAEFIK part 2: stale policy text (2026-12-11)

The four items D-WLAN handed over are corrected in the network policy owner, with the history kept in place: HERMES-MOVE-H01 is closed (#1506 merged on 2026-12-07); POL-0111-R4 states that the Linux .13 transitional allowance is removed; the POL-0111 loopback row and the `mng-pg` exception `alternative` name the accepted SSH tunnel and allow a LAN TLS route only for a named program that cannot use SSH; the search export clause cites search-provider-policy 1.1.0. The `deadline_s` and `lifecycle` fields marked `UNVERIFIED` stay so until their owners report (the DBeaver timeouts from the owner, the agent fields from D-AGENT). The per-leaf Traefik audit is TSK-0056; the live recreate and its consumer regression are in the 2026-12-12 04:35 KST window.

###### DB binding deadlines from the owner's DBeaver (2026-12-11)

The owner reported the Windows DBeaver driver properties for the two DB connections: `connectTimeout` 20 s, `loginTimeout` 20 s, `socketTimeout` 0 (no read limit). Both reader roles carry `statement_timeout=60s` and `default_transaction_read_only=on` on the server, so a query is cut at 60 s whatever the client waits. The `mng-pg.read` and `dev-pg.read` bindings now state `deadline_s` 60 with these values in place of `UNVERIFIED`. The owner then reported the SSH tab: keep-alive interval 0 (off) and tunnel connect timeout 0 (no client limit), and the SQL statement timeout 0 and off. The client therefore bounds only the JDBC connect and login at 20 s; the server's 60 s `statement_timeout` is the only query limit, and an SSH tunnel setup that hangs has no client deadline.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0047 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0047 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0047 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- **Owner approval:** merging draft PR #1506 (live webhook allowlist change); done 2026-12-07 (E07).
- **Owner run:** done 2026-12-06: both Linux Hermes leftovers removed (decision 8).
- **Owner decision:** whether the four unused fallback keys stay in the Linux `.env` (then they need registry and catalog rows) or are removed there; the guard margin and the Firecrawl split are decided (decision 7) and the live provider calls are fixed by decision L at one per provider.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0051 | W50 | observation | HOME Traefik access log 2026-12-06 02:39:54–06:39:37 UTC | docker CLI | `docker logs traefik` filtered to `192.168.0.22` and router `hermes-otlp@file`, counted by status | 0 | PASS | 3,044 × 200, no other status | true | - |
| E02 | AC-0051 | W50 | observation | `crawl4ai-gate` log since 2026-12-05 23:56 UTC | docker CLI | `docker logs -t crawl4ai-gate` filtered to `consumer=hermes` | 0 | PASS | 2026-12-05 22:02–22:03 UTC: 1 × 200, 3 × 504 `UNKNOWN_OUTCOME` | true | - |
| E03 | AC-0051 | W50 | observation | HOME, 2026-12-06 06:39 UTC | docker CLI, ls, systemctl, Prometheus query API | webhook POST count since Traefik start; textfile metadata; `count by (job)` of `hermes_research_*`; user units | 0 | PASS | 0 webhook POSTs; textfile 2,690 B from 2026-12-04 07:15 KST; 22 series only from `node-exporter`; drop-in `umask.conf` with no `hermes-gateway.service`; `hermes-attester.timer` active | true | - |
| E04 | AC-0051 | W50 | automated | Draft branch `feat/d-client-webhook-cutover` | Python 3.12 unittest | `python -m unittest test_ingress_route test_export_route` (workload tests) | 0 | PASS | RED first: the route still listed `10.0.0.13/32`; GREEN after the change: 8 OK | true | - |
| E05 | AC-0051 | W50 | automated | Both branches | interface checker, unittest, metadata, markdownlint | `check-interface-policy.py`; `test_compose_baseline_gates`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; markdownlint | 0 | PASS | 0 violations; OK; 0 violations; 0 errors | true | - |
| E06 | AC-0051 | W50 | observation | Official provider pages, 2026-12-06 | curl | the five pages linked in the free-credit table | 0 | PASS | terms as tabled | true | - |
| E07 | AC-0051 | W50 | observation | HOME, 2026-12-07 02:42Z, after the owner-approved merge of #1506 | Traefik log, curl | Traefik file-provider reload; one POST from 192.168.0.13 to the webhook route | 0 | PASS | #1506 merged as `f54d1d6cc`; Traefik reloaded without errors; `infra/01-gateway/traefik/dynamic/hermes-webhook.yml` allows `HERMES_WEBHOOK_SOURCE_IP/32` only; the POST from .13 got 403 | false | - |
| E08 | AC-0062 | W61 | automated | Branch `feat/d-client-v18-policy` from `main` `057662f5e`, 2026-12-10 | Python 3.12 (.venv), ruff | `python -m unittest tests.lib.ops.test_agent_service_call` | 0 | PASS | 25 tests OK, 5 new in `SearchProviderPolicy`: order and branches, helper `FALLBACK_OUTCOMES` equal to step 2a and free of `UNKNOWN_OUTCOME` and `RATE_LIMITED`, 50-second budget, 90 % integer caps, Firecrawl shares 800 plus 100 unallocated equal to the 900 cap | true | - |
| E09 | AC-0062 | W61 | automated | Same branch | Python 3.12 (.venv) | `check-interface-policy.py` | 0 | PASS | 0 violations after `CL-HERMES-B` webhook and Firecrawl uses moved from `NOT_RUN` to `VERIFIED` with TSK-0036 E32, E61, E66 and TSK-0053, and the 2026-12-10 Windows failure named in its program text | true | - |
| E10 | AC-0062 | W61 | observation | Source at `main` `057662f5e` and draft branch `feat/d-n8n-stage1`, 2026-12-10, read-only | git | `git show` of the helper and of `search-tools/firecrawl-collect.json` | 0 | PASS | Helper `FALLBACK_OUTCOMES` is the three availability outcomes and its budget `limit` is the final share (no extra margin); the n8n draft sets `CLOUD_CREDIT_LIMIT = 150`, the n8n share, not 400 | false | - |
| E11 | AC-0062 | W61 | automated | Branch `feat/service-bindings` (v4 §5.1), test written before the checker change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy` | 1 | FAIL | RED: the new binding test fails without `check_bindings` | true | - |
| E12 | AC-0062 | W61 | automated | Same branch after the checker change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy` | 0 | PASS | GREEN: duplicate ids, a non `<service>.<operation>` id, unknown interfaces, an unknown deployment kind or data class, missing endpoints or sections and a `secret_ref` that is not a `secrets/` path, `external:` owner or `none` are each reported | true | - |
| E13 | AC-0062 | W61 | automated | Same branch; `interface-policy.json` schema 2 | Python 3.12 | `python scripts/validation/check-interface-policy.py` | 0 | PASS | 11 bindings (SearXNG search, Firecrawl v2, Crawl4AI crawl, Hermes ingest webhook, Export read and ACK, receiver signal, Qdrant vault-notes, mng-valkey for Argo CD, PostgreSQL read over SSH, research delivery) with endpoint profiles by caller; values not confirmed in this repository are `UNVERIFIED`. Corrected with them: the SearXNG row's budgets (hermes 7, openclaw 4, pooled agents 4 per minute, from `searxng_gate.py`) and consumers, and the Export read/ACK consumer (the blog-data receiver on .22, not a Gateway). Static only: no client call is observed by this | true | - |
| E14 | AC-0062 | W61 | automated | Branch `feat/host-canonical-names`, tests written before the checker and data change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy tests.validation.test_wiki_access` | 1 | FAIL | RED: 6 failures and 1 error (canonical identity, `a_access`, swapped Wiki letters) | true | - |
| E15 | AC-0062 | W61 | automated | Same branch after the change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy tests.validation.test_wiki_access` | 0 | PASS | GREEN, including the stable-identifier test (client IDs keep their letters; `CL-HERMES-B` on A, `CL-HERMES-A` on B; no `b_access` left) | true | E14 |
| E16 | AC-0062 | W61 | automated | Same branch | Python 3.12; the Wiki and interface suites | `check-interface-policy.py`; `check-wiki-access.py`; `check-wiki-consumer.py`; `python -m unittest` of the eight `test_wiki_*`, `test_interface_policy` and `test_opsflow_e2e_acceptance` modules | 0 | PASS | 0 violations in each checker; 114 tests OK (15 skipped). Static only: no endpoint, credential or service changes, so nothing runs differently | true | - |
| E17 | AC-0062 | W61 | observation | `main` `62942ce65`, Linux .13, 2026-12-11 02:00 KST, read-only | docker inspect; grep of `firecrawl_gate.py` | `docker inspect firecrawl-api firecrawl-gate`; gate constants `OPERATIONS`, `FORMATS`, `DEADLINES`, the `proxy` choice | 0 | PASS | Images as recorded; routed operations, formats, proxy choices and deadlines match the binding; cloud-only stealth, screenshots and actions are refused at input | true | - |
| E18 | AC-0062 | W61 | automated | Branch `fix/v19-d-fire-bindings` | Python 3.12 | `python scripts/validation/check-interface-policy.py`; `python -m unittest tests.validation.test_interface_policy` | 0 | PASS | Agent callers added to two bindings; 0 violations; tests OK. Static only | true | - |
| E19 | AC-0062 | W61 | observation | Linux .13, 2026-12-11 02:10 KST, read-only | ss; git grep | `ss -Hltn` (LAN and wildcard listeners); policy `/port/` interfaces and `outside_owner` | 0 | PASS | All LAN listeners map to a policy row except `192.168.0.13:6550` (k3d API), handed to D-TRAEFIK; no Windows row retested because nothing they depend on changed | true | - |
| E20 | AC-0062 | W61 | automated | Branch `fix/v19-d-fire-bindings` | Python 3.12 | `python scripts/validation/check-interface-policy.py`; `python -m unittest tests.validation.test_interface_policy` | 0 | PASS | 12 bindings, `mng-pg.read` and `dev-pg.read` separate; 0 violations; tests OK. Static only: no database or tunnel touched | true | - |
| E21 | AC-0062 | W61 | automated | Branch `feat/v19-d-traefik`; pinned Traefik 3.8.0 in `--network none` containers | docker, Traefik 3.8.0 | `traefik --configFile` with the candidate keys, with a bogus key, and with the full edited `traefik.yml` | 0 | PASS | `asDefault` and `queryParameters.defaultMode` load and show in the static configuration; a bogus key is refused (`field not found`); the full file parses (the only error is the fixed metrics address, which cannot bind in isolation) | true | - |
| E22 | AC-0062 | W61 | automated | Same image, one entry point with `ping` and `accessLog.addInternals`, writable `/tmp` | docker, Traefik 3.8.0, wget | One request `GET /ping?MARKERQ=synthetic-value` under `keep` and under `drop` | 0 | PASS | `keep` logs `"GET /ping?MARKERQ=synthetic-value HTTP/1.1"`; `drop` logs `"GET /ping HTTP/1.1"` | true | - |
| E23 | AC-0062 | W61 | automated | Branch `feat/v19-d-traefik` | Python 3.12 (.venv) | `check-interface-policy.py`; `python -m unittest tests.validation.test_p02_service_contracts tests.validation.test_interface_policy` | 0 | PASS | 0 violations with the new `outside_owner` row; 60 tests OK. Static only: Traefik not restarted | true | - |
| E24 | AC-0062 | W61 | automated | Branch `fix/v20-d-fire-callers`; Linux .13 `docker inspect` of the Firecrawl containers, read-only | Python 3.12 (.venv) unittest; docker | `docker inspect` of the Firecrawl containers (image name and ID); `python3 scripts/validation/check-interface-policy.py`; `python -m unittest tests.validation.test_lan_access tests.validation.test_interface_policy` | 0 | PASS | Images `2.11.162-local` as E17; policy violations 0; 20 tests OK on three runs (a first run showed one error that did not recur and was not captured) | true | - |
| E25 | AC-0062 | W61 | review | `main` `ef86be400`; interface policy, POL-0111, GDE-0100 and the DB READMEs, read-only | grep; gh | `grep` for HERMES-MOVE-H01, #1506, TLS route and `UNVERIFIED` wording; `gh pr view 1506` | 0 | PASS | Four stale network items listed for D-TRAEFIK; #1506 merged 2026-12-07; GDE-0100 wording corrected; DB bindings unchanged | true | - |
| E26 | AC-0062 | W61 | automated | Branch `fix/v20-d-traefik-policy-text` | Python 3.12 | `python3 scripts/validation/check-interface-policy.py`; `grep -c 'a D-WDB TLS endpoint'` on the policy | 0 | PASS | Policy violations 0; no stale TLS-route alternative left; HERMES-MOVE-H01 closed; POL-0111-R4 and the loopback row corrected | true | - |
| E27 | AC-0062 | W61 | observation | Owner report of the Windows DBeaver driver properties, 2026-12-11; `pg_roles` read-only on mng-pg and dev-pg | psql | `SELECT rolname, rolconfig FROM pg_roles` for `win_ops_reader` and `win_opsflow_reader`; `python3 scripts/validation/check-interface-policy.py` | 0 | PASS | Client connect and login 20 s, socket none; server `statement_timeout=60s`, read-only; both bindings `deadline_s` 60; policy violations 0 | true | - |
| E28 | AC-0062 | W61 | observation | Owner report of the Windows DBeaver SSH tab and SQL Processing, 2026-12-11 | n/a | Owner report | 0 | PASS | SSH keep-alive 0 (off), tunnel connect timeout 0, SQL statement timeout 0 and off; both bindings' `unknown` text updated; `deadline_s` stays 60 (server) | true | - |
| E29 | AC-0062 | W61 | observation | Linux .13, 2026-12-12 11:11 KST; live Traefik (recreated 2026-12-11 22:00 KST with `queryParameters.defaultMode: drop`) | curl with the HOME root CA; docker logs | One `GET https://searxng.hy.home.arpa/search?q=<synthetic marker>&format=json`; `docker logs traefik` since the request searched for the marker | 0 | PASS | 302 (SSO redirect); the access line reads `GET /search` with no query string; the marker appears 0 times in the log | true | - |
| E30 | AC-0062 | W61 | automated | Worktree `docs/records-batch3` at `main` `eaf0076bd`, 2026-12-15; re-run of E11 | Python 3.12.3 (.venv) unittest | `python -m unittest tests.validation.test_interface_policy` | 0 | PASS | 15 tests OK; the binding tests E11 saw fail now pass; interface policy 0 violations | true | E11 |

##### Resolution Links

E30 resolves E11 with the same suite, re-run on 2026-12-15. E15 resolves E14 with the same suite after the change.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0051 | accept | accepted | E01,E02,E03,E04,E05,E06 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0062 | accept | accepted | E08,E09,E10 | #remaining-conditions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- 2026-12-06: the owner accepted AC-0051 in this chat ("AC-0051(D-CLIENT 1단계) 수용"); the stage-2 items below stay open with their owners.
- Draft PR #1506: merged and applied 2026-12-07 (E07); a POST from .13 gets 403 and .22 submissions were accepted on 2026-12-08 and 2026-12-09 (TSK-0036 E61, E66; TSK-0053).
- The Firecrawl authenticated retest passed 2026-12-07 05:01:36 UTC (TSK-0036 E32); `CL-HERMES-B` Firecrawl use is `VERIFIED` (E09).
- The recommendations already sent to B (model re-pin, provider spend cap, DevOps-only 12-07 slot, the missing `submit_research_report` calls, retiring `hermes-report-structured-export`) come back as Windows evidence.
- The Windows work order (items 1–13) is for the Hermes agent and the owner on .22; its results come back as evidence rows here.
- Stage 2: the first eligible 07:00 KST submission matched end to end, the stub-test results from the Windows implementation, any owner-approved provider call, and the closure of HERMES-MOVE-H01.
- 2026-12-07: #1506 is merged and applied (E07); HERMES-MOVE-H01's source allowlist item is closed. The next .22 submission is matched end to end in stage 2.
- AC-0062 (stage 2): source done (E08 to E10). Open: the Windows recovery work order and the first natural submission after it; the helper and n8n ledger extension (D-AGENT, D-N8N); account verification before any external call; T05 after H-PRODUCER's receipt. The owner decides acceptance.
- 2026-12-15: the owner, @buenhyden, accepted AC-0062 in chat on 2026-12-15 (accepted in chat on 2026-12-15); the open items above stay with their named owners. Every Work Unit assigned to this Task has PASS evidence and each criterion it decides is accepted, so the Task is completed.

#### Handoff

##### Promotion Receipt

The interface ledger rows for the Windows clients and HERMES-MOVE-H01; draft PR #1506.

##### Next Owner

@buenhyden for AC-0062 and account checks; the Hermes agent on .22 for the stage 2 recovery work order; D-AGENT for the helper ledger, D-N8N for the n8n adapter, H-PRODUCER for T05, D-ACCEPT and the Wiki repository for the policy version.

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
