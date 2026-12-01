---
title: "P12-T04 Wiki Secret, Backup, Restore and Readiness Evidence Task"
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
artifact_id: "SPEC-0274-TSK-0013"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-12-01"
---

# P12-T04 Wiki Secret, Backup, Restore and Readiness Evidence Task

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

Own AC-0041 and W41 in the [Spec](../spec.md) and [Plan](../plan.md): prompt `prompts/docker/P12-T04.md` of the git-ignored v6.1 LLM Wiki task package. The prompt verifies the secret, backup, restore and readiness evidence of the Wiki resources against the exact environment, and keeps live restore and secret rotation in separately approved work. P12-T04 is the provider writer of `access-policy.json`, `retrieval-response.schema.json`, `fixtures/retrieval-cases.json`, `operations-contract.json` and `check-wiki-access.py`.

##### Inputs and Authority

On 2026-12-01 the user asked to run P12-T04, limited to its scope, through merge, without re-running completed work. Work ran in the primary checkout on branch `fix/wiki-access-exact-policy-p12-t04` from `main` `50e303d98`; brief `p12-t04-secret-backup-restore` bound the changed files. Package inputs read: the README and the prompt; the reproduced LOCAL-D01 and LOCAL-D04 rows from TSK-0008; TSK-0010 to TSK-0012 of this Spec. Predecessor output P07-A03 is not produced (PLANNED_CREATE); the P12-T01 map is TSK-0010. No Wiki resource is issued, so the NEW_WIKI_RESOURCE_RESTORE_ONLY stage does not apply and no Wiki restore runs. Runtime reads were the backup journal, the timer list and file names under the storage root; no secret file content, token or key was read, and no backup, restore, OpenBao or Alloy change was made. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Changes

- **Exact OpenBao policy comparison (LOCAL-D01, AC-P12-T04-13).** `check-wiki-access.py` extracted only paths under `secret/{data,metadata}/projects/hy-home-llm-wiki/`, so a block for another project, `sys/` or `auth/` was ignored. It now parses every `path` block with its capabilities, refuses any text outside path blocks, refuses duplicate paths, and compares the set of paths with the exact data and metadata paths each principal's declared stores need. The existing read-only, wildcard and declared-item checks and the migrator separation stay.
- **Ordered coordinates and time (LOCAL-D04).** `check_retrieval` refuses an evidence span whose start is after its end and a resolved time range whose `from` is after its `to`. Two invalid cases were added to the provider fixture, so the checker's own run exercises them.
- **Restore order (AC-P12-T04-02, -04, -14).** `operations-contract.json` and RUN-0112 now re-apply the current access policy and revocation ledger (revoked client token hashes, removed sources) after tombstones and before vectors return. The alias step creates the alias with `collection.py <spec>` on a target without one, switches it under the publisher lock otherwise, and never deletes and recreates; this consumes the P12-T02 helper unchanged.
- **Documents.** The consumer README describes both checks.

###### Protection Axes

Each axis keeps its own evidence; a green run does not stand for another axis.

| Protection axis | Current evidence | Disposition |
| --- | --- | --- |
| Daily backup run | `hyhome-backup.service` finished 2026-12-01 03:41 KST, unit exit 0, snapshot `ed6738fd` with `dev-pgbackrest`, `pgbackrest` and exports (E05) | REUSE_ACCEPTED (RUN-0021) |
| OpenBao Raft snapshot | The run sets status 1 on a missing token, a sealed server or a failed snapshot; no such line on 2026-12-01 and the unit exited 0 (E05); the snapshot stays barrier-encrypted and needs the original unseal keys | REUSE_ACCEPTED (RUN-0105); isolated decrypt and restore of this snapshot NOT_RUN |
| Agent-context memory export | Excluded from backups by the owner on 2026-11-18; no memory line in the run; the last protected copies are the 30 locked R2 copies until about 2026-12-10 (TSK-0008 E04, E05) | NO_CHANGE; no new memory snapshot exists, and the daily-backup exception is kept |
| Wiki database | No Wiki database exists; `dev-pgbackrest` is in the snapshot, so a Wiki database on dev-pg would be included | Wiki restore NOT_RUN (E07) |
| Qdrant Wiki generations | Not backed up by design; regenerated from the restored database, then the alias is created or switched | NO_CHANGE |
| Wiki OTLP receiver and secret | No Wiki receiver in either Alloy config (E06); PLANNED_OUTPUT, added only with its secret | NO_CHANGE; Hermes and quality receivers are not reassigned |
| Wiki alerts | `alert_rules.local.wiki.yml` present; the Prometheus reload is recorded (TSK-0005) | REUSE_ACCEPTED |
| RPO and RTO | `rpo_rto` PLANNED_OUTPUT, owner @buenhyden; the synthetic 3-chunk restore time is an input, not a target | NO_CHANGE |
| HOME custody | Existing records unchanged; no new Wiki exposure decided | NO_CHANGE; not re-approved per window |
| Template shared SQLite memory | Another repository | NOT_VERIFIED |

###### Package Acceptance Mapping

| Package case | Result | Basis |
| --- | --- | --- |
| AC-P12-T04-01, -06, -08, -10 | PASS | Backup green, OpenBao snapshot, memory exclusion and Wiki restore are separate axes; no green run is called a restore |
| AC-P12-T04-02, -04, -05, -07, -14 | NOT_RUN | No Wiki resource or snapshot exists; the restore order now re-applies the revocation ledger and branches the alias step (E03), but no isolated restore ran (E07) |
| AC-P12-T04-03 | PASS | No HTTP 200, mount or declaration is reported as service or restore acceptance |
| AC-P12-T04-09 | PASS | TSK-0055 keeps its live PASS and the owner's criterion 108 acceptance; nothing is reverted |
| AC-P12-T04-11, -12 | PASS | Memory ledgers stay separate; custody is not re-requested |
| AC-P12-T04-13 | PASS | E02, E04 |

###### External Sources

| ID | Source | Checked | Applied |
| --- | --- | --- | --- |
| R61-OPENBAO-POLICIES | Package reference 65, OpenBao policies | Not re-read | A policy is the set of path blocks and capabilities; the checker compares that whole set |
| RS-PG-RLS | Package reference 65 | Not re-read | Restore does not use the reader role for dumps (RUN-0112) |
| RS-QDRANT | Package reference 65 | Not re-read | Scoped tokens unchanged |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0013 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0013 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0013 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- TSK-0008 handed LOCAL-D04 enforcement to the Wiki application; the provider validator now also refuses it, and the application must enforce the same rule at runtime.
- An isolated restore of the 2026-12-01 OpenBao snapshot with decryption is not part of this run; it needs the unseal custody and its own approval (RUN-0105).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0041 | W41 | automated | Branch with the new tests, before the change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_access` | 1 | FAIL | RED: 6 failures (other project, `sys/`, `auth/`, duplicate, stray statement, reversed span and range) | true | - |
| E02 | AC-0041 | W41 | automated | Branch after the change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_access` | 0 | PASS | 13 tests OK, 1 opt-in skipped (NOT_RUN); `check-wiki-access.py` violations=0 with 19 retrieval cases | true | E01 |
| E03 | AC-0041 | W41 | automated | Branch before and after the restore order change | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_operations` | 0 | PASS | RED first (1 error), then 6 tests OK, 1 opt-in skipped | true | - |
| E04 | AC-0041 | W41 | automated | Branch | Adapted package probe copy, scratchpad output | Pure-function probes LOCAL-D01 to LOCAL-D07 | 0 | PASS | D01 refused with the out-of-namespace paths named; D04 refused for the range and the span; output SHA-256 `efced117bd360e4bdd062445438809e58983df90ccee84e3fa3ef89477952e81` | true | - |
| E05 | AC-0041 | W41 | observation | Linux host, 2026-12-01 | journalctl, systemctl | `hyhome-backup.service` journal of 2026-12-01; timer list | 0 | PASS | Finished 03:41 KST, unit exit 0, snapshot `ed6738fd`; no OpenBao failure line; no memory line; next run 2026-12-02 03:46 KST | true | - |
| E06 | AC-0041 | W41 | automated | `main` `50e303d98` | grep | Wiki receiver in `config.alloy` and `config.home.alloy` | 0 | PASS | No Wiki receiver (0 matches); PLANNED_OUTPUT as declared | true | - |
| E07 | AC-0041 | W41 | observation | Wiki database, snapshot and key revision | - | Isolated restore, decrypt and re-index with the revocation ledger | - | NOT_RUN | No Wiki resource is issued; the NEW_WIKI_RESOURCE_RESTORE_ONLY stage does not apply | false | - |
| E08 | AC-0041 | W41 | automated | Branch | Python 3 unittest, `HYHOME_INTEGRATION=1` | Isolated OpenBao issue, rotate and revoke class of `test_wiki_access` | - | NOT_RUN | Needs a throwaway container; not run without approval | false | - |
| E09 | AC-0041 | W41 | automated | Branch | Python 3 (.venv) unittest; checkers; `ledger_rebind` dry run | The Wiki suites and `test_interface_policy`; access, consumer, dispatch and operations-catalog checkers | 0 | PASS | 105 tests OK, 6 opt-in skipped (NOT_RUN); every checker violations=0; no hash-only drift | true | - |
| E10 | AC-0041 | W41 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation | true | - |
| E11 | AC-0041 | W41 | automated | Branch `docs/spec-0274-owner-acceptance` from `main` `fa9c0e23d`, 2026-12-01 | Python 3 (.venv) unittest, `HYHOME_INTEGRATION=1`, owner-approved throwaway OpenBao dev server from the running image, no network | Isolated OpenBao issue, rotate and revoke class of `test_wiki_access` | 0 | PASS | Own read allowed; worker secret, other consumer, write and list denied; new secret ID logs in, the destroyed one does not; a revoked token cannot read; the other consumer is unaffected | false | E08 |
| E12 | AC-0041 | W41 | automated | Branch `docs/spec-0274-owner-acceptance` from `main` `fa9c0e23d`, 2026-12-01 | Python 3 (.venv) unittest, `HYHOME_INTEGRATION=1`, owner-approved throwaway containers | Isolated synthetic restore drill class of `test_wiki_operations` | 0 | PASS | The independent restore regenerates vectors without deleted bodies; synthetic data only, not a Wiki restore (E07 stays NOT_RUN) | false | - |

##### Resolution Links

E02 resolves E01. E11 resolves E08.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0041 in chat on 2026-12-01.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0041 | accept | accepted | E02,E03,E04,E05,E06,E09,E10,E11,E12 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner accepted AC-0041 on 2026-12-01. A Wiki restore (E07) waits for issued resources; the isolated OpenBao run passed after the owner's approval (E11); an isolated decrypt of the daily OpenBao snapshot still needs its own approval; RPO and RTO stay the owner's values.

#### Handoff

##### Promotion Receipt

`check-wiki-access.py`, the retrieval fixture, `operations-contract.json`, the consumer README and RUN-0112 hold the changes.

##### Next Owner

- @buenhyden for the RPO and RTO values.
- The Wiki application owner: enforce the ordered span and time range at runtime; its OTLP client with the planned receiver and secret.
- TSK-0007 (WIKI-07): the integrated restore AC-0034 once resources are issued.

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
