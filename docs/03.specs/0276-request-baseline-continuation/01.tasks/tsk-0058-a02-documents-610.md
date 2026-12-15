---
title: "A02 Documents Task for Package 6.1.0"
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
artifact_id: "SPEC-0276-TSK-0058"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-13"
---

# A02 Documents Task for Package 6.1.0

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

Own AC-0068 and W67 in the [Spec](../spec.md) and [Plan](../plan.md): step 2 of 16 (`docker/A02-DOCUMENTS`) of the governance precutover package 6.1.0. It reconciles the 82 document rows of the package against current source: promote still-current facts from temporary product design documents into durable operations owners, apply the MODIFY, MERGE and KEEP rows of `docs/00.workspace`, record the owner's file naming rule and its P17 rename plan, classify `docs/90.references`, and compare the template sets of the local workspaces. No document is deleted, moved or renumbered in this step.

##### Inputs and Authority

The package's A02 prompt and its document disposition rows (`.workspace/workspace-governance-precutover-6.1.0-20261211/`), the owner's answers of 2026-12-13 (Q11 Docker Wiki obligation not selected; Q13 Codex configured, native observation deferred; file naming `NNNN-kebab-case` applied at P17), and the earlier package decisions Q01, Q09, Q12 and Q13. Q01 (Git history reset at P17) overrides the disposition row for the summarize-and-delete decision that still said history is kept.

#### Execution Log

##### Work Performed

###### Promotion into operations documents (PR #1676)

Five parallel workers, one per domain group, each checked every promoted fact against current Compose, configuration, scripts or tests before writing it, in Korean as the operations folder guide requires. 71 documents changed (guides, policies, runbooks). Claims that current source contradicts were corrected or left out:

| Claim in the design source | Current fact written |
| --- | --- |
| Grafana state lives in `mng-pg` | SQLite `grafana.db` in the `grafana-data` volume; `mng-pg` is only a read datasource |
| Tempo retention not set | `block_retention: 24h` in `tempo.yaml`; deletion not observed |
| Shared HSTS and request buffering middleware | Neither exists; buffering is set only on individual file routes |
| Open Notebook LAB profile `notebook` | `lab-open-notebook`; `notebook` is only the promotion target |
| A sealed OpenBao passes the healthcheck | Only status 0 is healthy |
| MLflow SDK path unauthenticated on `edge_net` | MLflow is on `mlflow_ingress_net`; claim dropped |

The Kafka guide and the kafka-cluster LAB guide no longer point to Git history for removed CDC material; they state the current source and that recreating it needs new work and approval.

###### Workspace documents

Three parallel workers applied the 30 MODIFY rows, the 0037 to 0048 merge and the KEEP rows under the owner decisions; every file kept its envelope and payload language and got one minor version bump. No file was renamed.

| Area | Main changes |
| --- | --- |
| Process and project (8 files) | Release publication routed to the Release Runbook; no Git history recovery pointer (new DOCUMENT-RELATIONS-R48/R49, DOCUMENTATION-PROTOCOL-R264); naming rule R265 and `.workspace/<request-id>/` lifecycle R266; work branch, lease and check-reuse rules GIT-WORKFLOW-R84 to R87; cooldown, rollback and unconfirmed-protection rules GITHUB-GOVERNANCE-R128 to R130; cancellation procedure moved to the SDLC; Stage 02/03 marked temporary; providers Claude, Codex and Antigravity; 15 rule IDs with no outside reference removed |
| Quality, environment, maintenance and folder READMEs (13 files) | Readiness evidence facts promoted from the retiring readiness description and decision; question budget and approval reuse; Antigravity described only as installed and not yet observed; Codex native observation deferred |
| Workspace decisions and descriptions (11 files) | ADR-0048 now owns ADR-0037's waiting, cancellation and terminality meaning (0037 keeps a status note and retires at P17); ADR-0051 follows Q01 (P17 resets managed history; PR refs, caches and clones are not guaranteed to be erased); ADR-0049 separates `.workspace`, `.workspace-memory` and `.worktrees` and bounds a Wiki database; ADR-0063 records the naming rule |

###### File naming plan (applied at P17)

Every document in the numbered subfolders of `docs/00.workspace/` becomes `NNNN-kebab-case.md`, numbered from 0001 per folder; `README.md`, `AGENTS.md` and `CLAUDE.md` keep their names. The rename and every reference (813 referencing files today) change together in P17; current names stay valid until then. 0037 is retired at P17 after its meaning moved into 0048, so the decisions folder renumbers without it.

| Folder | Now | At P17 |
| --- | --- | --- |
| `01.project` | `glossary.md`, `stage-authoring-matrix.md` | `0001-glossary.md`, `0002-stage-authoring-matrix.md` |
| `02.architecture/01.descriptions` | `0027-…`, `0030-…` | `0001-…`, `0002-…` |
| `02.architecture/02.decisions` | `0032`, `0034`, `0044`, `0048`, `0049`, `0051`, `0057`, `0063` (0037 retired) | `0001` to `0008` in that order |
| `03.process` | `document-relations`, `document-versioning`, `documentation-protocol`, `git-workflow`, `github-governance`, `sdlc` | `0001` to `0006` in that order |
| `04.quality` | `approval-boundaries`, `quality-standards`, `task-checklists`, `validation-routing` | `0001` to `0004` |
| `05.environment` | `onboarding` | `0001-onboarding.md` |
| `06.maintenance` | `harness-maintenance`, `session-observability`, `shared-memory`, `task-execution` | `0001` to `0004` |

###### References classification (`docs/90.references`)

39 files. After P17 only the folder README and the `01.research`, `02.audits` and `03.data` READMEs remain.

| Folder | Durable references | Disposition |
| --- | --- | --- |
| `01.research/0002-agentic-engineering-research-pack` (22 files) | 8 (agentic policy, ADR 0034, security-updates README and handoff files) | Move the still-current facts into those owners before P17, then DELETE_AT_P17 |
| `01.research/0084-github-actions-platform` | 0 | DELETE_AT_P17 |
| `01.research/0085-workspace-engineering-main-baseline-assessment` | 0 | DELETE_AT_P17 |
| `01.research/0096-archive-disposition-consistency` | 0 | DELETE_AT_P17 |
| `01.research/0097-exam-public-data-app-planning` (6 files) | 0 | DELETE_AT_P17 |

###### Template comparison

| Workspace | Template files | Common contract | Ownership registry |
| --- | --- | --- | --- |
| hy-home.docker | 64 | 1.1.0 | absent |
| hy-home.k8s | 50 | 1.1.1 | present |
| Project-Template | 80 | 1.1.1 | present |
| blog-data | not on this host | not compared | not compared |

Docker is one patch behind; the core 1.1.1 patch and the ownership registry are A02A's work. No mixed-runner (Q06) remnant exists: the only self-hosted wording is the Renovate service and the inference-API prohibition.

###### Closing 2026-12-16

Source: user

On 2026-12-16 the user directed, ahead of P17, that the Stage 03 items that can legitimately be closed are closed; the owner, @buenhyden, accepted the outstanding criteria on 2026-12-15 ("모두 수용"). Every criterion this Task decides is accepted, every Plan pair it holds has a PASS row and no required non-PASS row is unresolved, so it is completed. The open items under Remaining Conditions stay with the owners named there.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0058 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0058 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0058 | in-progress | completed | #closing-2026-12-16 |

##### Blockers and Decisions

- Owner decisions 2026-12-13: Docker Wiki obligation not selected (Q11); Codex native observation deferred while its subscription is ended (Q13); `NNNN-kebab-case` naming applied at P17. Question budget used: 4 of 5.
- No document was deleted, moved or renumbered; P17 performs those after A12 and A13.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0068 | W67 | review | Package A02 rows, 48 PROMOTE rows over 78 targets | Five workers, reading current source | Fact check of each promoted claim against Compose, configuration, scripts and tests | 0 | PASS | 71 operations documents in #1676; six contradicted claims corrected or dropped | true | - |
| E02 | AC-0068 | W67 | automated | #1676 branch | markdownlint-cli2, check-document-metadata, check-operations-catalog, check-document-links | `markdownlint-cli2`; `check-document-metadata.py --mode check-changed`; `check-operations-catalog.py`; `check-document-links.py --mode alignment` | 0 | PASS | 71 files 0 errors; 0 metadata violations; catalog PASS; links PASS | true | - |
| E03 | AC-0068 | W67 | automated | `docs/00.workspace`, `docs/90.references`, template folders of three workspaces | git, Python 3.12 | `git ls-files`, referencing-file counts, template file and contract version comparison | 0 | PASS | 28-file rename plan, 813 referencing files; 5 reference folders classified; Docker contract 1.1.0 vs 1.1.1 | true | - |
| E04 | AC-0068 | W67 | automated | Combined A02 workspace branch | markdownlint-cli2, check-document-metadata, check-document-links, document governance suite | `markdownlint-cli2`; `check-document-metadata.py --mode check-changed`; `check-document-links.py --mode alignment`; `unittest discover -s tests/lib/document_governance` | 0 | PASS | 0 lint errors; 0 metadata violations; links PASS; the one failing reference test was an unsorted fixture pick (the 0097 README quotes no `artifact_id`), fixed to use the sorted helper, module 21/21 | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-12-15 ("b5 수용").

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0068 | accept | accepted | E01,E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- Owner acceptance of the document reconciliation: given on 2026-12-15 ("b5 수용"). The follow-ups below are not evidence rows and stay open apart from AC-0068.
- Follow-ups found during promotion and workspace edits: the Release Runbook needs the precedence and backport wording; Antigravity has no Provider Registry entry yet (A04); POL-0086 still states a flat 7-day `minimumReleaseAge` against GITHUB-GOVERNANCE-R129; `.agents/governance/agentic.md` does not state the question budget number; `infra/07-workflow/n8n/workloads/search-tools/README.md` has two `stage-link-outside-docs` findings.
- Follow-ups found during promotion, outside this step's rows: POL-0073 still cites owner commit SHAs (breaks after the P17 history reset); POL-0073 R5 requires a CIDR allowlist the LAB Compose does not declare; the hermes README receiver table still names `bcefdc0c0b`; POL-0021 still names SPEC-0228 and ADR-0056 in text; no test checks that each root network has an explicit subnet; the security-updates ledger still lists the removed CDC profiles.

#### Handoff

##### Promotion Receipt

Durable owners now hold the current facts of the temporary design documents; the rename plan and reference dispositions are fixed for P17.

##### Next Owner

A02A (common contract 1.1.1 and ownership registry), then the owner-added A02B.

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
