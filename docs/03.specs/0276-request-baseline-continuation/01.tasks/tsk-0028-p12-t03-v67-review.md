---
title: "P12-T03 v6.7 Dispatch Engine Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0028"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-03"
---

# P12-T03 v6.7 Dispatch Engine Task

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

Own AC-0029 and W28 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to run `prompts/hy-home.docker/P12-T03.md` of the LLM Wiki prompt package 6.7.0 through merge. It runs on `main` `179f35470` on branch `docs/p12-t03-v67-review` under brief p12-t03-v67. The earlier records are SPEC-0274 TSK-0012 and this package's TSK-0020 (both completed); this Task re-judges them without editing them. Direct user authorization is the authority; this record is not. The installed brainstorming skill (superpowers 7.0.2) was read. Only one approach fits: P12-T03 stays the single writer of the dispatch files. The accepted behaviour is re-run on the installed images, and a file changes only for a reproduced gap or a v6.7 requirement that is not already enforced. The owner asked that work not stop for approval, so this design is recorded here.

#### Execution Log

##### Work Performed

###### Engine and Runner Capability

The rows carry the package's `P12-T03-n8n-runner-capability` fields.

| Field group | Current value (2026-12-03) | Disposition |
| --- | --- | --- |
| Engine and version (`engine_owner`, `engine_version`) | `hyhome/n8n:2.49.7-local` main and worker; `n8nio/runners:2.49.7` sidecar on the worker only. Manual runs go to workers (`OFFLOAD_MANUAL_EXECUTIONS_TO_WORKERS=true`), so the main runs no runner (E05) | REUSE_ACCEPTED |
| Metadata, queue and concurrency (`metadata_namespace`, `queue_backend`, `worker_concurrency`, `task_timeout`) | n8n database `n8n` (never a Wiki store); queue mode on the shared Valkey with prefix `n8n`; runner task timeout 300 s, runner concurrency 1 (E05) | REUSE_ACCEPTED |
| Runner mode and hardening (`runner_mode`, `denied_host_resources`) | `N8N_RUNNERS_MODE=external` at 2.49.7. The external runner is hardened as before. The worker readiness answers 200 (TSK-0026 E03) | REUSE_ACCEPTED |
| Dispatch files and writer (`dispatch_canonical_paths`, `dispatch_writer_task`) | `infra/07-workflow/n8n/workloads/wiki-dispatch/workflow.json`, `binding.json`, `dispatch_policy.py` and `check-wiki-dispatch.py`; P12-T03 is the only writer. No dispatch file changed after TSK-0020 (E05) | REUSE_ACCEPTED; no second workflow, scheduler or store |
| Durable intent and outcomes (`cancellation_contract`, `existing_dispatch_reuse_evidence`) | The intent (key, body digest, snapshot, deadline, attempt, `next_attempt_at`) is stored before any send. A failed store sends nothing. `sending` and unknown reconcile first. Only an authoritative 404 for the key allows a resend of the same body. Retry-After is stored and never shortened | REUSE_ACCEPTED; re-run on the installed image (E02) |
| Node types and runner path (`dispatch_runner_execution_path`, `runner_refusal_case_applicability`) | 25 nodes: 9 IF, 8 Data Table, 2 Set, 2 NoOp, 2 HTTP Request, 1 Schedule and 1 Manual trigger. There is no Code node, so the product workflow never reaches the task runner; its nodes run in the main and worker processes. Code, Kafka and Kafka trigger nodes are refused by the allowlist (E04) | Runner refusal is NOT_APPLICABLE to the dispatch path. The separate isolated runner fixture passes (E03) |
| Kafka (item 17) | NOT_SELECTED. No n8n Kafka node is installed or activated; the allowlist refuses one (E04). The durable intent and the single writer would stay if Kafka were ever selected | REUSE (existing enforcement); nothing added |
| Wiki API capability (`wiki_api_capability`, `credential_ref`, `allowed_destinations`) | The Wiki job API at the placeholder endpoint; no credential issued; the workflow is inactive and unbound (E01) | Creating, registering and activating the Data Table, the live API and the credential are IMPLEMENT_GAP for the Wiki owner and P12-T04 |
| Existing workloads (`existing_workloads`) | Opsflow roles (`opsflow_notifier` 5 s, others 30 s), Notifier networks, Hermes direct send with its `scheduled_instant` refusal and unknown-delivery no-send. The worker gained only the metrics network (TSK-0025 E04) | REUSE_ACCEPTED, kept apart from the Wiki budget |

###### Harness Diagnosis

- **A killed run left a network behind.** The first combined isolated run (all three suites) was cut off by this run's own 1,700 s `timeout`: the API stub suite alone takes about 22 minutes (E02). The kill skipped cleanup and left `hyhome-test-wiki-runner` (label `hyhome.test=wiki-dispatch`, no containers), so the next runner run failed at `docker network create`. That network was removed by name after it was inspected. The failure came from this run's tooling, not from a product or harness defect.
- **One runner refusal case failed once.** `test_the_runner_refuses_host_secret_module_peer_and_egress` failed once in a class run (E03), and its message was empty. Its assertion printed only stderr, while n8n writes an execution error on stdout. It did not recur in two class runs, four single runs and one probe run. The cause of that one failure is not captured. The assertion now prints the stdout tail as well, so a recurrence shows its error. The test logic did not change.

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T03-15, R64-P12-T03-01, -02 | PASS | The API stub suite passed 7 of 7 on the installed image (E02) |
| AC-P12-T03-07, -09 | PASS | The dispatch files stay with P12-T03 and only the test diagnostics changed. No new workflow was made, and P06 completion was not required |
| AC-P12-T03-02, -04, -05, -06, R65-P12-T03-01, R64-P12-T03-03 | NOT_APPLICABLE to the dispatch path; isolated fixture PASS | The product workflow has no Code node. The runner fixture refuses host, secret, module, peer and egress access and a wrong token (E03), with one earlier intermittent failure recorded there. An HTTP stub pass is not counted as runner refusal |
| AC-P12-T03-01, -03 | NOT_RUN | No Wiki API or credential exists |
| AC-P12-T03-08, -10 to -14 | PASS | Contracts reused unchanged; no overlay, Nginx or `opsflow_dev` reassignment; the Notifier is not reinstalled; the Hermes and Opsflow unknown-delivery rules stay on their own paths |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0028 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0028 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0028 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- No owner question: Kafka is not selected, and every open item already has an owner.
- The next package input is P12-T04; it does not run automatically.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0029 | W28 | automated | `main` 179f35470, installed `hyhome/n8n:2.49.7-local` | Python 3.12 (.venv); Docker | `HYHOME_INTEGRATION=1 python -m unittest -v tests.validation.test_wiki_dispatch.IsolatedN8nImportTests` | 0 | PASS | 1 test OK in 44 s: imported inactive and unbound | true | - |
| E02 | AC-0029 | W28 | automated | `main` 179f35470, installed images | Python 3.12 (.venv); Docker | `HYHOME_INTEGRATION=1 python -m unittest -v tests.validation.test_wiki_dispatch.IsolatedApiStubTests` | 0 | PASS | 7 tests OK in 1,317 s: failed store sends nothing; one POST after the store; `sending` reconciles first; unknown never resends in the run; a masked 404 stays unknown; an authoritative 404 resends the original; Retry-After is kept | true | - |
| E03 | AC-0029 | W28 | automated | `main` 179f35470, then the candidate | Python 3.12 (.venv); Docker | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_wiki_dispatch.IsolatedRunnerTests` | 1 | FAIL | Class runs: 1 failed (299 s; refusal case, empty message), then 3 passed, the last on the candidate. Single runs of the refusal case: 4 passed | true | - |
| E04 | AC-0029 | W28 | observation | `main` 179f35470 | Python 3.12 (.venv) | `check-wiki-dispatch.py` on the repository and on copies with an added `n8n-nodes-base.kafka`, `kafkaTrigger` or `code` node | 0 | PASS | Repository 0 violations; each added node "is not allowed" | true | - |
| E05 | AC-0029 | W28 | observation | `main` 179f35470 and this host | git; Docker | `git log --no-merges` on the dispatch paths; `docker ps`; the n8n Compose queue, runner and offload settings | 0 | PASS | No dispatch file change after TSK-0020; 2.49.7 images running; values as in the table | true | - |
| E06 | AC-0029 | W28 | automated | Candidate | Python 3.12 (.venv); ruff from the pre-commit cache | `python -m unittest tests.validation.test_wiki_dispatch`; `ruff format --check`; `ruff check` | 0 | PASS | 29 tests OK, 10 opt-in skipped; formatted; lint clean | true | - |
| E07 | AC-0029 | W28 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 30 selected, 0 violations; corpus lifecycle, both link modes and surface ownership also pass | true | - |
| E08 | AC-0029 | W28 | automated | Worktree `docs/records-batch3` at `main` `eaf0076bd`, 2026-12-15 12:16 to 12:31Z, host load average 13 to 21; re-run of E03 | Python 3.12.3 (.venv); Docker 29.10.1 | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_wiki_dispatch.IsolatedRunnerTests` | 1 | FAIL | Two class runs, each 2 errors: the wrong-token probe hit the 240 s `docker run` timeout, then the next test could not create or join `hyhome-test-wiki-runner` because the timed-out `n8n-e08` container outlived its client; the leftover test container and network were removed by label after each run | true | - |
| E09 | AC-0029 | W28 | automated | Same worktree, 2026-12-15 12:37 to 12:43Z, host load average about 9; re-run of E03 and E08 | Python 3.12.3 (.venv); Docker 29.10.1 | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_wiki_dispatch.IsolatedRunnerTests` | 0 | PASS | 2 tests OK in 344.9 s; no test container or network left | true | E03,E08 |

##### Resolution Links

E09 resolves E03 and E08 with the same command on 2026-12-15. The class still timed out twice under heavy host load (E08) before passing, so the runner fixture stays load-sensitive; E09 shows a pass, not that the timeout cannot recur.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0029 | accept | accepted | E01,E02,E03,E04,E05,E06,E07,E09 | #remaining-conditions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

AC-0029 waits for the owner's acceptance. E03 holds one intermittent runner-fixture failure whose cause was not captured; the diagnostics now print it if it recurs. The live Data Table, Wiki API and credential stay with their owners.

2026-12-15: E09 resolves E03 and E08 (same command). Residual: the fixture's 240 s probe timeout fails under heavy host load and then leaks its `n8n-e08` container and network; that is a test-harness follow-up, not part of AC-0029.

2026-12-15: the owner, @buenhyden, accepted AC-0029 in chat on 2026-12-15 (accepted in chat on 2026-12-15); the open items above stay with their named owners. Every Work Unit assigned to this Task has PASS evidence and each criterion it decides is accepted, so the Task is completed.

#### Handoff

##### Promotion Receipt

None: no durable rule changed.

##### Next Owner

@buenhyden. The next package input is P12-T04; it does not run automatically.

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
