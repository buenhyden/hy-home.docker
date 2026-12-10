---
title: "D-WS v11 Workspace Baseline Task"
version: "0.2.0"
type: "sdlc/task"
status: "in-progress"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-10"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0031"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-03"
---

# D-WS v11 Workspace Baseline Task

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

Own AC-0032 and W31 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-03 the user asked, in this chat, to run `prompts/docker/01_D-WS.md` of the workspace task prompt package v11 against the current workspace, limited to that prompt: keep merged work, fix what diverges from the requirements, then commit, push, open a pull request and merge. The package is read in place from the ignored staging surface and is not a durable input. Work runs on branch `docs/d-ws-v11-baseline` from `main`. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Baseline (D-WS-T01)

Repository root `/home/hyunyoun/data/hy-home.docker`, branch `main`, HEAD and `origin/main` both `73bffbdda55ac5e17d65429e70610f6933835d9f`, the package's audit SHA, with a clean tracked tree. No commit landed after the audit, so the package's census applies unchanged. Untracked material under `_workspace/` belongs to other work: three Docker and seven k8s reply notes at its root, the `llm-wiki-v6_7` and `workspace_governance_precutover_3_2_0_20261201` packages and this v11 package. The Wiki is a separate workspace; this Task writes nothing there.

- D01 to D07, D10 to D12: implementation merged; verification Recorded in their Tasks; acceptance Completed; next: Reuse; no rework.
- D08 observability: implementation merged; verification Criteria 82 to 85; acceptance Accepted; next: D-OBS adds only new services.
- D09 supply chain (SPEC-0212 TSK-0052): implementation merged; verification Both ledger gates FAIL; 2026-12-01 Cosign: SeaweedFS and Renovate verify, seven publish none; acceptance Criteria 104 and 105 pending; next: D-ACCEPT, per row.
- D13 (SPEC-0272 TSK-0001): implementation planning only; verification AC-0001 to AC-0003; acceptance Accepted; next: No product work; its OPEN items stay out of Docker and Wiki.
- NET-W01 to W04 (SPEC-0273): implementation merged; verification AC-0001 to AC-0016; acceptance Accepted; next: D-NET adds only the new API differences.
- WIKI-01 to WIKI-06 (SPEC-0274): implementation shared preparation merged; verification Producer tests; acceptance Accepted as preparation; next: D-WIKI issues live resources.
- WIKI-07 (SPEC-0274 TSK-0007): implementation preparation; verification Product E04 to E06 NOT_RUN; acceptance AC-0031, AC-0035 accepted; AC-0032 to AC-0034 pending; next: D-ACCEPT, W-ACCEPT after the app exists.
- SPEC-0276 TSK-0024 to TSK-0030: implementation merged; verification Recorded in each Task; acceptance AC-0025 to AC-0031 pending owner acceptance; next: @buenhyden; D-ACCEPT reads them.
- Retired D14: implementation None; verification None; acceptance Retired by the user; next: No prompt, no ID reuse.

New implementation for D-WS: none. Document alignment: the D09 sentence and the staging README below. Runtime verification and owner decisions: none needed here.

###### Inputs and ownership (D-WS-T02)

The current Spec Packages are 0204, 0212, 0218, 0244, 0245, 0255, 0262, 0263, 0271 to 0276. The next prompts map to them as follows. A prompt with no current package creates one as its PLANNED_OUTPUT; nothing here assumes a later prompt has run.

- W-BOOT: reads The Wiki workspace's own registry; PLANNED_OUTPUT there.
- D-NET: reads SPEC-0273, `infra/09-platform-ops/service-integration/`; Existing; new delta Task is PLANNED_OUTPUT.
- D-SEARX, D-FIRE, D-OBS, D-N8N, D-CLIENT: reads No current package; PLANNED_OUTPUT.
- D-WIKI: reads SPEC-0274, `infra/09-platform-ops/project-registration/wiki-consumer/`; Existing.
- D-ACCEPT: reads SPEC-0212 TSK-0052, SPEC-0274 TSK-0007, this package; Existing residuals.

`wiki-consumer.json` already splits Docker producer and `wiki-app` consumer handoffs, so no Docker rule writes Wiki app source and no Wiki rule re-installs shared infrastructure: NO_CHANGE. The user decisions Q03 to Q10 and the n8n and web-access additions are promoted by the prompt that owns each surface (D-NET, D-SEARX, D-FIRE, D-N8N, D-CLIENT, W-DATA); no durable document outside Stage 03 references the package.

###### Check selection (D-WS-T03)

`ci-quality.yml` runs on every pull request and `main` push with no `paths` filter, and `candidate-quality` (`if: always()`) fails unless routing, core and documents each succeed or are skipped as unselected, so the required check never waits Pending. `--profile changed --explain` in a throwaway worktree selected, per representative diff:

- a document-only edit: document metadata, preflight, traceability and lifecycle leaves only;
- `infra/08-ai/crawl4ai/docker-compose.yml`: the operations and Compose leaves, including `leaf.compose-baseline-regressions`, which runs the Crawl4AI egress and adapter tests;
- `scripts/validation/ci_gate_runner.py`: the CI gate, runner, adapter and workflow contract leaves;
- a new `infra/08-ai/firecrawl/docker-compose.yml`: the Compose and operations leaves; an unmatched path falls back to `repository-integrity`.

No case selected `full`; VALIDATION-ROUTING R114, R115 and R121 already forbid it as a ritual. NO_CHANGE. Dedicated Firecrawl, n8n tool-workflow and observation leaves are registered by D-FIRE, D-N8N and D-OBS when they create those paths.

###### Staging cleanup (D-WS-T04)

ENVIRONMENT-CONSTRAINTS R169 to R172 and the end-of-work cleanup in the harness maintenance guide already own the rule. The staging README still said leaving or deleting output were both fine, which contradicted R170; its first-use steps now record the path, owner and end condition and remove only the Task's own output after promotion.

###### v18 D-BASELINE reconciliation (2026-12-10)

The owner entered the v18 package run prompt (rules 1 to 16) on 2026-12-10. Repository `buenhyden/hy-home.docker`, branch `docs/v18-baseline-gaps` from `origin/main` `52b6636e9`; the v18 pin is `057662f5e`, and main since then adds only #1596 (D-CLIENT single search provider policy) and #1597 (schedule aligned with v18). Prompts 00 to 10 are not rerun; this table reconciles their recorded evidence with v18 `CHANGE_RECONCILIATION.csv` (53 findings).

- D-CI (TSK-0035): completed; runtime observed: n/a. Remaining: Upper Python patch only when D-CI-T02 accepts it. Resumes on: A newer accepted patch.
- D-FIRE (TSK-0034, TSK-0050): completed; runtime observed: yes. Remaining: None new. Resumes on: -.
- D-WLAN (TSK-0038, TSK-0051): completed; runtime observed: yes. Remaining: None new. Resumes on: -.
- D-WDB (TSK-0040): completed (SSH tunnel); runtime observed: yes. Remaining: Branch only if a non-SSH program needs a DB. Resumes on: A concrete program.
- D-STORAGE (TSK-0041 E16 to E18): in-progress; runtime observed: yes. Remaining: 14 DEFER rows and post-recreate rows (v4); journald and `/tmp` attribution (V18-F03); no SSD move at 80 TBW (V17-F47). Resumes on: v4 window after the W2/W1b recreates.
- D-UPGRADE (TSK-0042 0.6.0): in-progress; runtime observed: yes. Remaining: W2/W1b in the 2026-12-11 04:35 window; W3 after 17:19; Neo4j digest from #1528 BLOCKED until the exact artifact is verified or the source reverted (V17-F05). Resumes on: Window opens; Neo4j verification.
- D-OBS (TSK-0044, TSK-0053 E34 to E36): in-progress; runtime observed: yes (Gateway metrics live). Remaining: Backup counts to blog-data after the next nightly backup (V17-F45). Resumes on: Next nightly backup.
- D-TRAEFIK (TSK-0032, TSK-0033 (D-NET)): partial; runtime observed: yes. Remaining: 543-item census differential (D-TRAEFIK-T01 to T06) not started under the v18 name. Resumes on: Its own prompt entry.
- D-TUNE (TSK-0045 0.4.0): in-progress; runtime observed: yes. Remaining: Per-service 24 h windows from each restart (V17-F02); Pyroscope flush after a 2.5.1 baseline. Resumes on: 2026-12-11 03:00 comparison.
- D-N8N (TSK-0046 0.8.0): in-progress; runtime observed: yes. Remaining: W3, then delivery steps 4 to 10 under the D-DELIVERY prompt; recipients decided outside Git (V18-F04). Resumes on: W3 merge and apply.
- D-CLIENT (TSK-0047 0.2.0): in-progress; runtime observed: partial. Remaining: Windows recovery on .22 (V17-F13), AC-0062 acceptance. Resumes on: Hermes recovery report.

Two status-less Tasks named by v18 `SPEC_REVIEW` (SPEC-0212 TSK-0007 and TSK-0049) are multi-item Tasks: the metadata validator refuses a frontmatter `status` on them (`item-mode-status`), and their Lifecycle Events already end at `completed`. They are not defects and were left unchanged. The Wiki handoff named in TSK-0049 was a local working note; that Task now names SPEC-0274 and `wiki-consumer/` as the lasting contract and keeps the note digests only.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0031 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0031 | ready | in-progress | #work-performed |

##### Blockers and Decisions

- No question was open: Q03 to Q10 are answered and no change here depends on another choice.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0032 | W31 | observation | Repository, 2026-12-03 | Git | `git rev-parse HEAD origin/main`; `git status --short` | 0 | PASS | Both `73bffbdda`, clean tree | true | - |
| E02 | AC-0032 | W31 | automated | Four representative diffs in a throwaway worktree of `73bffbdda` | Python 3.12 | `python3 scripts/validation/run-ci-gate.py --profile changed --explain` | 0 | PASS | Each selected only its leaves as listed above; no `full` | true | - |
| E03 | AC-0032 | W31 | review | `.github/workflows/ci-quality.yml` | Read | Trigger and `candidate-quality` read | 0 | PASS | No path filter; aggregate requires success or unselected skip | true | - |
| E04 | AC-0032 | W31 | automated | Candidate on `docs/d-ws-v11-baseline` | Python 3.12 (.venv) | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-corpus-lifecycle.py`; `check-document-links.py` alignment, commands and `all --changed`; `unittest tests.lib.test_surface_ownership` | 0 | PASS | Metadata 0 violations; lifecycle 0; links 0 failures, six pre-existing references stay PENDING_DISPOSITION until P17; staging tracking 8 tests OK | true | - |
| E05 | AC-0032 | W31 | review | v18 `CHANGE_RECONCILIATION.csv`, `SPEC_REVIEW.json`, Tasks 0031 to 0053 | Python 3.12 | Reconciliation script; `check-document-metadata.py --mode check-changed` on a trial status edit | 0 | PASS | v18 table above; trial edit refused (`item-mode-status`) and reverted | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0032 | accept | pending | E01,E02,E03,E04,E05 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

Owner acceptance of AC-0032 is pending. The residuals in the baseline table stay with their owners; nothing here accepts D09 criterion 104 or 105, SPEC-0274 AC-0032 to AC-0034 or this package's AC-0025 to AC-0031.

#### Handoff

##### Promotion Receipt

The staging cleanup rule in `_workspace/README.md`; the D09 signature state in SPEC-0212 TSK-0052; the baseline, mapping and residual tables above.

##### Next Owner

@buenhyden. Next prompts: W-BOOT in the Wiki workspace and D-NET here, each starting from the merge of this Task. The throwaway worktree was removed. The v11 package stays under `_workspace/` because prompts 02 to 17 still read it; the user owns it and it can go after W-ACCEPT promotes its last result.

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
