---
title: "P16 Acceptance Task"
version: "0.4.0"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0212-TSK-0114"
parent_ids:
- "SPEC-0212-PLAN-0001"
created: "2026-11-24"
---

# P16 Acceptance Task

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

Own criterion170/W186 in the [Spec](../spec.md) and [Plan](../plan.md).
Apply D16: separate design, code, regression, real environment and owner
acceptance for every R/P step up to P16, record the owner's acceptance where
it was given, keep the cutover not ready while a required boundary is open,
and prepare P17's managed refs.

##### Inputs and Authority

The direct P16-ACCEPT1.2.0 request authorizes this workspace, acceptance
records, read-only observation and normal commit, push, PR and merge. On
2026-11-24 the owner, in this chat, accepted criteria 154 to 161, 163, 165
and 167 to 169 (161 was recorded once TSK-0105 E68, a current-CLI review PASS,
resolved E16), chose to install pasta
before the Codex worker is implemented, approved deleting the merged remote
branches now, and asked for the CodeQL alerts to be reviewed and recorded.
Start was clean `main` 1b7e76aa on branch `codex/p16-accept-1-2-0` in the
linked worktree `.worktrees/p16`; brief p16-accept bound this scope before
the first edit. This Task's forecast was recorded before the start
(revision 1, P30 25, P50 40, P80 70 elapsed minutes). On 2026-12-01 the
direct C01-RECONCILE request (package 3.2.0) authorized re-reading the owner
Tasks on clean `main` efe4621e9, refreshing this ledger as a projection and
normal commit, push, PR and merge, on branch `docs/c01-reconcile-baseline`
under brief c01-reconcile; it changes no acceptance. On 2026-12-02 the direct
C09-OBSERVABILITY request (package 3.2.0) authorized refreshing the stale rows
from current observations on `main` 6cbbe4f87, on branch
`feat/c09-observe-states` under brief c09-observe; it changes no acceptance.
Direct user authorization is authority; this record is not.

#### Execution Log

##### Work Performed

Readiness ledger, first built on 2026-11-24 and re-read from each owner
Task on `main` efe4621e9 on 2026-12-01 (E11), rows 148 and 162 to 166
refreshed on 2026-12-02 (E13); the acceptance column copies
the owner Task and is not decided here (design D, code C, regression R, real
environment E, owner acceptance A):

| Criterion | Step | D/C/R | E | A | Open required boundary |
| --- | --- | --- | --- | --- | --- |
| 154 | P00 | done | n/a | accepted | none |
| 155 | P01, R01 | done | hosted CI | accepted | none |
| 156 | P02 | done | hosted CI | accepted | none |
| 157 | P03 | done | hosted CI | accepted | none |
| 158 | P04, R02 | done | hosted CI | accepted | none |
| 159 | P05 | done | hosted CI | accepted | none |
| 160 | P06 | done | two bounded Claude reviews | accepted | none |
| 161 | P07 | done | owned LAB readiness and cleanup | accepted | none: TSK-0105 E68, a Claude CLI 2.1.331 restricted review PASS, resolves E16 under the SDLC 3.1.0 newer-review rule |
| 162 | P08 | done | Claude and Codex observed (TSK-0106 E17 resolves E16 and E10, E31 resolves E29) | accepted | none: accepted by the owner in chat on 2026-12-02 (TSK-0106) |
| 163 | P09 | done | shared memory round trip reused | accepted | none |
| 164 | P10 | done | scheduled run (TSK-0108 E22), Claude (E15) and Codex (E23) capture observed; the scheduled analysis last succeeded 2026-12-01 18:00 UTC with its next run set (E13) | accepted | none: accepted 2026-12-01 in TSK-0108 |
| 165 | P11 | done | real forecast and outcome | accepted | none (7 completed outcomes on 2026-12-02, labelled `insufficient sample` below 20; a state, not a missing feature) |
| 166 | P12 | done, Codex in the egress-limited namespace (TSK-0110 E22, E23) | two-worker Claude run and cancel; real Codex worker run (TSK-0110 E30) | pending | owner acceptance; the 3.2.0 request replaced the external CLI launcher with native in-session subagents (C03, SPEC-0276 TSK-0005 E08), observed separately from E30 |
| 167 | P13 | done | read-only real report | accepted | none (effects unobserved by design) |
| 168 | P14 | done | read-only real selection | accepted | none: TSK-0112 E15 (555 tests with the repository venv) and E16 (hosted pass on the fixed head) resolve its open rows; job recreation is seen at the next owner `up` |
| 169 | P15 | done | owned removal (TSK-0113 E05) | accepted | none |
| 138 | W08 | done | removal refused by R2 lock | pending | remove the locked R2 memory copies after 2026-12-10 |
| 148 | W10 | done | four consecutive daily backups with the offsite copy (2026-11-30, TSK-0092); the timer run last succeeded 2026-12-01 18:51 UTC with its next run set (E13) | pending | the remote forget-prune row, after the locked R2 copies unlock around 2026-12-10 |
| 153 | W09 follow-up | done | ReDoS re-check PASS; owner dismissed all 10 alerts, 0 open | accepted | none: accepted 2026-11-30 in TSK-0097 |
| SPEC-0274 AC-0032 to AC-0034 | WIKI-07 | preparation done | TSK-0007 E04 to E06 NOT_RUN (no Wiki application) | pending | Wiki application, live allocation approval, credentials, route, OTLP receiver and MCP entries, then E04 to E06 (TSK-0007 Remaining Conditions; Q05) |
| SPEC-0274 open fields | P12-T02, T03, T04 | prepared | private Blog source NOT_READY; `source_registry` binding PLANNED_OUTPUT (wiki-app); live DB, role and collection NOT_RUN (TSK-0011); n8n runner refusal and API-stub E08 has no test (TSK-0012); Wiki restore E07 NOT_RUN (TSK-0013) | n/a | each closes in its owner Task; none is settled by a public checker PASS or a merge |

Cutover readiness: **not ready** (2026-12-01). 153 and 164 are accepted in
their owner Tasks. Required boundaries stay open for 138 and 148 (R2 lock),
162 (P08 identical-check rule) and 166 (owner acceptance), and for the
SPEC-0274 integration criteria AC-0032 to AC-0034 that Q05 places before
P17. SPEC-0274 AC-0031, AC-0035 and AC-0038 to AC-0042 are accepted with
their isolated runs (TSK-0011 E16, TSK-0012 E10, TSK-0013 E11 and E12), and
PR #1384 to #1388 are merged; none of these is repeated. After package
3.2.0's pinned `main` 47645a441 only PR #1389 (SPEC-0273 k3d subnet) landed,
which touches none of these rows. Q-01 to Q-06 are settled.

P17 preparation: the owner approved deleting 28 remote branches whose tips
`main` already contains and whose PRs were closed (the P00-P12 `codex/*`
branches, `docs/workspace-maintenance-cutover`, `fix/searxng-engines`,
`refactor/docs-numbered-cutover`); all 28 were deleted. Left on the remote:
`main`, `dev` (merged, kept as a possible role branch) and four open
Renovate branches with their PRs (#1047, #1048, #1140, #1141); one tag,
`0.0.1`. The only local worktree is the primary checkout. P17's plan,
recovery and package removal read D17 from the 1.2.0 package, which stays
until P17's last step (TSK-0113). Template and Blog boundaries do not apply
to this workspace.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0212-TSK-0114 | draft | ready | #inputs-and-authority |
| SPEC-0212-TSK-0114 | ready | in-progress | #work-performed |

##### Blockers and Decisions

The lifecycle check refused 161 while E16 stood: a resolving row had to
repeat E16's Check text, which names the removed Claude CLI 2.1.329. The
owner chose a current-CLI re-review plus a narrow SDLC rule (3.1.0) that lets
a later same-tool review at an equal or newer version resolve an earlier
review. TSK-0105 E68 passed after five failing reviews were repaired, and 161
is accepted. The CodeQL review reused TSK-0097's 2026-11-19 analysis and re-measured it
(TSK-0097 "ReDoS re-check"): the five ReDoS alerts are false positives and
the five password alerts are synthetic test fixtures; no code changed, and
dismissal stays with the owner. passt is not installed (`pasta`, `passt`
and `slirp4netns` are absent), so the Codex worker is not implemented
blind; its egress namespace is built and observed once the owner installs
passt. Owner acceptance recorded here comes only from the owner's own
answers; a merge or a PASS was not taken as acceptance.

#### Verification Evidence

##### Results

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | 170 | W186 | method=review; tool=-; command=- | Criterion Decisions and Remaining Conditions of TSK-0082, TSK-0092, TSK-0095 to TSK-0113 on `main` 1b7e76aa | PASS | Ledger above | required | - |
| E02 | 170 | W186 | method=observation; tool=GitHub CLI; command=gh run list --branch main | `main` 1b7e76aa, 2026-11-24 | PASS | CI Quality Gates success on 1b7e76aa, c001d125 and de588ad0 | required | - |
| E03 | 170 | W186 | method=observation; tool=git; command=git ls-remote origin; git merge-base --is-ancestor per branch; gh pr list | Remote refs, 2026-11-24 | PASS | 34 heads and 1 tag; 28 merged non-role branches, 4 open Renovate branches, `dev` merged | required | - |
| E04 | 170 | W186 | method=observation; tool=git; command=git push origin --delete of the 28 merged branches | Owner approval of 2026-11-24 | PASS | 28 deleted; the remote holds `main`, `dev` and 4 Renovate branches | required | - |
| E05 | 170 | W186 | method=observation; tool=which; command=which pasta passt slirp4netns | This host, 2026-11-24 | FAIL | None installed; the Codex worker namespace cannot be built yet | required | - |
| E06 | 170 | W186 | method=automated; tool=Python3.12.3; command=document corpus lifecycle, metadata check-changed | Change | PASS | 0 violations | required | - |
| E07 | 170 | W186 | method=automated; tool=Python3.12.3; command=document corpus lifecycle on the acceptances | Change before 161 and 168 were settled | FAIL | `accepted criterion 161 has an unresolved required observation`, then the same for 168 | required | - |
| E08 | 170 | W186 | method=automated; tool=Python3.12.3; command=document corpus lifecycle on the acceptances | 161 kept pending; TSK-0112 E15 and E16 added | PASS | 0 violations | required | E07 |
| E09 | 170 | W186 | method=observation; tool=which; command=which pasta passt slirp4netns | This host, after the owner installed passt and the pasta AppArmor profile | PASS | `/usr/bin/pasta` present and able to create its namespace (TSK-0110 E23) | required | E05 |
| E10 | 170 | W186 | method=automated; tool=Python3.12.3; command=document corpus lifecycle on the acceptances | 161 accepted after TSK-0105 E68 resolved E16 | PASS | 0 violations; 161 is no longer reported | required | - |
| E11 | 170 | W186 | method=review; tool=git, GitHub CLI; command=git log 47645a441..HEAD; gh pr list --state open; Criterion Decisions and Remaining Conditions of TSK-0082, TSK-0092, TSK-0097, TSK-0106, TSK-0108, TSK-0110 and SPEC-0274 TSK-0007, TSK-0011 to TSK-0013 | `main` efe4621e9, 2026-12-01 | PASS | Ledger above; 0 open PRs, one linked worktree (primary) | required | - |
| E12 | 170 | W186 | method=automated; tool=Python3.12.3; command=check-document-corpus-lifecycle.py; check-document-metadata.py --mode check-changed --base-ref origin/main; check-document-links.py --mode alignment and --mode commands | Branch `docs/c01-reconcile-baseline` from efe4621e9 | PASS | lifecycle and occupancy violations=0; metadata selected=1 violations=0; links failures=0 in both modes | required | - |
| E13 | 170 | W186 | method=observation; tool=Python3.12.3, systemd 255; command=python3 scripts/operations/observe.py report; systemctl show of hyhome-backup and the session analysis unit and timers | `main` 6cbbe4f87 plus the C09 report change, 2026-12-02 | PASS | backup and analysis `Result=success`, last 2026-12-01 18:51 and 18:00 UTC, next runs set; expiry backlog 0, outbox 3 promoted; forecast 7 completed, `insufficient sample`; one capture gap (3 hook prompts not yet in the transcript) | required | - |

##### Resolution Links

E08 resolves E07 and E09 resolves E05.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 170 | pending | E01,E02,E03,E04,E06,E08,E11 | The ledger, the recorded acceptances and the ref preparation are complete; the cutover stays not ready while the listed boundaries are open | @buenhyden |

##### Remaining Conditions

P17 starts only when these close (refreshed 2026-12-02, C11): 138 and 148, by
removing the 30 locked R2 memory copies once each object actually unlocks
(around 2026-12-10; the date alone settles nothing) under RUN-0021 section
8.5.1, and the remote forget-prune check; 166, by the owner's acceptance after
the native subagent replacement (C03); and SPEC-0274 AC-0032 to AC-0034, by
the Wiki application and E04 to E06 (TSK-0007). Criterion 162 was accepted on
2026-12-02. The private Blog source (`NOT_READY`), the `source_registry`
binding, live allocation and the Wiki restore stay open with the owners named
in RUN-0112; the runner refusal and API-stub runs passed (SPEC-0276 TSK-0013).
The cutover consumers are ready (SPEC-0276 TSK-0014): six Stage 03 packages
(0204, 0212, 0218, 0263, 0274, 0276) still hold open members and block the
cutover until their obligations close. The locked R2 copies and any worktree,
stash or branch that is not this task's are required conditions to resolve
with their owners, never temporary items to delete; on 2026-12-02 the primary
checkout was the only worktree and no stash existed.

#### Handoff

##### Promotion Receipt

Each step's Task keeps its own evidence and acceptance; this Task owns the
readiness ledger only.

##### Next Owner

The owner closes the listed boundaries; this Task's ledger is re-read before
P17-FINAL-CUTOVER, which is not executed automatically. Keep the package
through P17.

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
