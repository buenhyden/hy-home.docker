---
title: "A13 Accept Task for Package 6.1.0"
version: "0.1.2"
type: "sdlc/task"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0072"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-15"
---

# A13 Accept Task for Package 6.1.0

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

Own AC-0082 and W81 in the [Spec](../spec.md) and [Plan](../plan.md): step 15 of 16 (`docker/A13-ACCEPT`) of package 6.1.0. This step compiles the final readiness state and the P17_READY verdict. It does not run P17 and changes no code, remote ref, protection, release, store, timer or document number.

##### Inputs and Authority

- The package's A13 prompt (sections 4-6), the P17 prompt (read only, for the hand-off) and `dependencies/decisions.md`.
- Later owner decisions:
  - Q11: the Docker Wiki obligation is `NOT_SELECTED`; the R2 memory-export removal is still required before P17.
  - Q13: Codex native observation is `DEFERRED` while the subscription is ended.
  - `docs/00.workspace` takes `NNNN-kebab-case` names at P17.
  - The R2 removal criterion is that no snapshot references the export.
  - The A05 `refs/replace` view mismatch is an accepted risk.
- Records read, not redone: [TSK-0055](tsk-0055-d-accept.md), [TSK-0057](tsk-0057-a01-reconcile-610.md) to [TSK-0071](tsk-0071-a12-prepare-cutover-610.md), and the A12 `plan.json` and README.

#### Execution Log

##### Work Performed

###### Readiness state

`.workspace/governance-v6-cutover/final-readiness.json` (ignored) is the single state owner. `plan.json` gained one `final_readiness` reference; `executable`, `writer_fence_active`, `mutation_allowed` and `p17_ready` stay false.

- **Candidate:** `main` `786e7e4d7898f7c14b39872be8be480bde125a82`, tree `8d7ebc4e7d493f41da5cc1eb37fba81e4c0e368c`. Content digest: SHA-256 `7856ebe5…beed1b` of `git ls-tree -r --full-tree 786e7e4d7`. The A12 plan observed `70dec9082`; main has since merged PR #1699 (phase 2) and PR #1700 (`STALE_GENERATION`).
- **Remote refs:** a read-only `ls-remote` shows the same 10 managed refs as the A12 plan (9 heads, tag `0.0.1` at `cb1343c8`). Open PRs are still #1683, #1684, #1685 and drafts #1594 and #1606. These are observations. P17 re-reads every expected old OID at the freeze.
- **Completed exclusions:** EX-D40-01 to EX-D40-19 from the package's `completed-exclusions.json`, each at its recorded scope only. Basic Docker acceptance (TSK-0055) keeps its own scope. Its carried pending criteria are not Wiki app acceptance and are not new A-scope blockers.

###### Per-step acceptance

- **A01** (TSK-0057, AC-0067): checks E01-E04; open: -; owner acceptance pending.
- **A02** (TSK-0058, AC-0068): checks E01-E04; open: promotion follow-ups (POL-0073 SHAs and others), non-blocking; owner acceptance pending.
- **A02A** (TSK-0059, AC-0069): checks E01-E04; open: -; owner acceptance pending.
- **A02B** (TSK-0060, AC-0070): checks E01-E04; open: -; owner acceptance pending.
- **A03** (TSK-0061, AC-0071): checks E01-E04; open: Antigravity procedure `NOT_RUN`; Codex `DEFERRED`; owner acceptance pending.
- **A04** (TSK-0062, AC-0072): checks E01-E04; open: owner review of R76/R82/R83; owner acceptance pending.
- **A04A** (TSK-0063, AC-0073): checks E01-E05; open: -; owner acceptance pending.
- **A05** (TSK-0064, AC-0074): checks E01-E11; open: E05 Antigravity `NOT_RUN`; owner acceptance pending.
- **A06** (TSK-0065, AC-0075): checks E01-E13; open: E09 Claude refusal `NOT_RUN`; E10 Antigravity `NOT_RUN`; E11 Codex `DEFERRED`; owner acceptance pending.
- **A07** (TSK-0066, AC-0076): checks E01-E10; open: E09 Antigravity `NOT_RUN`; E10 Codex `DEFERRED`; owner acceptance pending.
- **A08** (TSK-0067, AC-0077): checks E01-E13; open: E11 hosted `NOT_RUN` in record; owner acceptance pending.
- **A09** (TSK-0068, AC-0078): checks E01-E13; open: E13 hosted `NOT_RUN` in record; owner acceptance pending.
- **A10** (TSK-0069, AC-0079): checks E01-E17; open: E11 Antigravity `NOT_RUN`; E12 hosted `NOT_RUN` in record; owner acceptance pending.
- **A11** (TSK-0070, AC-0080): checks E01-E12; open: E07 owner R2 run `NOT_RUN`; E09 Wiki `NOT_SELECTED`; E10 hosted `NOT_RUN` in record; owner acceptance pending.
- **A12** (TSK-0071, AC-0081): checks E01-E46; open: E11, E33 hosted `NOT_RUN` in record; A13 independent review FAIL on H1 (E05 here); owner acceptance pending.

No Task records an owner acceptance: every Criterion Decision is `pending` with no `Accepted By`.

###### A12 rehearsal cross-check (A13 section 6)

- **Namespace continuity:** `NOT_RUN`. The map (66 paths, 64 ids), identity-space rebase and profile hand-over were rehearsed. The renumbered link check (E06) fails until Stage 03 retirement runs first, so no passing run exists.
- **Spec 0001 unconsumed:** `NOT_RUN`. The plan states that the next Spec is `0001`, but no rehearsal row checks it. Today no `docs/03.specs/0001-*` package exists and the Registry spec space is at `high_water` 277. EX-D40-19 covers only the earlier old-objects scope.
- **Forbidden inbound 0:** `NOT_RUN`. No rehearsal row runs a direction or inbound check.
- **Durable documents with no temporary dependency 0:** `NOT_RUN`. E06 shows that no durable document gained a link failure, but no temporary-dependency check ran.

The ref, lease, atomic, recovery, protection-restore, generation (G1-G17) and parentless-root load rehearsals passed (TSK-0071 E04, E05, E26, E40).

###### B8 section 6 rehearsal

The rehearsal ran on a disposable clone at `~/.cache/hy-home-a12-rehearsal/b8`. The clone was built from `origin/main` `67d39de26` and never pushed; the final candidate is `33c3fe3f9`. Steps, in order:

1. Drop the 27 retired REQ child spaces and rebase the identity spaces. `operations-subject` and `incident` keep their live numbering because Stage 05 still uses them.
2. Apply the regenerated renumbering map: 66 paths and 64 ids, identical to the A12 map. The link check then reproduced the A12 result of 41 failures.
3. Hand the renamed documents over to the `ws-*`/`product-*` profiles and empty `pre_p17_exceptions`.
4. Retire the 15 Stage 03 packages and reduce Stage 90 to READMEs. 56 links in 5 kept files became plain text, and all 69 `pending_disposition` rows were settled.
5. Give the 17 renamed documents that had no `artifact_id` the id from the map. This is a P17 step that the A12 plan did not list.

Results:

- **(1) Namespace continuity: `FAIL`.** By observation, the 10 renumbered folders run 1..N with matching ids, no duplicates and Registry `high_water`/`next_number` of N/N+1, and no REQ child space is orphaned (E07 PASS). The repository identity check cannot run: `check-document-metadata` stops with exit 2 because `scripts/lib/document_governance/architecture.py` hard-codes the legacy `architecture-description`/`adr` profiles and the `AD-`/`ADR-` ids (E08).
- **(2) Spec 0001 unconsumed: `PASS`.** No `docs/03.specs/0001-*` exists, and the `spec` space is at `high_water` 0, `next_number` 1 with an empty history (E09).
- **(3) Forbidden inbound 0: `FAIL`.** The direction check finds 0 failures (E10). Mode `all` still finds 5 `stage-link-outside-docs` failures (E11). They are the same 5 that fail on `main` today, so the cutover did not cause them: `infra/07-workflow/n8n/workloads/search-tools/README.md` lines 128-129 and `infra/09-platform-ops/project-registration/README.md` lines 59, 158 and 160.
- **(4) No temporary dependency in durable documents: `FAIL`.** No durable Markdown links into `.workspace/`, `_workspace/`, retired Stage 03 or Stage 90 paths, or scratch locations, and the direction check finds no REF-001 or REF-003 failure. Durable text and data still name retired Spec paths (E12):
  - code spans in 5 infra READMEs: OpenBao `consumer-migration`, Airflow `manifest-pipeline` and its `sql/`, the n8n `manifest-outbox-notifier`, and `security-updates`;
  - `evidence_ref` values in 4 infra JSON files: `secret-catalog.json` (196), `integration-handoff.json` (4), `release-lookups.json` (3) and `outbox-contract.json` (2);
  - the frozen hash table in `scripts/lib/document_governance/spec_packages.py` (18);
  - fixtures in 9 test files.

  The `0158-example` and `0001-gateway` paths are illustrations, not dependencies. The hookify pattern `docs/00\.workspace/03\.process/sdlc\.md` is a renumbering leftover that the map rewrite misses.

###### Independent review

A read-only security-auditor reviewed `main` `786e7e4d7` in a context separate from this writer. Its result is FAIL because of H1. It found no blocking defect in the hooks deny, CI trust and selection, the Git ref plan, the native dispatch integrity model, the supply-chain gate or the R2 tool.

- **H1 (HIGH, blocking):** P17 has no reviewed or rehearsed way to rotate the canonical store generation.
  - `memory_layout_migrate.activate` deletes the owner token (around line 972). The live `.workspace/a04a-610/migration/` holds only the lock and the journal.
  - Every `store_state.transition` needs that token (around lines 209-210).
  - The migration tool refuses the canonical layout. `prepare` returns `TARGET_COLLISION` on the existing `identity.json` (`collisions()`, around lines 257-269). `inventory`, `convert` and `install` read legacy paths, and nothing calls `complete_drain`.
  - Runtime stores stamped with generation 1 would become `STALE_GENERATION` after the rotation unless they are re-stamped.
  - `plan.json` `generation.next` assumes both the owner token and the A04A tool.
- **M1 (MEDIUM, open: fix or accept):** the capacity, forecast and dispatch-lease stores open raw `sqlite3` and do not re-check admission at commit (`memory_capacity.py` around lines 163 and 187-190; `store_identity.open_store` around line 199).
- **M2 (MEDIUM, open: fix or accept):** `work_dispatch` `_dirty` does not neutralize the default `core.excludesFile`, and it digests ignored directories only as `dir`. A child could therefore plant code that the integration checks run. Fix: `-c core.excludesFile=/dev/null`, digest loadable ignored directories or check from a clean worktree, and run `python -B`.
- **L1 (LOW, fixed in `plan.json` by this step):** the old-generation refusal code is now `STALE_GENERATION` (since `9da4e24e8`). The phase-2 blocker is removed because it merged in #1699. The observed head is now `786e7e4d7`, and the other managed ref OIDs are unchanged.
- **L2 (LOW):** the install step has a crash window, and the journal save has no fsync.
- **L3 (LOW):** `Admitted._guard` keys on the first SQL word.
- **L4 (LOW, P17 procedure):** the writer freeze in GitHub governance 4.2 must also forbid merging PRs through the UI or the API during the freeze.
- **L5 (LOW, long-term):** `_frozen_history` has a 4096-commit bound.
- **L6 (LOW):** the gate trusts the declared `update_type`, and PRs opened before the owner-run gate may lack a timestamp.
- **L7 and L8 (LOW):** hook pre-dispatch exit 1 and the Antigravity `hooks.json` shape need native observation.

###### P17-only rebinding

These items come from TSK-0070 class b and TSK-0071, and P17 does them on the new root:

- The `ci_gate_runner` push base fails once on the old `before`.
- R45 `reference-adoption.json` rows.
- A release version above `0.0.1`.
- The Storybook image tag `9cf34727`: build, verify and re-point.
- The OpenBao `P01_APPROVED_COMMIT` and renderer issuer re-install.
- The Wiki consumer revision re-pin before a later collection.
- A graphify rebuild.
- The `plan.json` `p17_fill_values`.

The reset push and the protection exception are owner-run. The writer freeze also forbids merging PRs through the UI or the API (L4).

##### Blockers and Decisions

- **Verdict:** `P17_READY=false`.
- **Not blockers:** Codex native observation (`DEFERRED`, Q13), the Docker Wiki (`NOT_SELECTED`, Q11), hosted-check record gaps, the TSK-0055 carried criteria and review findings M1, M2 and L2-L8 (open, fix or accept).
- **Questions:** none asked.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0082 | W81 | review | TSK-0055, TSK-0057 to TSK-0071 Criterion Decisions and Remaining Conditions | file reads | - | - | PASS | 15 criteria pending, none accepted; blockers listed above | true | - |
| E02 | AC-0082 | W81 | observation | Candidate and remote refs | git 2.43.0, `gh pr list` read-only | `git rev-parse 786e7e4d7 786e7e4d7^{tree}`; `git ls-tree -r --full-tree 786e7e4d7` piped to `sha256sum`; `git ls-remote --heads --tags origin` | 0 | PASS | 10 managed refs unchanged in name; 5 open PRs | true | - |
| E03 | AC-0082 | W81 | automated | `final-readiness.json`, `plan.json` | python json | `python3 -m json.tool` on both | 0 | PASS | valid; plan flags still false | true | - |
| E04 | AC-0082 | W81 | review | A12 rehearsal against A13 section 6 | TSK-0071 reading | - | - | NOT_RUN | 4 of 4 items not shown by the rehearsal evidence | true | - |
| E05 | AC-0082 | W81 | review | `main` `786e7e4d7`: refs, protection, DB boundary, generation and Git lineage cutover | read-only security-auditor in a separate context (parent-run) | - | - | FAIL | H1 HIGH open (no canonical generation rotation); M1, M2 MEDIUM open; L1 fixed in `plan.json`; L2-L8 recorded under Independent review | true | - |
| E06 | AC-0082 | W81 | automated | Changed documents | metadata, links, markdownlint | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `markdownlint-cli2` | 0 | PASS | recorded at commit | true | - |
| E07 | AC-0082 | W81 | observation | B8 candidate `33c3fe3f9`: 10 renumbered folders and the Registry `identity_spaces` | rehearsal helper `b8-namespace.py`, read-only | `python3 b8-namespace.py .` | 0 | PASS | contiguous 1..N, ids match names, no duplicates, `high_water`/`next_number` N/N+1, no orphan REQ child space | true | - |
| E08 | AC-0082 | W81 | automated | B8 candidate `33c3fe3f9` | metadata validator, unpatched | `check-document-metadata.py --mode check-active`; `--mode check-contracts --history-scope full` | 2 | FAIL | `configuration-error: Stage 99 architecture profile is not canonical: architecture-description`; `architecture.py` hard-codes the legacy profiles and `AD-`/`ADR-` ids | true | - |
| E09 | AC-0082 | W81 | observation | B8 candidate `33c3fe3f9`: `docs/03.specs`, Registry `spec` space | rehearsal helper `b8-namespace.py` | `python3 b8-namespace.py .` | 0 | PASS | no package left; `spec` space 0/1, empty history | true | - |
| E10 | AC-0082 | W81 | automated | B8 candidate `33c3fe3f9` | document links | `check-document-links.py --mode direction` | 0 | PASS | 791 documents, 7074 links, 0 failures; pending list empty | true | - |
| E11 | AC-0082 | W81 | automated | B8 candidate `33c3fe3f9` | document links | `check-document-links.py --mode all` | 1 | FAIL | 5 `stage-link-outside-docs`, the same 5 as on `main` `67d39de26` (infra READMEs listed above); the 36 renumbering failures are gone | true | - |
| E12 | AC-0082 | W81 | observation | B8 candidate `33c3fe3f9`: durable files outside `docs/02`, `docs/03`, `docs/90`, `docs/98`, `_workspace` | grep | `grep -E` for links into `.workspace/`, `_workspace/`, retired Stage 03/90 paths and scratch locations, and for `docs/03.specs/NNNN-` text | 0 | FAIL | no such link; retired Spec paths remain in 5 infra README code spans, 4 infra JSON files, `spec_packages.py` and 9 test files | true | - |
| E13 | AC-0082 | W81 | automated | Changed documents | metadata, markdownlint, json | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `markdownlint-cli2` on this Task; `python3 -m json.tool` on `final-readiness.json` | 0 | PASS | recorded at commit | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0082 | accept | pending | E01,E02,E03,E04,E05,E06,E07,E08,E09,E10,E11,E12,E13 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

P17_READY is false. Each blocker below names its owner and resume condition:

- **B1 R2 memory-export removal (TSK-0070 E07 `NOT_RUN`):** the owner runs RUN-0021 8.5.1 and records that no snapshot references the export. Owner: `@buenhyden`.
- **B2 Antigravity native observations (TSK-0061 procedure, TSK-0064 E05, TSK-0065 E10, TSK-0066 E09, TSK-0069 E11 `NOT_RUN`):** the owner's Antigravity session records each one. Owner: `@buenhyden`.
- **B3 Managed ref and work dispositions (TSK-0071):** the owner records a merge or an agreed discard for each of the following:
  - PRs #1683, #1684 and #1685.
  - Drafts #1594 and #1606, which conflict in `update-ledger.json`.
  - `refs/recovery/…/0206-storybook-sharing`.

  Owner: `@buenhyden`.
- **B4 GitHub Release `0.0.1` (TSK-0071):** the owner records whether the Release is kept or deleted before tag `0.0.1` is deleted. Owner: `@buenhyden`.
- **B5 Owner acceptance of AC-0067 to AC-0081:** the owner accepts each criterion in its Task. Owner: `@buenhyden`.
- **B6 Review H1, canonical store-generation rotation (E05 FAIL):** resolved — the canonical-rotation tool and procedure merged in PR #1703 (`main` `138de3249`), with implementation, review rounds and the live-copy rehearsal recorded in [TSK-0071](tsk-0071-a12-prepare-cutover-610.md) E47-E62.
- **B7 Claude repository-hook refusal:** resolved — TSK-0065 E09 records the repository dispatcher refusing an out-of-brief native subagent `Edit` (PASS).
- **B8 Section 6 rehearsal items (E04; rehearsal E07-E12):** item 2 passes (E09). Items 1, 3 and 4 remain open:
  - (1) make the metadata validator accept the `product-*` profiles and `PROD-AD-`/`PROD-ADR-` ids (`architecture.py`), and add `artifact_id` insertion for the 17 id-less documents to the P17 steps (E08);
  - (3) move the 5 `stage-link-outside-docs` links in the two infra READMEs to an allowed form (E11);
  - (4) summarize or remove the retired Spec paths in the 5 infra READMEs, the 4 infra JSON files, `spec_packages.py` and the test fixtures (E12);
  - teach the renumbering map rewrite to cover escaped path patterns such as the hookify `docs/00\.workspace/03\.process/sdlc\.md` pattern (E12).

  Then rerun the rehearsal. Owner: the agent, as an A12 follow-up.

When the candidate moves, update only the affected evidence and judge P17_READY again.

#### Handoff

##### Promotion Receipt

The readiness state stays in the ignored `.workspace/governance-v6-cutover/` until P17's last use. No runtime state changed.

##### Next Owner

The agent implements B6 (H1) under a brief naming the migration and store-state code. The owner works through B1 to B5. M1 and M2 are fixed or accepted by the owner. `docker/P17-FINAL-CUTOVER` starts only when `final-readiness.json` reports `p17_ready` true.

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
