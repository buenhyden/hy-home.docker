---
title: "P12-T03 Wiki Dispatch, Engine and Runner Consumption Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-01"
layer: "specs"
artifact_id: "SPEC-0274-TSK-0012"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-12-01"
---

# P12-T03 Wiki Dispatch, Engine and Runner Consumption Task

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

Own AC-0040 and W40 in the [Spec](../spec.md) and [Plan](../plan.md): prompt `prompts/docker/P12-T03.md` of the git-ignored v6.1 LLM Wiki task package. The prompt reuses the n8n engine, runner and Opsflow assets and the Docker wiki-dispatch source, and closes only the dispatch and engine gaps the Wiki API needs; P12-T03 is the single writer of the wiki-dispatch files.

##### Inputs and Authority

On 2026-12-01 the user asked to run P12-T03, limited to its scope, through merge, without re-running completed work. Work ran in the primary checkout on branch `fix/wiki-dispatch-key-retry-p12-t03` from `main` `aa1726b59`; brief `p12-t03-dispatch-engine` bound the changed files. Package inputs read: the README and the prompt; the reproduced LOCAL-D02 row from TSK-0008 and the readiness map in TSK-0010. Predecessor outputs P07-A03 and P05-T01 are not produced (PLANNED_CREATE); P06-T02's API consumption fixture and P05's Job API draft do not exist yet, so AC-P12-T03-09 runs against the pure policy and the static checker only. No workflow was imported, registered or activated, no container was started and no secret was read: the runner and worker reads were rendered Compose fields without values. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Changes

- **One key per run (AC-P12-T03-15).** The submit and reconcile nodes each built `source-refresh:` plus `$now` in UTC, so a submit at 23:59:59 whose answer was lost was reconciled after midnight under another key. A `Plan Operation` Set node (no code) now sits after both triggers and sets `scheduled_at`, `idempotency_key`, `deadline_at` (60 minutes, the binding's deadline) and `attempt` once from the schedule trigger's timestamp, or once from the clock for a manual run. Submit sends all four in its body and the same key in its header; reconcile queries the same key. `check-wiki-dispatch.py` admits the Set node and refuses any request node whose idempotency key is not that Plan Operation value.
- **Retry-After (LOCAL-D02).** `dispatch_policy.on_submit` read only digits and cut them to 300 s, and turned an HTTP-date into a 5 s backoff. It now reads delay-seconds and an HTTP-date (RFC 9110 section 10.2.3), never shortens the server's time, retries within the run's wait budget (default 300 s, `wait_budget_seconds`) and otherwise returns `defer` with the absolute `next_attempt_at`; without a clock an HTTP-date is still kept as that absolute time. An invalid value is ignored and falls back to backoff. Storing `next_attempt_at` and the durable attempt count is the Wiki job owner's (P05-T03); the module stays stateless.
- **Documents.** The dispatch README states both rules; the binding names where the key comes from.

###### Engine, Runner and Network Reuse

| Asset | Current evidence | Disposition |
| --- | --- | --- |
| n8n main and worker 2.49.7, external runner `n8nio/runners:2.49.7` | Same release on all three (TSK-0010 E06; TSK-0009 E05) | REUSE_ACCEPTED |
| Runner hardening | Read-only root, user 1000:1000, `cap_drop: ALL`, `no-new-privileges`, `/tmp` noexec 64 MiB, only `n8n_worker_runner_net`, no Docker socket mount (E06) | REUSE_ACCEPTED (SPEC-0212 TSK-0042); the dispatch has no Code node, so it never reaches the runner |
| `N8N_RUNNERS_MODE`, `N8N_RUNNERS_ENABLED` | External mode on the worker; `N8N_RUNNERS_ENABLED` unset; internal mode only in the ingress E2E, handled by TSK-0009 | NO_CHANGE |
| Worker networks | Seven declared networks including `opsflow_notifier_db_net` and `opsflow_capture_net`; no Wiki network, because the endpoint is a placeholder | NO_CHANGE; `dev_data_net` and `mail_net` not added; a Wiki peer is added only with the confirmed endpoint |
| Opsflow notifier and roles | `opsflow_notifier` 5 s, other roles 30 s; `unknown` deliveries are never resent (SPEC-0212 TSK-0044) | NO_CHANGE; the Wiki wait budget and retry rules are separate and do not reach Opsflow |
| Hermes direct send | 45 s, 60 s, three attempts, `scheduled_instant` required (TSK-0010) | NO_CHANGE; not a Wiki default |
| Airflow | Not used; the checker refuses a DAG that schedules the job | NO_CHANGE |
| Nginx, `COMPOSE_FILE` overlays, `opsflow_dev` | Retired or owned elsewhere (TSK-0009) | Not restored or reassigned |

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T03-01 | NOT_RUN | No Wiki API or credential exists; the workflow URL stays the `.invalid` placeholder and the credential is unbound (E07) |
| AC-P12-T03-02, -04, -06 | NOT_RUN | Isolated runner refusal runs need throwaway containers (E08); the current hardening is recorded in E06 |
| AC-P12-T03-03, -05 | NOT_RUN | No Wiki job exists; runner token and version mismatch runs need containers (E08) |
| AC-P12-T03-07 | PASS | This Task changes the Docker wiki-dispatch files once; no Core API, job store or second workflow is created (E03, E05) |
| AC-P12-T03-08 | PASS | No overlay, Nginx gateway or `opsflow_dev` change |
| AC-P12-T03-09 | PASS | Validated without waiting for P06; the workflow stays inactive and unregistered (E05) |
| AC-P12-T03-10, -11, -12, -13, -14 | PASS | Opsflow networks, role timeouts, installed notifier, `unknown` handling and the Hermes `scheduled_instant` refusal are untouched |
| AC-P12-T03-15 | PASS (static) | The key is planned once and shared (E03); the isolated n8n import accepts the planned workflow (E10); running it against an API stub is NOT_RUN (E08) |

###### External Sources

| ID | Source | Checked | Applied |
| --- | --- | --- | --- |
| RS-HTTP | Package reference 65, RFC 9110 | Not re-read | Retry-After is a non-negative delay or an HTTP-date; both are parsed |
| RS31-07 | Package reference 65, n8n rate limits | Not re-read | The HTTP node does not honour Retry-After; the workflow keeps `retryOnFail: false` and never resends on its own |
| RS-N8N-RUNNER, RS-N8N-HARDEN | Package reference 65 | Not re-read; checked against the rendered 2.49.7 services | External runner and hardening reused |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0012 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0012 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0012 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The next daily run builds the next day's key, so an unknown outcome is not reconciled by a later run; durable attempt state and `next_attempt_at` belong to the P05-T03 job contract and are not stored in n8n.
- Source revisions are not known to n8n at dispatch; the Wiki job resolves and records them at acceptance (P05-T03, P06-T02).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0040 | W40 | automated | `main` `aa1726b59` | Package probe copy | LOCAL-D02 rows of the pure-function probe | 0 | PASS | Reproduced before the fix: `9999` became a 300 s retry, an HTTP-date a 5 s retry | true | - |
| E02 | AC-0040 | W40 | automated | Branch with the new tests, before the change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_dispatch` | 1 | FAIL | RED: 2 failures and 3 errors (Retry-After, HTTP-date, key planning) | true | - |
| E03 | AC-0040 | W40 | automated | Branch after the change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_dispatch` | 0 | PASS | 16 tests OK, 1 opt-in skipped (NOT_RUN) | true | E02 |
| E04 | AC-0040 | W40 | automated | Branch after the change | Package probe copy | LOCAL-D02 rows of the pure-function probe | 0 | PASS | `9999` defers 9,999 s; the HTTP-date defers to its absolute time | true | - |
| E05 | AC-0040 | W40 | automated | Branch | Python 3 (.venv) unittest; checkers; `ledger_rebind` dry run | The Wiki suites and the three P03 runner suites; `check-wiki-dispatch.py` | 0 | PASS | 132 tests OK, 7 opt-in skipped (NOT_RUN); dispatch nodes=8, active=False, violations=0; no hash-only ledger drift | true | - |
| E06 | AC-0040 | W40 | automated | Rendered Compose | docker compose config, field names only | `docker compose --profile workflow-n8n config --format json n8n-task-runner-worker n8n-worker` | 0 | PASS | Runner hardening and worker networks as in the reuse table | true | - |
| E07 | AC-0040 | W40 | observation | Wiki Job API and credential | - | Manual call with the minimum credential | - | NOT_RUN | No API or credential exists | false | - |
| E08 | AC-0040 | W40 | automated | Branch | Python 3 unittest, `HYHOME_INTEGRATION=1` | Isolated n8n import and runner refusal runs; the inactive workflow against an API stub | - | NOT_RUN | Needs throwaway containers; not run without approval. The integration image pin equals the installed `hyhome/n8n:2.49.7-local` | false | - |
| E09 | AC-0040 | W40 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation | true | - |
| E10 | AC-0040 | W40 | automated | Branch `docs/spec-0274-owner-acceptance` from `main` `fa9c0e23d`, 2026-12-01 | Python 3 (.venv) unittest, `HYHOME_INTEGRATION=1`, owner-approved throwaway container from the installed n8n 2.49.7 image, no network | Isolated n8n import of the inactive workflow (`IsolatedN8nImportTests`) | 0 | PASS | The workflow with the Plan Operation Set node imports and exports inactive and unbound, with `retryOnFail` false and the placeholder URL; no container left | false | - |

##### Resolution Links

E03 resolves E02.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0040 in chat on 2026-12-01.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0040 | accept | accepted | E01,E03,E04,E05,E06,E09,E10 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner accepted AC-0040 on 2026-12-01. The isolated n8n import passed after the owner's approval (E10); the runner refusal and API-stub runs in E08 have no test yet and stay NOT_RUN; the API call (E07) waits for the Wiki API and its credential; registration and activation wait for a confirmed endpoint.

#### Handoff

##### Promotion Receipt

The wiki-dispatch policy, workflow, binding and README and the dispatch checker hold the changes.

##### Next Owner

- P05-T03: durable attempt count, `next_attempt_at` storage and source revisions at acceptance.
- P06-T02: API consumption and compatibility fixture against this inactive workflow.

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
