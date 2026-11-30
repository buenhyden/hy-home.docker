---
title: "WIKI-06 Wiki Document, Spec and Agent Hygiene Task"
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
artifact_id: "SPEC-0274-TSK-0006"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-11-30"
---

# WIKI-06 Wiki Document, Spec and Agent Hygiene Task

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

Own AC-0027 to AC-0030 and W27 to W30 in the [Spec](../spec.md) and [Plan](../plan.md): prompt WIKI-06 of the v10 task package, work units WIKI-06-T01 to WIKI-06-T04.

##### Inputs and Authority

On 2026-11-30 the user asked to run `prompts/active/WIKI-06_docs_specs_agent_hygiene.md`, limited to its scope, through merge, and to close what is missing or differs from the requirements. Asked in this chat, the owner accepted SPEC-0212 criteria 179, 180 and 182 and kept TSK-0124 in progress until its owner step and E09. Work ran in the primary checkout on branch `docs/wiki-06-hygiene` from `main` `f3d0137f7`; brief `wiki-06-hygiene` bound the changed files. The shared conversation's v6 archive with its 103 requirements, 605 acceptance cases and 16 audit items is not in the package and was not re-verified. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Result |
| --- | --- |
| Inventory (T01) | 204 tracked Stage 03 documents outside READMEs: 12 Specs, 12 Plans, 178 Tasks and the folder `AGENTS.md` and `CLAUDE.md`. A case-insensitive scan of every body finds 45 that mention the Wiki; each is classified below. The other 159 contain no Wiki term and are recorded as unrelated by that scan only: their bodies were not reviewed for meaning |
| Status (T02) | The SPEC-0212 Spec clause was bounded in WIKI-01; the SPEC-0212 Plan sentence that no Wiki consumer exists now names SPEC-0274 (2.29.0). SPEC-0271 already says `ollama-exporter` stays and reads server B (NET-W01, SPEC-0273 TSK-0001 AC-0005), so it is not edited again. TSK-0122 (D05), TSK-0123 (D06) and TSK-0125 (D10) move to completed with the owner's acceptance; TSK-0122 keeps its optional E05 FAIL open for D09 and TSK-0125 keeps its resolved FAIL rows. TSK-0124 (D07) stays in progress. SPEC-0212 now holds 98 completed and 28 in-progress Tasks; the remaining in-progress Tasks are not Wiki work and are not closed here |
| Agents (T03) | `.agents`, `.claude`, `.codex` and the workflows hold no Wiki product provider or skill. `provider_surface_renderer.py --check` and `check-agent-governance-contract.py` pass, so no hook or projection defect is reproduced. One wording defect is: the knowledge-map skill said "The LLM Wiki generator" was retired, which an agent can read as the Wiki application being retired; it now names `scripts/knowledge/generate-llm-wiki.py` and states that the Wiki application is not a knowledge-map request. No generator, index or hook is recreated |
| D14 (T04) | The old v9 language application is tasks D14-T01 to D14-T05 in the package disposition ledger, all `RETIRED_BY_USER` with no active execution. No active document or prompt for it exists here; SPEC-0272 and SPEC-0274 already list it out of scope, and the only other trace, "D13, D14 held" in the completed SPEC-0212 TSK-0115, stays as a terminal record. Other `D14` strings (design labels, Docker profiles) are untouched |
| References (T04) | Links, the Stage 03 index entry for SPEC-0274 (now WIKI-01 to WIKI-06) and the Registry are current; no removed path is referenced |

###### Wiki Relevance Inventory

| Document | Path | Doc State | Verdict | Disposition | Handled By |
| --- | --- | --- | --- | --- | --- |
| SPEC-0204-TSK-0005 | `0204-service-integration-security-and-operations/01.tasks/tsk-0005-cross-tier-contracts-second-round.md` | in-progress | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0204 |
| SPEC-0204-TSK-0006 | `0204-service-integration-security-and-operations/01.tasks/tsk-0006-openbao-trust-bootstrap-and-recovery.md` | blocked | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0204 |
| SPEC-0204-TSK-0007 | `0204-service-integration-security-and-operations/01.tasks/tsk-0007-cln01-material-retirement.md` | cancelled | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0204 |
| SPEC-0204-TSK-0008 | `0204-service-integration-security-and-operations/01.tasks/tsk-0008-llm-wiki-preparation.md` | completed | Direct, historical | Completed preparation reused at its own scope | SPEC-0204 |
| SPEC-0204-TSK-0009 | `0204-service-integration-security-and-operations/01.tasks/tsk-0009-sec01-stable-security-integration.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0204 |
| SPEC-0204-TSK-0010 | `0204-service-integration-security-and-operations/01.tasks/tsk-0010-p02-secret-catalog-and-views.md` | in-progress | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0204 |
| SPEC-0204-TSK-0011 | `0204-service-integration-security-and-operations/01.tasks/tsk-0011-p03-service-integration-contracts.md` | in-progress | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0204 |
| SPEC-0204-TSK-0012 | `0204-service-integration-security-and-operations/01.tasks/tsk-0012-p04-airflow-manifest-pipeline.md` | in-progress | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0204 |
| SPEC-0204-TSK-0013 | `0204-service-integration-security-and-operations/01.tasks/tsk-0013-p05-n8n-outbox-notifier.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0204 |
| SPEC-0204-TSK-0014 | `0204-service-integration-security-and-operations/01.tasks/tsk-0014-p06-openbao-consumer-migration.md` | in-progress | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0204 |
| SPEC-0204-TSK-0015 | `0204-service-integration-security-and-operations/01.tasks/tsk-0015-p08-operations-document-layout.md` | in-progress | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0204 |
| SPEC-0204-TSK-0016 | `0204-service-integration-security-and-operations/01.tasks/tsk-0016-p10-opsflow-acceptance.md` | in-progress | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0204 |
| SPEC-0204-PLAN-0001 | `0204-service-integration-security-and-operations/plan.md` | approved | Partial | Phase-bounded Wiki exclusions of a historical scope; no change | SPEC-0204 |
| SPEC-0204 | `0204-service-integration-security-and-operations/spec.md` | approved | Partial | Phase-bounded Wiki exclusions of a historical scope; no change | SPEC-0204 |
| SPEC-0212-TSK-0003 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0003-active-contract-and-exclusions.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0005 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0005-smtp01-request-contract.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0006 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0006-current-coordination-audit.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0008 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0008-infra-audit-execution.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0012 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0012-archive-history-only-removal.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0018 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0018-residual-owner-choices.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0030 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0030-requirement-pair-conflict-check.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0040 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0040-workspace-inventory.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0042 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0042-models-runners-wiki.md` | in-progress | Partial | Criterion 65 accepted as preparation reuse; its other criteria are not Wiki; no change | SPEC-0212 |
| SPEC-0212-TSK-0043 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0043-opsflow-data-path.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0047 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0047-image-supply-chain-storybook.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0048 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0048-role-resource-retirement.md` | in-progress | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0212 |
| SPEC-0212-TSK-0058 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0058-w03-templates-metadata-relations.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0062 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0062-pre-w04-conformance.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0080 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0080-w00-w07-follow-up.md` | in-progress | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0212 |
| SPEC-0212-TSK-0086 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0086-sdlc-structure.md` | in-progress | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0212 |
| SPEC-0212-TSK-0118 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0118-d06-sandbox-home-v8.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0119 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0119-docs-retrieval-eval.md` | completed | Partial | Embedding retrieval baseline reused by WIKI-02; no change | SPEC-0212 |
| SPEC-0212-TSK-0120 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0120-d03-data-storage-v8.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-TSK-0123 | `0212-request-baseline-and-reconciliation/01.tasks/tsk-0123-d06-ai-sandbox-v9.md` | completed | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change; terminal body not edited | SPEC-0212 |
| SPEC-0212-PLAN-0001 | `0212-request-baseline-and-reconciliation/plan.md` | approved | Conflicting, resolved | Consumer-assignment sentence bounded and pointed to SPEC-0274 in 2.29.0 | WIKI-06 |
| SPEC-0212 | `0212-request-baseline-and-reconciliation/spec.md` | approved | Conflicting, resolved | Preparation-only clause bounded and pointed to SPEC-0274 in 2.29.0 (WIKI-01) | WIKI-01 |
| SPEC-0218-TSK-0002 | `0218-common-controls-and-exceptions/01.tasks/tsk-0002-p07-root-resource-optimization.md` | in-progress | Partial | Mentions the Wiki as an exclusion or a pointer to the preparation package; no change | SPEC-0218 |
| SPEC-0218 | `0218-common-controls-and-exceptions/spec.md` | approved | Partial | Phase-bounded Wiki exclusions of a historical scope; no change | SPEC-0218 |
| SPEC-0274-TSK-0001 | `0274-wiki-consumption-contract/01.tasks/tsk-0001-wiki-01-scope-contract.md` | draft | Direct | Active Wiki package; Tasks wait for owner acceptance | WIKI-01 to WIKI-06 |
| SPEC-0274-TSK-0002 | `0274-wiki-consumption-contract/01.tasks/tsk-0002-wiki-02-shared-resources.md` | draft | Direct | Active Wiki package; Tasks wait for owner acceptance | WIKI-01 to WIKI-06 |
| SPEC-0274-TSK-0003 | `0274-wiki-consumption-contract/01.tasks/tsk-0003-wiki-03-dispatch.md` | draft | Direct | Active Wiki package; Tasks wait for owner acceptance | WIKI-01 to WIKI-06 |
| SPEC-0274-TSK-0004 | `0274-wiki-consumption-contract/01.tasks/tsk-0004-wiki-04-access.md` | draft | Direct | Active Wiki package; Tasks wait for owner acceptance | WIKI-01 to WIKI-06 |
| SPEC-0274-TSK-0005 | `0274-wiki-consumption-contract/01.tasks/tsk-0005-wiki-05-operations.md` | draft | Direct | Active Wiki package; Tasks wait for owner acceptance | WIKI-01 to WIKI-06 |
| SPEC-0274-PLAN-0001 | `0274-wiki-consumption-contract/plan.md` | draft | Direct | Active Wiki package; Tasks wait for owner acceptance | WIKI-01 to WIKI-06 |
| SPEC-0274 | `0274-wiki-consumption-contract/spec.md` | draft | Direct | Active Wiki package; Tasks wait for owner acceptance | WIKI-01 to WIKI-06 |

###### External Sources

| ID | Source | Checked | Installed | Applied |
| --- | --- | --- | --- | --- |
| W-10 | [GitHub REST API Git trees](https://docs.github.com/en/rest/git/trees) | 2026-11-30 | Local Git checkout | The inventory denominator comes from `git ls-files`, not from a remote listing, so truncation does not apply; list, keyword scan and semantic review stay separate counts |
| W-13 | [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) | 2026-11-30 | Not applicable | No document change widens an access rule; the WIKI-04 contract stays the owner |
| W-14 | [GitHub Merging a pull request](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/merging-a-pull-request) | 2026-11-30 | Repository rules | Delivery waits for the required checks; no rule is bypassed |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274 | draft | approved | #criterion-decisions |
| SPEC-0274-PLAN-0001 | draft | approved | #criterion-decisions |
| SPEC-0274-TSK-0006 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0006 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0006 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Not re-verified: the shared conversation's v6 archive (103 requirements, 605 acceptance cases, 16 audit items) is not in the package.
- TSK-0124 (D07) stays in progress until the owner removes the private-only entries and E09 is recorded.
- The 159 keyword-negative documents are unrelated by keyword only; a semantic review was not done.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0027 | W27 | automated | `main` `f3d0137f7` | git, grep | `git ls-files 'docs/03.specs/*.md'`; `git grep -l -i wiki -- 'docs/03.specs/*.md'`; status field per file | 0 | PASS | 204 documents; 45 Wiki-mentioning rows classified; 159 keyword-negative | true | - |
| E02 | AC-0028 | W28 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation after the three Task transitions and the Plan pointer | true | - |
| E03 | AC-0029 | W29 | automated | Branch | Python 3 | `python3 scripts/operations/provider_surface_renderer.py --check`; `python3 scripts/validation/check-agent-governance-contract.py` | 0 | PASS | drift=0 before and after the skill wording change; failures=0 | true | - |
| E04 | AC-0030 | W30 | automated | Branch | Python 3, git | `check-document-links.py --mode language`, `--mode alignment`, `--mode commands`; `git grep -l -i` for the D14 task IDs and the language-app terms | 0 | PASS | No link failure; D14 appears only in out-of-scope lists and one terminal record | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, approved SPEC-0274 and its Plan and accepted the criteria below in chat on 2026-11-30 as producer acceptance after the WIKI-07 rerun on `main` `bae840a57`; integration stays with TSK-0007.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0027 | accept | accepted | E01 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0028 | accept | accepted | E02 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0029 | accept | accepted | E03 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0030 | accept | accepted | E04 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The criteria are accepted. The items below stay open as owner or integration steps; TSK-0007 tracks them:

The owner approves and accepts AC-0027 to AC-0030, and decides SPEC-0274 as a whole after WIKI-07.

#### Handoff

##### Promotion Receipt

The inventory and dispositions above, the SPEC-0212 Plan pointer, the three SPEC-0212 Task closures, the knowledge-map skill wording and the Stage 03 index hold the result.

##### Next Owner

@buenhyden for TSK-0124 and SPEC-0274 acceptance; WIKI-07 for the integrated Wiki acceptance.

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
