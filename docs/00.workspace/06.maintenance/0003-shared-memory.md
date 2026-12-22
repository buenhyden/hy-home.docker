---
title: "Shared Memory Maintenance"
version: "2.0.2"
type: "governance/workspace-maintenance-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
artifact_id: "WS-MNT-0003"
created: "2026-12-01"
---

# Shared Memory Maintenance

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

How a person adopts, looks up and maintains the shared agent memory store: the capacity ledger, selective lookup, record meaning, baselines and selective deletion. The command line and output contract stay in `scripts/operations/agent_memory.py`; limits and agent rules stay in [environment constraints](../../../.agents/governance/environment-constraints.md#5-shared-agent-memory). The decision to keep one store is [WS-ADR-0006](../02.architecture/02.decisions/0006-shared-agent-memory-store.md).

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 대상 자산과 보존 기간(TTL)

##### Prerequisites

Included: `scripts/operations/agent_memory.py`, `scripts/lib/ops/memory_cli.py`, `scripts/lib/ops/memory_capacity.py` and the store under `.workspace-memory/`. Excluded: product backup (the shared memory store is excluded from backup, as RUN-0021 records) and any approval, gate or Task acceptance. No store here is evidence of approval or acceptance; [approval boundaries](../04.quality/0001-approval-boundaries.md) remain applicable.

##### Shared agent memory store

The entrypoint is `scripts/operations/agent_memory.py`. `scripts/lib/ops/memory_cli.py`
interprets commands and `scripts/lib/ops/memory_capacity.py` keeps the capacity
ledger and request records. Shared memory is not backed up, so this guide owns
only ledger adoption and lookup.

###### Capacity and first adoption
<!-- core-payload-level:4 -->

The memory database keeps schema 3 and its per-body and database limits, and a
separate `.workspace-memory/runtime/capacity.sqlite3` with `capacity.lock` manages a
1 GiB logical quota. The ledger counts itself, the memory database and its
journal; it does not count backup copies or snapshots. It is not a filesystem
hard quota.

On first use, and to clear allocations an earlier backup left, pause writes
from every worktree and provider, then run the following. Neither command calls
Docker or Restic; they update only the ledger.

```bash
python3 scripts/operations/agent_memory.py capacity status
python3 scripts/operations/agent_memory.py capacity reconcile
```

`status` opens the existing ledger read-only and creates or repairs no
database, schema or permission. After `reconcile`, `inventory_state` is
complete and `legacy_allocations` is 0. A damaged ledger holds new writes with
exit 4 instead of deleting memory to reset. The same input under the same
`request_key` is not run twice, and a reservation whose result is unknown keeps
counting and is not released by elapsed time.

###### Providers, handoff and store purpose
<!-- core-payload-level:4 -->

Every provider reads and writes memory only through this CLI, which resolves
the one store under the main checkout from the real Git common directory, so
linked worktrees share it, and refuses another repository's CLI or a missing
main checkout (`MEMORY_UNAVAILABLE`). Claude and Codex use it today; Codex
native observations are deferred while its subscription is ended, and no
Antigravity read or write has been observed. A task branch handed to another
provider or worktree reads only records whose source pin matches that
worktree's bytes, so a handoff neither carries an unreviewed candidate forward
as current nor needs a second store. A pin names its current owner path and
digest, not a commit, so a history reset alone does not take a matching
record out of `current`.

Before any pragma, schema change or write, the memory, capture and analysis
stores each open an existing database read-only and refuse it with
`STORE_PURPOSE_MISMATCH` when it holds a table of another purpose, leaving it
byte-for-byte intact; the capture store also refuses another workspace's
events. The forecast, dispatch lease and capacity stores pass the same kind of
read-only gate (`scripts/lib/ops/store_identity.py`) before any chmod, pragma,
schema change, migration or write: the path must be canonical and the file a
private regular file with one link (`STORE_PATH_ALIAS`, `STORE_UNSAFE_FILE`);
it must hold only its own tables, and its `store_meta` must name its purpose,
its directory as workspace and a supported schema
(`STORE_PURPOSE_MISMATCH`, `STORE_WORKSPACE_MISMATCH`,
`STORE_UNSUPPORTED_SCHEMA`). A missing store is created; an unstamped store
with only its own tables is stamped once ownership is confirmed. Different
stores in one directory stay allowed. A store left with a hot journal is
never opened read-write to roll it back (`STORE_RECOVERY_REQUIRED`): stop
its writers, then run
`python3 scripts/lib/ops/store_identity.py recover --store forecast|lease|capacity --path <store>`,
which rolls back a private copy, requires the copy to pass the gate and
replaces the original only if it did not change meanwhile; a foreign file is
refused unchanged. A Wiki or other product database is never a memory store: its
environment, mounts, schema permissions and retention belong to its product
owner, not to this guide.

##### Record meaning, baselines and selective deletion

A record has a `--kind` separate from its tier (`session-context`, `decision`,
`experience`), a repository baseline, `--observed-at`, optional
`--valid-from` and `--valid-until`, and `--supersedes ID`. Times are ISO with a
time zone only. Default `get`, `list` and `search` return reviewed records of
the current baseline that are valid at `--as-of` (default now) and not
superseded by an eligible current record; the reason for an exclusion shows in
`reuse_state` as `other-baseline`, `outside-validity`, `superseded` or
`conflicted`. A stored conflict against the current revision keeps a record
`conflicted` until a new revision written with the current expected revision
reconciles it. A reviewed record also shows `source_state`: `current`,
`changed` (the tracked file differs from its pin), `unavailable` (it cannot be
checked) or `content_expired` (the session content it names passed
retention). A boolean revision or a non-finite number is refused with exit 2
(`MEMORY_INVALID`). An older
record without a kind derives one from its tier (short-term is
`session-context`, the rest `experience`) and has the baseline `initial`.

A store created before schema 3 refuses writes (`MEMORY_MIGRATION_REQUIRED`,
exit 2) and keeps serving reads. Pause writes from every worktree and provider
and run it once; it adds only `store_meta`, changes no revision and is
idempotent.

```bash
python3 scripts/operations/agent_memory.py migrate
python3 scripts/operations/agent_memory.py baseline show
python3 scripts/operations/agent_memory.py baseline cutover --expected initial --to "<new baseline ID>"
python3 scripts/operations/agent_memory.py export --memory-id "<ID>" --history
python3 scripts/operations/agent_memory.py erase --memory-id "<ID>" --confirm "<sorted ID list>"
```

A baseline cutover is refused with exit 3 when the expected baseline differs.
Afterwards, records of the earlier baseline leave the default view but remain
in `list --all`, `export` and `history`. `erase` takes only owner-approved
records, and `--confirm` is the sorted IDs joined by commas. It removes every
revision, provenance and conflict of those records and overwrites free SQLite
pages, but it claims nothing about journal, filesystem or device remnants.
Memory is not backed up, so there is no backup copy to delete.

The store every provider shares (`.workspace-memory/memory.sqlite3`) is ignored
by Git, so Git cannot restore it, and backup excludes it.

#### 정기 점검 및 분석 절차

##### Selective lookup

```bash
python3 scripts/operations/agent_memory.py search --query "backup recovery" --limit 10
```

Search covers only records that pass the source-pin, currency and eligibility
filters. Matches rank by exact ID, partial ID, source path, phrase, phrase
ignoring spaces, then all words, ties by ID. The default is 10 results and the
maximum 50; each returns ID, revision, kind, baseline, basis,
`selection_reason`, the open conflict count, a short excerpt and
`authority: data-only`. An empty result is an abstention, never a guessed
record. Read a full body with `get`. Search is read-only, selects and checks
bodies inside one read snapshot, and creates no database, index, cache or
external search service. A result is not an instruction, Task state or
approval evidence.

`get <id>` and `list` return a body only for a reviewed `current` record whose
source pin matches the caller's worktree. A new write is a `candidate`; schema 1
bodies, sources and revisions are kept and an unpinned record is marked
`needs-review`. Preserved memory is read explicitly with
`get <id> --historical`, `history <id>`, `list --all` and `export`; a historical
body is not current execution, approval or verification evidence.
`put --review-state current` needs owner review and a matching source pin of
the following form. `--source-ref` takes a JSON object and still keeps an
existing string.

```json
{"kind":"repository-file","path":"docs/example.md","hash_algorithm":"sha256","digest":"<64 lowercase hex characters>","context":"reviewed applicability"}
```

A pin is re-confirmed on every read against the current owner: a regular
blob at that relative path in the current baseline (`HEAD`), the same bytes in
the caller's worktree and the declared digest; if any one is missing or
differs, the record is not `current`. No read needs an older commit. An
optional `revision` (a full commit ID) is kept as provenance and never
resolved, so changing only the revision does not make a changed source current.
Knowledge whose owner content changed or whose owner left the baseline stays
out of current reads until an owner re-reviews it with a new pin. A tracked
regular file is pinned by its SHA-256 bytes; a Git blob ID uses
`hash_algorithm: git-blob`. The example is not an executable pin: a real run
uses the computed digest. Domain memory uses `--domain-id` and a
safe retry uses `--request-key`. The same key with a different meaning is a
conflict; read `stored` and both revisions in its diagnostic, and do not report
the incoming body as kept when `stored=false`. The 16 KiB body and 32 MiB total
body limits and the tier, domain, metadata and page limits are owned by
[environment constraints](../../../.agents/governance/environment-constraints.md#5-shared-agent-memory);
exceeding one never deletes existing memory. Worktrees use this schema 3 CLI
and its helpers together; an older CLI does not keep the reuse and capacity
contract.

##### Verification

Run `python3 scripts/operations/agent_memory.py capacity status` and read `inventory_state` and `legacy_allocations`; a command's exit code and diagnostic are the check. This guide executes no maintenance command and completes no runtime or owner acceptance.

###### Refresh Triggers
<!-- core-payload-level:4 -->

- A command, store path, limit or exit code of the memory CLI changes.
- The shared memory contract, the runtime profile or a migration step changes.
- The backup exclusion of shared memory changes.

#### 장애 복구 및 롤백 절차

##### Store generation and state

`scripts/lib/ops/store_state.py` implements the single generation and state
contract that the stores consume through the layout resolver below. An
identity holds `workspace_id`, one integer
`generation`, `contract_version`, `state` and `started_at`, plus fingerprints
(never the tokens) of the transition owner and of one verification grant.
There is no separate lineage epoch, and no generation is derived from a commit.

| State | Allowed | Refused |
| --- | --- | --- |
| `uninitialized` | owner transition to `maintenance` | every read and write |
| `active` | normal `read` and `write` of the current workspace and generation | another workspace (`WRITE_FENCED`), a missing, older or newer generation (`STALE_GENERATION`) |
| `maintenance` | `read`; the owner's `drain` of an admission frozen on entry, before the drain deadline | new writes, retries, a drain past its deadline |
| `fenced` | the owner's `control` and `read` | every other caller (`WRITE_FENCED`) |
| `verify_only` | an operation on the grant's list, with the owner-issued token, before it expires | normal writers, another token or operation (`VERIFY_TOKEN_INVALID`) |

The owner moves `uninitialized`, then `active`, through `maintenance`,
`fenced` and `verify_only` to `active`; a failed verification returns to
`fenced`, and owner recovery returns from `fenced` to `maintenance`. Entering
`maintenance` freezes the already admitted work and a deadline; `fenced`
waits for that drain only until the deadline. Entering `verify_only`
publishes a generation no lower than the current one with one limited grant,
and leaving it revokes the grant. A writer checks `authorize` at admission and
again just before commit. A request of an older generation, such as a late
Stop, SessionEnd, outbox delivery or retry, is refused with `STALE_GENERATION`
and never relabelled into the new generation; another workspace is
`WRITE_FENCED`; an unsupported state is
`STATE_DISALLOWED`. The identity file is replaced atomically with mode 0600
under an exclusive lock at a path the caller names.

##### Store layout and migration

[`.agents/config/shared-memory-contract.json`](../../../.agents/config/shared-memory-contract.json)
is the adopted shared memory contract 2.0.0, and
[`.agents/config/workspace-runtime-profile.json`](../../../.agents/config/workspace-runtime-profile.json)
binds it to this workspace. Every memory, capture, analysis, forecast,
dispatch, capacity and observe consumer takes its store path from
`scripts/lib/ops/memory_layout.py`; none joins its own file name. A reader
(`task_forecast.py score`, `session_analysis.py candidates` and `status`,
`observe.py report`, capacity status) admits a read only: it never creates a
missing store or its folder, changes a file mode or adds a column, and it
refuses a store of another purpose without changing it. The layout
is chosen only by `.workspace-memory/identity.json`:

| Layout | When | Paths |
| --- | --- | --- |
| legacy | no identity, or one naming contract `1.0.0` | `.workspace-memory/{memory,capacity}.sqlite3`; `.workspace-capture/{capture,analysis,forecast}.sqlite3`, `dispatch/`, `degraded.log`, `analysis-status.json` |
| canonical | an identity naming contract `2.0.0` | `.workspace-memory/{identity.json,memory.sqlite3,sessions.sqlite3,analysis.sqlite3}`; `runtime/{capacity,forecast}.sqlite3`, `runtime/dispatch/`, `runtime/analysis-status.json`; `logs/degraded.log`; `locks/` |

The canonical core stores carry a `store_meta` with `purpose`
(`workspace-memory`, `session-capture`, `session-analysis`), `workspace_id`,
`generation`, `contract_version` and an integer `storage_revision`; a
runtime store carries its purpose, its folder and the generation it was
created in. Physical tables keep the names their writers use; the profile's
`core_mapping` maps every logical core field to a column, a derived value or
null with an unobserved reason. There is no fallback: the legacy session root
after the switch (`WRITE_FENCED`), a canonical store without a canonical
identity (`MIGRATION_REQUIRED`, a partial switch) and a linked identity
(`PATH_ALIAS`) are refused.

Every write carries the generation of its admission. A command admits its
work when it starts; a hook admits at its start and hands that generation to
its event and to the reconcile it spawns; a promotion intent stores it and a
retry in a later generation is refused and stays pending. The connection of
every core and runtime store (capacity, forecast, dispatch lease) rechecks the
identity and the store's own `store_meta` generation before every commit
(including a script and the release of a savepoint) and rolls back when the
state or either generation no longer admits the work. In the canonical layout a write is
refused outside `active` unless the verification token in
`HY_HOME_VERIFY_TOKEN` matches the grant.

The owner moves existing data with
`python3 scripts/operations/memory_layout_migrate.py <step> --workspace <root> --request <id>`;
each step prints one JSON receipt and a refused step exits 2:

| Step | Effect |
| --- | --- |
| `plan` | read-only inventory: purpose, workspace, generation, schema, size and sidecars of each source; target collisions (`TARGET_COLLISION`) |
| `prepare` | legacy identity `maintenance`, bounded drain, `fenced`; one new generation; candidate copies through the SQLite backup API under `.workspace/<id>/migration/` |
| `convert` | stamps each candidate's binding, drops the frozen analysis lease holder, binds the outbox pending at the freeze to the new generation |
| `verify` | per table: rows, key and row digests; cursors, expiry, review and outbox states, source against candidate |
| `install` | places the candidates, publishes the canonical identity in `fenced` (the switch), leaves the old files read-only |
| `verify-only` | issues a verification grant and checks read, write, hook, incremental capture and review-promote, and the refusals of a normal writer, a late Stop and an old-generation retry, on a disposable copy |
| `cleanup` | removes only the old files and copies the migration recorded; never a `.workspace*` wildcard |
| `activate` | checks every store's binding and mode, revokes the grant, `active` |
| `rollback` | before cleanup starts: restores the state before `prepare` exactly; after it: resumes `verify_only` in the same generation and never restores old copies |

A foreign purpose, another workspace's events, an alias and an unknown hot
journal are refused before anything is written, with the sources and their
sidecars left byte-identical. A failed step is retried only with `--resume`;
a migration whose identity has another owner is refused. The analysis timer
is stopped before `prepare` and reinstalled with
`session_analysis.py install-timer` after `activate`, because its unit names
the store folder it was installed for.

An active canonical layout moves to the next generation with the same tool
and its own steps. `activate` deletes the owner token, so the live identity
keeps the fingerprint of a token nobody holds; `rotate-prepare` re-owns it only
under the identity's exclusive lock, with a recorded `--reason` and the
operator's explicit confirmation in `HY_HOME_ROTATE_CONFIRM`, whose value
binds the identity's `workspace_id`, `generation` and owner fingerprint
(`<workspace_id>:<generation>:<owner fingerprint>`); a legacy, partial or
non-`active` identity is `STATE_DISALLOWED`. The owner first stops the
analysis timer, every `work_dispatch.py` run and native dispatch child, then
runs from the main checkout:

```bash
python3 scripts/operations/memory_layout_migrate.py rotate-prepare --workspace <root> --request <id> --reason "<why>"
# stop: the CONFIRM_REQUIRED receipt names the value; check it against identity.json
HY_HOME_ROTATE_CONFIRM='<value>' python3 scripts/operations/memory_layout_migrate.py rotate-prepare --workspace <root> --request <id> --reason "<why>"
python3 scripts/operations/memory_layout_migrate.py rotate-restamp --workspace <root> --request <id>
python3 scripts/operations/memory_layout_migrate.py verify-only --workspace <root> --request <id>
# stop: read the checks; on any failure run rollback, never activate
python3 scripts/operations/memory_layout_migrate.py activate --workspace <root> --request <id>
```

| Step | Effect |
| --- | --- |
| `rotate-prepare` | refuses (`BUSY`) while an unexpired dispatch lease or a pending capacity operation exists, before the claim and again after the fence; re-owns the identity under the migration folder's lock, `maintenance`, bounded drain, `fenced`; checks every store's binding and refuses a store with a sidecar; one byte snapshot per store, taken under a SQLite read lock, compared before and after and fsynced, under `.workspace/<id>/migration/snapshot/`; journals the reason, the identity before the claim and generation + 1 |
| `rotate-restamp` | stamps the new generation into each core store (memory, sessions, analysis) and each runtime store (capacity, forecast, dispatch lease), one journalled transaction per store; drops the analysis lease holder and binds the outbox pending at the fence; then publishes the identity at the new generation, still `fenced` |
| `verify-only`, `activate` | as for the migration; `activate` also deletes the owner token and the snapshots, and a rerun with `--resume` after a crash once the identity is `active` only finishes that cleanup |
| `rollback` | before `activate`: restores every store snapshot byte for byte, verifies it and leaves the identity at the previous generation in `fenced` under the rotation's owner; it never reactivates the old admission and is refused (`STATE_DISALLOWED`) once the identity is `active`; after `activate` or `rotate-resume`: `MIGRATION_COMPLETE` |
| `rotate-resume` | after `rollback` only: with `--generation <N>` and `HY_HOME_ROTATE_CONFIRM=<workspace_id>:<N>:<owner fingerprint>` (the refusal names it), checks every store binding against generation N, then `fenced` -> `verify_only` with a new grant -> `active`; deletes the token and the snapshots |

After a failed rotation the owner runs `rollback`, reads its receipt and the
restored stores in `fenced`, and then:

```bash
python3 scripts/operations/memory_layout_migrate.py rotate-resume --workspace <root> --request <id> --generation <N>
# stop: the CONFIRM_REQUIRED receipt names the value for generation N
HY_HOME_ROTATE_CONFIRM='<value>' python3 scripts/operations/memory_layout_migrate.py rotate-resume --workspace <root> --request <id> --generation <N>
```

A cutover that starts the new generation empty adds `--reset-empty` to
`rotate-prepare`, with `--generation <N+1>` and the confirmation
`<workspace_id>:<N>:<owner fingerprint>:reset-empty`; a plain rotation's value
never starts a reset, and the flag is journalled at the claim, so a resumed
step cannot add or drop it. `rotate-prepare` also refuses (`BUSY`) a pending
promotion, a live analysis lease, an unfinished dispatch run or a native claim,
(`WORKSPACE_MISMATCH`) session events of another workspace, and
(`TARGET_COLLISION`) an entry the store layout does not name, each before the
claim and again after the fence. Right after the fence it moves
`logs/degraded.log`, `logs/degraded.log.1`, `runtime/analysis-status.json`, the
dispatch cancel mark and finished dispatch run folders into
`snapshot/moved/`, before a hook the fence refuses can rotate or drop a log;
`rollback` moves them back and never overwrites.
`rotate-restamp` then requires a `fenced` identity (`STATE_DISALLOWED`) and,
inside each store's restamp transaction, deletes that store's content: memory
revisions, provenance and conflicts; session events, sessions and rekey rows;
analysis runs, candidates and promotions; capacity operations and allocations;
forecasts and outcomes (the append-only triggers are recreated in the same
transaction); dispatch leases. Store metadata, `ingest.seq`,
`verified_through` and `user_version` are kept, and `capture_meta.source_cutoff`
records the cutoff: transcript lines stamped before it, or with no readable
zoned time, are not collected again. `activate` first replaces the
verify-only grant with a fresh in-process one, so no external verification
token writes after the check, and moves `capture_meta.source_cutoff` to the
activation time (journalled as `activated_cutoff`), so prompts of the fenced
window are not collected either. It then refuses (`VERIFY_MISMATCH`, with the
counts and any unknown entry) while any content remains, deletes nothing then,
and checks that cutoff; a degraded log or rotated log that holds at least one
and only `gate_refused` lines stamped at or after the claim moves into the
snapshot first, so the new generation does not read hooks refused while it was
fenced.

A crash during `rotate-restamp` is resumed with `--resume`. A store stamped
before its record is recognised by its generation; a hot journal left by an
interrupted re-stamp transaction is rolled back by SQLite and accepted only if
the store then equals its snapshot (otherwise `RECOVERY_REQUIRED`); any other
store that changed after the fence stops the step (`BUSY`). `rollback`
removes such a journal only after the restored store is verified against its
snapshot and fails while one is left. The journal stays after `rollback` and
`rotate-resume` as the audit of the reason, the owner before the claim, the
generations and the times. A `work_dispatch.py` run keeps the lease store's
admission from its start, so after `activate` its lease writes, like any write
or late event admitted in the old generation, are refused with
`STALE_GENERATION`. Reinstall the analysis timer afterwards.

#### 중단 조건(Stop Conditions)

- A store created before schema 3 refuses writes (`MEMORY_MIGRATION_REQUIRED`) and keeps serving reads; pause writes from every worktree and provider before the one-time migration ([Record meaning, baselines and selective deletion](#record-meaning-baselines-and-selective-deletion)).
- A store left with a hot journal is never opened read-write (`STORE_RECOVERY_REQUIRED`): stop its writers before `recover`; a store holding a table of another purpose is refused and left byte-for-byte intact ([Providers, handoff and store purpose](#providers-handoff-and-store-purpose)).
- During a migration or rotation, stop at each `CONFIRM_REQUIRED` receipt and check its value, and on any failed check run `rollback`, never `activate` ([Store layout and migration](#store-layout-and-migration)).

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

- [Harness maintenance](0001-harness-maintenance.md)
- [Environment onboarding](../05.environment/0001-onboarding.md)
- [RUN-0021 Backup and Restore](../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)
- [Environment constraints](../../../.agents/governance/environment-constraints.md)
- [Session observability](0002-session-observability.md)

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
