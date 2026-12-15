---
title: "A04 Memory and Sessions Task for Package 6.1.0"
version: "0.3.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0062"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-13"
---

# A04 Memory and Sessions Task for Package 6.1.0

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

Own AC-0072 and W71 in the [Spec](../spec.md) and [Plan](../plan.md): step 5 of 16 (`docker/A04-MEMORY-SESSIONS`) of package 6.1.0. It repairs purpose, readers, event identity and retention of the agent stores where they live today, so A04A can move them safely.

##### Inputs and Authority

The package's A04 prompt and designs (store purpose, capture, retention, D16 generation and state), owner decisions Q01, Q11 (Docker Wiki obligation not selected; the agent store still never reaches a Wiki or product service) and Q13. Real stores and personal sessions were never read or copied; every test uses synthetic stores and repositories.

#### Execution Log

##### Work Performed

###### Store gates (forecast, dispatch lease, capacity)

`scripts/lib/ops/store_identity.py` checks, read-only and before any chmod, pragma, schema change, migration or write: canonical path, a private regular file with one link, only the store's own tables, and `store_meta` purpose, workspace (the store's canonical folder) and schema version. Refusals: `STORE_PATH_ALIAS`, `STORE_UNSAFE_FILE`, `STORE_PURPOSE_MISMATCH`, `STORE_WORKSPACE_MISMATCH`, `STORE_UNSUPPORTED_SCHEMA`, `STORE_RECOVERY_REQUIRED`, `STORE_BUSY`. A hot journal is never rolled back read-write; `store_identity.py recover` repairs only an own store from a checked private copy. New stores are created at 0600; unstamped own stores are stamped once ownership is confirmed; different stores in one folder stay allowed. Limits: a time-of-check gap remains between the gate and the read-write open, and workspace identity is location based.

###### Session capture and retention

- Event identity: native occurrence id, else transcript file identity, else a bounded ingress receipt; never `source` (such as `resume`), version or body hash alone. Schema 5 adds nullable occurrence and provider-surface columns; existing ids are kept and the namespaces cannot collide; ambiguous `gemini` rows are untouched.
- Retention: candidate expiry is the earliest of created plus 90 days, decided plus 30 days and oldest source plus 90 days, applied in list, review, link, effect, promote, retry and analysis; accumulation never extends a pending candidate; content older than 30 days is not read even before a prune.
- Antigravity: `conversationId`, `cwd`, `transcriptPath`, `hookEventName`, `modelName`, `lastUserInput` (envelope only) and `toolCall.id` are mapped explicitly; the workspace is the `workspacePaths` entry equal to the Git root of `cwd`, never the first by default; unobserved fields stay null; metadata only.

###### Memory sources, isolation and state

- Source pins hold on the current baseline: the owner path must be a blob in HEAD whose bytes match the pinned digest; `revision` is provenance only and never resolved, so a history reset does not invalidate a pin and changing only the revision never revalidates one. ENVIRONMENT-CONSTRAINTS-R76, R82 and R83 were aligned with this.
- Agent store isolation (`check-wiki-consumer.py`): every tracked YAML with services, secrets, configs or volumes is parsed (merge tags included); bind, env_file, secret, config, build context, additional context, watch and driver device sources are resolved and refused when they equal, contain or sit inside an agent store; an unparseable file falls back to a raw scan. The host observers' read-only root mounts are the reviewed exceptions. The scan found that the Airflow build sent the whole repository root as context; its Dockerfile ignore file now admits only the two files the Dockerfile copies, verified by exporting the context.
- `scripts/lib/ops/store_state.py`: the D16 states `uninitialized`, `maintenance`, `fenced`, `verify_only` and `active`, owner-only transitions, a bounded drain, owner-issued verify tokens, and `WRITE_FENCED` for any request from another workspace or an older generation, so a late Stop, SessionEnd, outbox delivery or retry is never relabelled. Not yet bound to a real store (A04A).

###### Security review

The background review raised nine findings on the isolation check (file selection by name, substring matching, variables, named volumes, unparsed files, missing source kinds, loose sealing, sealed additional contexts, interpolation operators). All were fixed with counterexample tests. A source that still holds an unknown variable after expansion is not resolved; it is refused only when its text names a store, which is a stated limit.

###### Closing 2026-12-16

Source: user

On 2026-12-16 the user directed, ahead of P17, that the Stage 03 items that can legitimately be closed are closed; the owner, @buenhyden, accepted the outstanding criteria on 2026-12-15 ("모두 수용"). Every criterion this Task decides is accepted, every Plan pair it holds has a PASS row and no required non-PASS row is unresolved, so it is completed. The open items under Remaining Conditions stay with the owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0062 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0062 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0062 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- Native Antigravity capture to candidate flow is observed in A06/A13, not here.
- No question was asked (budget 4 of 5).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0072 | W71 | automated | Synthetic stores | unittest | `unittest tests.lib.ops.test_store_identity` (15) | 0 | PASS | Foreign, alias, other-workspace and hot-journal cases refused with bytes, mode and sidecars unchanged; old code accepted the foreign store and the lease added tables to it (RED) | true | - |
| E02 | AC-0072 | W71 | automated | Synthetic sessions | unittest | `unittest tests.lib.hooks.test_capture_identity`; `tests.validation.test_session_analysis` (38) | 0 | PASS | Resumes at offsets 4 and 8 are two rows, a retransmission one, equal bodies two; same id on the old code (RED); retention cases RED on the old analysis code | true | - |
| E03 | AC-0072 | W71 | automated | Synthetic repositories | unittest | `unittest tests.lib.ops.test_memory_sources_pin` (7), `tests.lib.ops.test_store_state` (11), `tests.validation.test_wiki_consumer_contract` (17) | 0 | PASS | Pins: 4 of 7 RED on the old code; state: late-event test fails without the generation check; isolation counterexamples refused | true | - |
| E04 | AC-0072 | W71 | automated | Combined branch | unittest, script manifest, wiki consumer check, buildx local export | `unittest discover -s tests/lib/hooks`; every `tests/lib/ops` module; `check-script-manifest.py`; `check-wiki-consumer.py`; Airflow context export | 0 | PASS | Hooks OK; ops OK (1 skip); manifest PASS; 0 violations; context holds only the two copied files | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-12-15 ("b5 수용").

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0072 | accept | accepted | E01,E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Owner acceptance, including review of the ENVIRONMENT-CONSTRAINTS-R76, R82 and R83 change: given on 2026-12-15 ("b5 수용"); that acceptance is the owner's review and decision on the R76, R82 and R83 change.
- A04A binds the state control and the common identity to the real stores and migrates the layout.
- Antigravity task binding and provider fields on memory records; native capture observation in A06/A13.

#### Handoff

##### Promotion Receipt

Agent stores refuse foreign and aliased files before any side effect, events keep their real identity, expiry has no extension path, and no service can reach an agent store.

##### Next Owner

A04A-MEMORY-LAYOUT.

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
