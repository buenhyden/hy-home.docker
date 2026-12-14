---
title: "Daily Infrastructure Status Mail Task"
version: "0.3.0"
type: "sdlc/task"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-14"
layer: "specs"
artifact_id: "SPEC-0277-TSK-0001"
parent_ids:
- "SPEC-0277-PLAN-0001"
created: "2026-12-14"
---

# Daily Infrastructure Status Mail Task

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

Own AC-0001 to AC-0005 and W1 to W5 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-14 the owner, looking into why the daily briefing mails stopped after 2026-12-04, chose in chat to add an n8n status mail and then to open a pull request for it. The same day the owner asked for the current implementation, its differences and the open review points to be recorded as a Spec, Plan and Task. Work ran on branch `feat/n8n-infra-status-mail` from `main` `8d1f78b`, PR #1686. The first record of this work is TSK-0046 E96; this Task owns it from here. No runtime, credential or ledger on HOME was changed. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Result |
| --- | --- |
| Cause survey | Hermes direct sending stopped on 2026-12-04 on purpose (move to Windows host B); n8n research mails resumed on 2026-12-13; the 2026-12-14 DevOps mail was `NOT_SUBMITTED` for lack of new items, which is normal. Only the GitHub, Docker and Kubernetes status report had no replacement |
| W1 workflow | `generate_flow.py` writes `infra-status-mail.json`: 14 nodes, `Infra Status: Daily Mail`, inactive, cron `10 7 * * *` in `Asia/Seoul`, GET only, GitHub credential only on GitHub nodes, `Build Report` caps lists at 20 and neutralises `{{`, `Submit Mail` calls `general_mail.submit` with key `infra-status:<KST date>`, `Check Submit` fails on any answer other than `accepted`, `duplicate` or `idempotency_conflict` |
| W1 registration | `register.sql` adds template `infra-status` v1 and the route `n8n-ops` to `owner` from `main`, both idempotent |
| W2 tests and gates | `test_n8n_infra_status_mail` (unit classes and `StatusSubmitSql`), contract entries and path triggers, the compose regression inventory pin raised to 46 optional selectors |
| W3 decisions | The owner accepted D-01 to D-06 at their defaults and asked for the merge on 2026-12-14; PR #1686 merged as `0e934ad` |
| Apply authority | On 2026-12-14 the owner chose to run W4 and W5 in a Claude Code session on HOME with approval per step, following the Plan's Apply Sequence; the token stays the owner's |
| Hermes overlap | The owner listed all ten Hermes cron jobs on host B on 2026-12-14; none sends mail or reports GitHub, Docker or cluster state, so nothing needs pausing. The owner chose not to clean up the open Hermes incidents |

###### Lifecycle Events

None yet; SPEC-0277, its Plan and this Task stay `draft` until the owner approves them.

##### Blockers and Decisions

- Settled on 2026-12-14: D-01 to D-06 at their defaults, with the merge of PR #1686.
- Not observed on HOME: n8n reaching `prometheus`, `alertmanager` and `gatus` by name, and k3d series with `cluster="k3d-hyhome"` being present. C-04 shows both.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001,AC-0002 | W1 | automated | `b33dcb2` | Python 3.13 unittest, local PostgreSQL 16.15 (throwaway, socket only) | Same as TSK-0046 E96 | 0 | PASS | 26 OK (12 skipped without Docker); SQL `accepted`, `duplicate`, `idempotency_conflict` | true | - |
| E02 | AC-0003 | W2 | automated | PR #1686 head `b33dcb2` | GitHub Actions | `candidate-core` | 1 | FAIL | Two contract tests: the pinned required list and the optional count did not include the new module | true | - |
| E03 | AC-0003 | W2 | automated | `b4de388` | Python 3.13 unittest | `python3 -m unittest tests.lib.gate.test_github_workflow_contract` | 0 | PASS | 64 OK after the inventory pin | true | - |
| E04 | AC-0003 | W2 | automated | PR #1686 head `b4de388` | GitHub Actions | `candidate-core` | 0 | PASS | Green, with `candidate-quality`, `candidate-documents`, `candidate-routing`, CodeQL, GitGuardian green; PR mergeable | true | E02 |
| E05 | AC-0004 | W4 | observation | HOME | n8n, PostgreSQL | Owner's manual run | - | NOT_RUN | Waits for the owner's apply steps (W4) | true | - |
| E06 | AC-0005 | W5 | observation | HOME | n8n, inbox | Next 07:10 run | - | NOT_RUN | Waits for activation | true | - |

##### Resolution Links

E04 resolves E02 for AC-0003 on W2 with the same Check.

#### Acceptance Decision

##### Criterion Decisions

Pending. The owner has not yet approved SPEC-0277 or its Plan.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | accept | pending | E01 | - | - | @buenhyden | - |
| AC-0002 | accept | pending | E01 | - | - | @buenhyden | - |
| AC-0003 | accept | pending | E04 | - | - | @buenhyden | - |
| AC-0004 | accept | pending | E05 | - | - | @buenhyden | - |
| AC-0005 | accept | pending | E06 | - | - | @buenhyden | - |

##### Remaining Conditions

Apply (W4) and activation (W5) by the Plan's Apply Sequence, each step approved by the owner in the session. Record E05 after the manual run and E06 after the first scheduled 07:10 mail, then land the record by pull request.

#### Handoff

##### Promotion Receipt

None yet.

##### Next Owner

A Claude Code session on HOME for W4 and W5, with @buenhyden approving each step and owning the token and the acceptance of AC-0004 and AC-0005.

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
