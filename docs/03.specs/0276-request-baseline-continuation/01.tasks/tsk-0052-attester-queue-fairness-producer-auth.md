---
title: "Attester Queue Fairness and Producer Authentication Task"
version: "0.4.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0052"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-08"
---

# Attester Queue Fairness and Producer Authentication Task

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

Own AC-0056 and W55 in the [Spec](../spec.md) and [Plan](../plan.md): hy-home.docker's share of two joint items agreed between Hermes (B), blog-data and hy-home.docker (A). It sits next to the Hermes move in [TSK-0036](tsk-0036-hermes-windows-move.md) and does not change its record.

##### Inputs and Authority

On 2026-12-08 (about 02:0x KST) the owner gave the joint agreement in this chat. The A reply file `_workspace/repo-support/analysis/hermes-windows-20261207/REPLY_FROM_HY_HOME_DOCKER.md` §1-2 holds the same text; it is an ignored workspace file and is context only. Direct user authorization is the authority; this record is not.

On 2026-12-08 (about 12:1x KST) the owner asked in this chat for "TSK-0052 E02/E03 implementation" and chose "Widen and implement (Recommended)": E02 and E03 behind an off-by-default flag, with no live change. Inputs: blog-data SPEC-0167 at `dev` `95320feb8f0022c34a7080497dca50e7acc82eb6` (WU-0001 #1343, WU-0002 #1344, WU-0003 tests #1347; read from the blog-data repository), and blog-data's proposal that A runs that Gateway with a temporary data folder and synthetic credentials, following its `tests/workspace/ingestion-queue.test.mjs`. Work runs on branch `feat/attester-queue-cursor` from `main` `44dd1b0f4`.

#### Execution Log

##### Work Performed

###### Queue fairness: cause and agreed split

- **Cause:** the Gateway pages `GET /v1/attestation-queue` by the implicit SQLite `rowid` (`store.mjs:337` in the running image `hy-home/blog-ingestion:bcefdc0c0bc4fced9c47d0624d6ca815ddbcaf48`, blog-data code). The A Attester ends a run with `queue_page_limit` once it passes `MAX_QUEUE_PAGES = 10` (`infra/07-workflow/n8n/workloads/hermes-blog-ingestion/publisher/attester.py`, about lines 27 and 81–116). Items behind the tenth page are never reached while older unsignable items stay in front.
- **Exposure on 2026-12-08:** one report has no attestation, so the limit cannot be reached today. The risk is latent; nothing has failed.
- **blog-data:** defines an explicit stable sequence, excludes finished and quarantined items from the queue view while keeping their ledger, and defines a retry-eligible time.
- **hy-home.docker:** implements a persistent Attester cursor that resumes across runs. An implicit `rowid` alone is never the durable cursor.
- **Joint test:** data that really exceeds 10 pages. No late item and no item that later becomes retry-eligible is missed. After a restart, a VACUUM and restoring an older database there is no duplicate processing and no miss. New processing is held while a restore is in progress.
- **Dependency:** A implements only after the blog-data contract exists.

###### Producer authentication: agreed split

- **blog-data:** defines the credentials and scopes of direct Hermes and of the Publisher.
- **hy-home.docker:** maps the authenticated producer per route: the n8n webhook today, a Publisher route later.
- A producer label in the request body and the Attester signature are not producer authentication.
- **Check:** offline, one producer's credential cannot use another producer's route. This check is a precondition of any Publisher activation.
- **Today:** the only producer path is Hermes → n8n webhook → Gateway; the Publisher was never installed on A.

###### Observation limits

Production quarantine 409 responses and Publisher success responses are unobserved. No request is sent to create them.

###### E02: Attester queue cursor (`--queue-cursor`, off by default)

`publisher/attester.py` gains a cursor mode for the SPEC-0167 queue; `publisher/cli.py attest-queue --queue-cursor` turns it on, and the installed unit does not pass it.

- **Cursor:** `run(cursor=True)` reads pages from the position stored in the private state record `queue-cursor.json` (`{"after": <int>}`). The queue items carry no sequence and `next_after` is null on the last page, so the position advances only to a page's `next_after`, and only when every report on that page and every earlier page is settled (attested, finally rejected, quarantined, deferred or resent). A run reads at most `MAX_QUEUE_PAGES` (10) pages and stops quietly; the next run continues from the stored position instead of failing with `queue_page_limit`.
- **Retry:** a pending source check calls `POST /v1/ingestions/{id}/deferrals` with `retry_at` = min(now + 15 min, first attempt + 6 h). The Gateway takes the report out of the queue and returns it above every stored cursor when that time passes. At 6 h it is signed with the pending items unverified, as before. A 409 `ALREADY_ATTESTED` counts as settled.
- **Restore:** the queue lists only unattested reports, so a report whose local state is `attested` but which the Gateway lists again was lost by a restored older copy. The Attester resends the stored signed bytes (`resent`) and signs and fetches nothing new.
- **Restore hold:** a 503 `{"error":"RESTORE_HOLD"}` on any POST stops the run (`errors.RestoreHold`), keeps the signed body and does not move the cursor.
- **Legacy mode** (no flag) keeps its output and behaviour; `GatewayReader.queue()` is now built on the same `pages()`.

###### E03: route to producer map

`deploy/route-producers.json` maps every route into the Gateway to its authenticated producer and scope, and carries the `route_producers` setting to apply with the WU-0002 Gateway: `ingest` admits `hermes` and `publisher`, and `read`, `attest`, `export_read` and `export_ack` admit only `hermes`. It holds no token or digest.

- Active routes: the Hermes webhook through n8n (`ingest`), `blog-attestation-read` (`read`), `blog-attestation` (`attest`), `blog-export-read` (`export_read`), `blog-export-ack` (`export_ack`).
- Planned, not added: `blog-attestation-defer` for `POST …/deferrals`, behind `blog-attestation-host`. The live Traefik reads its dynamic files from this checkout (TSK-0036 E04), so adding it now would be a live change; it is added with the WU-0001 Gateway and `--queue-cursor`.
- Planned: a Publisher route and credential, only after the offline check below.
- The offline check shows two layers on the blog-data Gateway: the Gateway refuses to start when a Publisher credential holds a Hermes-only scope, and a Publisher credential limited to `ingest` gets 403 `FORBIDDEN` on every Hermes route and on a submission whose body names another producer.

###### Owner decision 2026-12-15

Source: user

In chat on 2026-12-15 the owner, @buenhyden, directed that the Stage 03 records lagging finished work are closed. Every criterion this Task decides is accepted and every Plan pair it holds has PASS evidence, so it is completed; the open items under Remaining Conditions move to the durable owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0052 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0052 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0052 | in-progress | completed | #owner-decision-2026-12-15 |

##### Blockers and Decisions

- **Blocker (resolved 2026-12-08):** the blog-data queue contract arrived (SPEC-0167, `dev` `95320feb`).
- **Decision (joint, 2026-12-08):** the split above; Publisher activation is gated on the offline cross-credential check.
- **Decision (owner, 2026-12-08):** implement E02 and E03 behind an off-by-default flag with no live change ("Widen and implement (Recommended)").

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0056 | W55 | observation | HOME, 2026-12-08, Gateway image `bcefdc0c`, A Attester release `e8fe700ae` | read-only SQLite in `blog-ingestion`; source read | count reports without an attestation; read the queue query and the Attester page loop | 0 | PASS | 1 report without an attestation; the queue is ordered by `rowid` (`store.mjs:337`); the Attester stops at `MAX_QUEUE_PAGES = 10` with `queue_page_limit` | true | - |
| E02 | AC-0056 | W55 | automated | Attester cursor and resume | unittest | tests with more than 10 pages, restart, VACUUM, restore hold | - | NOT_RUN | placeholder before the blog-data contract; superseded by E05 and E06 | false | - |
| E03 | AC-0056 | W55 | automated | route→producer mapping | offline fixture | one producer's credential refused on another route | - | NOT_RUN | placeholder before the blog-data producer scopes; superseded by E07 | false | - |
| E04 | AC-0056 | W55 | automated | Branch `feat/attester-queue-cursor` with the new cursor tests, before the Attester change | Python 3.12 (.venv) unittest, from the workload folder | `python -m unittest discover -s tests -p test_attester_cursor.py` | 1 | FAIL | Witnessed RED: 6 errors (`run() got an unexpected keyword argument 'cursor'`); the legacy-mode test passes | true | - |
| E05 | AC-0056 | W55 | automated | Same branch after the Attester and CLI change | Python 3.12 (.venv) unittest, from the workload folder | `python -m unittest discover -s tests -p test_attester_cursor.py` | 0 | PASS | 11 tests: 10 OK, the blog-data integration test skipped without `HYHOME_BLOGDATA_ROOT` (run in E06). Covered: 23 reports in 12 pages need two runs and each is attested once; restart resumes from the stored cursor; a pending source is deferred and returns above the cursor without starving later reports; deferrals end at the 6 h window and sign unverified; restore resends stored bytes with no new fetch or signature; the restore hold stops the run and keeps the cursor at 0; legacy output unchanged; the real `GatewayReader` posts `{"retry_at":"…Z"}` and maps 201, 409 `ALREADY_ATTESTED`, 503 `RESTORE_HOLD` and other answers; `--queue-cursor` is the only way on | true | E04 |
| E06 | AC-0056 | W55 | automated | blog-data `dev` `95320feb8f0022c34a7080497dca50e7acc82eb6` (scratch checkout, `ajv` 8.20.0 from its `site/web` lock, install scripts off), Node v26.13.1, loopback, temporary data folder, synthetic tokens | Python 3.12 (.venv) unittest with `HYHOME_BLOGDATA_ROOT` set; the blog-data `ingestion-gateway.mjs serve` and `requeue` commands | `python -m unittest discover -s tests -p test_attester_cursor.py -k BlogData` | 0 | PASS | Joint procedure against the real Gateway (WU-0003): 23 reports, page size 2; run 1 attests 20 (10 pages); Gateway stop, `VACUUM`, restart; run 2 attests 2 and defers 1 through the real endpoint (22 attestation rows). Restore of the pre-attestation copy with `RESTORE_HOLD` and `requeue`: the run halts on 503 `RESTORE_HOLD`, 0 attestation rows. After the hold is lifted: 22 resent, 1 deferred again, 0 new attestations signed, 22 attestation rows, no new evidence file and only the pending source fetched again | true | - |
| E07 | AC-0056 | W55 | automated | Same branch and blog-data checkout as E06 | Python 3.12 (.venv) unittest with `HYHOME_BLOGDATA_ROOT` set | `python -m unittest discover -s tests -p test_route_producers.py` | 0 | PASS | 5 tests OK: every Traefik router to the Gateway is in the map with its method and every active map router exists; every route's producer is allowed and only `ingest` admits `publisher`; the map holds no secret word; the Gateway with the map's `route_producers` refuses to start for a Publisher credential holding `read`, `export_read` or `export_ack`; with the planned credentials, the Publisher submits as itself (201) but not as Hermes (403) and gets 403 `FORBIDDEN` on queue, request, attestation, deferral, Export list and ACK routes, while Hermes sees only its own report in the queue | true | - |
| E08 | AC-0056 | W55 | automated | Same branch | Python 3.12 (.venv) unittest, ruff, the Hermes checker | `python -m unittest discover -s tests -p 'test_*.py'` from the workload folder (without and with `HYHOME_BLOGDATA_ROOT`); `ruff check` and `ruff format --check` of the changed Python; `scripts/validation/check-p11-hermes.py` | 0 | PASS | 635 tests OK (8 skipped without the variable: 5 Windows-only and 3 blog-data; 5 skipped with it); ruff clean; P11 cache-only E2E contract 1/1. In CI the blog-data tests skip (NOT_RUN there) | true | - |
| E09 | AC-0056 | W55 | observation | HOME, 2026-12-08 13:16–13:25 KST, owner-approved activation step a ("… 승인하고 진행"); blog-data `dev` `95320feb8f0022c34a7080497dca50e7acc82eb6` | `tests/gateway-image.sh` `build_gateway_image`; the running Gateway's `backup` command; a throwaway `--network none` container of each image | build; `backup --config /run/config.json --output /tmp/bk/pre-spec0167.sqlite3` (private 0700 folder) streamed out with `docker exec cat`; `PRAGMA integrity_check` under the current image; open a copy with the new image, `checkSequences`, counts and an `attestationQueue` read; `readConfig('/run/config.json')` of the production config under the new image (prints keys only) | 0 | PASS | Image `hy-home/blog-ingestion:95320feb…` ID `sha256:ae3268b1c6d05216f393a9eb1139b4932b32df3d448cf633035965c94131e491`, linux/amd64, same entrypoint and user 10001. Backup `~/.local/state/hy-home/blog-ingestion-20261208/pre-spec0167.sqlite3`, 6,471,680 B, SHA-256 `4b9bd999453967945ff6a7dac2d2f3f6b2bb589d06f4de0445da10c003f6d68c` (same inside and outside), integrity ok, schema 5, 89 reports. The new image migrates a copy to schema 6: integrity ok, 89 reports, 88 attestations, 696 Exports, no missing sequence, every sequence equal to its old rowid, sequence check passes, queue empty. The production config validates unchanged (no `route_producers` yet). Two first attempts failed before writing anything: `/tmp` is not a private folder, and `docker cp` cannot read the container's tmpfs | true | - |
| E10 | AC-0056 | W55 | automated | Branch `feat/gateway-spec0167-pin` | Python 3.12 (.venv) unittest; repository checks | Compose pin to `95320feb…`, `blog-attestation-defer` router, `--queue-cursor` in `hermes-attester.service`, plugin 0.4.8, ledger, B acceptance case and test updates; `sync-update-ledger.sh --write`; `check-interface-policy.py`; `tests.validation.test_service_wiring_contracts`, `test_interface_policy`, `test_lan_access`, the supply-chain suites; the workload suite | 0 | PASS | Ledger and n8n source binding re-bound; interface policy 0 violations; wiring 12, interface and LAN 18, supply-chain 149 and workload 635 (8 skipped) OK. The ledger row keeps its 2026-11-30 advisory review time: no new advisory review of the Gateway image was made | true | - |
| E11 | AC-0056 | W55 | observation | HOME, 2026-12-08 14:34–14:51 KST, PR #1557 merged as `7451a4258`; owner-approved steps a to d (owner ran steps c and d with sudo) | Compose 5.8.1, docker CLI, curl, journalctl, read-only SQLite in `blog-ingestion`; `readConfig` of the new config under the new image (keys and producers only) | a) `docker compose --profile blog-ingestion up -d --no-deps blog-ingestion` after confirming no write since the E09 backup (last write the 11:42 KST ACK); b) unauthenticated `POST …/deferrals` and `GET /v1/attestation-queue` through Traefik; c) `install-attester.sh` (owner); d) `route_producers` written into `config.json` in place after a `.pre-route-producers` copy (owner), validated, then `docker compose restart blog-ingestion`; the following Attester runs | 0 | PASS | a) Recreated 05:34:43–05:35:12Z (about 30 s), image `sha256:ae3268b1…`, healthy, schema 6, 89 reports, 88 attestations, 696 Exports, 573 ACKs, no missing sequence, no `SEQUENCE_INVALID`. ACK required set unchanged: report `c9d44d94`'s five Exports `acknowledged`, created at the attestation, no `hold_reason`, sequences 692–696. b) Both routes 401 from the Gateway. Legacy Attester run 14:37 KST clean, `skipped` 1 → 0 because the quarantined report left the queue. c) Release `7451a4258…` with `--queue-cursor`; run 14:45:48 KST reports `deferred` and `resent` counters, all 0, nothing rejected. d) Config accepted with `route_producers` (`ingest`: hermes, publisher; others: hermes), all credentials `hermes`; restart 05:46:46–05:46:51Z, healthy; the next authenticated Attester run (14:50:50 KST) clean, `rejected` 0, no `FORBIDDEN` in the Gateway log. Rollback point: the E09 backup with the `bcefdc0c` image; the config copy `config.json.pre-route-producers` | true | - |

##### Resolution Links

E05 resolves E04 with the same command after the change. E02 and E03 were placeholders for checks that did not exist yet; E05 with E06 are the E02 checks and E07 is the E03 check, recorded as new rows rather than as formal resolutions.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0056 | accept | accepted | E01,E05,E06,E07,E08 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Work unit (1): done; the blog-data contract is SPEC-0167 at `dev` `95320feb`.
- Work unit (2): the Attester cursor is implemented and passes against the blog-data Gateway on A (E05, E06). blog-data judged the result sufficient for WU-0003 (relayed by Hermes, 2026-12-08 13:20 KST); the end-to-end case of a deferred report signed after its `retry_at` through one Gateway and Attester was not run as one test.
- Work unit (3): the route map and the offline cross-producer refusal pass (E07).
- 2026-12-08: the owner accepted AC-0056 in this chat ("Accept AC-0056. … Activation … a–d … 0.4.8 bundle … 에 대해 승인하고 진행") and approved activation steps a to d.
- **Applied 2026-12-08 14:34–14:51 KST (E11): steps a to d.** Open: B reruns `b-acceptance.ps1` for the new 403 case; Publisher activation stays out of scope.
- Activation in this order: a) the Gateway pin `95320feb` (image built, backup and restore tested, E09; source E10; apply = recreate `blog-ingestion` after merge, one-way schema 5→6, rollback = restore the E09 backup into a new data folder with the `bcefdc0c` image); b) `blog-attestation-defer` (live with the merge; B's `b-acceptance.ps1` gains its 403 case for the next Windows run); c) `--queue-cursor` in `hermes-attester.service` (owner runs `install-attester.sh`); d) `route_producers` from `deploy/route-producers.json` added to the Gateway `config.json` by the owner, then a Gateway restart. After a, recheck the ACK required-set rule on the new image.
- Publisher activation stays gated on E07 plus a separate route and credential.
- 2026-12-15 (#owner-decision-2026-12-15): Superseded: the activation order a to d (applied 2026-12-08 14:34 to 14:51 KST, E11).
- 2026-12-15 (#owner-decision-2026-12-15): Live: server B's rerun of `b-acceptance.ps1` for the new 403 case (owner, @buenhyden) and the Publisher activation, which stays gated on E07 plus a separate route and credential agreed with blog-data; both are a post-P17 backlog line.

#### Handoff

##### Promotion Receipt

The joint agreement, the cause locations and the current exposure; the Attester cursor mode and `--queue-cursor`, `deploy/route-producers.json`, `tests/test_attester_cursor.py` and `tests/test_route_producers.py`.

##### Next Owner

@buenhyden for AC-0056 and each activation step; blog-data to confirm the joint result (E06, E07) and to release the WU-0001 and WU-0002 Gateway image.

None in this package since 2026-12-15: the B rerun and the Publisher activation are a post-P17 backlog line (@buenhyden, with blog-data).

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
