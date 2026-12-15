---
title: "A01 Reconcile Task for Package 6.1.0"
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
artifact_id: "SPEC-0276-TSK-0057"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-13"
---

# A01 Reconcile Task for Package 6.1.0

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

Own AC-0067 and W66 in the [Spec](../spec.md) and [Plan](../plan.md): step 1 of 16 (`docker/A01-RECONCILE`) of the governance precutover package 6.1.0. It fixes one execution baseline for the Docker steps: current HEAD and delta, preserved completions, active obligations and owners, the refs and pins that A12 must convert, the `.workspace` migration, and the step order. It runs no renumbering, Git history reset or external action.

##### Inputs and Authority

The owner entered the package on 2026-12-13 with the order of `INPUT-ORDER.md` (Docker, 16 steps) and added an architecture and archive template contract (A02B), placed after A02A. The package lives at `.workspace/workspace-governance-precutover-6.1.0-20261211/` (moved from `_workspace/` under its decision Q12); its manifest names version 6.1.0, `buenhyden/hy-home.docker`, branch `main`, audit head `885070be473f`. The package is request input, not a durable authority: its rules reach durable owners in later steps.

#### Execution Log

##### Work Performed

###### Baseline and delta (2026-12-13 00:3x KST)

- Repository: root and common dir `.git`, branch `main` at `759ad06b1`, upstream `origin/main`, clean tree.
- Since the audit head `885070be473f`: 182 commits, 95 files, 52 merged PRs (v20 product and operations work: n8n, Gateway, Gmail, search gates, Traefik routes, records). No governance surface changed: `.agents`, `docs/00.workspace`, `docs/99.templates`, the document and agent governance libraries, hooks, `.claude`, `.codex`, `AGENTS.md` and `CLAUDE.md` are byte-identical to the audit head, so the package's governance audit applies as written.
- Providers on Linux .13: Claude Code (this session), Codex CLI (subscription ended 2026-12-12), Antigravity `agy` 1.5.30 with `~/.gemini/antigravity`. No tracked file names Antigravity yet.

###### Preserved completions

The 30 rows of the package exclusion ledger stay excluded from reimplementation (19 `EX-D40-*` over C02 to C11, 6 `DOCKER-600-EX-*`, 5 `DOCKER-610-EX-*`), within their recorded source, test, observation and acceptance limits. Also preserved: #1618 (Spec history limited to the newest 4096), #1614 (host canon A = Windows .22, B = Linux .13, phase 1), #1620 (Prometheus reload and active rules). The 14 earlier inputs (C01 to C12, C02A, C03A) are not re-entered; their per-input reading follows the package audit table. An input's completion is not a Task's completion: pending criteria stay with their owners.

###### Owner decisions that change the package (2026-12-13)

| Prompt | Now |
| --- | --- |
| Q11 Docker Wiki obligation | Not selected for Docker (as K8s): the Docker P17 gate does not wait for W-DATA, W-INDEX or W-OPS. The R2 memory-export removal stays required before P17 |
| Q13 Codex | Codex stays a target in configuration (adapter, projections, hooks are kept and statically checked); native Codex observations are `DEFERRED` while the subscription is ended and resume when it returns |

###### Active obligations and owners

| Prompt | Now |
| --- | --- |
| R2 memory export (A11, required before P17) | 30 R2 copies of the memory export (TSK-0082, TSK-0095 row 138): the last lock ended about 2026-12-10; the owner chose one pass after that date: rewrite without the export, forget the old snapshots, prune, check, with exact targets listed before it runs. A11 added the guarded `restic-offsite memory-export-targets` and `memory-export-rewrite` and the RUN-0021 8.5.1 owner procedure (TSK-0070); the owner run against R2 is not yet run |
| Host canon phases 2 and 3 (A11) | Phase 1 done (#1614); phases 2 and 3 open in TSK-0053 |
| Crawl4AI `UNKNOWN_OUTCOME` | Stays with D-TUNE; not a success |
| General mail step 2 and later windows | Own Tasks (TSK-0046) |
| Antigravity native surfaces (A03 to A07) | No tracked file yet; official native paths only, no Gemini CLI relabelling |
| Shared memory layout (A04, A04A) | `.workspace-memory/` holds `memory.sqlite3` and `capacity.sqlite3`; `.workspace-capture/` still holds `capture.sqlite3`, `analysis.sqlite3`, `forecast.sqlite3`; `.workspace-sessions/` absent. D16 target: three main DBs under `.workspace-memory/` |

###### Conflicts with confirmed answers found in active files

- 25 active files (governance, workspace policy, scripts) still name `_workspace` (Q12 says `.workspace`); the move of their consumers belongs to A02, A04A and D16 so readers and writers change together.
- Two operations guides (`0036-kafka.md`, `0108-kafka-cluster.md`) send the reader to Git history for removed SQL and renderers; after the P17 history reset that history will be gone. A02 replaces the pointer with current knowledge or an external source.
- Worktrees: GIT-WORKFLOW-R31 requires `.worktrees/<branch>`; this request's earlier worktrees used `.claude/worktrees/`. From this step on, new worktrees use `.worktrees/`; the two remaining `.claude/worktrees` (D-TUNE `nodeexp`, `pyro`) are removed when their PRs close.

###### Refs, pins and worktrees for A12 (2026-12-13)

- Remote heads (10): `main`, `perf/node-exporter-no-processes`, `perf/pyroscope-segment-duration`, and seven `renovate/*` branches (managed by Renovate).
- Tags: one (`0.0.1`), local and remote. No other remote refs; 1,672 `refs/pull/*` refs exist on GitHub and are not cleared by a history reset.
- Open PRs: #1606 and #1594 (D-TUNE drafts, decided after storage t1).
- Local: branches `main` and the two D-TUNE branches; worktrees `.claude/worktrees/nodeexp`, `.claude/worktrees/pyro` and this step's `.worktrees/docs/a01-reconcile-610`; no stash.
- Pins that name this repository's SHAs or tag are listed by A12; pins that name blog-data commits (Gateway image tag and records) follow blog-data's P17 mapping.

###### Temporary work folders (D16)

`.workspace/` now holds this package and is ignored (`.gitignore`). `_workspace/` keeps other requests' material (v18 to v20 prompt packages, `llm-wiki-v6_11`, `llm-wiki-v6_12`, 6.0.0 package, diagnostics, repo-support with seven tracked README files); each moves or is removed only after its own last use. `.workspace-memory/` and `.worktrees/` are separate roles and are not touched here.

###### Step order and prerequisites

| Prompt | Now |
| --- | --- |
| 1 A01-RECONCILE | This Task |
| 2 A02-DOCUMENTS | After A01: document responsibilities, the 82-row disposition, references; Git-history pointers; final moves deferred to P17 |
| 3 A02A-SSOT-CONTRACT | After A02: core 1.1.1 patch (version, authority, profile payload owner), ownership registry 1.0.1 |
| 3a A02B-ARCHITECTURE-ARCHIVE-CONTRACT (owner addition) | After A02A: ten folder templates with artifact ID prefixes and kinds, archive metadata, reference initialisation, four deterministic checks |
| 4 A03-NATIVE | Codex, Claude and Antigravity entry, task question budget, environment; Codex native rows DEFERRED |
| 5 A04-MEMORY-SESSIONS, 6 A04A-MEMORY-LAYOUT | Shared memory and sessions for three providers; three main DBs under `.workspace-memory/` |
| 7 A05 to 12 A10 | Parallel roles, hooks, skills, quality and Git, runners and bots, forecasts and observability |
| 13 A11-PRODUCT | R2 memory-export removal (required); host phases 2 and 3; Wiki not selected |
| 14 A12, 15 A13 | Exact refs, writers and recovery; acceptance of the final candidate |
| 16 P17-FINAL-CUTOVER | Only after A13; renumbering and Git history reset run there and nowhere else |

###### Work breakdown and estimate

Each step runs in its own branch under `.worktrees/`, sequentially; independent parts inside a step may use native subagents with disjoint owned paths. No timing sample exists for these step kinds, so the estimate is an assumption: A01 P30 1 h, P50 2 h, P80 3 h of active work; the sixteen steps together P30 4, P50 6, P80 9 working days, most of it in A03 to A06 (three providers) and A11 to P17 (live and Git operations that wait for owner windows).

###### Question ledger

Task question budget 5 (parent, children, resumes and provider changes together). Asked 2, answered 2 (Q11 Docker Wiki, Q13 Codex), unknown 0. Remaining 3.

###### Closing 2026-12-16

Source: user

On 2026-12-16 the user directed, ahead of P17, that the Stage 03 items that can legitimately be closed are closed; the owner, @buenhyden, accepted the outstanding criteria on 2026-12-15 ("모두 수용"). Every criterion this Task decides is accepted, every Plan pair it holds has a PASS row and no required non-PASS row is unresolved, so it is completed. The open items under Remaining Conditions stay with the owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0057 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0057 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0057 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- P17 stays blocked until the R2 memory-export removal is done and A12 and A13 accept the final candidate (P17_READY false).
- No renumbering, Git history reset, R2 action or provider change was run in this step.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0067 | W66 | automated | `main` `759ad06b1`, audit head `885070be473f` | git, gh | `git rev-list --count`, `git diff --name-only` over the whole tree and the governance surfaces; merged PRs since the audit cutoff | 0 | PASS | 182 commits, 95 files, 52 PRs; governance surfaces unchanged | true | - |
| E02 | AC-0067 | W66 | automated | Live repository refs, 2026-12-13 | git, gh | `git ls-remote` heads, tags, others, pull; `gh pr list --state open`; `git worktree list`; `git stash list` | 0 | PASS | 10 heads, 1 tag, 0 other refs, 1,672 PR refs, 2 open drafts, 3 extra worktrees, 0 stash | true | - |
| E03 | AC-0067 | W66 | review | Package `completed-exclusions.json`, `prompt-status.json`, `audit.md`, `decisions.md`, `execution-contract.md` | Python 3.12, reading | Exclusion rows by phase; decision reconciliation with the owner | 0 | PASS | 30 exclusions preserved; Q11 Docker Wiki not selected, Q13 Codex deferred | true | - |
| E04 | AC-0067 | W66 | automated | Active governance, policy and operations files | git grep | Searches for `_workspace`, Git-history pointers, Gemini as a provider, Antigravity | 0 | PASS | 25 `_workspace` files; 2 history pointers; no Gemini provider; no Antigravity file | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-12-15 ("b5 수용").

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0067 | accept | accepted | E01,E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Owner acceptance of the baseline: given on 2026-12-15 ("b5 수용"); later steps update their own rows rather than this Task.

#### Handoff

##### Promotion Receipt

Baseline for package 6.1.0 at `main` `759ad06b1`, read-only, with two owner decisions recorded.

##### Next Owner

A02-DOCUMENTS (step 2), then A02A and the owner-added A02B.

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
