---
title: "A10 Forecast and Observability Task for Package 6.1.0"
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
artifact_id: "SPEC-0276-TSK-0069"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-15"
---

# A10 Forecast and Observability Task for Package 6.1.0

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

Own AC-0079 and W78 in the [Spec](../spec.md) and [Plan](../plan.md): step 12 of 16 (`docker/A10-FORECAST-OBSERVABILITY`) of package 6.1.0. It connects the existing P30/P50/P80 forecast, observe report and session analysis to the three providers, the occurrence and generation boundaries of A04/A04A/A06, and a WBS dependency plan, without rebuilding the forecaster (EX14 stays complete). A09 (AC-0078, C-78, W77) is on another branch and absent from this base; the A10 numbers were kept as assigned.

##### Inputs and Authority

The package's A10 prompt (sections 4-6), designs D09, D04 and D16; A04/A04A (resolver and generation fencing), A05 (native settle envelope), A06 (capture occurrence identity, gate refusals) and A08 (hosted timing sample in TSK-0067) as preconditions, regression-checked only. No live `.workspace-memory` store was written; live validation used read-only commands.

#### Execution Log

##### Work Performed

###### Readers (item 1)

- `task_forecast.py score` used the writer connection, which creates a missing store, stamps it and adds columns. It now opens through `reader()`: a read admission, the `store_identity` purpose gate, then a read-only SQLite URI; a missing store is an empty score and nothing is created.
- `session_analysis.py candidates` created the capture and analysis stores when none existed. A listing without the analysis store now admits a read and returns no candidate.
- `observe.py report` read stores read-only but did not check purpose. Each store is now gated by its own table set first; a store with a foreign table is reported unavailable and stays byte-for-byte unchanged.
- Capacity status and operation lookup were already read-only after `inspect`; unchanged.

###### Envelope (item 2)

- Outcome columns added (writer-only migration): `occurrence_id`, `provider` (claude, codex or antigravity; a test keeps it equal to native dispatch), `provider_surface`, `task_id`, `parent_session`, `native_child`, `segments`, `phases`, `interruption_minutes`; forecast column `generation`.
- A resent occurrence returns the recorded outcome with `duplicate: true` and is counted once; a different body under it is refused.
- `segments` are one task's resumed attempts: duplicates by occurrence collapse, all but the last are `interrupted`, they may not overlap and must bound the outcome; active minutes add up, the gaps are `interruption_minutes`, and the task is one sample.
- The native integration report now names the parent `session`; the observe report counts a native unit under `native:<provider>` instead of one `native` pool.
- Capture already carried `occurrence_id`, `provider_surface` and `task_id` (A04/A06); unchanged.

###### Plan, freeze and comparison (items 3, 4, 6)

- `plan WBS.json --concurrency N [--integration M] [--record REF --type T]`: 2000 seeded Monte Carlo runs draw each unit from a piecewise-linear quantile function through its P30/P50/P80, list-schedule ready units on N slots over the dependency DAG (an external `wait` delays a unit without holding a slot), add integration, and report P30/P50/P80 of the completion time beside the serial sum and critical path of the unit P50s, the assumptions, the comparable sample and `cold_start`. Cycles, unknown dependencies, inverted unit quantiles and a limit below 1 are refused. `--record` fixes the estimate as an append-only revision before execution.
- An outcome returns the frozen P30/P50/P80, `forecasted_at`, samples used and `within_p80`; failed, cancelled and blocked outcomes have `actual_minutes: null`, never a 0-minute completion.
- Samples count within the generation their forecast was admitted in (rows without one use the store's stamped generation). A new generation starts with 0 samples and `cold_start`; the existing labels (`uncalibrated prior`, `insufficient sample`) stay as R151/R154 name them.

Worked example, this task's own WBS before execution (read 15/25/40; forecast 30/45/75, observe 15/25/40, analysis 10/20/30 and dispatch 3/5/10 after read; records 20/30/50 after those four; checks 10/15/30 after records):

| Concurrency | P30 | P50 | P80 | Serial sum of P50 | Critical path of P50 | Calibration |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 149.6 | 172.8 | 208.4 | 165.0 | 115.0 | `uncalibrated prior`, `cold_start` (0 samples) |
| 3 | 107.7 | 127.2 | 158.0 | 165.0 | 115.0 | same |

With one slot the P50 exceeds the serial sum of unit P50s because the unit distributions are right-skewed; with three slots the estimate sits above the deterministic critical path because the longest branch varies per run. The estimate was not recorded with `--record` (that writes the live store); the actual flow ran in one session without native children, so no comparison sample was produced.

###### Timing fields (item 4)

`--phases` takes seconds per `queue`, `setup`, `check`, `post`, `hook_sync`, `cache_restore`, `cache_save` and `external_wait`. `score` reports each phase's n and median and a p95 only from 20 completed tasks; one run is never a p95. The A08 hosted sample (job 148396390665: 25/19/678/3 s) stays in TSK-0067 as that run's measurement and was not entered as a forecast outcome.

###### Improvement candidates (item 5)

- Session analysis: `missing-skill` (three or more `/name` calls of a name that is neither a canonical skill nor a listed built-in; keyed by the name only). Repeated prompts (repeated questions) and tool failures (repeated failures) already existed.
- Observe report: `improvement_candidates` with `gate-over-selection` for task types whose `check` phase exceeds half the phase time in at least 3 completed tasks; `review: human`, `promoted: false`, not stored.
- No rule, skill or policy is changed or promoted automatically; candidate expiry and source expiry are unchanged.

###### Review fix (PR #1695 held)

The security review of `327215ef1`..`d478571e1` found three issues, fixed in place:

- `observe.py` echoed any provider name starting with `native:`. The label is now one of an exact set (`claude`, `codex`, `native` and `native:` plus each shared provider id); any other name is counted as `unrecognised` and never echoed.
- A malformed `segments` or `phases` column (invalid JSON, a wrong type, a non-object segment or a non-numeric phase value) raised out of the report. One helper parses both with `ValueError`/`TypeError` caught and the type checked; a malformed row is skipped and recorded as a `forecast` failure, and the report completes.
- The `missing-skill` candidate key comes from prompt text but was stored as metadata. It now passes `content=True`, so `pattern_expires_at` follows the source events and the pattern is cleared after the 30-day content limit.

###### Owner decision 2026-12-16

Source: user

The owner, @buenhyden, decided in chat on 2026-12-16: "D1 A, D2 A, D3 A, D4 as recommended, D5 as recommended, D6 accept" (about 09:45 KST) and "오늘 안으로 P17까지 완료하는 것을 목표로 하여 권장안을 검토하여 진행한다" (10:11 KST). D1 A is a requirement change: the native Antigravity parent/child observation is removed from AC-0079 (Spec revised the same day) because the Antigravity quota is 0% (`agy usage` 2026-12-15T22:44:23Z; resets 2026-12-18T09:56:55Z Gemini, 2026-12-20T07:54:22Z Claude and GPT), and it is carried as a follow-up obligation in `.agents/governance/provider-capability-matrix.md` (Antigravity Evidence Levels). AC-0079 is therefore `not-required`, decided by @buenhyden; it is not accepted, and its acceptance has no Antigravity coverage. Every other required row of AC-0079 is PASS or resolved: PASS E05 to E10, E12, E14, E15, E17 and E19 to E22, with E01 to E04 resolved by E19 to E22, E13 by E14 and E16 by E17. The Antigravity rows E11 and E18 keep their `NOT_RUN` text and are not rewritten; under TSK-0072's record of this decision, P17's Stage 03 retirement applies the same owner closure to them. With its only criterion `not-required`, this Task is completed.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0069 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0069 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0069 | in-progress | completed | #owner-decision-2026-12-16 |

##### Blockers and Decisions

- `store_identity.TABLES` (outside this request's allowed paths) fixes the forecast tables to `forecasts` and `outcomes`, so resumed attempts are kept as a JSON column of the one outcome instead of a new table.
- Gate over-selection is inferred from recorded phase shares, a hypothesis for review; selection data per run is not captured, and tool arguments are never kept by capture.
- The built-in command list for `missing-skill` is hand-maintained; an unknown built-in appears as a candidate until added.
- Owner decision of 2026-12-16 (`@buenhyden`, "2번으로 진행"): the Antigravity native observations are `DEFERRED (quota exhausted)`, the same treatment as Codex under Q13, and run after the quota resets. `agy usage` at 2026-12-15T22:44:23Z: Gemini weekly remaining 0%, reset 2026-12-18T09:56:55Z; Claude and GPT weekly remaining 0%, reset 2026-12-20T07:54:22Z. E11 and E18 stay `NOT_RUN`: a deferral is not PASS evidence and does not resolve a required row, so AC-0079 stays pending (SDLC).
- No question was asked in this change.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0079 | W78 | automated | New forecast tests on main code | unittest | `tests.validation.test_task_forecast` | 1 | FAIL | RED: 3 failures, 14 errors (no `plan`, `reader`, envelope, phases, generation; score created the store) | true | - |
| E02 | AC-0079 | W78 | automated | New observe tests on main code | unittest | `tests.validation.test_observe` | 1 | FAIL | RED: 1 failure (foreign store read), 3 errors (provider label, candidates, `cold_start`) | true | - |
| E03 | AC-0079 | W78 | automated | New analysis tests on main code | unittest | `tests.validation.test_session_analysis` | 1 | FAIL | RED: listing created the store; no `missing-skill` candidate | true | - |
| E04 | AC-0079 | W78 | automated | New native report assertion on main code | unittest | `tests.validation.test_work_dispatch -k native` | 1 | FAIL | RED: `KeyError: 'session'` | true | - |
| E05 | AC-0079 | W78 | automated | Branch `feat/a10-forecast-observability` | unittest | changed modules, every `tests/lib/hooks` and `tests/lib/ops` module, `test_surface_ownership`, `test_script_manifest` | 0 | PASS | GREEN: 1259 tests; the 115 tests of `test_secret_catalog`, `test_openbao_consumer_migration`, `test_root_resource_assessment` and `test_wiki_preparation` need `jsonschema`/`referencing`, absent from the system Python on main `9303ced61` too, and pass under the repository `.venv`; all others pass under the system Python | true | - |
| E06 | AC-0079 | W78 | automated | Changed Python | ruff | `ruff check`, `ruff format --check` | 0 | PASS | clean | true | - |
| E07 | AC-0079 | W78 | automated | This branch | manifest, governance contract | `check-script-manifest.py`; `check-agent-governance-contract.py` | 0 | PASS | no new script; contract failures 0 | true | - |
| E08 | AC-0079 | W78 | automated | Changed documents | document metadata, markdownlint | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `markdownlint-cli2` | 0 | PASS | 0 violations | true | - |
| E09 | AC-0079 | W78 | observation | Live canonical stores, generation 1 | read-only CLI | `task_forecast.py score`; `observe.py report`; `session_analysis.py status`, with a listing of store names, sizes, modes and mtimes before and after | 0 | PASS | listing unchanged; score 7 completed, 0 censored, `insufficient sample`, `cold_start` false, generation 1, phases n 0; report 165 events, forecast `resumed_outcomes` 0, no improvement candidate, report cost 1.48 s | true | - |
| E10 | AC-0079 | W78 | observation | This task's WBS | `task_forecast.py plan` | `plan wbs.json --concurrency 1` and `--concurrency 3` | 0 | PASS | see the worked example; not recorded in the live store | true | - |
| E11 | AC-0079 | W78 | observation | Antigravity native parent and child | owner session | native dispatch under `provider=antigravity` and its report | - | NOT_RUN | Owner session; only fixture tests cover the label | true | - |
| E12 | AC-0079 | W78 | observation | PR #1695 final head `9d6e04576` | GitHub Actions | hosted candidate selection and aggregate | 0 | PASS | `candidate-routing`, `candidate-core`, `candidate-documents`, `candidate-quality` passed; merged as `a87918695` | true | - |
| E13 | AC-0079 | W78 | automated | Review counterexample tests on `d478571e1` | unittest, repository `.venv` | `tests.validation.test_observe`, `tests.validation.test_session_analysis` | 1 | FAIL | RED: 2 errors (`native:<script>` echoed, no `unrecognised` label; `JSONDecodeError` aborted the report) and 1 failure (`missing-skill` had no `pattern_expires_at`) | true | - |
| E14 | AC-0079 | W78 | automated | Review fix on `feat/a10-forecast-observability` | unittest, repository `.venv` | `tests.validation.test_observe`, `tests.validation.test_session_analysis` | 0 | PASS | GREEN: 72 tests OK | true | E13 |
| E15 | AC-0079 | W78 | automated | Review fix | unittest, repository `.venv`; ruff; manifest; governance contract; metadata; markdownlint | the E05-E08 commands again | 0 | PASS | 1310 tests OK (1 skipped) under the `.venv`; ruff clean; manifest and contract 0 failures; metadata and markdownlint 0 violations | true | - |
| E16 | AC-0079 | W78 | automated | Synthetic native report with list and dict provider names | unittest | `unittest tests.validation.test_observe` | 1 | FAIL | Before the fix: `TypeError: unhashable type: 'list'` aborted the report | true | - |
| E17 | AC-0079 | W78 | automated | Same, after the fix | unittest | `unittest tests.validation.test_observe` | 0 | PASS | A non-string provider name is `unrecognised`; the native branch no longer overwrites the run name used in failure messages; session analysis, forecast and dispatch modules also OK | true | E16 |
| E18 | AC-0079 | W78 | observation | Owner subscription session (approved 2026-12-15), disposable worktree from main `0335a5bcd` | Antigravity CLI 1.5.30 `agy -p --output-format stream-json --print-timeout 240s`, default mode | native dispatch under `provider=antigravity` and its report | - | NOT_RUN | Not attempted: the account quota was spent by the TSK-0065 and TSK-0066 observations; later prompts were refused with `RESOURCE_EXHAUSTED (code 429): Individual quota reached` at 2026-12-15T11:20:34Z (`agy usage`: Gemini and Claude/GPT weekly limits 0%, resets 2026-12-18T09:56:55Z and 2026-12-20T07:54:22Z). No plan, claim or run record was written | true | - |
| E19 | AC-0079 | W78 | automated | Worktree `fix/antigravity-path-key` at `a02333b62` (`main` `29ee1e81d` merged), 2026-12-15, with the A10 change merged (`a87918695`); re-runs E01's command; resolves E01 | unittest, repository `.venv` Python 3.12.3 | `tests.validation.test_task_forecast` | 0 | PASS | GREEN: 29 tests OK | true | E01 |
| E20 | AC-0079 | W78 | automated | Worktree `fix/antigravity-path-key` at `a02333b62` (`main` `29ee1e81d` merged), 2026-12-15, with the A10 change merged (`a87918695`); re-runs E02's command; resolves E02 | unittest, repository `.venv` Python 3.12.3 | `tests.validation.test_observe` | 0 | PASS | GREEN: 32 tests OK | true | E02 |
| E21 | AC-0079 | W78 | automated | Worktree `fix/antigravity-path-key` at `a02333b62` (`main` `29ee1e81d` merged), 2026-12-15, with the A10 change merged (`a87918695`); re-runs E03's command; resolves E03 | unittest, repository `.venv` Python 3.12.3 | `tests.validation.test_session_analysis` | 0 | PASS | GREEN: 40 tests OK | true | E03 |
| E22 | AC-0079 | W78 | automated | Worktree `fix/antigravity-path-key` at `a02333b62` (`main` `29ee1e81d` merged), 2026-12-15, with the A10 change merged (`a87918695`); re-runs E04's command; resolves E04 | unittest, repository `.venv` Python 3.12.3 | `tests.validation.test_work_dispatch -k native` | 0 | PASS | GREEN: 7 tests OK | true | E04 |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0079 | accept | not-required | E05,E06,E07,E08,E09,E10,E12,E14,E15,E17,E19,E20,E21,E22 | #owner-decision-2026-12-16 | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- 2026-12-16: AC-0079 is `not-required` under the owner's D1 A requirement change, with no Antigravity coverage (#owner-decision-2026-12-16). The Antigravity observation is a follow-up obligation in the provider capability matrix; the items below are kept as written.

- Antigravity native parent/child observation (E11; the 2026-12-15 attempt E18 was blocked by the account quota), deferred by the owner on 2026-12-16 (`DEFERRED (quota exhausted)`); it resumes after the quota reset at 2026-12-18T09:56:55Z (Gemini) or 2026-12-20T07:54:22Z (Claude and GPT). Owner: `@buenhyden`. Hosted PR checks (E12) passed on PR #1695.
- A real forecast-to-outcome comparison sample from a recorded task; P17 cold start of the live stores stays with A12/P17.
- Owner accepted on 2026-12-15 ("b5 수용") subject to TSK-0069 E11 and E18 (Antigravity native parent and child, `NOT_RUN`); recorded as pending because an accepted criterion requires PASS evidence and no unresolved required observation (SDLC).

#### Handoff

##### Promotion Receipt

None: no runtime state changed.

##### Next Owner

Owner observation of E11 after the Antigravity quota reset (deferred 2026-12-16; E12 is PASS), then acceptance of AC-0079. Pending for A11: the existing pending criteria (AC-0077 hosted observation, A09 on its branch) stay apart from A11's own conditions.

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
