---
title: "Session Observability Maintenance"
version: "2.1.1"
type: "governance/workspace-maintenance-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
artifact_id: "WS-MNT-0002"
created: "2026-12-01"
---

# Session Observability Maintenance

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

How a person keeps session capture, scheduled session analysis, candidate expiry, run logs and improvement candidates healthy, and reads the observe report. Each tool's command line and output contract stays in its script; capture retains its agent-policy owner. Captures and candidates are evidence only, never memory, policy, approval or Task acceptance.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 대상 자산과 보존 기간(TTL)

##### Prerequisites

Included: `scripts/lib/hooks/session_capture.py`, `scripts/operations/session_analysis.py`, `scripts/operations/observe.py` and the session stores the [layout resolver](0003-shared-memory.md#store-layout-and-migration) names: `.workspace-capture/` before the layout migration, `.workspace-memory/` after it. Excluded: product services, backups and any approval, gate or Task acceptance. [Approval boundaries](../04.quality/0001-approval-boundaries.md) remain applicable.

##### Session capture

`scripts/lib/hooks/session_capture.py` records this workspace's user prompts
and visible final responses, with secret values masked, and event metadata from
the shared hook dispatcher into the session store
(`.workspace-memory/sessions.sqlite3`). Each text
is masked whole, cut to 16 KiB and masked again; a cut text has
`content_state` `truncated`. The directory is mode 0700 and excluded from Git
and backup. Text and its fingerprint are cleared 30 days after the event
(`content_state` `expired`) and the record is removed after 90 days, at
reconciliation and at each analysis run. Past a 256 MiB store only metadata is
kept (`content_state` `quota`). A failed tool call keeps its tool name and its
failure text, masked and cut to 4 KiB: Claude sends it through
`PostToolUseFailure`, Codex through `PostToolUse` when the shell exit is not 0.
Hidden reasoning, intermediate replies, tool input and successful tool output
are not copied, and no other personal session file is read. An event ID binds
the workspace, provider, session, event kind and the real occurrence: a native
turn or tool-use ID, else the transcript file identity and its byte size at the
event, else an ingress receipt that an identical retransmission reuses for 60
seconds. A `SessionStart` `source` such as `resume` names the kind of start
only, so two resumes at different transcript offsets are two events. The ID
never comes from captured text, a version or a body digest alone, and the
receipt digest is cleared at the first prune after its window. Rows stored before schema 5 keep
their IDs in the earlier namespace, which never collides with the current one;
a prompt row whose ID came from its text, from an older checkout, is rekeyed
on the next connection, and the next analysis run rewrites its references.
Schema 5 adds nullable `occurrence_id`, `native_kind`, `provider_surface`,
`model_name` and the shared memory plan contract 2.0.0 `field_observations`;
a field the hook payload does not carry is null and `unobserved`, a model name
is never stored as the provider version, and a stored ambiguous `gemini` row is
never re-tagged.
The first connection after an upgrade migrates an older store once: it adds the
ingest sequence, masks and cuts stored prompts again and replaces digests of
unmasked text. A linked worktree shares the primary checkout's store, so a
checkout on older code may still write a row without a sequence; the next
connection from current code adopts it the same way, and the analysis reads
it once.

```bash
python3 -m scripts.lib.hooks.session_capture status
python3 -m scripts.lib.hooks.session_capture reconcile
```

Each session's `completeness` in `status` is complete, partial or unavailable,
and `reason` says what is missing. Codex cannot separate user prompts in its
transcript format, so it is captured by hook only and stays partial; one end
hook alone never makes a capture complete. When `capture_failures` rises, read
the cause in `degraded.log` (`logs/degraded.log` after the layout migration).
A write the store state or generation gate refused (a fence, an older
generation, `verify_only` without its token) is logged as `gate_refused` with
its code and counted as `gate_refusals`, never as a capture failure; `status`
reads only and never creates or migrates a missing store. A capture failure never blocks
a hook result or development work. A capture is evidence only, never memory,
policy, approval or Task acceptance. A test that runs a real hook points
`HY_HOME_CAPTURE_DIR` at a temporary directory so no test session lands in the
operating capture.

##### Provider coverage and capture cost

The event ID names the source event only. Re-masking or re-cutting a stored
text, as the upgrade migration does, changes the stored body in place and
never creates a new event, and a second collection of the same source event is
ignored by its ID. A pending candidate, a promotion retry or a re-collection
never extends a content or record expiry.

| Provider | Capture route | Observed state |
| --- | --- | --- |
| Claude | `SessionStart`, `UserPromptSubmit`, `Stop`, `PreCompact`, `PostToolUseFailure` through the shared dispatcher | Captured; prompts and final responses can be complete |
| Codex | The same events, with a failed shell call through `PostToolUse` | Hook-only and partial; new native observations are deferred while its subscription is ended |
| Antigravity | `SessionStart`, `PreInvocation` (new user turn mapped to `UserPromptSubmit`), `PreToolUse`, `PostToolUse` with an `error` and `Stop` through its adapter's shared envelope, only when a `workspacePaths` entry is the canonical Git root of the payload `cwd` and of the checkout running the hook | Metadata only for capture (`conversationId`, `hookEventName`, `modelName`, `toolCall.id` and a failed tool's masked `error`; `lastUserInput` and tool arguments are not stored; surface, parent and tool result stay unobserved; no detached reconcile starts). Hook execution and capture were observed from 2026-12-18 to 2026-12-19: the private session store holds `SessionStart`, `PreInvocation`, `PreToolUse`, failed `PostToolUse` and `Stop` events of that period. The deny effect is not observed |

In the dispatcher the capture call is synchronous but bounded (a 1-second
busy wait and a non-blocking lock in the module), its stdout and stderr are
discarded and its exit is ignored, so it never changes a hook's output or
result. `Stop` and a `SessionStart` with source `resume` or `compact` start a
detached reconcile process with no output; its cost is not reported to the
provider and is not measured per run.

##### Hook inventory

Every hook the repository registers, as loaded from the tracked project files
(updated 2026-12-22). Each provider row runs
`scripts/hooks/agent-event-hook.sh`, directly or through a one-line
`.claude/hooks/*.sh` wrapper, so one event runs one dispatcher once. Timeouts
are seconds in every provider. The Provider Registry owns the bindings; the
renderer writes `.agents/hooks.json` from it.

| Provider | Event | Matcher | Handler in the dispatcher | Output (stdout) | Exit | Timeout |
| --- | --- | --- | --- | --- | --- | --- |
| Claude, Codex | `SessionStart` | `*` | intake context; `resume`/`compact` invalidates the request binding; capture | `additionalContext` | 0 | 15 |
| Claude | `PreToolUse` | `Bash\|Read\|Glob\|Grep\|Edit\|Write\|NotebookEdit\|AskUserQuestion` | payload decode, request brief guard, hook rules, folder guides, question ledger | `permissionDecision` `deny` or `additionalContext` | 0; 2 when the handler itself fails; Claude `onFailure: block` | 30 |
| Codex | `PreToolUse` | `Bash\|apply_patch\|exec` | the same | `permissionDecision` `deny` or `additionalContext` | as Claude | 30 |
| Claude | `PostToolUse` | `Write\|Edit\|NotebookEdit\|AskUserQuestion` | question ledger; changed-file checks (`post-tool-validate.sh --check` including `.py`/`.pyi` Ruff and optional `.md` markdownlint-cli2) | `additionalContext` | 0 | 30 |
| Codex | `PostToolUse` | `Bash\|apply_patch\|exec` | the same, plus capture of a failed shell call | `additionalContext` | 0 | 30 |
| Claude | `PostToolUseFailure` | `*` | question ledger; capture | none | 0 | 10 |
| Claude, Codex | `UserPromptSubmit` | `*` (Codex: none) | request observation, skill routing; capture | `additionalContext`, or `decision: block` over 1 MiB | 0 | 10 |
| Claude | `PreCompact` | `*` | request invalidation; capture | plain text, which Claude uses as instructions for the compaction summary | 0 | 10 |
| Codex | `PreCompact` | `*` | request invalidation; capture | `systemMessage` | 0 | 10 |
| Claude, Codex | `Stop` | `*` (Codex: none) | logical-commit gate, reminder; capture and a detached reconcile | `decision: block` with `reason`, or `systemMessage` | 0 | 30 |
| Antigravity | `SessionStart` | none | intake context; capture | `injectSteps` | 0 | 15 |
| Antigravity | `PreInvocation` | none | new user turn (`invocationNum == 0` with newly observed `lastUserInput`) mapped to `UserPromptSubmit` for request observation, skill routing and capture; follow-up calls no-op | `injectSteps`, `terminationBehavior: terminate` over 1 MiB, or `{}` on follow-up | 0 | 10 |
| Antigravity | `PreToolUse` | `*` | adapter envelope, then the shared `PreToolUse` handlers; capture | `decision` `allow` or `deny`, `deny` on any internal error | 0 | 30 |
| Antigravity | `PostToolUse` | `*` | capture of a tool `error` only | `{}`, also on error | 0 | 10 |
| Antigravity | `Stop` | none | capture of the response end only | `{}`, also on error | 0 | 10 |

Antigravity `PostInvocation` is not bound and answers `{}`. `PreInvocation` is
gated per session on `invocationNum == 0` with a new `lastUserInput` so
follow-up model calls inside the same turn never rotate an active request brief.
Its `Stop` ends one response and is never the evidence of a task end or
a writer drain. Codex blocks only with `permissionDecision: "deny"` or
`decision: "block"`; `continue: false`, `permissionDecision: "ask"`,
`stopReason` and `suppressOutput` are not used. `.codex/config.toml` declares
no hooks, so `.codex/hooks.json` is the only Codex hook source.

The blocking path parses the payload and reads local state and Git only: no
network, model call, session analysis, full document check or test suite.
`PostToolUse` checks only the edited files, with a missing linter reported as
`NOT_RUN`. Capture is a bounded enqueue whose output and exit never reach the
provider; the session analysis runs on its schedule. A dispatcher started
without a provider project variable uses the checkout holding the script,
never the hook process working directory; the payload `cwd` is used only for
what the tool itself touches, such as the push guard. Wall time on this host
with temporary stores (3 runs each): Claude `PreToolUse` Read 91-101 ms,
`SessionStart` 160-175 ms, `Stop` 207-245 ms; Antigravity `PreToolUse` 257-274
ms and `PostToolUse` 131-138 ms. Native timeout, crash and malformed-output
behaviour is not observed for Antigravity, and a deny printed by this handler
does not prove the provider fails closed when the handler cannot start.

Outside the provider hooks:

| Surface | Trigger | What runs |
| --- | --- | --- |
| Git `pre-commit` (pre-commit shim in the common `.git/hooks`; no `core.hooksPath`) | `git commit` | `.pre-commit-config.yaml` on the staged files only |
| Git `commit-msg` | `git commit` | `commitizen` message check |
| Git `pre-push` (`scripts/hooks/install-pre-push-guard.sh` wrapper) | `git push` | `scripts/hooks/pre-push-guard.sh` only: refuses an update or deletion of `refs/heads/main` and malformed ref input; no pre-commit stage declares `pre-push`, so no candidate check runs twice |
| GitHub Actions | `ci-quality.yml` on push and pull request, `greetings.yml`, `pr-labeler.yml`, `stale.yml` on schedule, `publish-release.yml` on manual dispatch | the remote CI gate repeats the shared checks, because local Git hooks can be bypassed |

No tool named `gitdml` is installed on this host (`command -v gitdml` finds
nothing), so no configuration names it. The ordinary refusals are fixed
rules: the push guard refuses any update or deletion of `main`, the Claude
native permission deny refuses a forced push and a push naming `main`, and the
shared `PreToolUse` rules refuse `git commit --no-verify` and an implicit push
of `main` and warn on a forced push; a tag deletion is not refused locally. No
exact-ref/OID exception exists for the one-time cutover and none is added
here: one would be a separately approved change limited to the named refs and
OIDs and revoked afterwards, never a disabled hook or an unrestricted
permission. User-level hooks outside this repository are not
inventoried here and are not changed by it.

#### 정기 점검 및 분석 절차

##### Scheduled session analysis

`scripts/operations/session_analysis.py` analyses the capture with
deterministic rules and no language model (owner decision, 2026-11-18). It
turns repeated prompts (the same normalized text three or more times within the
30-day content), three or more corrections right after a visible response,
three or more tool failures with the same tool and first failure line,
three or more `/name` invocations of a name that is neither a canonical skill
nor a listed built-in command (`missing-skill`, keyed by the name only),
incomplete sessions and capture failures into candidates, each with its source
event IDs, frequency, condition, proposal, risk and acceptance test. Source
events only accumulate; `candidates` counts those whose record expired as
`source_expired`. A candidate's captured `pattern` clears with its content, and a
candidate is removed at the earliest of 90 days after creation, 30 days after
its decision and its earliest source record's 90 days; a time at or past the
expiry is expired. A Task link, a pending decision, a pending promotion or new
source events never extend it (ENVIRONMENT-CONSTRAINTS R146), and listing,
review, link, effect, promotion and retry all apply the expiry first. The
analysis never reads captured content past its 30 days, even before a prune. Results go
to the analysis store (`analysis.sqlite3` beside the session store); the last
run's state goes to `analysis-status.json` (under `runtime/` after the layout
migration) and the systemd journal.

```bash
python3 scripts/operations/session_analysis.py install-timer
python3 scripts/operations/session_analysis.py run
python3 scripts/operations/session_analysis.py status
python3 scripts/operations/session_analysis.py candidates
python3 scripts/operations/session_analysis.py decide "<candidate ID>" rejected --owner "<reviewer>"
python3 scripts/operations/session_analysis.py promote
python3 scripts/operations/session_analysis.py promote --include-earlier
python3 scripts/operations/session_analysis.py link "<candidate ID>" --task --check "<evidence row>"
python3 scripts/operations/session_analysis.py effect "<candidate ID>" unchanged --sample 3
```

`install-timer` installs the user systemd timer
`hy-home-session-analysis-<workspace key>.timer` for 03:00 Asia/Seoul daily, and
`Persistent=true` catches up a missed run at the next start. The key is derived
from the checkout path, the service names that working directory and its
capture store, and the command refuses a linked worktree. It moves this
checkout's earlier fixed-name `hy-home-session-analysis` unit and leaves one
that names another checkout. The service has no `Restart`, so a failure does
not repeat. A run reads at most 5,000 events after its ingest-sequence cursor
and the failure log after its byte offset, and commits both with its
candidates, so an event in the same second as the last run is still read once;
`status` shows `cursor_start`, `cursor_end` and the unread `backlog`, which the
next run continues. While a lease holds, a duplicate
run exits 75; a run that lost its lease writes nothing (fenced), and SIGTERM is
recorded as a cancellation. `decide ... accepted` records the decision and the
whole promotion request together, then writes it through the memory CLI as one
unreviewed `candidate` record; the record holds the reviewed proposal, never the
captured prompt text, and names its source events with their content expiry.
If that write is refused the intent stays `pending` with its reason and the
command exits 1; rerun `promote`, which reuses the same request key, so a lost
receipt neither writes twice nor revives an erased record. A candidate whose
reviewed fields changed is marked `stale` and not promoted.
`--include-earlier` first records intents for candidates accepted before the
outbox existed; run it only on the owner's decision. Making the record
`current` still needs owner review and a source pin, and a policy, skill or
checker changes only through a separate Task and approval. `link` ties an
accepted candidate to the Task that carries its change and the evidence row
that checks it; `effect` records `improved`, `unchanged` or `worsened` only
after a later comparison with the sample size it used. Until then the effect is
null and counted as unobserved, never as a success or a zero. Missing capture or a failed analysis never blocks a commit, push
or other work. Remove the timer with
`systemctl --user disable --now hy-home-session-analysis-<workspace key>.timer`.

##### Observe report

`scripts/operations/observe.py report` counts what happened in a time window
(default the last 24 hours) across the capture store, session analysis runs,
forecast outcomes, shell and native dispatch reports (native ones from the dispatcher's state folder) and the journals of `hyhome-backup.service`
and this checkout's `hy-home-session-analysis-<workspace key>.service`. Each failure names its owner document
and next step: backup failures go to RUN-0021, the others to this guide.
Journal lines are counted, never copied, and no log text, prompt or secret is
moved. The report records its own run time as observation cost and lists what it
cannot measure (queue wait outside dispatch, context loading, billed cost). An unreadable
store, a journal that hides lines, and a daily unit with no run in 29 hours
(allowing a 30-minute timer delay and up to 4 hours of run time) are reported as
failures, not as zero. A `degraded.log` line marked `gate_refused` (a write the
state or generation gate refused) is counted as `gate_refusals`, not as a
capture failure. Runs of the analysis unit under its earlier fixed name
count for the current unit. Dispatch reports are worker-writable, so only fields of
the fixed format are copied. A unit that failed before it started (brief, plan
or admission refusal) counts as `blocked`, and a run with only such units is
`blocked`, not `failed`. Dispatch also shows run and unit seconds, the wait from
run start to each unit start, and per provider the CLI's own cost estimate,
turns and units whose cost it did not report; billed cost stays unmeasured. The
analysis `chain` counts candidates from source events through review, Task
link and effect, with unobserved effects apart. Execution, waiting, schedule and expiry are separate states. Each watched
unit shows its timer's last trigger and next run and the service's last
result, and a timer with no next run is a failure. Analysis runs are counted
by trigger, so a manual run never stands in for the scheduled one; whether a
backup run came from its timer or by hand stays unmeasured. `expiry` counts
candidates already past the 90-day or 30-day limit and captured text past its
expiry, which the next analysis run deletes, and the promotion outbox by
state; a backlog is a failure. `forecast` shows the completed sample and
labels it `insufficient sample` below 20, which is a state, not a missing
feature; with no completed sample it is `cold_start`, and outcomes made of
resumed attempts are counted as `resumed_outcomes`, one sample each. A store
holding a table of another purpose is reported unavailable and left
byte-for-byte unchanged; the report never creates a missing store. A native
unit is counted under `native:<provider>` (claude, codex or antigravity) from
its parent's provider; one without a known provider stays `native`, never
pooled into another. `improvement_candidates` lists, for human review only,
task types whose recorded `check` phase took more than half the phase time in
at least 3 completed tasks (`gate-over-selection`); the report neither stores
nor promotes them, and a change follows a reviewed Task. The report is not a
check or an approval, and each failure is resolved in its owner record.

```bash
python3 scripts/operations/observe.py report --since 2026-11-12T00:00:00+00:00
```

#### 장애 복구 및 롤백 절차

Each failure names its owner document and next step: backup failures go to RUN-0021, the others to this guide ([Observe report](#observe-report)). A refused promotion write stays `pending` with its reason; rerun `promote`, which reuses the same request key. The analysis service has no `Restart`, so a failed run does not repeat; `Persistent=true` catches up a missed run at the next start, and the next run continues from its cursor ([Scheduled session analysis](#scheduled-session-analysis)).

##### Verification

Run `python3 -m scripts.lib.hooks.session_capture status` and `python3 scripts/operations/session_analysis.py status`; a failure is resolved in its owner record. This guide executes no maintenance command and completes no runtime or owner acceptance.

###### Refresh Triggers
<!-- core-payload-level:4 -->

- A command, store path, retention period or exit code of a tool above changes.
- A tool is added to or retired from the session observability set.

#### 중단 조건(Stop Conditions)

- While a lease holds, a duplicate analysis run exits 75; a run that lost its lease writes nothing ([Scheduled session analysis](#scheduled-session-analysis)).
- `install-timer` refuses a linked worktree ([Scheduled session analysis](#scheduled-session-analysis)).
- `status` reads only and never creates or migrates a missing store ([Session capture](#session-capture)); the observe report never creates a missing store and leaves a store of another purpose unchanged ([Observe report](#observe-report)).
- Missing capture or a failed analysis never blocks a commit, push or other work; a failure is resolved in its owner record.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

- [Harness maintenance](0001-harness-maintenance.md)
- [Shared memory maintenance](0003-shared-memory.md)
- [Task execution maintenance](0004-task-execution.md)
- [RUN-0021 Backup and Restore](../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)
- [Environment constraints](../../../.agents/governance/environment-constraints.md)

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
