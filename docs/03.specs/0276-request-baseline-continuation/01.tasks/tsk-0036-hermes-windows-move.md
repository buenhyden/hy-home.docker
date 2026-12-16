---
title: "Hermes Move to Windows Task"
version: "0.28.0"
type: "sdlc/task"
status: "cancelled"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0036"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-04"
cancellation:
  reason: "Cancelled on 2026-12-16 (owner P17 decision D5): the remaining Windows B and HOME items of AC-0038 are carried forward to REQ-0027 and the hermes-blog-ingestion README, and TSK-0072 records AC-0038 as not-required"
  authorization_ref: "#owner-decision-2026-12-16"
  criteria_disposition:
  - criterion: 38
    successor: "SPEC-0276-TSK-0072"
---

# Hermes Move to Windows Task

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

Own AC-0038 and W37 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-04 (KST) the user asked, in this chat, to move and reinstall the Hermes agent from this host (192.168.0.13) on the Windows server 192.168.0.22, and to investigate, list, change and complete what the Docker workspace needs for it. In this chat the user then chose: a Traefik OTLP route for Hermes telemetry with the research metrics sent as OTLP ("Traefik OTLP route (권장)"); to shut down and delete the Hermes dashboard ("hermes dashboard 는 종료하고 삭제한다."); to move only Hermes and its research-report plugin, keeping the attester and Publisher on A ("plugin만 이동 (권장)"); to remove the loopback publications only after the cutover is confirmed ("전환 확인 후 제거 (권장)"); and that Hermes is being installed on native Windows ("hermes는 native windows로 이전을 진행중이며, native windows에 설치한 후 진행중이다."). Work runs on branch `feat/hermes-windows-move`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### PR verification follow-up, 2026-12-07

Independent review found that failure to start the DNS reader thread escaped
as RuntimeError and could stop the entire attester. It now becomes a transient
DNS failure after the child is killed and reaped. Synthetic evidence tests now
bind the version to a supplied trusted test policy registry and reject a
shortened required list. This registry is test input, not a distributed or
authenticated provider policy. The existing queue proposal now states the
durable inbox and cursor atomicity needed after partial-page interruption.
Native service-manager execution, deployed Gateway responses and ACKs, Windows
and an actual Hermes n8n/Mailpit workflow remain unobserved.

###### Attester DNS and proposed Gateway contracts, 2026-12-07

The Linux Attester now resolves each hostname in a separate bounded child,
preserves every returned address for the existing public-address vetting,
and terminates and reaps the child on a deadline. The isolated helper is
included only in the Attester release. A DNS timeout remains a transient
`dns` failure. The five-second budget is per lookup and does not share the
fetcher's 20-second deadline: a last lookup may extend it by up to that budget.
Process creation and kill/reap have OS-dependent duration. Installed systemd
behavior and live DNS are not established by local synthetic tests.

Proposed queue v2, not a current Gateway contract: allocate a durable explicit
non-reused sequence and report revision, and bind opaque page tokens to a
restore epoch, lane and high-water mark. Atomically advance the lane cursor
only after every page item is committed to a durable inbox or retry record;
replay an interrupted page without losing or silently duplicating work.
Keep terminal history while excluding
it from new work; expose released quarantines as a new revision and due
retries in a separate lane. Reserve 50 of each 100 run slots for new work and
50 for due retries, reallocating unused slots. This gives each lane an
opportunity only under finite backlog and available processing capacity.
An older DB restore must change an independently maintained epoch; without
that fence or when signed state and Gateway history disagree, hold for
reconciliation rather than rescan and re-sign. A v1 fallback cannot claim v2
fairness. Joint tests must cover over 10 pages, 1,000 terminal rows, 100
repeated failures, partial-page crashes and restarts, retry, release, VACUUM,
stale tokens and restore.
SQLite's implicit rowid can change under VACUUM; an in-database AUTOINCREMENT
counter alone does not witness rollback to an older backup. SQLite describes
[rowid persistence](https://www.sqlite.org/rowidtable.html) and
[AUTOINCREMENT](https://www.sqlite.org/autoinc.html); the restore-epoch
requirement is an inference from restoring the database containing that state.

Proposed producer v2, not implemented: authenticate direct Hermes and
Publisher with separate ingress paths and credentials, strip untrusted routing
claims at n8n, and have Gateway derive and store the authenticated principal.
If same-host principal compromise must also be resisted, bind a distinct
producer signature to the exact request digest, tuple, target, version and
idempotency key; the existing Publisher companion signature and Attester
signature are not Gateway producer authentication. Test principal swapping,
spoofed headers, key revocation and rotation, identical replay and cross-
principal conflicts. Existing legacy records remain authentication unknown;
cross-principal recovery and rollout/rollback require joint agreement.
[RFC 9421](https://www.rfc-editor.org/rfc/rfc9421.html) is a reference for
HTTP signature components and replay considerations, not a claim that the
existing signature implements that standard.

Candidate evidence remains a proposal: Gateway persisted and an independent
Vault ACK are both required for the exact tuple and required report Export;
only policy-selected reference Exports are added. Agree the policy-version to
required-list binding, two issuers, event and observation times, clock,
freshness, and waiting/held/conflict/unobservable states. Gateway `updated_at`
is not the receiver's pre-ACK `recorded_at`, and neither proves Vault path or
byte equality. Those remain a Windows operator observation and are not given
to the sender. No production observation, submission or sending was performed.

Read-only GitHub check of merge `a4f31f73725f76325603b6617f743a5b655eec95`
showed main-security and all three CodeQL analyses successful; candidate-core,
candidate-documents, candidate-routing and candidate-quality were skipped on
that merge commit. The required candidate checks passed on PR head
`d8aa6d1010df7cee370e51f739b59b6376ac6170`, not as merge-commit candidate runs.
The approved Windows ZIP, manifest and member hashes remain unobserved. Produced later on 2026-12-07 from this merge (E56); Windows native tests remain open.

###### Offline evidence proposal follow-up, 2026-12-07

The email test model now exercises a versioned policy with a required report
and selected references, matching manifest hashes, distinct synthetic ACK IDs,
separate issuer labels, and bounded observation age. A missing or stale
observation is not ready. The synthetic versioned reservation invokes this
classifier; the older single-ACK model remains separately testable. The model
uses the same maximum age for events and observations as a conservative test
assumption, not an agreed expiry. It does not authenticate issuer labels,
implement a Gateway API, run an n8n worker or test Mailpit. The Gateway owner
must agree the actual issuer, clock,
freshness and policy contracts before production use.

Read-only review also identified starvation when 100 earlier active retries
consume the run's report budget, in addition to the 1,000 terminal-item case.
Gateway ordering, terminal retention, due retry fairness and restore epochs
need a joint contract; the local attester alone cannot supply it. At that time,
the Linux attester DNS deadline was also open; the later implementation above
does not establish installed behavior. Producer identity separation, production response
observations and approved Windows bundle and native tests remain open. No
service, credential or production state was changed.

###### Exact token-home traversal, 2026-12-07

Independent read-only re-review found two remaining home-path mismatches:
lexical `abspath` collapsed `..` before POSIX symlink traversal, and a Windows
resolved home containing literal variable syntax could be expanded again in
the child. Relative paths are now anchored without collapsing components; the
Windows child passes its resolved token home directly to the token loader.
Synthetic regressions cover both cases. Windows drive-relative homes that
cannot be anchored to the current drive are refused; native Windows behavior
and deployment remain unobserved.

###### Supervised child explicit home, 2026-12-07

Read-only PR review found that a Windows `HERMES_HOME` referring to another
environment variable could expand differently after the child environment was
filtered. Relative explicit homes could also resolve against the child's
different working directory. The parent now resolves only the explicit home
path before child startup and retains the size limit; it does not forward the
referenced environment variable. Synthetic regressions cover both cases and
expanded-length refusal. Native Windows behavior remains unobserved.

###### Supervised child home suffix, 2026-12-07

PR review found that the supervised child dropped `HERMES_DATA_DIR_SUFFIX`.
On Windows, when `HERMES_HOME` is unset, this could make the child select a
different Hermes home and miss the gate token. The child now preserves the
suffix under the same environment size bound; a synthetic Windows-home test
failed before the fix. Native Windows installation and execution remain
unobserved.

###### Windows deadline regression cases, 2026-12-07

The Windows-only suite now includes a flat-bundle source child that must join
its Job and reject loopback, a timed child that must be reaped, and a
same-process Windows lock contention case that verifies no attempt is written
before lock acquisition and that a later retry succeeds. The current Linux
runner skips the native Windows modules. These additions are test cases, not
evidence that Windows Job, ACL, lock or process cleanup has passed on the
target Windows installation.

###### Hermes Windows migration follow-up, 2026-12-07

The owner-provided follow-up distinguishes the local source from an approved
merge and asks for independent Windows bundle and A installation evidence.
The cited cross-check reports starvation of a new report after 1,000 older
quarantined entries in the candidate's ten-page limit; the live Gateway query
and 409 response remain unobserved. The email evidence proposal requires the
daily report's exact Export ID and manifest digest plus an independent Vault
ACK, with referenced items required only under an agreed versioned policy.
No provider contract, Mailpit execution or production sending is established.
The earlier business #494, Firecrawl #516 and DevOps history must not be
rerun or resent. A owns its existing observability; the existing A Grafana
and Alertmanager path is the recommendation for Linux normal-state review.
Only a newly submitted eligible 2026-12-08 scheduled report can be checked
against the ledger after its exact identifiers arrive. The follow-up does not
authorize deployment, operational tests, schedule changes or sending.

###### Collection lock deadline, 2026-12-07

The plugin now passes one monotonic deadline through run-lock acquisition and
the supervised fetch. A busy or expired lock cannot start a fetch or write an
attempt; after an attempt is recorded, an expired child budget keeps that
attempt and permits the existing bounded retry. Non-finite budgets are refused.
Lock polling, process creation, cleanup, and other OS operations mean this is
not a strict wall-clock bound. Native Windows lock and Job behavior and the
separate A Attester DNS path remain unobserved. Direct non-plugin callers keep
their existing optional deadline behavior.

###### Blog-data handoff, 2026-12-07

The receiver's review requests a stable queue sequence and terminal/retry/
restore contract, producer principals verified by the Gateway, and versioned
read-only evidence binding persisted ingestion to independently issued ACKs
for the required report and referenced exports. It distinguishes pending,
held, conflict and unobserved states. Its checkout query may return quarantined
rows; the SQL used by the live Gateway is not observed. Gateway `persisted`
denotes the SQLite commit, not a Vault ACK. Verify the live flat quarantine
response and the Publisher's successful-response/replay binding separately;
the provided handoff does not authorize production probes or SMTP tests.

###### Fixed Crawl4AI gate endpoint, 2026-12-07

The user chose to permit only the default Crawl4AI gate address. An unset,
empty or exactly matching `CRAWL4AI_GATE_URL` uses that address; all other
values are refused before reading the bearer or opening a connection. This
intentionally removes support for alternate gate URLs. Windows configuration
and bundle rollout remain unobserved; an existing alternate setting would
stop the fallback after deployment. Exact URL matching does not protect an
environment in which DNS or trusted CA settings are independently compromised.

###### Supervised plugin collection, 2026-12-07

The plugin now injects a supervised source fetcher into the existing collection
record flow. One child executes direct and fallback fetches; the parent uses a
90-second budget, bounded IPC, process cleanup, and validates the returned
URL, content length and digest. The bundle allowlist includes the helper.
Synthetic tests cover process timeout, oversized output, failure preservation,
hash mismatch, long configuration refusal and isolated bundle bootstrap. No
native Windows process test or live service observation has been made. The
following deadline design records its original unimplemented state; this
implementation does not change the separate A Attester DNS path or the
unresolved gate URL authorization policy.

A later independent review found that the 90-second budget starts after
`collect` acquires its per-run index lock. Lock contention is unbounded and
sequential calls may accumulate wait time. A follow-up must choose and test a
single deadline covering lock acquisition and child execution, preserving
attempt accounting and release/recovery semantics. The local gate endpoint
fix above addresses only the URL authorization portion of this review.

###### Source collection deadline design, 2026-12-07

The current gate's socket timeout does not limit a whole body read. A local
socket-pair experiment with a 0.08-second socket timeout received eight bytes
at 0.04-second intervals in 0.281 seconds. The restricted shell could create
the pair but denied its send; the successful observation used an unrestricted
local shell and did not contact a service. This isolates the socket behavior;
it is not a live Crawl4AI measurement.

Proposed implementation: while `collect` holds its run index lock, supervise
the existing direct fetch and its single fallback together in an owned child.
The parent must bound child execution, terminate and reap it on timeout or
cancellation, and accept only a size-bounded, schema-checked result. The child
must retain HTTPS, pinned vetted public addresses, no-proxy/no-redirect gate
behavior, TLS verification, size limits and the original primary failure on
fallback failure. `collect` already records one attempt before fetching; a
timeout must not publish a receipt, roll back that attempt, or start another
one silently. Process startup is outside the child communication
timeout; Python does not guarantee that process creation itself is interruptible
([Python subprocess](https://docs.python.org/3/library/subprocess.html#subprocess.run)).

Do not copy the webhook child environment unchanged: the collection path uses
`HERMES_INTERNAL_ZONE`, `CRAWL4AI_GATE_URL`, `HERMES_HOME` and potentially
private CA configuration. Define and validate a minimal explicit configuration
transfer without weakening the internal-zone or TLS rules. Do not put the gate
token in argv, environment, logs, or an unbounded child response. Bound both
IPC directions and revalidate the result and digest in the parent. Reuse the
existing Linux parent-death/process-group and Windows Job patterns only after
adapting their different endpoint and size contracts. Windows Job membership
must be established before passing the token; its behavior needs native tests
([Microsoft Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects)).

The independent security review also found that the current gate URL override
accepts an arbitrary HTTPS host before attaching the bearer. If a principal can
change that override without authorization to read the token, it could direct
the bearer to another endpoint. Actual environment write permissions and
exploitability are unobserved. The design must establish an operator-approved
endpoint/authority policy before sending credentials, including how legitimate
overrides work; do not weaken the webhook transport to accept this endpoint.

Before implementation acceptance, test delayed DNS, slow headers, successful
and HTTP-error body trickles, response and IPC limits, token non-disclosure,
primary failure preservation, process creation and assignment failures,
timeout/interrupt/parent death cleanup, lock release, bundle allowlists and
native Windows cancellation. Select a deadline against actual caller scheduling
and startup overhead instead of calling it a hard wall-clock limit. This
plugin-only design would not fix the separate A Attester DNS path. It remains
unimplemented; no runtime or Windows acceptance is claimed.

###### Multi-export evidence model, 2026-12-07

The latest handoff asks for separate report and used-reference ACK conditions.
A tests-only classifier now distinguishes synthetic ready, waiting, held,
conflict and unobserved outcomes for a supplied required Export ID set. It is
not connected to the existing single-ACK reservation model, n8n, Gateway or
Vault. The identities, authentication, required-list source, observation
completeness, freshness and state precedence remain proposed rather than
provider-agreed. The Windows Vault year/month path is receiver-internal and
does not change Export format; read and ACK permissions remain separate. A
different scheduled account needs a native check of current-user DPAPI access.
The independent security review found no blocking issue; simultaneous held
and conflict conditions have only a synthetic priority, not an agreed contract.

###### Queue parser and follow-up review, 2026-12-07

An excessively nested Gateway queue response raised an uncaught
`RecursionError`. The reader now reports the existing `queue_shape` error;
the regression reproduced the error before the fix. This is a local change,
not an Attester deployment or a change to the Gateway contract.

The Crawl4AI fallback's 60-second socket timeout is not a whole-request
deadline. A slow response can retain the collection lock beyond it; name
resolution also has no end-to-end deadline. A follow-up should design a
supervised fetch process covering resolution, connection and response reads,
preserve the existing size, TLS, credential and redirect boundaries, and
verify cancellation and cleanup on both Linux and native Windows. Process
creation itself needs an explicitly stated limit. No timeout fix is claimed.

Next, Blog-data and A must agree on a stable queue sequence and terminal,
retry, unquarantine and restore semantics before changing queue progression.
Separately verify producer identity and the durability/idempotency of a
successful attestation response. An email consumer remains a synthetic model
until independent persisted and Vault ACK evidence, access separation and
restore reconciliation are established.

###### Gateway quarantine contract review, 2026-12-07

The Blog-data handoff identified a regression in `ccf14e6e5`: the Attester
accepted the nested synthetic example but rejected the flat error object in
the pinned response schema. It now accepts only the strict flat
`{"error":"REPORT_QUARANTINED"}` object on 409. Actual Gateway behavior remains
unobserved. A synthetic two-run, ten-page queue test reproduces starvation;
it does not fix fairness. Stable provider sequencing, terminal handling,
retry preservation, unquarantine recovery and restore rules remain joint
Blog-data/Attester work; the current SQLite rowid cursor is not persisted.

###### Dependency remediation and isolated email design, 2026-12-07

The owner requested remediation of the existing cryptography findings and an
isolated email consumer design with synthetic validation. The Publisher and
Attester lock now selects `cryptography==50.0.2`, within `>=50.0.2,<51`;
the lock's hashed artifacts are preserved. The Linux and Windows x64 wheels
were hash-checked, but native Windows installation and execution remain
unobserved. The Windows research plugin bundle does not install this lock.

The workload README records a proposed separate disabled email consumer.
The tests-only model uses hypothetical matching Gateway and Vault ACK evidence,
an independent temporary SQLite ledger and a synthetic sink. The provider's
actual evidence and report-level ACK contract, production permissions,
external sender fencing, n8n execution and Gmail delivery are not established
by the model. No operational service, route, credential or recipient changed.
An old backup from before a reservation can omit its send history; preventing
duplicate delivery after that rollback needs non-rollback external history and
reconciliation before resumption, which the model does not implement. Matching
synthetic fields also does not authenticate independent evidence issuers.

###### Source and receipt review, 2026-12-07

The user requested a review and local repair of Hermes blog ingestion. At base
`2f88246a3`, source fetching accepted multicast addresses because Python marks
them global; n8n accepted malformed receipt IDs; and the Attester treated any
409 body containing the quarantine text as terminal. The local fix rejects
multicast after IPv4 mapping, validates the Gateway UUID shape, and reads the
quarantine error code with the existing strict JSON parser. External research:
[OWASP SSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html).
No Gateway or Windows export contract is changed. Blog-data still owns the
queue cursor/terminal acknowledgement or compaction contract and producer
identity binding. Deployment and current Windows acceptance remain separate.

###### Inventory

In this repository host A is Linux 192.168.0.13 and host B is Windows 192.168.0.22 (task packages name them in reverse; `host_identity` keeps the IP and OS as the identity). Hermes was recorded only on A (`CL-HERMES-A`). What ties it to A:

| Area | Coupling on A | Action |
| --- | --- | --- |
| Search | SearXNG loopback `127.0.0.1:8890` | Hermes on B uses `searxng-api` with its own Basic user (D-SEARX-H01); loopback removed after the cutover |
| Crawl | Crawl4AI loopback `127.0.0.1:11235`; `publisher/source_collection.py` hard-codes it and the plugin carries that module | Hermes on B uses `crawl4ai-api` with its own bearer (D-NET-H01); plugin change in phase 2 |
| Telemetry | Alloy hermes receiver on loopback `127.0.0.1:4320` | New Traefik route `hermes-otlp.<domain>` (source `HERMES_OTLP_SOURCE_IP`, Alloy bearer) |
| Research metrics | Plugin writes `~/backups/metrics/hermes_research.prom` for A's node-exporter; alerts and the dashboard read it | Phase 2: the plugin sends the same metric names as OTLP metrics through `hermes-otlp` |
| Research webhook | `hermes-webhook-source` admitted only `HOST_LAN_BIND_IP` | Admits `HERMES_WEBHOOK_SOURCE_IP` (B) and, until the cutover, A (Linux Hermes and a Publisher dispatch of A's outbox) |
| Dashboard | systemd unit on A, Traefik `hermes.yml` to `10.250.1.128:9119`, own Keycloak OIDC client | Route removed; unit, EnvironmentFile entry and Keycloak client retired by the owner (HERMES-MOVE-H02) |
| Model | Hermes on A called Ollama on B at `http://192.168.0.22:11434/v1` | On B it uses the local `127.0.0.1:11434` |
| Plugin runtime | Private record store with POSIX-only calls (`fcntl`, `dir_fd`, `O_NOFOLLOW`, `fchmod`); Linux deploy scripts (`systemctl`, `$HOME/.hermes`) | Phase 2: Windows port of the store, paths and deploy steps |
| Attester, Publisher | systemd and `/opt/hermes-*` on A, attestation routes allowlisted to A | Stay on A; the attester reads its queue through the Gateway API and fetches sources itself |
| Identity | `CL-HERMES-A` in the interface ledger and the Wiki consumer contract | New `CL-HERMES-B` on B; the Wiki principal keeps its stable ID `client-hermes-a` and now names `CL-HERMES-B` on B |
| Trust and DNS on B | Windows Root store with the HOME CA and NRPT to 192.168.0.13 (NET-W03-H03) | Reused; the Hermes Python runtime must use the Windows store |

###### Phase 1: server side (this change)

- `hermes-otlp.yml`: `POST /v1/traces|metrics|logs` on `hermes-otlp.<domain>` from `HERMES_OTLP_SOURCE_IP` to `alloy:4320`; own host because OpenClaw sends from the same address. Traefik receives `HERMES_OTLP_SOURCE_IP` and `HERMES_WEBHOOK_SOURCE_IP` (`.env.example` 192.168.0.22).
- `hermes-webhook.yml`: B plus A until the cutover. `hermes.yml` is deleted.
- Interface ledger: `hermes-otlp` row, webhook row, dashboard row and flow FL-09 removed, FL-03 is the attester's, FL-23 is Hermes on B, `CL-HERMES-B` added, `CL-HERMES-A` marked as moving, handoffs HERMES-MOVE-H01 (cutover) and H02 (dashboard retirement). The B acceptance script expects the dashboard host 404, the Hermes OTLP route 401 and the webhook at n8n authentication.
- Route auth map and GDE-0079, the Traefik dynamic and Alloy READMEs, the Alloy comment, the workload README and route tests, the Wiki consumer contract, and the SearXNG, Alloy, Crawl4AI and Ollama operations documents follow.

###### Firecrawl engine selection (D-FIRE research, 2026-12-06)

Source: the pinned API commit `7666c1f9ae8720a6bba271e0f60b6a217f8a5210` (tag v2.11.162, `api.Dockerfile`), `apps/api/src/scraper/scrapeURL/engines/index.ts` and `apps/api/src/controllers/v2/types.ts`.

- **Engines on this self-host:** with `PLAYWRIGHT_MICROSERVICE_URL` set and no fire-engine, the list is `playwright` then `fetch`. Engines that support the requested feature flags are sorted by support score, then quality: `playwright` quality 20, `fetch` quality 5. So `playwright` always runs first; `fetch` is only the fallback. The 04:19 test (E27, about 20 s for `example.com`) matches this.
- **Per-request option:** the v2 scrape schema has `fastMode: z.boolean().prefault(false)`, which sets the feature flag `useFastMode` (priority 90). `playwright` does not support that flag and `fetch` does, so with `fastMode: true` only `fetch` qualifies — no browser.
- **Trade-offs:** `fetch` runs no JavaScript and does not support `waitFor`; pages that render client-side come back empty or partial. `fastMode` is not described in the public scrape reference (<https://docs.firecrawl.dev/api-reference/endpoint/scrape>, checked 2026-12-06), so it is source-level behaviour of this tag, not a documented contract.
- **Gate:** `firecrawl_gate.py` `SCRAPE_KEYS` does not include `fastMode`, so clients cannot select it today.
- **Recommendation (no code change here):** add `fastMode` to the gate's scrape allowlist as a boolean in a D-FIRE change, and let clients ask for it on known static pages with a fallback to the default (browser) scrape when the result is `EMPTY`. Keep the default unchanged. Hand-off to D-TUNE: measure scrape latency and CPU with and without `fastMode` on the same URLs before it becomes a client default. Re-check the behaviour when the Firecrawl pin changes (D-UPGRADE).

###### Owner decision 2026-12-16

Source: user

On 2026-12-16 (about 09:45 KST) the owner, @buenhyden, answered the P17 decisions with "D1 A, D2 A, D3 A, D4 as recommended, D5 as recommended, D6 accept", and at 10:11 KST directed "오늘 안으로 P17까지 완료하는 것을 목표로 하여 권장안을 검토하여 진행한다". D5 for AC-0038: the items still open under Remaining Conditions (the Windows B start, settings, plugin install, sample metric, ownership and DACL fixes, the non-elevated QA rerun that E13 needs, the Firecrawl base URL pin and authenticated cutover; on HOME the webhook allowlist and frozen metrics file clean-up and the `main`-revision route observation that E04 needs) are carried forward to `docs/01.requirements/0027-home-development-host.md` (Verification Method) and `infra/07-workflow/n8n/workloads/hermes-blog-ingestion/README.md` (Purpose). This Task is cancelled; its successor for AC-0038 is [TSK-0072](tsk-0072-a13-accept-610.md), which records AC-0038 as not-required. All evidence keeps its text; E04 and E13 stay FAIL as history.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0036 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0036 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0036 | in-progress | cancelled | #owner-decision-2026-12-16 |

##### Blockers and Decisions

- 2026-12-04: the owner chose the OTLP route, the dashboard retirement, plugin-only move, loopback removal after cutover and native Windows (see Inputs and Authority).
- The research-report plugin cannot run on native Windows unchanged; phase 2 ports it before the cutover. Until then Hermes on B can search and crawl through the gates but not submit research reports through the plugin.
- Apply order: this checkout is Traefik's live `dynamic/` source, so Traefik is recreated with `HERMES_OTLP_SOURCE_IP` and `HERMES_WEBHOOK_SOURCE_IP` in the same step as the checkout moves to the merged files (E04).
- Hermes, OpenClaw and blog-data all send from 192.168.0.22, so source allowlists no longer tell them apart; each route's bearer or Basic user does.
- 2026-12-04, owner decisions after the move: the first research submission is a scheduled run (the plugin refuses a run without a scheduled instant, `scheduled_instant_required`, and that control stays); reports go only to the Gateway until the delivery helpers are rewritten from the staged copy (no newer copy was found on A or B); the unencrypted Hermes backup zip on B was deleted before the qa-auditor `.env` was restored from it, so that `.env` is still the overwritten 35-byte file and must be rebuilt by the owner; the four API keys in it and blog-data's `export_read`/`export_ack` tokens are kept, accepting possible exposure; the receiver and Hermes keep one Windows account; the missing 12-05 reports are accepted.
- Hand-offs to Hermes on B and to blog-data are workspace notes outside the repository; this Task records only their outcomes.
- 2026-12-04 evening, owner decisions for B: the gateway runs non-elevated; the five Administrators-owned entries were reassigned (E18); the research jobs run in a dedicated Hermes profile without the sending credentials and without sending instructions, with the terminal kept; the owner confirmed this on B at 22:41 KST, superseding the earlier plan to move the credentials off B, and accepts that the same Windows account can still read the default home's files; the research jobs' `TMPDIR` and `TEMP` point at `research-tmp`; the missing auto-start shim (`Hermes_Gateway.vbs`) is replaced by a non-elevated start. The gateway restart, plugin install and job resume still need approval.
- 2026-12-07 ~23:00 KST, owner decision ("ADR 개정 후 플러그인 수정 (권장)"): ADR-0060 is amended in place to 1.1.0. From plugin 0.4.7 a newly finalized report has CRLF turned into LF at the plugin's first store and submit boundary; a lone CR stays, and stored copies (the source_quality retry path), Outbox entries, receipts, Exports and ACKs are never normalized or re-hashed. Reason: Windows Hermes writes CRLF and Obsidian saves Vault notes with LF, so the note's source block drifted from `source_sha256` (Blog-data replies of 2026-12-07 22:40 and 22:45 KST). The Windows plugin ZIP built from #1532 is rebuilt from this change's merge.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E33 | AC-0038 | W37 | automated | Working tree based on `2f88246a3`, source and receipt review | Python 3.12, Node VM, Ruff | Three focused unittest modules; full `unittest discover` in the available environment; Ruff check and format | 0 | PASS | Focused 88 tests pass; full discovery 546 tests pass with 10 skips; Ruff passes. New regressions failed before the fix. No Windows or live operation was tested | false | - |
| E34 | AC-0038 | W37 | automated | Same working tree | Registered P11 gate | `python3 scripts/validation/check-p11-hermes.py` | 1 | ERROR | Temporary workload environment dependency installation failed before tests; the gate did not expose a detailed cause. The available-environment discovery in E33 does not replace this locked gate | false | - |
| E35 | AC-0038 | W37 | automated | Same working tree, 2026-12-07 | Python 3.12; hash-locked workload dependencies installed in a temporary venv | `python3 scripts/validation/check-p11-hermes.py` | 0 | PASS | Locked P11 gate ran 546 tests with 10 skips and cache-only E2E contract 1/1 PASS. The original E34 installation failed because the restricted environment could not resolve the package index. Network-enabled install succeeded; its first host run was interrupted while Docker promtool did not return, and the gate was rerun with `/tmp/hermes-p11-locked-venv/bin/python` in the restricted environment. The skips include Windows modules, loopback fixtures, supplementary group and promtool; no live deployment was tested | false | E34 |
| E36 | AC-0038 | W37 | automated | Existing workload lock at `2f88246a3`, 2026-12-07 | Temporary `pip-audit`; PyPI advisory service | `pip-audit --disable-pip --no-deps -r infra/07-workflow/n8n/workloads/hermes-blog-ingestion/requirements.lock` | 1 | FAIL | Audit reported seven entries for existing `cryptography==46.0.7`, including GHSA-537c-gmf6-5ccf; some PYSEC entries are repeated. This change does not update the lock or establish runtime exploitability. Dependency remediation and deployment need separate compatibility and operational checks | false | - |
| E37 | AC-0038 | W37 | automated | Working tree based on `ccf14e6e5`; `cryptography==50.0.2` lock, 2026-12-07 | Temporary `pip-audit`; advisory service | `pip-audit --disable-pip --no-deps -r infra/07-workflow/n8n/workloads/hermes-blog-ingestion/requirements.lock` | 0 | PASS | No known vulnerabilities reported for the new lock. This does not establish the version installed on a live host | false | - |
| E38 | AC-0038 | W37 | automated | Same working tree; Python 3.12 temporary hash-locked environment | P11 gate and synthetic email model | `python3 scripts/validation/check-p11-hermes.py` | 0 | PASS | 553 tests with 10 skips; cache-only E2E contract 1/1 PASS. The 10 skips include Windows modules, loopback fixtures, a supplementary group and promtool. The email model is synthetic only, not a native consumer or provider compatibility test | false | - |
| E39 | AC-0038 | W37 | automated | Same lock; CPython 3.12 Linux and Windows x64 targets | pip `download --require-hashes --only-binary=:all:` and Linux temporary venv | Cross-platform wheel download and local Ed25519/PEM verification | 0 | PASS | Linux manylinux 2.28 and Windows x64 wheels match the lock; Linux 50.0.2 Ed25519 sign/verify and PEM load pass. Downloaded Windows wheels were not installed or run on Windows | false | - |
| E40 | AC-0038 | W37 | automated | Same working tree after the stale-snapshot test | P11 gate in the locked Python 3.12 environment | `python3 scripts/validation/check-p11-hermes.py` | 0 | PASS | 554 tests with 10 skips; cache-only E2E contract 1/1 PASS. The synthetic stale-snapshot test demonstrates that external reconciliation is needed; it does not prove recovery safety. Separate host-local synthetic tests covered the skipped supplementary-group and loopback cases; Windows and promtool remained unrun | false | - |
| E41 | AC-0038 | W37 | automated | Same working tree, 2026-12-07 | Python 3.12 locked temporary venv; stdlib trace, temporary SQLite and fake sink | `/tmp/hermes-crypto-502/bin/python -m trace --count --missing --summary --coverdir /tmp/hermes-email-coverage --module unittest discover -s infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests -p test_email_consumer_model.py` | 0 | PASS | Eight synthetic tests passed; trace reports 100% of 79 executable model lines. This is model coverage, not production n8n, Gmail or restore acceptance | false | - |
| E42 | AC-0038 | W37 | automated | Working tree based on `ebafc34a3`, 2026-12-07 | Python 3.12 with hash-locked Hermes dependencies | `python3 scripts/validation/check-p11-hermes.py` | 0 | PASS | 555 tests with 10 skips; cache-only E2E contract 1/1 PASS. The flat response and ten-page starvation regressions pass in synthetic fixtures; actual Gateway response, fairness and Windows runtime remain unobserved | false | - |
| E43 | AC-0038 | W37 | automated | Working tree based on `41dda0c4b`, 2026-12-07 | Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 556 tests with 10 skips; cache-only E2E contract 1/1 PASS. The queue nesting regression failed before the fix and passes afterward. Windows runtime, loopback fixtures, supplementary group and promtool remain outside this gate run | false | - |
| E44 | AC-0038 | W37 | automated | Working tree based on `227b9f620`, 2026-12-07 | Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 558 tests with 10 skips; cache-only E2E contract 1/1 PASS. The new multi-export classifier tests use synthetic evidence only and do not test provider authentication, real ACKs or n8n execution | false | - |
| E45 | AC-0038 | W37 | automated | Working tree based on `9bd729630`, 2026-12-07 | Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 569 tests with 10 skips; cache-only E2E contract 1/1 PASS. Supervised child, bounded output and flat-bundle bootstrap use synthetic inputs; Windows native execution and live services remain unobserved | false | - |
| E46 | AC-0038 | W37 | automated | Working tree based on `b5266c6ce`, 2026-12-07 | Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 569 tests with 10 skips; cache-only E2E contract 1/1 PASS. The fixed gate endpoint regression fails before the fix and verifies rejection before token access and connection; Windows and live endpoint remain unobserved | false | - |
| E47 | AC-0038 | W37 | automated | Working tree based on `566ab6f4a`, 2026-12-07 | Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 578 tests with 10 skips; cache-only E2E contract 1/1 PASS. An added receipt-absence assertion was subsequently run in its focused test. Windows native lock/Job behavior remains unobserved | false | - |
| E48 | AC-0038 | W37 | automated | Working tree based on `103ae19b0`, 2026-12-07 | Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 578 tests with 10 skips; cache-only E2E contract 1/1 PASS. Windows-only modules, including the new regression cases, were skipped; no native Windows result is claimed | false | - |
| E49 | AC-0038 | W37 | automated | Working tree based on `a3051ae61`, 2026-12-07 | Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 579 tests with 10 skips; cache-only E2E contract 1/1 PASS. The suffix regression failed before the fix and passes with a synthetic Windows home; native Windows remains unobserved | false | - |
| E50 | AC-0038 | W37 | automated | Working tree based on `dab938113`, 2026-12-07 | Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 583 tests with 10 skips; cache-only E2E contract 1/1 PASS. Explicit-home expansion and parent working directory behavior are synthetic; native Windows remains unobserved | false | - |
| E51 | AC-0038 | W37 | automated | Working tree based on `bfc0d78a9`, 2026-12-07 | Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 588 tests with 10 skips; cache-only E2E contract 1/1 PASS. Symlink traversal, Windows root-relative anchoring and no second expansion use synthetic tests; native Windows remains unobserved | false | - |
| E52 | AC-0038 | W37 | automated | Working tree based on `a4f31f737`, 2026-12-07 | Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 590 tests with 10 skips; cache-only E2E contract 1/1 PASS. Versioned evidence and reservation are synthetic, and native Windows and provider authentication remain unobserved | false | - |
| E53 | AC-0038 | W37 | automated | Working tree based on `154598bc6`, 2026-12-07 | Linux Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 601 tests with 10 skips; cache-only E2E contract 1/1 PASS. The DNS timeout, interruption, mixed-address refusal, release packaging and parent-death tests are local; installed systemd and live DNS remain unobserved | false | - |
| E54 | AC-0038 | W37 | automated | Working tree based on `f63d42906`, 2026-12-07 | Linux Python 3.12 with hash-locked Hermes dependencies | `/tmp/hermes-crypto-502/bin/python scripts/validation/check-p11-hermes.py` | 0 | PASS | 601 tests with 10 skips; cache-only E2E contract 1/1 PASS. Thread-start failure and test-only policy binding were rechecked. This does not establish systemd, production DNS, provider identity or Mailpit operation | false | - |
| E01 | AC-0038 | W37 | review | Branch `feat/hermes-windows-move` at `bcef2534b` | graphify query, git grep, interface ledger read | Inventory of Hermes host coupling | 0 | PASS | The inventory table above | true | - |
| E02 | AC-0038 | W37 | automated | Branch with phase 1 | Python 3.12 (.venv) | `check-interface-policy.py`; compose-baseline, interface-policy, Wiki access and consumer suites; the workload route tests; `check-wiki-access.py`, `check-wiki-consumer.py`; document metadata | 0 | PASS | 0 violations; route-auth map and GDE-0079 agree | true | - |
| E06 | AC-0038 | W37 | observation | Server B 192.168.0.22, after the apply in E03 | Owner-run `b-acceptance.ps1`; Traefik access log on A | `.\b-acceptance.ps1`; B's requests to the webhook and `hermes-otlp` | 0 | PASS | 69 PASS, 0 FAIL, including `hermes-otlp` 401, the webhook 403 within 401/403, the retired dashboard 404 and the A-only attestation routes 403; the log shows B's webhook POST reached n8n (`10.250.1.136:5678`) and was refused by n8n header auth, and B's OTLP POST reached Alloy 4320 and got 401 | true | - |
| E07 | AC-0038 | W37 | observation | Server A, 2026-12-04 15:2x KST | systemctl, journalctl, ls, find, git, gh | Attester unit, timer, release and config directory; Publisher install; A's outbox; the three delivery scripts | 0 | PASS | Attester timer enabled, last run 15:27 KST exit 0, one attestation each morning 12-02 to 12-04; two `operation_rejected` runs at 14:07 and 15:22 KST match the Traefik recreates and the next runs succeeded. No Publisher install exists (superseded in TSK-0022). A's outbox directory and the delivery scripts `gmail_send.py`, `send_receipts.py`, `tg_send.py` are gone; restic does not cover `~/.hermes`, and no local or GitHub repository holds them | true | - |
| E08 | AC-0038 | W37 | automated | Branch `feat/hermes-plugin-windows-port` at `c67d8379c`: the Hermes Windows prototype (kanban t_7ad390b8, review archive manifest 69/69 verified, base byte-identical to `main`) folded into `hermes-plugin/` and `publisher/`, plus OTLP research metrics and Crawl4AI through the gate | Python 3.12 (.venv) | `check-p11-hermes.py`; `check-p03-hermes.py`; quality-observability, P11/P03 gate, candidate validator and Crawl4AI egress suites; `alloy fmt` of `config.home.alloy` in the running Alloy | 0 | PASS | 551 tests OK with the 5 Windows-only modules skipped on Linux; 162 OK; 92 OK (6 skipped); Alloy syntax OK. `_private_records_posix.py` adds only `listdir`/`unlink` to the original; Linux keeps `~/.hermes` and the locale decoding. A review finding (NULL DACL `NO_ACCESS_CONTROL` accepted) was fixed with RED then GREEN (`e3c9d3d28`). The Windows modules have not run on Windows here | true | - |
| E09 | AC-0038 | W37 | observation | HOME, `main` `2a8e80e4c` (PR #1462), 08:03 to 08:05:33Z | Alloy `/-/reload`, sha256sum, Docker Compose, Traefik log | Owner-run reload, then owner-run recreate of `alloy` | 0 | PASS | The reload returned 200 and logged `config reloaded`, but the container still read the old file (`f00dfa41…` against the host's `b855b4a6…`): `config.home.alloy` is a single-file bind mount and the fast-forward replaced its inode. After the recreate both read `b855b4a6…`, Alloy is healthy with no error logs; OpenClaw's OTLP got 503 from 08:04:31 to 08:04:41Z and 200 again at 08:05:33Z. No Hermes research sample yet (B not deployed) | true | - |
| E10 | AC-0038 | W37 | automated | Branch `fix/hermes-research-alert-aggregate` | promtool through `test_research_report_plugin` (unittest) | A new case: a frozen `job="node-exporter"` series beside a fresh `service_name="hermes-research"` series for the same job kind | 0 | PASS | RED first: `HermesResearchNoSuccess` fired at 27h31m from the frozen series alone. The rule now takes `max by (job_kind)`, the alert loses the `job` label like `HermesResearchBlocked`; 138 tests OK. Server A still exports the frozen `hermes_research.prom` (last written 12-04 07:15 KST) | true | - |
| E11 | AC-0038 | W37 | automated | Branch `fix/hermes-report-root-and-sddl` | Python 3.12 (.venv), `test_acl_policy` (runs on Linux), P11/P03 suites | Five malformed SDDL cases from Hermes review t_cfda37c2; `_report_roots()` on Windows; `test_flow_nt.py` import | 0 | PASS | RED first: text after or between the entries, an audit (`AU`) or unknown entry type in the DACL and a repeated flag were all accepted by both checks. The parser now refuses them, and deny and object entries still parse; 33 OK. Windows also accepts `HERMES_HOME\cache\research-tmp`, which the owner creates once with a protected private DACL (README); no existing ACL is changed. `test_flow_nt.py` now imports the bundle first. P11 OK (5 Windows modules skipped on Linux), P03 OK. The Windows modules have not rerun on Windows | true | - |
| E12 | AC-0038 | W37 | observation | HOME and server B, 2026-12-04 09:33 to 09:47Z, `main` `94befe6b4` | Prometheus rules API, Traefik log; owner-run PowerShell on B (output pasted), Hermes report (R3) | Owner-run Prometheus `/-/reload`; on B: create `cache\research-tmp`, copy the two token files over SSH, cut ACL inheritance on `secrets`, `config`, `data`; an OTLP and a webhook probe | 0 | PASS | Prometheus now evaluates `time() - max by (job_kind) (hermes_research_last_success_timestamp_seconds) > 26 * 3600` (health ok, inactive). On B `research-tmp` is protected with `hy`, SYSTEM and Administrators `(OI)(CI)(F)` only; `hermes-otlp.token` (65 bytes) and `crawl4ai-gate.token` (44 bytes) are owner-only; the three folders were backed up to `backups\acl-20261204` and now grant only those three accounts. B's empty OTLP metrics POST got 200, seen on A as `192.168.0.22 POST /v1/metrics 200` to `alloy:4320` at 09:47:06Z. Hermes reports B's webhook token returned 400 on an empty body at 08:58:38Z (403 without it), so it matches n8n; that probe is Hermes-reported, not observed on A. Files under those folders with explicit entries and Codex dependencies are not yet checked; no research sample metric yet | true | - |
| E13 | AC-0038 | W37 | observation | Server B, bundle `94befe6b4` (manifest 18/18), Hermes independent QA t_3c37e89d, 2026-12-04 19:05 KST | Same user, non-elevated Medium token, isolated home and TMP, dummy credentials; Hermes-reported | Six Windows modules in normal discovery, twice; each module alone; seven mutations | 1 | FAIL | Run 1: 101 OK. Run 2: 1 of 101 failed (`test_failing_gateway_is_attempted_three_times_then_refused_to_resend`) because the test rebuilt its payload across a second boundary (F1). `test_transport_nt` alone: 2 of 10 errored because only other modules created `SCRATCH` (F2). Six of seven mutations were caught; a relaxed report-directory pattern was not. No skips or import errors. Hermes-reported, not observed on A | true | - |
| E14 | AC-0038 | W37 | automated | Branch `fix/hermes-windows-test-stability` | Python 3.12 (.venv), the deployed package built as `_bundle` does with `winfs` stubbed, P11 | Test fixes for E13 | 0 | PASS | One timestamp per test in `ToolsBase` (F1); `_bundle` creates `SCRATCH` on import (F2); the Windows shape test now refuses `tmp.abc`, `tmp.Ab-cd12345`, `TMP.AbCd123456` and `tmp.AbCd123456x.md`, and with the pattern relaxed to `tmp\..+` three of them would pass, so the mutation is now caught. `report_file._split` refuses all four on Linux; the Windows modules themselves have not rerun on Windows | true | - |
| E15 | AC-0038 | W37 | observation | Server B, `main` `bcb760c5a` tests with bundle `94befe6b4` (18 files byte-identical), Hermes independent QA t_5385206d, 2026-12-04 20:00 KST | Non-elevated Medium token, scratch isolation; Hermes-reported, raw logs checked by the Hermes parent | Six Windows modules in normal discovery, seven full runs; 20 mutants | 0 | PASS | Conditional, scratch-level PASS: each full run 101 tests OK with no errors; F1, F2 and the reported name mutant are fixed. 8 of 20 mutants were killed; 5 report-directory boundary mutants and 4 replay-invariant mutants survived. OS-level egress blocking of native children was not established. Not an install approval | true | - |
| E16 | AC-0038 | W37 | automated | Branch `test/hermes-windows-mutation-coverage` | Python 3.12 (.venv); the deployed package built as `_bundle` does with `winfs` stubbed; P11 | Tests adopted after review from Hermes candidate t_0b3c9e86 (diff SHA-256 `246d0ab0…`) | 0 | PASS | Real report directories now pin the name boundary: 3 accepted and 17 refused names. On Linux `report_file._split` agrees with all 20, and the mutants `tmp\..*`, `{1,}`, `{5,}`, `\w{6,}`, `re.I` and `match` instead of `fullmatch` are each caught. The outbox tests fix `scheduled_at` and `collected_at` and let only `generated_at` drift, as `tools._send` rebuilds the expected payload with the stored `generated_at`; a replay with a changed `scheduled_at` or `collected_at` is refused without a POST. The candidate's `Job.setUp` change is not taken (E14 covers it). P11 OK; the Windows modules have not rerun on Windows | true | - |
| E17 | AC-0038 | W37 | observation | Server B, `main` `0f58d333d` tests with bundle `94befe6b4` (18 files byte-identical), Hermes independent QA t_c52cb441, 2026-12-04 21:11 KST; server A mutant check 21:40 KST | Non-elevated Medium token, scratch isolation, Hermes-reported from raw logs; on A, Python 3.12 (.venv) with copies of the workload | Six Windows modules in normal discovery seven times, each module alone twice, OutboxDedupe 20 times; the same 20 mutants. On A: each surviving mutant applied to a copy of `tools.py` and the Linux suite run | 0 | PASS | Every run 106 pass, 0 skip, 0 fail, 0 error, with the same 106 IDs. 17 of 20 mutants killed; `f1_drop_gen_before_collected`, `f1_drop_gen_future` and `f1_ignore_items` survive the Windows tests. They sit in `tools._send`, shared with Linux, and the Linux `test_research_report_plugin` fails under each of them (1, 1 and 2 failures), so the product code is covered. Scratch level only: native children's tokens and OS-level egress were not established, and no Gateway, cron or retry run took place | true | - |
| E18 | AC-0038 | W37 | observation | Server B, 2026-12-04 20:56 KST, owner-approved R2 (Hermes t_71feb1d3) | `Get-Acl` owner and DACL backup, `icacls /setowner` and `/inheritance:d`; Hermes parent readback and a non-elevated policy check with bundle `94befe6b4`; Hermes-reported | Owner cleanup of `config\research-webhook-allowed-cidrs` and `data\research-report-outbox`, `research-source-evidence`, `research-metrics`, `research-report-store` | 0 | PASS | Backup `owner-sddl.csv` holds 1,633 rows; the readback found 1,633 entries (1,552 files, 81 folders), each now owned by the account with a protected DACL and the same entries, and sizes and mtimes unchanged. The non-elevated policy check found 0 failures, against 1,633 before. The change ran while the gateway was running without proof that no handle was open, short of the agreed stop condition; no rollback was needed. Static policy only, not a Gateway run | true | - |
| E19 | AC-0038 | W37 | automated | Branch `fix/hermes-submit-description-no-send` | Python 3.12 (.venv), `test_research_report_plugin`, P11 | Hermes (22:41 KST) found that the `submit_research_report` description told the agent to send the email and Telegram, which a prompt change cannot remove | 0 | PASS | RED first: the schema test failed on the sending instruction. The description now says the tool never sends and the returned files are the only source when the job's own instructions ask for a message; a refused report is retried only before it is stored. 138 OK, P11 OK. Plugin `tools.py` changed, so B installs a new bundle | true | - |
| E20 | AC-0038 | W37 | observation | Server B run of `25674fbc0bf3` (devops) in profile `research-host`, 2026-12-05 09:16:42 to 09:25:40 KST, approved by the owner on B; server A Traefik, attester journal and Prometheus | Bundle `64288d6a3`, gateway non-elevated, model `nvidia/nemotron-3.5-super-vl:free` over OpenRouter, search through the OpenClaw SearXNG proxy `127.0.0.1:8889`; Hermes-reported run details | First real submission from B | 0 | PASS | On A: `2026-12-05T00:25:23Z 192.168.0.22 POST /webhook/hermes-blog-ingestion 201`, the attester signed one report at 09:27:44 KST, and Prometheus received `hermes_research_last_outcome_timestamp_seconds{service_name="hermes-research",job_kind="devops",outcome="submitted"}` at 00:25:26Z. Hermes reports ten SearXNG searches all 200, one collected source, a 6,232-character report and an outbox record `persisted`. The run then hit OpenRouter `429 free-models-per-day` (limit 50, reset 2026-12-06 00:00Z) after 47 model calls, so the job ended `last_status=error` after its submission. This is a 12-05 devops report, an owner-approved exception to not submitting missed days | true | - |
| E21 | AC-0038 | W37 | automated | Branch `fix/hermes-research-alert-sparse-otlp` | promtool through `test_research_report_plugin`; quality-observability and baseline suites | Two new cases: one pushed OTLP success beside the frozen textfile, and one pushed blocked outcome after one pushed success | 0 | PASS | RED first: 91 minutes after a pushed success `HermesResearchNoSuccess` fired from the frozen textfile, and the pushed blocked outcome never fired, because the plugin pushes research metrics only when a run calls it and an instant query loses them after five minutes (E20 showed two samples per series in two hours). Both rules and the dashboard now read `last_over_time(...[7d])`; 138 and 173 tests OK | true | - |
| E22 | AC-0038 | W37 | observation | Owner-approved window 2026-12-06 11:00–11:10 KST; one unauthenticated Firecrawl request from B (Windows .22) | B `curl.exe` with `--cacert C:\ProgramData\hy-home\rootCA.pem` (SHA-256 `25:32:26:DD:…:C1:F7:BF:FA`), no proxy, no redirect, no retry; A Traefik, `firecrawl-gate` and `firecrawl-api` logs | `POST https://firecrawl.hy.home.arpa/v2/scrape`, empty body, no `Authorization` | 0 | PASS | B: `http=401 ssl_verify=0 ip=192.168.0.13 time=0.077s` at 02:00:10 UTC. A: Traefik 02:00:07 UTC, one `.22` `POST /v2/scrape` 401 277 B through `firecrawl-api@docker`, 3 ms; gate `460eec644f5843a4b1fca26234e43736 consumer=- op=- status=401 origin=ingress_auth class=AUTH_REQUIRED`; `firecrawl-api` logged only `nuq-reconciler` runs. The diagnostic IDs match; the gate authenticates before routing, reading the body, charging or calling upstream (`firecrawl_gate.py:866`). B's clock reads about 3 s ahead of A | false | - |
| E23 | AC-0038 | W37 | observation | HOME `main` `36a9f5856`, 2026-12-06 04:3x UTC, before removing the loopback publications in source (owner approval 2026-12-06) | ss, ps, systemctl --user, docker logs, Prometheus query API, repository grep | `ss -tn state established` on 8890/4320/11235; host process and user-unit list for hermes/openclaw; `docker logs --since 24h crawl4ai-loopback`; `increase(otelcol_receiver_accepted_*{receiver=~".*hermes"}[24h])`; Traefik `hermes-otlp` line count; `git grep` outside secrets | 0 | PASS | No Linux consumer remains: 0 established connections on the three listeners; no hermes process or unit on A; the only Linux OpenClaw is the node host `openclaw-node` (ledger `CL-OPENCLAW-NODE-A`, no interface use; its unit, config and environment name none of the ports); the forwarder logged 0 lines in 24 h; the Alloy hermes receiver's 24 h intake (about 8 800 items) arrives through Traefik `hermes-otlp` (1 782 access lines); SearXNG does not log requests, so its loopback use rests on the connection count and the absent consumer. Source then removed `searxng` `127.0.0.1:8890`, `alloy` `127.0.0.1:4320` and the `crawl4ai-loopback` service with `crawl4ai_host_net`; live removal waits until after 2026-12-07 10:08 KST (D-STORAGE window) | true | - |
| E24 | AC-0038 | W37 | observation | HOME, 2026-12-06 03:45:28 to 03:48:31 UTC; `firecrawl_gate_consumers` as the gate sees it | docker CLI; gate log; in-container stat | `docker exec firecrawl-gate stat -c 'size=%s mtime=%y' /run/secrets/firecrawl_gate_consumers`; unauthenticated internal `POST /v2/scrape` after the restore | 0 | FAIL | Incident: an operator restore command copied from my instructions (`cat "$c.bak-…" > "$c"`, a placeholder path) truncated the consumer list to 0 bytes before `cat` failed, so every Firecrawl consumer would have got 503 for about 3 minutes. Gate log in the window: 0 requests, 0 `status=503`. The owner restored the backup in place (915 bytes, 03:48:31Z) and reissued hermes (E25); afterwards an unauthenticated request got 401 with diagnostic `f89176e2d14d448c98f323702dfa1f9e`, so the list loads again. Cause: a runnable-looking instruction that held a placeholder | false | - |
| E25 | AC-0038 | W37 | observation | HOME and B, 2026-12-06 12:45 to 12:48 KST; owner-run | in-place JSON edit of the consumer list (same inode), `sha256sum` host vs container, scp from B | RUN-0113 step 7 token rotation for consumer `hermes`; values never printed | 0 | PASS | hermes active, expires 2027-03-06T00:00:00Z, operations search, scrape, map, crawl; openclaw and n8n unchanged; host and container list hashes equal (`a52d2d08…`); B received `hermes.txt` (64 bytes) at 12:48 KST; A's plaintext copy deleted, so only B holds the token. The first copy sent at 12:46 KST is void (E24) | false | - |
| E26 | AC-0038 | W37 | observation | Agreed window 2026-12-06 04:00 to 04:10 UTC | Traefik, `firecrawl-gate`, `firecrawl-api` logs; gate ledger counts | Read-only collection after the window | 0 | PASS | No request from B in the window: Traefik 0 lines for `.22` Firecrawl, gate 0 lines, crawler only `nuq-reconciler`; ledger unchanged (`n8n` 1 receipt, 1 job). The test moved to 04:15 to 04:25 UTC (E27) | false | - |
| E27 | AC-0038 | W37 | observation | Agreed window 2026-12-06 04:15 to 04:25 UTC; one authenticated scrape from B with the reissued hermes token | B client with a short response-header timeout, no retry; A Traefik, gate and crawler logs | `POST https://firecrawl.hy.home.arpa/v2/scrape` `{"url":"https://example.com/"}`, once | - | FAIL | B: sent 04:19:11.286Z, header wait timed out, no status, no diagnostic id, 1 request, 0 retries. A: Traefik 04:19:11 `.22` `POST /v2/scrape` 499 after 19 969 ms; the gate authenticated hermes and called upstream (it authenticates before anything else), crawler job `01a24993-c80e-700e-acdd-a89bd6777b74` scraped through playwright and finished 04:19:31 (about 20 s, success); writing the 200 then raised BrokenPipeError, the error path failed the same way and the gate logged only tracebacks, so no diagnostic id exists on either side. Result: auth boundary and upstream call proven, response delivery not; no retry. Fixes: B sets a response-header timeout of at least 80 s (scrape deadline 75 s, RUN-0113 step 8); the gate logs one `status=499 class=CLIENT_CLOSED` line instead (E28, `c08efa124`). Handed to D-TUNE: playwright used for a static page, about 20 s | false | - |
| E28 | AC-0038 | W37 | automated | Branch `fix/firecrawl-gate-client-closed`; then a throwaway gate on the pinned image `hyhome/firecrawl-gate:2.11.162-local` with the branch script mounted read-only, an internal network, a stub upstream that answers after 3 s, and a consumer list with fake tokens generated in a container (active, revoked, expired) | Python 3.12 unittest; docker CLI | `python -m unittest tests.validation.test_firecrawl_gate tests.validation.test_searxng_gate tests.validation.test_crawl4ai_gate`; isolated `POST /v2/scrape` with the revoked token, the expired token, and the active token with a 1 s client timeout | 0 | PASS | Witnessed RED against `main` (BrokenPipeError escaped in all three gates; the Crawl4AI 504 line had no timing) and against `c08efa124` (a clean client close still accepted the first write and the gate logged `status=200`); GREEN 64 tests. Isolated run 2026-12-06 04:34Z: revoked 401 (`2fc39d2c…`), expired 401 (`26792700…`), early close `5e906525523643119f8a6cd53ee25021 consumer=hermes op=scrape status=499 class=CLIENT_CLOSED ready_status=200 elapsed_ms=3003`, one line, no second send. This covers what TSK-0034 E27 left NOT_RUN (revoked and expired tokens, a lost answer) without editing the live token file or stopping the API; it is new evidence here, not a resolution of that completed Task's row. Throwaway containers and network removed; the fixture volume `fcgfx-cfg` (fake tokens only) awaits the owner's `docker volume rm fcgfx-cfg` | true | - |
| E29 | AC-0038 | W37 | observation | Pinned Firecrawl source `7666c1f9a` and the gate script at `main`, 2026-12-06 | curl of the raw source files, grep | `engines/index.ts` engine list, quality and `buildFallbackList`; `v2/types.ts` `fastMode`; `firecrawl_gate.py` `SCRAPE_KEYS` | 0 | PASS | playwright first (quality 20) and fetch fallback (5); `fastMode` selects fetch only; the gate does not forward `fastMode` | false | - |
| E04 | AC-0038 | W37 | observation | HOME, 05:44:19 to 06:07:05Z, branch checked out in the live checkout | Traefik log, curl | Webhook and dashboard routes while the edited dynamic files were live | - | FAIL | The live Traefik reads `dynamic/` from this checkout: the webhook router failed to load (`cannot parse CIDRs [/32 ...]`, the container lacks `HERMES_WEBHOOK_SOURCE_IP`) and the dashboard route was gone; the only request was the agent's probe (404). Restored by checking out `main` fast-forwarded to `origin/main`; webhook 403 from A and dashboard 302 again at 06:07:20Z. Branch work now runs in a separate worktree | true | - |
| E03 | AC-0038 | W37 | observation | HOME, `main` `23cfd2d08` (PR #1459), 06:22 to 06:23Z | git, Docker Compose, curl | Fast-forward the live checkout, dry run, recreate `traefik`; route codes of nine hosts before and after; webhook and `hermes-otlp` from A | 0 | PASS | Traefik healthy with both `HERMES_*` variables; eight hosts unchanged, `hermes` 503 to 404 (dashboard retired); webhook from A 403 at n8n auth (A stays until the cutover); `hermes-otlp` from A 403 (source); no CIDR error. The 58 s between the fast-forward (06:22:11) and the new Traefik (06:23:09) went with the old container's log and is unobserved; b-acceptance from B is still NOT_RUN | true | - |
| E05 | AC-0038 | W37 | observation | HOME, 06:21Z, after the owner reported HERMES-MOVE-H02 done | systemctl, ss, curl | Dashboard unit, port 9119 and upstream | 0 | PASS | `hyhome-hermes-dashboard.service` not found, nothing listens on 9119, the upstream refuses; the Keycloak client deletion is owner-reported, not observed | true | - |
| E30 | AC-0038 | W37 | observation | HOME, 2026-12-06 23:13Z to 2026-12-07 02:25Z, owner-approved apply of #1499 (main `e4405b738`) | docker CLI, curl, sha256sum | `docker compose --profile firecrawl build firecrawl-gate` and `up -d --no-deps --no-build firecrawl-gate`; `docker compose --profile searxng up -d --no-deps --force-recreate searxng-gate`; `docker compose --profile crawl4ai up -d --no-deps --force-recreate crawl4ai-gate`; identity and unauthenticated probes | 0 | PASS | firecrawl-gate recreated 23:13:25Z, healthy 23:13:52Z, image `sha256:aeecba69b8d77b6a50a88e7e026c7125d57a1f7d2cf4f105d890ed17857e12f6`, container `e814543360a3`, script `072d6a4b` (= main), unauthenticated 401 internal and through Traefik. searxng-gate recreated 02:24:17Z, script `c14fea30` (= main), 302 as before; crawl4ai-gate 02:24:35Z, script `a27435fb` (= main), 401 as before. The owner sent B the deployment notices | false | - |
| E31 | AC-0038 | W37 | observation | HOME, 2026-12-07 02:25Z to 02:42Z, owner-approved apply of #1501 and merge of #1506 | docker CLI, ss, Traefik and Alloy logs, Prometheus | `docker compose --profile searxng up -d --no-deps --force-recreate searxng`; `docker compose --profile obs up -d --no-deps --force-recreate alloy`; `docker stop crawl4ai-loopback`, `docker rm crawl4ai-loopback`, `docker network rm crawl4ai_host_net`; `ss -tln` | 0 | PASS | searxng and alloy recreated 02:25:04Z to 02:26:35Z; `crawl4ai-loopback` and `crawl4ai_host_net` removed; no listener on 8890, 4320 or 11235. After the Alloy recreate `hermes-otlp` answered 15 requests with 200 and `openclaw-otlp` 2. Two Alloy errors concern only the removed container's log tail, none after 02:27:30Z. `hy_search_gate_requests_total` present (2 series), so the D-OBS gate log pipeline is live. #1506 merged as `f54d1d6cc`, main fast-forwarded 02:41:58Z; Traefik reloaded without errors; the allowlist is `HERMES_WEBHOOK_SOURCE_IP/32` only, and a POST from .13 got 403 | false | - |
| E32 | AC-0038 | W37 | observation | HOME and Windows .22, 2026-12-07 05:00–05:10 UTC, owner-approved single authenticated retest | B client log, firecrawl-gate log, Traefik access log | one authenticated `POST /v2/scrape` from B; A reads the gate and Traefik lines for that diagnostic ID | 0 | PASS | B (.22) sent exactly one `POST /v2/scrape` at 2026-12-07T05:01:36.021Z inside the agreed 05:00–05:10 UTC window: no retry, direct connection, CA and hostname verified, no proxy or redirect; B header wait 1,237 ms (client cap 90 s); HTTP 200; diagnostic ID `22d4b1e8f7354bf6b3661221ef147a9b`. A: firecrawl-gate line `22d4b1e8f7354bf6b3661221ef147a9b consumer=hermes op=scrape status=200`; Traefik `firecrawl-api@docker` → firecrawl-gate:8080, POST /v2/scrape 200 in 1,206 ms, the only .22 Firecrawl request in the window. This closes the 2026-12-06 04:19Z 499/BrokenPipe failure, fixed by #1499 and deployed 2026-12-06T23:13:25Z | false | - |
| E55 | AC-0038 | W37 | observation | HOME, owner-run `sudo bash infra/07-workflow/n8n/workloads/hermes-blog-ingestion/deploy/install-attester.sh`, finished 2026-12-07 13:25:01Z; main `e8fe700ae17faf590eca75f5228e6a4672d3993f` (includes #1532 `a4f31f737` and #1533 `0a35c3c84`) | install script, systemctl, getent, id, journalctl | install script; `readlink -f /opt/hermes-attester/current`; `systemctl show hermes-attester.service -p User,Group,Result,ExecMainStatus,ExecMainExitTimestamp`; `getent passwd`, `id`; `hosts:` line of `/etc/nsswitch.conf`; `getent hosts blog-export.hy.home.arpa` as the service user | 0 | PASS | Release `/opt/hermes-attester/releases/e8fe700ae17faf590eca75f5228e6a4672d3993f` replaced `4c65d883c127ec74dc507159e85105b25f5a6c1e`; locked deps cffi 2.1.1, cryptography 50.0.2, pycparser 3.12; environment `HERMES_GATEWAY_URL=https://blog-export.hy.home.arpa`, `HERMES_INTERNAL_ZONE=hy.home.arpa`. Manual run `Result=success`, `ExecMainStatus=0`, output `{"attested": 0, "held_items": 0, "rejected": 0, "retry": 0, "skipped": 1}`; timer enabled at 5 minutes. Service account `hermes-attester` uid 996 gid 988, home `/nonexistent`, shell `nologin`; NSS `hosts: files dns`; the service user resolves `blog-export.hy.home.arpa` to 192.168.0.13 from `files` (`/etc/hosts`). Limit: no new eligible report, so the #1533 bounded DNS child (source fetch) has not run in production yet | true | - |
| E56 | AC-0038 | W37 | automated | HOME, merge `a4f31f73725f76325603b6617f743a5b655eec95` (#1532), 2026-12-07 | Python `zipfile`, git show, sha256 | deterministic ZIP of the 19 files `deploy/update-hermes-plugin.sh` installs (8 `hermes-plugin`, 11 shared `publisher`), flat under `research-report/`, fixed 1980-01-01 timestamps, name order, mode 0600; built twice; per-member blob comparison against main `e8fe700ae` | 0 | PASS | `research-report-a4f31f73725f.zip` SHA-256 `7abb572116fc89143eff00cda2d78c39af248eb24dc00d9e9e5e49f957ffc91e`, the same on both builds; manifest `research-report-a4f31f73725f.manifest.json` SHA-256 `0bdca862db54226ec02e6a243f218935a27e7c2e201a7184a26edd7992ebf5db` lists each member's source path, git blob, bytes and SHA-256; all 19 members are byte-identical at `e8fe700ae`. Placed in the ignored `_workspace/repo-support/analysis/hermes-windows-20261207/bundle/` for B to pull. Windows native install, Job, lock, ACL and scheduled-account checks are B's and remain open | false | - |
| E57 | AC-0038 | W37 | observation | HOME Gateway `blog-ingestion:/data/ingestion.sqlite3` opened read-only, 2026-12-07; blog-data reply for the 12-07 business-ideas run | node:sqlite (read-only) | `exports` rows for the three Export IDs blog-data reported | 0 | PASS | `17ef88c7-03ae-4eca-819f-11590a5beca6` (daily report, manifest `32e31a76…`, ACK `5a5f43ba…`, `updated_at` 2026-12-06T22:12:08.313Z), `3e137f12-e024-49c0-aff3-3284152900bb` (`7b9481da…`, `5c296d77…`, 22:12:08.029Z) and `84d94dca-758d-41c0-9aa9-e346a22ac776` (`595fb6f3…`, `857c18cc…`, 22:12:08.173Z): all `acknowledged`, all under report `6b1f7503-3d9d-406c-a1d7-03b6d6a96772`, every value equal to blog-data's. blog-data `recorded_at` 22:12:08.350Z is 37 ms after the Gateway `updated_at`; the clocks are on different hosts, so the order is not provable, and the Gateway `updated_at` is the ACK-accepted time | false | - |
| E58 | AC-0038 | W37 | observation | HOME, 2026-12-07, read-only; Gateway image `hy-home/blog-ingestion:bcefdc0c0bc4fced9c47d0624d6ca815ddbcaf48`, `/app/scripts/lib/ingestion/exports.mjs`, and `blog-ingestion:/data/ingestion.sqlite3` | source reading, node:sqlite (read-only) | read `attest()`, the ACK update and `backfillReportExports`; query `reports`, attestations, `candidates` and `exports` for job `8d0925bc571d` / run `db89c23f2c9a4b9090869175d5fce659` | 0 | PASS | Issuance: on the first verified attestation only, `attest()` inserts in one transaction one item Export per candidate plus the report Export, all with the same `created_at`. A repeated identical signature is a duplicate with no insert; a different one is `ATTESTATION_CONFLICT` 409. The only write that changes `exports` is the ACK update of `state`, `ack_id`, `ack_body` and `updated_at`: no `hold_reason` change and no row delete. Held rows are refused ACK (409), so the initial state is reconstructable (held if and only if `hold_reason` is set, else ready). An identical ACK body returns a duplicate without touching `updated_at`. Exception: `backfillReportExports` creates report Exports in a separate transaction. 12-07 data: report `6b1f7503-3d9d-406c-a1d7-03b6d6a96772` is the only `reports` row for that job and run (source `75023d62d765…`, `quarantined` 0); attestation `hermes-attester-1` at 2026-12-06T22:10:08.409Z; 2 candidates gave 2 item and 1 report Export, all `created_at` 22:10:08.409Z, `hold_reason` null, now `acknowledged`. Answers the Hermes and blog-data joint question on Export issuance | false | - |
| E59 | AC-0038 | W37 | automated | Working tree based on `904b4af73`, plugin 0.4.7, 2026-12-07 | Python 3.12 `unittest`, Linux (Windows-only tests skip) | `python3 -m unittest discover -s tests -p 'test_*.py'` in the workload directory; RED first for the three CRLF tests | 0 | PASS | 618 tests, 5 skipped. RED before the change: `test_source_text_is_the_stored_report_bytes`, `test_report_file_is_stored_lf_normalized_and_submitted` and `test_crlf_report_retry_reuses_the_lf_stored_copy` failed (3 failures); GREEN after. `test_pre_upgrade_crlf_stored_copy_is_sent_as_stored` shows a stored CRLF copy on the retry path is stored, sent and hashed unchanged. Redrive resends the stored Outbox payload and only checks it against the stored `report.md`, so it never re-reads or re-hashes the agent file Changed: `hermes-plugin/tools.py` `_submit`, `tests/test_research_report_plugin.py` | true | - |
| E60 | AC-0038 | W37 | observation | HOME, 2026-12-07 to 2026-12-08; merge `560b612402043b9213e710c86ee666d114603fbd` (#1537); ignored `_workspace/repo-support/analysis/hermes-windows-20261207/bundle/` | Python 3.12 `zipfile`/`hashlib` bundle generator in the session scratchpad; `git rev-parse`, `git merge-base --is-ancestor` | Build the Windows plugin bundle twice from the merge; regenerate the external manifest after Hermes's correction request; compare blobs and ancestry | 0 | PASS | ZIP `research-report-560b61240204.zip` SHA-256 `856f5697ed3350c193ce6d9aff8a271579f8f6ae51bfd6fd454d5edf46b65329`, built twice identical, 19 members; only `plugin.yaml` (`fbb8f9fa…`) and `tools.py` (`ee87ef64…`) differ from the #1532 bundle (E56), whose ZIP and manifest were deleted. 2026-12-08 correction (HERMES-WIN-20261208-047-MANIFEST-PR-CORRECTION): the external manifest said `pr: 1532` because the generator hard-coded it; the generator now takes the PR number, and the regenerated manifest has `pr: 1537`, SHA-256 `65fd79695ef6c851f10a41626d146e869067bd1acef83ca1c5e508558f9c54e6` (the earlier `90bca279596527c5151454c34fd3302c96b1da998a0b435c5730ac2a908cd71b` is retired); ZIP bytes and all 19 member hashes are unchanged. `pr` is the PR whose merge produced `commit`. Hermes's earlier local candidates `ccf14e6e5`, `b5266c6ce`, `566ab6f4a`, `103ae19b0` and `a3051ae61` are all ancestors of `560b61240`; the installed Attester release `e8fe700ae` has the same git blobs as the bundle for `publisher/source_fetch.py` (`c73dab6666fb74656b1b348d0c51cc2b527f6658`) and `hermes-plugin/source_transport.py` (`06bf46510eac9c709d59f86a3c2ed05cfb66d166`). Hermes reports (`t_e8f89d69`, #555) that it matched the ZIP, the external manifest and the 19 members against A's reply and the merged source, and that a non-admin native isolated test passed 13/13 on the same ZIP bytes; that is Hermes's report, not observed by A. The B install still waits for B's operator approval | true | - |
| E61 | AC-0038 | W37 | observation | HOME, 2026-12-08 11:1x–11:2x KST; report `c9d44d94-27ed-4971-ad55-d87a6125b729` (07:00 natural run) in `retry` since 07:10 KST; installed Attester `e8fe700ae` | read-only Gateway SQLite; the installed `publisher` package under a transient user unit with the service's `RestrictAddressFamilies`, `NoNewPrivileges`, `PrivateTmp` and `ProtectSystem`; one GET per source URL | `dns_resolver.resolve` and `source_fetch.fetch` for the four candidate URLs; `traceback` of `_get` for the failing one | 0 | PASS | DNS through the #1533 helper resolves all four hosts in 0.05–0.35 s under the sandbox, so the helper is not the cause. Three sources fetch (0.8–1.3 s). `www.foodbank.co.kr` fails as transient `connect` in 0.2 s: `OSError [Errno 9] Bad file descriptor` in `_DeadlineSock._arm` while `http.client` reads a chunked `Connection: close` body. `http.client` closes the connection when such a response arrives and keeps reading through the response file; a real socket defers that close, but `_DeadlineSock.close()` (since `39fd9f26e`, 2026-11-01) closed the TLS socket at once. The Attester therefore retries for 6 h and then signs the item as `unverified`; the earlier 6 h signings (`60920343`, `da5316c4`) fit the same defect | true | - |
| E62 | AC-0038 | W37 | automated | Branch `fix/attester-fetch-connection-close` before the fix | Python 3.12 (.venv) unittest | `python -m unittest infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests/test_source_fetch.py` | 1 | FAIL | Witnessed RED: the new real-socket test (chunked 200 KB body, `Connection: close`, `socket.socketpair`) raises `FetchFailure: connect`; the existing tests' fake socket ignored `close()` and hid the defect | true | - |
| E63 | AC-0038 | W37 | automated | Same branch after the fix: `_DeadlineSock` counts the readers `makefile` hands out and closes the TLS socket only after the last one, as `socket.socket` does; `_get` also closes the response it opened | Python 3.12 (.venv) unittest | `python -m unittest infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests/test_source_fetch.py` | 0 | PASS | 40 tests OK | true | E62 |
| E64 | AC-0038 | W37 | automated | Same branch | Python 3.12 (.venv) unittest; the installed Attester interpreter for one live GET | `python -m unittest discover -s infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests -p 'test_*.py'`; the fixed `fetch` against the foodbank source URL | 0 | PASS | 619 tests OK (5 Windows-only skips); the live fetch returns 200 in 0.24 s. The Attester on HOME runs the fix only after the owner's `sudo bash deploy/install-attester.sh` from the merged `main`; the Windows plugin bundle carries the same `source_fetch.py` and needs its own release | true | - |
| E65 | AC-0038 | W37 | observation | HOME, 2026-12-08: owner-run `install-attester.sh` of merged `5b4270235` (PR #1553), release linked 11:41:29 KST; the 11:34 KST install of `500a0f82` did not contain the fix | journalctl; read-only Gateway SQLite | `readlink /opt/hermes-attester/current`; `journalctl -u hermes-attester.service`; `attestations` and `exports` rows of report `c9d44d94-27ed-4971-ad55-d87a6125b729` | 0 | PASS | The first run after the install (11:41:35 KST) printed `{"attested": 1, "held_items": 0, "rejected": 0, "retry": 0, "skipped": 1}` after `retry` every 5 min since 07:10 KST. Attestation 2026-12-08T02:41:35.257Z, key `hermes-attester-1`; all four items verified, including the `www.foodbank.co.kr` item that had failed; five Exports (one report, four reference) `ready`, no `hold_reason`, `created_at` = `updated_at` = the attestation time, no ACK yet. All four source fetches passed through the #1533 DNS helper | true | - |
| E66 | AC-0038 | W37 | observation | HOME, 2026-12-08 about 12:0x KST, after blog-data reported installing and ACKing the five Exports at 11:42 KST | read-only Gateway SQLite | `exports` rows of report `c9d44d94-27ed-4971-ad55-d87a6125b729`: `state`, `hold_reason`, `ack_id`, `updated_at` | 0 | PASS | All five Exports `acknowledged`, `hold_reason` none; first acceptance `updated_at` 2026-12-08T02:41:59.965Z (reference `2379fc4f…`, the item that had failed) to 02:42:00.837Z (report `92ce2682…`), with ACK IDs `7ea750a9…`, `69b5f770…`, `b2808922…`, `4aad4878…`, `ce364f3b…`. The four reference Exports were created `ready` at the attestation (E65). blog-data also confirmed the first 0.4.7 report's source block, 13,674 B, equals its `source_sha256` with no CR. The 2026-12-08 07:00 KST run is complete from Hermes submission to the receiver ACK | true | - |

##### Resolution Links

E04 (live routes broken while the branch was checked out) was repaired by restoring `main`; a later apply is observed in E03 through a different procedure, so it is not a formal resolution.

E13 (Windows QA FAIL) is addressed by the test fixes in E14, but E14 is a Linux check of different scope; E13 resolves only when the same non-elevated Windows run passes against the next bundle; E15 is that run against `bcb760c5a` with a different mutant set, so the link is recorded here rather than as a formal resolution.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0038 | accept | pending | E01,E02,E03,E05,E06,E07,E08,E09,E10,E11,E12,E13,E14,E15,E16,E17,E18,E19,E20,E21,E61,E63,E64,E65,E66 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

- Phase 2 (E08, E09, E12, E17, E18): the port, the OTLP metrics and the Crawl4AI gate are merged; Alloy and Prometheus run the new configuration; on B the report root, the token files, the folder ACL, the ownership cleanup and the webhook token are done and the official Windows tests pass (scratch level). Open on B: the non-elevated start and auto-start, `TMPDIR` on `research-tmp`, the dedicated research profile, Linux paths in the research cron prompts, installing bundle `94befe6b4` over plugin 0.4.6, and a research sample metric in Prometheus.
- Windows run: E17 passes on B against `0f58d333d`; Hermes's overall migration QA (t_3c37e89d) stays NOT PASS until the remaining items above and a real Gateway run are done. The terminal stays on for the `mktemp -d` report step.
- B ownership (Hermes static check, 18:55 to 18:58 KST): `config\research-webhook-allowed-cidrs` is owned by Administrators, so a non-elevated gateway refuses it; `data\research-report-outbox`, `research-source-evidence`, `research-metrics` (Administrators-owned) and `research-report-store` with its 77 subdirectories lack the protected DACL flag, so the private-record policy refuses them elevated or not. The owner sets those owners to the account and protects the DACLs after an exact owner backup: the `icacls /save` files from E12 hold no owners. The outbox holds no logical record (93 `.lock-*` files and 3 empty markers), so the first run has nothing older to redrive; that is rechecked before resuming.
- First submission: done on 2026-12-05 by an owner-approved run (E20). The next scheduled run waits for the OpenRouter free daily limit, which resets at 09:00 KST; the earliest clean run is 12-07 07:00. Blog-data confirms arrival in the Vault.
- Phase 3 (HERMES-MOVE-H01): the three loopback publications are removed in source with their ledger rows and tests (E23; owner approval 2026-12-06); the live apply follows after 2026-12-07 10:08 KST. Still open: drop A (`HOST_LAN_BIND_IP`) from the webhook source allowlist and remove A's frozen `~/backups/metrics/hermes_research.prom`.
- Delivery helpers: rewrite from the staged copy after the first submission.
- Firecrawl authenticated retest (E27): done 2026-12-07 05:01:36Z, PASS (E32): one request, HTTP 200, diagnostic ID `22d4b1e8f7354bf6b3661221ef147a9b` matched on both sides; closed. E32 does not formally resolve E27 because the request body B sent was not recorded here.
- Firecrawl from B (D-FIRE-H01 progress, E22): the public name, the HOME root CA and the ingress refusal are verified with one unauthenticated request, and a refused request never reaches the crawler. Still open on B: pinning the Firecrawl SDK base URL so it cannot fall back to the Firecrawl cloud, and the authenticated cutover.
- HERMES-MOVE-H02 is done (E05); B passes b-acceptance (E06). Hermes on A is gone with no outbox left (E07).
- Working-folder closure (2026-12-06, owner-approved `_workspace` cleanup): the ignored notes `_workspace/hermes-windows-move-20261204/` and `_workspace/d-wlan-h02-20261205/` were deleted after this record. They held the plugin bundle `research-report-bundle-64288d6a3.zip` (built from `main` `64288d6a3`, SHA-256 `fe240c14833a68e20d16d4778c72a75a7df0566b337c06d35b5b9afeeed9f8b5`, reproducible from that commit), the request to Hermes (Q1–Q7; Q7 = the maintenance-window changes: schedule `0 7 * * *`, `web_extract` removal and prompt fixes, owned by the Hermes agent on B), the blog-data handoff (first-submission audit with `audit-hermes-report-days.mjs` and `receive-hermes-exports.mjs --dry-run`, keep Obsidian off around 07:00 for Ollama, and blog-data's own docs: Hermes location, a new ADR amending ADR-0084/0085, the RUN-0008 gap since 12-05 — owned by blog-data), and a copy of `b-acceptance.ps1` whose 70-PASS run is E10 of TSK-0038.
- 2026-12-07: the Attester release `e8fe700ae` (#1532, #1533) is installed and its first run passes (E55); the bounded DNS child awaits the next eligible report. The Windows plugin ZIP, manifest and member hashes are produced on A (E56); Windows native install and scheduled-account checks stay with B. The 12-07 business-ideas Exports match blog-data's ACKs (E57). Gateway Export issuance and completeness for that run are read from source and data (E58).
- Owner acceptance of AC-0038 is pending.
- 2026-12-07: the gate fix (E30) and the loopback removal (E31) are applied. HERMES-MOVE-H01 is closed for the source allowlist and the three loopback publications (E31); A's frozen `~/backups/metrics/hermes_research.prom` is not covered by this apply. The Firecrawl retest window 2026-12-07 05:00–05:10 UTC therefore had its A-side precondition met.
- 2026-12-15: Owner accepted on 2026-12-15 subject to E04 and E13; recorded as pending because an accepted criterion needs no unresolved required observation and cites a non-PASS row only when a later row resolves it (SDLC acceptance). E04 (live Traefik routes from a branch checkout) and E13 (non-elevated Windows QA on B) stay FAIL with no resolving row of the same Method, Command and Work Unit, and the Evidence cell cites E13. Both need a same-check rerun: E04 is a live HOME observation, E13 a Windows run on B by the Hermes agent.

#### Handoff

##### Promotion Receipt

The `hermes-otlp` route, the webhook allowlist, the dashboard route removal, `CL-HERMES-B` and the handoffs, and the updated operations documents.

##### Next Owner

@buenhyden for the delivery scripts and acceptance; then phase 2 of this Task from the Hermes Windows prototype.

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
