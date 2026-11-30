---
title: "WIKI-01 Scope and Consumption Contract Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-30"
layer: "specs"
artifact_id: "SPEC-0274-TSK-0001"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-11-30"
---

# WIKI-01 Scope and Consumption Contract Task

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

Own AC-0001 to AC-0005 and W1 to W5 in the [Spec](../spec.md) and [Plan](../plan.md): prompt WIKI-01 of the v10 task package, work units WIKI-01-T01 to WIKI-01-T05.

##### Inputs and Authority

On 2026-11-30 the user asked to run `prompts/active/WIKI-01_scope_consumption_contract.md`, limited to its scope, through merge, without rerunning the completed work. Work ran in the primary checkout on branch `feat/wiki-01-consumer-contract` from `main` `c4f880855`; brief `wiki-01-consumer-contract` bound the changed files. The package README, the prompt and its references (execution contract, external research, shared Wiki basis, current state, ownership, docs lifecycle and the requirement crosswalk rows for WIKI) were read; the shared conversation's v6 archive and its 103 requirements and 605 acceptance cases are not in the package and were not read. Asked in this chat, the owner chose a new contract with its own checker, allowed all four Git sources with third-party material excluded, and left the Wiki repository name and visibility open. No secret was read. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Result |
| --- | --- |
| Discovery (T01) | No Wiki repository exists under `buenhyden` (21 repositories listed; only `video-analysis` comes from Project-Template) and none on server A. The preparation package has 4 schemas, 8 fixtures, 2 helpers and 2 test modules; it is reused unchanged. SPEC-0212 TSK-0042 and TSK-0123 are in progress for other work and are not touched |
| Design (T02) | `superpowers:brainstorming` 7.0.2 was invoked; under this repository's precedence the Spec stands for its design document and the Plan for its plan, so no `docs/superpowers/` file was written. Alternatives and the decision are below |
| Contract (T03) | `infra/09-platform-ops/project-registration/wiki-consumer/`: `contract.schema.json`, `wiki-consumer.json` and a Korean README; `scripts/validation/check-wiki-consumer.py` and `tests/validation/test_wiki_consumer_contract.py`, registered in the script manifest and the workflow contract |
| Sources and handoffs (T04) | Four sources with ref, revision, rights, include and exclude paths and tree facts; seven completeness rules for the Git collector; five handoffs WIKI-01-H01 to H05 |
| Documents (T05) | The SPEC-0212 clause revised; the registration README lists the contract; Stage 03 index and Registry hold SPEC-0274 |

###### Requirement Crosswalk

| Source | Version or File | Owned By | Verdict | Disposition |
| --- | --- | --- | --- | --- |
| SH-01 to SH-03 template generation | Project-Template `main` `ee4f409cc`, `dev` `3ead64683` | @buenhyden, Project-Template | Related | WIKI-01-H01, BLOCKED on the repository name and visibility |
| SH-04, SH-05, SH-27 to SH-29 shared services | Interface ledger rows `dev-pg`, `qdrant`, `seaweedfs-s3`, `dev-valkey`, `keycloak`, `openbao`, `airflow-apiserver`, `alloy` | WIKI-02, WIKI-04 | Related | Contract `resources`, each allocation `PLANNED_OUTPUT` |
| SH-06, SH-34 producer and integrated states | Contract `handoffs` | WIKI-01, WIKI-07 | Related | `PRODUCER_READY` separate from integrated acceptance |
| SH-07, SH-08 Hermes and OpenClaw lookup; MCP optional | Ledger clients `CL-HERMES-A`, `CL-OPENCLAW-B` | NET-W03 | Related | Contract `consumers`, transport `http-or-mcp` |
| SH-09, SH-10 four Git sources and topics | Contract `sources` | @buenhyden, wiki-app | Related | Owner grant recorded; one development and two non-development topics go to WIKI-07 |
| SH-13 and SPEC-0204 TSK-0008 | `wiki-preparation/` | SPEC-0204 | Related | Reused at its preparation scope; its PASS is not a product result |
| SPEC-0212 TSK-0127 embedding | Client calls Ollama `/api/embed`; task prompts; `truncate:false` | WIKI-02 | Related | `wiki-embedding` need |
| SPEC-0212 TSK-0129 vault-notes | Exact vault-notes routes and r/rw JWTs | blog-data | Related | `vault-notes` reserved; the checker refuses its reuse |
| SH-16, SH-31 blog-data and deleted Vault bodies | `blog-data-handoff.schema.json` | blog-data | Related | WIKI-01-H04; tombstone rule in `data_ownership` |
| SH-20 tree truncation and pagination | GitHub Git trees API | wiki-app | Related | `collection_completeness`, WIKI-01-H03 |
| SH-21 to SH-26 authorization, receipts, no-evidence and time scope | Contract `data_ownership`, backlog | WIKI-03, WIKI-04, WIKI-07 | Related | Backlog items; no runtime claim |
| SH-35 retired paths | RES-0002-m0009 lines 48 to 56 | None | Unrelated | The retired local generator and its indexes are not restored |
| SPEC-0212 In Scope "LLM Wiki work is preparation only" | SPEC-0212 2.28.0 | SPEC-0212 | Conflicting | Revised in 2.29.0 to bound it to that package and point to SPEC-0274 |
| SPEC-0204 criterion 13 | SPEC-0204, accepted | SPEC-0204 | Related, historical | Kept as the accepted preparation scope |
| SPEC-0218 P07 non-goal | SPEC-0218 | SPEC-0218 | Unrelated | Bounded to P07; no change |
| Old v9 D14 language application | Package `LEGACY_TASK_DISPOSITION.json` | WIKI-06 | Unrelated | No backlog item |

###### Design Decision

| Alternative | Trade-off | Outcome |
| --- | --- | --- |
| New contract with its own checker | Separate file and checker; keeps the 43 preparation tests and their meaning unchanged | Chosen by the owner |
| Extend the preparation schema with a build mode | One schema, but synthetic-only rules (`synthetic`, `deployed:false`) and real values mix in one validator | Not chosen |
| Markdown tables only | No checker, so the refusal cases the prompt requires cannot be tested | Not chosen |

No new engine is proposed: every resource is an allocation on a shared service already in the ledger, plus server B native Ollama recorded by the ledger client `CL-OPENCLAW-B`. A graph store or a new search stack waits for a real consumer and a measured gap (SH-27).

###### External Sources

| ID | Source | Checked | Installed | Applied |
| --- | --- | --- | --- | --- |
| W-01 | [PostgreSQL 18 Row Security Policies](https://www.postgresql.org/docs/18/ddl-rowsecurity.html) | 2026-11-30 | dev-pg PostgreSQL 18.7 | Owner, migrator and runtime roles stay separate and the runtime role has no BYPASSRLS (`wiki-db` need); the RLS refusal test belongs to WIKI-02 and WIKI-04 |
| W-02 | [Qdrant Security](https://qdrant.tech/documentation/security/) | 2026-11-30 | Qdrant v1.20.2 | Collection r and rw only; `manage` is not in the access vocabulary; no master key on the app or a desktop |
| W-04 | [Qdrant Ollama Embeddings](https://qdrant.tech/documentation/embeddings/ollama/) | 2026-11-30 | Ollama on server B | The client embeds and writes the vectors; Qdrant does not call Ollama |
| W-10 | [GitHub REST API Git trees](https://docs.github.com/en/rest/git/trees) | 2026-11-30 | GitHub API | `truncated` read per source; the completeness rules make a truncated or partial run publish nothing |
| W-11 | [MCP Authorization 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) | 2026-11-30 | Hermes v0.23.5, OpenClaw 2026.11.5; MCP support for a Wiki endpoint not checked | MCP stays optional (`http-or-mcp`); token audience checks go to WIKI-04 if MCP is adopted |
| W-13 | [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) | 2026-11-30 | Not applicable to a contract | Default deny and no cached answer after revocation (`data_ownership`); per-request enforcement belongs to the app |

###### State Axes

| Axis | State |
| --- | --- |
| User progress | WIKI-01 requested; WIKI-02 to WIKI-07 not started |
| Source | Contract, schema, checker and test written |
| Verification | Local checks PASS (below); hosted CI at delivery |
| Deployment | None; no resource, credential or repository created |
| Git delivery | Recorded at merge |
| Document lifecycle | SPEC-0274 Spec, Plan and this Task `draft` |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0001 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0001 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0001 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- BLOCKED: the Wiki repository name, visibility and location (owner); the generation (WIKI-01-H01) waits for them.
- BLOCKED_DEPENDENCY: the collector completeness tests (H03), the blog-data candidate handoff (H04) and the resource allocations (H05) wait for the Wiki workspace and its project ID.
- Exclusions chosen by the agent: blog-data `10_Inbox/`, `40_Journal/`, `50_Calendar/`, `60_Assets/`, `site/` and `.claude/`; secret and scratch paths in the other sources. The owner can widen them by changing the contract.
- The generic registration schema has no `$id` in its file (its URN is bound in memory by the preparation test), so it is not listed in `reuses`; the registration document is written once the project ID is approved.
- The hy-home.docker revision is the base `c4f880855`; a later commit moves `main`, and the contract is refreshed when the collector pins a run.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0004 | W4 | observation | GitHub API, 2026-11-30 | gh 2 | `gh api repos/buenhyden/<repo>/branches/<ref>`, `git/trees/<ref>?recursive=1`, `contents/.gitmodules`, `contents/LICENSE`; `gh repo list buenhyden` | 0 | PASS | Revisions, visibility, `truncated=false`, entries, one submodule, symlinks, no LFS and no LICENSE as recorded; no Wiki repository | true | - |
| E02 | AC-0001 | W1 | observation | Package references and repository documents | review | Crosswalk against SH-01 to SH-35, TSK-0008, TSK-0127, TSK-0129, RES-0002-m0009 and the SPEC-0204, SPEC-0212 and SPEC-0218 clauses | - | PASS | As in the crosswalk table | true | - |
| E08 | AC-0002 | W2 | observation | Brainstorming skill and the owner's answers in chat | review | Alternatives, chosen contract shape and owner decisions against the chat record | - | PASS | As in the design decision table | true | - |
| E09 | AC-0005 | W5 | observation | SPEC-0212 2.29.0 and the contract backlog | review | Revised clause against the historical acceptance; backlog owners and absence of an old D14 item | - | PASS | One owner per backlog item; no D14 item | true | - |
| E03 | AC-0003 | W3 | automated | Branch | Python 3, jsonschema | `python3 scripts/validation/check-wiki-consumer.py` | 0 | PASS | sources=4 allowed=4 resources=9 blocked=1 planned_output=16 handoffs=5 violations=0 | true | - |
| E04 | AC-0003 | W3 | automated | Branch | Python 3 | `python3 -m unittest tests.validation.test_wiki_consumer_contract` | 0 | PASS | 8 tests OK; with the five semantic rule groups stubbed out, 7 refusal tests fail (RED) | true | - |
| E10 | AC-0004 | W4 | automated | Branch | Python 3, jsonschema | `python3 scripts/validation/check-wiki-consumer.py` | 0 | PASS | Four sources, completeness rules and five handoffs hold; violations=0 | true | - |
| E05 | AC-0003 | W3 | automated | Branch | Python 3 | `.venv/bin/python -m unittest tests.lib.ops.test_wiki_preparation tests.validation.test_wiki_preparation_contracts tests.validation.test_project_registration` | 0 | PASS | 43 tests OK, the count TSK-0008 recorded; the system Python lacks `referencing`, so the repository virtual environment runs them | true | - |
| E06 | AC-0003 | W3 | automated | Branch | Python 3 | `check-script-manifest.py`; `python3 -m unittest tests.lib.test_surface_ownership` | 0 | PASS | Manifest valid; surface ownership OK | true | - |
| E07 | AC-0005 | W5 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode language`, `--mode alignment`, `--mode commands`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, approved SPEC-0274 and its Plan and accepted the criteria below in chat on 2026-11-30 as producer acceptance after the WIKI-07 rerun on `main` `bae840a57`; integration stays with TSK-0007.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | accept | accepted | E02 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0002 | accept | accepted | E08 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0003 | accept | accepted | E03,E04,E05,E06 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0004 | accept | accepted | E01,E10 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0005 | accept | accepted | E07,E09 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The criteria are accepted. The items below stay open as owner or integration steps; TSK-0007 tracks them:

The owner approves SPEC-0274 and accepts AC-0001 to AC-0005. The repository name and visibility stay open; they block only the generation step.

#### Handoff

##### Promotion Receipt

`infra/09-platform-ops/project-registration/wiki-consumer/` and `check-wiki-consumer.py` hold the result.

##### Next Owner

@buenhyden for approval and the repository decision; WIKI-02 to WIKI-07 and NET-W03 for the backlog items in the contract; the Wiki workspace for WIKI-01-H03 and H04 once it exists.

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
