---
title: "P12-T05 Docker Documents, QA, CI and Handoff Currency Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-01"
layer: "specs"
artifact_id: "SPEC-0274-TSK-0014"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-12-01"
---

# P12-T05 Docker Documents, QA, CI and Handoff Currency Task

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

Own AC-0042 and W42 in the [Spec](../spec.md) and [Plan](../plan.md): prompt `prompts/docker/P12-T05.md` of the git-ignored v6.1 LLM Wiki task package. The prompt binds the Docker changes of the P12 run to their documents, QA, CI selection and handoff, and separates the current state from dated history.

##### Inputs and Authority

On 2026-12-01 the user asked to run P12-T05, limited to its scope, through merge, without re-running completed work. Work ran in the primary checkout on branch `docs/p12-t05-handoff-currency` from `main` `470b46c9c`; brief `p12-t05-handoff-currency` bound the changed files. Predecessor outputs P12-T02 to P12-T04 are recorded in TSK-0011 to TSK-0013 and merged in #1383 to #1385; the package's planned JSON files are carried by those Task tables, not produced as files. No code, Compose, workflow, secret or live resource was changed; runtime was not touched. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

###### Changes

- **Plan Constraints.** The 2026-11-30 facts that no Wiki repository existed and that the name and visibility were open stay as written, with a superseding line: the owner chose them the same day and `buenhyden/hy-home.llm-wiki` was generated private (TSK-0007 Repository row). The remaining blocker is the Wiki application.
- **TSK-0007 Product row.** Its blocker read "the repository visibility decision first"; it now records that this blocker was resolved by the Repository row on 2026-11-30, keeps the earlier wording's history with `superseded_by` and the recording date, and names the Wiki application as the remaining dependency. Its NOT_RUN rows E04 to E06 are unchanged.

###### Consumer and Selector Currency

| Changed surface (PR) | Direct consumers | CI selection | Disposition |
| --- | --- | --- | --- |
| `interface-policy.json` host identity and checker (#1382) | `check-interface-policy.py`, its test; wiki consumer and access checkers read the ledger | Named in the workflow contract (E02) | NO_CHANGE: consumers updated in the same PR |
| `check-wiki-consumer.py`, consumer schema v2 and contract (#1383) | Consumer test, consumer README; no other reader of the contract `$id` (E03) | Named in the workflow contract | NO_CHANGE |
| `collection.py`, Qdrant spec (#1383) | Shared-resources test, Qdrant README, RUN-0112 | The `infra/` path rule selects the `repository-integrity` suite, whose compose-baseline node runs `test_wiki_shared_resources` (E02) | NO_CHANGE: reached by the broad rule, not a named path |
| `dispatch_policy.py`, `workflow.json`, binding, checker (#1384) | Dispatch test, dispatch README | `infra/07-workflow/n8n/workloads/wiki-dispatch/` rule (E02) | NO_CHANGE |
| `check-wiki-access.py`, retrieval fixture, operations contract (#1385) | Access and operations tests, consumer README, RUN-0112 | Named in the workflow contract | NO_CHANGE |
| Readiness README (#1382) | Human readers only | Document gates | NO_CHANGE |

###### Observation and Dashboard Currency

| Surface | Source and tests | Live observation | Disposition |
| --- | --- | --- | --- |
| Grafana `Applications/hermes-agent` (#941, merged 2026-11-11) | Dashboard contract tests pass (E04) | Criterion 108 accepted 2026-11-15 with Tempo, Loki and `hermes_gateway_*` readback (SPEC-0212 TSK-0055) | REUSE_ACCEPTED; a new viewer check of the panels is NOT_RUN (E05) |
| Grafana `Applications/hermes-research` | Dashboard contract tests pass (E04) | Recorded with the research report flow (SPEC-0204 TSK-0022) | REUSE_ACCEPTED; viewer check NOT_RUN (E05) |
| Alloy Hermes receiver `127.0.0.1:4320` with its bearer | Unchanged | TSK-0055 live readback | REUSE_ACCEPTED; no Wiki receiver, secret or port added (TSK-0013 E06) |

###### Environment Separation

| Change | Local | Hosted CI | Native or live |
| --- | --- | --- | --- |
| P12-T01 to P12-T04 code and contracts | Suites and checkers PASS (TSK-0010 to TSK-0013) | candidate-core, quality and routing PASS on #1382 to #1385 | Isolated container classes PASS on 2026-12-01 after the owner's approval (TSK-0011 E16, TSK-0012 E10, TSK-0013 E11 and E12); runner refusal and API-stub runs have no test (TSK-0012 E08); Wiki API, allocation and restore NOT_RUN |
| P12-L01 n8n setting and volume retirement | Tests PASS (TSK-0009) | PASS on #1380 | n8n recreated and volumes removed with owner approval (TSK-0009 E16, E17) |

###### History Kept, Not Current

- The retired preparation `blog-data-handoff` appears only in SPEC-0204 TSK-0008, SPEC-0274 TSK-0001 (completed) and dated TSK-0007 and TSK-0009 rows, and in a test that asserts it no longer exists (E03). No current document routes to it; the current preparation contracts are the three schemas and H04 uses blog-data `wiki-proposal/1`.
- `blog-data.private.json` is described as untracked input; the public check does not read it, and its readiness is the separate `--private-readiness` check, which reported NOT_READY (TSK-0011 E08).
- PR #934 (TSK-0052 criterion 104 dated lookups) was closed unmerged; no current document cites it (E03), and it is not adopted.
- The WIKI-01-H01 contract text still says to generate the repository, although it was generated on 2026-11-30; its recovery is already non-destructive. The `wiki-app` owner note says "not created on 2026-11-30". Both are in `wiki-consumer.json`, whose single writer is P12-T02: handed off, not edited here.

###### Single-Writer Handoff

| Files | Writer | Consumers |
| --- | --- | --- |
| `wiki-consumer.json`, `contract.schema.json`, `check-wiki-consumer.py`, Qdrant `collection.py` and spec | P12-T02 | P05-T01 (source registry), P05-T03 (fencing), P10 (private listing), WIKI-07 |
| `wiki-dispatch/` workflow, binding, policy; `check-wiki-dispatch.py` | P12-T03 | P05-T03 (job, lease, next attempt), P06-T02 (API compatibility fixture) |
| `access-policy.json`, `retrieval-response.schema.json`, retrieval fixture, `operations-contract.json`, `check-wiki-access.py` | P12-T04 | P05 (response contract), the Wiki application (runtime enforcement) |
| `interface-policy.json` | NET-W01 owner; host identity added by P12-T01 | NET-W02 route, NET-W03 MCP registration |
| SPEC-0274 Tasks WIKI-01 to WIKI-07 | TSK-0001 to TSK-0007 | TSK-0007 integration waits for the Wiki application (BLOCKED_DEPENDENCY only for live steps; code and contract checks do not wait for a live database) |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0014 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0014 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0014 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- No owner question: every edit records a superseding fact next to the earlier one; no acceptance, FAIL or resolution was removed.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0042 | W42 | automated | `main` `470b46c9c` | git grep | Stale wording in SPEC-0274, RUN-0112 and the consumer and dispatch READMEs | 0 | PASS | Only Plan lines 48 and 50 and the TSK-0007 Product row carried pre-creation wording | true | - |
| E02 | AC-0042 | W42 | automated | `.github/workflow-contract.yml` | Python 3 (.venv), YAML parse | Path rules and suite roots that reach each changed provider file | 0 | PASS | Every changed file is selected; `collection.py` only through the `infra/` rule and the `repository-integrity` suite | true | - |
| E03 | AC-0042 | W42 | automated | `main` `470b46c9c` | git grep, gh | `blog-data-handoff`, `wiki-consumer:contract:v1`, `#934` references; `gh pr view 934 941` | 0 | PASS | No current routing to the retired schema or the old contract `$id`; #934 CLOSED unmerged and uncited; #941 merged 2026-11-11 | true | - |
| E04 | AC-0042 | W42 | automated | `main` `470b46c9c` | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_quality_observability tests.validation.test_compose_baseline_gates` | 0 | PASS | 170 tests OK, 29 opt-in skipped (NOT_RUN) | true | - |
| E05 | AC-0042 | W42 | observation | Grafana Hermes dashboards | - | Viewer check of the panels | - | NOT_RUN | Not part of this run; TSK-0055 holds the accepted live readback | false | - |
| E06 | AC-0042 | W42 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0042 in chat on 2026-12-01.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0042 | accept | accepted | E01,E02,E03,E04,E06 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner accepted AC-0042 on 2026-12-01. The dashboard viewer check (E05) stays NOT_RUN; the isolated container classes ran on 2026-12-01 after the owner's approval (TSK-0011 E16, TSK-0012 E10, TSK-0013 E11 and E12); the stale H01 wording goes to P12-T02.

#### Handoff

##### Promotion Receipt

The Plan Constraints and the TSK-0007 Product row hold the superseding facts.

##### Next Owner

- P12-T02: the WIKI-01-H01 contract wording and the `wiki-app` owner note in `wiki-consumer.json`.
- P05, P06 and P10: the handoffs in the single-writer table.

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
