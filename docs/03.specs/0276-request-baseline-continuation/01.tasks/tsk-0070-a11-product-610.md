---
title: "A11 Product Task for Package 6.1.0"
version: "0.6.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0070"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-15"
---

# A11 Product Task for Package 6.1.0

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

Own AC-0080 and W79 in the [Spec](../spec.md) and [Plan](../plan.md): step 13 of 16 (`docker/A11-PRODUCT`) of package 6.1.0. Prepare the required R2 memory-export removal for the owner, reconcile the current product owners with Q11, and inventory the own-lineage SHA, tag and provenance consumers for P17. No R2, Docker or GitHub write was performed.

##### Inputs and Authority

The package's A11 prompt (sections 4-6), D12, and the owner decisions Q11 (Docker Wiki obligation `NOT_SELECTED`, the R2 memory-export removal required before P17) and Q13 (Codex native observation deferred). Recorded plan: SPEC-0212 TSK-0082 (W149) and TSK-0095 row 138, carried by [TSK-0057](tsk-0057-a01-reconcile-610.md). Basic Docker acceptance stays with [TSK-0055](tsk-0055-d-accept.md).

#### Execution Log

##### Work Performed

###### R2 memory-export removal, prepared (item 4)

- Export path: `/src/state/exports/agent-memory.sqlite3`, the staging copy the removed daily step wrote (`f27d52561`; RUN-0021 8.5.1). The state set backed up `/src/state`, so every pre-2026-11-18 state snapshot copied to R2 can hold it; the local snapshots and ledger were cleaned in TSK-0082.
- Completion criterion (owner decision after review): no R2 snapshot references the export. Reference removal is enough: R2 prunes never repack (`--max-repack-size 0`), so encrypted export bytes in packs shared with kept data may stay in R2 unreferenced; no repacking prune is planned.
- `offsite.sh memory-export-targets` (read-only): `restic snapshots --json` plus `restic find --json <path>`; one `rewrite <id> <time> <host> <paths>` line per snapshot that references the export, oldest first. Every such snapshot is a `rewrite` target, including an earlier rewrite's original that R2 still holds (`eec729a7`). Each `find` hit must be a full 64-hex ID equal (`==`) to one in the listing; an empty, short, upper-case or unknown ID, a non-list or unreadable output, or a failed listing refuses with exit 65 and no write. Last line: `memory-export targets: <N> sha256=<sha256 of the list>`. The tool does not verify R2 upload times (lock state); the owner judges them at the stop point.
- `offsite.sh memory-export-rewrite` (destructive): re-lists, refuses with exit 64 and no write unless `HYHOME_REWRITE_CONFIRM` equals the SHA-256 of the current list, then `restic rewrite --forget --exclude <path> <IDs>`, `restic prune --max-repack-size 0`, `restic check`; any failure stops there (a failed rewrite never reaches prune), and it ends with exit 65 while any snapshot still references the export. Success ends with exactly `memory-export: no snapshot references /src/state/exports/agent-memory.sqlite3`. Restic 0.20.0 (the pinned image) documents `rewrite --forget` and `--exclude`. `cmd rewrite` is refused like `forget`.
- Review fix: the first version listed a snapshot as `forget` when another snapshot's `original` named it. `restic copy` sets `original` to the local ID, so that match never fires on R2, and when it fires it forgets without proving the other snapshot is a clean equivalent; the branch is removed. IDs were matched by prefix (`startswith`); now exactly.
- The Compose service needs no change (the action is its command argument). The owner procedure, stop points, expected output and rollback note are in [RUN-0021 8.5.1](../../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md); summary below.

Owner procedure (from `infra/09-platform-ops/restic`):

1. `sudo systemctl stop hyhome-backup.timer`; `systemctl is-active hyhome-backup.service` must be `inactive`. Precondition: `index/` is not under an R2 lock rule (RUN-0021 8.5, 2026-11-25), or prune stops.
2. `docker compose --profile backup run --rm --no-deps restic-offsite memory-export-targets`. STOP: the owner checks every ID and time, judges that each is out of the 30-day lock, and approves the printed sha256; stop if a current (post-2026-11-19) product snapshot is listed. The count can be below 30: the 2026-11-24 `forget-prune` removed 30 older snapshots.
3. `docker compose --profile backup run --rm --no-deps -e HYHOME_REWRITE_CONFIRM=<sha256> restic-offsite memory-export-rewrite`; expected `R2 repository size: <before> -> <after> bytes` and last line `memory-export: no snapshot references /src/state/exports/agent-memory.sqlite3`, exit 0. Exit 64: nothing written, repeat from 2. Exit 65: record the remaining lines, repeat from 2. A delete R2 refuses under its lock can make restic retry without exiting (2026-11-25: 735 retries over 1 h 47 min, then a stale exclusive lock): the owner stops the run, runs `restic unlock` once as RUN-0021 8.5 describes, and repeats from 2. Nothing is lost then: prune has not started, and the original and the rewritten copy both remain.
4. `memory-export-targets` again must print `0`, then `restic-offsite check`.
5. `sudo systemctl start hyhome-backup.timer`; record date, approved sha256, count, sizes, `check` and the empty list here.

Rollback: none after `rewrite --forget` and `prune`; the originals and the export references are gone, and shared memory has no restore path.

###### Current product owners (items 1, 2, 5, 7, 8, 9)

| Subject | Observed | Correction made |
| --- | --- | --- |
| Wiki and Basic Docker acceptance (Q11) | RUN-0112 `0112-llm-wiki.md:119` said only that real Wiki acceptance is closed by each owner, without the Docker selection | Added: Docker Wiki obligation `NOT_SELECTED` (2026-12-13, Q11), so Docker basic acceptance and P17 do not wait for it; readiness rows kept for a later selection |
| R2 memory export | RUN-0021 `0021-backup-and-restore.md:715-723` (shared-memory exclusion) said local state snapshots may still hold the export and named TSK-0082 for the run | Local copies cleaned per TSK-0082; R2 copies remain; run via 8.5.1, recorded here |
| R2 memory export | RUN-0021 8.5.1 had a prose plan only | Replaced by the guarded command procedure; Restic README lists the two actions |
| PR1620 reload (07:24 KST) | No current owner under `docs/05.operations` or `docs/00.workspace` still says "not yet reloaded"; `01.guides/07.observability/0040-alloy.md:121` already states 1 h/5 min and the earlier 26 h/30 min | None |
| `docs/00.workspace/03.process/sdlc.md:294-296` | Already: R2 removal required before P17, Docker Wiki `NOT_SELECTED` | None |
| Crawl4AI | No owner claims success; POL-0091-R28 keeps `UNKNOWN_OUTCOME`; the PR1623 504 stays with D-TUNE | None |
| Host naming | Phase 1 (#1614) merged; phase 2 (current operations docs, e.g. `0112-llm-wiki.md:47,66,74` still use B for Windows .22) and phase 3 (other repositories) open | None: kept open; client IDs, principals, IPs and ports unchanged |
| Blog Gateway schema 7, receiver observations, product agent NOT_RUN | Preserved as their own services' evidence; not reused as Wiki acceptance | None |

###### Own-lineage SHA, tag and provenance consumers (item 6)

No LFS (`.gitattributes` text/eol only) and no submodule (`.gitmodules` empty). One tag: `0.0.1` (`cb1343c8`). Class a: keeps working on a new lineage; b: rebind at P17; c: historical only.

| Pin site | Pinned value | Reader | Lineage class | P17 step |
| --- | --- | --- | --- | --- |
| `.github/workflows/*`, `renovate.json5` | external Action SHAs and digests | workflow contract tests | a | none |
| `scripts/validation/ci_gate_runner.py`, `scripts/lib/gate/ci_gate_adapters.py` | push base `github.event.before`, PR merge-base | metadata-base and range gates | b (once) | first push of the new root fails once on an old `before`; re-run after a follow-up push; recreate open PR branches on the new root |
| `scripts/validation/check-candidate-preflight.sh`, `document_governance/{spec_packages,identity_history,metadata/lifecycle}.py` | merge-base with `origin/main` or HEAD at run time | preflight, lifecycle, identity | a | fetch; old-lineage branches fail |
| `docs/99.templates/01.contracts/reference-adoption.json` (R45 rows) | content hashes, `remove_at` P17 | `check-document-links.py --mode direction` | b | settle the rows at P17 |
| `docs/99.templates/registry.json` `predecessor_commit` | absent | `identity_history.py` | a | do not add a pre-reset SHA |
| `scripts/lib/document_governance/lifecycle/contract.py:54-58` | blob `49406580…` | imported, never read | c (latent) | delete or leave; it fails only if read |
| `scripts/operations/release.py`, `.cz.toml` | tags at run time | release workflow, commitizen | b | next version above 0.0.1 (a kept 0.0.1 Release blocks reuse); tags only via `release.py` |
| `labs/storybook/docker-compose.yml:24,53`, `infra/tech-stack.versions.json` | image tag = own commit `9cf34727…` | `storybook_image.py verify` (`git show`) | b | `storybook_image.py build` then `verify`; re-point both files by hand |
| `infra/09-platform-ops/project-registration/wiki-consumer/wiki-consumer.json:53` | `revision c4f88085…` of this repo | `check-wiki-consumer.py` (equality only) | c (b for a live collection) | re-pin before a later Wiki collection |
| `infra/09-platform-ops/security-updates/*.json` `source_revision` | own SHAs (e.g. `4c33d6ce…`) | `ledger_rebind.py` (40-hex format only) | c | optional `scripts/operations/sync-update-ledger.sh` (drifted rows only) |
| `scripts/validation/check-supply-chain-policy.py` | build-context `source_revision` = HEAD | sample-service delivery | a | regenerate artifacts on the new lineage |
| `infra/03-security/openbao/scripts/*` (`P01_APPROVED_COMMIT`, `source_revision`) | commit passed at run time, `rev-parse` verified | maintenance window, installed receipts | b | pick a new CI-passed approved commit; re-run `install-renderer-issuer.sh` before the next window |
| `infra/03-security/openbao/build/build-inputs.json` | upstream OpenBao commit | owned-image build | a | none |
| Hermes deploy scripts, `restic/bin/hyhome-backup.sh`, `k6/quality_run.py`, `dispatch_process.py`, `agent_memory.py` | `origin/main` or HEAD at run time | deploy, backup, quality, dispatch | a | host installs from an old commit are re-installed when next updated |
| Evidence rows, runbook prose (`0103-openbao-renderer-delivery.md:186`, `0009-release-management.md:374-375`), `.agents/knowledge/*` | recorded own SHAs | none | c | none required |
| `graphify-out/GRAPH_REPORT.md` | build commit | BOOTSTRAP-R45 advisory | b (soft) | rebuild on the new HEAD |

P17 rebinding procedure (after A12/A13 accept and the R2 removal is recorded): (1) merge or close open PRs and settle the R45 rows; (2) reset and push the new root, accepting one metadata-base failure and re-running after a follow-up push; (3) `git fetch`, recreate branches from the new `origin/main`, run `check-candidate-preflight.sh`; (4) Storybook build, verify and re-point; (5) new OpenBao `P01_APPROVED_COMMIT` and renderer issuer re-install before its next window; (6) optional ledger sync, Wiki `revision` re-pin, graphify rebuild; (7) choose a version above 0.0.1 before the first release. Steps 2, 4 (re-point), 6 (re-pin) have no existing command. No history was rewritten.

###### R2 forget-prune and stale lock (2026-12-15)

A RUN-0021 8.5 remote forget-prune at 12:19Z (UTC) removed snapshots
`0d182d57` and `fc01ae36` and refused `34361701`, which the bucket object
lock still holds (E15). The stopped run left an exclusive repository lock.
With the owner's approval the parent session cleared it at 12:3xZ:
`restic unlock` printed "successfully removed 1 locks" (locks 1 to 0), and
`restic-offsite check` then reported no errors (E16). The R2 repository went
from 7,087,248,519 to 7,087,247,615 bytes. This is a routine retention round,
not a condition of AC-0080; snapshot `34361701` follows RUN-0021 8.5 when its
lock ends.

###### Closing 2026-12-16

Source: user

On 2026-12-16 the user directed, ahead of P17, that the Stage 03 items that can legitimately be closed are closed; the owner, @buenhyden, accepted the outstanding criteria on 2026-12-15 ("모두 수용"). Every criterion this Task decides is accepted, every Plan pair it holds has a PASS row and no required non-PASS row is unresolved, so it is completed. The open items under Remaining Conditions stay with the owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0070 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0070 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0070 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- R2 removal needs the owner's run against R2; the agent has no R2 authority. Done on 2026-12-15 with the owner's approval (E14): no R2 snapshot references the memory export, nothing was written and `check` found no errors, so this no longer blocks P17.
- Docker Wiki: `NOT_SELECTED` (Q11); no Wiki contract intake or resource was made.
- Codex native observation deferred (Q13). No question was asked.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0080 | W79 | automated | New memory-export tests on main `a87918695` code | unittest, stub restic | `tests.validation.test_restic_offsite_cap` | 1 | FAIL | RED: 6 failures, `unknown action: memory-export-targets` | true | - |
| E02 | AC-0080 | W79 | automated | Branch `feat/a11-product` | unittest, stub restic | `tests.validation.test_restic_offsite_cap` | 0 | PASS | GREEN: 13 tests, 5 Docker rehearsals skipped (opt-in); `test_restic_offsite_artifact` also OK; refusal without, empty, wrong, truncated, upper-case and stale confirmation; exact IDs only, no wildcard or selection flags; listing writes nothing; remaining export exits 65; empty list writes nothing | true | E01 |
| E03 | AC-0080 | W79 | automated | Changed shell | shellcheck, `bash -n`, `sh -n` | `offsite.sh` | 0 | PASS | clean | true | - |
| E04 | AC-0080 | W79 | automated | This branch | unittest, repository `.venv` | `tests.lib.test_surface_ownership`, `tests.validation.test_script_manifest` | 0 | PASS | OK; the combined run with both restic modules: OK (9 opt-in Docker rehearsals skipped) | true | - |
| E05 | AC-0080 | W79 | automated | This branch | manifest, catalog | `check-script-manifest.py`; `check-operations-catalog.py` | 0 | PASS | valid; PASS | true | - |
| E06 | AC-0080 | W79 | automated | Changed documents | metadata, links, markdownlint | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `markdownlint-cli2` | 0 | PASS | 0 violations | true | - |
| E07 | AC-0080 | W79 | observation | R2 repository | owner, RUN-0021 8.5.1 | `memory-export-targets`, `memory-export-rewrite`, `memory-export-targets`, `check` | - | NOT_RUN | Owner run pending; P17 blocked until done | true | - |
| E08 | AC-0080 | W79 | review | Own-lineage consumers | read-only inventory | `git cat-file`, source reads | 0 | PASS | table above; no LFS, no submodule, one tag | true | - |
| E09 | AC-0080 | W79 | review | Docker Wiki obligation | owner decision Q11 | - | - | NOT_RUN | `NOT_SELECTED`: not run by decision | false | - |
| E10 | AC-0080 | W79 | observation | PR #1697 final head `ac3a535b6` | GitHub Actions | hosted candidate checks | 0 | PASS | `candidate-routing`, `candidate-core`, `candidate-documents`, `candidate-quality` passed after the backup-gate test fix; merged as `70dec9082` | true | - |
| E11 | AC-0080 | W79 | automated | Review counterexample tests on `7d9fb49e5` | unittest, stub restic with `original` on every copied snapshot | `tests.validation.test_restic_offsite_cap` | 1 | FAIL | RED: 6 tests, 9 failures with subtests: a snapshot named by another's `original` was listed as `forget`; short, empty, upper-case and unknown `find` IDs were accepted; a `forget` call was made; the success line was `memory-export: none left` | true | - |
| E12 | AC-0080 | W79 | automated | Review fix on `feat/a11-product` | unittest, stub restic | `tests.validation.test_restic_offsite_cap` | 0 | PASS | GREEN: 19 tests, 5 opt-in Docker rehearsals skipped: every referencing snapshot is a `rewrite` target, exact-ID match, failed or invalid `snapshots`/`find` and malformed IDs refuse with no write, a failed rewrite never reaches prune, no `forget` call, a remaining reference exits 65, exact success line; `test_restic_offsite_artifact` also OK | true | E11 |
| E13 | AC-0080 | W79 | observation | R2 repository, 2026-12-15, `main` `586cc375d`; runbook RUN-0021 8.5.1 step 1, owner-approved, run by the parent session | owner approval, RUN-0021 8.5.1, read-only | `memory-export-targets` | 0 | PASS | Printed exactly `memory-export targets: 0 sha256=01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b` (the hash of the empty list): no R2 snapshot references `/src/state/exports/agent-memory.sqlite3`, the completion criterion, so step 2 (`memory-export-rewrite`) had nothing to do. Not observed: the step 4 `check`, the R2 repository size, and the timer stop and start of steps 0 and 5. Does not resolve E07, whose Command also names `check` | true | - |
| E14 | AC-0080 | W79 | observation | R2 repository, 2026-12-15, `main` `29ee1e81d` tree; RUN-0021 8.5.1, run by the parent session with the owner's approval of 2026-12-15 ("b1 r2 승인"); resolves E07 | owner, RUN-0021 8.5.1, `restic-offsite` | `memory-export-targets`, `memory-export-rewrite`, `memory-export-targets`, `check` | 0 | PASS | (a) `memory-export-targets` printed `memory-export targets: 0 sha256=01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b`. (b) `check`: 63 snapshots, 55 packs, read 10.0% of packfiles, `no errors were found`, exit 0. (c) 2026-12-15T11:38:33Z, `HYHOME_REWRITE_CONFIRM=` that SHA-256, `memory-export-rewrite` printed `memory-export: no snapshot references /src/state/exports/agent-memory.sqlite3`, exit 0; with an empty list `infra/09-platform-ops/restic/offsite.sh` prints only this line, so no rewrite, prune or check ran and nothing was written. (d) `memory-export-targets` again: 0, the same SHA-256. The `check` ran before the rewrite; since the rewrite wrote nothing it holds for the state after it. R2 repository size 7087248519 bytes (`hyhome_backup_offsite_repo_bytes` in `hyhome_backup_offsite.prom`, written 2026-12-15 04:05 KST by the last offsite run); the rewrite printed no size line because its list was empty. The backup timer stop and start (steps 0 and 5) were not needed because nothing was written | true | E07 |
| E15 | AC-0080 | W79 | observation | R2 repository, 2026-12-15 12:19Z (UTC); RUN-0021 8.5 | `restic-offsite` | `forget-prune` | - | FAIL | Removed `0d182d57` and `fc01ae36`; refused `34361701` under the bucket object lock; the stopped run left an exclusive lock; exit code not recorded. Routine retention, not an AC-0080 condition | false | - |
| E16 | AC-0080 | W79 | observation | R2 repository, 2026-12-15 12:3xZ (UTC); owner-approved, run by the parent session; follows E15 | `restic-offsite` | `restic unlock`; `check` | - | PASS | "successfully removed 1 locks" (locks 1 to 0); `check` reported no errors; R2 size 7087248519 to 7087247615 bytes; exit codes not recorded. Clears the lock E15 left; `34361701` stays locked, so E15 is not resolved | false | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-12-15 ("b5 수용").

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0080 | accept | accepted | E01,E02,E03,E04,E05,E06,E07,E08,E10,E11,E12,E13,E14 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Owner R2 run (E07): resolved by E14 on 2026-12-15 (0 targets before and after, a no-op rewrite, `check` without errors, R2 size 7087248519 bytes).
- 2026-12-15 forget-prune (E15, E16, optional): the stale lock is cleared and `check` is clean; snapshot `34361701` waits for its object lock under RUN-0021 8.5.
- Host-naming phases 2 and 3; Crawl4AI `UNKNOWN_OUTCOME` with D-TUNE; general-mail stage 2 with its owner.
- Hosted PR checks passed (E10); the owner accepted AC-0080 on 2026-12-15 ("b5 수용"). E09 (Wiki `NOT_SELECTED`, optional, `NOT_RUN`) is not cited by the decision.

#### Handoff

##### Promotion Receipt

RUN-0021 8.5.1 and the Restic README hold the removal procedure; RUN-0112 holds the Wiki selection state. No runtime state changed.

##### Next Owner

The owner's RUN-0021 8.5.1 run is recorded as E14, resolving E07; then A12-PREPARE-CUTOVER, which takes the P17 rebinding procedure above. Existing pending criteria (AC-0077, AC-0078, AC-0079) stay apart from AC-0080.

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
