---
title: "Hook Contract and Cost Task"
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
artifact_id: "SPEC-0276-TSK-0004"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-01"
---

# Hook Contract and Cost Task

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

Own AC-0005 and W4 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-01 the user asked, in this chat, to run `prompts/docker/C02A-HOOKS.md` of package 3.2.0 (findings D32-HOOK-01 to D32-HOOK-04) through merge. Work ran on branch `fix/c02a-hook-contract-cost` from `main` `0276158b9`; brief c02a-hooks revisions 1 and 2 bound the changed files (revision 2 after the request was sent again unchanged). Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Rule envelope (D32-HOOK-01): a matching rule used to add its whole document (2.0 to 3.5 KiB each; a Stage document edit added about 6.3 KB). `hook_rules` now builds a short message from the rule's existing `title`, its id and its file path, so no frontmatter field or Registry change was needed. One PreToolUse event's advisory guidance is capped at 2 KiB, and anything cut is named; denials are never shortened. The dispatcher's own Stage-document paragraph is removed, so the two Stage rules are the one notice for that edit.
- Policy mismatches (D32-HOOK-02): `warn-governance-memory-edit` watched the missing `02.process/sdlc.md` and now watches `03.process/sdlc.md`. `block-unpinned-gha-action` blocked only branch names while its body allowed tags; it now blocks any remote `uses:` ref that is not a full 40-character SHA, with local `./` and `docker://` references left to the supply-chain checks; all 21 current references comply. `warn-korean-in-governance` ignores a level-2 or level-3 heading written only in Hangul, so the common contract headings no longer trigger it. `warn-hook-parity-edit` names the changed-closure plan instead of three repeated commands. The Stop rule's `enabled` value is now honoured by the dispatcher (`stop_rule_enabled`; only an explicit `false` turns the gate off). The two enabled safety rules that were still `draft` are `active`.
- Bounds (D32-HOOK-03): the dispatcher read stdin with `cat`; it now reads at most 1 MiB plus one byte, so the decoder refuses an oversized pre-tool input. `degraded.log` was append-only and `status` read it whole; it now keeps two generations of at most 64 KiB, drops a generation whose first line is past 30 days, is created 0600 without following a link, and `status` and `observe` read only bounded tails through `degraded_lines`.
- Missing tools (D32-HOOK-04): post-edit `shellcheck` or `yamllint` absence printed `SKIPPED` and was discarded on exit 0. It now prints `NOT_RUN` with the commit and CI gates named, and the dispatcher reports each missing tool once per session (`folder_guides.once`, reset on compaction). These post-edit linters are early feedback; the commit and CI gates still own them.
- Timeouts: measured on this host (5 runs each, temporary state): SessionStart 152 ms, UserPromptSubmit 137 ms, PreToolUse 61 to 85 ms, PostToolUse 94 ms, Stop 209 ms, PreCompact 157 ms (medians). Stop runs no QA and does not fail closed, so its 600 s cap became 30 s in the Registry and both native files; the other caps are kept.
- Test isolation: the routing tests' `_event` now always uses a temporary state and capture directory, so hook tests no longer write the user's own state (the C02 review's remaining low finding).
- Correction to C02 (TSK-0106 E18): a Registry-to-native matcher parity check already existed as `test_native_hook_files_match_the_registry`; it passed for the C02 NotebookEdit change and for this Stop timeout change.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0004 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0004 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0004 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Advisory deduplication is per event (one notice per rule, one budget); repeated identical advisories across events of one session are not suppressed, because each is now about 150 bytes. A denial is evaluated on every call.
- The fixed-counter form for capture failures was not adopted: `observe` counts failures inside a time window, which a counter cannot answer, so the design's bounded two-file form is used.
- Input past the 1 MiB limit is no longer parseable: PreToolUse and PostToolUse are refused by the decoder, a request is refused so it never runs under the previous brief, and a Stop reports its logical-commit gate as NOT_RUN instead of blocking every retry it can no longer recognise.
- Residuals from the review, kept: the hook's early pin check reads one line, so a block scalar with the ref on the next line or an Edit that changes only the ref is left to the parsed-YAML workflow contract, which requires a full SHA; two writers rotating the failure log at once can drop one generation; `session_analysis` reads the live generation only, so lines written just before a rotation can be missed by its cursor; `folder_guides.once` is not locked, so two concurrent hooks can show a notice twice; a provider whose stdin pipe closes early after 1 MiB is not observed; the 2 KiB bound covers rule and dispatcher advisories, not folder-guide text, which has its own 16 KiB once-per-session bound.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0005 | W4 | automated | New rule tests before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.hooks.test_hook_rules` | 1 | FAIL | Witnessed RED: 25 failures and 1 error (full bodies of 2 to 3.5 KiB, draft enabled rules, old sdlc path, tags allowed, headings warned, no `stop_rule_enabled`) | true | - |
| E02 | AC-0005 | W4 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.hooks.test_hook_rules` | 0 | PASS | 6 tests OK | true | E01 |
| E03 | AC-0005 | W4 | automated | New failure-log test before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.hooks.test_session_capture -k failure_log` | 1 | FAIL | Witnessed RED: `DEGRADED_LOG` absent | true | - |
| E04 | AC-0005 | W4 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.hooks.test_session_capture -k failure_log` | 0 | PASS | 1 test OK | true | E03 |
| E05 | AC-0005 | W4 | automated | Final candidate | Python 3.12 (.venv) unittest | `python -m unittest` over the hook rule, request brief, tool payload, folder guide, capture, observe, routing, validator entrypoint, gate plan, workflow contract, surface ownership and session analysis suites | 0 | PASS | See Resolution Links | true | - |
| E06 | AC-0005 | W4 | automated | Final candidate | Python 3.12 (.venv) | `check-agent-governance-contract.py --mode repository --section all`; `provider_surface_renderer.py --check`; `check-script-manifest.py` | 0 | PASS | Contract failures 0, renderer drift 0, manifest valid | true | - |
| E07 | AC-0005 | W4 | observation | Dispatcher on `main` 0276158b9 plus the candidate, temporary state, 2026-12-01 | Python 3.12 timing harness, 5 runs | Each event through `agent-event-hook.sh` | 0 | PASS | Medians as in Work Performed; a bound Stage-document edit carries 338 bytes of advisory (470 bytes in all) at a 114 ms median; Stop 0.3 s | true | - |
| E08 | AC-0005 | W4 | observation | This Claude Code CLI 2.1.333 session, 2026-12-01 | Native hooks of this repository | Edits during this Task | 0 | PASS | Native PreToolUse output carried the short rule messages (`WARNING: Stage document edit (rule ...)`) instead of rule documents | true | - |
| E09 | AC-0005 | W4 | observation | Codex CLI 0.172.0 | - | A Codex session's hook output under the candidate | - | NOT_RUN | A Codex probe spends the account's usage and needs the owner's approval; the dispatcher regressions cover the Codex output shape only | false | - |
| E10 | AC-0005 | W4 | review | Candidate diff before the review fixes | Claude Code code-reviewer subagent, Read/Grep/Glob only | - | - | PASS | No blocker or high; 1 medium fixed: the bounded read let a request over 1 MiB keep the previous brief, now refused (E11, E12). Lows fixed: the omission line counted inside 2 KiB, an oversized legacy log rotated to its last 64 KiB, the incoming line counted in the size check, a timezone-less stamp tolerated, a quoted `uses` key and a space before the colon blocked, and both new dispatcher tests made host-independent and able to fail. Lows kept as residuals in Blockers and Decisions | true | - |
| E11 | AC-0005 | W4 | automated | `HEAD` 0276158b9 dispatcher with a 1 MiB request and Stop payload, temporary state | Python 3.12 harness | `bash agent-event-hook.sh UserPromptSubmit` and `Stop` from `git show HEAD:` | 0 | FAIL | Witnessed RED: the request was not refused and Stop blocked without a NOT_RUN note | true | - |
| E12 | AC-0005 | W4 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_agent_governance_ci_routing -k oversized` | 0 | PASS | Pre-tool deny, request refused, Stop gate reported NOT_RUN | true | - |
| E13 | AC-0005 | W4 | automated | `HEAD` 1ae4ba548 dispatcher with a 1 MiB request and Stop payload, temporary state, 2026-12-02 | Python 3.12 harness | `bash agent-event-hook.sh UserPromptSubmit` and `Stop` from `git show HEAD:` | 0 | PASS | The 1 MiB request was refused (`decision: block`); Stop did not block and reported its gate as NOT_RUN | true | E11 |

##### Resolution Links

E02 resolves E01 and E04 resolves E03. E05 ran 411 tests with exit 0 and no skip; ruff check and format and shellcheck were clean. E11 is the pre-change dispatcher, not this check, so E12 cannot resolve it under the same-check rule; it records the witnessed difference. E13 resolves E11: the same harness on `HEAD` 1ae4ba548 refuses the request and reports Stop as NOT_RUN. The advisory-bound and once-per-session NOT_RUN regressions were written with the change and have no witnessed RED.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0005 | accept | accepted | E02,E04,E05,E06,E07,E08,E10,E12 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-02. Owner acceptance. A Codex native observation (E09) is optional and waits for the owner's approval.

#### Handoff

##### Promotion Receipt

`scripts/hooks/hook_rules.py` and the dispatcher own the envelope, bounds and Stop enablement; `session_capture` owns the failure log; the Registry owns the timeouts.

##### Next Owner

@buenhyden for acceptance. The next input for this workspace is C03-PARALLEL; it is not executed automatically.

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
