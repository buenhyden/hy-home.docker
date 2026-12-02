---
title: "Runners and Bots Task"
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
artifact_id: "SPEC-0276-TSK-0011"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# Runners and Bots Task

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

Own AC-0012 and W11 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/docker/C08-RUNNERS-BOTS.md` of package 3.2.0 (design D08) through merge. Work runs on branch `docs/c08-runners-bots` from `main` `16840c9a9` under brief c08-bots. Direct user authorization is the authority; this record is not. No remote setting was changed.

#### Execution Log

##### Work Performed

- Observed read-only on 2026-12-02: every workflow job runs on `ubuntu-latest`; `main` protection requires `candidate-quality` from app 15368 with `strict=true`, zero approvals, administrators included, conversation resolution on and no force push or deletion, matching `.github/rulesets/main-protection.md`; no repository ruleset; Actions `sha_pinning_required=true`; the nine Action references in the workflows match the `actions` allowlist exactly, with no extra entry; the `candidate-quality` aggregate fails on any failed or cancelled selected job and accepts `skipped` only for an unselected one; the latest `main` push ran only `main-security` (25 s) while the candidate jobs were skipped.
- Automation actors: Renovate runs self-hosted from `infra/09-platform-ops/renovate` with the owner's token (37 `renovate/**` PRs, the latest on 2026-11-29, Dependency Dashboard #171); the Renovate app has no activity since 2026-01-11; Dependabot version updates were removed on 2026-11-09 and automatic security fixes are off, while alerts stay on, which completes the owner step of POL-0086 R31; `github-actions[bot]` only labels, greets, marks stale and publishes the manually dispatched release, with no `pull_request_target`.
- Renovate's grouped Action update #1230 changed the workflow SHA and then the contract entry in the same PR before it merged, which is the pairing GITHUB-GOVERNANCE R125 now states.
- GitHub governance gains section 4.1 with the observed actor table and rules R124 to R127.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0011 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0011 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0011 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- No runner, workflow or remote setting changed: the observed configuration already met the C08 targets, so only the record and the pairing rule were missing.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0012 | W11 | observation | Repository settings and history, 2026-12-02 | `gh api` read-only | `gh api repos/buenhyden/hy-home.docker/branches/main/protection` | 0 | PASS | Protection, Actions permissions, automatic security fixes, pull request authors and the latest `main` push jobs as recorded in Work Performed | true | - |
| E02 | AC-0012 | W11 | automated | Workflows and the contract allowlist | Python 3.12 comparison | `python compare of workflow uses SHAs with .github/workflow-contract.yml actions` | 0 | PASS | Nine references, all registered with the same SHA; no extra allowlist entry | true | - |
| E03 | AC-0012 | W11 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation; link checks report no failure | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0012 | accept | accepted | E01,E02,E03 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-02. Owner acceptance.

#### Handoff

##### Promotion Receipt

GitHub governance section 4.1 and rules R124 to R127.

##### Next Owner

@buenhyden. The next input for this workspace is C09-OBSERVABILITY; it is not executed automatically.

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
