---
title: "WIKI-03 Wiki Job Dispatch Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-30"
layer: "specs"
artifact_id: "SPEC-0274-TSK-0003"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-11-30"
---

# WIKI-03 Wiki Job Dispatch Task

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

Own AC-0012 to AC-0016 and W12 to W16 in the [Spec](../spec.md) and [Plan](../plan.md): prompt WIKI-03 of the v10 task package, work units WIKI-03-T01 to WIKI-03-T05.

##### Inputs and Authority

On 2026-11-30 the user asked to run `prompts/active/WIKI-03_workflow_jobs_handoff.md`, limited to its scope, through merge, and to close what is missing or differs from the requirements. Work ran in the primary checkout on branch `feat/wiki-03-dispatch` from `main` `f3ad375b0`; brief `wiki-03-dispatch` bound the changed files. The Wiki app, its job API, schema and worker do not exist, so the work stops at definitions, a pure policy and isolated tests; no workflow was registered or activated on the live n8n. No secret was read. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Result |
| --- | --- |
| Engines (T01) | Reused as installed: n8n main and worker 2.49.7 in queue mode (Bull prefix `n8n` on mng-valkey), external JavaScript and Python runners 2.49.7, Airflow 3.4.0 with the Opsflow `manifest-pipeline` DAG, the Opsflow outbox and notifier on dev-pg. n8n owns trigger, schedule and dispatch for the Wiki; the Wiki app owns the job store, worker and job attempts; Airflow is not used, and the validator refuses an Airflow DAG that schedules the same job |
| Definition (T02) | `infra/07-workflow/n8n/workloads/wiki-dispatch/`: `binding.json` maps job `source-refresh` version 1 to registration ID `null`, state `not-registered`, inactive, with a rollback; `workflow.json` is inactive, stores no execution data and points at the non-resolving `wiki-api.invalid` placeholder |
| Policy (T03) | `dispatch_policy.py`: 202, 201 or 200 with a job ID is acceptance; 409 adopts; an unknown outcome reconciles by idempotency key and resubmits only after a 404; 429 and 503 honour `Retry-After` up to 300 s; 412 supersedes; other 4xx and exhausted attempts go to dead letter; success needs a verified generation receipt; a missed deadline requests cancel. The public flow does not loop: a limited or unknown run ends after reconcile and the next schedule resubmits with the same date key |
| Boundaries (T04) | The flow has no Code node, so no runner executes for it. Runners sit only on the internal `n8n_worker_runner_net`, with `N8N_BLOCK_ENV_ACCESS_IN_NODE`, no builtin or external modules and code generation from strings disabled. The validator refuses code, command and file nodes, a bound credential, `retryOnFail` and a submit without `Idempotency-Key`. Preview, immutable handoff and blog-data apply stay with the Wiki app and blog-data (WIKI-01-H04) |
| Contract | `wiki-jobs` now names `n8n/internal` and the dispatch path; the WIKI-01 entry had named Airflow, which conflicted with the single-engine decision |
| CI | The test module joins the compose-baseline gate with its isolated class declared as an optional runtime skip; the pinned membership and the optional count (33 to 34) move with it. The first hosted CodeQL run on `a3efc1bc7` flagged `py/incomplete-url-substring-sanitization` on a URL prefix comparison in the test; the validator and the test now compare scheme, host, port and path, and refuse userinfo, with a test for `wiki-api.invalid:8080@evil.example` |

###### External Sources

| ID | Source | Checked | Installed | Applied |
| --- | --- | --- | --- | --- |
| W-05 | [n8n queue mode](https://docs.n8n.io/deploy/host-n8n/configure-n8n/scaling/enable-queue-mode.md) | 2026-11-30 | n8n 2.49.7, `EXECUTIONS_MODE=queue` | Main receives the trigger and the worker executes; acceptance, execution, job completion and notice are separate states |
| W-06 | [n8n task runners](https://docs.n8n.io/deploy/host-n8n/configure-n8n/set-up-task-runners.md) | 2026-11-30 | External runners 2.49.7, `N8N_RUNNERS_MODE=external` | Reused as hardened; the Wiki flow needs no runner |
| W-07 | [RFC 9110 HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html) | 2026-11-30 | Not applicable | 202 is acceptance, not completion; idempotency keys and reconcile replace blind retries; no ETag is forced |
| W-08 | [OpenBao AppRole](https://openbao.org/docs/auth/approle/) | 2026-11-30 | OpenBao on server A | The dispatch credential is an n8n header credential bound in the private import copy; its issue and rotation belong to WIKI-04 |
| N-02 | [Docker Compose networking](https://docs.docker.com/compose/how-tos/networking) | 2026-11-30 | Docker Compose 5.6.1 | The Wiki API will be reached by its Compose service name from the n8n worker; no host client gets a container address |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0003 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0003 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0003 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- BLOCKED_DEPENDENCY: the Wiki job API endpoint, its schema and the `wiki-dispatch-api` credential (wiki-app, WIKI-04); registration and activation wait for them.
- NOT_RUN until the Wiki app exists: registration, execution, index visibility, Vault apply, notice and restore of a real job (WIKI-07).
- The endpoint paths `/v1/jobs` and `?idempotency_key=` are this workspace's proposal to the Wiki app; the app may change them, and the binding follows.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0012 | W12 | observation | Server A, 2026-11-30 | docker, grep | Running n8n and Airflow images; n8n Compose queue and runner settings; runner networks; Airflow DAG list | 0 | PASS | As in Work Performed; the runner network is internal | true | - |
| E02 | AC-0013 | W13 | automated | Branch | Python 3 | `python3 scripts/validation/check-wiki-dispatch.py` | 0 | PASS | jobs=1 nodes=7 active=False violations=0 | true | - |
| E03 | AC-0013 | W13 | automated | Branch | Python 3 (.venv) | `.venv/bin/python -m unittest tests.validation.test_wiki_dispatch` | 0 | PASS | Wrong endpoint, a userinfo host override, non-`.invalid` placeholder, undeclared secret, bound credential, schema conflict, disallowed source, mismatched body sources, code and command nodes, `retryOnFail`, missing key, active flow, early activation, Airflow double schedule and saved execution data are refused | true | - |
| E04 | AC-0014 | W14 | automated | Branch | Python 3 (.venv) | `.venv/bin/python -m unittest tests.validation.test_wiki_dispatch` | 0 | PASS | Acceptance, duplicate adoption, reconcile before resend, bounded 429, source change, rejection, receipt-less success, deadline and notice separation as specified. With the validator emptied and the submit policy turned into a blind retry, 10 of 13 tests fail (RED) | true | - |
| E05 | AC-0015 | W15 | automated | Branch | Python 3 (.venv) | `.venv/bin/python -m unittest tests.validation.test_wiki_dispatch` | 0 | PASS | Node, credential and resend refusals as in E03; no Code node in the definition | true | - |
| E06 | AC-0016 | W16 | automated | Throwaway container from n8n image `63bd16e37854`, network none, tmpfs, dummy encryption key | Python 3 (.venv), docker | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_wiki_dispatch.IsolatedN8nImportTests` | 0 | PASS | Import and export succeed; exported flow inactive, same node types, no credentials, submit without retry and on the placeholder; no container left | true | - |
| E07 | AC-0016 | W16 | automated | Branch | Python 3 (.venv) | `check-script-manifest.py`; `.venv/bin/python -m unittest tests.lib.gate.test_github_workflow_contract tests.lib.gate.test_p03_workflow_contract tests.lib.test_surface_ownership` | 0 | PASS | Manifest valid; pinned gate membership and optional count hold | true | - |
| E08 | AC-0016 | W16 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode language`, `--mode alignment`, `--mode commands`; `check-document-corpus-lifecycle.py`; `check-wiki-consumer.py` | 0 | PASS | No violation | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, approved SPEC-0274 and its Plan and accepted the criteria below in chat on 2026-11-30 as producer acceptance after the WIKI-07 rerun on `main` `bae840a57`; integration stays with TSK-0007.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0012 | accept | accepted | E01 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0013 | accept | accepted | E02,E03 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0014 | accept | accepted | E04 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0015 | accept | accepted | E05 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0016 | accept | accepted | E06,E07,E08 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The criteria are accepted. The items below stay open as owner or integration steps; TSK-0007 tracks them:

The owner approves and accepts AC-0012 to AC-0016. Registration and activation wait for the Wiki job API and the credential; the product run stays NOT_RUN until then.

#### Handoff

##### Promotion Receipt

`infra/07-workflow/n8n/workloads/wiki-dispatch/`, `check-wiki-dispatch.py` and `test_wiki_dispatch.py` hold the result.

##### Next Owner

The Wiki app for the job API, job store, worker and receipts that follow `dispatch_policy.py`; WIKI-04 for the `wiki-dispatch-api` credential; @buenhyden for registration and activation once both exist.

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
