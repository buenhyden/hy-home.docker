---
title: "Skill Scope and Content Task"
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
artifact_id: "SPEC-0276-TSK-0006"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-01"
---

# Skill Scope and Content Task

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

Own AC-0007 and W6 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-01 the user asked, in this chat, to run `prompts/docker/C03A-SKILLS.md` of package 3.2.0 (findings D32-SKILL-01 and D32-SKILL-02) through merge. Work ran on branch `fix/c03a-skill-scope` from `main` `d4cc1f5dc`; brief c03a-skills revision 1 bound the changed files. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- infra-validate (D32-SKILL-01): the skill described scoped checks but told the agent to run `static-checks.sh` with no arguments, which linted every tracked infra shell and YAML file and rendered the whole root Compose graph. The helper now needs a scope: `--paths PATH...` or `--base REF` (changed files against the ref plus untracked files) lint only the changed tracked infra files and render the root graph only when a changed path is one of its inputs, which the new `scope` line names; a documentation-only change renders nothing. `--full` is the explicit whole-tree audit. No scope is refused rather than widened. The safe snapshot, secret exclusion, synthetic environment, child timeouts and no-service-start are unchanged; the existing full-audit regressions run with `--full`.
- Skill texts (D32-SKILL-02), each with a version bump: adr-writing links up to its Requirement Package and records a replaced ADR in metadata instead of linking down to a temporary Spec or a superseded ADR; incident-response copies earlier evidence into the incident record instead of sending readers to version history; knowledge-map-agent drops the dated generator retirement and the Spec number; provider-model-evaluation drops the historical ADR reference; execution-plan-agent names the native child envelope from `work_dispatch.py claim` instead of the retired worker envelope; change-review-execution asks for the tools the parent offered the reviewing native child and any observed write refusal.
- Disposition of the 24 canonical skills (canonical 24, Claude adapters 24, OpenAI controls 24; the renderer reports no drift):

| Skill | Disposition | Reason |
| --- | --- | --- |
| adr-writing | update | Downstream Spec and superseded-ADR links |
| change-review-execution | update | Native child review evidence |
| ci-cd-patterns | keep | Already requires full commit SHAs; the hook rule was aligned in TSK-0004 |
| code-review-dimensions | keep | No conflicting text found |
| compose-stack-agent | keep | No conflicting text found |
| container-threat-modeling | keep | No conflicting text found |
| deployment-pipeline-design | keep | No conflicting text found |
| docker-compose-patterns | keep | No conflicting text found |
| e2e-testing | keep | No conflicting text found |
| execution-plan-agent | update | Native child envelope |
| incident-response | update | Version history as the reference |
| infra-cross-validate | keep | No conflicting text found |
| infra-validate | update | Scope contract |
| knowledge-map-agent | update | Dated retirement and Spec authority |
| ops-runbook-agent | keep | No conflicting text found |
| policy-gate-agent | keep | No conflicting text found |
| provider-model-evaluation | update | Historical ADR reference |
| requirements-to-design-agent | keep | No conflicting text found |
| security-audit | keep | No conflicting text found |
| stateful-recovery-contract-review | keep | No conflicting text found |
| style-validation | keep | No conflicting text found |
| task-breakdown-agent | keep | Routes to the agentic protocol, which carries the native contract |
| test-authoring | keep | No conflicting text found |
| workspace-audit-revalidation | keep | No conflicting text found |

No skill was merged or removed: none of them duplicates another's owner, inputs and failure handling.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0006 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0006 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0006 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The "keep" rows rest on the package's inventory review and a search for the superseded terms, not on a fresh read of every skill body.
- No native invocation of the changed skills was run; discovery and explicit invocation are covered by the static renderer and contract checks only.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0007 | W6 | automated | Scope regression and `--full` default before the helper change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_agent_governance_ci_routing -k static_checks` | 1 | FAIL | Witnessed RED: the full-audit cases and the new scope case failed because the helper accepted no scope | true | - |
| E02 | AC-0007 | W6 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_agent_governance_ci_routing -k static_checks` | 0 | PASS | 24 tests OK | true | E01 |
| E03 | AC-0007 | W6 | automated | Final candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_agent_governance_ci_routing tests.lib.test_surface_ownership` | 1 | FAIL | `test_static_checks_stop_descendants_after_parent_exit` (docker case) failed once at host load 8.3; it passed alone three times | true | - |
| E04 | AC-0007 | W6 | automated | Final candidate, rerun | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_agent_governance_ci_routing tests.lib.test_surface_ownership` | 0 | PASS | 106 tests OK | true | E03 |
| E05 | AC-0007 | W6 | automated | Final candidate | Python 3.12 (.venv); shellcheck; ruff | `provider_surface_renderer.py --check`; `check-agent-governance-contract.py --mode repository --section all`; `check-document-metadata.py --mode check-changed`; `check-document-links.py --mode alignment`; `shellcheck --severity=warning static-checks.sh` | 0 | PASS | Renderer drift 0; contract failures 0; metadata and links clean; shellcheck clean | true | - |

##### Resolution Links

E02 resolves E01 and E04 resolves E03. E03 is a timing failure under load, not a change in the tested behaviour; it stays recorded.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0007 | accept | accepted | E02,E04,E05 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-02. Owner acceptance.

#### Handoff

##### Promotion Receipt

`.agents/skills/infra-validate/scripts/static-checks.sh` owns the scope; the seven changed skills own their procedures.

##### Next Owner

@buenhyden for acceptance. The next input for this workspace is C04-MEMORY-SESSIONS; it is not executed automatically.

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
