---
title: "P12-I01 Accepted Docker Feature Review Task"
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
artifact_id: "SPEC-0274-TSK-0008"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-12-01"
---

# P12-I01 Accepted Docker Feature Review Task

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

Own AC-0036 and W36 in the [Spec](../spec.md) and [Plan](../plan.md): prompt `prompts/docker/P12-I01.md` of the git-ignored v6.1 LLM Wiki task package (`_workspace/llm-wiki-task-prompts-v6_1-2026-12-01/`). The prompt asks for an evaluation of the accepted Docker features the Wiki consumes. Adoption is conditional; a reproduced gap goes to the task that owns its files.

##### Inputs and Authority

On 2026-12-01 the user asked to run P12-I01, limited to its scope, through merge, without re-running completed work. Work ran in the primary checkout on branch `docs/p12-i01-feature-review` from `main` `8165d677d`; brief `p12-i01-feature-review` bound the changed files. Package inputs read: the README, the prompt, references 130 to 135, 141 and 142, and the P12-I01 entries of 95, 96 and 135. The P12-L01 retirement disposition the prompt consumes is not produced (PLANNED_CREATE); its absence is not a reason to re-implement a completed feature. No live resource, credential or secret was changed or read; the only runtime reads were the read-only listings in the evidence. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

The package single-writer boundary keeps the dispatch files with P12-T03, the resource manifests with P12-T02 and OpenBao, OTLP and restore with P12-T04. This Task changes none of their files and evaluates only.

###### Accepted Feature Review

This table carries the `P12-I01-accepted-feature-review` fields; the evidence rows below carry the execution-record fields. No candidate improvement has a same-data baseline, so `baseline_value` and `candidate_value` are empty for every row and no performance gain is claimed.

| Feature | Original acceptance and environment | Current evidence | Changed consumer or verified gap | Disposition | Owner and next step |
| --- | --- | --- | --- | --- | --- |
| Consumer contract and checker | SPEC-0274 AC-0001 to AC-0005, accepted 2026-11-30 on server A | E02, E03 | LOCAL-D03 reproduced: an approved fifth source is still refused because the source set is fixed at four | REUSE_ACCEPTED; EXTEND handed off | P12-T02: versioned source registry; no change here |
| dev-pg manifest and Qdrant provisioner | AC-0006 to AC-0011, isolated runs 2026-11-30 | E02, E03 | LOCAL-D05 (existing payload index types not compared), LOCAL-D06 (alias switch is not compare-and-swap), LOCAL-D07 (fresh restore switch without an alias) reproduced | REUSE_ACCEPTED; FIX handed off | P12-T02 and P12-T04 |
| n8n wiki-dispatch definition and policy | AC-0012 to AC-0016 | E02, E03 | LOCAL-D02 reproduced: `Retry-After: 9999` becomes a 300 s retry and an HTTP-date becomes 5 s | REUSE_ACCEPTED; FIX handed off | P12-T03 |
| Access contract and OpenBao policies | AC-0017 to AC-0021 | E02, E03 | LOCAL-D01 (validator accepts an exact read path outside the project namespace; no current policy exposure) and LOCAL-D04 (reversed span and time range accepted) reproduced | REUSE_ACCEPTED; FIX handed off | P12-T04 for the validator; the Wiki application owner for retrieval enforcement |
| Wiki operations, alerts and restore drill | AC-0022 to AC-0026 | E02 | None new; the product restore and RPO/RTO stay with AC-0034 | REUSE_ACCEPTED | TSK-0007 |
| HOME daily backup | RUN-0021; daily `hyhome-backup.service` | E04 | None; green on 2026-11-28 to 2026-12-01. It protects the listed state paths only: no memory export (owner exclusion of 2026-11-18) and no Wiki data, which does not exist yet | NO_CHANGE | RUN-0021 |
| Shared agent memory boundary | ENVIRONMENT-CONSTRAINTS-R97 1 GiB ledger; SPEC-0212 TSK-0082, criterion 138 pending | E04, E05 | None; the store holds 22 revisions and 11,408 body bytes and no Wiki contract references it. Restore is not applicable because the owner excluded memory from backups; 30 locked R2 copies of the old export remain until about 2026-12-10 | NO_CHANGE | TSK-0082 implementer for the R2 removal |
| Folder guide delivery through Codex `exec` | SPEC-0264 criteria 1 to 10, accepted 2026-11-13 (package removed under W124) | E06, E07 | Not reproduced. On codex-cli 0.172.0 an `exec`-nested `tools.apply_patch` reached the shared dispatcher and its context reached the model; a 0.172-shaped payload for a file under `tests/` returns the full `tests/AGENTS.md` | NO_CHANGE | None. A native 0.172 guide-delivery observation is NOT_RUN |
| Attester queue fairness | SPEC-0212 TSK-0050 criterion 101 not-required 2026-11-26, handed to the blog-data provider | E08 | Not newly reproduced. The reader still caps a run at 10 pages of 100 entries, and the code is unchanged since 2026-11-03; the live queue holds one locally terminal report per run | NO_CHANGE | Blog-data provider: versioned cursor, terminal-ACK and compaction contract (existing handoff) |
| Project-Template shared SQLite memory | Template repository | Not inspected | Outside this repository | NOT_VERIFIED | P11 owner |

Each `exact_write_set` and `rollback` stays with the owning task: none was written here, and rollback of this Task is reverting its delivery commit.

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-I01-01, -04 | PASS | Valid accepted rows are reused without re-implementation; the alias -04 reuses -01 |
| AC-P12-I01-02, -06 | PASS | No same-baseline measurement exists, so no improvement is adopted or claimed |
| AC-P12-I01-03 | PASS | The eight reproduced gaps go to P12-T02, P12-T03 and P12-T04; opsflow, shared memory ownership, networks and credentials are untouched |
| AC-P12-I01-05 | NOT_RUN | No Wiki data exists, so a backup's Wiki scope and a restore without withdrawn sources cannot be observed (E09) |
| AC-P12-I01-07 | PASS | The backup row states what a green run does not protect |
| AC-P12-I01-08 | PASS | Nothing is re-implemented from an external source; older test passes are not copied as new acceptance |
| AC-P12-I01-09 | PASS | The Docker 1 GiB ledger and the Template limits stay separate; no Wiki data or credential is mixed into memory |

###### External Sources

| ID | Source | Checked | Applied |
| --- | --- | --- | --- |
| RS-QDRANT | Package reference 65, Qdrant self-hosted security | Not re-read; package date kept | Collection-scoped JWTs already separate reader and collector (AC-0019); no change |
| RS-OLLAMA-GPU | Package reference 65, Ollama GPU support | Not re-read; package date kept | Model placement on server B is the user-confirmed decision; no Docker change |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0008 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0008 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0008 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- No owner question: the reproduced gaps already have owners in the package boundary, and the user limited this run to P12-I01.
- The first suite run used the system Python, which lacks `referencing`; the import error was environmental and the repository `.venv` run passed (E01, E02).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0036 | W36 | automated | `main` `8165d677d` | System Python 3.12 unittest | The Wiki suites of TSK-0007 E02 without opt-in | 1 | FAIL | `test_wiki_preparation` import error: no module `referencing` in the system Python | true | - |
| E02 | AC-0036 | W36 | automated | `main` `8165d677d` | Python 3 (.venv) unittest | The Wiki suites of TSK-0007 E02 without opt-in | 0 | PASS | 63 tests OK, 6 opt-in classes skipped and NOT_RUN; the three Wiki checkers in the same run report violations=0 for consumer, dispatch and access | true | E01 |
| E03 | AC-0036 | W36 | automated | `main` `8165d677d` | Package `141-docker-audit-probes.py`, paths pointed at this checkout, output in the scratchpad | Pure-function probes LOCAL-D01 to LOCAL-D07 | 0 | PASS | All eight rows reproduce the 2026-11-30 audit unchanged; output SHA-256 `3032f666370b421e2f834c51c688d2aae9e66d23196f033bee730153458ea2bf` | true | - |
| E04 | AC-0036 | W36 | observation | Server A, 2026-12-01 | journalctl, Restic through `docker compose --profile backup run --rm --no-deps -T restic cmd state ls --no-lock --json` | `hyhome-backup.service` runs 2026-11-28 to 2026-12-01; listing of state snapshot `ed6738fd` | 0 | PASS | Each run finished with check and copy; no memory line; `ed6738fd` (2026-12-01 03:39 KST) holds 20,243 entries and none under the memory export | true | - |
| E05 | AC-0036 | W36 | observation | Real store, 2026-12-01 | `agent_memory.py usage` (read-only) | `python3 scripts/operations/agent_memory.py usage` | 0 | PASS | 22 revisions, 11,408 body bytes; no Wiki contract references the store | true | - |
| E06 | AC-0036 | W36 | automated | `main` `8165d677d` | Python 3 unittest; `agent-event-hook.sh` with `HY_HOME_HOOK_PROVIDER=codex` | `python3 -m unittest tests.lib.hooks.test_folder_guides`; a PreToolUse payload of tool `exec` with `tools.apply_patch` adding a file under `tests/` | 0 | PASS | 26 tests OK; the hook returned the full `tests/AGENTS.md`; no file was created | true | - |
| E07 | AC-0036 | W36 | observation | Local Codex rollout of 2026-11-30 22:56 KST (SPEC-0276 TSK-0002 E05) | codex-cli 0.172.0 | Read of the rollout's `exec` calls and developer messages | 0 | PASS | `exec`-nested `tools.apply_patch` was refused, then allowed by the PreToolUse hook, and its brief notice reached the model; the target was at the root, which has no folder guide | false | - |
| E08 | AC-0036 | W36 | automated | `main` `8165d677d`; server A journal | Python 3 unittest; journalctl | `python3 -m unittest tests.test_attester` in the hermes-blog-ingestion workload; `hermes-attester.service` runs of 2026-12-01 | 0 | PASS | 31 tests OK; runs end `skipped: 1`, no retry or error | true | - |
| E09 | AC-0036 | W36 | observation | Wiki data | - | Backup scope and restore of Wiki data without withdrawn sources | - | NOT_RUN | No Wiki application or data; AC-0034 owns the product restore | false | - |
| E10 | AC-0036 | W36 | automated | Branch `docs/p12-i01-feature-review` | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation | true | - |

##### Resolution Links

E02 resolves E01.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0036 in chat on 2026-12-01.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0036 | accept | accepted | E02,E03,E04,E05,E06,E08,E10 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner accepted AC-0036 on 2026-12-01. The eight reproduced gaps stay open in their owning tasks and do not block this criterion. Native folder-guide delivery on codex-cli 0.172.0 and the Wiki-data restore case (E09) stay NOT_RUN.

#### Handoff

##### Promotion Receipt

None: this Task records an evaluation and changes no durable owner.

##### Next Owner

- P12-T02: LOCAL-D03, D05 and D07.
- P12-T03: LOCAL-D02.
- P12-T04: LOCAL-D01 and D06.
- The Wiki application owner: LOCAL-D04 enforcement.
- The blog-data provider: the Attester cursor contract.
- TSK-0082: the R2 removal.

Next prompt: P12-L01 produces the retirement disposition this prompt consumes. Its prerequisite is the current `main`; it needs no live access.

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
