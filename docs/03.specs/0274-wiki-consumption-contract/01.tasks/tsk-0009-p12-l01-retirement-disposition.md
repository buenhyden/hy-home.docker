---
title: "P12-L01 Legacy and Deprecated Disposition Task"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-01"
layer: "specs"
artifact_id: "SPEC-0274-TSK-0009"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-12-01"
---

# P12-L01 Legacy and Deprecated Disposition Task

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

Own AC-0037 and W37 in the [Spec](../spec.md) and [Plan](../plan.md): prompt `prompts/docker/P12-L01.md` of the git-ignored v6.1 LLM Wiki task package. The prompt disposes of legacy, deprecated and retired Docker engine, runner, resource and operations items by their current consumers and retention duties.

##### Inputs and Authority

On 2026-12-01 the user asked to run P12-L01, limited to its scope, through merge, without re-running completed work. Work ran in the primary checkout on branch `fix/n8n-webhook-url-p12-l01` from `main` `b64850541`; brief `p12-l01-retirement` bound the changed files. The P12-T03 runner capability output the prompt names is not produced (PLANNED_CREATE); its absence does not block a disposition that the installed version already decides. The package keeps the wiki-dispatch files with P12-T03; this Task touches none of them. No live container was recreated on the branch, and no volume, host directory or secret was changed or read there. After the merge (`8a727f86f`) the owner approved in chat on 2026-12-01 the n8n main recreation (E16) and the removal of the two volume objects, which the owner ran (E17). Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Retirement Disposition

This table carries the `P12-L01-retirement-disposition` fields; the evidence rows below carry the execution-record fields.

| Asset and version | Class and deprecation evidence | Consumers | Retention, replacement and window | Disposition | Rollback |
| --- | --- | --- | --- | --- | --- |
| `WEBHOOK_URL` on the n8n main service; n8n 2.49.7 | Deprecated: the running main prints "WEBHOOK_URL -> Use N8N_WEBHOOK_URL instead" (E01); the installed `url.service.js` reads `N8N_WEBHOOK_URL` first and `WEBHOOK_URL` only as a fallback (E02) | Main service (`infra/07-workflow/n8n/docker-compose.yml`); the isolated ingress E2E container (`e2e-ingress.sh`); the n8n Guide sentence. No registry, contract or test asserts the name (E03) | Replacement `N8N_WEBHOOK_URL` with the same value, which also sets the test-webhook base; compatibility window until the fallback is removed upstream | UPDATE: the three uses now name `N8N_WEBHOOK_URL`; the rendered main env carries the same URL and no `WEBHOOK_URL` (E04) | Revert the delivery commit. The live main keeps the old name until it is next recreated; both names resolve to the same URL |
| `N8N_RUNNERS_MODE=internal` in the isolated ingress E2E container | Deprecated from n8n 3.0 (RS-N8N-RUNNER); the installed 2.49.7 reports no deprecation for it | The E2E harness only; the live main and worker use `external` with `n8nio/runners:2.49.7` (E05) | No version evidence on the installed release | NO_CHANGE; replace with an external runner in the E2E before the n8n 3.0 upgrade | - |
| `N8N_RUNNERS_ENABLED` | Deprecated from 2.0 (RS-N8N-RUNNER) | None: not set anywhere (E03) | - | NO_CHANGE (already absent) | - |
| `n8n-task-runner-data` and `n8n-task-runner-worker-data` volume declarations and their `state-include.txt` entries | Legacy: the main runner was removed on 2026-11-08 (`6792f6d30`) and neither runner mounts a data volume since `6853286db` | No service mounts either; `test_p03_runner_isolation` asserts both declarations stay for rollback; the daily backup includes both host directories; both host directories are empty (E13) | No replacement needed; the owner chose retirement in chat on 2026-12-01 | DELETE: both declarations, both `state-include.txt` entries and the retention assertion are removed; `test_p03_runner_isolation` now refuses either declaration; README and POL-0021 updated (E11). The two Docker volume objects and empty host directories are removed after merge (E12) | Revert the delivery commit; the host directories were empty, and earlier snapshots still hold them |
| Nginx leaf gateway and its `nginx` profile | Retired by the owner on 2026-11-10 (ADR-0001 amendment) | None in `infra/`; Traefik is the only gateway | - | NO_CHANGE; not restored | - |
| `COMPOSE_FILE` overlays | Retired by POL-0078-R54 to R61; the overlay registry lists only the Traefik owner-window CA override | `.env.example` sets the root file only | - | NO_CHANGE; not restored | - |
| `opsflow_notifier_db_net` and `opsflow_capture_net` | Current, not legacy | `n8n-worker`, `dev-pg` and `mailpit`, declared and live alike (E05) | Kept; the Wiki dispatch endpoint is a placeholder and adds no network; `dev_data_net` and `mail_net` are not added | RETAIN | - |
| `opsflow_dev` database and the shared agent memory | Current | Opsflow roles and the agent memory ledger (SPEC-0274 TSK-0008) | Not reassigned to the Wiki; the Wiki has its own manifest | NO_CHANGE | - |
| Preparation-only `blog-data-handoff` contract | Retired on 2026-12-01 (TSK-0007 Preparation row) | None | - | REUSE_ACCEPTED; not recreated | - |
| Future-default notices `N8N_UNVERIFIED_PACKAGES_ENABLED`, `N8N_COMPRESSION_NODE_MAX_DECOMPRESSED_SIZE_BYTES`, `N8N_COMPRESSION_NODE_MAX_ZIP_ENTRIES` | Not deprecated: n8n says their defaults will change in a future release (E01) | Main and worker defaults | Keeping or adopting the new defaults is a policy choice for the next n8n bundle update | NO_CHANGE; handed to the n8n update owner | - |

`exact_write_set`: the SEC01 `update-ledger.json` and `build-inputs.json` hashes (rebind tool only), `infra/07-workflow/n8n/docker-compose.yml` line 150 and its two detached volume declarations, `infra/09-platform-ops/restic/sets/state-include.txt`, `tests/validation/test_p03_runner_isolation.py`, `infra/07-workflow/n8n/README.md`, POL-0021, the m0021 inventory n8n row, `infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests/e2e-ingress.sh` line 186 and `docs/05.operations/01.guides/08.workflows-and-automation/0053-n8n.md` line 131. Search scope: tracked files at `b64850541` (INSPECTED), the running n8n containers and image (INSPECTED, read-only), `.env` and secrets (EXCLUDED), `docs/90.references` research rows other than the checked m0021 inventory (EXCLUDED as history).

###### External Sources

| ID | Source | Checked | Applied |
| --- | --- | --- | --- |
| RS-N8N-RUNNER | Package reference 65, n8n task runners | Not re-read; checked against the installed 2.49.7 | External mode at the same release is kept; internal mode stays only in the E2E until 3.0 |
| RS-N8N-HARDEN | Package reference 65, n8n task runner hardening | Not re-read | The worker runner is already read-only, non-root and without a data mount (SPEC-0212 TSK-0042); no change |
| RS-GIT-RESTORE | Package reference 65, git restore | Not needed | No path was deleted or restored |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0009 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0009 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0009 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Asked in this chat, the owner chose on 2026-12-01 to retire the two detached runner volumes: the declarations, their `state-include.txt` entries, the empty host directories and the retention assertion.
- E06 measured volumes that `docker run` created on the spot; E13 measured the real host directories. The two stray empty volumes are removed with the retired objects (E12).
- The first hosted run failed `service-inventory-drift`: the RES-0002 m0021 service inventory projects each service's environment keys, and its n8n row still named `WEBHOOK_URL` (E09). The research row was wrongly excluded as history; its Env cell now names `N8N_WEBHOOK_URL` (E10).
- The live main ran with `WEBHOOK_URL` until the approved recreation after merge; it now runs with `N8N_WEBHOOK_URL` and the same URL (E16).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0037 | W37 | observation | `n8n` and `n8n-worker`, started 2026-11-29 | docker logs | Deprecation lines in the last 30 days | 0 | PASS | Main: `WEBHOOK_URL` deprecated plus three future-default notices; worker: the three notices only | true | - |
| E02 | AC-0037 | W37 | observation | Image `hyhome/n8n:2.49.7-local` in the running main | docker exec, read-only grep | Readers of `WEBHOOK_URL` and `N8N_WEBHOOK_URL` in the installed packages | 0 | PASS | `getWebhookBaseUrl` reads `N8N_WEBHOOK_URL`, then `WEBHOOK_URL`, then the generated base; `getTestWebhookBaseUrl` reads `N8N_WEBHOOK_URL`, then the editor base | true | - |
| E03 | AC-0037 | W37 | automated | `main` `b64850541` | git grep | Whole-word `WEBHOOK_URL`, `N8N_RUNNERS_ENABLED` and runner volume names across tracked files | 0 | PASS | Consumers as in the table; no registry, workflow contract or test names `WEBHOOK_URL` | true | - |
| E04 | AC-0037 | W37 | automated | Branch `fix/n8n-webhook-url-p12-l01` | docker compose, Python 3 (.venv) unittest, shellcheck | `docker compose config --format json n8n`; `python -m unittest tests.validation.test_compose_baseline_gates tests.validation.test_n8n_outbox_contract tests.validation.test_n8n_outbox_rehearsal tests.validation.test_p03_runner_boundaries tests.validation.test_p03_runner_consumers tests.validation.test_p03_runner_isolation`; `tests.test_deploy_scripts` in the hermes-blog-ingestion workload; `shellcheck e2e-ingress.sh` | 0 | PASS | Rendered main env has `N8N_WEBHOOK_URL` with the same URL and no `WEBHOOK_URL`; 200 tests OK with 30 opt-in skips, deploy-script tests OK; shellcheck clean | true | - |
| E05 | AC-0037 | W37 | observation | Server A, 2026-12-01 | docker ps, docker inspect | Running n8n images; `n8n-worker` networks | 0 | PASS | main and worker `hyhome/n8n:2.49.7-local`, runner `n8nio/runners:2.49.7`; worker networks match the declared seven, including the two Opsflow networks | true | - |
| E06 | AC-0037 | W37 | observation | The two detached runner volumes | docker run, busybox read-only mounts of the volume names | `du -s` of each volume | 0 | FAIL | Measured the wrong target: the volume objects did not exist, so `docker run` created two empty local volumes with those names (07:17 KST) and `du` read 4 KiB of them, not the host directories | false | - |
| E07 | AC-0037 | W37 | observation | Live n8n after recreation | - | Webhook base URL with `N8N_WEBHOOK_URL` and no deprecation line | - | NOT_RUN | Recreating n8n needs its own runtime approval | false | - |
| E08 | AC-0037 | W37 | automated | Branch `fix/n8n-webhook-url-p12-l01` | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation | true | - |
| E09 | AC-0037 | W37 | automated | Commit `dd019aedd` | Hosted CI candidate-core | `check-operations-catalog.py` | 1 | FAIL | `service-inventory-drift`: the m0021 n8n row has a stale Env | true | - |
| E10 | AC-0037 | W37 | automated | Branch `fix/n8n-webhook-url-p12-l01` after the inventory fix | Python 3 (.venv) | `check-operations-catalog.py` | 0 | PASS | operations-catalog PASS | true | E09 |
| E11 | AC-0037 | W37 | automated | Branch `fix/n8n-webhook-url-p12-l01` after the retirement | Python 3 (.venv) unittest, docker compose | `python -m unittest tests.validation.test_p03_runner_isolation tests.validation.test_compose_baseline_gates`; `docker compose config --volumes` | 0 | PASS | Tests OK; no rendered volume names either retired volume | true | - |
| E12 | AC-0037 | W37 | observation | Server A after merge | docker volume, rmdir | Removal of the two volume objects and their empty host directories | - | NOT_RUN | Runs after merge | true | - |
| E13 | AC-0037 | W37 | observation | The two detached runner volumes | `ls`, `find`, `du --apparent-size` on the host directories named by the declarations | `du -s` of each volume | 0 | PASS | `workflow/n8n-task-runner` and `workflow/n8n-task-runner-worker` under the workflow data root are empty (no entry, 0 bytes), unchanged since 2026-09-18 | false | E06 |
| E14 | AC-0037 | W37 | automated | Commit `6ee365794` | Hosted CI candidate-core | `python -m unittest tests.lib.supply_chain.test_update_gates` | 1 | FAIL | Seven n8n ledger rows and the root census still bind the old n8n Compose SHA-256 | true | - |
| E15 | AC-0037 | W37 | automated | Branch after `ledger_rebind --write --source-revision 6ee365794` (hash-only: seven rows, one include, the n8n source binding) | Python 3 (.venv) unittest | `python -m unittest tests.lib.supply_chain.test_update_gates` | 0 | PASS | All supply-chain tests OK; image, build, review and acceptance fields unchanged | true | E14 |
| E16 | AC-0037 | W37 | observation | Live `n8n` recreated from `main` `8a727f86f` with `docker compose --profile workflow-n8n up -d --no-deps n8n` (owner-approved) | docker inspect, docker logs, read-only | Webhook base URL with `N8N_WEBHOOK_URL` and no deprecation line | 0 | PASS | Started 2026-11-30T23:07:46Z, healthy, readiness ok; env has `N8N_WEBHOOK_URL=https://n8n.hy.home.arpa/` and no `WEBHOOK_URL`; the deprecation block lists only the three future-default notices; active workflows unchanged | false | E07 |
| E17 | AC-0037 | W37 | observation | Server A after merge; the owner ran `docker volume rm` on both names, and the host directories were removed earlier with `rmdir` | docker volume ls, ls | Removal of the two volume objects and their empty host directories | 0 | PASS | No volume named `*task-runner*`; neither host directory exists under the workflow data root | true | E12 |

##### Resolution Links

E10 resolves E09. E13 resolves E06. E15 resolves E14. E16 resolves E07. E17 resolves E12.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0037 in chat on 2026-12-01 after the dispositions merged in `8a727f86f`.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0037 | accept | accepted | E01,E02,E03,E04,E05,E08,E10,E11,E13,E15,E16,E17 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None for AC-0037. The three future-default notices and the E2E internal runner mode stay with the n8n update owner.

#### Handoff

##### Promotion Receipt

The n8n Compose file and the n8n Guide hold the new setting name; the n8n README and POL-0021 no longer list the retired volumes.

##### Next Owner

- The n8n update owner for the three future-default notices and the E2E internal runner mode before n8n 3.0.
- P12-T03 for its runner capability output.

Next prompt: P12-T03 produces the runner capability that this disposition will consume. It needs the current `main` and no live access.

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
