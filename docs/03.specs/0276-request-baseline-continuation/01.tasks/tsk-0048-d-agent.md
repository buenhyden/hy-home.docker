---
title: "D-AGENT Claude Code and Codex Access Task"
version: "0.14.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0048"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-06"
---

# D-AGENT Claude Code and Codex Access Task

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

Own AC-0052 and W51 in the [Spec](../spec.md) and [Plan](../plan.md): stage 1 of the v13 `docker/11_D-AGENT` prompt, which lets Claude Code and Codex on both hosts use SearXNG, Firecrawl, Crawl4AI and n8n (2 hosts × 2 clients × 4 services = 16 required rows).

##### Inputs and Authority

On 2026-12-06 (KST) the owner entered the v13 package prompt `prompts/docker/11_D-AGENT.md` in this chat. In that prompt A is Windows .22 and B is Linux .13. D-AGENT owns the Claude Code and Codex consumers and `agent → n8n`; D-N8N owns `n8n → services`; D-CLIENT owns Hermes, OpenClaw and their fallback. Stage 1 is source preparation and read-only observation; credentials, Traefik and gate changes and the 16-row runtime acceptance are stage 2. Direct user authorization is the authority; this record is not.

Owner decisions in this chat, 2026-12-06:

- First: "Firecrawl는 로컬에 구현된 self-hosted Firecrawl을 사용하도록 한다."
- Then, superseding it: "클라우드 API 키를 두되, 로컬 self-hosted Firecrawl을 우선하여 사용하도록 한다."
- Resulting rule for the agent helper:
  - The self-hosted gate is always tried first.
  - A Firecrawl cloud key may be configured per client as a file reference only.
  - The official cloud API is used only when the gate was unavailable (request not delivered, 502/503 or another 5xx except 504) and only for content the caller marks public.
  - It is never used after an auth or policy refusal, a 429, a 504 or an unanswered request, and never for jobs (crawl, status).
  - Cloud use stays inside Firecrawl's free credits through a local budget guard: a 10% margin, a stop after a 402, no plan upgrade, and a per-call record without query text.
  - The gate itself never calls the cloud (POL-0113-R3, R6).
- Decision J (approved recommendation): SearXNG keeps the global 15 a minute, burst 6, concurrency 3, and the shares become `hermes` 7/3/1, `openclaw` 4/2/1 and one agent pool of 4/2/1 shared by the Basic users `claude-a`, `claude-b`, `codex-a` and `codex-b`. Each user keeps a credential that can be revoked alone. The gate change is in draft PR #1512, applied after 2026-12-07 10:08 KST with owner approval. Hermes is told before apply that its share drops from 9 to 7.
- Decision K (approved recommendation): one free-plan Firecrawl cloud API key, owned by the owner, is shared by all clients through a file reference. Each client keeps its own local budget file so the sum stays inside the free allowance.
  - Free plan terms, checked 2026-12-06 on the official pricing page and docs: 1,000 credits a month, no pay-as-you-go, HTTP 402 once spent. Scrape 1 credit per page, map 1 per call, search 2 per 10 results.
  - Split (decided 2026-12-06 under the owner's standing instruction, SPEC-0276 TSK-0047 decision 7): Hermes 400, OpenClaw 200, n8n 150 and the four agents pooled 50 credits a month, 800 of 1,000 (the 80 % guard line). Each client's budget file `limit` is its share. The helper no longer adds its own margin (the in-share 10 % `BUDGET_MARGIN` was removed on 2026-12-06 under the owner's standing instruction), so each budget file's `limit` is the final cap and the 80 % guard applies once.
  - The owner resets each budget file's `used` to 0 at the start of each billing month. The helper does not reset it on its own, because the billing month may not match the calendar month.

#### Execution Log

##### Work Performed

###### T01 Service classification and the four host×client surfaces

The package classification (`AGENT_SERVICE_SCOPE.csv`, 93 root services at `3f6f1977`) was compared with the current root services (`docker compose --profile '*' config --services` at `ef906eed8`, 90 services):

- Removed since the package: `crawl4ai-loopback` (TSK-0036 E23), `opensearch`, `opensearch-dashboards`, `open_notebook` and `surrealdb` (moved to labs, TSK-0039).
- Added: `dev-pg-windows-reader-provision` and `mng-pg-windows-reader-provision`. Both are one-shot jobs (TSK-0040) and not agent-callable.

| Class | Count (package) | Agent use in D-AGENT |
| --- | --- | --- |
| Agent API candidate | 12 (11 after `opensearch` left) | In scope only: `searxng-gate`, `firecrawl-gate`, `crawl4ai-gate`, `n8n`. The rest (`airflow-apiserver`, `mlflow`, `pact-broker`, `qdrant`, `seaweedfs-s3`, `storybook-mcp`, `wiremock`) need a named API task and least-privilege review before any agent access |
| Observability read candidate | 8 | Not granted in this prompt |
| Admin only | 13 | Excluded: management surfaces |
| Internal dependency | 40 | Excluded: databases, queues, workers |
| One-shot or job | 19 + 2 | Excluded |
| Not in current agent scope | 1 | Excluded |

Host×client surfaces:

| Combo | Observed | Surface and config owner |
| --- | --- | --- |
| B (Linux .13) Claude Code | 2026-12-06: `claude --version` 2.1.335, `/home/hyunyoun/.local/bin/claude`, CLI in a terminal, user `hyunyoun` | Repository adapters `.claude/` (generated, provider adapter `.claude/provider.md`); user settings are not changed by this task |
| B (Linux .13) Codex | 2026-12-06: `codex --version` codex-cli 0.173.0, `/home/hyunyoun/.local/bin/codex` | Repository `.codex/config.toml` (memory off only); user `~/.codex` not changed |
| A (Windows .22) Claude Code | NOT_OBSERVED (no host access) | Collect: version, native vs WSL, user, settings and managed policy, `NODE_EXTRA_CA_CERTS` or OS trust |
| A (Windows .22) Codex | NOT_OBSERVED (no host access) | Collect: version, native vs WSL, sandbox or permission profile, `CODEX_CA_CERTIFICATE`/`SSL_CERT_FILE` |

On B the gate host names resolve to 192.168.0.13, and the HOME mkcert root is installed in the system trust (`/usr/local/share/ca-certificates/mkcert_development_CA_…crt`). `NODE_EXTRA_CA_CERTS`, `SSL_CERT_FILE` and `CODEX_CA_CERTIFICATE` are unset in this session. The helper does not depend on them: it pins the CA file it is given.

###### T02 Common helper (PR #1507)

`scripts/operations/agent-service-call.py` over `scripts/lib/ops/agent_service_call.py` is the one entry point for both clients. The repository had no agent HTTP helper or MCP client config before this change.

- **Input:** a registered service and operation, plus a JSON payload on stdin.
- **Operations:**
  - SearXNG `search` (`GET /search`, only `q`, `pageno`, `language`, `time_range`, `safesearch`)
  - Firecrawl `search`, `scrape`, `map`, `crawl`, `status`
  - Crawl4AI `crawl` (`static` or `render`)
- **Origins:**
  - Fixed: `https://{searxng,firecrawl,crawl4ai}.hy.home.arpa`.
  - `https://api.firecrawl.dev` is allowed only as the Firecrawl fallback origin.
  - No URL, header, method or command is accepted from the caller.
- **Transport:**
  - TLS is verified against the HOME CA file alone (public CAs only for the cloud fallback).
  - No redirect, no proxy, one attempt.
  - Timeouts exceed the gate deadlines: Firecrawl search 14 s (policy step 2a; the gate stops at 12 s; 20 s before v18), cloud search 8 s (step 2b), scrape 80 s, map 40 s, crawl 20 s, status 15 s; Crawl4AI static 35 s, render 50 s; SearXNG 20 s.
  - Request bodies are capped at 32 KiB and responses at 4 MiB.
  - Crawl POSTs carry an `Idempotency-Key`.
- **Credentials:** read from files the owner provides. They never appear in argv, output or the budget record.
- **Outcomes:** `OK`, `REDIRECT_REFUSED` (SearXNG without Basic gets the SSO page, which is not treated as success), `AUTH_REFUSED`, `RATE_LIMITED` (with `Retry-After`), `UNKNOWN_OUTCOME` (504 or no answer; never retried, never failed over), `TRANSIENT_NETWORK`, `TLS_REFUSED`, `UPSTREAM_UNAVAILABLE`, `UPSTREAM_ERROR`, `PAYMENT_REQUIRED`, plus the gate's `X-Diagnostic-Id`.
- **Exit codes:** 0 OK, 2 refused before sending, 1 any other outcome.
- **Security review fixes (`087663968`):** the automated commit review found two MEDIUM issues in the first commit `30f489914`, both fixed at the root.
  - Payload passthrough: Firecrawl payloads were forwarded with any keys (`webhook`, `headers`, `actions`, private or `*.hy.home.arpa` URLs). Each operation now rebuilds its payload from an allowlist: search `query`, `limit` 1..10; scrape `url`, `formats`, `onlyMainContent`; map `url`, `limit` 1..100; crawl `url`, `limit` 1..10; Crawl4AI 1..5 `urls` and `profile_id`. Every target URL must pass a mirror of the gate's `check_url`, which also keeps internal URLs off the cloud route.
  - Budget bypass: `limit` was trusted and credits were counted after the call. Now credits come from the validated payload (at least 1), are reserved under a lock before the call, and are refunded only when the call surely did not run (connection or TLS failure, or a 4xx refusal including 402). A 504, a timeout or a 200 stays spent.
  - CodeQL (PR #1507) flagged the test's `startswith` URL checks as incomplete URL substring sanitization (high, test code only). The test now compares the parsed scheme, host and path exactly (`6d323f388`); the helper is unchanged.

###### T02 v18: the helper consumes the search provider policy

v18 D-AGENT-T02 makes this Task the single writer of the helper code that consumes `search-provider-policy.json` (TSK-0047). The policy declared the ledger fields as `PLANNED_OUTPUT` for this helper; they now exist in `agent_service_call.Budget`:

- **Ledger:** the budget file carries `account`, `unit` (`credits`), `policy_version` (`1.1.0` since 2026-12-11), `period_start` and `period_end` (the provider's billing cycle with an offset, never local midnight), `limit` (this host's lease of the pooled agents share of 50; the leases on .13 and .22 sum to at most 50), `used`, `exhausted` and `calls`. Each call entry has `request_id`, `at`, `operation`, `operation_hash` (SHA-256 of the validated payload, never the query text), `max_cost`, `state`, then `outcome`, `cost`, `provider_request_id` and `settlement_ref` on settlement.
- **States:** an entry is written as `RESERVED` under the directory lock and atomically replaced (`fsync`, `os.replace`) before the request leaves. It settles as `CONFIRMED` (cost 0 when provably unbilled, the reserved cost on `OK`) or `UNKNOWN` (cost kept, never refunded or resent elsewhere). A process that dies after reserving leaves `RESERVED`, which counts as spent.
- **Refund proof (investigated):** `urllib` wraps every `OSError` raised while connecting or sending the request in `URLError`, so a timeout or reset during the send was refunded as if nothing had been sent; errors from reading the answer (`RemoteDisconnected`, `IncompleteRead`) escaped the helper entirely. Now only a refused connection, a failed name lookup or a rejected certificate (`SSLCertVerificationError`) count as unsent; every other transport error is `UNKNOWN_OUTCOME`, as the policy's `outcome_rules.UNKNOWN` requires. The self-hosted gate's connect timeout therefore no longer triggers the cloud fallback.
- **Refusals before a call:** a corrupt or unreadable file, a wrong type (a boolean is not a number), `used` outside `0..limit`, a unit or policy version mismatch, calls that do not add up to `used`, an unknown state, a time outside the billing period or a clock behind the last entry all return `SKIPPED_LEDGER` with no external call. The old three-key format is refused the same way, so an owner's existing budget file has to be recreated in the new format before the cloud fallback works again.
- **Rate limit:** a cloud 429 is refunded and stores `not_before` from `Retry-After` (seconds or HTTP date) or, without one, 60 s marked `not_before_estimated`; until then the helper returns `SKIPPED_RATE_LIMITED`.
- **Budgets:** Firecrawl search uses the step 2a budget (14 s, above the gate's 12 s deadline) and the cloud search the step 2b budget (8 s); with these the helper's two steps stay inside the 50-second total. The 90 % cap is applied once at the account (900 credits) and the 50-credit agents share is the final cap; the helper adds no margin.
- **Not in the helper:** Tavily, Exa and Parallel (steps 3a, 3b and 4) and the Tavily → Exa guard belong to the n8n orchestration (D-N8N); the helper never calls them. SearXNG (step 1) is a separate operation the agent chooses; the SearXNG gate's own 15-second deadline is above the policy's 12-second step budget, which is a difference for the D-TUNE or SearXNG gate owner, not changed here.
- **Not implemented:** one logical ledger shared across hosts. The policy allows fixed leases instead, and each host's file holds its lease; the owner keeps the two leases within 50.

Native settings are proposed, not applied (provider adapter rule: no user-global or ignored local settings changes):

- **Claude Code:** one Bash permission for the helper in the user's own settings, and `NODE_EXTRA_CA_CERTS` only if a Node-side tool needs it. The helper itself uses `--ca-file`.
- **Codex:** network allowed only for the four host names on 443 in the installed sandbox or permission profile, without full access.
- **Windows:** both clients use native Windows Python 3.12+, or WSL with its own CA and DNS. Native and WSL are reported as separate surfaces.

###### T03 Per-consumer least privilege (design; owner-run in stage 2)

New consumers, one per host×client so each can be revoked alone:

| Consumer | SearXNG Basic user | Firecrawl gate | Crawl4AI gate |
| --- | --- | --- | --- |
| `claude-b`, `codex-b`, `claude-a`, `codex-a` | one user each | operations `search`, `scrape`, `map`; expiry 2027-03-06 | operation `crawl`, profile `static` only (`render` on request) |

- **Shared OS account:** two clients under the same OS account have separate credentials but no process-level secret isolation. That is stated, not claimed away.
- **SearXNG share (superseded by decision J):** before PR #1512 the gate gave any user not named in `LIMITS` the default share (6 a minute, burst 2, concurrency 1) inside the 15-a-minute global total. Four agent users therefore cannot exceed 15 together, but they compete with Hermes and OpenClaw for it. Proposal: name the agents in `LIMITS` with a smaller share (for example 3 a minute, concurrency 1 each) so Hermes keeps its 9. Owner decision required.
- **Interface ledger:** the consumer rows are added in stage 2, when the credentials exist. A row for a consumer that does not exist yet is not written.

Owner commands (stage 2, after approval, from the repository root):

```bash
umask 077
d="$HOME/.config/hy-home/agent-credentials"
mkdir -p "$d"
for c in claude-b codex-b claude-a codex-a; do
  for s in firecrawl crawl4ai; do
    f="$d/${s}_${c}_token.txt"
    [ -s "$f" ] || openssl rand -hex 32 | tr -d '\n' > "$f"
  done
  f="$d/searxng_${c}_password.txt"
  [ -s "$f" ] || openssl rand -hex 24 | tr -d '\n' > "$f"
done
ls -1 "$d"

c=secrets/tools/firecrawl/firecrawl_gate_consumers.json
b="$c.bak-$(date -u +%Y%m%dT%H%M%SZ)"
cp -p -- "$c" "$b"; echo "backup: $b"
python3 - "$c" "$d" firecrawl '["search","scrape","map"]' <<'PY'
import hashlib, json, pathlib, sys
path, folder, service, ops = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3], json.loads(sys.argv[4])
with open(path, "r+", encoding="utf-8") as f:   # same inode: the gate re-reads it
    data = json.load(f)
    for cid in ("claude-b", "codex-b", "claude-a", "codex-a"):
        token = (folder / f"{service}_{cid}_token.txt").read_text().strip()
        row = {"id": cid, "token_sha256": hashlib.sha256(token.encode()).hexdigest(),
               "status": "active", "expires_at": "2027-03-06T00:00:00Z", "operations": ops}
        data["consumers"] = [x for x in data["consumers"] if x["id"] != cid] + [row]
    f.seek(0); f.truncate(); json.dump(data, f, indent=2); f.write("\n")
for x in data["consumers"]:
    print(x["id"], x["status"], x.get("expires_at"), ",".join(x["operations"]))
PY
```

- **Crawl4AI:** the same block applies with `c=secrets/tools/crawl4ai/crawl4ai_allowed_consumers.json`, service `crawl4ai` and operations `["crawl"]`. Each row also gets `"profiles": ["static"]` and no `expires_at`, because the Crawl4AI gate has no expiry field.
- **SearXNG:** after PR #1512 is applied, the owner adds the four agent users. Values are never printed.

  ```bash
  umask 077
  d="$HOME/.config/hy-home/agent-credentials"
  h=secrets/auth/traefik/traefik_searxng_api_htpasswd.txt
  hb="$h.bak-$(date -u +%Y%m%dT%H%M%SZ)"
  cp -p -- "$h" "$hb"; echo "backup: $hb"
  for c in claude-b codex-b claude-a codex-a; do
    f="$d/searxng_${c}_password.txt"
    [ -s "$f" ] || openssl rand -hex 24 | tr -d '\n' > "$f"
    printf '%s:%s' "$c" "$(cat "$f")" > "$d/searxng_${c}_basic.txt"
  done
  { grep -v -E '^(claude-a|claude-b|codex-a|codex-b):' "$h"
    for c in claude-b codex-b claude-a codex-a; do
      htpasswd -iBn "$c" < "$d/searxng_${c}_password.txt" | head -1
    done; } > "$h.new" && chmod 640 "$h.new" && mv "$h.new" "$h"
  cut -d: -f1 "$h"
  docker compose --profile core up -d --no-deps --force-recreate traefik
  ```

  - `searxng_<client>_basic.txt` is the `user:password` file the helper reads. `cut` should list hermes, openclaw and the four agent users.
  - Rollback: `cat -- "$hb" > "$h"`, then recreate Traefik.
- **Rollback:** `cat -- "$b" > "$c"`, with `$b` still holding the exact backup path printed above, never a placeholder.
- **Windows delivery:** Windows pulls the two `-a` credential sets by scp into a current-user-only folder. They are then deleted on B, as with the hermes token on 2026-12-06.
- **Revocation:** set `"status": "revoked"` in place, or delete the htpasswd line and recreate Traefik.

###### T04 agent → n8n (design; depends on D-N8N stage 2)

- **Route:**
  - A separate machine origin with a fixed production webhook.
  - The example `n8n-agent.hy.home.arpa` stays PLANNED until its DNS, TLS, route and workflows exist.
- **Gateway:**
  - It authenticates the four consumers and allows only listed method, path, workflow, input schema and body size.
  - It drops caller identity headers and injects the backend HeaderAuth.
  - No UI, `/rest`, metrics, DB, queue, worker or runner sits behind this origin.
- **Calls:**
  - Read and list scopes only where the installed version, issued keys and project roles are verified.
  - Retry, stop, create, update, delete and activate use separate profiles.
  - `POST /api/v1/workflows/{id}/run` is not used as a general input API.
  - Webhook acceptance, worker execution and business completion are reported separately, with a request or execution ID. A 200 or 202, or an HTTP timeout, is not completion.
- **Order:** after the n8n 3.4.4 wave (PR #1492, not before 2026-12-11 17:19 KST) and D-N8N stage 2, so the boundary is built on the version it will run.
- **Draft workflow (2026-12-06, draft PR stacked on #1508):** `infra/07-workflow/n8n/workloads/search-tools/agent-gateway.json` (`hyhAgentGateway1`, inactive) is the n8n side of this boundary.
  - One POST webhook per consumer (`hyhome-agent/{claude-a,claude-b,codex-a,codex-b}`), each with its own HeaderAuth credential `hyhome-agent-<consumer>` referenced by name in `binding.json` (no literal; revoke one consumer by deleting its credential).
  - A request allowlist: keys `op`, `query`, `crawler`, `max_urls`, `idempotency_key`; `op` is `search` or `search_and_collect`; query 1–256 characters without control characters; `max_urls` 1–3; `allow_cloud` cannot be sent and is forced false (the agent helper owns the cloud fallback).
  - Idempotency (atomic since 2026-12-06, owner standing instruction): node `Claim Request` runs one parameterised Postgres statement, `INSERT INTO agent_gateway.requests (consumer, idem_key, op) VALUES ($1, $2, $3) ON CONFLICT (consumer, idem_key) DO NOTHING RETURNING 1 AS claimed`; no returned row means the key was already claimed and the request gets 409 `DUPLICATE_REQUEST`, so two simultaneous requests with the same key can no longer both pass (the earlier Data Table get+upsert could). Owner prerequisite before registration: apply `agent-gateway.sql` (idempotent) in the n8n database on mng-pg as `postgres` — schema `agent_gateway`, table `requests` (primary key `(consumer, idem_key)`, CHECKs on consumer, key length and op), role `n8n_agent_gateway` (LOGIN, NOINHERIT, CONNECTION LIMIT 5, only USAGE on the schema and SELECT/INSERT on the table) — set its password from an owner-generated secret file without printing it, and create the n8n Postgres credential `hyhome-agent-gateway-pg` for that role. mng-pg has no project engine, so this follows the manual SQL path of `app-db-account.py` for `--cluster mng`. Retention: claims older than 7 days are pruned by the owner (`DELETE … WHERE created_at < now() - interval '7 days'`).
  - It may call only `hyhSearxngSrch01` and `hyhSearchCollect` and has no HTTP Request node; execution timeout 170 s; no execution data saved; the reply keeps outcomes and gate diagnostic ids and drops any token, authorization, cookie, secret or key field; refusals return 400 `INVALID_REQUEST <field>`, sub-workflow failures 502 with the failure class and diagnostic id.
  - The separate machine origin above stays PLANNED; until it exists the webhook path is reachable only where n8n's webhook route already is, and the workflow stays inactive.

###### T05 16-row acceptance plan

| Rows | Stage-1 state | Runtime prerequisites |
| --- | --- | --- |
| B × {Claude, Codex} × {SearXNG, Firecrawl, Crawl4AI} (6) | SOURCE_READY (helper and tests, PR #1507) | Owner creates the consumers (T03). Firecrawl also needs the client-disconnect gate fix applied after 2026-12-07 10:08 KST (#1499). Then the real client invokes the helper. |
| A × {Claude, Codex} × {SearXNG, Firecrawl, Crawl4AI} (6) | NOT_RUN (no host access) | Same, plus the Windows work order below |
| {A, B} × {Claude, Codex} × n8n (4) | BLOCKED | D-N8N stage 2 and the T04 gateway |

Each row passes only when the real Claude Code or Codex chooses and runs the helper and its consumer id and diagnostic id match the gate log. Each row is checked for:

- normal operation;
- a missing or revoked credential;
- another consumer's job;
- an extra operation or profile;
- an oversized body;
- a wrong CA or host name;
- timeout, 429 and challenge handling, with no blind POST retry.

Windows work order (owner and the Windows agent):

1. Record for each client: version, native or WSL, run-as user, settings and managed policy files (names only), and HTTP runtime (Python version).
2. Copy the HOME root CA (`rootCA.pem`, SHA-256 `25:32:26:DD:…:C1:F7:BF:FA`) to a current-user-only path. Check that `*.hy.home.arpa` resolves to 192.168.0.13 (NRPT).
3. Pull the helper files from the merged commit. Pull the `-a` credentials by scp into the current-user-only folder. Set no credential in argv or the environment.
4. Allow only the helper command in each client's permission settings. Do not change sandbox or full-access settings beyond what the installed version supports for the four host names on 443.
5. For an optional Firecrawl cloud fallback: put the cloud key in a file, and a budget file `{"account": "firecrawl-cloud:agents", "unit": "credits", "policy_version": "1.1.0", "period_start": "<billing cycle start, ISO 8601 with offset>", "period_end": "<next cycle start>", "limit": 25 (this host's lease, owner decision 2026-12-11), "used": 0, "exhausted": false, "calls": []}` (v18 ledger, T02). Pass `--cloud-credential-file`, `--cloud-budget-file` and `--public` only for public content.
6. Run the 16-row checks above, one call per check, and report UTC, client version, consumer, operation, outcome and diagnostic id.

###### v19 native rows: Linux .13 Claude Code (2026-12-11)

v19 prompts 11 and 12. These are real calls made by a Claude Code session on Linux .13 (user `hyunyoun`) through the single helper `scripts/operations/agent-service-call.py`, with this client's own `claude-b` credentials from `~/.config/hy-home/agent-credentials/` (0700, values not printed) and the public HOME root CA; no cloud fallback was offered (no `--public`, no budget file). Public fixtures only (E18):

- SearXNG `search` (`q` "example domain iana"): `OK`, HTTP 200, 44 results, `search_status` `PARTIAL_SUCCESS` (some engines failed), diagnostic `b651ecb383bb4fd6a2be2af425ff1f6b`. PASS for this row.
- Firecrawl `scrape` (`https://example.com/`): `OK`, HTTP 200 through the self-hosted gate, diagnostic `694cb00293624b3fb8ce8c7b46ec6bea`. PASS for this row.
- Crawl4AI `crawl` (`https://example.com/`, `profile_id` `static`): two calls, both HTTP 504 `UNKNOWN_OUTCOME` at the 30 s gate deadline (gate log `59a4e0f4…` 30,326 ms and `29ddaaa2…` 30,032 ms). The first started a cold-pool browser at request time; the second reached that browser after 3 s and still did not finish, while the egress proxy allowed the page and Chromium's background connections. FAIL for this row; the cause (page load past the remaining time) goes to D-TUNE, and the 30 s deadline the owner kept is not raised. Not retried automatically.
- Three earlier attempts were refused locally before sending (no CA file; payload keys `query` and `profile` instead of `q` and `profile_id`): helper validation, not service faults.
- Codex on Linux .13 and both clients on Windows .22 stay `NOT_RUN`: they need their own native client, so the `codex-b` credential was not used from this session. The n8n rows wait for W3.
- v20 (2026-12-11 12:16 KST): the Crawl4AI `static` row was run again by the same native Claude Code client and consumer: `OK`, HTTP 200, gate diagnostic `a26cf2bf62564ec4bd9257276ff52aa0`, about 2 s including a new browser (E19). The 08:34 failures are kept; TSK-0045 E21 traces them to a saturated HDD at that hour, not to the client, the gate or egress. Linux .13 Claude Code is now PASS for SearXNG, Firecrawl and Crawl4AI (3 of 16 rows); Codex on Linux .13 (`codex-cli` 0.173.0 is installed) and both clients on Windows .22 stay `NOT_RUN` until the owner runs them in their own sessions; the 4 n8n rows wait for W3.

###### Owner decision: agent Firecrawl leases (2026-12-11)

The owner split the pooled 50 Firecrawl cloud credits of the four agents 25/25: Linux .13 (`claude-b`, `codex-b`) 25 and Windows .22 (`claude-a`, `codex-a`) 25. `search-provider-policy.json` 1.1.0 records them as `agents_host_leases`, the helper pins `POLICY_VERSION` 1.1.0, and a test keeps the leases within `agents_pooled`. Each host's budget file holds `limit` 25. No budget or cloud key file existed when the version moved (none on Linux .13), so no ledger was stranded. Cloud calls stay `NOT_READY` until the real account, allowance and billing period are verified.

###### v20 D-AGENT T04: n8n gateway on 3.4.4 (2026-12-11)

The gateway draft was rebuilt on the merged D-N8N stage 1 (PR #1508, main `1074f4262`): the n8n upgrade (W3), the current search-provider policy and the PostgreSQL `search_budget` ledger.

- **One generator:** `search-tools/generate.py` now also writes `agent-gateway.json`, and a stale-file test fails when the committed JSON differs from its output. Its Postgres nodes use the generator's node version and form (one bind value per expression).
- **Approved workflows only:** the gateway runs only `hyhSearxngSrch01` and `hyhSearchCollect`, with `allow_cloud` always false. It has no HTTP Request node, no Data Table and no second budget; any Firecrawl cloud use stays inside the search flows and their `search_budget` reservation.
- **Credentials:** each consumer authenticates to its own webhook with its own HeaderAuth credential `hyhome-agent-<consumer>`, named only in `binding.json`. The n8n admin API key, backend gate tokens and the SMTP, Telegram and Gmail credentials are never bound or returned; the reply drops any token, authorization, cookie, secret or key field. The workflow stays inactive and no delivery workflow is activated for tool acceptance.
- **Acceptance ledger (`agent-gateway.sql`):** schema `agent_gateway`, one row per consumer and idempotency key with the request's SHA-256 (never the query) and a state of `ACCEPTED`, `SUCCEEDED`, `FAILED` or `UNKNOWN`.
  - `accept`, `settle`, `status`, `reconcile` and `expire` are SECURITY DEFINER with a fixed `search_path`. PUBLIC is revoked on the schema, the table and every function. Role `n8n_agent_gateway` gets schema USAGE and EXECUTE on `accept`, `settle` and `status` only, with no table privilege; `reconcile` stays with the owner.
  - A request runs only when `accept` inserted its row. A lost response, slow worker, cancel or re-request with the same key and request gets 409 `DUPLICATE_REQUEST` with the recorded state and is never run again; the same key with another request gets 409 `IDEMPOTENCY_KEY_REUSED`.
  - `settle` moves only an `ACCEPTED` row, so `UNKNOWN` is never overwritten. The gateway waits 170 s while the collect child may run 300 s; an `ACCEPTED` row unsettled after 15 minutes turns `UNKNOWN` and is never resent.
- **Result and status:** the recorded state comes from the child's typed outcomes. `SUCCEEDED` and `NO_RESULTS` give `SUCCEEDED`; any `UNKNOWN_OUTCOME` gives `UNKNOWN`; another typed failure gives `FAILED`. A thrown child error is `FAILED` only with a typed class, otherwise `UNKNOWN`. The new `op: status` with the idempotency key returns the caller's own row; the consumer is the authenticated webhook's, so no other consumer's request is visible (404 `NOT_FOUND`).
- **Stays with the owner:**
  - importing the five flows inactive;
  - creating the four agent gateway credentials and `hyhome-agent-gateway-pg`;
  - the live apply of `agent-gateway.sql` (and `budget.sql`) in the n8n database, with the role password from a secret file;
  - activation after review, and the native n8n calls from Claude Code and Codex for the 4 n8n rows of the 16-row plan.

###### Owner decision: defer the agent gateway credentials (2026-12-11)

Asked whether the four Header Auth credentials `hyhome-agent-claude-a`, `-claude-b`, `-codex-a` and `-codex-b` are needed now, the owner chose to defer them. They are required by T04 and the four n8n rows of T05, but nothing can call the gateway yet: `agent-service-call.py` supports only SearXNG, Firecrawl and Crawl4AI, no client is configured for the `hyhome-agent/<consumer>` webhooks, and the agent machine origin is still PLANNED. The gateway also adds no capability the agents lack: its two operations are the SearXNG search and search-and-collect they can already reach directly. Creating the values now would only add unused secrets to keep and rotate.

`hyhAgentGateway1` was imported inactive and `hyhome-agent-gateway-pg` exists (role `n8n_agent_gateway` with database CONNECT). The four n8n rows stay DEFERRED; the four credentials are created, bound and handed to their clients when the machine origin and a caller exist, and those rows run then.

###### v20 native rows: Linux .13 Codex (2026-12-12)

The owner ran Codex in its own session on Linux .13 (`codex exec -m gpt-5.6-terra`; the account rejects the globally configured `gpt-6.1-sol` and the Registry's `gpt-5.6-sol`, so the model was chosen for this run only and no configuration changed). Codex chose the single helper with the `codex-b` credential files and the public HOME root CA, public fixtures only, no cloud, no retry. Each call matches a gate line for `consumer=codex-b`:

- SearXNG `search`: `OK` 200, 61 results, `SUCCEEDED` (`a90aadc8…`). PASS.
- Firecrawl `scrape`: `OK` 200 (`87bb467f…`). PASS.
- Crawl4AI `crawl` (`static`): `OK` 200, `SUCCEEDED` (`8bb102af…`). PASS.
- Firecrawl `crawl` (outside the agent scope): 403 `POLICY_DENIED` at the gate (`b94cf4a9…`). Refusal as designed.

Earlier the same day, from this session with random fake credentials, all three gates answered 401 `AUTH_REFUSED` (00:02:47 KST; Firecrawl `8123e337…`). With the Linux Claude Code rows (E18, E19) six of the twelve direct rows pass; the six Windows rows stay open and the four n8n rows stay deferred.

###### Owner decision: Codex on hold (2026-12-12)

The owner ended the Codex subscription and put Codex on hold. The three Windows Codex rows (`codex-a`) are DEFERRED by the owner and are not counted as failures; the Linux Codex rows passed earlier the same day (E27) and stand. The `codex-a` and `codex-b` gate credentials stay as issued (expiry 2027-03-06); revoking them is the owner's choice when the hold becomes a retirement. The only open direct rows are the three Windows Claude Code rows (`claude-a`); the four n8n rows stay deferred.

###### v20 native rows: Windows .22 Claude Code (2026-12-12)

The owner ran Windows Claude Code with the `claude-a` files already on B (`C:\Users\hy\.config\hy-home\agent-credentials\`, sizes 57, 64 and 64 bytes as recorded in E15), the helper copied from A and the public HOME root CA. Gate lines for `consumer=claude-a`: SearXNG 200 `SUCCEEDED`, 50 results (`248617c7…`); Firecrawl scrape 200 (`9a0104f1…`); Crawl4AI 200 `SUCCEEDED` (`224788ba…`, from the gate log because the helper read the diagnostic ID from headers only, fixed in #1658); Firecrawl crawl 403 `POLICY_DENIED` (`9d79a194…`). The direct rows close at nine PASS and three DEFERRED (Windows Codex, owner hold); the four n8n rows stay deferred.

###### n8n rows not applicable (2026-12-12)

Owner decision in this session, 2026-12-12 22:3x KST: the four `agent → n8n` rows are not applicable and the native matrix is 12 rows (SearXNG, Firecrawl and Crawl4AI × Claude Code and Codex × Linux .13 and Windows .22). Reason: the agents already reach the three gates directly (9 rows PASS, Windows Codex 3 rows DEFERRED); the n8n path would add only the budget ledger, idempotency and the combined search-and-collect, at the cost of a new machine route, four webhook credentials and a helper operation. The agent gateway flow `hyhAgentGateway1` stays imported and inactive with no route; the planned machine origin (T04) is not built. The spec wording of AC-0052 states the 12-row matrix. Reopening needs a new owner decision.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0048 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0048 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0048 | in-progress | completed | #owner-decision-2026-12-16 |

###### Owner decision 2026-12-16

Source: user

The owner, @buenhyden, answered the P17 decisions in chat on 2026-12-16 (about 09:45 KST) with "D1 A, D2 A, D3 A, D4 as recommended, D5 as recommended, D6 accept". D5 as recommended carries AC-0063 forward: its open observation, the `crawl4ai crawl` 504 `UNKNOWN_OUTCOME` at the 30 s deadline in E18 (2026-12-11) and again under HDD IO load in E31 (2026-12-15), is carried to `docs/05.operations/03.runbooks/09.ai-and-search/0091-crawl4ai.md` (Unverified Conditions) with its rerun. AC-0063 is therefore `not-required`, decided by @buenhyden; it is not accepted. Its other required rows are PASS or resolved (PASS E17, E19 and E24 to E30; E16 resolved by E17, E23 by E24). E18 and E31 keep their FAIL text; the owner's D2 closure, as recorded in TSK-0072, covers them at P17's Stage 03 retirement. AC-0052 stays accepted as recorded on 2026-12-06. W51 has PASS rows and W62's only criterion is `not-required`, so this Task is completed.

##### Blockers and Decisions

- **Decided (J):** the SearXNG agent pool, 7:4:4; apply PR #1512 after 2026-12-07 10:08 KST with owner approval; tell Hermes first.
- **Decided (K):** one shared Firecrawl free-plan key, 150 credits per client budget, monthly owner reset. Corrected 2026-12-10 (v4 §9, TSK-0047 decision 7): 150 is the n8n share only; the agents on both hosts share one pooled 50 (never 50 per host, never 150 per client), Hermes 400 and OpenClaw 200. Per `search-provider-policy.json` 1.0.0 the cloud keys have no Compose consumer; the helper implements Firecrawl 2a/2b, n8n's search workflow is #1508 (open), and the Windows search order belongs to the installed Hermes/OpenClaw extension points, so the earlier "Tavily/Exa/Parallel are n8n orchestration" and "Windows-only credential" wording is history.
- **Fallback key handling (2026-12-06):** the owner obtained the Firecrawl cloud, Tavily, Exa and Parallel API keys; their values were never read here. No Compose service uses them and the self-hosted gate never calls the cloud (POL-0113-R3/R6), so they stay out of `.env`, `.env.example` and `secrets/`; the owner stated they were removed from `.env` on Linux the same day. They are client-held credentials, like the agent credentials above and the Hermes Firecrawl token (only the gate's hash list, AI-021, is cataloged), so the secret catalog and the public registry get no rows: the catalog mirrors this host's `secrets/` and `.env` metadata only. On Linux only the Firecrawl cloud key returns: in the agent credential file `$HOME/.config/hy-home/agent-credentials/firecrawl-cloud.key` (mode 0600, read through `--cloud-credential-file`, created after the D-STORAGE t1 with the other stage-2 credentials) and as an owner-created n8n credential (D-N8N stage 2). Tavily, Exa and Parallel are Windows-only: Hermes and OpenClaw hold them in their own credential store (D-CLIENT).
- **Owner decision:** Firecrawl and Crawl4AI scopes for agents (proposal: Firecrawl `search`, `scrape`, `map`, no crawl jobs; Crawl4AI `static` only).
- **Owner run:** the stage-2 credential commands and Windows delivery.
- **Owner decision (recorded):** Firecrawl self-hosted first, cloud only as a free-credit fallback, superseding the earlier self-hosted-only message.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0052 | W51 | observation | HOME B, 2026-12-06, `ef906eed8` | docker compose, claude, codex, getent | `docker compose --env-file .env.example --profile '*' config --services`; `claude --version`; `codex --version`; `getent hosts <gate>.hy.home.arpa` | 0 | PASS | 90 root services vs the package's 93 (5 removed, 2 jobs added); B clients 2.1.335 and 0.173.0; gate names resolve to .13; HOME CA in system trust | true | - |
| E02 | AC-0052 | W51 | automated | New test before the module existed | Python 3.12 unittest | `python -m unittest tests.lib.ops.test_agent_service_call` | 1 | FAIL | Witnessed RED: the test module failed to import `scripts.lib.ops.agent_service_call` | true | - |
| E03 | AC-0052 | W51 | automated | Branch `feat/agent-service-helper` | Python 3.12 unittest | `python -m unittest tests.lib.ops.test_agent_service_call` | 0 | PASS | 14 tests at the first commit: fixed origins only, refusals, request shapes, no proxy or redirect, typed outcomes with one attempt, SSO page not passed on, credential never in output, gate first, fallback only on unavailability, no cloud for private content or jobs, budget margin and 402 stop, record without query text, CLI refusals | true | E02 |
| E05 | AC-0052 | W51 | automated | The security tests against the first commit `30f489914` | Python 3.12 unittest | `python -m unittest tests.lib.ops.test_agent_service_call` | 1 | FAIL | Witnessed RED for the review findings: 5 failures and 2 errors (payload allowlist, public URLs, bounded limits, cloud origin for jobs, reserve-before-call, refund rule) | true | - |
| E06 | AC-0052 | W51 | automated | Branch head `087663968` | Python 3.12 unittest | `python -m unittest tests.lib.ops.test_agent_service_call` | 0 | PASS | 19 tests OK | true | E05 |
| E07 | AC-0052 | W51 | automated | The new share and pool tests against `main` | Python 3.12 unittest | `python -m unittest tests.validation.test_searxng_gate` | 1 | FAIL | Witnessed RED: the 7:4:4 share test failed and the pool test errored on `POOLS` | true | - |
| E08 | AC-0052 | W51 | automated | Draft PR #1512 head `1f8ad0815` | Python 3.12 unittest | `python -m unittest tests.validation.test_searxng_gate` | 0 | PASS | 26 tests OK; the four agent users drain one bucket while hermes is untouched | true | E07 |
| E09 | AC-0052 | W51 | automated | Draft PR #1512 head `1f8ad0815` | Python 3.12 unittest, ruff, markdownlint, document metadata | `python -m unittest tests.validation.test_p02_service_contracts`; ruff; markdownlint; metadata check-changed | 0 | PASS | contract suite OK (71 with the gate suite); ruff clean; markdownlint 0; metadata 0 violations | true | - |
| E04 | AC-0052 | W51 | automated | Branch head | script manifest check, workflow-contract tests, ruff, markdownlint | `check-script-manifest.py`; `python -m unittest tests.lib.gate.test_github_workflow_contract`; `ruff check`; `ruff format --check`; markdownlint | 0 | PASS | manifest valid; 64 tests OK; ruff clean; markdownlint 0 errors | true | - |
| E10 | AC-0052 | W51 | automated | Gateway test with `agent-gateway.json` moved aside, branch `feat/d-agent-gateway` | Python 3.12 unittest | `python -m unittest tests.validation.test_n8n_agent_gateway.GatewayScope` | 1 | FAIL | Witnessed RED: `FileNotFoundError` for the gateway workflow | false | - |
| E11 | AC-0052 | W51 | automated | Branch `feat/d-agent-gateway` (stacked on #1508); official `n8nio/n8n:3.4.4@sha256:239af82b…`, `--network none`, throwaway encryption key | Python 3.12 unittest, node 26, Docker | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_n8n_agent_gateway -v` | 0 | PASS | 7 tests OK in 222 s: scope, per-consumer HeaderAuth webhooks, only the two approved sub-workflows, bounded wait, reply stripping, the Validate code accepting one request and refusing nine (consumer, extra keys, `allow_cloud`, op, control character, short key, `max_urls`, crawler, search keys); the five flows import inactive into n8n 3.4.4; no `agw-` container left | false | - |
| E12 | AC-0052 | W51 | automated | `fix/agent-helper-budget-margin`, test before the fix | Python 3.12 unittest | `python -m unittest tests.lib.ops.test_agent_service_call` | 1 | FAIL | Witnessed RED: `test_budget_limit_is_the_final_cap` refused a 50-credit reservation on a 50-credit budget (the extra 10 % margin capped it at 45) | true | - |
| E13 | AC-0052 | W51 | automated | `fix/agent-helper-budget-margin`, branch head | Python 3.12 unittest, ruff | `python -m unittest tests.lib.ops.test_agent_service_call` | 0 | PASS | 20 tests OK: the budget file limit is the final cap (50 of 50 allowed, the 51st refused), concurrent reservations still cannot overrun, 402 still stops the cloud path; ruff clean | true | E12 |
| E14 | AC-0052 | W51 | observation | HOME, 2026-12-07 03:18–03:25 UTC, owner-run T03 commands; verification with the claude-b credential passed by curl stdin config, never printed | docker CLI, curl, gate logs | T03 owner commands; `docker compose --profile core up -d --no-deps --force-recreate traefik`; unauthenticated, wrong-Basic and claude-b requests to each gate | 0 | PASS | Backups `firecrawl_gate_consumers.json.bak-20261207T031800Z`, `crawl4ai_allowed_consumers.json.bak-20261207T031825Z`, `traefik_searxng_api_htpasswd.txt.bak-20261207T031849Z`. Firecrawl rows claude-b, codex-b, claude-a, codex-a active, expiry 2027-03-06, operations search, scrape, map; Crawl4AI rows the same four active, operation crawl, profile static; htpasswd users hermes, openclaw and the four. Traefik: old container `c19918df5f2b` did not stop in 10 s (SIGKILL 03:19:39Z) and stayed Dead; new container `8d8ecb296e51` started 03:21:21Z healthy; ingress outage about 03:19:29–03:21:21Z (about 2 min); afterwards Hermes OTLP 56 x 200 and OpenClaw 9 x 200. At 03:25:44Z no credential or wrong Basic: searxng 401, crawl4ai 401, firecrawl 401 (gate lines AUTH_REQUIRED); claude-b: searxng 200 (78 results, diagnostic `527e865f93004bcdb308cd2a10122927`), crawl4ai `/crawl` static example.com 200 (`663ba48a2c6946a1b954ffc67bcfe0ed`), firecrawl `/v2/scrape` 200 success (`6dc5bc95dada48708804affa63f399b6`) | false | - |
| E15 | AC-0052 | W51 | observation | Windows .22 and HOME, 2026-12-07 about 12:3x KST, owner-run delivery; sizes only, no content read | scp, file sizes | Owner `scp` of the claude-a and codex-a sets from A into a current-user-only folder on B; deletion of the A originals | 0 | PASS | Sizes on B: Firecrawl and Crawl4AI tokens 64 B each (claude-a, codex-a); SearXNG passwords 48 B each; Basic files 57 B (claude-a) and 56 B (codex-a), equal to user length + 1 + 48. The claude-a and codex-a originals are deleted on A, whose folder now holds only the eight claude-b and codex-b files | false | - |
| E16 | AC-0063 | W62 | automated | The new helper tests against `main`'s helper (`c0de929a9`) | Python 3.12 unittest | `python -m unittest tests.lib.ops.test_agent_service_call` | 1 | FAIL | Witnessed RED: 1 failure (transport outcomes) and 14 errors (new ledger API, policy version, step budgets) | true | - |
| E17 | AC-0063 | W62 | automated | Branch `feat/d-agent-v18-ledger` | Python 3.12 unittest | `python -m unittest tests.lib.ops.test_agent_service_call` | 0 | PASS | 31 tests OK: refund proof, UNKNOWN on send-phase and answer-phase errors, ledger states and fields, refusals, period and clock guard, reservation before the call, 429 hold, step budgets, policy version | true | E16 |
| E18 | AC-0063 | W62 | observation | Linux .13, 2026-12-11 08:33–08:37 KST; Claude Code session, consumer `claude-b`, public fixtures, no cloud fallback | `scripts/operations/agent-service-call.py` with `--ca-file` (HOME root CA); gate logs | `searxng search`; `firecrawl scrape`; `crawl4ai crawl` twice | 1 | FAIL | SearXNG OK 200 (44 results, PARTIAL_SUCCESS, `b651ecb3…`); Firecrawl OK 200 (`694cb002…`); Crawl4AI 504 UNKNOWN_OUTCOME twice at the 30 s deadline (`59a4e0f4…`, `29ddaaa2…`) | true | - |
| E19 | AC-0063 | W62 | observation | Linux .13, 2026-12-11 12:16 KST; Claude Code session, consumer `claude-b`, public fixture, no cloud fallback | `scripts/operations/agent-service-call.py` with `--ca-file`; gate and Crawl4AI logs | `crawl4ai crawl` (`https://example.com/`, `profile_id` `static`) | 0 | PASS | `OK` 200, gate `a26cf2bf…` `results=SUCCEEDED`; Crawl4AI new cold-pool browser, fetch 1.06 s | true | - |
| E20 | AC-0052 | W51 | automated | New atomic-claim test against the previous `agent-gateway.json` (HEAD before the change) | Python 3.12 unittest | `python -m unittest tests.validation.test_n8n_agent_gateway` | 1 | FAIL | Witnessed RED: `test_idempotency_is_one_atomic_postgres_claim` found `n8n-nodes-base.dataTable` in the gateway | true | - |
| E21 | AC-0052 | W51 | automated | Branch `feat/d-agent-gateway` with the Postgres claim | Python 3.12 unittest; `HYHOME_INTEGRATION=1` isolated import (official n8n 3.4.4, `--network none`) | `python -m unittest tests.validation.test_n8n_agent_gateway` | 0 | PASS | 8 tests OK (1 Docker-only skipped), then `IsolatedImport` OK: all five flows import inactive; no `agw` container left | true | E20 |
| E22 | AC-0052 | W51 | observation | Throwaway `agw2-pg` from the mng-pg image `hy-home/mng-pg:18.7-pgbackrest2.60.1`, `--network none`, 2026-12-06 | psql 18 | `agent-gateway.sql` applied twice; session A `BEGIN; <claim>; pg_sleep(3); COMMIT` as `n8n_agent_gateway`, session B the same claim 0.5 s later | 0 | PASS | DDL idempotent (second run only NOTICEs); A returned `claimed=1`; B blocked about 2.7 s until A committed and returned 0 rows; one row per key; `UPDATE` as the role was refused (permission denied); container removed | true | - |
| E23 | AC-0063 | W62 | automated | New gateway tests on `be21b3031` (merge of main `1074f4262`) before the change | Python 3.12 unittest | `python -m unittest tests.validation.test_n8n_agent_gateway` | 1 | FAIL | Witnessed RED: 19 tests, 6 failures and 5 errors (no generator output, no `status` op or settlement, no SECURITY DEFINER functions, postgres typeVersion 2.6, `$json` in Typed Error), 5 skipped | true | - |
| E24 | AC-0063 | W62 | automated | Branch `feat/d-agent-gateway` worktree on `be21b3031` with the change placed, generator run | Python 3.12 unittest, node | `python -m unittest tests.validation.test_n8n_agent_gateway` | 0 | PASS | GREEN on the same check: 19 tests OK, 5 skipped (Docker classes). With `test_n8n_search_tools`, `test_p03_runner_consumers`, `test_github_workflow_contract` and `test_surface_ownership` also run: 111 tests OK, 10 skipped | true | E23 |
| E25 | AC-0063 | W62 | automated | Same copy; throwaway PostgreSQL from the research-mail test image and `hyhome/n8n:3.4.4-local`, `--network none`, throwaway encryption key | Python 3.12 unittest, Docker | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_n8n_agent_gateway.GatewayLedgerSql tests.validation.test_n8n_agent_gateway.IsolatedImport` | 0 | PASS | 5 tests OK in 308 s: one execution per caller key, another consumer's key separate, the same key with another request a conflict, UNKNOWN never overwritten, status by the caller only, an expired ACCEPTED row UNKNOWN without a re-run, no table access or reconcile for the gateway role, one winner of two concurrent accepts; the five flows import inactive into the n8n image; no container left | true | - |
| E26 | AC-0063 | W62 | observation | Owner answer in this session, 2026-12-11 KST; n8n CLI import | n8n | `import:workflow` of `agent-gateway.json`; `SELECT id, active FROM workflow_entity` | 0 | PASS | Gateway imported inactive; four agent Header Auth credentials deferred by the owner; n8n rows DEFERRED until a caller and the machine origin exist | true | - |
| E27 | AC-0063 | W62 | observation | Linux .13, 2026-12-12 13:18:51–13:18:59 KST; owner-run Codex session, consumer `codex-b`, public fixtures, no cloud | `scripts/operations/agent-service-call.py` with `--ca-file`; gate logs | `searxng search`; `firecrawl scrape`; `crawl4ai crawl`; `firecrawl crawl` | 0 | PASS | Three OK 200 and one 403 `POLICY_DENIED`, each matched to its gate line; unauthenticated 401 at all three gates | true | - |
| E28 | AC-0063 | W62 | observation | Owner decision in this session, 2026-12-12 KST | n/a | Owner decision | 0 | PASS | Codex held (subscription ended); Windows Codex rows DEFERRED; Linux Codex E27 stands; credentials unchanged | true | - |
| E29 | AC-0063 | W62 | observation | Windows .22, 2026-12-12 14:15:02–14:15:33 KST; owner-run Claude Code session, consumer `claude-a`, public fixtures, no cloud | `agent-service-call.py` with `--ca-file`; gate logs | `searxng search`; `firecrawl scrape`; `crawl4ai crawl`; `firecrawl crawl` | 0 | PASS | Three OK 200 and one 403 `POLICY_DENIED`, each matched to its gate line; direct rows 9 PASS, 3 DEFERRED | true | - |
| E30 | AC-0063 | W62 | observation | Owner decision in this session, 2026-12-12 22:3x KST | Task records, live n8n (read only) | Decision recorded; `hyhAgentGateway1` inactive; no route to `/webhook/hyhome-agent/*` | 0 | PASS | Matrix 12 rows: 9 PASS, 3 DEFERRED (Windows Codex) | true | - |
| E31 | AC-0063 | W62 | observation | Linux .13, 2026-12-15 12:16:35Z (UTC); consumer `claude-b`; retest of E18 under HDD IO pressure (loadavg 10.5, IO some avg10 32 %) | `scripts/operations/agent-service-call.py` with `--ca-file`; gate logs | Retest of E18's calls through `agent-service-call.py` | - | FAIL | `crawl4ai crawl` again 504 UNKNOWN_OUTCOME after 30.45 s, diagnostic `927f401dacbc4e2880034ee7675216b5`, cold browser; exit code not recorded. Does not resolve E18 | true | - |

##### Resolution Links

E03 resolves E02, E06 resolves E05, E08 resolves E07, E13 resolves E12, E17 resolves E16, E21 resolves E20 and E24 resolves E23, each with the same suite after the change.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0052 | accept | accepted | E01,E03,E04,E06 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0063 | accept | not-required | E17,E19,E24,E25,E26,E27,E28,E29,E30 | #owner-decision-2026-12-16 | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- 2026-12-06: the owner approved the agent consumer scope as proposed (direct message): Firecrawl operations `search`, `scrape` and `map` only (no `crawl`); Crawl4AI profile `static` only (operation `crawl`); SearXNG through the pooled agents share of 4 a minute (draft PR #1512, decision J), applied after 2026-12-07 10:08 KST with approval, after Hermes is told its share is now 7.
- 2026-12-06: the owner listed the Crawl4AI consumers (names, status, operations and profiles only): `hermes`, `openclaw` and `n8n`, all active, operations `["crawl"]`, profiles `["static", "render"]`. n8n therefore needs no new Crawl4AI consumer.
- Stage 2:
  - After the D-STORAGE t1 comparison (2026-12-07 10:08 KST), the owner creates the four consumers with the commands in this Task, together with applying #1512 and the gate client-disconnect fix #1499.
  - The B rows run with the real clients. The A rows run per the Windows work order.
  - The n8n rows follow D-N8N stage 2 and the T04 gateway.
  - The consumer rows are added to the interface ledger.
- 2026-12-06: the owner accepted AC-0052 (direct message, "AC-0052 수용"); stage-2 items stay as listed above.
- 2026-12-07: the four consumers exist and claude-b passed the gate probes (E14); the interface ledger now carries `CL-CLAUDE-A`, `CL-CODEX-A`, `CL-CLAUDE-B` and `CL-CODEX-B` (repository lettering; consumers claude-b, codex-b, claude-a and codex-a). The claude-a and codex-a sets are on Windows and deleted on Linux (E15). Open: Windows use of the claude-a and codex-a credentials and codex-b are not yet exercised; each matrix row still passes only when the real Claude Code or Codex runs the helper and its diagnostic ID matches the gate log.
- 2026-12-10 (v18 D-AGENT): AC-0063 is pending owner acceptance. Before the cloud fallback is used again, each host owner recreates its budget file in the v18 format (step 5); the old format is refused (`SKIPPED_LEDGER`), which only stops the cloud fallback. The 16 rows are unchanged: no Claude Code or Codex native tool call has been recorded yet with a matching diagnostic ID; claude-b's gate probes (E14) were owner-run curl. The B rows need the owner to run the helper from Claude Code and Codex on .13 with the B credential paths (Claude does not read credential files); the A rows need the Windows work order after the D-CLIENT recovery on .22; the n8n rows wait for W3 and the T04 gateway (D-N8N).
- 2026-12-15: Owner accepted on 2026-12-15 subject to E18; recorded as pending because an accepted criterion needs no unresolved required observation (SDLC acceptance). E18 (the live `searxng search`, `firecrawl scrape` and `crawl4ai crawl` twice through `agent-service-call.py`) stays FAIL; E19 ran only one `crawl4ai crawl`, a narrower command, so it does not resolve E18. A rerun of E18's exact calls with the `claude-b` credential is an owner-run live check.
- 2026-12-15: the retest (E31) failed again on `crawl4ai crawl` (504 UNKNOWN_OUTCOME at the 30 s deadline, cold browser under IO pressure), so E18 stays open and AC-0063 stays pending.

#### Handoff

##### Promotion Receipt

The fixed-origin helper and its tests (PR #1507); the 16-row plan; the per-consumer design and owner commands; the Windows work order.

##### Next Owner

@buenhyden for the share and scope decisions and the credential run; the Windows agent for the A rows; D-N8N for the n8n consumer contract; D-CLIENT keeps Hermes and OpenClaw.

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
