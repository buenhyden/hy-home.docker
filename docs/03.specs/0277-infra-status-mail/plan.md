---
title: 'Daily Infrastructure Status Mail Plan'
version: 0.4.0
type: sdlc/plan
status: draft
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-12-16'
layer: specs
artifact_id: 'SPEC-0277-PLAN-0001'
parent_ids:
- 'SPEC-0277'
created: '2026-12-14'
---

# Daily Infrastructure Status Mail Plan

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the plan payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Outcome

Delivers [SPEC-0277](spec.md): the owner receives one status mail a day for GitHub, Docker and the k3d cluster through the general-mail ledger, with the open decisions D-01 to D-06 settled or accepted as defaults.

##### Constraints

- Fact: the general-mail ledger and its sender flow are live since 2026-12-12 (TSK-0046 E91); producer `n8n-ops`, sender `main` and template `ops-notice` v1 are registered.
- Fact: n8n joins `obs_net`, where `prometheus:9090`, `alertmanager:9093` and `gatus:8080` (`GATUS_PORT` 8080) are reachable by name in the repository; reachability on HOME is not yet observed.
- Fact: the k3d cluster's series reach this Prometheus by remote write with `cluster="k3d-hyhome"`, as the k3s alert rules assume; whether the series are present today is not observed.
- Rule: the Docker stack comes first; no fix may cut a Docker service to help the cluster (owner, 2026-12-14).
- Authority: the owner asked on 2026-12-14 for the status mail and for PR #1686; merge, credentials and activation stay with the owner.
- Fact: PR #1686 merged as `0e934ad` on 2026-12-14 with D-01 to D-06 at their defaults; W1, W2 and W3 are done, W4 and W5 remain.
- Rule: change the workflow only in `generate_flow.py` and regenerate with `python3 infra/07-workflow/n8n/workloads/infra-status-mail/generate_flow.py`; never edit `infra-status-mail.json` by hand.
- Rule: check a change with `python3 -m unittest tests.validation.test_n8n_infra_status_mail tests.lib.gate.test_github_workflow_contract`; `HYHOME_INTEGRATION=1` with Docker adds the SQL class.
- Authority: on 2026-12-14 the owner chose to run W4 and W5 in a Claude Code session on HOME, step by step, with the owner's approval in that session.
- Rule: in W4 and W5 an agent shows the exact command for one step, waits for the owner's approval of that step in the session, runs only that step and reports its output before the next. An approval covers one step. Without the owner in the session, the agent stops before W4.
- Rule: the owner creates the GitHub token and enters it in the n8n credential `github-status-read`. An agent never asks for, prints, stores or commits a token value.
- Rule: an agent records each step's result in TSK-0001 (Execution Log, E05, E06) and lands the record through a pull request; it changes AC-0004 and AC-0005 decisions only on the owner's word.

###### Owner decision 2026-12-16

Source: user

On 2026-12-16 (about 09:45 KST) the owner, @buenhyden, answered the P17 decisions with "D1 A, D2 A, D3 A, D4 as recommended, D5 as recommended, D6 accept". D3 A: SPEC-0277 is not approved. It stays `draft` until the package leaves Stage 03: cancelling this Spec and its Plan requires the package's removal and the Registry `reserved_history` entry in the same change (a cancelled Spec keeps no member in Stage 03), so that step belongs to the removing change. TSK-0001 is cancelled now. The workflow, its tests and the merge of PR #1686 stay as they are on `main`. The open obligations of AC-0004 (owner apply steps and one manual run that leaves an accepted request and delivers the mail) and AC-0005 (the next 07:10 KST run sends without a manual step) are carried forward to their current owners: the n8n runbook (`docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`, Unverified Conditions), REQ-0008 (`docs/01.requirements/0008-workflow.md`, Verification Method) and the workload README (`infra/07-workflow/n8n/workloads/infra-status-mail/README.md`, Selected Start). The PASS evidence of AC-0001 to AC-0003 stays in TSK-0001 as recorded.

#### Dependencies

##### Prerequisites

TSK-0046 E91 (ledger) and E96 (this workflow's first record); REQ-0007 and REQ-0008 for the tiers it reads and runs in.

##### Shared Resources

`.github/workflow-contract.yml` and `tests/lib/gate/test_github_workflow_contract.py` pin the compose regression inventory; any new test module changes both.

#### Work Breakdown

##### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Generator, inactive workflow, `register.sql` and README | None | TSK-0001 | `infra/07-workflow/n8n/workloads/infra-status-mail/`, workloads README | AC-0001, AC-0002 | C-01, C-02 |
| W2 | Tests and CI contract entries, hosted CI green | W1 | TSK-0001 | `tests/validation/test_n8n_infra_status_mail.py`, `.github/workflow-contract.yml`, the contract test, `test_p03_runner_consumers.py` | AC-0003 | C-03 |
| W3 | Owner settled D-01 to D-06 (defaults, 2026-12-14); changes, if any, go back through W1 and W2 | W2 | TSK-0001 | This package | AC-0001, AC-0002, AC-0003 | C-01, C-02, C-03 |
| W4 | Agent with the owner's approval per step (Apply Sequence below); the token step is the owner's. PR #1686 merged (`0e934ad`); apply: `register.sql`, credential `github-status-read`, import, bind credentials, one manual run | W3 | TSK-0001 | HOME runtime | AC-0004 | C-04 |
| W5 | Agent with the owner's approval; activates the workflow and confirms the next 07:10 mail | W4 | TSK-0001 | HOME runtime | AC-0005 | C-05 |

##### Dependency Edges

W1, W2, W3, W4, W5 in order. Rollback before W5 is not importing the workflow; after W5 it is deactivating the workflow. Requests already in the ledger expire at 23:59 KST the same day.

Apply Sequence for W4 and W5, one approval per step:

1. Identify the PostgreSQL container, the ledger database and the role that owns the `general_mail` schema; ask the owner where they are not found.
2. Run `SELECT recipient_ref, enabled FROM general_mail.recipient;`. If `owner` is missing or disabled, stop: the owner decides the reference, and a change goes back through W1 and W2.
3. Run `infra/07-workflow/n8n/workloads/infra-status-mail/register.sql` as that role; a second run changes nothing.
4. The owner creates a fine-grained PAT (Metadata, Issues and Pull requests read) and saves it as the n8n Header Auth credential `github-status-read` (`Authorization: Bearer <PAT>`).
5. Import `infra-status-mail.json` with `active:false`; bind `github-status-read` to `GitHub Repos` and `GitHub Open PRs`, and the `n8n-ops` Postgres credential to `Submit Mail`.
6. Run the workflow once from the editor. Pass: `Submit Mail` answers `accepted`, the `general_mail.request` row `infra-status:<KST date>` reaches `sent` after the next `General Mail: Send` run, and the mail arrives. Record E05, then delete the editor execution record with the owner's approval.
7. Any source shown as a collection failure is investigated and reported; no fix may cut a Docker service (owner rule, 2026-12-14).
8. Activate the workflow (W5). After the next 07:10 KST run, check the row and the inbox and record E06.

#### Verification Plan

##### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | Workflow shape and report logic | `tests.validation.test_n8n_infra_status_mail` | Static JSON and stubbed node input | After each change | Automated |
| C-02 | Ledger answers | `StatusSubmitSql` on PostgreSQL 16 | Isolated database, not HOME | After the SQL changes | Automated |
| C-03 | Repository gates | Hosted CI on the PR head | GitHub Actions | Before merge | Automated |
| C-04 | First real mail | Owner's manual run, `general_mail.request` row, inbox | HOME runtime | After apply | Observation |
| C-05 | Scheduled mail | Next day's 07:10 run and inbox | HOME runtime | Day after activation | Observation |

##### Evidence Plan

C-01 to C-03 run at commit and in hosted CI and are recorded in TSK-0001. C-04 and C-05 are the owner's observations and are recorded in TSK-0001 when reported.

#### Promotion Map

##### Durable Owners

- The workflow and its apply steps: `infra-status-mail/README.md`.
- The ledger contract: TSK-0046 and `general-mail/`.

##### Consumer Updates

The workloads index lists the new folder in W1; the CI contract lists the new tests in W2.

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
