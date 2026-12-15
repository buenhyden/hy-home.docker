---
title: "P12-L01 v6.7 Retirement Re-review Task"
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
artifact_id: "SPEC-0276-TSK-0025"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-03"
---

# P12-L01 v6.7 Retirement Re-review Task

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

Own AC-0026 and W25 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to run `prompts/hy-home.docker/P12-L01.md` of the LLM Wiki prompt package 6.7.0 through merge. It runs on `main` `f219ccb6c` on branch `docs/p12-l01-v67-review` under brief p12-l01-v67. The earlier records are SPEC-0274 TSK-0009 and this package's TSK-0017 (both completed); this Task re-judges them without editing them. Direct user authorization is the authority; this record is not. The installed brainstorming skill (superpowers 7.0.2) was read. Only one approach fits: keep TSK-0017's dispositions where the evidence still holds, and change only what a current consumer, version or reproduced failure requires. The owner asked that work not stop for approval, so this design is recorded here.

#### Execution Log

##### Work Performed

###### Retirement Re-review

Fields of the package's `P12-L01-retirement-disposition` map to the columns below and to the evidence rows. `exact_write_set` is one argument list in `tests/validation/test_wiki_dispatch.py`, plus this Task, the Spec and the Plan. Rollback is reverting the delivery commit. No path was deleted or restored, so no restore source was needed.

| Asset | Class and basis | Current consumers (2026-12-03) | Retention, replacement and window | Disposition | Owner and rollback |
| --- | --- | --- | --- | --- | --- |
| `N8N_RUNNERS_ENABLED` | Deprecated from n8n 2.0. The installed 2.49.7, the exact image of the harness (`hyhome/n8n:2.49.7-local`), lists it in `deprecation.service.js` as safe to remove (E02) | TSK-0017 recorded it as "not set anywhere". That was wrong: the isolated runner harness `test_wiki_dispatch.py` set it from `107a85890` (2026-12-02), which was already inside TSK-0017's baseline (E01). Compose does not set it | Nothing replaces it: the runners are always on at 2.x | UPDATE: removed from its only consumer; correction recorded here | This Task; rollback is reverting the commit |
| Isolated runner harness timing | Not a retirement item; found while verifying the row above | `IsolatedRunnerTests` failed in 2 of 4 runs on unchanged code (E03). The broker listens only after the import. The JS launcher's readiness retry backs off to 26 s, so the 20 s task request timeout could expire before it connected (runner log, E03) | Task request timeout 60 s, still under the probe's 90 s execute bound | UPDATE | This Task; rollback is reverting the commit |
| `WEBHOOK_URL` on the n8n main | Deprecated at 2.49.7; replaced 2026-12-01 | Compose sets `N8N_WEBHOOK_URL` only (E01) | Replaced | REUSE_ACCEPTED | P12-T03 |
| `N8N_RUNNERS_MODE=internal` | Deprecated from 3.0; not at the installed 2.49.7 | Only `e2e-ingress.sh`; Compose and the Wiki harness use `external` (E01) | Kept until a 3.x upgrade | NO_CHANGE | P12-T03 at the 3.x upgrade |
| Runner data volumes `n8n-task-runner-data`, `n8n-task-runner-worker-data` | Retired 2026-12-01 (SPEC-0274 TSK-0009 E16, E17) | No host volume; named only in the dated n8n README note, a negative test and the history records (E01, E04) | Removed | REUSE_ACCEPTED; not repeated | - |
| Nginx gateway, `COMPOSE_FILE` overlays | Retired | No Nginx under `infra/`; `.env.example` sets the root file only (E01) | - | NO_CHANGE; not restored | - |
| `opsflow_notifier_db_net`, `opsflow_capture_net` | Current | The live `n8n-worker` is on both. Since TSK-0017 it also joined `n8n_worker_metrics_net`, shared with Prometheus only (`d45e01c89`). It is on neither `dev_data_net` nor `mail_net` (E04) | Kept; no Wiki network added | RETAIN | - |
| `opsflow_dev` and the shared agent memory | Current | Opsflow roles; the memory ledger | Not reassigned to the Wiki | NO_CHANGE | - |
| `blog-data-handoff` contract | Retired 2026-12-01 | Only retirement notes and a negative test that refuses the kind (E01) | The three kept schemas stay consumer-manifest, source-artifact and job-outbox-handoff | REUSE_ACCEPTED; not recreated | - |
| Older local n8n images (2.43.6, 2.46.6, 2.48.7, the p05 fixtures, the SEC01 build) and sandbox 1.8.1 images | Superseded on the host by 2.49.7 and sandbox 1.16.0 (E04) | Named by the security-updates ledgers and lookups, and by opt-in tests (E05). TSK-0017 did not list the sandbox 1.8.1 images | Kept while those records and tests name them | RETAIN | Host image pruning is a separate owner-approved operation |
| Local `n8n-sandbox-service-runner-firecracker` image (built 2026-10-13, untagged) | Unused locally | The lookups name the image only inside the publisher's release notes, never by this digest (E05). A string search alone does not prove there is no host consumer | - | UNKNOWN; not removed | Owner, with a host-level consumer check before any prune |

The R2 locked copies, the Qdrant generations, the memory stores and live service data are not prompt material and stay with their owners.

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-L01-01, -08 | PASS | Each row names its consumers, retention, replacement or rollback, and evidence |
| AC-P12-L01-02, -09, R64-P12-L01-01 | PASS | No retired item is restored and no namespace is reassigned. No failing test is deleted: the flaky harness is fixed at its cause |
| AC-P12-L01-03, -04 | PASS | The firecracker image stays UNKNOWN. The TSK-0017 claim of zero consumers for `N8N_RUNNERS_ENABLED` is corrected from a repository-wide search |
| AC-P12-L01-05 | NOT_APPLICABLE | Nothing was deleted from the repository that would need a restore source |
| AC-P12-L01-06 | PASS | The removed setting has version evidence (safe to remove at 2.49.7) and no other consumer. The isolated runner tests pass afterwards (E06) |
| AC-P12-L01-07, R64-P12-L01-02 | PASS | Removal rests on the installed version's own deprecation table, not on the string alone; the internal runner mode stays at 2.49.7 |
| AC-P12-L01-10 | PASS | The worker keeps its two dedicated networks and gains no `dev_data_net` or `mail_net` |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0025 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0025 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0025 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The harness file belongs to the P12-T03 dispatch tests, whose Task (TSK-0020) is completed. The owner asked that divergences found in this run be fixed, so this Task carries the narrow change.
- The next package input is P12-T01; it does not run automatically.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0026 | W25 | observation | `main` f219ccb6c | git | `git grep` for `WEBHOOK_URL`, `N8N_RUNNERS_MODE`, `N8N_RUNNERS_ENABLED`, the volume names, `COMPOSE_FILE`, `blog-data-handoff`; `git blame`; `git merge-base --is-ancestor 107a85890 7eec07d1e` | 0 | PASS | As in the table; the harness line predates TSK-0017's baseline | true | - |
| E02 | AC-0026 | W25 | observation | `hyhome/n8n:2.49.7-local` (`sha256:63bd16e3…`) | Docker, no network | `grep N8N_RUNNERS_ENABLED dist/deprecation/deprecation.service.js` in the image | 0 | PASS | `{ envVar: 'N8N_RUNNERS_ENABLED', message: SAFE_TO_REMOVE }`; `n8n --version` 2.49.7 | true | - |
| E03 | AC-0026 | W25 | automated | `main` f219ccb6c, unchanged harness | Python 3.12 (.venv); Docker | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_wiki_dispatch.IsolatedRunnerTests` | 1 | FAIL | 4 runs; 2 failed with `Task request timed out`; the runner log showed the readiness retry at its 26 s ceiling after the broker came up | true | - |
| E04 | AC-0026 | W25 | observation | This host, 2026-12-03 | Docker | `docker ps`; `docker inspect n8n-worker`; `docker volume ls`; `docker images` | 0 | PASS | n8n and runners 2.49.7, sandbox 1.16.0; the worker is on 8 networks including both opsflow networks, with neither `dev_data_net` nor `mail_net`; no runner data volume | true | - |
| E05 | AC-0026 | W25 | observation | `main` f219ccb6c | git | `git grep` for each older image tag and `firecracker` | 0 | PASS | Older tags in the security-updates records; firecracker only in release-note text | true | - |
| E06 | AC-0026 | W25 | automated | Candidate | Python 3.12 (.venv); Docker | `HYHOME_INTEGRATION=1 python -m unittest tests.validation.test_wiki_dispatch.IsolatedRunnerTests` | 0 | PASS | 3 runs, all OK; no test container or network left | true | E03 |
| E07 | AC-0026 | W25 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract tests.validation.test_wiki_access tests.validation.test_wiki_dispatch tests.validation.test_wiki_operations tests.validation.test_wiki_shared_resources tests.validation.test_p03_runner_isolation tests.lib.ops.test_wiki_preparation tests.lib.test_surface_ownership` | 0 | PASS | 117 tests OK; 16 opt-in skipped and NOT_RUN in this command | true | - |
| E08 | AC-0026 | W25 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-script-manifest.py`; `python scripts/validation/run-ci-gate.py --profile changed --explain` | 0 | PASS | Manifest valid; the changed profile admits `leaf.wiki-contract-regressions` | true | - |
| E09 | AC-0026 | W25 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 27 selected, 0 violations. An earlier run failed because E03 and E06 named their runs differently in the command column; the run counts moved to Location | true | - |
| E10 | AC-0026 | W25 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-corpus-lifecycle.py`; `python scripts/validation/check-document-links.py --mode alignment`; `--mode commands` | 0 | PASS | 0 violations; both link modes PASS | true | - |

##### Resolution Links

E06 resolves E03 with the same tests after the change. E03 was intermittent, so E06 shows that the race no longer appeared in three runs; it does not prove that it can never recur.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0026 | accept | accepted | E01,E02,E04,E05,E06,E07,E08,E09,E10 | #remaining-conditions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

AC-0026 waits for the owner's acceptance. Host image pruning and the firecracker consumer check stay with the owner as a separate approved operation.

2026-12-15: the owner, @buenhyden, accepted AC-0026 in chat on 2026-12-15 (accepted in chat on 2026-12-15); the open items above stay with their named owners. Every Work Unit assigned to this Task has PASS evidence and each criterion it decides is accepted, so the Task is completed.

#### Handoff

##### Promotion Receipt

None: no durable rule changed.

##### Next Owner

@buenhyden. The next package input is P12-T01; it does not run automatically.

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
