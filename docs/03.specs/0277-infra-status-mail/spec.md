---
title: 'Daily Infrastructure Status Mail'
version: 0.3.0
type: sdlc/spec
status: draft
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-12-16'
layer: specs
artifact_id: 'SPEC-0277'
parent_ids:
- 'REQ-0007'
- 'REQ-0008'
- 'AD-0007'
created: '2026-12-14'
---

# Daily Infrastructure Status Mail

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the spec payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Goal

Restore one daily mail that reports the state of the owner's GitHub repositories, the Docker stack and the k3d cluster. Hermes sent this report, `[일일 보고] GitHub · Docker · Kubernetes`, until 2026-12-04, when Hermes direct sending stopped on purpose for the move to Windows host B. n8n took over the research mails (news, DevOps, business ideas) on 2026-12-13 through the agent gateway, but nothing took over the status report. This package owns the replacement: an n8n workflow that reads only, submits one request a day to the general-mail ledger (TSK-0046 E91) and leaves sending to the ledger's sender flow.

The table compares the earlier report, `main` today and this package (PR #1686).

| Area | Before 2026-12-04 (Hermes) | Now on `main` | This package (PR #1686) |
| --- | --- | --- | --- |
| Sender | Hermes sends SMTP directly | General-mail ledger and `General Mail: Send` every 10 minutes (live since 2026-12-12) | Same ledger; the workflow has no SMTP node |
| Research mails | Hermes | n8n link-only mails through `/v1/deliveries` since 2026-12-13 | Unchanged |
| GitHub | Repository table, open issues and PRs, repositories with no push for 90 days, Dependabot alerts | None | Owned repositories, open PRs, repositories with no push for 90 days, Dependabot PR count |
| Docker | Container count, restarts and per-container health checks | None | Running count, containers restarted in 24 hours, scrape targets down |
| Kubernetes | Node and Pod state | None | Node Ready, Pod phases, containers restarted in 24 hours (`cluster="k3d-hyhome"`) |
| Alerts and probes | None | None | Active Alertmanager alerts, failing Gatus endpoints |
| Body | HTML tables | None | Plain text from template `infra-status`, problems counted in the subject |
| Silence | Not recorded | None | A mail every day, `이상 없음` when clean; a failed source is counted as a problem |

PR #1686 merged into `main` as `0e934ad` on 2026-12-14. The same day the owner listed all ten Hermes cron jobs on host B (default profile and the `devops`, `improvement-advisor`, `ops-console` and `research-host` profiles): they watch Hermes itself, LLM quotas, backups and the research reports, file locally or alert by Telegram, and none sends mail or reports this state. The owner chose to leave the open Hermes incidents as they are; they are outside this package.

##### Consumers

The owner's inbox, the general-mail ledger and its sender flow, the n8n workloads index, and the CI contract that runs the workflow's tests.

###### Owner decision 2026-12-16

Source: user

On 2026-12-16 (about 09:45 KST) the owner, @buenhyden, answered the P17 decisions with "D1 A, D2 A, D3 A, D4 as recommended, D5 as recommended, D6 accept". D3 A: SPEC-0277 is not approved. It stays `draft` until the package leaves Stage 03: cancelling this Spec and its Plan requires the package's removal and the Registry `reserved_history` entry in the same change (a cancelled Spec keeps no member in Stage 03), so that step belongs to the removing change. TSK-0001 is cancelled now. The workflow, its tests and the merge of PR #1686 stay as they are on `main`. The open obligations of AC-0004 (owner apply steps and one manual run that leaves an accepted request and delivers the mail) and AC-0005 (the next 07:10 KST run sends without a manual step) are carried forward to their current owners: the n8n runbook (`docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`, Unverified Conditions), REQ-0008 (`docs/01.requirements/0008-workflow.md`, Verification Method) and the workload README (`infra/07-workflow/n8n/workloads/infra-status-mail/README.md`, Selected Start). The PASS evidence of AC-0001 to AC-0003 stays in TSK-0001 as recorded.

#### Scope

##### In Scope

- `infra/07-workflow/n8n/workloads/infra-status-mail/`: generator, generated workflow (inactive), `register.sql`, README.
- The workflow's unit tests and SQL integration class, and their CI contract entries.
- The owner's apply steps: template registration, a read-only GitHub credential, import, one manual run, activation.

##### Out of Scope

- Changing the ledger, its sender flow or the research-mail path.
- Any change to the Docker stack or the k3d cluster to make a source answer; the Docker stack comes first (owner rule, 2026-12-14).
- Repository security settings that need admin scope.

The owner accepted the defaults below on 2026-12-14 by merging PR #1686. A change to one of them is new work through W1 and W2.

| ID | Decision for the owner | Decision (2026-12-14) |
| --- | --- | --- |
| D-01 | Recipient reference registered in the ledger | `owner`; the owner confirms the reference exists before running `register.sql` |
| D-02 | Report Dependabot alerts (needs a Dependabot alerts read scope, one call per repository) or keep only the Dependabot PR count | PR count only |
| D-03 | Alert when the workflow itself fails, since a missing mail is then the only signal | No alert |
| D-04 | Exclude repositories by name, such as `ebit-task` in the earlier design | Only archived and forked repositories are excluded |
| D-05 | Keep a per-container table, or only list problems | Problems only; Grafana and Dozzle hold the full view |
| D-06 | Send time relative to the 07:00 research mails | 07:10 KST, delivered by the next sender run |

#### Behavior Contract

##### Inputs and Outputs

- Input: GitHub REST (`/user/repos`, `/search/issues`) with credential `github-status-read`; Prometheus `prometheus:9090`, Alertmanager `alertmanager:9093` and Gatus `gatus:8080` on `obs_net`.
- Output: one `general_mail.submit` call a day with producer `n8n-ops`, key `infra-status:<KST date>`, template `infra-status` v1 and variables `date`, `issues`, `body`; expiry at 23:59 KST the same day.
- Invariant: the workflow reads only, holds no address or secret, and stays inactive until the owner turns it on.

##### Failure Behavior

- A source that errors or returns no series where one is required counts as a problem and is named in the body.
- A second run the same day returns `duplicate`; a changed body the same day returns `idempotency_conflict`; both end the run without a second mail.
- Any other ledger answer fails the run at `Check Submit`.

#### Acceptance Criteria

##### Criteria

- **AC-0001**: The generated workflow matches its generator, is inactive, has no SMTP node and reaches only the allowed hosts (C-01).
- **AC-0002**: The submit query is accepted once and then answered `duplicate` against a real ledger (C-02).
- **AC-0003**: Hosted CI passes on the PR head (C-03).
- **AC-0004**: After the owner's apply steps, one manual run leaves an `accepted` request and the mail arrives with the expected subject (C-04).
- **AC-0005**: The next 07:10 run sends without a manual step (C-05).

##### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | Workflow shape and report logic | `tests.validation.test_n8n_infra_status_mail` | Static JSON and stubbed node input | After each change | Automated |
| C-02 | Ledger answers | `StatusSubmitSql` on PostgreSQL 16 | Isolated database, not HOME | After the SQL changes | Automated |
| C-03 | Repository gates | Hosted CI on the PR head | GitHub Actions | Before merge | Automated |
| C-04 | First real mail | Owner's manual run, `general_mail.request` row, inbox | HOME runtime | After apply | Observation |
| C-05 | Scheduled mail | Next day's 07:10 run and inbox | HOME runtime | Day after activation | Observation |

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
