---
title: "Document Owners Task"
version: "0.6.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0008"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-01"
---

# Document Owners Task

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

Own AC-0009 and W8 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-01 the user asked, in this chat, to run `prompts/docker/C05-DOCUMENT-OWNERSHIP.md` of package 3.2.0 (findings D-06, D-07, D32-HOOK-02 and D32-SKILL-02) through merge. The package's document reorganisation map (84 rows) and design D05 set the sources, targets and phases. Work starts on branch `docs/c05-document-owners` from `main` `2086479d0` under brief c05-owners. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Scope split: PR 1 separates the mixed docs00 and agent rules into the six planned owners and dedupes the vocabularies; PR 2 moves current product knowledge from docs02 to docs05 and switches durable consumers.
- Kept out of scope: the reference-direction checker and the Release responsibility (C06), the check-equivalence rules D-01 and D-02 (C07), the SPEC-0204 Task paths in `infra/03-security/openbao/secret-catalog.json` (C06 and P17), and deleting docs02, renumbering and history cutover (P17).
- Already done and only re-checked: D32-HOOK-02 (TSK-0004) and D32-SKILL-02 (TSK-0006).
- PR 1 ran four native doc-writer units through `work_dispatch.py` claim, settle and integrate in this session (plan `SPEC-0276-TSK-0008`, brief c05-owners revision 1): U1 split `documentation-protocol.md` into `document-relations.md` (DOCUMENT-RELATIONS-R1..R39 from R7..R45) and `document-versioning.md` (R1..R29 from R60..R64 and R163..R186); U2 moved check routing from `quality-standards.md`, `github-governance.md`, `git-workflow.md` and `task-checklists.md` into `validation-routing.md` (R1..R142) and GitHub approval rows into APPROVAL-BOUNDARIES R56..R63; U3 split `harness-maintenance.md` into `shared-memory.md`, `session-observability.md` and `task-execution.md` and replaced duplicate procedure prose in `environment-constraints.md` with links; U4 deduped the two vocabularies, removed Git history as the record of removed documents from bootstrap, `.agents/README.md`, `repository-map.md`, `sdlc.md` and ADRs 0032, 0034, 0037 and 0051, and added the native capability status table.
- The parent registered the six paths first, repointed 51 durable files from moved anchors, updated `scripts/manifest.yaml` doc consumers, added a script routing table to `harness-maintenance.md`, raised changed versions and re-rendered provider surfaces.
- New documents must start at `draft` (registry initial status; hosted CI passes no transition-override file), and the script manifest accepts only an active authority, so the six owners start as drafts at 0.1.0 (DOCUMENT-VERSIONING-R1) and `harness-maintenance.md` stays the manifest authority until a follow-up change activates them; that change (PR after #1397) set all six to `active` 1.0.0 and moved the nine script authorities to them.
- Independent read-only review (code-reviewer, separate context) found and the parent fixed: the candidate-expiry text in `session-observability.md` that contradicted R146 and the code; POSTFLIGHT-CHECKLIST-R2, restored to Git history as the recovery boundary for a change while retired document content comes from its current owner; GITHUB-GOVERNANCE-R75 (merge only a requested PR after required checks), lost as a false duplicate and restored as APPROVAL-BOUNDARIES-R64; the Task-record evidence of VALIDATION-ROUTING-R35; a stale `.agents/README.md` path, link labels, the R136 range and two version-history phrases in ADR-0037; and an ADR-0037 decision driver whose meaning had changed, restored.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0008 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0008 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0008 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Text moves without a change of rule meaning; a needed meaning change is reported, not made.
- PR 2 (branch `docs/c05-product-knowledge`) ran four domain units PA (01 to 04), PB (05 to 07), PC (08, 09, 11 to 14) and PD (10, 15) through claim, settle and integrate, each owning whole docs05 domain folders. They compared each mapped docs02 source with its docs05 targets and the tracked implementation, promoted current facts not yet stated (for example POL-0013 R34, the POL-0085 unseal custody, POL-0028, POL-0100, POL-0030, POL-0036, POL-0044, POL-0084, POL-0107 HOME and LAB membership, POL-0021 offsite controls) and replaced docs05 citations of docs02 owners with the docs05 owner. A read-only audit of the 08 to 15 domains then found twelve missing current facts and four contradictions; unit PE added them after re-checking the implementation (POL-0053 R66..R69 Hermes report source contract and its open Blog-data backfill handoff in RUN-0053, POL-0084 R3 and POL-0070 hardening checks, POL-0056 retirement tests, POL-0021 R46..R49, POL-0064 R27..R28, POL-0054 R28..R32 and exclusions, POL-0063 R3 and R20, POL-0057 R21..R22, POL-0094 R41..R42, POL-0070 R30..R31) and corrected the Airflow broker secret name, the removed Ollama network in RUN-0098 and the Open WebUI endpoint text.
- Implementation conflicts recorded rather than promoted: the Tempo retention keys exist in `tempo.yaml` though POL-0048 and POL-0049 said they were missing (fixed to the implemented state); ADR-0007's `dedicated-valkey` profile does not exist; ADR-0047's `perf_db` hypertables are not present; ADR-0062's move of neo4j, opensearch, open-notebook, pact-broker and wiremock to LAB has not landed (POL-0107 states the implemented state); the Open WebUI embedding tag differs from the server B tag (open in GDE-0057).
- The parent replaced the docs02 links in sixteen docs01 requirements, `quality-standards.md`, seven infra and labs READMEs and five docs05 files with the docs05 owner that holds the content. Kept: frontmatter `parent_ids` naming AD or ADR IDs, plain-text ADR mentions that record why something moved, research packs under docs90, and path fixtures in scripts and tests (structure, not content); these are P17 inputs.
- Left as is, with owner: the Git-history wording of DOCUMENTATION-PROTOCOL R205, R248..R251 and its retention values, ADR-0037's Git-object identity driver and `git-history-only` value (C06 and P17); release publication rows now under DOCUMENT-VERSIONING R13 and R14, unchanged (C06); agent completion-commit rules still in GIT-WORKFLOW R76..R81 and lifecycle and QA text in `agentic.md` (single-owner follow-up); GIT-WORKFLOW R15..R21 restating the before-commit rules of validation routing (existing overlap); product standards in QUALITY-STANDARDS R8, R10, R13 and R15 bound for docs05 (PR 2); a comment in `scripts/lib/document_governance/links.py:1476` naming the old section.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0009 | W8 | automated | Registry with the six new paths, before the documents exist | Python 3.12 (.venv) | `python scripts/validation/check-document-corpus-lifecycle.py` | 0 | PASS | No violation; the new paths are registered before any reference | true | - |
| E02 | AC-0009 | W8 | automated | Four native units settled | `work_dispatch.py integrate` with corpus lifecycle and metadata checks | `python scripts/operations/work_dispatch.py integrate PLAN` | 0 | PASS | All four units succeeded; both integration checks exited 0 | true | - |
| E03 | AC-0009 | W8 | automated | PR 1 candidate after review fixes | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 954 selected, 0 violations; corpus lifecycle, link alignment and commands, governance contract (0 failures), renderer `--check` (drift 0) and script manifest also PASS | true | - |
| E04 | AC-0009 | W8 | automated | PR 1 candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_github_workflow_contract tests.lib.gate.test_ci_gate_evidence tests.lib.gate.test_ci_gate_contract tests.lib.test_surface_ownership` | 0 | PASS | 156 tests OK | true | - |
| E05 | AC-0009 | W8 | automated | PR 1 candidate | Local CI runner | `python scripts/validation/run-ci-gate.py --profile changed` | - | NOT_RUN | Refused before running: local Python 3.12.3 differs from hosted 3.14.8; hosted CI runs this profile. Retried on 2026-12-02 with Python 3.14.8 on the PR 1 candidate: refused again by design (`ci-gate-local-toolchain`: no memfd sealing in this build). On the owner's decision in chat on 2026-12-02 it is not required: the local runner refuses by design and hosted CI, which passed this profile on that PR, is the authority | false | - |
| E06 | AC-0009 | W8 | review | PR 1 staged diff | Read-only code-reviewer in a separate context | `review of moved rules, meaning, Git-history wording, repoints and duplicates` | 0 | FAIL | One high and four medium findings, all fixed in this change as recorded under Work Performed; low findings fixed or recorded under Blockers and Decisions | true | - |
| E07 | AC-0009 | W8 | automated | PR #1397 head `040b3637d` | Hosted CI candidate-core | `python -m unittest tests.validation.test_script_manifest` | 1 | FAIL | `test_workspace_runtime_owner_rejects_a_third_profile_with_the_same_type`: its alias fixture copied the workspace-maintenance profile with the new `additional_paths`, so the registry reported a path overlap | true | - |
| E08 | AC-0009 | W8 | automated | Candidate with the fixture copying the profile without `additional_paths` | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_script_manifest` | 0 | PASS | 60 tests OK | true | E07 |
| E09 | AC-0009 | W8 | automated | Activation change: the six owners `draft` to `active` at 1.0.0 and the three maintenance guides as manifest authority of their nine scripts | Python 3.12 (.venv) | `python scripts/validation/check-script-manifest.py` | 0 | PASS | Manifest valid with the new authorities; metadata check-changed 0 violations | true | - |
| E10 | AC-0009 | W8 | automated | Five native units PA to PE settled | `work_dispatch.py integrate` with the metadata check | `python scripts/operations/work_dispatch.py integrate PLAN` | 0 | PASS | All units succeeded; integration checks exited 0 | true | - |
| E11 | AC-0009 | W8 | review | docs02 sources for docs05 domains 08 to 15 against their targets and the implementation | Read-only code-reviewer in a separate context | `audit of current facts missing from docs05 owners` | 0 | FAIL | Twelve missing current facts and four contradictions; all added or corrected by unit PE as recorded under Work Performed | true | - |
| E12 | AC-0009 | W8 | automated | PR 2 candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | 520 selected, 0 violations; link alignment and commands, corpus lifecycle and governance contract also PASS | true | - |
| E13 | AC-0009 | W8 | automated | PR #1399 head `2d9c99d5b` | Hosted CI candidate-core | `bash scripts/hardening/check-all-hardening.sh` | 1 | FAIL | `tier 03 requirement trace link missing`: the check required REQ-0003 to link AD-0003 in docs02 | true | - |
| E14 | AC-0009 | W8 | automated | Candidate with the check requiring the OpenBao policy link that REQ-0003 now carries | bash, shellcheck | `bash scripts/hardening/check-all-hardening.sh` | 0 | PASS | ALL checks passed; shellcheck warning level clean | true | E13 |
| E15 | AC-0009 | W8 | review | Current files on `main` 1ae4ba548, 2026-12-02 | Read-only code-reviewer in a separate context | `review of moved rules, meaning, Git-history wording, repoints and duplicates` | 0 | PASS | The one high and four medium findings of E06 are fixed with file:line evidence; about 120 anchored links into the six owners resolve; no duplicated rule or Git-history input found; one low label fixed in this Task (R13 and R14) | true | E06 |
| E16 | AC-0009 | W8 | review | docs02 sources for docs05 domains 08 to 15 against the current targets and implementation, 2026-12-02 | Read-only code-reviewer in a separate context | `audit of current facts missing from docs05 owners` | 0 | PASS | The twelve additions and four corrections of E11 are present and match the implementation; no other material gap or contradiction found in a sampled audit; outside scope, `infra/06-observability/tempo/README.md` still says Tempo declares no retention keys | true | E11 |

##### Resolution Links

E08 resolves E07. E14 resolves E13. On 2026-12-02 E15 resolves E06 and E16 resolves E11 with the same review on the current files.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0009 | accept | accepted | E01,E02,E03,E04,E08,E09,E10,E12,E15,E16 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-02. PR 1 and PR 2 merged with their checks, then owner acceptance.

#### Handoff

##### Promotion Receipt

Pending.

##### Next Owner

@buenhyden. The next input for this workspace is C06-CONTRACTS; it is not executed automatically.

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
