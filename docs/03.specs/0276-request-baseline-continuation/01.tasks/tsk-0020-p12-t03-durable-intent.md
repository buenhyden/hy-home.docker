---
title: "P12-T03 Durable Dispatch Intent Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-03"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0020"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# P12-T03 Durable Dispatch Intent Task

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

Own AC-0021 and W20 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/hy-home.docker/P12-T03.md` of the LLM Wiki prompt package 6.5.0 through merge. Work runs on branch `feat/p12-t03-durable-intent` from `main` `044dc17b8` under brief p12-t03-v65. The earlier P12-T03 record is SPEC-0274 TSK-0012 (completed, AC-0040 accepted). Two user decisions in this chat govern it: the sender intent lives in an n8n Data Table (asked because the package names P05-T03 as the store owner and P05-T03 has not run), and the isolated n8n runs were approved. No live Wiki API was called, nothing was registered or activated, and no secret was read. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Gap (AC-P12-T03-15, R64-P12-T03-01, -02): the Plan Operation key was shared by submit and reconcile within one run, but nothing was stored before the send, so the next day's run built a new key and `Left For Next Run` was a no-op.
- The workflow now reads the oldest open intent from Data Table `wiki_dispatch_intent`, plans from it (or builds a new key only when none is open), fixes the request body once (`Build Request`, no attempt field, so the SHA-256 stays the same), skips the run until `next_attempt_at`, dead-letters after three attempts, and upserts the intent before any HTTP call. The upsert has no error continuation, so a failed write stops the run with zero sends.
- Outcomes are wired with IF nodes: 200, 201, 202 or 409 with `job_id` marks the intent accepted; 429 or 503 stores the Retry-After time (delay-seconds or HTTP-date, never shortened; backoff when absent) as `next_attempt_at`; 412 marks it superseded; other 4xx dead-letters; 5xx, a body without `job_id` and network errors (the HTTP error output) mark it unknown and reconcile by key. An unknown intent is reconciled again on the next run. An intent left `sending` (stored, then the run died before the answer was recorded) is reconciled first in the same way, because the request may have left; this was found while reviewing the restore contract for P12-T04 and fixed before merge. Only a 404 whose body says `idempotency_key_not_found` for the same key marks the intent due for a resend of the stored key and body on the next run; a bare, proxy or permission-masked 404 stays unknown. `dispatch_policy.on_reconcile` follows the same rule.
- `check-wiki-dispatch.py` refuses a trigger path to a submit that skips the intent upsert, an upsert with an error continuation, a trigger not followed by the intent lookup, an HTTP node without the error output, a reconcile that reaches a submit in the same run, an attempt in the body and an undeclared Data Table. `binding.json` declares the store, its columns and states, and the decision.
- Isolated runs found that `n8n execute` in 2.49.7 initializes only the policy and execution-ledger modules, so a Data Table node fails there with "module is disabled"; `n8n start` and `n8n worker` load every default module, including `data-table`. The stub harness therefore runs `n8n start` with a published webhook copy, restarting n8n between runs. One run also showed that n8n sends a JSON body compactly; bodies built with `JSON.stringify` are resent byte for byte. One repeat of the new `sending` case recorded no request at all (1 of 6 runs); the stub was started in the background without a readiness wait, so the harness now waits for its port with a TCP connect (not a request) before n8n starts, after which 6 of 6 repeats passed. The readiness wait did not remove it: the next full run failed the same case again (7 of 8), while 4 of 4 runs of the case alone passed. Those failing runs did not record the webhook status, so the cause is not proven; the likely one is a webhook call that reached n8n before the execution could start, which the flow cannot cause. Every stub test now also asserts webhook status 200 and returns the server log, so such a race fails as a harness fault, and the two final full runs with this logging passed 8 of 8 each.
- Runner applicability (AC-P12-T03-02, -04, -05, -06, R64-P12-T03-03): the product workflow has no Code node, so no node reaches the task runner; HTTP, IF, Set and Data Table nodes run in the main and worker processes. Runner refusal and wrong-token cases remain covered by the separate isolated fixture that passed in SPEC-0276 TSK-0013; no Code node or second runner was added.
- Reused without change: engine and runner hardening, the dedicated networks, Opsflow, Hermes and their time limits and unknown-delivery contracts (AC-P12-T03-10 to -14); `opsflow_dev` is not reassigned and no Nginx gateway or Compose overlay is restored (AC-P12-T03-08).

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T03-15, R64-P12-T03-01, -02 | PASS | E02, E03 |
| AC-P12-T03-07, -09 | PASS | P12-T03 changed the Docker dispatch files once; no P06 completion was required |
| AC-P12-T03-02, -04, -05, -06 | NOT_APPLICABLE to the dispatch path | No Code node; the runner fixture result is reused from SPEC-0276 TSK-0013 |
| AC-P12-T03-01, -03 | NOT_RUN | No Wiki API or credential exists |
| AC-P12-T03-08, -10 to -14 | PASS | Reused contracts unchanged; checker and suites pass |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0020 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0020 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0020 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The Wiki API's authoritative not-found body is a planned contract handed to P05-T03 and P06-T02, with `sender_intent_store` set to this Data Table.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0021 | W20 | automated | New tests before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_dispatch` | 1 | FAIL | Witnessed RED: 2 failures and 4 errors (no intent store, bare 404 resent) | true | - |
| E02 | AC-0021 | W20 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_dispatch` | 0 | PASS | 28 tests OK, 9 opt-in skipped | true | E01 |
| E06 | AC-0021 | W20 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-wiki-dispatch.py` | 0 | PASS | nodes=25, active=False, violations=0 | true | - |
| E07 | AC-0021 | W20 | automated | `sending` case before the fix | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_dispatch` | 1 | FAIL | Witnessed RED: the plan treated `sending` as a fresh submit | true | - |
| E08 | AC-0021 | W20 | automated | Candidate after the fix | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_dispatch` | 0 | PASS | 29 tests OK, 10 opt-in skipped | true | E07 |
| E03 | AC-0021 | W20 | automated | Candidate, 2026-12-02 | Python 3.12 unittest, `HYHOME_INTEGRATION=1`, owner-approved throwaway containers from the installed n8n 2.49.7 image, no network, loopback stub | `IsolatedN8nImportTests` and `IsolatedApiStubTests` | 0 | PASS | 8 tests OK in the final full run with webhook status checks (two consecutive full runs 8 of 8): import inactive and unbound; an intent left `sending` is looked up before any POST; one POST after the intent; no table means zero sends; unknown reconciles twice without a POST; a planted old-day intent resends its key and body only after the authoritative 404; a masked 404 never resends; Retry-After 9999 sends nothing on the next run | true | - |
| E04 | AC-0021 | W20 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation; links and lifecycle also checked | true | - |
| E05 | AC-0021 | W20 | observation | Wiki Job API and credential | - | Manual call with the minimum credential | - | NOT_RUN | No API or credential exists | false | - |

##### Resolution Links

E02 resolves E01 and E08 resolves E07 with the same check.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0021 | accept | accepted | E02,E03,E04,E06,E08 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-03, within the evidence above; the items this record leaves NOT_RUN, blocked or with another owner stay open with those owners. Owner acceptance. The live API call, registration, Data Table creation and activation wait for the Wiki API and its credential.

#### Handoff

##### Promotion Receipt

The dispatch README holds the intent store, the 404 rule and the registration step.

##### Next Owner

@buenhyden. P05-T03 and P06-T02 consume the store and the not-found contract. The next package input is P12-T04.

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
