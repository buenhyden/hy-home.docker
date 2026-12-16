---
title: "A05 Parallel Roles Task for Package 6.1.0"
version: "0.8.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0064"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-14"
---

# A05 Parallel Roles Task for Package 6.1.0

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

Own AC-0074 and W73 in the [Spec](../spec.md) and [Plan](../plan.md): step 7 of 16 (`docker/A05-PARALLEL-ROLES`) of package 6.1.0. It binds the existing native claim, settle and integrate to the A04A workspace identity and generation, names the parent provider of a native unit, extends the settle record, and assigns the RL01-RL03 responsibilities to existing roles.

##### Inputs and Authority

The package's A05 prompt, designs D05 and D16, the Antigravity provider contract and capability research; A03 (#1680) Antigravity provider and rendered roles; A04/A04A (#1682, #1689, #1690) store gates, layout resolver and the live identity (active, generation 1, contract 2.0.0). The real `.workspace-memory` stores were not opened or changed.

#### Execution Log

##### Work Performed

###### Generation binding

`scripts/operations/work_dispatch.py`: `claim` admits the identity of the main checkout's `.workspace-memory` (found through the Git common directory, so a linked worktree under `.worktrees/` reaches the same root, with no per-branch store or second epoch) and records `workspace_id` and `generation` in the claim record and envelope. `settle` and `integrate` admit that recorded pair again before they change state: `fenced` refuses with `WRITE_FENCED`, `maintenance` with `STATE_DISALLOWED`, a newer generation with `WRITE_FENCED`, a changed workspace with `WORKSPACE_MISMATCH`; a refused settle leaves the unit running. A set `HY_HOME_VERIFY_TOKEN` is refused with `VERIFY_TOKEN_NOT_DELEGABLE` and never enters an envelope. The test for the linked worktree also exposed a defect: the claim snapshot read `.git/config` and `.git/hooks` below the work tree, which fails where `.git` is a file; it now reads them from the common directory.

###### Provider

A native unit must name `native.provider` in `claude`, `codex` or `antigravity` (the Provider Registry ids, kept equal by a test), one per plan. It is required, not defaulted: per D05 a child always runs under the parent's own provider session, and the dispatcher cannot observe which session calls it, so a default would record an unobserved fact. A top-level `provider` unit stays refused; an ordinary shell command such as a quality tool is still accepted.

###### Settle envelope

`settle --outcome completed|failed|cancelled` (default `completed`) records the provider, the child id the provider reported, claim and settle times, an output digest over the settled paths' digests and the checks applied. A failed or cancelled child settles to `failed` or `cancelled`, frees its leases and is never integrated; stale lease, moved HEAD and ownership refusals are unchanged. `integrate` refuses a plan it already integrated successfully and carries provider and digest per unit.

###### Documentation and roles

`docs/00.workspace/06.maintenance/task-execution.md` 1.2.0 now states that the forecast and dispatch lease stores run the purpose check, that native claim records are bound by the admission, the resolver store locations, the envelope and refusal codes, and that Antigravity has an adapter and rendered roles while its native parallel runtime is `NOT_RUN`. RL01 workspace-memory-curator is assigned to `workflow-supervisor` (2.1.0), RL02 provider-runtime-maintainer to `hook-developer` (2.1.0) and RL03 delivery-reviewer to `code-reviewer` (2.2.0); no role was added. `provider_surface_renderer.py --write` re-rendered the three roles for all three providers; the 14 Antigravity `.agents/agents/*.md` carry only `name`, `description`, `tools` and `model: "inherit"`.

###### Security review fixes

A security review of the first dispatch commit found three issues, fixed with counterexample tests that fail on that commit. Git directory: `claim` records the absolute Git and common directories and the `.git` entry in the claim record outside the work tree; `settle` and `integrate` run Git with explicit `--git-dir`/`--work-tree` from it, derive the memory root from the recorded common directory, and reject a changed `.git` pointer; `config.worktree` and the common `info/exclude` are digested control files. Outcome: the lease, HEAD, ownership, link and pointer checks run for every reported outcome, a violation settles to `rejected` with a `violations` field and a non-zero exit, and `verification` lists only checks that passed. Digest: a settled sibling's paths are exempt only while they match its recorded digest, settle compares again after its checks, and `integrate` recomputes every succeeded digest before and after its checks and fails on a mismatch.

A second review found three more issues, fixed with counterexample tests. Index flags: changes are computed against HEAD with a private index read outside the repository, each path's real index entry and flag is part of its digest, and the worktree's `commondir` and `gitdir` and the common `info/attributes` and `info/sparse-checkout` are control files. Executing config: settle and integrate compare the control files with the claim snapshot before running any Git command and again after it, Git runs with `core.fsmonitor=false` and `core.hooksPath=/dev/null`, and filter drivers and includes are refused, also at claim. Gate parity: one integration gate runs before and after the checks and fails on any path or control change between them. A native child runs as the same user as the parent, so these checks protect the integrity of the verdict, not a privilege boundary.

A third and final hardening round: verdict Git runs without system or global config, with `core.attributesFile=/dev/null`, `core.autocrlf=false` and without replace objects; HEAD is recorded with its tree id; every tracked path is also compared by its raw bytes; the per-worktree `HEAD` and `info/sparse-checkout` (the latter previously read from the common directory by mistake) are control files. A deliberately adversarial same-user child is out of scope, since it could also rewrite the claim records under the user's state directory; the checks catch accidental or careless out-of-scope writes.

###### Owner decision 2026-12-16

Source: user

The owner, @buenhyden, decided in chat on 2026-12-16: "D1 A, D2 A, D3 A, D4 as recommended, D5 as recommended, D6 accept" (about 09:45 KST) and "오늘 안으로 P17까지 완료하는 것을 목표로 하여 권장안을 검토하여 진행한다" (10:11 KST). D1 A is a requirement change: the Antigravity native parallel observation is removed from AC-0074 (Spec revised the same day) because the Antigravity quota is 0% (`agy usage` 2026-12-15T22:44:23Z; resets 2026-12-18T09:56:55Z Gemini, 2026-12-20T07:54:22Z Claude and GPT), and it is carried as a follow-up obligation in `.agents/governance/provider-capability-matrix.md` (Antigravity Evidence Levels). AC-0074 is therefore `not-required`, decided by @buenhyden; it is not accepted, and its acceptance has no Antigravity coverage. Every other required row of AC-0074 is PASS or resolved: PASS E02, E03, E04, E07, E09, E11, E13, E14, E15 and E16, with E01, E06, E08 and E10 resolved by E13 to E16. The Antigravity rows E05 and E12 keep their `NOT_RUN` text and are not rewritten; under TSK-0072's record of this decision, P17's Stage 03 retirement applies the same owner closure to them. With its only criterion `not-required`, this Task is completed.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0064 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0064 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0064 | in-progress | completed | #owner-decision-2026-12-16 |

##### Blockers and Decisions

- Antigravity native parallel (one parent, two overlapping children, parent integration) needs the owner's subscription session and is `NOT_RUN`. Owner-run procedure: in one Antigravity parent session on this branch's worktree, write a two-unit native plan (`provider: antigravity`, disjoint `owned_paths`), run `work_dispatch.py claim` for both units, start both children with `invoke_subagent` passing each envelope, observe both running at once in the native UI or session, `settle` each with the conversation id `invoke_subagent` returned, run `integrate`, and record the times, child ids and report; then delete the plan and the run records.
- Owner decision of 2026-12-16 (`@buenhyden`, "2번으로 진행"): the Antigravity native observations are `DEFERRED (quota exhausted)`, the same treatment as Codex under Q13, and run after the quota resets. `agy usage` at 2026-12-15T22:44:23Z: Gemini weekly remaining 0%, reset 2026-12-18T09:56:55Z; Claude and GPT weekly remaining 0%, reset 2026-12-20T07:54:22Z. E05 and E12 stay `NOT_RUN`: a deferral is not PASS evidence and does not resolve a required row, so AC-0074 stays pending (SDLC).
- No question was asked in this change.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0074 | W73 | automated | Synthetic repositories and identities | unittest | `unittest tests.validation.test_work_dispatch.NativeGenerationTests` before the change | 1 | FAIL | RED: 10 of 10 tests failed or errored on the earlier code (8 failures, 5 errors across subtests), including the linked-worktree claim crash | true | - |
| E02 | AC-0074 | W73 | automated | Same | unittest | `unittest tests.validation.test_work_dispatch` (57) | 0 | PASS | GREEN: generation binding, fenced and maintenance refusal, linked worktree, token refusal, provider, outcome, digest and repeat integration | true | - |
| E03 | AC-0074 | W73 | automated | Branch `feat/a05-parallel-roles` | ruff, unittest, script manifest, agent governance contract, renderer | `ruff format --check`, `ruff check` on changed Python; every `tests/lib/ops` and `tests/lib/hooks` module, `test_agent_governance_ci_routing`, `test_validator_entrypoints`, `test_surface_ownership`; `check-script-manifest.py`; `check-agent-governance-contract.py`; `provider_surface_renderer.py --check` | 0 | PASS | Formatting and lint clean; 1251 tests OK (1 skip); manifest PASS; contract 0 failures; renderer drift 0 | true | - |
| E04 | AC-0074 | W73 | review | Rendered `.agents/agents/*.md` | renderer output | inspection of frontmatter keys | 0 | PASS | 14 files with `name`, `description`, `tools`, `model: "inherit"` only; no `kind`, `max_turns` or `timeout_mins` | true | - |
| E06 | AC-0074 | W73 | automated | Synthetic repositories, linked worktrees and settled results | unittest | `unittest tests.validation.test_work_dispatch` (7 security counterexamples) before the fix | 1 | FAIL | RED: rewritten `.git` pointer, `config.worktree`, `info/exclude`, a violation hidden by a failed or cancelled outcome (exit 0), a sibling result rewritten after its settle, a result rewritten before integrate and a check that rewrote a result were all accepted (8 failures, 1 error) | true | - |
| E07 | AC-0074 | W73 | automated | Same | unittest, ruff, script manifest, agent governance contract, renderer, document metadata, markdownlint | `unittest tests.validation.test_work_dispatch` (64); every `tests/lib/ops` and `tests/lib/hooks` module, `test_agent_governance_ci_routing`, `test_validator_entrypoints`, `test_surface_ownership`; `ruff format --check`, `ruff check`; `check-script-manifest.py`; `check-agent-governance-contract.py`; `provider_surface_renderer.py --check`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; `markdownlint-cli2` on changed docs | 0 | PASS | GREEN: 1258 tests OK (1 skip), lint clean, manifest PASS, contract 0 failures, renderer drift 0, 0 metadata violations, 0 markdownlint errors; Git runs through the recorded directories (a claim record without them is refused) and the pointer, worktree config and exclude are control files; every check runs for every outcome with `violations` and only passed checks in `verification`; digests are rechecked in settle and before and after integration checks | true | - |
| E08 | AC-0074 | W73 | automated | Synthetic repositories and linked worktrees | unittest | `unittest tests.validation.test_work_dispatch` (5 second-review counterexamples) before the fix | 1 | FAIL | RED: 10 of 11 subtests failed: assume-unchanged and skip-worktree hid an outside change; `commondir`, `gitdir`, `info/attributes` and `info/sparse-checkout` changes were accepted; a child-set `core.fsmonitor` command ran during settle; a configured filter driver was claimed; an integration check writing an unsettled path or `info/exclude` passed. The filter-driver settle subtest did not trigger on the earlier code, so the fsmonitor subtest carries that RED | true | - |
| E09 | AC-0074 | W73 | automated | Same | unittest, ruff, script manifest, agent governance contract, renderer, document metadata, markdownlint | as E07, with `test_work_dispatch` (69) | 0 | PASS | GREEN: 1263 tests OK (1 skip), lint clean, manifest PASS, contract 0 failures, renderer drift 0, 0 metadata violations, 0 markdownlint errors; control files compared before any Git command and again after it; Git with fsmonitor and hooks off, filter and include config refused; changes against a private index read from HEAD with real index entries and flags in each path's digest; one integration gate before and after the checks | true | - |
| E10 | AC-0074 | W73 | automated | Synthetic repositories and linked worktrees | unittest | `unittest tests.validation.test_work_dispatch` (3 third-review counterexamples and the per-worktree sparse-checkout case) before the fix | 1 | FAIL | RED: 4 failures: a replace ref on HEAD hid an outside change; a global `core.autocrlf` hid a byte change; re-attaching HEAD to another branch at the same commit was accepted; the per-worktree `info/sparse-checkout` was not a control file | true | - |
| E11 | AC-0074 | W73 | automated | Same | unittest, ruff, script manifest, agent governance contract, renderer, document metadata, markdownlint | as E07, with `test_work_dispatch` (72) | 0 | PASS | GREEN: 1266 tests OK (1 skip), lint clean, manifest PASS, contract 0 failures, renderer drift 0, 0 metadata violations, 0 markdownlint errors; verdict Git runs without system or global config, attributes file, line-ending conversion or replace objects; HEAD recorded with its tree id; tracked paths compared by raw bytes; per-worktree `HEAD` and `info/sparse-checkout` are control files. A snapshot of this worktree takes 0.84 s and about 345 KiB of claim record | true | - |
| E05 | AC-0074 | W73 | observation | Owner subscription session | Antigravity parent `invoke_subagent` | owner-run procedure under Blockers and Decisions | - | NOT_RUN | Needs the owner's Antigravity session; static role files are not this observation | true | - |
| E12 | AC-0074 | W73 | observation | Owner subscription session (approved 2026-12-15), disposable worktree from main `0335a5bcd` | Antigravity CLI 1.5.30 `agy -p --output-format stream-json --print-timeout 240s`, default mode; `invoke_subagent` is in the print-mode tool catalog and `agy agents` lists the 14 projected roles | owner-run procedure under Blockers and Decisions | - | NOT_RUN | Not attempted: the account quota was spent by the TSK-0065 and TSK-0066 observations; later prompts were refused with `RESOURCE_EXHAUSTED (code 429): Individual quota reached` at 2026-12-15T11:20:34Z (`agy usage`: Gemini and Claude/GPT weekly limits 0%, resets 2026-12-18T09:56:55Z and 2026-12-20T07:54:22Z). No plan, claim or run record was written | true | - |
| E13 | AC-0074 | W73 | automated | Worktree `fix/antigravity-path-key` at `a02333b62` (`main` `29ee1e81d` merged), 2026-12-15, with the A05 change merged; re-runs E01's command; resolves E01 | unittest, repository `.venv` Python 3.12.3 | `unittest tests.validation.test_work_dispatch.NativeGenerationTests` before the change | 0 | PASS | GREEN: 25 tests OK, including the 10 tests `9d4c60a32` added, whose RED E01 recorded | true | E01 |
| E14 | AC-0074 | W73 | automated | Worktree `fix/antigravity-path-key` at `a02333b62` (`main` `29ee1e81d` merged), 2026-12-15; re-runs E06's command; the seven counterexamples are the tests `547a66fd1` added (`test_a_rewritten_git_directory_pointer_is_rejected`, `test_worktree_config_and_exclude_are_control_files`, `test_a_reported_failure_does_not_hide_a_violation`, `test_a_cancelled_child_with_a_violation_exits_non_zero`, `test_integrate_refuses_a_result_changed_after_its_settle`, `test_a_sibling_result_changed_after_its_settle_is_not_exempt`, `test_a_check_that_rewrites_a_result_fails_integration`); resolves E06 | unittest, repository `.venv` Python 3.12.3 | `unittest tests.validation.test_work_dispatch` (7 security counterexamples) before the fix | 0 | PASS | GREEN: 77 tests OK; each of the seven named tests passed | true | E06 |
| E15 | AC-0074 | W73 | automated | Worktree `fix/antigravity-path-key` at `a02333b62` (`main` `29ee1e81d` merged), 2026-12-15; re-runs E08's command; the five counterexamples are the tests `0bb026225` added (`test_index_flags_cannot_hide_an_outside_change`, `test_worktree_links_attributes_and_sparse_rules_are_controls`, `test_executing_git_config_never_runs_before_validation`, `test_a_configured_filter_driver_claims_nothing`, `test_integration_checks_cannot_change_any_path_or_control`); resolves E08 | unittest, repository `.venv` Python 3.12.3 | `unittest tests.validation.test_work_dispatch` (5 second-review counterexamples) before the fix | 0 | PASS | GREEN: 77 tests OK; each of the five named tests passed | true | E08 |
| E16 | AC-0074 | W73 | automated | Worktree `fix/antigravity-path-key` at `a02333b62` (`main` `29ee1e81d` merged), 2026-12-15; re-runs E10's command; the three counterexamples are the tests `c35c80a79` added (`test_a_replace_ref_on_head_does_not_hide_an_outside_change`, `test_global_normalization_does_not_hide_a_byte_change`, `test_reattaching_head_at_the_same_commit_is_refused`) and the per-worktree sparse-checkout case is the `gitdir/info/sparse-checkout` path it put into `test_worktree_links_attributes_and_sparse_rules_are_controls`; resolves E10 | unittest, repository `.venv` Python 3.12.3 | `unittest tests.validation.test_work_dispatch` (3 third-review counterexamples and the per-worktree sparse-checkout case) before the fix | 0 | PASS | GREEN: 77 tests OK; each of the four named tests passed | true | E10 |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0074 | accept | not-required | E02,E03,E04,E07,E09,E11,E13,E14,E15,E16 | #owner-decision-2026-12-16 | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- 2026-12-16: AC-0074 is `not-required` under the owner's D1 A requirement change, with no Antigravity coverage (#owner-decision-2026-12-16). The Antigravity observation is a follow-up obligation in the provider capability matrix; the items below are kept as written.

- Owner-run Antigravity native parallel observation (E05); the 2026-12-15 attempt (E12) was blocked by the account quota. Deferred by the owner on 2026-12-16 (`DEFERRED (quota exhausted)`); resumes after the quota reset at 2026-12-18T09:56:55Z (Gemini) or 2026-12-20T07:54:22Z (Claude and GPT). Owner: `@buenhyden`.
- Owner accepted on 2026-12-15 ("b5 수용") subject to TSK-0064 E05 and E12 (Antigravity native parallel, `NOT_RUN`); recorded as pending because an accepted criterion requires PASS evidence and no unresolved required observation (SDLC).

#### Handoff

##### Promotion Receipt

None: no runtime state changed.

##### Next Owner

Owner observation of E05 after the Antigravity quota reset (deferred 2026-12-16), then acceptance of AC-0074.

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
