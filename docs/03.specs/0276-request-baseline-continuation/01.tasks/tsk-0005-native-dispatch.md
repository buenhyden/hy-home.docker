---
title: "Native Dispatch Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0005"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-01"
---

# Native Dispatch Task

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

Own AC-0006 and W5 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-01 the user asked, in this chat, to run `prompts/docker/C03-PARALLEL.md` of package 3.2.0 (findings D-11 and D32-CARRY-01) through merge. Work ran on branch `feat/c03-native-dispatch` from `main` `f90472d38`; brief c03-native revisions 1 and 2 bound the changed files, with dispatch scope for the two documents the native children owned. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Replaced: `work_dispatch` started provider workers itself (`claude --print`, `codex exec`, a USD cap, credential binds, and for Codex a `pasta` network namespace). That route is retired. A plan unit is a shell `command` (unchanged) or a `native` unit with a role. For a native unit the parent session calls `claim` (brief dispatch check for every owned path, leases with fencing generations, envelope printed for the child), hands the envelope to a subagent of its own provider session, then `settle --child ID` (changed paths since the claim, HEAD and lease checked; a change under another unit's owned path is that unit's, one outside every owned path is refused; leases freed) or `release` to cancel; `integrate` runs the plan's integration checks once every native unit succeeded and writes the run report. A plan naming `provider` is refused, and a plan holds only shell or only native units.
- Independent review (E10) found that settle credited a change to any sibling in the plan, that the claim snapshot missed ignored files, `.git/config` and hooks, index-only and mode-only changes, that the claim records sat in a work-tree directory a child could rewrite, that native integration had no process-group kill or cancel and no check of changes after the last settle, and that the native timeout, concurrent claims and release of a settled unit were unchecked. Fixed: a running sibling accounts for its owned paths and a settled one only for the exact paths it settled; the snapshot adds ignored files, the index state, the mode, `.git/config` and `.git/hooks`, and uses `os.fsdecode`; an owned symlink is refused; native state lives outside the work tree (`$XDG_STATE_HOME/hy-home/dispatch` by default) and a work-tree state directory is refused; a claim record is created atomically; the timeout is bounded to 1 to 86400 seconds; release refuses a settled unit; integrate refuses any change since the first claim that no settled unit recorded, honours `cancel`, and kills a timed-out check's process group; native claim records expire by age. ENVIRONMENT-CONSTRAINTS R156, R158, R159 and R168 and the harness guide state these rules. Remaining limits: changes inside an ignored or nested-repository directory are not seen; two children writing into each other's owned paths cannot be told apart; native run reports are not yet read by `observe` (C09).
- Removed: `scripts/lib/ops/dispatch_providers.py` and its test, the provider and egress path of `dispatch_process` (`provider` parameter, `BLOCKED_RANGES`, `_egress_limited` and helpers), the provider branches of `run`, and their manifest and workflow-contract entries. `observe` keeps reading earlier CLI run reports by a local name list until those runs expire.
- Kept: shell units with their worktree, bubblewrap boundary without network, admission, leases, fencing, cancellation, timeouts and integration on the base; earlier CLI worker results (TSK-0110 E22, E23, E30) stay as that route's history and are not counted for this one.
- Found by the first real use: `_validate` applied the shell worker's 600 s resource budget to native units, which start no local process; native units are now exempt, with a regression. `expire_runs` matched only timestamped run names, so native runs and their claim records would never expire; they now expire with their report, with a regression.
- Real native run (this Claude Code CLI 2.1.333 session, 2026-12-01): one plan with two native units owning `.agents/governance/environment-constraints.md` and `docs/00.workspace/06.maintenance/harness-maintenance.md`. Both were claimed at 08:37:36Z, and two `doc-writer` Agent children were started in the same turn and ran in the background together; the provider reported their completion after 22 s and 29 s. Both settled `succeeded` with only their own file changed; integration ran the link, metadata and governance-contract checks and passed. Claim-to-settle windows were 0.0 to 127.3 s and 0.2 to 127.4 s. The provider-issued child ids are kept in the run's local state, not in this record.
- Observed boundary: one child wrote its file with a Python script through Bash instead of the Edit tool, so the per-edit brief check did not see that write (the reported unrecognized-write gap, AGENTIC R63); `settle` still verified that only the owned path changed. The other child used the Edit tool.
- Environment rules R156, R168 and R173 and the harness guide's dispatch section were rewritten by those children; the parent reviewed both diffs and amended them after the review fixes.
- Repeated real run on the final code (E14): two native units owning `c03-probe/a.txt` and `c03-probe/b.txt`, two `doc-writer` children started in one turn wrote with the Write tool at 09:13:08Z and slept 15 s together; both settled `succeeded` with only their own file, and integration passed. An earlier attempt of this repeat (fence generation 1) was released unsettled after a parent shell error removed the files before settling; it is not counted. The probe files were removed afterwards.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0005 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0005 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0005 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Native children work in the shared work tree, not in an isolated worktree: the per-edit brief check sees a child's edit there with its agent id and requires dispatch scope, which an isolated worktree path would not match. Ownership is therefore checked at settle against a snapshot of the work tree taken at claim; the parent must not edit while children run, because such an edit counts as outside every owned path.
- A child's completion arrives in the parent as a new prompt event, which rotates the request revision; a sibling still running then needs the parent to bind the brief again before its next edit. In both real runs each child wrote before the other's completion arrived.
- A Codex native run was not made: it spends the account's usage and needs the owner's approval.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0006 | W5 | automated | New native tests before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_work_dispatch` | 1 | FAIL | Witnessed RED: 6 errors and 2 failures (no `claim`, `settle`, `release`, `integrate_native`; native plans not validated) | true | - |
| E02 | AC-0006 | W5 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_work_dispatch` | 0 | PASS | 40 tests OK | true | E01 |
| E03 | AC-0006 | W5 | automated | Expiry regression before the fix | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_work_dispatch -k expire` | 1 | FAIL | Witnessed RED: a native run and its records were kept | true | - |
| E04 | AC-0006 | W5 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_work_dispatch -k expire` | 0 | PASS | 2 tests OK | true | E03 |
| E05 | AC-0006 | W5 | automated | Final candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_work_dispatch tests.lib.ops.test_dispatch_process tests.validation.test_observe tests.validation.test_session_analysis tests.lib.test_surface_ownership tests.lib.gate.test_github_workflow_contract tests.validation.test_ci_gate_plan` | 0 | PASS | 266 tests OK; 1 opt-in host boundary test skipped and NOT_RUN | true | - |
| E06 | AC-0006 | W5 | automated | Final candidate | Python 3.12 (.venv), ruff | `check-script-manifest.py`; `ruff check scripts tests`; `ruff format` | 0 | PASS | Manifest valid; lint clean | true | - |
| E07 | AC-0006 | W5 | observation | First real `claim` of the native plan, 2026-12-01 | `work_dispatch.py claim` | `work_dispatch.py --state-dir <scratch> claim PLAN constraints` | 2 | FAIL | `timeout must fit resource_budget runtime at most600s`: the shell budget applied to a native unit | true | - |
| E08 | AC-0006 | W5 | observation | Same plan after the fix, this Claude Code CLI 2.1.333 session | `work_dispatch.py claim` | `work_dispatch.py --state-dir <scratch> claim PLAN constraints` | 0 | PASS | Both units claimed; two Agent tool `doc-writer` children started in one turn ran in the background together and completed after 22 s and 29 s; both `settle` calls `succeeded` with only their owned file changed; `integrate` passed (links, metadata, governance contract); claim-to-settle windows overlapped | true | E07 |
| E09 | AC-0006 | W5 | observation | Codex CLI 0.172.0 native subagents | - | Two Codex native children under the same plan | - | NOT_RUN | Spends the account's usage and needs the owner's approval | false | - |
| E10 | AC-0006 | W5 | review | Candidate diff before the review fixes | Claude Code code-reviewer subagent, Read/Grep/Glob only | - | - | PASS | 2 high, 4 medium and 2 low findings, fixed as in Work Performed; the stated limits remain | true | - |
| E11 | AC-0006 | W5 | automated | Review regressions before the fixes | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_work_dispatch` | 1 | FAIL | Witnessed RED: 14 failures (sibling credit, ignored, Git control, index, mode and link changes, work-tree state, timeouts, double claim, release, unsettled change, cancel and group kill, mixed plan) | true | - |
| E12 | AC-0006 | W5 | automated | Candidate after the fixes | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_work_dispatch` | 0 | PASS | 47 tests OK | true | E11 |
| E13 | AC-0006 | W5 | automated | Final candidate | Python 3.12 (.venv) unittest; ruff | The suites of E05; `ruff check scripts tests` | 0 | PASS | 273 tests OK; 1 opt-in host boundary test skipped and NOT_RUN; lint clean | true | - |
| E14 | AC-0006 | W5 | observation | Final candidate, this Claude Code CLI 2.1.333 session, 2026-12-01 | `work_dispatch.py claim`, `settle`, `integrate`; Agent tool `doc-writer` children | Two claims, two background children in one turn, two settles, one integrate | 0 | PASS | Both `succeeded` with only their owned file; claim-to-settle windows 0.0 to 42.8 s and 0.2 to 42.9 s; both writes at 09:13:08Z; integration passed | true | - |

##### Resolution Links

E02 resolves E01, E04 resolves E03, E08 resolves E07 (the same claim on the same plan after the budget fix), and E12 resolves E11. E08 ran before the review fixes; E14 repeats the native run on the final code.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0006 | accept | accepted | E04,E06,E10,E12,E13,E14 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-02. Owner acceptance. A Codex native run (E09) is optional and waits for the owner's approval. SPEC-0212 criterion 166 (TSK-0110) still needs the owner's acceptance; this Task supplies the native route its remaining condition named.

#### Handoff

##### Promotion Receipt

`scripts/operations/work_dispatch.py` owns native brokering; ENVIRONMENT-CONSTRAINTS R156, R168 and R173 and the harness maintenance guide own the rule and the operator text.

##### Next Owner

@buenhyden for acceptance. The next input for this workspace is C03A-SKILLS; it is not executed automatically.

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
