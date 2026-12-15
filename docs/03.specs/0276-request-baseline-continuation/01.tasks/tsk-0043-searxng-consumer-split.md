---
title: "SearXNG Consumer Split Task"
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
artifact_id: "SPEC-0276-TSK-0043"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-06"
---

# SearXNG Consumer Split Task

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

Own AC-0047 and W46 in the [Spec](../spec.md) and [Plan](../plan.md): split the SearXNG API budget by Basic user and add measured web engines.

##### Inputs and Authority

On 2026-12-06 (KST) the owner decided, in this chat, to split the SearXNG API consumer into `hermes` and `openclaw` at 6:4, to raise the combined limit to 15 searches a minute, and to add search engines so Google CSE does not carry the whole upstream load.

The Windows side (B) asked for the combined limit to stay at the pre-split 10 a minute, burst 5, concurrency 2. The owner confirmed 15 a minute (hermes 9, openclaw 6) with the added engines. The rollback is a one-line change of the global constant `TOTAL` back to `(10, 5, 2)`, which gives hermes 6/3/1 and openclaw 4/2/1.

This work recreates no container. Engine checks ran in throwaway containers only. Work runs on branch `feat/searxng-consumer-split` from `ea6be9c78`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Gate budget

| Budget | Searches a minute | Burst | Concurrency |
| --- | --- | --- | --- |
| Global `TOTAL` (every consumer together) | 15 | 6 | 3 |
| `hermes` (0.6 of the total) | 9 | 4 | 2 |
| `openclaw`, the legacy `searxng-api` and any other user (0.4) | 6 | 2 | 1 |

A search needs a token and a slot from its own share and from the total. A refusal names the limit (`consumer_rate`, `consumer_concurrency`, `global_rate`, `global_concurrency` or `admission_queue_full`). The 6-second admission wait and the 4-waiter cap are unchanged. Every log row, a 429 included, now carries `waited_ms`, which B could not get before.

###### Engines (owner tests, excluded from operations counts)

A throwaway container on the pinned image `searxng/searxng:2026.11.30-ac80ddb03`, default bridge network, with only the candidate engines active. Each query was sent once, concurrency 1, with 2 s between queries, on 2026-12-06 01:05–01:08Z.

| Engine | Results per query | Top-five relevance | p50 / max | Decision |
| --- | --- | --- | --- | --- |
| naver | 13, 9, 16, 8, 12, 5 | 29/30 | 461 / 489 ms | Added (Korean and English) |
| yandex | 15 on every query | 30/30 | 607 / 1269 ms | Added |
| mojeek | 10, 0, 10, 0, 10, 10 | 20/20 | 881 / 1317 ms | Added (English only) |
| mwmbl | 27, 1, 79, 37, 13, 1 | 22/22 | 357 / 793 ms | Not added: one result for each Korean query |
| startpage | 0 | - | - | Not added: CAPTCHA, then suspended |
| yep | 0 | - | - | Not added: HTTP error |

A network-less load of the new `settings.yml` listed naver, yandex and mojeek as enabled general engines, with the existing bing, yahoo and google cse. One SearXNG search goes once to every enabled engine, so each engine's rate equals the gate total.

###### Users

The Traefik middleware `searxng-api-auth` and its users file `INFRA-008` stay. The owner adds the `hermes` and `openclaw` lines with their own password files (RUN-0110 step 6). The two password files get catalog rows in a follow-up PR, together with the owner's public registry rows. The legacy user stays until B confirms the switch.

###### Owner decision 2026-12-15

Source: user

In chat on 2026-12-15 the owner, @buenhyden, directed that the Stage 03 records lagging finished work are closed. Every criterion this Task decides is accepted and every Plan pair it holds has PASS evidence, so it is completed; the open items under Remaining Conditions move to the durable owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0043 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0043 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0043 | in-progress | completed | #owner-decision-2026-12-15 |

##### Blockers and Decisions

- **Owner decision, 2026-12-06:** the total is 15/6/3 over B's request for 10/5/2; rollback is `TOTAL = (10, 5, 2)`.
- **Owner run:** the two htpasswd users and their password files.
- **Owner approval:** recreating `searxng` and `searxng-gate` at the merged SHA.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0047 | W46 | automated | New tests before the gate change | Python 3.12 unittest | `python -m unittest tests.validation.test_searxng_gate` | 1 | FAIL | Witnessed RED: 24 tests, 10 errors (`LIMITS` missing) | true | - |
| E02 | AC-0047 | W46 | automated | Branch with the gate change | Python 3.12 unittest | `python -m unittest tests.validation.test_searxng_gate` | 0 | PASS | 24 tests: owner limits, global rate, global concurrency, legacy share, `waited_ms` on refusals, existing budget and wait tests | true | E01 |
| E03 | AC-0047 | W46 | observation | Throwaway SearXNG on the pinned image, 2026-12-06 01:05–01:08Z | docker, the image's Python | Owner-test queries with `engines=<name>` | 0 | PASS | Engine table above | true | - |
| E04 | AC-0047 | W46 | observation | New `settings.yml`, network-less throwaway container | docker | `GET /config` | 0 | PASS | naver, yandex, mojeek enabled | true | - |
| E05 | AC-0047 | W46 | automated | Branch head | Python 3.12, ruff | `python -m unittest tests.validation.test_searxng_gate tests.validation.test_p02_service_contracts`; ruff | 0 | PASS | 69 tests; ruff clean | true | - |
| E06 | AC-0047 | W46 | observation | HOME after the owner's apply at `69a91bf02`, 2026-12-06 10:44 KST | docker CLI, the image's Python | `docker inspect`; `sha256sum` of the mounted gate and settings files; gate `TOTAL` and `LIMITS`; SearXNG `GET /config` | 0 | PASS | Owner added the `hermes` and `openclaw` htpasswd users (RUN-0110 step 6; `cut -d: -f1` printed searxng-api, hermes, openclaw) and recreated Traefik at 10:36:57 KST. The first `up -d` without `--force-recreate` kept the old files (10:39 KST: gate `24524d43…`, settings `599b423e…`); the owner's rerun with `--force-recreate` started `searxng` at 10:41:14 and `searxng-gate` at 10:42:16 KST, both healthy, gate `41231a81…` and settings `7670a189…` equal to main, `TOTAL (15, 6, 3)`, `hermes (9, 4, 2)`, `openclaw (6, 2, 1)`, naver, yandex and mojeek enabled | true | - |
| E07 | AC-0047 | W46 | observation | B (Windows .22) one owner-test search through each proxy, 2026-12-06 02:35 UTC; owner tests, excluded from operations counts | B report and A gate and Traefik logs | Match of each `X-Diagnostic-Id` in the `searxng-gate` log | 0 | PASS | `302e258f596745369e5ac02131cb6a0d` (Hermes, 8889): `consumer=hermes`, 200, `PARTIAL_SUCCESS`, 48 results, `engine_failures=UPSTREAM_UNAVAILABLE`, `waited_ms=0`, Traefik 02:35:12 UTC 4650 ms. `e31c004f0a934f568740f243b9d7d9c2` (OpenClaw, 8891): `consumer=openclaw`, 200, `SUCCEEDED`, 48 results, `waited_ms=0`, Traefik 02:35:16 UTC 980 ms. No `searxng-api` request since the recreate. B's clock reads about 3 s ahead of A (A `NTPSynchronized=yes`) | true | - |
| E08 | AC-0047 | W46 | observation | HOME, 2026-12-07, after the owner-approved merge of #1512 (`8f9a54811`) | docker CLI | `docker compose --profile searxng up -d --no-deps --force-recreate searxng-gate`; gate LIMITS and script identity | 0 | PASS | searxng-gate recreated 03:12:40Z, healthy 03:14:04Z, script = main. LIMITS (per minute, burst, concurrency): hermes 7,3,1; openclaw 4,2,1; agents 4,2,1, pooled for claude-a, claude-b, codex-a and codex-b; TOTAL 15,6,3. The owner told B beforehand that hermes' share falls from 9 to 7 | false | - |

##### Resolution Links

E02 resolves E01 with the same suite after the change.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0047 | accept | accepted | E02,E03,E04,E05,E06,E07 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Applied on HOME (E06) and matched from both Windows clients (E07). The first apply without `--force-recreate` left the old bind-mounted files; RUN-0110 step 8 has used `--force-recreate` since PR #1491 (`e6e9f84d5`), and the owner's rerun with it is the applied state.
- Credential delivery: the owner copied both password files to B by scp (A sshd accepted the owner's public key from 192.168.0.22 at 10:46:46, 10:47:32 and 10:47:36 KST, so the copies ran about 01:47:32–01:47:36 UTC). B confirmed both files with a current-user-only ACL; whether B deleted the temporary copies is unconfirmed.
- Catalog rows AI-023 and AI-024 for the two password files are added with the owner's public registry rows (the registry change is the owner's edit); the catalog and metadata sync suites pass (70 tests).
- Legacy user removed early, owner decision 2026-12-06 (deviation from the planned 7-day watch, owner-approved): with 0 `consumer=searxng-api` requests since 02:35 UTC and both Windows clients on separate credentials (E07), the owner removed the `searxng-api` htpasswd line (`cut -d: -f1` now prints only hermes and openclaw) and recreated Traefik at 02:39:42 UTC, healthy. Probes at 11:40 KST: searxng 302 unauthenticated (SSO), n8n 200, grafana 302. Traefik logged one startup-only `service "n8n@docker" does not exist` for router `hermes-blog-ingestion-webhook` at 02:39:54Z and none after 02:40:30Z (provider load order). The owner then removed the AI-010 and AI-011 registry rows (legacy username and password) and added AI-023 and AI-024; this Task's follow-up PR carries that registry edit, retires the two catalog rows, drops the `gen-secrets.sh` INFRA-008 derivation and the `SEARXNG_API_USERNAME` input, and points RUN-0110, GDE-0110 and POL-0110 at the per-consumer users. The legacy password file stays on disk until the owner deletes it.
- A 7-day watch compares the `UPSTREAM_RATE_LIMITED` share before and after; if it rises, roll back with `TOTAL = (10, 5, 2)`.
- 2026-12-06: the owner accepted AC-0047 in this chat ("AC-0043, 0044, 0045, 0046, 0047 승인"); the open items above move with their named owners.
- 2026-12-07: the hermes 7 / openclaw 4 / agents 4 shares are live (E08), and the four agent htpasswd users exist since 03:19 UTC (TSK-0048 E14); claude-b got 200 through the pooled share.
- 2026-12-15 (#owner-decision-2026-12-15): Superseded: the first apply without `--force-recreate` (RUN-0110 step 8 uses it since PR #1491) and the legacy `searxng-api` user (removed on 2026-12-06).
- 2026-12-15 (#owner-decision-2026-12-15): Live: the 7-day `UPSTREAM_RATE_LIMITED` comparison and its rollback values belong to [RUN-0110](../../../05.operations/03.runbooks/09.ai-and-search/0110-searxng.md); whether server B deleted its temporary password copies stays an owner check (@buenhyden).

#### Handoff

##### Promotion Receipt

The gate budget and its tests, the engine set and its owner tests, and POL-0110, GDE-0110, RUN-0110 and the service README.

##### Next Owner

@buenhyden for the htpasswd users, the recreate approval and AC-0047.

None in this package since 2026-12-15: RUN-0110 owns the SearXNG shares and their rollback.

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
