---
title: "D-FIRE v15 Firecrawl Recheck Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-07"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0050"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-07"
---

# D-FIRE v15 Firecrawl Recheck Task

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

Own AC-0054 and W53 in the [Spec](../spec.md) and [Plan](../plan.md): the v15 `docker/02_D-FIRE` recheck of the running Firecrawl against `main`. [TSK-0034](tsk-0034-d-fire-firecrawl.md) is completed and keeps its record; this Task adds only what changed since 2026-12-05 and what stays open. The owner accepted AC-0054 on 2026-12-07.

##### Inputs and Authority

On 2026-12-07 (about 23:10 KST) the owner entered the v15 package prompt `prompts/docker/02_D-FIRE.md` in this chat. The work is read-only on HOME except authenticated probes through the existing gate as the agent consumer `claude-b`; the credential was passed to curl on stdin and never printed. No service, image or route was changed. For E26 the owner later ran a one-shot script that changed only the `claude-b` row of the consumer file and restored it (T03). Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### T01 Intake

- TSK-0034 completed on 2026-12-05 with AC-0035, AC-0037 and AC-0039 accepted. Its known limits stay: E26 NOT_RUN (live revoked or expired token and a lost crawl answer), load beyond one page, and artifact scans of the local images.
- `main` `8129c4e7e` declares eight Firecrawl services: the seven of TSK-0034 and `firecrawl-metrics-proxy` (#1522, fixed by #1531). All eight run healthy on HOME, and each running image equals the image `main` renders for that service.
- The running `firecrawl_gate.py` (SHA-256 `072d6a4be09c…`) and `firecrawl_metrics_proxy.py` (`0f4db031d896…`) equal `main`.

###### T02 and T04 Version

- `api.Dockerfile` pins `FIRECRAWL_COMMIT=7666c1f9ae8720a6bba271e0f60b6a217f8a5210`, which is tag `v2.11.162` (GitHub API).
- The official [self-host guide](https://docs.firecrawl.dev/contributing/self-host), fetched 2026-12-07, still says "This guide was verified against Firecrawl `v2.11.162`" and "A different release may use a different Compose contract".
- Upstream tags reach `v2.11.900`; the newest GitHub release is `v2.11.0` (2026-06-19).
- The v15 requirement keeps the verified commit and forbids a downgrade, so nothing changes. A move past `v2.11.162` needs a newly verified Compose contract and belongs to a D-UPGRADE wave.

###### T03 Ownership

- E24 of TSK-0034 already covered own status and cancel 200, another consumer's 403, idempotent replay, 409 and 429; it is reused, not repeated.
- E26 is now observed (E04, E05). On 2026-12-07 the owner ran a one-shot script from the repository root. It backed up the consumer file, changed only the `claude-b` row in place (same inode, which the gate re-reads), probed through Traefik `firecrawl.hy.home.arpa` right after each change with the credential on curl's stdin, restored the file from the backup and deleted the backup. The restored row is `claude-b active 2027-03-06T00:00:00Z search,scrape,map`.
- The lost answer did not need the API stopped: the client hangs up right after submitting a crawl with an `Idempotency-Key`, and the gate keeps the upstream call and its receipt.
- A first owner attempt ran all consumer edits back to back with no probe in between, so it produced no observation (0 `claude-b` gate lines in that window); the restored state then returned 200.

###### T05 Egress and internal network

Probes through Traefik `firecrawl.hy.home.arpa/v2/scrape` as `claude-b`, 2026-12-07 14:11–14:14 UTC (E01, E02):

| Target or body | Result | Gate line |
| --- | --- | --- |
| `https://192.168.0.13/`, `https://127.0.0.1/`, `http://169.254.169.254/…`, `https://grafana.hy.home.arpa/` | 400 | `origin=local_policy class=POLICY_DENIED` |
| `skipTlsVerification: true` | 400 | `POLICY_DENIED` |
| `https://expired.badssl.com/` | 502 | `origin=upstream_target class=UPSTREAM_UNAVAILABLE` (TLS verification on) |
| redirect from httpbin to `http://192.168.0.13/` | 502 (11.2 s) | `origin=upstream_target class=UPSTREAM_BLOCKED` |
| 2 MB body | 413 at Traefik | no gate line |
| `http://example.com/` | 200 | allowed: the gate accepts `http` and `https`; POL-0113-R14 requires TLS verification for `https` targets, not `https` only |
| client abort at 0.4 s | curl gave up | `status=499 class=CLIENT_CLOSED ready_status=200 elapsed_ms=620`; scrape is synchronous, so no job was created |

Gate lines carry the diagnostic ID, consumer, operation, status, origin and class only, with no URL, query or secret.

Earlier evidence on the same gate is cited, not repeated: the Windows Hermes retest at 2026-12-07 05:01:36Z returned 200 with diagnostic ID `22d4b1e8…` ([TSK-0044](tsk-0044-d-obs.md) E17, [TSK-0036](tsk-0036-hermes-windows-move.md) E32); the agent consumers `claude-a`, `claude-b`, `codex-a` and `codex-b` were created at 03:18Z with operations search, scrape and map and expiry 2027-03-06, and `claude-b` returned 200 ([TSK-0048](tsk-0048-d-agent.md) E14).

###### T06 Handoffs

- **H03 D-OBS: closed.** Ports 3006, 3007 and 3008 are scraped through the proxy since 2026-12-07 05:32Z, `up` = 1 with 104 series (TSK-0044 E18). The NuQ dump is in the nightly restic snapshot and its isolated restore passed ([TSK-0041](tsk-0041-d-storage.md) E11).
- **H01 D-CLIENT: open.** Hermes is exercised (the retest above). OpenClaw has a consumer row but sent no gate request since the gate restart at 2026-12-06T23:13Z.
- **H02 D-N8N: open.** n8n sent no request; #1508 waits for W3 (n8n 3.4.4, earliest 2026-12-11).
- Gate traffic since 2026-12-06T23:13Z: one `hermes` scrape 2xx and the `claude-b` probes only.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0050 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0050 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0050 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- **Owner run:** the E26 probes needed the owner's consumer-file edits; the owner ran them on 2026-12-07 (T03, E04, E05).
- **Decision:** the `v2.11.162` pin stays; no upgrade is started here.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0054 | W53 | observation | HOME, `main` `8129c4e7e`, 2026-12-07 | docker compose (rendered JSON), docker inspect, sha256sum, GitHub API, official self-host guide | compare each running image with the rendered service image; hash the gate and proxy scripts; resolve tag `v2.11.162`; list upstream tags and releases | 0 | PASS | eight services declared, running, healthy and equal to `main`; scripts equal `main`; pin `7666c1f` = `v2.11.162`, still the guide's verified release | true | - |
| E02 | AC-0054 | W53 | observation | HOME gate through Traefik, 2026-12-07 14:11–14:14Z, consumer `claude-b` | curl with the credential on stdin; gate log | the probe set in T05 | 0 | PASS | private, loopback, metadata and `.arpa` targets and `skipTlsVerification` refused 400; expired certificate 502; redirect to a private address 502 `UPSTREAM_BLOCKED`; 413 at Traefik; client abort logged 499 `CLIENT_CLOSED`; no URL or secret in gate lines | true | - |
| E03 | AC-0054 | W53 | observation | Revoked and expired token and a lost crawl answer through the route | - | - | - | NOT_RUN | needs owner edits of the consumer file, or stopping the API mid-request (T03) | false | - |
| E04 | AC-0054 | W53 | observation | HOME gate through Traefik, 2026-12-07 14:37:59Z run, consumer `claude-b`; owner-run script edits only the `claude-b` row and probes after each edit | curl with the credential on stdin; gate log | set `status: revoked`, scrape; set `status: active` with `expires_at` 2026-12-01, scrape; restore, scrape and crawl | 0 | PASS | revoked → 401 and expired → 401, each with gate line `consumer=- op=- status=401 origin=ingress_auth class=AUTH_REQUIRED`; after restore scrape 200 `success: true` and crawl 403 `POLICY_DENIED` (crawl permission removed again) | true | - |
| E05 | AC-0054 | W53 | observation | Same run, crawl permission granted to `claude-b` temporarily | curl with the credential on stdin; gate log; read-only psql on `firecrawl-nuq-postgres` | POST `/v2/crawl` `{"url":"https://example.com/","limit":1}` with `Idempotency-Key` `e26-lost-20261207T143759`, client hangs up at 0.3 s; same key resent three times at about +5 s; read `firecrawl_gate.receipts`, `firecrawl_gate.jobs` and `nuq.group_crawl` | 0 | PASS | gate kept the call: `status=499 class=CLIENT_CLOSED ready_status=200 elapsed_ms=6384`. Exactly one `claude-b` receipt for that key, state SUBMITTED, upstream job `01a250f0-bf07-738a-80ef-e6837cfa6f04` (created 14:38:04.437Z, updated 14:38:05.530Z); owner row in `firecrawl_gate.jobs` = `claude-b` (14:38:05.602Z); one `nuq.group_crawl` row since 14:37Z, so no duplicate job. The three resends got 409 `POLICY_DENIED` because they arrived while the original was still in flight, before SUBMITTED. A replay after completion returning the same job was not observed in this run (raced by about 0.1 s); TSK-0034 E24 observed it, and own status and cancel stay covered there | true | - |

##### Resolution Links

E03 (NOT_RUN) was a placeholder without a check; E04 and E05 now observe E26 with their own probes, so they are linked here rather than recorded as a formal resolution.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0054 | accept | accepted | E01,E02,E04,E05 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- 2026-12-07 (about 23:35 KST): the owner accepted AC-0054 in this chat ("Acceptance: AC-0054 (recheck without rebuild), E26 처리"). AC-0037 stays as accepted in TSK-0034 on 2026-12-05; its E26 limit is now observed here (E04, E05).
- Nothing else is open for D-FIRE. D-CLIENT (H01, OpenClaw first gate use) and D-N8N (H02, #1508 after W3) keep their Firecrawl handoffs.

#### Handoff

##### Promotion Receipt

The intake, version and egress recheck of the running Firecrawl on `main` `8129c4e7e`.

##### Next Owner

The Task is completed. D-CLIENT for OpenClaw; D-N8N for the n8n consumer.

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
