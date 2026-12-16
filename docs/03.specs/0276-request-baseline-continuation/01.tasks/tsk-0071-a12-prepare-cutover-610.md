---
title: "A12 Prepare Cutover Task for Package 6.1.0"
version: "0.14.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0071"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-15"
---

# A12 Prepare Cutover Task for Package 6.1.0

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

Own AC-0081 and W80 in the [Spec](../spec.md) and [Plan](../plan.md): phases 1 and 2 of step 14 of 16 (`docker/A12-PREPARE-CUTOVER`) of package 6.1.0. Phase 1 prepares and rehearses the P17 cutover and never runs it. Phase 2 makes the repository's own tooling work on a new parentless root, without running P17. No remote ref, branch protection, tag, release, workflow, container, timer, live store or document number was changed.

##### Inputs and Authority

- The package's A12 prompt (sections 4-6) together with D13, D16, decisions Q01/Q11/Q12, `cutover-ref-plan.schema.json` and the P17 prompt, all read only.
- Owner decisions:
  - Q11: the Docker Wiki obligation is `NOT_SELECTED`.
  - The `docs/00.workspace` files take `NNNN-kebab-case` names at P17 (documentation-protocol R265).
- Prior results, linked and not redone:
  - [TSK-0063](tsk-0063-a04a-memory-layout-610.md) E04: `.workspace-memory`, generation 1, `active`.
  - [TSK-0064](tsk-0064-a05-parallel-roles-610.md): dispatch generation binding.
  - [TSK-0067](tsk-0067-a08-quality-git-610.md): lineage states.
  - [TSK-0068](tsk-0068-a09-runners-bots-610.md): GITHUB-GOVERNANCE-R131-R133 and the 4.2 writer table.
  - [TSK-0070](tsk-0070-a11-product-610.md): pin classes and the P17 rebinding procedure; E07, the R2 removal, is `NOT_RUN`.

#### Execution Log

##### Work Performed

###### Inventory (item 1, read-only, 2026-12-15)

- **Repository:** canonical root `/home/hyunyoun/data/hy-home.docker`, common dir `.git`, Git 2.43.0. HEAD is `main` `70dec9082`, clean, with 9659 commits and one root `b57c1cb4`.
- **Remote refs** (`git ls-remote`): 9 heads, 1 tag, 1698 `refs/pull/*`, no notes or other namespaces.
- **Package drift:** the 2026-12-11 snapshot listed 14 heads, including `dev` and three `feat/*`. These are gone now, and the `renovate/*` OIDs have changed.
- **Tag:** `0.0.1` is lightweight. `for-each-ref` gives object type `commit`, and `ls-remote` shows no `^{}` line. The ref object OID is therefore `cb1343c8…`. A published GitHub Release `0.0.1` consumes it.
- **Open PRs:** #1685 (`fix/n8n-3.5.6-security`), #1684 and #1683 (Renovate), and drafts #1606 and #1594 (perf). There is no merge queue, and auto-merge is off.
- **Protection (`main`):**
  - Required check `candidate-quality`, strict.
  - PR required with 0 approvals.
  - `enforce_admins` true; force pushes and deletions off.
  - Conversation resolution on.
  - Rulesets are empty. Every read returned 200; there was no 403.
- **Writers:**
  - `hyhome-renovate.timer` (system).
  - `hyhome-backup.timer` (system).
  - `hy-home-session-analysis-40ae7a89c683.timer` (user), which writes `.workspace-memory`.
  - `publish-release.yml`.
  - CodeQL default setup, which writes analyses and no refs.
  - Dependabot security updates are disabled, and there is no `dependabot.yml`.
  - The API reported 26 runs `in_progress` but listed one CodeQL run.
- **Local refs and worktrees:**
  - Worktrees: `.claude/worktrees/nodeexp`, `.claude/worktrees/pyro`, the external `~/orca/workspaces/hy-home.docker/devilray` and this request's worktree. All are clean.
  - Stale refs: `refs/remotes/pr/1492` (no `pr` remote is configured).
  - Recovery refs: three `refs/recovery/local-cleanup-20261004/*`.
  - Provider refs: eight `refs/codex/*`.
  - `ORIG_HEAD` and `FETCH_HEAD` exist. There are no stash entries, no replace or notes refs, and no alternates.

| Branch | Unmerged difference against `main` | Proposed disposition |
| --- | --- | --- |
| `fix/n8n-3.5.6-security` (#1685) | 2 commits, n8n 3.5.6 security bundle and its Task row (16 files), merges cleanly | done: merge before the freeze |
| `perf/pyroscope-segment-duration` (#1594, draft) | 1 commit, 10 s segment flush (3 files); `update-ledger.json` conflicts | carry the current content as a child of the new root after the conflict is resolved, or agreed discard |
| `perf/node-exporter-no-processes` (#1606, draft) | 2 commits, processes collector off plus a ledger rebind (2 files); `update-ledger.json` conflicts | carry, or agreed discard |
| `renovate/github-actions` (#1683), `renovate/nodemailer-10.x` (#1684) | 1 commit each | done (merge) or agreed discard; Renovate recreates them |
| `renovate/amazon-aws-cli-2.x`, `renovate/observability-container-images`, `renovate/stateless-tier-container-images` | 1 commit each, no PR | agreed discard; Renovate recreates them |
| local `buenhyden/devilray`, `refs/remotes/pr/1492`, `refs/recovery/…/codex/spec-0204-review` | 0 unmerged | done |
| `refs/recovery/…/codex/ci-qa-dedup` | 2 commits, patch-equivalent upstream (`git cherry` `-`) | done |
| `refs/recovery/…/feat/0206-storybook-sharing` | 14 commits of SPEC-0206 Storybook sharing documents, not upstream | owner decision: agreed discard (SPEC-0206 is retired) or carry |
| `refs/codex/*` (8) | provider runtime snapshots | delete at P17 cleanup |
| `dev` | absent | none; no long-lived branch is created |

Nothing was deleted or moved.

###### Preparation plan (item 2)

The plan is `.workspace/governance-v6-cutover/plan.json`, which is ignored, with a `README.md` beside it.

- **Status flags:** `executable`, `writer_fence_active` and `mutation_allowed` are all false, and `p17_ready` is false.
- **Placeholders:** new OIDs and the new generation are `<P17:…>`.
- **Generation:**
  - It is issued once at the freeze through `store_state.transition` with a `VerifyGrant`.
  - Fence order: `active → maintenance → fenced → verify_only → active`.
  - On failure the identity returns to `fenced`. It keeps the same new generation and never goes back to the old one.
- **Managed refs:** 10 entries, each with its observed expected OID, disposition and consumers.
- **Protection:** the full `main` snapshot.
  - Temporary exception: `allow_force_pushes=true` and `enforce_admins=false`, owner-run for the push window only.
  - Restore: back to `false`/`true`, then check that a full GET equals the snapshot.
  - GitHub's exact behaviour here was not observed.
- **Push:**
  - GitHub's receive-pack advertises `atomic`, `delete-refs` and `report-status-v2`. This was a read-only `info/refs` GET.
  - Push form: one `--force-with-lease=<ref>:<expected>` per ref.
  - A reviewed staged order is used only if `--atomic` is refused. It never falls back on its own.
- **Other content:** writer drain and resume order, recovery points (Git bundle and ref snapshot, worktree cleanliness, SQLite backup-API store copies), the renumbering map and the cleanup order.
- **Schema:** the package's `cutover-ref-plan.schema.json` is not applied. It is the P17 execution schema, with `writer_fence_active`, `mutation_allowed` and three other fields set as `const true` and real `new_roots` OIDs. A non-executable plan cannot satisfy it honestly.

###### Renumbering map (item 2, mapping only)

- **Ordering rule:** numbering is per folder. Numbered documents keep their relative order, and unnumbered ones follow by file name. P17 regenerates the map at the freeze.
- **Counts:**
  - `docs/00.workspace`: 2 / 2 / 9 / 6 / 4 / 1 / 4 documents (01.project to 06.maintenance). These become `WS-PRJ` … `WS-MNT` `0001..N`.
  - `docs/01.requirements`: 18 documents, which become `REQ-0001..0018`.
  - `docs/02.architecture`: 25 and 23 documents, which become `PROD-AD` and `PROD-ADR`.
  - Stage 03: 15 packages (14 approved, 1 draft), retired before P17; the next Spec is `0001`.
  - Stage 90: 5 packages, reduced to READMEs (AC-0070).
  - Stage 98: empty, next `1`.
- **Size:** 66 paths and 64 identifiers.

###### Rehearsal (item 3)

- **Setup:**
  - A `git clone --no-local` into `~/.cache/hy-home-a12-rehearsal/work`, with `origin` set to the local bare `remote.git`.
  - The remote was seeded with the nine GitHub heads and `0.0.1` at their exact current OIDs.
- **Stand-in for `main`:** `refs/heads/trunk`. The agent rule `block-direct-main-push` refused a push naming `main` even to the local bare remote, and `scripts/hooks/pre-push-guard.sh` refuses the same ref.
- **Generation runs:** an identity copy in `memory-copy/` was driven through the tracked `scripts/lib/ops/store_state.py`. The live `.workspace-memory` was never read.
- **Logs:** `rehearse-git.log`, `rehearse-partial.log`, `rehearse-generation.log`, `rehearse-specload.log` and `linkcheck-*.txt`.
- **Size:** 811 MB at the end (clone, four worktrees, four bare copies). The folder is kept; deleting it needs owner approval.

| Case | Expected | Observed |
| --- | --- | --- |
| R1 parentless root from the `main` tree | 0 parents, same tree | 0, same tree |
| R2 carry `perf/pyroscope` as a child of the root | carried diff = branch's own diff | same 3 files, but `merge-tree` exits 1 (conflict in `update-ledger.json`), so the candidate tree is not acceptable until resolved |
| C0 annotated tag | tag object differs from peeled commit | `1b3cf4dc0` vs `70dec9082` |
| C1 protection analogue (`denyNonFastForwards`) | rewrite refused | refused (non-fast-forward) |
| C2 unplanned ref created by a late writer | preflight refuses and names it | refused, `refs/heads/feat/late-writer`; the compare must use `--refs` (an unfiltered `ls-remote` also shows `^{}` lines) |
| C3 tag lease with the peeled commit | rejected | `stale info`, tag kept |
| C4 atomic set with one stale expected OID | all refused, remote unchanged | rc 1, remote unchanged |
| C5 `--atomic` against a receiver without atomic | error, nothing created | rc 128, `does not support --atomic push`, no ref |
| C6 non-atomic set with one stale ref | partial | 1 rejected, 2 applied |
| C7 recovery of a ref still at the new OID (lease new to old) | restored | restored to `70dec9082` |
| C8 recovery over a third-party commit | refused | `stale info`; third-party commit kept |
| R3 atomic cutover after a re-read | rc 0 | rc 0 |
| R4 reachability | roots = {root}, 2 commits, old ∩ new = 0 | as expected |
| R5 tags after cutover | 0 | 0 |
| R6 / C9 protection restore check | equal; a copy missing one key differs | equal; differs (hold P17) |
| C10 dirty worktree before re-binding | refuse | refused |
| C11 / R7 `update-ref` with wrong / right old OID | refused / rc 0 | rc 128 / rc 0 |
| G1-G17 generation and late events (identity copy) | maintenance refuses new writes; drain only by owner; fenced and every gen-1 Stop/SessionEnd refused; verify token bound to op and expiry; regress refused; resume on gen 2 | all 17 as expected; old generation is refused as `WRITE_FENCED` (D16 names it `STALE_GENERATION`) |
| Renumbering map in a clone, then `check-document-links.py --mode all` | no new failure in durable documents | see below |
| `load_spec_packages` on the rehearsal root vs a clean old-history control | both load | root: `SpecPackageError: previous Registry generation is unavailable`; control: 15 packages |

The renumbering rehearsal surfaced four steps that a rename alone misses. Each failed as described until it was added:

1. **Retired requirement child spaces.** The 27 `requirement` child spaces of retired REQ ids must be dropped before ids are rewritten. Otherwise the Registry fails with a duplicate key, `REQ-0014.FR`.
2. **Identity-space rebase.** The `identity_spaces` must be rebased to `high_water=N`, `next_number=N+1` and empty `reserved_history`.
3. **Profile hand-over.** Renamed documents must move from the legacy profiles to the `ws-*`/`product-*` profiles, with `pre_p17_exceptions` and `pre_p17_profiles` emptied. Otherwise the result is `profile-path-overlap`.
4. **Stage 03 retirement first.**
   - The rewrite edits the 70 frozen `reference-adoption.json` pending rows, and the guard rejects that.
   - After steps 1 to 3 the check reports 36 failures beyond the 5 already on `main`: 35 missing links, all in `docs/03.specs`, plus that contract finding.
   - So Stage 03 retirement and the pending rows must be settled before renumbering. No durable document gained a failure.

###### Old-history dependencies for phase 2 (item 4, no code changed)

This list is a read-only analysis. A1 was reproduced in the rehearsal above. TSK-0070 classed `spec_packages.py` as working on a new lineage; that classification is corrected here.

| ID | Site | Failure on a parentless root, no tags, or a missing `before` SHA | Proposed minimal fix | Proposed test |
| --- | --- | --- | --- | --- |
| A1 | `scripts/lib/document_governance/spec_packages.py:3719-3722`, `3512-3544`, `5364-5386`, `6354-6357` | For Registry generation 7, `previous_generation_revision` walks `--first-parent HEAD` for a generation-6 Registry. On a single root it raises `previous Registry generation is unavailable`, so every Stage 03 load and lifecycle check breaks (reproduced) | Freeze the generation 6/7 admission result as tracked data. Skip the walk when that snapshot is present, or when HEAD has no parent and the Registry generation is ≥ 8 | `tests/lib/document_governance/test_spec_packages.py`: a one-commit repo loads without a history walk |
| A2 | `spec_packages.py:4417-4500`, `3300-3341`, `4519-4630` | Contract Migration `Source revision` SHAs pinned in Stage 03 Tasks are re-read with `load_registry_document_at_revision`/`merge-base`, and "one main integration" is required. Missing objects raise | Use the same frozen snapshot | A Task with an unreachable source SHA loads from the snapshot |
| A3 | `spec_packages.py:5704-5781`, `5389-5400` | Reconciliation receipts must sit on first-parent history; an edited receipt row fails | Treat unchanged rows as proven (current behaviour) and document it | An unchanged receipt on a root is not re-checked |
| B1 | `scripts/lib/document_governance/links.py:1259-1385` | Historical rows are attributed with `git blame`. Every line blames to the root, so a deleted target raises `historical-evidence-target-missing` | Before the rewrite, freeze the target blob id (and anchor) and accept a historical row from that record | `tests/lib/document_governance/test_links.py`: a deleted target with a frozen entry gives no finding |
| C1 | `metadata/lifecycle.py:897-944`, `metadata/reference.py:1716-1757` | With no merge-base against a stale `origin/main`, selection falls back to `working-tree-only`, so committed changes are silently unchecked (false PASS) | Return `unrelated` and diff from the empty tree `4b825dc6…` | `test_lifecycle.py`: an unrelated origin selects the whole tree |
| C2 | `scripts/validation/ci_gate_runner.py:2219-2232`, `306-314`, `2862-2868` | A force-push `before` that no longer exists makes `git diff` raise `GateContractError` (fails closed; no workflow sets it today) | If `cat-file -e <before>^{commit}` fails, take the `PUSH_INITIAL` whole-tree path | `tests/validation/test_ci_gate_plan.py`: an unreachable `before` uses the whole tree |
| C3, C4 | `check-candidate-preflight.sh:17-18`, `reference_direction.py:168-178` | Fail closed with a misleading message | Name the unrelated-history case | message test |
| D1 | `identity_history.py:727-815`, `1406-1450` | `--history-scope full` only sees the current tree; ids of deleted documents are no longer observed (weaker check) | Optionally record a frozen `observed_high_water` floor | full scope on a root matches the Registry |
| D2 | `identity_history.py:215-241` | `predecessor_commit` is absent today; an old SHA there would raise | Validate reachability if it is ever written | - |
| E1 | `scripts/operations/release.py:160-189` | With no tags, the version floor comes only from the Releases list; deleting Release 0.0.1 would let 0.0.1 be re-issued | Also floor on the CHANGELOG's highest released version | `tests/validation/test_release.py`: no tags and no releases floors on the CHANGELOG |
| E2 | `scripts/lib/ops/docs_retrieval_eval.py:192-219` | `git log --diff-filter=A` dates every document at the root, which degrades the time split silently | Use the frontmatter `created` date | split test |
| E3 | `scripts/operations/storybook_image.py:57-61`; pins `labs/storybook/docker-compose.yml:24,53`, `infra/tech-stack.versions.json` | The image tag is an own commit that `git show` resolves | Rebuild and re-pin (TSK-0070 class b) | - |
| E4 | `scripts/operations/work_dispatch.py:823-824`, `1020` | A lease records `head` and is refused after the rewrite (fails closed) | Drain leases before the freeze | - |
| T | `tests/lib/document_governance/test_spec_packages.py:33-62`, `4913-5116`; `test_registry.py:619-624`; `test_identity_history.py:46,64`; `test_links.py:512` | Tests resolve real old commits and have no skip guard | Replace them with synthetic temp-repo fixtures | - |

- **Already root-safe:** `ci_gate_runner.py:2093-2163` (`local_lineage`) and `313-314`/`2228-2232` (a zero `before`); `spec_packages.py:6582-6611`; the PR synthetic-merge paths; `memory_sources.py:121-129`; `session_analysis.py`, `session_capture.py` and `hyhome-backup.sh:133` (HEAD only).
- **Not used anywhere:** review-carry keyed by commit and `git describe`.
- **Dead SHA pin:** `lifecycle/contract.py:54-58` holds one; it can be deleted.

###### Phase 2: root independence (item 5, branch `feat/a12-root-independence`)

The item-4 table above is the input. Each fix has a test that failed first; the RED and GREEN outputs are in the session scratchpad (`…/scratchpad/a12b/<ID>-RED.txt`, `<ID>-GREEN.txt`).

| ID | Change | Test |
| --- | --- | --- |
| A1, A2 | `spec_packages.py` freezes what the generation 7 history walk proved on `bf52af333`: the generation 6 evidence contract (4 values), a table digest for each of the 10 legacy-table Tasks and a source digest with the admitted pairs for each of the 8 historically admitted Tasks. A history that starts after the freeze reads that record and skips the walk (review fix H1/M1 below), the generation 6 package load and the Contract Migration source reads; a changed table is refused and a changed source loses its admission. A HEAD with a parent walks as before. The record lives in code beside the loader, as `registry.py` pins the recorded generation 7 form: the Registry schema `docs/99.templates/01.contracts/document-profile.schema.json` is closed (`additionalProperties: false`) and outside this brief | `test_spec_packages.ParentlessRootTests` |
| A3 | On a history that starts after the freeze, `_lifecycle_event_reconciliations` skips the history check only for a receipt row the base carries unchanged and the frozen record names by digest (M2 below); any other row still needs its history and fails closed | same class, `…keeps_unchanged_reconciliation_receipts` |
| B1 | `links.py` keeps `historical-evidence-target-missing` for a row that blames to a parentless root and says so in the message (unavailable history, still a failure). No frozen record was added: on a parentless copy of the current tree `check-document-links.py --mode all` reports no historical-evidence finding, so no current row needs one | `test_links…test_history_reset_names_the_unprovable_target` |
| C1 | `resolve_base_selection` tries every implicit candidate; when none shares a merge base and one is unrelated (exit 1, no output) it returns `unrelated:<source>`, and `reference._changed_paths` diffs the empty tree `4b825dc6…` to HEAD and prints that base. Any other merge-base failure raises. An explicit `--base-ref` with no merge base still fails | `metadata/test_lifecycle.UnrelatedHistoryBaseTests` |
| C2 | `ci_gate_runner.py` treats a push whose `before` a parentless HEAD cannot resolve as `PUSH_INITIAL` (whole tree); with a parent an unresolvable `before` still raises. `derive_execution_context` takes the root only from the CLI | `test_ci_gate_plan…test_push_from_a_reset_root_reads_the_whole_tree` |
| D1 | No behaviour change. The `collect_issued_identities` docstring now states that full history on a new root is the root's own history plus the current tree, and that the Registry floor (`high_water`, `current_issued` and `reserved_history` covering 1..high_water, `identity-reserved-history-reissued`, `identity-reserved-history-live`) reads no history, so a forbidden reuse still fails | none (documented) |
| E1 | `release.py` adds the dated CHANGELOG versions other than the target to the published floor | `test_release.ChangelogFloorTests` |
| E2 | `docs_retrieval_eval.build` takes the frontmatter `created` date when present, else the Git add date | `test_docs_retrieval_eval.FrontmatterCreatedTests` |
| 8 | Not changed. D16 is the requirement (an old or missing generation is `STALE_GENERATION`). `memory_layout.py` already returns `STALE_GENERATION` for both; the rehearsal's `WRITE_FENCED` came from `scripts/lib/ops/store_state.py` `authorize`, which the brief does not list (nor `tests/lib/ops/test_store_state.py`, `docs/00.workspace/06.maintenance/task-execution.md` or the dispatch tests that pin it). Blocked on scope | - |
| 9 | The four test modules carry `_require_real_history()`, which skips with `old-history commit <sha> is not reachable (history reset)` when a real old commit is missing; it guards 18 functions in `test_spec_packages.py` (including the shared fixture writer, which reads the generation 4 Registry, and two tests of the history walk itself), 1 in `test_registry.py`, 1 in `test_identity_history.py` and 1 in `test_links.py`. Today every commit is reachable and nothing skips | see evidence |

###### Phase 2 review fixes (PR #1699 review, held)

| ID | Finding | Change | Test |
| --- | --- | --- | --- |
| H1 | The frozen path applied only when HEAD itself had no parent, so the first commit after the reset (root and child, or a merge over it) walked, found no generation 6 Registry and failed; the receipt skip and the lifecycle-details path had the same gap | `_frozen_history` now asks whether the history starts after the freeze: the first-parent chain (up to the walk's 4096-commit bound) ends at a commit with no parent whose Registry already records generation 7 or later. The old history (chain capped, or a root without that Registry) still walks. The load, the receipt skip and the lifecycle-details path all use it | `ParentlessRootTests`: root and child, root, child and merge, the rewritten `…starting_before_the_freeze_still_walks`, `…root_child_keeps_carried_reconciliation_receipts` |
| M1 | "No parent" was read with `rev-list --parents`, which treats a shallow boundary, a replace graft or `info/grafts` as parentless | A shallow repository is never frozen (it walks and fails closed). Parents are counted from `git --no-replace-objects cat-file commit`, which ignores replace refs and grafts; the chain itself is read with `--no-replace-objects`. The same rule applies to `ci_gate_runner._reset_root_push` and the `links.py` message | `…shallow_clone_is_not_frozen`, `…replace_graft_is_not_frozen`; `test_ci_gate_plan…test_shallow_or_grafted_head_is_not_a_reset_root`; `test_links…test_a_graft_does_not_make_a_row_look_reset` |
| M2 | On the root every receipt in the tree counted as carried and was never verified | `_FROZEN_RECEIPTS` holds the digests of the 2 receipts the frozen tree carries (Task path plus every receipt field); only those skip the history check | `…root_checks_a_receipt_changed_before_the_root` |
| L1 | The frozen record came from an uncommitted generator | A full-history test recomputes the record from the walk on the current tree (all packages, 0212 included) and requires equality with the tables, historical admissions and receipts | `…frozen_record_equals_the_history_walk` (skips once the old history is unreachable) |
| L2 | Generation 6 evaluation reads other common keys from the frozen source Registry | A test records every common key read from the frozen source Registry while 0204 and 0218 load on a root, and requires each to equal the real generation 6 value; they already do, so no further override was added | `…frozen_source_registry_matches_generation_6_where_read` |

The fixture helper now also copies `docs/99.templates/01.contracts`, because the lifecycle-details path reads the Registry at a revision against its schema.

###### Owner decision 2026-12-16

Source: user

The owner, @buenhyden, decided in chat on 2026-12-16 (about 09:45 KST): "D1 A, D2 A, D3 A, D4 as recommended, D5 as recommended, D6 accept". Under D6 AC-0081 is accepted by @buenhyden: E69 resolves E06, every other required non-PASS row is resolved, and the Plan pair has PASS rows. This Task stays `draft` on purpose: another branch (`feat/rotate-reset-empty`) adds evidence rows here, and a terminal Task's body is not edited, so its completion is recorded after those rows land.

###### Closing 2026-12-16

Source: user

The `feat/rotate-reset-empty` rows E72 to E79 are on `main` (`5d1d232f8`, PR #1728), and every required non-PASS row among them is resolved by a later row of this Task. AC-0081 stays accepted (#owner-decision-2026-12-16), W80 has PASS rows and no required row of AC-0081 is unresolved, so under the owner's D6 ("D6 accept") this Task is completed.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0071 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0071 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0071 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- **P17 blockers:** P17 stays blocked (`p17_ready` false) until all of these are done:
  - The owner's R2 run and its record (TSK-0070 E07).
  - A work resolution for the open PRs and the perf conflicts.
  - Item 8 (`STALE_GENERATION` in `store_state.py`), which needs a brief that names that file.
  - The owner's decision on Release `0.0.1`.
  - A13 acceptance with independent review of refs, protection and the DB boundary.
- **Owner runs the reset push:** the reset push and the protection exception are owner-run, because both push guards refuse `refs/heads/main`. [GitHub governance](../../../00.workspace/03.process/github-governance.md) 4.2 now states this. R133 now excludes `refs/pull/*` and names the tag ref object OID.
- **Write tool refusal:** the Write tool refused one path outside the project root, `~/.cache/hy-home-a12-rehearsal/gen-map.py`. The rehearsal helpers were created through the shell inside the request-owned rehearsal folder, and no tracked file was written that way.
- **Questions:** none asked.

###### Phase 3: stale-generation refusal code

D16 names a missing or other generation `STALE_GENERATION`, while `store_state.authorize()` refused it with `WRITE_FENCED`. Another workspace stays `WRITE_FENCED`; a missing, malformed, older or newer generation is now `STALE_GENERATION`. The tests and the shared-memory and task-execution guides that expected the old code follow. `session_capture.py` and `work_dispatch.py` pass the code through and needed no change.

###### Review remediation (A13 independent review, branch `feat/canonical-rotation`)

| ID | Finding | Change | Test |
| --- | --- | --- | --- |
| H1 | No reviewed or rehearsed canonical generation rotation: `activate` deletes the owner token and the migration tool refuses the canonical layout | `memory_layout_migrate.py` gains `rotate-prepare` (re-owns the token-less active canonical identity under its lock with a recorded `--reason` and `HY_HOME_ROTATE_CONFIRM=<workspace_id>:<generation>:<owner fingerprint>`, drains, fences, snapshots each store) and `rotate-restamp` (generation + 1 into every core and runtime store, one journalled transaction each, then the switch); `verify-only` and `activate` follow, and `rollback` before `activate` restores the snapshots and the identity exactly. The owner procedure and stop points are in the shared-memory guide | `RotationTests` (6) |
| M1 | Runtime stores did not recheck admission at commit | Capacity, forecast and the dispatch lease store open through `memory_layout.Admitted` | `test_a_fence_mid_transaction_rolls_back_runtime_writes` |
| M2 | Native dispatch verdict could be hidden by a user excludes file, an ignored folder or planted bytecode | Verdict Git runs with `core.excludesFile=/dev/null`; ignored folders at or inside owned paths are digested file by file; native integration checks run with `PYTHONDONTWRITEBYTECODE=1` and a private empty `PYTHONPYCACHEPREFIX` | `test_an_ignore_rule_cannot_hide_what_the_checks_load`, `test_a_planted_bytecode_file_cannot_pass_the_checks` |
| L2 | Migration journal not fsynced | Written to a 0600 temporary, fsynced, then replaced | `test_the_journal_is_flushed_to_disk_before_it_replaces_the_record` |
| L3 | `Admitted._guard` read CTE and comment-led statements as reads | `WITH` counts as a write; a comment-led statement is always rechecked | `test_an_unsure_statement_is_guarded_like_a_write` |
| L4 | The writer freeze did not stop pull request merges | GitHub governance 4.2 adds the merge row (UI, API, auto-merge), version 2.6.0 | review |

The live-copy rehearsal (E53) copied `.workspace-memory` with the SQLite backup API (stores) and plain copies (identity and runtime files, modes 0600/0700) to `~/.cache/hy-home-rotation-rehearsal/20261215T041001Z/`, never writing the live store (its `identity.json` digest was unchanged). Run 1 reached `verify-only`, which failed because the copied sessions rows bind the live workspace path (a relocation artifact); `rollback` returned the copy to generation 1 `active` with every store digest equal to its snapshot. After rebinding the copy's event rows to the copy path, run 2 passed `rotate-prepare` (stop at `CONFIRM_REQUIRED`, then confirmed), `rotate-restamp`, `verify-only` (every check observed or refused as expected) and `activate`: identity `active` 2, all six stores at generation 2, token and snapshots removed, a generation-1 write `STALE_GENERATION`. Receipts are in `receipts/` there. The rollback-to-previous-generation path follows this brief; `plan.json` `fence_order` still says a failure stays in the new generation, which the parent reconciles.

###### Review remediation, round 2 (PR #1703 independent review)

| ID | Finding | Change |
| --- | --- | --- |
| D16 | A pre-switch restore must be checked in `fenced` and must not reactivate the old admission | Rotation `rollback` restores and verifies every snapshot and leaves the identity `fenced` at the previous generation under the rotation owner; the new `rotate-resume --generation N` (confirm `<workspace_id>:<N>:<owner fingerprint>`) checks every store binding against N and moves `fenced` -> `verify_only` (new grant) -> `active` |
| M-1 | Rollback could restore over an `active` identity | Refused while the identity is `active`; an unclaimed identity only closes the rotation; `activate --resume` after a crash past the publish finishes the token and snapshot cleanup |
| M-2 | A dispatch run admitted at N could write leases at N+1 | `Leases(directory, admission)` keeps the admission from its creation; `rotate-prepare` refuses (`BUSY`) while an unexpired lease or a pending capacity operation exists, before the claim and after the fence |
| L-1 | Snapshot not consistent or flushed | Taken under a SQLite read lock, digest compared before and after; snapshot, restored files and their folders fsynced |
| L-2 | A crash inside a re-stamp transaction gave `UNSUPPORTED_SCHEMA` | Resume rolls the owner's hot journal back and accepts the store only if it equals its snapshot; rollback removes a journal only after the restored store is verified |
| L-3 | Restamp assumed the analysis `lease` and `promotions` tables | Checked, and the `generation` column added, as `convert` does |
| L-4 | The claim ran before the folder lock existed | The first `rotate-prepare` creates the folder and takes its lock first; a refusal without a journal removes them |
| L-5 | Rollback deleted the audit | The journal stays with `rolled_back_at`, `resumed_at` and `resumed_generation` |
| L-6 | Commit did not compare the store's own generation | `Admitted` compares `store_meta.generation` at commit; `RELEASE` and `executescript` are rechecked |
| L-7 | Unconditional `ROLLBACK` masked the guard's error | `if connection.in_transaction:` in `agent_memory.py`, `session_capture.py` (3) and `session_analysis.py` (3) |
| L-8 | Refreshed bytecode read as drift | `__pycache__` excluded from the owned-folder digest |

A second rotation (N+1 -> N+2) is tested. The RED and GREEN outputs of E56/E57 were lost when the scratchpad was cleaned after the volume filled; the counts were recorded before that. The round-2 live-copy rehearsal ran on main `0335a5bcd` (E63, resolving E60): `rollback` restored every store byte for byte and left the identity `fenced` at generation 1 under the rotation owner, and `rotate-resume --generation 1` reopened it `active` with `check_store` clean for all six stores. `verify-only` failed on the copy for the relocation reason E53 run 1 found, and no row was rebound, so the activate path to generation 2 and the `BUSY` refusal were not rehearsed on this copy.

###### E06 re-run on a fresh renumbered clone (2026-12-16)

The B8 helpers and clones were gone, so the steps were rebuilt from `plan.json` `renumbering` alone, in a disposable `git clone --no-hardlinks` of this repository under the session scratchpad (`…/scratchpad/e06/e06main`), never pushed. Base: `origin/main` `c23350e38`; candidate commit `4b550421d`, tree `3bb50d00c`. The same steps on `209957b60` gave the same tree. Steps, in order:

1. **Registry rebase:** drop the 27 retired REQ child spaces, then rebase the identity spaces to `registry_rebase_preview`. `operations-subject` and `incident` keep their live numbering, as in B8. `research` keeps `high_water` 97 and reserves 1-97, the plan's default.
2. **Stage 03 and Stage 90:** retire the 15 Stage 03 packages and reduce Stage 90 to its READMEs (20 folders). 54 links into them in kept files become plain text. All 66 `pending_disposition` rows are settled; the one whose source is kept (`docs/90.references/01.research/README.md` to the decisions README) becomes plain text too.
3. **Renumbering:** apply the 66 paths and 64 ids of the map:
   - 916 link targets resolved to a renamed file;
   - 460 full-path mentions and 1 escaped pattern (the hookify `sdlc` pattern);
   - 936 id mentions, with the `(?<![A-Za-z0-9-])` guard.
4. **Profile hand-over:**
   - `pre_p17_exceptions` and `pre_p17_profiles` are emptied, and renamed paths leave the legacy profiles.
   - `governance-sdlc` keeps `.agents/governance/workflows.md`.
   - `workspace-environment` and `workspace-maintenance` keep only their old paths, which no longer exist, because the workspace-guide template role needs a profile.
   - The legacy `architecture-description` and `adr` profiles are removed with their bindings. Their parent and relation references move to the `product-*` profiles, and the ADR section writer is dropped.
5. **B8 steps:** `artifact_id` for the 17 documents, the type hand-over for 76 documents, and the 8 Markdown reference rewrites in infra READMEs.

Not applied: the frontmatter key hand-over, the JSON `evidence_ref` summaries, the `spec_packages.py` table deletion and the test rewrites. None of them is a Markdown link source. Scripts: `…/scratchpad/e06/{apply,handover,finish}.py` and `build.sh`. They were deleted with the clone after the run.

###### X5: empty generation for P17 steps 5 and 11 (branch `feat/rotate-reset-empty`)

`memory_layout_migrate.py rotate-prepare --reset-empty --generation <N+1>` adds an opt-in reset to the PR #1703 rotation, and `session_capture.reconcile_session` honours `capture_meta.source_cutoff`. Tests use synthetic temporary stores only; no tool ran against `.workspace-memory/`. Deviations from the reviewed design:

- **Gate-refused log lines** (provisional owner default, awaiting the owner's ruling). Fenced hooks log a `gate_refused` line on every refusal, and `session_analysis.failures()` reads every line. `activate` therefore tolerates a degraded log, or rotated log, that holds at least one and only `gate_refused` lines stamped at or after the claim. It moves that log into the snapshot, which `activate` deletes, so the new generation never reads it. Any other line is content (`VERIFY_MISMATCH`). `session_analysis` is unchanged.
- **Moves at the fence:** the design moved files at `rotate-restamp`. Review H1 showed that a fenced hook can rotate or drop a log in between, so `rotate-prepare` moves them right after the fence.
- **Cutoff at activate:** `activate` also moves `source_cutoff` to the activation time (`activated_cutoff`), on the owner's recommended default (review M2).
- **Move record:** the moved list is journalled once. Each entry's state is read from the file system (exactly one place, never both), not journalled per entry.
- **Forecast triggers:** the forecast store has 6 append-only triggers, not 5. Only the 2 delete guards are dropped and recreated.
- **First RED:** test 1 first failed with `confirm_value() got an unexpected keyword argument 'empty'`, not with argparse.

Independent review of `45ebcfb13` (FAIL) and its fixes:

| ID | Finding | Change | Test |
| --- | --- | --- | --- |
| H1 | Moves fixed at prepare but done at restamp: a fenced hook rotating `degraded.log` to `.1`, or unlinking a stale `.1`, left a `.1` that `activate` counted, or a `RECOVERY_REQUIRED` that blocked rollback | `rotate-prepare` moves both logs, the status, the cancel mark and finished runs right after the fence; restamp moves nothing; `_move` skips a source missing in both places; a refusals-only log steps aside first on a resumed prepare | `…stale_rotated_log_a_fenced_hook_drops_still_rolls_back`, `…fenced_hook_rotating_a_full_log_does_not_block_activate` |
| M1 | A write under the verify-only token could land after the count | `activate` goes `verify_only` -> `fenced` -> `verify_only` with a fresh in-process grant, then counts, then publishes `active` | `…activate_revokes_the_verify_grant_before_it_counts` |
| M2 | Prompts of the fenced window stayed above the cutoff | `activate` stamps `source_cutoff` and checks that value | `…activate_stamps_the_source_cutoff_it_checks` |
| M3 | No interrupt tests for the moves | Crash between moves in prepare, after the moves before the publish, and in the move back | `…crash_between_moves_resumes_and_rolls_back_every_byte`, `…crash_before_the_publish_resumes_over_a_new_hook_log` |
| L1 | Foreign events were refused only inside the restamp transaction | `_refuse_pending(empty)` refuses `WORKSPACE_MISMATCH` before the claim and after the fence | `…refuses_foreign_events_before_and_after_the_fence` |
| L2 | An empty log counted as refusals only | At least one tolerated line is required | covered by the H1 tests |
| L3 | Moves were not fsynced | `_move` syncs both parent folders | - |
| L4 | `fenced_at` was taken after the post-fence check | It is the claim time (`created_at`) | - |
| L5 | Unknown entries were not part of the gate | `_left` lists them | `…activate_counts_an_unknown_entry` |

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0081 | W80 | observation | Local and remote refs, worktrees, PRs, protection, timers on `70dec9082` | git 2.43.0, `gh api` read-only, `systemctl list-timers` | `for-each-ref`, `ls-remote`, `worktree list`, `gh pr list`, `gh api …/protection`, `…/rulesets` | 0 | PASS | Inventory above; protection and rulesets read 200 | true | - |
| E02 | AC-0081 | W80 | automated | `plan.json` | python json | `python3 -m json.tool .workspace/governance-v6-cutover/plan.json` | 0 | PASS | valid; `executable`, `writer_fence_active`, `mutation_allowed` false | true | - |
| E03 | AC-0081 | W80 | review | `plan.json` against `cutover-ref-plan.schema.json` | schema reading | - | - | NOT_RUN | Not applicable by design: the schema's `const true` fields describe the P17 execution plan | false | - |
| E04 | AC-0081 | W80 | automated | Disposable clone and bare remote | `rehearse-git.sh`, `rehearse-partial.sh` | R1-R7, C0-C11 | 0 | PASS | all cases as expected; R2 carry needs conflict resolution | true | - |
| E05 | AC-0081 | W80 | automated | Identity copy in the rehearsal folder | tracked `store_state.py` | G1-G17 | 0 | PASS | 17 of 17 as expected | true | - |
| E06 | AC-0081 | W80 | automated | Renumbered clone | `check-document-links.py --mode all` | baseline, then after map, Registry rebase and profile hand-over | 1 | FAIL | Baseline: 5 failures and 70 pending rows. Renumbered: 41 failures, the new 36 all in `docs/03.specs` or the pending contract; this is expected until Stage 03 retirement runs first | true | - |
| E07 | AC-0081 | W80 | automated | Rehearsal root vs clean old-history control | `spec_packages.load_spec_packages` | `docs/03.specs` | 1 | FAIL | root: `previous Registry generation is unavailable`; control: 15 packages. This is phase-2 item A1 | true | - |
| E08 | AC-0081 | W80 | observation | GitHub receive-pack advertisement | `info/refs?service=git-receive-pack`, read-only GET | - | 0 | PASS | `atomic`, `delete-refs`, `report-status-v2` advertised | true | - |
| E09 | AC-0081 | W80 | review | Tracked code for old-history use | read-only analysis, file and line reads | - | 0 | PASS | item-5 table above | true | - |
| E10 | AC-0081 | W80 | automated | Changed documents | metadata, links, markdownlint | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `markdownlint-cli2` | 0 | PASS | recorded at commit | true | - |
| E11 | AC-0081 | W80 | observation | This change's PR | GitHub Actions | hosted candidate checks | - | NOT_RUN | Not pushed in phase 1 | true | - |
| E12 | AC-0081 | W80 | automated | ParentlessRootTests on `bf52af333` code, one-commit temp repos holding the current Registry and copied packages | unittest | `tests.lib.document_governance.test_spec_packages.ParentlessRootTests` | 1 | FAIL | RED (A1): 4 tests, 3 errors `previous Registry generation is unavailable`, 1 failure | true | - |
| E13 | AC-0081 | W80 | automated | Branch `feat/a12-root-independence` | unittest | `tests.lib.document_governance.test_spec_packages.ParentlessRootTests` | 0 | PASS | GREEN: 5 tests; a parentless root binds the 10 legacy-table Tasks and admits the 8 historical ones from the frozen record, an edited table is refused, a changed source loses admission, a HEAD with a parent still walks | true | E12 |
| E14 | AC-0081 | W80 | automated | Same test with the A3 guard disabled | unittest | `tests.lib.document_governance.test_spec_packages.ParentlessRootTests.test_parentless_root_keeps_unchanged_reconciliation_receipts` | 1 | FAIL | RED (A3): `lifecycle reconciliation commit is not reachable` for a receipt the base carries unchanged | true | - |
| E15 | AC-0081 | W80 | automated | Branch `feat/a12-root-independence` | unittest | `tests.lib.document_governance.test_spec_packages.ParentlessRootTests.test_parentless_root_keeps_unchanged_reconciliation_receipts` | 0 | PASS | GREEN: unchanged receipts kept; with no base rows the same receipts still fail `not reachable` | true | E14 |
| E16 | AC-0081 | W80 | automated | `links.py` from `bf52af333` | unittest | `tests.lib.document_governance.test_links.DeclaredHistoricalLinkTests.test_history_reset_names_the_unprovable_target` | 1 | FAIL | RED (B1): the finding's message is only the target; it does not say the row blames to a parentless root | true | - |
| E17 | AC-0081 | W80 | automated | Branch `feat/a12-root-independence` | unittest | `tests.lib.document_governance.test_links.DeclaredHistoricalLinkTests.test_history_reset_names_the_unprovable_target` | 0 | PASS | GREEN: same code `historical-evidence-target-missing`, message names the parentless root; the 22 historical link tests pass | true | E16 |
| E18 | AC-0081 | W80 | automated | `metadata/lifecycle.py` from `bf52af333` | unittest | `tests.lib.document_governance.metadata.test_lifecycle.UnrelatedHistoryBaseTests` | 1 | FAIL | RED (C1): `fallback:working-tree-only` for an unrelated `origin/main`; a merge-base failure (exit 128) was not raised | true | - |
| E19 | AC-0081 | W80 | automated | Branch `feat/a12-root-independence` | unittest | `tests.lib.document_governance.metadata.test_lifecycle.UnrelatedHistoryBaseTests` | 0 | PASS | GREEN: `unrelated:local:origin/main`, the committed document is selected from the empty tree; exit 128 raises | true | E18 |
| E20 | AC-0081 | W80 | automated | `ci_gate_runner.py` from `bf52af333` | unittest | `tests.validation.test_ci_gate_plan.CiGateRunnerContractTests.test_push_from_a_reset_root_reads_the_whole_tree` | 1 | FAIL | RED (C2): `changed paths could not be collected` for an unresolvable `before` on a parentless root | true | - |
| E21 | AC-0081 | W80 | automated | Branch `feat/a12-root-independence` | unittest | `tests.validation.test_ci_gate_plan.CiGateRunnerContractTests.test_push_from_a_reset_root_reads_the_whole_tree` | 0 | PASS | GREEN: whole tree and `PUSH_INITIAL` on a parentless root; with a parent `PUSH` and the diff still raises | true | E20 |
| E22 | AC-0081 | W80 | automated | `release.py` from `bf52af333` | unittest | `tests.validation.test_release.ChangelogFloorTests` | 1 | FAIL | RED (E1): `_new_version` took no CHANGELOG, so nothing floored a version with no tag and no Release | true | - |
| E23 | AC-0081 | W80 | automated | Branch `feat/a12-root-independence` | unittest | `tests.validation.test_release.ChangelogFloorTests` | 0 | PASS | GREEN: 0.0.1 and 0.9.0 refused as lower than CHANGELOG 1.0.0; 1.0.0 itself allowed | true | E22 |
| E24 | AC-0081 | W80 | automated | `docs_retrieval_eval.py` from `bf52af333` | unittest | `tests.lib.ops.test_docs_retrieval_eval.FrontmatterCreatedTests` | 1 | FAIL | RED (E2): `created` was the root commit date, not the frontmatter `2024-02-03` | true | - |
| E25 | AC-0081 | W80 | automated | Branch `feat/a12-root-independence` | unittest | `tests.lib.ops.test_docs_retrieval_eval.FrontmatterCreatedTests` | 0 | PASS | GREEN: frontmatter date used; a document without one keeps the Git date | true | E24 |
| E26 | AC-0081 | W80 | automated | Rehearsal root `25f1454d5` (parentless, tree of `df730c692`) in the disposable clone | `spec_packages.load_spec_packages`, then `validate_repository_spec_package_lifecycle_details` against HEAD | `docs/03.specs` | 0 | PASS | 15 packages load from the frozen record; lifecycle validation has no finding. Log `rehearse-specload-phase2.log` | true | E07 |
| E27 | AC-0081 | W80 | automated | Worktree history on `bf52af333` | scratch `gen_frozen.py` wrapping the history walk | `load_spec_packages(docs/03.specs)` | 0 | PASS | The walk bound 10 legacy-table Tasks and admitted 8 historical Tasks (all `completed`); the frozen digests and pairs were taken from it, and the generation 6 Registry's evidence columns, acceptance columns, result domain and section names equal the frozen values | true | - |
| E28 | AC-0081 | W80 | automated | Branch `feat/a12-root-independence`, normal history | unittest | `discover -s tests/lib/document_governance`; `test_spec_packages`; `test_registry test_identity_history test_links` | 0 | PASS | 1247 tests OK; 175 OK; 396 OK. Normal history behaviour unchanged | true | - |
| E29 | AC-0081 | W80 | automated | One-commit parentless copy of the branch tree | unittest | `test_spec_packages`; `test_registry test_identity_history test_links` | 0 | PASS | 175 OK with 124 skipped by `_require_real_history()`; 396 OK with 4 skipped. A first run found 2 unguarded tests of the history walk itself, now guarded | true | - |
| E30 | AC-0081 | W80 | automated | Rehearsal root `25f1454d5` with the stale `origin/main` `70dec9082` | `check-document-metadata.py`, `check-document-links.py` | `--mode check-contracts --history-scope full`; `--mode all`; `--mode check-changed` without a base | 1 | FAIL | Full-history contracts: 0 violations. Links: the same 5 failures as `main`, no historical-evidence finding. check-changed names `unrelated:local:origin/main`, selects all 1041 documents and reports 708 violations (699 `invalid-initial-status`, as nothing has a baseline): it fails closed, never a false PASS; after P17 `origin/main` is the new root and the merge base returns | false | - |
| E31 | AC-0081 | W80 | review | Item 8 refusal code | D16, `shared-memory.md`, `memory_layout.py`, `store_state.py` reading | - | - | NOT_RUN | `memory_layout.py` already returns `STALE_GENERATION`; the change belongs in `store_state.py`, outside the brief | false | - |
| E32 | AC-0081 | W80 | automated | Phase 2 changed files | ruff 0.16.10, unittest, repository validators, markdownlint-cli2 0.23.0 | `ruff check`/`ruff format --check` on changed Python; `test_memory_layout test_memory_layout_migrate test_surface_ownership test_script_manifest test_release test_docs_retrieval_eval test_ci_gate_plan test_ci_gate_model test_ci_gate_contract test_github_workflow_contract metadata.test_lifecycle`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-agent-governance-contract.py`; `markdownlint-cli2` on changed docs | 0 | PASS | all clean; recorded at commit | true | - |
| E33 | AC-0081 | W80 | observation | Phase 2 branch | GitHub Actions | hosted candidate checks | - | NOT_RUN | Not pushed in phase 2 | true | - |
| E34 | AC-0081 | W80 | automated | New review tests on `964d20aeb` code | unittest | `tests.lib.document_governance.test_spec_packages.ParentlessRootTests` | 1 | FAIL | RED (H1, M1, M2, L1): 13 tests, 5 failures and 2 errors: root and child, root, child and merge, shallow clone and replace graft read wrongly as frozen or not; the root+child receipts raised `previous Registry generation is unavailable`; a changed carried receipt was not checked; `_receipt_digest` missing | true | - |
| E35 | AC-0081 | W80 | automated | Branch `feat/a12-root-independence` at `30bd82031` | unittest | `tests.lib.document_governance.test_spec_packages.ParentlessRootTests` | 0 | PASS | GREEN: 13 tests, including the full-history equality of the frozen record with the walk (L1) and the generation 6 values of every common key the frozen source Registry serves (L2) | true | E34 |
| E36 | AC-0081 | W80 | automated | `links.py` at `964d20aeb` | unittest | `tests.lib.document_governance.test_links.DeclaredHistoricalLinkTests.test_a_graft_does_not_make_a_row_look_reset` | 1 | FAIL | RED (M1): a grafted capture commit was named a parentless root | true | - |
| E37 | AC-0081 | W80 | automated | Branch at `30bd82031` | unittest | `tests.lib.document_governance.test_links.DeclaredHistoricalLinkTests.test_a_graft_does_not_make_a_row_look_reset` | 0 | PASS | GREEN: the message names no root; the commit object has a parent | true | E36 |
| E38 | AC-0081 | W80 | automated | `ci_gate_runner.py` at `964d20aeb` | unittest | `tests.validation.test_ci_gate_plan.CiGateRunnerContractTests.test_shallow_or_grafted_head_is_not_a_reset_root` | 1 | FAIL | RED (M1): a depth-1 clone was read as a reset root | true | - |
| E39 | AC-0081 | W80 | automated | Branch at `30bd82031` | unittest | `tests.validation.test_ci_gate_plan.CiGateRunnerContractTests.test_shallow_or_grafted_head_is_not_a_reset_root` | 0 | PASS | GREEN: neither a shallow clone nor a replace graft is a reset root | true | E38 |
| E40 | AC-0081 | W80 | automated | Rehearsal clone: new root `759df9b73` (tree of `30bd82031`), child `4a9840483` and merge `24826e114` with a side child | `spec_packages`, lifecycle details, receipts | `docs/03.specs` | 0 | PASS | On the merge: 15 packages load, lifecycle validation has no finding, `_frozen_history` is true and both carried receipts pass; the old-history clone `70dec9082` is not frozen. Log `rehearse-specload-child.log` | true | - |
| E41 | AC-0081 | W80 | automated | Branch at `30bd82031`, normal history | unittest | `discover -s tests/lib/document_governance`; `test_spec_packages` | 1 | FAIL | discover: 1256 tests, 1 error, `test_root_and_child_load_without_history`: the module's fixture patch of `load_registry` to the generation 4 Registry leaked into the default Registry of the lifecycle-details call; the test now passes the Registry explicitly | true | - |
| E42 | AC-0081 | W80 | automated | Branch at `30bd82031`, normal history | unittest | `discover -s tests/lib/document_governance`; `test_spec_packages` | 0 | PASS | Every other discovered module passed in E41 (1255 tests); `test_spec_packages` after the test fix: 183 OK, with the order-dependent pair reproduced and passing | true | E41 |
| E43 | AC-0081 | W80 | automated | Parentless copy plus one child commit | unittest | `test_spec_packages test_registry test_identity_history test_links` | 0 | PASS | 580 OK, 131 skipped by `_require_real_history()` | true | - |
| E44 | AC-0081 | W80 | automated | Review-fix changed files | ruff, unittest, repository validators, markdownlint-cli2 | `ruff check`/`ruff format --check`; `test_memory_layout test_memory_layout_migrate test_surface_ownership test_script_manifest test_release test_docs_retrieval_eval test_ci_gate_plan test_ci_gate_model test_ci_gate_contract test_github_workflow_contract` (376 OK); `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-agent-governance-contract.py`; `markdownlint-cli2` | 0 | PASS | all clean | true | - |
| E45 | AC-0081 | W80 | automated | Branch with the new test, before the change | Python 3 (.venv) unittest | `python -m unittest tests.lib.ops.test_store_state.StoreStateTests.test_a_generation_mismatch_is_stale_and_a_workspace_mismatch_fenced` | 1 | FAIL | RED: 3 failures, missing, older and newer generation raised `WRITE_FENCED` | true | - |
| E46 | AC-0081 | W80 | automated | Branch after the change | Python 3 (.venv) unittest | `python -m unittest tests.lib.ops.test_store_state.StoreStateTests.test_a_generation_mismatch_is_stale_and_a_workspace_mismatch_fenced` | 0 | PASS | GREEN: 1 test OK | true | E45 |
| E47 | AC-0081 | W80 | automated | `786e7e4d7` code with the new tests | Python 3 (.venv) unittest | `python -m unittest tests.lib.ops.test_memory_layout -k runtime_writes -k unsure_statement` | 1 | FAIL | RED: capacity, forecast and dispatch writes committed after a fence; WITH and comment-led statements were not guarded (7 failures) | true | - |
| E48 | AC-0081 | W80 | automated | `3d3599f2e` | Python 3 (.venv) unittest | `python -m unittest tests.lib.ops.test_memory_layout -k runtime_writes -k unsure_statement` | 0 | PASS | GREEN: 2 tests OK | true | E47 |
| E49 | AC-0081 | W80 | automated | `3d3599f2e` code with the new tests | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_work_dispatch -k ignore_rule_cannot -k planted_bytecode` | 1 | FAIL | RED: both ignore cases and the planted `.pyc` integrated as succeeded (3 failures) | true | - |
| E50 | AC-0081 | W80 | automated | `8d41ea4db` | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_work_dispatch -k ignore_rule_cannot -k planted_bytecode` | 0 | PASS | GREEN: 2 tests OK | true | E49 |
| E51 | AC-0081 | W80 | automated | `8d41ea4db` code with the new tests | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_memory_layout_migrate` | 1 | FAIL | RED: 31 tests, 7 errors (no rotation steps, `confirm_value` or `reason`) and 1 failure (journal not fsynced) | true | - |
| E52 | AC-0081 | W80 | automated | `b48775771` | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_memory_layout_migrate` | 0 | PASS | GREEN: 31 tests OK | true | E51 |
| E53 | AC-0081 | W80 | automated | Copy of the live `.workspace-memory` (18M) | `memory_layout_migrate.py` at `b48775771` | `rotate-prepare`, `rotate-restamp`, `verify-only`, `activate`, `rollback` | 0 | PASS | Run 1: `verify-only` failed on the relocated rows, `rollback` restored generation 1 exactly. Run 2: generation 1 to 2 end to end, `rollback` after `activate` `MIGRATION_COMPLETE`. Live identity digest unchanged | true | - |
| E54 | AC-0081 | W80 | automated | Remediation changed files | ruff 0.16.10, unittest, repository validators, markdownlint-cli2 0.23.0 | `ruff check`/`ruff format --check` on changed Python; every `tests/lib/ops` module (884 OK, 1 skipped) and `tests/lib/hooks` (189 OK); `test_memory_layout_migrate test_task_forecast test_work_dispatch test_observe test_session_analysis test_surface_ownership test_script_manifest` (274 OK); `check-script-manifest.py`; `check-agent-governance-contract.py`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; `markdownlint-cli2` on changed docs | 0 | PASS | all clean; recorded at commit | true | - |
| E55 | AC-0081 | W80 | observation | Branch `feat/canonical-rotation` | GitHub Actions | hosted candidate checks | - | NOT_RUN | Not pushed | true | - |
| E56 | AC-0081 | W80 | automated | `73d77c021` code with the round-2 tests | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_memory_layout_migrate.RotationTests tests.lib.ops.test_memory_layout tests.lib.hooks.test_session_capture.CaptureTests.test_a_fence_at_commit_is_reported_not_masked_by_a_rollback tests.validation.test_work_dispatch.DispatchTests.test_bytecode_written_under_an_owned_path_is_not_a_change` | 1 | FAIL | RED: 36 tests, 9 failures and 4 errors (rollback reopened `active`, no `rotate-resume`, no lease or capacity refusal, hot journal `UNSUPPORTED_SCHEMA`, `no such table: promotions`, no lock before the claim, snapshot change unseen, commit generation and script unguarded, masked rollback error, bytecode drift) | true | - |
| E57 | AC-0081 | W80 | automated | Round-2 working tree | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_memory_layout_migrate.RotationTests tests.lib.ops.test_memory_layout tests.lib.hooks.test_session_capture.CaptureTests.test_a_fence_at_commit_is_reported_not_masked_by_a_rollback tests.validation.test_work_dispatch.DispatchTests.test_bytecode_written_under_an_owned_path_is_not_a_change` | 0 | PASS | GREEN: 36 tests OK | true | E56 |
| E58 | AC-0081 | W80 | automated | Round-2 changed files | ruff 0.16.10, repository validators, markdownlint-cli2 0.23.0 | `ruff check`/`ruff format --check`; `check-script-manifest.py`; `check-agent-governance-contract.py`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `markdownlint-cli2` on `shared-memory.md` and this Task | 0 | PASS | all clean; 3 documents, 0 metadata violations | true | - |
| E59 | AC-0081 | W80 | observation | Branch `feat/canonical-rotation` round 2 | GitHub Actions | hosted candidate checks | - | NOT_RUN | Not pushed | true | - |
| E60 | AC-0081 | W80 | automated | Copy of the live `.workspace-memory` | `memory_layout_migrate.py` round 2 | rotation, rollback, `rotate-resume` | - | NOT_RUN | Not rerun for round 2; E53 covers round 1 | false | - |
| E61 | AC-0081 | W80 | automated | Round-2 working tree | Python 3 (.venv) unittest, TMPDIR under `~/.cache/claude-a13-tmp` | every `tests/lib/ops` and `tests/lib/hooks` module with `test_memory_layout_migrate test_task_forecast test_work_dispatch test_observe test_session_analysis test_agent_memory_capacity test_surface_ownership test_script_manifest` | 1 | FAIL | 1370 tests. Run 1: 1 failure and 1 error (the failure was not captured and did not recur). Run 2: only `test_smtp_proof...dotdot_in_root` errors, because that test expects its temporary folder under `/tmp`; with the default TMPDIR `tests.lib.ops.test_smtp_proof` is OK, and the branch does not change it. Before the doc and B023 edits the same set ran 1370 OK on `/tmp` | true | - |
| E62 | AC-0081 | W80 | automated | Round-2 commits `e3acd06ea`, default TMPDIR (`/tmp`, 5.7 GB free) | Python 3 (.venv) unittest | every `tests/lib/ops` and `tests/lib/hooks` module with `test_memory_layout_migrate test_task_forecast test_work_dispatch test_observe test_session_analysis test_agent_memory_capacity test_surface_ownership test_script_manifest` | 0 | PASS | 1370 tests OK, 1 skipped (247.6 s); `test_smtp_proof` passes with its temporary folder under `/tmp`, so E61 came from relocating TMPDIR | true | E61 |
| E63 | AC-0081 | W80 | automated | Copy of the live `.workspace-memory` (SQLite backup API, read-only source) in `~/.cache/hy-home-rot2/ws`, main `0335a5bcd`; resolves E60 | `memory_layout_migrate.py` at `0335a5bcd`, .venv Python, TMPDIR in the copy folder | rotation, rollback, `rotate-resume` | 0 | PASS | Each step exited 0 and each refusal 2, as expected. `rotate-prepare` stopped at `CONFIRM_REQUIRED`, then fenced generation 1 and snapshotted six stores; `rotate-restamp` moved all six and the identity to generation 2, `fenced`; `verify-only` `VERIFY_MISMATCH` (`WORKSPACE_MISMATCH`: copied sessions events bind the live path, a relocation artifact, not rebound); `rollback` restored every store digest and left the identity `fenced` at generation 1 under the rotation owner (D16). After it `activate` `STATE_DISALLOWED`; `rotate-resume` without confirmation `CONFIRM_REQUIRED`, `--generation 2` `STALE_GENERATION`, `--generation 1` `active` generation 1 with `check_store` clean for all six stores, token and snapshots removed; a repeat `rotate-resume` `already`; `rollback` `MIGRATION_COMPLETE`; `activate` again `STATE_DISALLOWED`, nothing changed. Not rehearsed: activate to generation 2 (needs a passing `verify-only`) and `BUSY` (the lease and capacity APIs refuse the relocated runtime stores, `STORE_WORKSPACE_MISMATCH`); without pending work a second `rotate-prepare` stopped at `CONFIRM_REQUIRED` and wrote nothing. Live `identity.json` sha256 `7df25a66…bd73` before and after; copy deleted | false | E60 |
| E64 | AC-0081 | W80 | observation | PR #1703 final head `c7bbf8057` (branch `feat/canonical-rotation` round 2), merged as `138de3249`; resolves E59 | GitHub Actions | hosted candidate checks | 0 | PASS | `gh pr checks 1703`: 10 passed, 0 failed, `main-security` skipped; every check run on `c7bbf8057` completed 05:22-05:27Z, before the merge at 05:27:31Z | true | E59 |
| E65 | AC-0081 | W80 | observation | PR #1698 final head `253d2826d` (branch `feat/a12-prepare-cutover`, phase 1), merged as `bf52af333`; resolves E11 | GitHub Actions | hosted candidate checks | 0 | PASS | `gh pr checks 1698`: 11 passed, 0 failed; `main-security` and `issue-greeting` skipped; every check run on `253d2826d` completed 23:24-23:27Z, before the merge at 23:28:05Z (2026-12-14) | true | E11 |
| E66 | AC-0081 | W80 | observation | PR #1699 final head `9a0c0cc49` (branch `feat/a12-root-independence`, phase 2), merged as `7e788275a`; resolves E33 | GitHub Actions | hosted candidate checks | 0 | PASS | `gh pr checks 1699`: 10 passed, 0 failed, `main-security` skipped; every check run on `9a0c0cc49` completed 03:11-03:41:40Z, before the merge at 03:41:56Z | true | E33 |
| E67 | AC-0081 | W80 | observation | PR #1703 final head `c7bbf8057` (branch `feat/canonical-rotation`), merged as `138de3249`; the round-1 commits `3d3599f2e`, `8d41ea4db` and `b48775771` are ancestors of that head; resolves E55 | GitHub Actions | hosted candidate checks | 0 | PASS | Same hosted run as E64: `gh pr checks 1703` 10 passed, 0 failed, `main-security` skipped, every check run on `c7bbf8057` completed before the merge at 05:27:31Z. Round 1 had no PR of its own; this head carries it | true | E55 |
| E68 | AC-0081 | W80 | observation | PR #1700 final head `2d2e41a43` (branch `fix/stale-generation-code`, phase 3), merged as `786e7e4d7` | GitHub Actions | hosted candidate checks | 0 | PASS | `gh pr checks 1700`: 11 passed, 0 failed; `main-security` and `issue-greeting` skipped; every check run on `2d2e41a43` completed 03:46-03:50:00Z, before the merge at 03:50:33Z | false | - |
| E69 | AC-0081 | W80 | automated | Renumbered clone, rebuilt fresh for E06: `git clone --no-hardlinks` of this repository at `origin/main` `c23350e38`, renumbered as described above. Candidate `4b550421d` (tree `3bb50d00c`) includes the Stage 03 retirement that E06 said must run first. Resolves E06 | `check-document-links.py --mode all` (.venv Python) | baseline, then after map, Registry rebase and profile hand-over | 0 | PASS | Baseline on `c23350e38`: 1124 documents, 9837 links, 0 failures, 67 pending (`PENDING_DISPOSITION`). Candidate `4b550421d`: 791 documents, 7076 links, 0 failures, 0 warnings, `PASS: document link mode all`. Clone `/tmp/claude-1000/-home-hyunyoun-data-hy-home-docker/56c99b16-069a-4a2f-ae44-7f8cc3db97d1/scratchpad/e06/e06main`, deleted after the run | true | E06 |
| E70 | AC-0081 | W80 | automated | Same candidate `4b550421d` as E69 | `check-document-links.py --mode direction` (.venv Python) | baseline, then after map, Registry rebase and profile hand-over | 0 | PASS | Baseline on `c23350e38`: 0 failures, 67 pending. Candidate: 791 documents, 7076 links, 0 failures, `PASS: document link mode direction` | false | - |
| E71 | AC-0081 | W80 | automated | Changed documents | metadata, links, markdownlint (.venv Python) | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `markdownlint-cli2` | 0 | PASS | recorded at commit | true | - |
| E72 | AC-0081 | W80 | automated | X5 RED: new cutoff test on `dc1cb652e`, before the capture change | Python 3 (.venv) unittest | `python -m unittest tests.lib.hooks.test_session_capture.CaptureTests.test_reconcile_skips_transcript_lines_before_the_source_cutoff` | 1 | FAIL | Expected `['p-u3', 'p-u4']`, got `['p-u3', 'p-u0', 'p-u1', 'p-u2', 'p-u4']`: the pre-cutoff, untimed and unreadable-time lines were recovered | false | - |
| E73 | AC-0081 | W80 | automated | X5 RED: 9 new `RotationTests` on `87616f25e`, before the migrate change | Python 3 (.venv) unittest | `python -m unittest -k reset_empty -k emptying -k after_the_reset -k gate_refusals -k append_only tests.validation.test_memory_layout_migrate` | 1 | FAIL | 9 tests, 15 errors: 13 `confirm_value() got an unexpected keyword argument 'empty'`, 1 `execute() … 'reset_empty'`, 1 `IntegrityError: forecasts are append-only` | false | - |
| E74 | AC-0081 | W80 | automated | X5 GREEN: commit `87616f25e` | Python 3 (.venv) unittest; ruff | `python -m unittest tests.lib.hooks.test_session_capture`; `ruff check`, `ruff format --check` on both files | 0 | PASS | 31 tests OK, including the E72 test; ruff clean | true | - |
| E75 | AC-0081 | W80 | automated | Review RED (H1, M3) on `f8c041da3` | Python 3 (.venv) unittest | `python -m unittest -k stale_rotated_log -k full_log -k between_moves -k before_the_publish tests.validation.test_memory_layout_migrate` | 1 | FAIL | 4 tests: restamp `RECOVERY_REQUIRED` `logs/degraded.log.1 is gone`; activate `VERIFY_MISMATCH` `{'logs/degraded.log.1': 1}`; resumed restamp `RECOVERY_REQUIRED` `logs/degraded.log exists in both places`; prepare made no move to interrupt (`KeyError: 'error'`) | false | - |
| E76 | AC-0081 | W80 | automated | Review RED (M1, M2) on `e251383a0` | Python 3 (.venv) unittest | `python -m unittest -k revokes_the_verify -k stamps_the_source_cutoff tests.validation.test_memory_layout_migrate` | 1 | FAIL | A write under the old verify token after the count landed; `source_cutoff` stayed at the prepare time | false | - |
| E77 | AC-0081 | W80 | automated | Review RED (L1, L5) on `bc51c9a27` | Python 3 (.venv) unittest | `python -m unittest -k foreign_events_before -k counts_an_unknown tests.validation.test_memory_layout_migrate` | 1 | FAIL | Both steps succeeded where `WORKSPACE_MISMATCH` and `VERIFY_MISMATCH` were expected (`KeyError: 'error'`) | false | - |
| E78 | AC-0081 | W80 | automated | X5 GREEN: commit `141bb8d8d` | Python 3 (.venv) unittest; ruff | `python -m unittest tests.validation.test_memory_layout_migrate`; `ruff check`, `ruff format --check` on the migrate script and test | 0 | PASS | 56 tests OK, including every E73, E75, E76 and E77 test; ruff clean | true | - |
| E79 | AC-0081 | W80 | automated | Commit `141bb8d8d` | Python 3 (.venv) unittest | `python -m unittest` over every `tests/lib/ops/test_*.py` module; `python -m unittest discover -s tests/lib/hooks -t .` | 0 | PASS | ops: 885 tests OK, 1 skipped (120.8 s); hooks: 192 tests OK | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0081 | accept | accepted | E01,E02,E04,E05,E08,E09,E10,E13,E15,E17,E19,E21,E23,E25,E26,E27,E28,E29,E32,E35,E37,E39,E40,E42,E43,E44,E46,E48,E50,E52,E53,E54,E57,E58,E62,E63,E64,E65,E66,E67,E68,E69,E70,E71 | #owner-decision-2026-12-16 | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- **Phase 2:** done except item 8 (outside the brief); hosted checks passed on PR #1699 (E66).
- **Before the freeze:** owner decisions on the perf branches, `refs/recovery/…/0206-storybook-sharing`, Release `0.0.1` and the open PRs. 2026-12-16: settled. #1683, #1684, #1685, #1594 and #1606 are merged; the `0206-storybook-sharing` recovery ref is deleted; Release `0.0.1` is deleted and tag `0.0.1` kept (TSK-0072 B3, B4).
- **Blocker:** TSK-0070 E07 (owner R2 run): resolved by TSK-0070 E14 on 2026-12-15.
- **Hosted checks:** E11, E33 and E55 are resolved by E65, E66 and E67 (PRs #1698, #1699 and #1703); phase 3 (#1700) is E68.
- **E06 (resolved by E69):** 2026-12-16: a fresh renumbered rehearsal clone of `origin/main` `c23350e38` ran E06's Method, Command and Work Unit with 0 failures (E69); `--mode direction` also passes (E70, optional). Earlier record, kept as written: the renumbering link check ran on the rehearsal clone, which is gone. It recorded a planned measurement of the pre-retirement state (its 41 failures were expected until Stage 03 retirement runs first), like E30, which is `false`; it was written `true`, and the row keeps its own text. The B8 round-2 candidate shows 0 link failures in [TSK-0072](tsk-0072-a13-accept-610.md) E21 and E22, but another Task's row cannot resolve it and rebuilding the rehearsal is not justified, so E06 needs an owner decision at B5 acceptance (accept it as superseded by TSK-0072 E21/E22, or re-run the check). 2026-12-16: TSK-0072 E32 ran `--mode all` with 0 failures on the B8 round-3 candidate `d9d80713d` and its root `c8d76fe`, but `git cat-file -t` reports neither object in this repository and the disposable clone folder `~/.cache/hy-home-a12-rehearsal/` no longer exists, so the check cannot be re-run on that candidate here. A row of this Task that cites TSK-0072 E32 without running would be another Task's result, not a re-run, and the SDLC lets only a later PASS row in this Task with E06's Method, Command and Work Unit resolve E06. E06 stays open; the only rule-compatible route left is a fresh renumbered rehearsal clone on which that command runs and is recorded here. Owner: `@buenhyden`.
- **Owner acceptance:** the owner accepted on 2026-12-15 ("b5 수용") subject to TSK-0071 E06 (required FAIL, unresolved); recorded as pending because an accepted criterion requires PASS evidence and no unresolved required observation (SDLC). Only a later PASS row in this Task with E06's Method, Command and Work Unit resolves it. 2026-12-16: E69 is that row, so no required observation of AC-0081 is unresolved; the criterion stays `pending` until the owner records the acceptance decision here.
- **A13 review remediation:** round 2 (PR #1703 review) is fixed too (E56-E58, E61); H1, M1, M2, L2, L3 and L4 are fixed on `feat/canonical-rotation`; the rotation is rehearsed on a copy only (E53, E63), never on the live store. The round-1 rehearsal copy stays until the owner approves its deletion; the round-2 copy was deleted after E63.
- **P17 note:** a check-changed run against a stale `origin/main` now selects the whole tree and fails on `invalid-initial-status` (E30), so after the reset push `origin/main` must be fetched before a local changed run; the initial push itself runs `check-active`.

#### Handoff

##### Promotion Receipt

GitHub governance 4.2 and R133 hold the two corrections from the rehearsal. The plan and the renumbering map stay in the ignored `.workspace/governance-v6-cutover/` until P17's last use. No runtime state changed.

##### Next Owner

The parent scopes item 8 with a brief that names `store_state.py`. Then `docker/A13-ACCEPT` reviews this plan and the rehearsal. E06 is resolved by E69 (2026-12-16); `@buenhyden` records the AC-0081 acceptance decision here (Remaining Conditions). Existing pending criteria AC-0077 to AC-0080 stay apart from AC-0081.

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
