---
title: "WIKI-07 Wiki Integration Acceptance Task"
version: "0.6.0"
type: "sdlc/task"
status: "cancelled"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-15"
layer: "specs"
artifact_id: "SPEC-0274-TSK-0007"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-11-30"
cancellation:
  reason: "Cancelled on 2026-12-15: the Docker Wiki is NOT_SELECTED (SPEC-0276 owner decision Q11, 2026-12-13), so the Wiki integration this Task waits for is not built here"
  authorization_ref: "#owner-decision-2026-12-15"
  criteria_disposition:
  - criterion: 31
    withdrawal_ref: "#owner-decision-2026-12-15"
  - criterion: 32
    withdrawal_ref: "#owner-decision-2026-12-15"
  - criterion: 33
    withdrawal_ref: "#owner-decision-2026-12-15"
  - criterion: 34
    withdrawal_ref: "#owner-decision-2026-12-15"
  - criterion: 35
    withdrawal_ref: "#owner-decision-2026-12-15"
---

# WIKI-07 Wiki Integration Acceptance Task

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

Own AC-0031 to AC-0035 and W31 to W35 in the [Spec](../spec.md) and [Plan](../plan.md): prompt WIKI-07 of the v10 task package, work units WIKI-07-T01 to WIKI-07-T05.

##### Inputs and Authority

On 2026-11-30 the user asked to run `prompts/active/WIKI-07_integration_acceptance_delivery.md`, limited to its scope, through merge. Asked in this chat, the owner approved SPEC-0274 and its Plan and accepted AC-0001 to AC-0030 as producer acceptance, keeping the integration criteria of this Task open. Work ran in the primary checkout on branch `docs/wiki-07-acceptance` from `main` `bae840a57`; brief `wiki-07-acceptance` bound the changed files. No live resource, client setting or secret was changed or read. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Result |
| --- | --- |
| Binding (T01) | `buenhyden/hy-home.llm-wiki` does not exist and no repository was created under `buenhyden` since 2026-11-29, so there is no Wiki application, endpoint, image or credential to bind. Source heads against the WIKI-01 pins: Project-Template@dev and hy-home.k8s@main unchanged; blog-data@dev moved since the WIKI-01 pin (details in the private record) and hy-home.docker@main from `c4f880855` to `bae840a57`; the collector pins its own revision per run, so the contract pins stay as observed records |
| Producers (T01) | On `main` `bae840a57` the three Wiki checkers report no violation and 80 Wiki tests pass with every opt-in isolated class running: PostgreSQL provisioning and RLS, Qdrant provisioning, tokens, switch and rollback, n8n import, OpenBao issue, rotation and revocation, promtool rules and the independent restore drill (13.1 s synthetic); no test container remains |
| Regression (T04) | Read-only on server A: server B's use of the shared read-only search route returned only expected statuses in 24 h (counts in the private record); Alloy accepted 727 Hermes and 259 OpenClaw spans in the last hour; all 220 alert rules evaluate without error and no Wiki alert fires; Hermes and the OpenClaw node on A have no MCP server configured, so nothing points at a Docker-internal name or another host's loopback |
| Repository (T01, 2026-11-30) | Asked in this chat, the owner chose a private repository. `buenhyden/hy-home.llm-wiki` was generated private from Project-Template `main`, which was still at the recorded `ee4f409cc`; its first commit `e549e706d` has the same root tree `f99aba75bf4f` as the template revision, so WIKI-01-H01 is READY and the contract records the visibility as confirmed. H03 and H04 now name the unallocated Wiki database as their blocker |
| Product (T02 to T04) | BLOCKED_DEPENDENCY: representative topics, the four-source collection with failure injection, Hermes and OpenClaw use, model stop, worker restart, duplicate delivery, rotation, revocation and a real restore all need the Wiki application. The earlier blocker, the repository visibility decision (WIKI-01-H01), was resolved on 2026-11-30 by the Repository row; superseded_by: Repository row, recorded 2026-12-01 by TSK-0014. The Wiki application in that repository is the remaining dependency |
| Sources (T01, 2026-11-30) | #1352 was closed for #1368: the blog-data entry follows the manifest blog-data provides privately instead of a hand-written list. Because this repository is public and blog-data private, the list, its revision and its scope stay off this repository; the entry keeps the repository identity, rights and the list's SHA-256, and the details are in the untracked private config (2026-12-01, blog-data's request). WIKI-01-H04 names `wiki-proposal/1`; the preparation-only `blog-data-handoff` contract was later retired |
| Preparation (T01, 2026-12-01) | Asked in this chat, the owner chose to retire the preparation-only `blog-data-handoff` contract, since WIKI-01-H04 now names blog-data's `wiki-proposal/1`. Its schema, fixtures, README folder, helper code (`_blog*`, `_canonical_writes`, `_digest`), test cases, `wiki-consumer.json` reuse entry and gitleaks allowlist block are removed; the kind is now an unknown contract. The other three preparation contracts are unchanged |
| Sources (T02, 2026-12-02) | On blog-data's private handoff of 2026-12-02 the untracked private config was rebound to blog-data's current listing, recomputed read-only from a scratch clone and matching the handoff (untriaged captures are no longer provided since 2026-12-01); the public listing digest was replaced, and `--private-readiness` with the supplied listing reports `READY`. WIKI-01-H04 now says a create applies after per-proposal approval and a replace is returned as patch-only. No collector exists yet, so nothing was indexed to withdraw; the collector must reconcile its earlier set against the full listing and withdraw what is no longer listed before advancing its checkpoint. Commit, listing and counts stay in the private record |
| Documents (T05) | SPEC-0274 Spec and Plan approved; TSK-0001 to TSK-0006 completed with AC-0001 to AC-0030 accepted; this Task stays open for AC-0031 to AC-0035 |

###### Test Selection

| Area | Selection | Reason |
| --- | --- | --- |
| WIKI-01 to WIKI-06 checkers and tests | Rerun | `main` moved by 13 merges since the first runs |
| Isolated container tests | Rerun | Images and provisioners must still match the running services |
| NET-W04 network acceptance | Reuse | Same routes, LAN DNS and guard; no network change since SPEC-0273 TSK-0004 |
| The shared search collection, Hermes and OpenClaw OTLP, alert rules | Rerun read-only | Regression boundary of the shared services |
| Product flow, client use, failure and restore | Blocked | No Wiki application |
| v6 archive requirements and audit items | Unverified | Not in the package |

###### External Sources

| ID | Source | Checked | Applied |
| --- | --- | --- | --- |
| W-03 | [Qdrant Snapshots](https://qdrant.tech/documentation/snapshots/) | 2026-11-30 | The restore drill recreates the alias; reused |
| W-04 | [Qdrant Ollama Embeddings](https://qdrant.tech/documentation/embeddings/ollama/) | 2026-11-30 | The embedding contract stays bound to the recorded digest |
| W-07 | [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) | 2026-11-30 | A 202 from the future Wiki API counts only as acceptance in the product test |
| W-11 | [MCP Authorization 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) | 2026-11-30 | The client test records the protocol and SDK versions once MCP is configured |
| W-13 | [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) | 2026-11-30 | Refusal and revocation cases are required for both clients |
| W-14 | [GitHub Merging a pull request](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/merging-a-pull-request) | 2026-11-30 | Delivery waits for the required checks |
| N-01 | [RFC 8375 home.arpa](https://www.rfc-editor.org/rfc/rfc8375.html) | 2026-11-30 | The Wiki route uses `wiki.hy.home.arpa` on the LAN DNS |
| N-18 | [Import-Certificate](https://learn.microsoft.com/ko-kr/powershell/module/pki/import-certificate?view=windowsserver2025-ps) | 2026-11-30 | Server B already trusts the HOME root CA (NET-W03) |

###### Owner decision 2026-12-15

Source: user

In chat on 2026-12-15 the owner, @buenhyden, cancelled this Task because the Docker Wiki is `NOT_SELECTED` (SPEC-0276 owner decision Q11, 2026-12-13): the Wiki application, its routes and its client entries that AC-0032 to AC-0034 need are not built for Docker. AC-0032 to AC-0034 stay in the Spec, so they are closed as not-required for that reason, not accepted; E04 to E06 stay NOT_RUN as history. AC-0031 and AC-0035 stay accepted as recorded on 2026-12-01, and all evidence keeps its text.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0007 | draft | cancelled | #owner-decision-2026-12-15 |

##### Blockers and Decisions

- BLOCKED_DEPENDENCY: the Wiki application in `buenhyden/hy-home.llm-wiki` (repository created 2026-11-30, WIKI-01-H01 READY), live resource creation (WIKI-02), credential issue (WIKI-04), the route (NET-W02) and the client entries (NET-W03).
- Owner values: RPO and RTO targets (WIKI-05) and the sample topics, one development and two non-development, from the Wiki app owner.
- Not re-verified: the shared v6 archive.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0031 | W31 | observation | GitHub API, 2026-11-30 | gh 2 | `gh repo view buenhyden/hy-home.llm-wiki`; `gh repo list buenhyden`; `gh api repos/<repo>/branches/<ref>` for the four sources | 0 | PASS | Repository absent; source heads as in Work Performed | true | - |
| E02 | AC-0031 | W31 | automated | `main` `bae840a57` | Python 3 (.venv), docker | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_wiki_consumer_contract tests.validation.test_wiki_shared_resources tests.validation.test_wiki_dispatch tests.validation.test_wiki_access tests.validation.test_wiki_operations tests.lib.ops.test_wiki_preparation tests.validation.test_wiki_preparation_contracts`; the three Wiki checkers | 0 | PASS | 80 tests OK with no skip; violations=0 for consumer, dispatch and access | true | - |
| E03 | AC-0031 | W31 | observation | Server A, 2026-11-30 | docker logs, Prometheus API, hermes, openclaw | Traefik statuses of server B's search route in 24 h; accepted spans by receiver in 1 h; rule health; `hermes mcp list`; `openclaw mcp list` | 0 | PASS | As in Work Performed | true | - |
| E04 | AC-0032 | W32 | observation | Wiki application | - | Product knowledge, source and permission flow with failure injection | - | NOT_RUN | No Wiki application | true | - |
| E05 | AC-0033 | W33 | observation | Hermes on A, OpenClaw on B | - | Wiki search, evidence, refusal and revocation from each client | - | NOT_RUN | No Wiki endpoint; no MCP entry on either client | true | - |
| E06 | AC-0034 | W34 | observation | Wiki application and both hosts | - | Model stop, worker restart, duplicate delivery, rotation, revocation and an independent restore with measured RPO and RTO | - | NOT_RUN | No Wiki application; the synthetic drill in E02 is not a product restore | true | - |
| E07 | AC-0035 | W35 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation after the producer acceptance | true | - |
| E08 | AC-0031 | W31 | observation | GitHub API, 2026-11-30 | gh 2 | `gh repo create buenhyden/hy-home.llm-wiki --private --template buenhyden/Project-Template`; compare the root tree of `main` with the template revision `ee4f409cc` | 0 | PASS | Private repository; tree `f99aba75bf4f` identical | true | - |
| E09 | AC-0031 | W31 | automated | Branch `fix/wiki-blog-data-source` | Python 3 (.venv), node 26.13.1 | blog-data's read-only manifest in a scratch clone; `python -m unittest tests.validation.test_wiki_consumer_contract` before and after; the Wiki suites of E02 without opt-in; the three Wiki checkers | 0 | PASS | New manifest-provision test failed before the change (KeyError) and passes; 81 tests OK, 6 opt-in classes skipped and NOT_RUN; violations=0 for consumer, dispatch and access | true | - |
| E10 | AC-0031 | W31 | automated | Retirement test before the change | Python 3 (.venv) unittest | `python -m unittest tests.lib.ops.test_wiki_preparation.PreparationTests.test_retired_blog_data_handoff_is_an_unknown_contract` | 1 | FAIL | Witnessed RED: the kind was still known and failed only at its candidate bytes | true | - |
| E11 | AC-0031 | W31 | automated | Branch `chore/retire-blog-data-handoff` | Python 3 (.venv) unittest | `python -m unittest tests.lib.ops.test_wiki_preparation.PreparationTests.test_retired_blog_data_handoff_is_an_unknown_contract` | 0 | PASS | The retired kind is an unknown contract | true | E10 |
| E12 | AC-0031 | W31 | automated | Branch `chore/retire-blog-data-handoff` | Python 3 (.venv) unittest | `python -m unittest tests.lib.ops.test_wiki_preparation tests.validation.test_wiki_preparation_contracts tests.validation.test_wiki_consumer_contract`; `check-wiki-consumer.py` | 0 | PASS | 42 tests OK; consumer violations=0; no remaining reference outside terminal records | true | - |
| E13 | AC-0031 | W31 | automated | Branch `chore/wiki-blog-data-private` | Python 3 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract` before and after; the Wiki suites of E02 without opt-in; `check-wiki-consumer.py` with and without the private config | 0 | PASS | New tests failed before the change (public details accepted, no private check); 80 tests OK, 6 opt-in classes skipped and NOT_RUN; violations=0 in both cases | true | - |

##### Resolution Links

E11 resolves E10.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0031 and AC-0035 in chat on 2026-12-01; AC-0032 to AC-0034 stay pending (#remaining-conditions). On 2026-12-15 the owner closed AC-0032 to AC-0034 as not-required and cancelled this Task (#owner-decision-2026-12-15).

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0031 | accept | accepted | E01,E02,E03,E08 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0032 | accept | not-required | E04 | #owner-decision-2026-12-15 | @buenhyden | @buenhyden | - |
| AC-0033 | accept | not-required | E05 | #owner-decision-2026-12-15 | @buenhyden | @buenhyden | - |
| AC-0034 | accept | not-required | E06 | #owner-decision-2026-12-15 | @buenhyden | @buenhyden | - |
| AC-0035 | accept | accepted | E07 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The integration criteria wait for the Wiki application. The repository visibility is set and the repository is generated (2026-11-30). In order: the Wiki application is built in that repository, the owner approves live resource creation, WIKI-04 issues credentials, NET-W02 adds the route, the app deploys with its OTLP receiver, NET-W03 registers the MCP entries on A and B, then E04 to E06 run and replace their NOT_RUN rows. The owner accepted AC-0031 and AC-0035 in chat on 2026-12-01. The owner also asked to accept AC-0032 to AC-0034 that day; they stay pending because their only evidence, the required rows E04 to E06, is NOT_RUN without a Wiki application, and a criterion with an open required row cannot be recorded as accepted.

2026-12-15: none remain. The Docker Wiki is `NOT_SELECTED` (SPEC-0276 Q11), so the sequence above is not run here; AC-0032 to AC-0034 are not-required and this Task is cancelled (#owner-decision-2026-12-15).

#### Handoff

##### Promotion Receipt

None yet: this Task records the binding, the reruns and the blocked integration.

##### Next Owner

@buenhyden for live creation and the RPO and RTO targets; the Wiki application owner for the app and the sample topics; WIKI-02, WIKI-04, NET-W02 and NET-W03 for their live steps.

None in this package since 2026-12-15: the Task is cancelled and the Docker Wiki is `NOT_SELECTED` (SPEC-0276 Q11).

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
