---
title: "Host Ownership Realignment Task"
version: "0.9.1"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-10"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0053"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-09"
---

# Host Ownership Realignment Task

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

Own AC-0061 and W60 in the [Spec](../spec.md) and [Plan](../plan.md): hy-home.docker's share of the 2026-12-09 ownership realignment after Hermes and blog-data moved to Windows B (192.168.0.22) while A (Linux 192.168.0.13) keeps Traefik, n8n, the blog-data Gateway, the Attester, Prometheus, Alloy and Restic. It builds on [TSK-0036](tsk-0036-hermes-windows-move.md), [TSK-0044](tsk-0044-d-obs.md), [TSK-0046](tsk-0046-d-n8n.md), TSK-0047 and [TSK-0052](tsk-0052-attester-queue-fairness-producer-auth.md) without changing their records; AC-0056 stays accepted and is not reopened.

##### Inputs and Authority

On 2026-12-09 (KST) the owner pasted "hy-home.docker — Infrastructure Ownership Transfer & Research Delivery Refactoring" (work A to J) and answered "권장안대로" twice: first to a new follow-up Task with a read-only status audit (A, and I's Publisher check) before any change, then to (1) this Task, (2) work D (ingest Hermes only, Publisher off by default) and (3) fixing the document contradictions the audit found. Source and documents only: the live Gateway configuration, credentials, routes, n8n activation, Windows accounts and any real send stay separate owner steps.

#### Execution Log

##### Work Performed

###### A: status audit (read-only, `main` `ce993b1ce`, 2026-12-09)

| Component | Audit state | Basis |
| --- | --- | --- |
| Hermes producer plugin source | SOURCE_APPLIED (canonical here; runs on B) | `hermes-blog-ingestion/hermes-plugin/`; 0.4.7 TESTED (TSK-0036 E59, E60); B install not recorded; 0.4.8 TESTED in source (TSK-0052 E10); AC-0038 pending |
| n8n webhook ingress and its B-only Traefik route | LIVE_APPLIED | TSK-0047 E07; the live workflow's draft `versionId` differs from `activeVersionId` (TSK-0046 E05) |
| Gateway `95320feb`, schema 6, `route_producers` (SPEC-0167 a–d) | SUPERSEDED 2026-12-09 23:32 KST by schema 7 (next row); kept as the rollback image | TSK-0052 E11; E27 |
| Gateway schema 7 (`6a341ffbd1`), `delivery_read` route and two channel credentials | LIVE_APPLIED 2026-12-09 23:32 and 23:35 KST | E24–E27; TSK-0046 E53 |
| Receiver run signal (Alloy `blog_receiver`, Traefik `blog-receiver-otlp`) | LIVE_APPLIED end to end: A 2026-12-09, B token `D:\blog-receiver\signal.bin` by the owner, first signal 2026-12-10 00:42 KST | E28, E30 |
| Attester `e2349ab8`, systemd timer, queue cursor, deferral, textfile metrics | LIVE_APPLIED | TSK-0044 E22, E24; TSK-0052 E11 |
| Publisher | NOT_RUN: never installed on A | `systemctl`, cron, processes and containers show none (E01); TSK-0036 E07 |
| Research mail (email, Telegram, ledger) | Cutover steps 2–3 LIVE_APPLIED (schema 7, two `delivery_read` credentials); flows TESTED and inactive (per-row loop, generation fence, cursor, restore, E47–E51); import, ledger, recipients and activation (steps 4–10) wait for W3 | TSK-0046 E10–E22, E30–E53; AC-0060 pending |
| Backup of the Gateway copy, its config and Attester state | TESTED | TSK-0044 E19–E21, E25; snapshot `62443c72` holds all three (Hermes reply §7-2) |
| Research and Attester alerts | LIVE_APPLIED, except `HermesResearchJobsMissing` (no reload recorded) | TSK-0044 E23–E29 |

The Attester runs through `publisher/cli.py`, which imports most `publisher/` modules (`trust`, `outbox`, `gateway_*`, `private_records` and others), so retiring the Publisher removes only its install path, route and documents; the `publisher/` folder stays.

###### Ownership matrix

| Component | Source owner | Runtime operator |
| --- | --- | --- |
| Hermes producer plugin, prompts, Windows-native code, cron and research skill | Hermes workspace after the move (C); until then this repository stays canonical | B |
| Blog-data API, attestation contract, Receiver, Windows Vault | blog-data | B (Receiver, Vault) |
| Gateway runtime, its configuration and credentials | hy-home.docker | A |
| Attester runtime: deployed code, systemd unit and timer, signing key custody, logs and metrics | hy-home.docker | A |
| n8n ingress, email and Telegram delivery, Traefik routes | hy-home.docker | A |

The GitHub repository owner and each component operator are separate roles; `.github/CODEOWNERS` keeps its single owner rule.

###### D: Hermes-only ingest, Publisher off

`deploy/route-producers.json` sets `ingest` to `["hermes"]` like every other scope, and the Publisher route is `disabled` (no router, no credential, not in `gateway_route_producers`). The Gateway enforces it at startup: a configuration holding any Publisher credential no longer starts, and a request body naming another producer is refused (E03). Live rollout (owner step): confirm the live configuration has no Publisher credential, back it up, apply the map, recreate `blog-ingestion`, check health and one Hermes submission; rollback restores the backed-up configuration and recreates.

###### Document corrections

The Hermes ingestion README names the live selection (`95320feb`, schema 6, `route_producers` applied; since #1582 `6a341ffbd1`, schema 7, rollback image `95320feb`), states that the Publisher was never installed on A and is off, and dates the B-only webhook route. TSK-0036 and AC-0038 still say the Publisher "stays on A"; this Task records the correction instead of editing them. `deploy/update-hermes-plugin.sh` targets a Linux Hermes and is kept only until C moves the plugin.

###### E: Attester runtime ownership and contract

The Attester stays on A and is not merged into the Gateway. hy-home.docker owns its deployed code (`hermes-blog-ingestion/publisher/`, installed by `deploy/install-attester.sh` into `/opt/hermes-attester/releases/<commit>` with the previous release kept), the systemd unit and 5-minute timer, the `hermes-attester` account, the signing key in `/etc/hermes-attester/` (owner-only, never backed up, never sent to B), its `state` and `evidence` directories (backed up nightly), the textfile metrics and alerts, the Gateway credential (`attest` + `read`) and reinstallation. blog-data owns `attestation/2` and the attestation API. A key change is an owner step: new key pair on A, new `export.attestation_keys` entry beside the old one, Gateway recreate, Attester switch, old key removed after every Export signed by it has been acknowledged.

###### F: Receiver signature verification (blog-data implements)

A provides only public facts per key: `key_id` (`hermes-attester-1`), `public_key` as base64 of the Ed25519 SubjectPublicKeyInfo DER (44 bytes), `not_before`, and the contract `attestation/2`. The per-key fingerprint is the SHA-256 hex of those DER bytes, not of the raw 32-byte key or of a config entry; it is separate from the keyset file pin (`attestation_keyset_sha256`, the SHA-256 of B's whole keyset file, which B owns). The source is the Gateway's `export.attestation_keys`, read by the owner with `attestation-pubkey.sh` (public items only). Integrity does not rest on TLS: the key went in the reply file, the fingerprint separately through the owner, and B's Receiver recomputes the fingerprint from the key and refuses the keyset (`KEYSET_INVALID`) on a mismatch. Applied 2026-12-09 23:5x KST: B pinned keyset version 1 (file SHA-256 `95b4c6bb7a47…`), fingerprint `0ddbbc9cacc4…e3bd3183` matched, and the same key verifies all 90 production signatures with a standard library (E29). The private key never leaves A. Rotation adds the new entry before the old one is retired; revocation removes it and makes the Receiver fail closed on any Export signed by it.

###### B: delivery cutover

The 11-step cutover with a rollback per step is in the research-mail README (Selected Start). Each channel has one sender at a time: n8n is enabled only in the same window that turns Hermes direct sending off. Recovery no longer turns Hermes direct sending back on (owner prompt, 2026-12-09): the default recovery holds the affected channel, blocks provider calls, reconciles the ledger and `unknown` results against the provider, and resumes once n8n is repaired. Hermes keeps `deliver=local` and conversation and approval only. Recipients come from the owner-confirmed per-job mapping, not from sameness with old Hermes settings. Gmail label intake and notification sending stay separate, and no Gateway ingest is added to Gmail or a Publisher for sending.

###### H: integrated observation

Existing Prometheus and Grafana only, no new database or container: the Hermes submit (OTLP), Gateway persist and Attester results already carry `job_id`; the delivery ledger rows carry `job_id` and `report_id` per channel. The two-step alerts need a new signal. Correction 2026-12-10 (E33): the schema 7 Gateway image already has a separate `GET /metrics` listener (`metrics.mjs`) with `blog_ingestion_unattested_oldest_age_seconds` and `blog_ingestion_unacknowledged_required_export_oldest_age_seconds` per producer, off in the live config; so no Attester change. Its `metrics.host` accepts only `127.0.0.1`, `::1` or `0.0.0.0`, and `0.0.0.0` would also open it on `n8n_blog_ingest_net` and `blog_export_net`, against the SPEC-0267 rule of a fixed `.2` on a consumer-only network. A asked blog-data to accept an IPv4 literal; then one PR adds `blog_ingestion_metrics_net` (`10.250.58.0/24`, Gateway `.2`, Prometheus only), the scrape job and the two alerts, and the config entry and Gateway recreate are an owner step. Next: export ledger state counts per channel and `job_id` through the existing PostgreSQL exporter or a Grafana PostgreSQL panel after the cutover, and the two-step alerts blog-data proposed (unsigned 30 minutes after submission, unacknowledged 30 minutes after signing) after schema 7.

###### G and C: handoffs

- G (Windows accounts `HY-Owner`, `HermesResearch`, `BlogReceiverSvc`): A changes nothing on Windows. After the split, A's checks are: the Receiver credential reads and acknowledges Exports (`export_read`, `export_ack`), a Hermes credential is refused on those routes (the route map), the Gateway TLS chain verifies with the HOME root CA from B, and the Receiver ACK and recovery work. The Windows-side tests belong to Hermes and blog-data (RUN-0009).
- C move manifest (2026-12-10; the owner now names `buenhyden/hermes-producer-plugin`, public, template only at `7d5f60249`, no release): the plugin imports nothing from `publisher/` and the Attester imports nothing from the plugin, so no code module is shared; the shared parts are the blog-data `ingestion-v1` contract and fixtures (pinned in both repositories to the same blog-data commit) and the route map. Move with history: `hermes-plugin/` (8 files), `deploy/update-hermes-plugin.sh`, `deploy/update-cron-prompts.sh`, `deploy/research-submission-prompt.txt`, `tests/test_research_report_plugin.py`, `tests/test_plugin_bundle.py`, `tests/e2e_collect_harness.py`, `tests/windows/`, and the plugin cases of `tests/test_deploy_scripts.py`. Stay on A: `publisher/`, `deploy/install-attester.sh`, the Attester unit and timer, `deploy/route-producers.json`, `workflow.json` and the Attester and Gateway tests. Switch in order: (1) the new repository imports the files with history and tags the release equal to the installed plugin (0.4.8) with CI running the plugin and Windows suites; (2) B's install takes that tag; (3) one PR here deletes the moved files, removes the two `hermes-plugin/` paths from `.github/workflow-contract.yml` (lines 2390–2391 and 2931–2932 at `e7c11ba47`), splits `test_deploy_scripts.py` and points the README to the new repository. Rollback: revert that PR; the release tag stays. The move adds no Publisher credential and no ingest producer.
- C current state (2026-12-10 21:00 KST, v4 §6): the "no shared code, 8 files" manifest above does not match the current 19-file assembly (8 shared modules, 11 Producer-only). Product PR #2 merged at `d818aae5f102`; its source-lock is `local_review_only` and pins Docker `ce993b1ce109`, whose `publisher/winfs.py` equals the current file. No promotion receipt, Windows install receipt or Docker-side acceptance of the product's local-admin patch exists, so nothing here is removed yet; the product owner supplies the final manifest (source repository/path/revision/hash, converted hash, consumers, install path).
- C (producer source to `hermes-producer`): this repository stays canonical until a single switch. Producer-only files and prompts move; the shared modules keep one source on A with a pinned compatible release; `publisher/` is neither moved nor deleted; the deploy-script test and the CI path lists change in the same switch (Hermes reply §8-1).

###### J: catalogs

`infra/09-platform-ops/service-integration/interface-policy.json` and the route-auth documents do not yet list research mail; they gain it with the cutover, when its credentials and routes exist. `.github/CODEOWNERS` keeps its single owner rule.

###### Receiver run signal (A source)

Current state: live end to end since 2026-12-10 00:42 KST (E28, E30); the rest of this paragraph is the source change as merged. Owner answered "권장안대로" on 2026-12-09 (blog-data SPEC-0169 WU-0002). Source only, nothing applied live at that time: a Traefik route `blog-receiver-otlp.<DEFAULT_URL>` (`POST /v1/metrics`, source `HERMES_OTLP_SOURCE_IP` because the receiver runs on the same host B, 30 requests per minute, 64 KiB) to a new Alloy receiver `blog_receiver` with its own bearer secret `blog_receiver_signal_token` (Compose and root secret declared, no value). Alloy drops every resource that is not `service.name=blog-data-receiver` and every metric except `blog_receiver_last_success_timestamp_seconds` and `blog_receiver_last_outcome`; the series keep only `service_name`. Alerts `BlogReceiverRunStale` (no completed run in 26 hours or series absent) and `BlogReceiverRunFailed` (last outcome -1) with promtool cases, the interface ledger row and handoff `BLOG-RECEIVER-SIGNAL-H01`, and a static test module `tests.validation.test_blog_receiver_signal`. The listener is `4323`, not `4321`: `4321` already belongs to the OpenClaw receiver. Live order (each step needs owner approval): the owner creates the secret file with a random token, recreate `alloy`, Traefik reads the dynamic file, the owner hands the token to blog-data through the owner channel after the Windows account split, blog-data sets `signal_url=https://blog-receiver-otlp.<DEFAULT_URL>/v1/metrics` and `signal_token_file` on B. Rollback: delete the route file and the receiver block, recreate `alloy`. Open: the secret catalog entry (OBS-020) and two catalog and test files outside this change's path list, see E12, E13 and E14.

###### Rev 10 mapping (owner "진행한다.", 2026-12-09)

Rev 10 continues the work units already here, so it is recorded in this Task (ownership, Schema 7, Publisher, observability) and in TSK-0046 (delivery) rather than in a new Task. Status as of 2026-12-09 before the cutover (current state: the Current status section below): n8n delivery SOURCE_READY (hashes equal the #1574 merge, both flows `active=false`); restore-generation safety TESTED (TSK-0046 E21, E23–E28, E30–E46: hold, generation fence, ledger restore from a real dump, hold during calls in flight); Publisher VERIFIED absent on A (no unit or cron, only `hermes-attester`); Attester and Restic unchanged; Producer repository transfer, Receiver trust store, Windows account split and NotebookLM interface NOT_RUN; Schema 7 cutover, workflow activation, sends and credential changes OWNER_APPROVAL_REQUIRED. F, Schema 7: the exact #1367 commit passes blog-data's own Gateway tests, and a database written by the production code migrates on a copy to Schema 7 with the queue order kept and no `SEQUENCE_INVALID` (E21, E22). This is isolation evidence only; the production cutover still follows RUN-0008 (online backup, integrity check, copy migration, approval, switch, health, rollback).

###### Rev 10 operator prompt, document unit (owner pasted prompt, 2026-12-09)

Fixed: research-mail README steps 7, 9 and 10 (owner-confirmed per-job mapping, channel hold as the default recovery, first natural report per channel) and the TSK-0049 telemetry note (4323 is assigned to the blog-data Receiver run signal by #1576). Reused, not repeated: the #1367 Gateway and copy-migration checks and the renumbered `sent`/`unknown` ledger cases (E21, E22, TSK-0046 E28); Publisher absent on A and ingest Hermes-only since 13:38 KST (E04, rechecked earlier the same day). Still open: the next natural Hermes submission with a new 201 and `persisted:true`; the Publisher refusal and Hermes-ingest Export/ACK refusal now pass on the deployed image with isolated credentials (E23); the n8n inventory shows no news automation to migrate (TSK-0046 E29); the Producer public transfer under C with Hermes; Schema 7 cutover steps under RUN-0008, each with its own record.

###### Current status (owner prompt, 2026-12-10)

Read-only check at 00:48 KST on `main` `e7c11ba47` (pipeline behaviour equal to `36c91a74e`; #1528 changed only the Neo4j digest): `blog-ingestion` runs `hy-home/blog-ingestion:6a341ffbd1…` healthy (schema 7, E27; `delivery_read` route and two credentials, TSK-0046 E53); `n8n` and `n8n-worker` run `hyhome/n8n:2.49.7-local` (version 2.49.7); active workflows are `HermesBlogIngest` and `TaskRunnerWarmUp` only, and no workflow changed after 2026-11-14, so the E29 inventory (no news automation to merge) still holds (E31); Alloy healthy with `blog_receiver`. Sending owner: n8n for research email and per-job Telegram; Hermes keeps conversation and approval only, and recovery is channel hold, provider and ledger reconciliation, then n8n resume, never Hermes direct sending. Remaining, with owner and condition:

- Natural Hermes submission 201 `persisted:true` and B install and ACK with signature check: A observes, B confirms. The 2026-12-10 06:40, 07:00 and 07:20 KST runs sent nothing to A; the causes are on B (E32), so this moves to the first submission after Hermes repairs B.
- W3 n8n 3.4.4 (#1492): A, owner approval given; G0–G2 in TSK-0042 and 2026-12-11 17:19 KST at the earliest.
- Delivery steps 4–10 (ledger, inactive import, credentials, test sends, mapping, cursor, activation, first natural send per channel): A, owner approval given; after W3; the owner's per-job recipient mapping and the bot and SMTP credentials.
- Two-step alerts: A; live since 2026-12-10 09:53 KST (E36): Gateway `b964d3142e` with metrics on 10.250.58.2:9464, Prometheus scraping it, three rules loaded. Remaining: report to blog-data (image ID, bind, first scrape) and a dashboard if wanted; no blog-data receipt is recorded yet (v4 §7), and the isolated POST/API 404 checks are not this operating scrape.
- Producer source move (C): Hermes and A; shared-file pin, release, CI and consumer switch in `hermes-producer-plugin`.
- Wiki: Wiki owner; W-DATA, W-INDEX, W-OPS contracts received (corrected 2026-12-10, v4 §8: all three are `NOT_RECEIVED` in TSK-0049; the 10 registered resources are null and nothing is issued before each contract's files, revision, digest and model probe arrive).

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0053 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0053 | ready | in-progress | #work-performed |

##### Blockers and Decisions

- **Owner steps:** applying the route map live; the B cutover of research delivery (TSK-0046 prerequisites, after W3).
- **Other workspaces:** C (plugin move, Hermes), F (Receiver signature check, blog-data), G (Windows accounts, Hermes and blog-data).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0061 | W60 | observation | HOME `main` `ce993b1ce`, 2026-12-09; Task, README, deploy and backup documents | read-only document audit; `systemctl list-unit-files`, `list-timers`, `crontab -l`, `pgrep`, `docker ps` | status classification above; Publisher runtime check | 0 | PASS | Only `hermes-attester` units exist; no Publisher unit, cron, process or container; five document contradictions found | true | - |
| E02 | AC-0061 | W60 | automated | Branch `feat/host-ownership-realignment` | Python 3.12 (.venv) unittest | `python -m unittest discover -s tests -p 'test_*.py'` in the workload folder | 0 | PASS | Map test: every scope admits `hermes` only; the disabled Publisher route has no router and is not allowed; blog-data classes skipped without `HYHOME_BLOGDATA_ROOT` (NOT_RUN there) | true | - |
| E03 | AC-0061 | W60 | automated | Same branch; blog-data `dev` `26fed33db3ebe2ccee5d0a0bc158e196d8c7bd86` checkout, locked `site/web` dependencies with install scripts off, loopback | Python 3.12 (.venv) unittest, node | `HYHOME_BLOGDATA_ROOT=<checkout> python -m unittest discover -s tests -p test_route_producers.py` | 0 | PASS | 7 tests OK: a stray Publisher ingest credential stops startup; a Publisher credential on a Hermes scope stops startup; a Hermes body naming `publisher` gets 403; the Hermes ingest token is refused on the queue, request, Export and ACK routes; Hermes keeps its routes. The live Gateway runs `95320feb`; this ran the schema 7 code | true | - |
| E04 | AC-0061 | W60 | observation | HOME, 2026-12-09 13:37–13:39 KST; owner-run apply script (owner: "applying Hermes-only ingest to the production Gateway (NOT_RUN) 검토후 권장사항으로 진행") | sudo python (producer names only), docker compose, docker inspect, journalctl | pre-check, timestamped backup `config.json.bak-20261209T133757`, `route_producers.ingest` → `["hermes"]`, `docker compose up -d --no-deps --force-recreate blog-ingestion`; Attester run after it | 0 | PASS | Credential producers were `hermes` only; `ingest` was `hermes, publisher`, now `hermes`; every scope `hermes`. Gateway healthy from 13:38:25 KST with no `INVALID_CONFIGURATION`; the 13:38:31 Attester run succeeded. First real Hermes submission under it: 2026-12-10 06:40 KST. Rollback: copy the backup back and recreate | true | - |
| E05 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` from `main` `62fb9dc1d`, 2026-12-09, working tree before the commit | bash, Docker Compose (static) | `bash scripts/validation/validate-docker-compose.sh` | 0 | PASS | 60 selections, 289 services; the missing `secrets/observability/alloy/blog_receiver_signal_token.txt` does not fail validation | true | - |
| E06 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` from `main` `62fb9dc1d`, 2026-12-09, working tree before the commit | bash | `bash scripts/hardening/check-all-hardening.sh` | 0 | PASS | All hardening baselines passed | true | - |
| E07 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` from `main` `62fb9dc1d`, 2026-12-09, working tree before the commit | Python 3.12 | `python3 scripts/validation/check-supply-chain-policy.py --check` | 0 | PASS | `supply_chain_policy=pass`; the update ledger was re-bound first with `bash scripts/operations/sync-update-ledger.sh --write` (13 rows) | true | - |
| E08 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` from `main` `62fb9dc1d`, 2026-12-09, working tree before the commit | Python 3.12 | `python3 scripts/validation/check-interface-policy.py` | 0 | PASS | 154 interfaces, 9 file routers, 0 violations; the new router and handoff `BLOG-RECEIVER-SIGNAL-H01` are listed | true | - |
| E09 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` from `main` `62fb9dc1d`, 2026-12-09, working tree before the commit | promtool from the cached `prom/prometheus:v3.14.0` image, `--network none` | `python3 -m unittest tests.validation.test_compose_baseline_gates.ContainerThrottleAlertNativeTests` | 0 | PASS | `hermes-pipeline-alerts.test.yml` gained healthy, stale, absent, no-series and failed cases for `BlogReceiverRunStale` and `BlogReceiverRunFailed`; the same fixture also passed through `docker run ... promtool test rules` directly (SUCCESS) | true | - |
| E10 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` from `main` `62fb9dc1d`, 2026-12-09, working tree before the commit | Python 3.12 unittest | `python3 -m unittest tests.validation.test_blog_receiver_signal tests.lib.gate.test_github_workflow_contract tests.lib.test_surface_ownership` | 0 | PASS | 8 module tests (route is POST /v1/metrics only from the host B allowlist to alloy:4323, receiver has its own token and bearer, filter keeps `blog-data-receiver` and the two gauges, secret only on `alloy`, no 4323 publication, alert expressions) and 72 workflow-contract and surface-ownership tests | true | - |
| E11 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` from `main` `62fb9dc1d`, 2026-12-09, working tree before the commit | Alloy v1.22.0 (the Compose pin, already local), `--network none` | `docker run --rm --network none -v <config dir>:/etc/alloy:ro grafana/alloy:v1.22.0@sha256:9acc2529... validate --stability.level experimental /etc/alloy/config.home.alloy` | 0 | PASS | The whole `config.home.alloy` validates, including the new filter; a copy with an unknown attribute in the filter is rejected (negative control). `fmt` also parsed it | true | - |
| E12 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` from `main` `62fb9dc1d`, 2026-12-09, working tree before the commit | Python 3.12 | `python3 scripts/validation/check-operations-catalog.py` | 1 | FAIL | `service-inventory-drift`: the alloy row of `docs/90.references/01.research/0002-agentic-engineering-research-pack/m0021-local-docker-service-consolidation.md` lists the secrets without `blog_receiver_signal_token`. That file is outside this change's path list and was not edited | true | - |
| E13 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` from `main` `62fb9dc1d`, 2026-12-09, working tree before the commit | Python 3.12 unittest | `python3 -m unittest tests.validation.test_compose_baseline_gates.RouteAuthContractTests` | 1 | FAIL | The route table in `tests/validation/test_compose_baseline_gates.py` has no entry for `blog-receiver-otlp` (expected `collector-bearer-and-ip-allowlist`); the file is outside this change's path list and was not edited | true | - |
| E14 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` from `main` `62fb9dc1d`, 2026-12-09, working tree before the commit, with an OBS-020 entry for `blog_receiver_signal_token` added to the secret catalog | Python 3.12 unittest | `python3 -m unittest tests.validation.test_secret_catalog_contract` | 1 | FAIL | Two tests fail: the issued-ID set comes from `secrets/SENSITIVE_ENV_VARS.md.example` (no OBS-020 there) and `evidence_ref` must start with `docs/03.specs/0204-`. Both need files outside the path list (`secrets/` is never edited here), so the catalog entry was reverted and the baseline's own error (`referencing` module missing) is unchanged | true | - |
| E15 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` from `main` `62fb9dc1d`, 2026-12-09, working tree before the commit | Python 3.12 metadata checker, markdownlint-cli2 0.23.0, ruff | `python3 scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main`; `markdownlint-cli2` on the changed documents; `ruff check` and `ruff format --check` on the two changed Python files | 0 | PASS | Metadata: selected=6, violations=0; markdownlint 0 errors on the five changed READMEs and operations documents and on this Task; ruff clean | true | - |
| E16 | AC-0061 | W60 | automated | Same branch after adding `blog_receiver_signal_token` to the alloy secret list in `m0021-local-docker-service-consolidation.md` (owner: "추가 허용 (Recommended)") | Python 3.12 | `python3 scripts/validation/check-operations-catalog.py` | 0 | PASS | No `service-inventory-drift` | true | E12 |
| E17 | AC-0061 | W60 | automated | Same branch after adding `blog-receiver-otlp` to the route table in `test_compose_baseline_gates.py` and to the GDE-0079 route table (owner: "추가 허용 (Recommended)", twice) | Python 3.12 unittest | `python3 -m unittest tests.validation.test_compose_baseline_gates.RouteAuthContractTests` | 0 | PASS | Route table and guide table name the new router with `collector-bearer-and-ip-allowlist` | true | E13 |
| E18 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` at `72b61ee73` plus the owner's template row, 2026-12-09: OBS-020 in the secret catalog, the OBS-020 row added by the owner to `secrets/SENSITIVE_ENV_VARS.md.example` (owner: "둘 다 내가 수정 허용 (Recommended)"), and the `blog-receiver-otlp` probe in `b-acceptance.ps1` | Python 3.12 unittest (.venv) | `python3 -m unittest tests.validation.test_secret_metadata_sync.PublicSecretSchemaTests tests.validation.test_secret_catalog_contract.SecretCatalogContractTests.test_catalog_covers_issued_ids_without_renumbering_or_an_alias_value tests.validation.test_interface_policy tests.validation.test_blog_receiver_signal` | 0 | PASS | 42 tests OK; these are the three secret tests and the interface-policy test that failed in the first CI run of #1576 | true | - |
| E19 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` at `72b61ee73` plus the owner's template row, 2026-12-09 | Python 3.12 unittest | `python3 -m unittest tests.validation.test_secret_catalog_contract` | 1 | FAIL | 12 of 13 pass; the one error is `ModuleNotFoundError: referencing` in this host's Python, the same gap as before the change (E14). CI installs `scripts/requirements.txt` and is the pass evidence for this suite | true | - |
| E20 | AC-0061 | W60 | automated | Branch `feat/blog-receiver-signal` at `54d4519f3` plus the owner's corrected OBS-020 template row (date and purpose taken from the catalog after CI reported `catalog_public_source_drift`), 2026-12-09, with the declared `jsonschema` dependency installed in `.venv` | Python 3.12 unittest | `python3 -m unittest tests.validation.test_secret_catalog_contract` | 0 | PASS | Run together with `tests.lib.ops.test_openbao_consumer_migration` and the public secret schema tests: 67 tests OK, `load_catalog` finds no drift | true | E19 |
| E21 | AC-0061 | W60 | automated | scratch checkouts of blog-data `95320feb` (production Gateway) and `b299890e3` (#1367 merge), locked `site/web` packages, loopback, synthetic credentials, 2026-12-09 | Node 26.13.1 `node --test` | `node --test tests/workspace/ingestion-*.test.mjs` (blog-data at `b299890e3`) | 0 | PASS | 106 tests, 0 fail, 0 skip; covers the 6 to 7 upgrade, the restore hold 503 and a cursor from before a restore | true | - |
| E22 | AC-0061 | W60 | automated | scratch checkouts of blog-data `95320feb` (production Gateway) and `b299890e3` (#1367 merge), locked `site/web` packages, loopback, synthetic credentials, 2026-12-09; the new code opens only a copy of the directory the production code wrote | Python 3.12, Node 26.13.1 | `python3 -I schema7_copy_migration.py` (scratch) | 0 | PASS | 9/9: three reports stored by `95320feb`, DB Schema 6 and `integrity_check ok`; `b299890e3` on the copy lists the same queue in order, accepts a new report (201), stops without `SEQUENCE_INVALID`; copy Schema 7 and intact; original still Schema 6 | true | - |
| E23 | AC-0061 | W60 | automated | Deployed Gateway image `sha256:ae3268b1c6d0` (tag `95320feb`, the image the live `blog-ingestion` runs, healthy since 13:38:25 KST) in two throwaway containers, `--network none`, read-only root, tmpfs data, synthetic credentials, the repository route map (`ingest: [hermes]`); the live Gateway and its config were not touched, 2026-12-09 | Python 3.12, docker | `python3 -I deployed_image_producer_check.py` (scratch) | 0 | PASS | 11/11: a stray Publisher ingest credential stops startup (exit 1); Hermes-only starts; Hermes ingest 201 with `persisted:true`; unknown Publisher token 401; Hermes token posing as Publisher 403; the Hermes ingest token gets 403 on `GET /v1/exports`, `GET /v1/exports/{id}`, `POST /v1/exports/{id}/acks` and `GET /v1/attestation-queue`; `export_read` control 200; no container left. Publisher still absent on A (only the `hermes-attester` unit and timer) | true | - |
| E24 | AC-0061 | W60 | automated | Gateway image `sha256:98218a8175e2`, built 2026-12-09 23:02 KST from blog-data `6a341ffbd1681423ecb56d96f08485fd723f2ed1` with its `.github/docker/ingestion.Dockerfile`; blog-data's reply names this candidate, receiver blob `5b003e0e` matches `87a6f37a88`, and the only Gateway-side change after `b299890e3` is a comment and a schema description; throwaway containers, `--network none`, synthetic credentials | Python 3.12, docker | `python3 -I c6_delivery_read.py`, `python3 -I c6_producer.py` (scratch copies of the E23 and TSK-0046 E52 checks pointed at the new image) | 0 | PASS | 19/19 and 11/11: both `delivery_read` credentials read the delivery list (200) and get 403 on exports and the attestation queue; unknown token 401; Hermes ingest token 403 on the delivery list; stray Publisher credential stops startup; Hermes ingest 201 `persisted:true`; Hermes ingest token 403 on Export, ACK and queue routes; `export_read` control 200; no container left | true | - |
| E25 | AC-0061 | W60 | automated | RUN-0008 schema boundary steps 1 and 2, 2026-12-09 23:06 KST: online backup by the running `95320feb` image (the nightly method) into an owner-only 0700 folder outside Git; then that copy opened by the new image with the production config mounted read-only in a container with no network, read-only root and tmpfs data; the live Gateway kept running unchanged | bash, docker, Python 3.12 sqlite3 | `NEW=sha256:98218a81... schema7-rehearsal.sh` (scratch) | 0 | PASS | Backup `user_version` 6, `integrity_check ok`, 0 foreign-key violations, sha256 `0c3a51b652fe`; 91 reports, 646 candidates, 90 attestations, Exports 585 acknowledged and 123 held. New image on the copy: serve up, unauthenticated summary 401, no `SEQUENCE_INVALID`, `INVALID_CONFIGURATION` or `UNSUPPORTED_SCHEMA`; after: `user_version` 7, `integrity_check ok`, the same counts, 74 delivery rows | true | - |
| E26 | AC-0061 | W60 | automated | Branch `feat/gateway-schema7`: Compose pin `hy-home/blog-ingestion:6a341ffbd1…`, tech-stack, wiring test, README 1.9.0 and the supply-chain ledger rebound by `ledger_rebind --write` (7 rows, 1 include input, n8n source binding) | Python 3.12 (.venv), bash | `python -m unittest tests.validation.test_service_wiring_contracts`; `validate-docker-compose.sh`; `check-all-hardening.sh`; `check-supply-chain-policy.py --check` | 0 | PASS | 12 tests OK; Compose and hardening exit 0; `supply_chain_policy=pass` | true | - |
| E27 | AC-0061 | W60 | automated | Live switch on main `dd08fa264` (#1582), 2026-12-09 23:31–23:32 KST, owner-approved, RUN-0008 step 3: fresh online backup by the running `95320feb` image into the owner-only folder, `docker compose stop`, data folder listed read-only as UID 10001, `docker compose up -d --no-deps --force-recreate blog-ingestion` | bash, docker, Python 3.12 sqlite3 | `schema7-switch.sh` (scratch) | 0 | PASS | Recovery point `pre-switch-20261209T143131Z.sqlite3` schema 6, integrity ok, sha256 `0c3a51b652fe` (same as E25: no writes in between). After stop only `ingestion.sqlite3` (6635520 bytes) remained, no WAL or SHM. New container healthy, image ID `sha256:98218a8175e2`, start log `export_enabled:true`, no `SEQUENCE_INVALID`, `INVALID_CONFIGURATION` or `UNSUPPORTED_SCHEMA`; post-switch backup schema 7, integrity ok, 0 FK violations, 91 reports, 90 attestations, 585 acknowledged and 123 held Exports, 74 delivery rows. Attester 23:33:36 KST `Result=success` (nothing queued) | true | - |
| E28 | AC-0061 | W60 | observation | Receiver run signal on A, 2026-12-09 23:4x KST, owner-approved: the owner created `secrets/observability/alloy/blog_receiver_signal_token.txt` (mode 640, 64 bytes, value never shown), then `docker compose up -d --no-deps --force-recreate alloy` (the only Alloy change since its 12-07 start is #1576) | docker, curl | `docker exec alloy test -s /run/secrets/blog_receiver_signal_token`; unauthenticated `POST http://127.0.0.1:4323/v1/metrics` from the Alloy network namespace; `POST https://blog-receiver-otlp.hy.home.arpa/v1/metrics` from A | 0 | PASS | Alloy healthy, no error log, secret mounted; receiver 401 without token; public route 403 from A (source allowlist B only). The token-bearing path is proven only by B's first run, after blog-data names the B token path and the owner places the token | true | - |
| E29 | AC-0061 | W60 | automated | Public key `hermes-attester-1` as sent to blog-data (`MCowBQYDK2Vw…qCE=`), Python 3.12 `cryptography` in `.venv`; signed messages rebuilt by blog-data `6a341ffbd1` `recordAttestation` and `attestationMessage` from a private copy of the pre-switch backup (copy deleted after), 2026-12-10 | Python 3.12 cryptography, Node 26 | `load_der_public_key`; `public_bytes(DER, SubjectPublicKeyInfo)`; `Ed25519PublicKey.verify` over 90 stored signatures; one-bit tamper; a foreign synthetic key | 0 | PASS | Ed25519, DER 44 bytes, re-export byte-equal, fingerprint `0ddbbc9cacc4ba33f0e72b2bde7fa263372e85154089db9392502197e3bd3183` (equal to B's); 90 of 90 production signatures verify, all `key_id` `hermes-attester-1`; tampered message and foreign signature refused | true | - |
| E30 | AC-0061 | W60 | observation | B Receiver with `signal_url` and `signal_token_file` `D:\blog-receiver\signal.bin` (owner-created, DPAPI CurrentUser), Prometheus on A, 2026-12-10 00:03–00:42 KST | Prometheus HTTP API | `blog_receiver_last_outcome`; `blog_receiver_last_success_timestamp_seconds`; `otelcol_receiver_accepted_metric_points_total` for `blog_receiver` | 0 | PASS | No series before B's first real run; at 00:42 KST outcome `1`, last success about 00:42:04 KST, 2 points accepted, 0 refused, labels only `service_name=blog-data-receiver`; proves B's token-bearing path, not only A's 401 and 403 | true | - |
| E31 | AC-0061 | W60 | observation | Read-only on A, 2026-12-10 00:48 KST, `main` `e7c11ba47` | docker, psql (read-only transaction) | `docker inspect blog-ingestion n8n n8n-worker alloy`; `n8n --version`; `SELECT id, name, active, "updatedAt" FROM workflow_entity` | 0 | PASS | `blog-ingestion` `6a341ffbd1…` healthy; `n8n` and `n8n-worker` `hyhome/n8n:2.49.7-local` healthy, version 2.49.7; 12 workflows, active only `HermesBlogIngest` and `TaskRunnerWarmUp`, newest change 2026-11-14 (before TSK-0046 E29), so no new news automation or Telegram workflow to merge; Alloy healthy | true | - |
| E32 | AC-0061 | W60 | observation | Read-only on A, 2026-12-10 07:34–07:43 KST, `main` `2ee8982c8`; Traefik access log kept from 2026-12-09 05:28Z; B's `research-host` and `hermes-agent` logs in A's Loki (report text and search terms not read) | docker logs, Loki and Prometheus HTTP API | `docker logs --since 2026-12-09T21:30:00Z` for traefik, searxng-gate, crawl4ai-gate, firecrawl-gate; Loki `query_range` on service `research-host` from 21:00Z to 22:45Z; Prometheus `ALERTS` and `hermes_research_last_success_timestamp_seconds` | 0 | PASS | From 06:30 to 07:43 KST no request on the submit router `hermes-blog-ingestion-webhook` and none from B on the search routers; the three gates logged 0 lines (last requests SearXNG 12-08 22:24 KST, Crawl4AI 12-09 07:22 KST). B traffic was OTLP 1,486, Export reads 6 and the Receiver signal (06:12 to 07:42 every 15 minutes), all 200. Causes in B's logs, before any request to A: 06:40 OpenAI `no credits remaining` then fallback, run ended after 35 s with no research tool; 07:00 local SearXNG `127.0.0.1:8889` refused (Errno 10061) and `collect_research_source` `source_unavailable` 7 times; 07:20 the same refusal and `submit_research_report` `report_path_not_allowed` twice; cron session IDs in `local-` form leave `cron_job_id` NULL. Not caused by the schema 7 switch or the Alloy recreate; the first schema 7 submission waits for B's repair (sent to Hermes and blog-data) | true | - |
| E33 | AC-0061 | W60 | observation | Running Gateway `hy-home/blog-ingestion:6a341ffbd1…`, read-only, 2026-12-10 07:3x KST | docker exec, docker logs | read `scripts/lib/ingestion/metrics.mjs` and `config.mjs`; Gateway log event `listening` | 0 | PASS | `metricsText` serves `blog_ingestion_unattested_oldest_age_seconds`, `blog_ingestion_unacknowledged_required_export_oldest_age_seconds`, `blog_ingestion_deferred_reports`, `blog_ingestion_exports` and `blog_ingestion_restore_hold` with a producer label only, on a listener separate from the API that answers `GET /metrics` alone; config `metrics.host` enum `127.0.0.1`, `::1`, `0.0.0.0`; live `metrics_port` null. Corrects H: no Attester change is needed | true | - |
| E34 | AC-0061 | W60 | automated | Branch `feat/gateway-age-alerts` commit `4244f62a8` from `main` `dc31def80`, 2026-12-10 08:0x KST; blog-data accepted an IPv4 `metrics.host` (#1392, `dev` `b964d3142e`) | promtool from the cached `prom/prometheus:v3.14.0` image with `--network none`; Python 3.12 (.venv); ruff; markdownlint-cli2 | `python -m unittest tests.validation.test_compose_baseline_gates.ContainerThrottleAlertNativeTests`; `python -m unittest tests.validation.test_p02_service_contracts tests.validation.test_interface_policy tests.validation.test_lan_access`; `python -m unittest tests.validation.test_compose_baseline_gates.NetworkSegmentationContractTests tests.lib.ops.test_compose_observation`; `check-interface-policy.py`; `validate-docker-compose.sh`; metadata `check-changed` | 0 | PASS | New `blog_ingestion_metrics_net` 10.250.58.0/24 (Gateway `.2`, alias `blog-ingestion-metrics`, Prometheus only), scrape job `blog-ingestion`, alerts `BlogIngestionReportUnsigned`, `BlogIngestionExportUnacknowledged` (30 minutes) and `BlogIngestionMetricsDown` (10 minutes), bind fragment `deploy/gateway-metrics.json`. promtool SUCCESS on the fixture, and a copy expecting no alert at 40 minutes FAILED (negative control); 63 and 22 tests OK; interface policy 0 violations; Compose 60 selections passed; metadata 0 violations in 21 files. Residual accepted: the API on 8787 binds 0.0.0.0 because it serves two networks, so Prometheus can reach it on `.2`, where every route needs a bearer token Prometheus does not hold | true | - |
| E35 | AC-0061 | W60 | automated | Gateway image `sha256:631b9f377a2dc3d372612f5b887e2b782322e8288126d0cd8fd599504491217d`, built 2026-12-10 08:27 KST from blog-data `b964d3142e2ed50558ec89a0d02cc401c06dc4fb` with its `.github/docker/ingestion.Dockerfile`; image inputs changed after `6a341ffbd1`: `config.mjs` (IPv4 `metrics.host`), `package-lock.json` (DOMPurify 3.5.1, minimatch 11.0.12) and the profile registry, schema code unchanged (blog-data agreed 08:56); throwaway internal networks and containers, synthetic tokens, tmpfs data; branch commits `28c46f431` and `73e3e07d5` | Python 3.12, docker, `curlimages/curl:8.11.1`; `ledger_rebind` and `check-supply-chain-policy.py` (.venv) | `python3 -I metrics_bind.py NEW OLD` (scratch); `python3 -I c6_delivery_read_b964.py`, `python3 -I c6_producer_b964.py` (E24 checks pointed at the new image); `ledger_rebind --write`; `check-supply-chain-policy.py --check`; `python -m unittest tests.validation.test_service_wiring_contracts` | 0 | PASS | Metrics bind 12/12 plus the old-image case rerun 2/2: the new image listens on 8787 and on the fixed metrics address (`metrics_port` 9464); `GET /metrics` 200 with both age gauges from the metrics network; the metrics port refused from the API network; `POST` and an API path on the metrics port 404; the API 401 without a token from both networks; a name, an octet of 256, a leading zero and the API port each stop startup with `INVALID_CONFIGURATION`; `6a341ffbd1` also refuses an IPv4 `metrics.host`, so a rollback removes `metrics` first; nothing left behind. The first old-image attempt timed out at 20 s while `sdb` was at 100% busy and passed with a 180 s wait. E24 checks 19/19 and 11/11 on the new image. Ledger: Gateway row declares the new tag, 20 rows hash-only, policy pass; wiring tests 12 OK after expecting the third network | true | - |
| E36 | AC-0061 | W60 | observation | HOME `main` `6caacc827` (#1588), owner approval "승인" 2026-12-10 09:4x KST; step A run by the owner 09:44:35–09:46:04 KST, step B run by the agent 09:48:13–09:53:51 KST, recovery 09:55 KST | bash, docker compose, `compose-start.py`, curl from `curlimages/curl:8.11.1` on the two networks, Prometheus query and rules APIs | `gateway-metrics-apply.sh gateway` (backup, `metrics` added with sudo, `docker compose up -d --no-deps --force-recreate blog-ingestion`); `gateway-metrics-apply.sh prometheus` (optional UIs stopped, `plan --selection HOME --dev-data-expected on`, `up --plan`, UIs restarted); `compose-start.py recover --token`; `docker start airflow-worker` | 0 | PASS | A: config `metrics` 10.250.58.2:9464 with API 0.0.0.0:8787 unchanged, backup kept owner-only; `blog-ingestion` on `sha256:631b9f377a2d` healthy 09:45, `metrics_port` 9464, no configuration or sequence error; metrics network `GET /metrics` 200; first values for `hermes`: unattested and unacknowledged ages 0, deferred 0, Exports ready 0, held 123, acknowledged 585, conflict 0, restore hold 0; from `n8n_blog_ingest_net` port 9464 refused and the API 401. B: the first plan was refused (`invalid_dev_state`, the dev-data flag was missing) and the four UIs were restarted by hand; the second run recreated Prometheus 09:50 (healthy) and the Airflow apiserver, triggerer and scheduler, then `up` hit its time limit (`START_FAILED`, `controller_exit_124`) with `airflow-worker` created but not started while `sdb` was saturated; `recover` returned `RECOVERED` with `airflow-worker` the only incomplete service, which then started healthy. Prometheus: `up{job="blog-ingestion"}` 1 (label `expected_state=off` because the Gateway keeps its own profile outside the HOME selection), both ages scraped, rules `BlogIngestionReportUnsigned`, `BlogIngestionExportUnacknowledged` and `BlogIngestionMetricsDown` health ok and inactive; firing only the expected research alerts; down only `flower` (expected off) | true | - |

##### Resolution Links

None: no earlier non-PASS row.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0061 | accept | pending | E01,E02,E03,E04,E16,E17,E18,E20,E21,E22,E23 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

- Done 2026-12-09 13:38 KST (E04): the route map is live; check the first Hermes submission at 2026-12-10 06:40 KST.
- Receiver run signal (A source): live order: owner creates the secret file, recreates Alloy, the Traefik file is picked up, the token goes to blog-data after the Windows account split, then the receiver sets `signal_url` and `signal_token_file`.
- Plans recorded (E, F, B, H, G, C, J); each live step needs its owner approval. Remaining source work: the ledger metrics panel (H) and the catalog entries (J) at the cutover.

#### Handoff

##### Promotion Receipt

The status audit, the ownership matrix, the Hermes-only route map with its tests and the README corrections.

##### Next Owner

@buenhyden for AC-0061 and the live route map; Hermes for C; blog-data for F; both for G.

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
