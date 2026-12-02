---
title: "Quality Selection Task"
version: "0.5.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-02"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0010"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# Quality Selection Task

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

Own AC-0011 and W10 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/docker/C07-QUALITY.md` of package 3.2.0 (findings D-01, D-02 and D-05, design D07) through merge. PR A runs on branch `fix/c07-check-equivalence` from `main` `554d87017` under brief c07-equiv. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Verified, no change: D32-HOOK-02 and D32-HOOK-04 (TSK-0004: hook owner paths, the full-SHA pin, NOT_RUN for a missing post-edit linter once per session) and D32-SKILL-01 (TSK-0006: the infra-validate scopes).
- PR A (D-01, D-02): a Resolves row needed the identical Check text, except that a review by the same tool at an equal or newer version resolved any earlier review. Now a later PASS resolves an earlier non-PASS on the same Work Unit with the same Check or a declared equivalent one: same method, the same tool at an equal or newer version, the same or an extended command, and the earlier row named in the later row's Input or Location or in the Task's Resolution Links. The newer-review shortcut is gone. Across the corpus one existing pair relied on it, SPEC-0212 TSK-0105 E68 resolving E16; E68 names E16 in its Input and stays valid. SPEC-0212 TSK-0106 E17 now also resolves E10 (Codex CLI 0.171.0 NOT_RUN) with the same probe and guarantee under 0.172.0; E10's text is unchanged. SDLC and the vocabulary state the rule.

- PR B (D-05, branch `perf/c07-wiki-closure`): one change to `infra/09-platform-ops/project-registration/wiki-consumer/wiki-consumer.json` selected the document-contract, document-graph, document-lifecycle, operations and repository-integrity suites (15 invocations, including the Compose, conftest, supply-chain and whole repository-integrity bundles) because the broad `infra/` rule matched it, while its real consumers ran inside the Compose bundle. The real consumers are `check-wiki-consumer.py`, `check-wiki-access.py`, `check-wiki-dispatch.py` and their tests `test_wiki_consumer_contract`, `test_wiki_access`, `test_wiki_dispatch`, `test_wiki_operations` and `test_wiki_shared_resources`; no Compose, supply-chain or document check reads the file. Those five modules (six native classes stay optional runtime skips) moved into a new leaf `leaf.wiki-contract-regressions`, which is a child of `local.template-security-baseline` next to the Compose bundle, so every infrastructure change that ran them still does. A new root rule maps the wiki-consumer paths to it. Suite rules now take `exclude_prefixes` like root rules, and the broad `infra/` suite and root rules exclude the wiki-consumer directory, which has its own explicit rules. The same change now selects 2 invocations (`leaf.local-diff-hygiene`, `leaf.wiki-contract-regressions`). VALIDATION-ROUTING R143 and R144 state the routing rule.

- PR C (owner decision in this chat on 2026-12-02 to implement it in C07; branch `feat/c07-pending-gate-status`): the C06 direction check printed PENDING_DISPOSITION but the CI gate recorded exit 0 as PASS. `ci_gate_evidence.py` now has the terminal status PENDING_DISPOSITION, which requires exit 3, and the required verdict accepts only PASS and PENDING_DISPOSITION, so any FAIL, ERROR or NOT_RUN still fails. `ci_gate_runner.py` maps exit 3 from `leaf.docs-traceability` (the only gate in `PENDING_GATE_IDS`) to that status and continues. `check-document-links.py --pending-exit-code 3` returns 3 only when listed pending references remain and nothing fails; the gate's node and public validator argv carry the flag, and the contract admits exactly that argument form. Local runs without the flag keep exit 0. VALIDATION-ROUTING R145 and DOCUMENT-RELATIONS R45 state it. `scripts/lib/gate/ci_gate_contract.py` was edited before the brief named it; revision 2 of brief c07-pending added it.
- Correction found while checking hosted CI (E13): `leaf.docs-traceability` is in `local_only_gate_ids` and its validator context is `local`, so hosted CI runs no link or reference-direction check. The C06 statement in DOCUMENT-RELATIONS that the hosted `--changed` route runs the direction mode (SPEC-0276 TSK-0009) was wrong and is corrected here; PENDING_DISPOSITION is recorded by local gate runs. Wiring the link checks into hosted CI is a separate change, not made here.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0010 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0010 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0010 | in-progress | completed | #criterion-decisions |

- C07 carry-over (2026-12-02, branch `ci/hosted-reference-direction`): the reference-direction check now runs in hosted CI as `leaf.docs-reference-direction` in `candidate-documents`; the other link modes stay local-only as decided on 2026-10-07, and the documents job budget rose from 100 to 105 minutes.

##### Blockers and Decisions

- Generation 8 rows keep the tool in Tool and Config, outside the Check, so a tool upgrade there already resolves with the same Method and Command; the equivalence path applies to the `method=...; tool=...; command=...` form.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0011 | W10 | automated | Equivalence tests before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_generation7` | 1 | FAIL | Witnessed RED: an undeclared newer review of unrelated content resolved, and an equivalent declared probe was refused | true | - |
| E02 | AC-0011 | W10 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_generation7` | 0 | PASS | 16 tests OK: declared equivalents resolve; undeclared, older, other-tool, other-method, narrower and different commands refuse | true | E01 |
| E03 | AC-0011 | W10 | automated | Corpus with TSK-0105 E68 and TSK-0106 E17 resolving E10 | Python 3.12 (.venv) | `python scripts/validation/check-document-corpus-lifecycle.py` | 0 | PASS | 0 violations | true | - |
| E04 | AC-0011 | W10 | automated | Candidate before the message fix | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_spec_packages tests.lib.document_governance.test_generation6 tests.lib.document_governance.test_generation7` | 1 | FAIL | 2 of 211 failed: two existing refusal tests matched the words "same Check", which the new message had dropped; the refusals themselves held | true | - |
| E05 | AC-0011 | W10 | automated | Candidate whose message keeps "the same Check or a declared equivalent one" | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.document_governance.test_spec_packages tests.lib.document_governance.test_generation6 tests.lib.document_governance.test_generation7` | 0 | PASS | 211 tests OK | true | E04 |
| E06 | AC-0011 | W10 | automated | Selection test before the contract change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_ci_gate_contract -k wiki_contract` | 1 | FAIL | Witnessed RED: the wiki contract path selected five suites | true | - |
| E07 | AC-0011 | W10 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_ci_gate_contract -k wiki_contract` | 0 | PASS | Only repository-integrity is selected, the wiki leaf is a root and the Compose and repository-integrity bundles are not; an ordinary infra path still selects operations, whose aggregate holds the wiki leaf | true | E06 |
| E08 | AC-0011 | W10 | observation | `ci_gate_runner --profile changed --explain` with the changed paths fixed to the one wiki-consumer.json path, before and after | Python 3.12 (.venv) | `python ci_gate_runner.main(["--profile","changed","--explain"])` | 0 | PASS | 15 selected invocations before, 2 after; the wiki leaf runs 62 tests in 13.9 s locally with 6 native classes skipped; the earlier 484 s hosted figure was not re-measured | true | - |
| E09 | AC-0011 | W10 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_ci_gate_contract tests.lib.gate.test_github_workflow_contract tests.lib.test_surface_ownership` | 0 | PASS | 129 tests OK after the structure-pinning tests were updated for the moved modules; runner, routing and wiki suites 287 OK (6 skipped) | true | - |
| E10 | AC-0011 | W10 | automated | Pending evidence tests before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_ci_gate_evidence -k pending` | 1 | FAIL | Witnessed RED: the evidence store refused any status beyond PASS, FAIL and ERROR | true | - |
| E11 | AC-0011 | W10 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_ci_gate_evidence -k pending` | 0 | PASS | PENDING_DISPOSITION needs exit 3, the required verdict accepts PASS with PENDING_DISPOSITION, and a FAIL beside a pending row still fails | true | E10 |
| E12 | AC-0011 | W10 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_ci_gate_evidence tests.lib.gate.test_ci_gate_contract tests.lib.gate.test_github_workflow_contract tests.validation.test_ci_gate_model tests.validation.test_ci_gate_plan tests.validation.test_ci_gate_execution_context` | 0 | PASS | 270 tests OK; the direction suite with the CLI exit test 15 OK (exit 0 plain, 3 with the flag while references are listed) | true | - |
| E13 | AC-0011 | W10 | observation | PR #1404 head `f6cd20a9f` hosted candidate-core log and the workflow contract | `gh api` job log; contract `local_only_gate_ids` | `gh api repos/.../actions/jobs/143095658863/logs` | 0 | PASS | The hosted plan names no `leaf.docs-traceability`; the contract lists it as local-only with context `local` | true | - |
| E14 | AC-0011 | W10 | observation | A local changed-profile run that executes `leaf.docs-traceability` end to end | Local CI runner | `python scripts/validation/run-ci-gate.py --profile changed` | - | NOT_RUN | The local runner refuses before running while local Python 3.12.3 differs from the hosted 3.14.8 (as in TSK-0008 E05); the runner mapping is covered only by unit tests | false | - |
| E15 | AC-0011 | W10 | automated | Hosted direction routing test before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_ci_gate_contract -k reference_direction_runs` | 1 | FAIL | Witnessed RED: no hosted direction leaf existed, so the gate fell to the default job | true | - |
| E16 | AC-0011 | W10 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_ci_gate_contract tests.lib.gate.test_github_workflow_contract tests.lib.test_surface_ownership tests.validation.test_ci_gate_model tests.validation.test_ci_gate_plan tests.validation.test_ci_gate_execution_context tests.lib.document_governance.test_reference_direction` | 0 | PASS | 265 tests OK: `leaf.docs-reference-direction` runs in `candidate-documents` for pull_request and push with the exact admitted argv, the job budget covers it, and the pending baseline compares against `TEMPLATE_GATE_BASE` (RED without the fallback) | true | - |
| E17 | AC-0011 | W10 | automated | Candidate | Python 3.12 (.venv), `TEMPLATE_GATE_BASE=origin/main` | `python scripts/validation/check-document-links.py --mode direction --changed` | 0 | PASS | No direction failure. The 86 listed references remain PENDING_DISPOSITION until P17 and are not resolved; the hosted argv adds `--pending-exit-code 3` and exits 3 on them | true | - |
| E18 | AC-0011 | W10 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_ci_gate_contract -k reference_direction_runs` | 0 | PASS | The direction leaf is hosted in `candidate-documents` with the exact admitted argv | true | E15 |
| E19 | AC-0011 | W10 | observation | PR #1406 head `9768275cd` hosted candidate-documents log (run 46786825159, job 143138949575) | `gh api` job log | `gh api repos/buenhyden/hy-home.docker/actions/jobs/143138949575/logs` | 0 | PASS | The hosted plan runs `leaf.docs-reference-direction` (300 s budget) and it reports `RESULT: PENDING_DISPOSITION for mode direction; no failure` with 86 listed references; `candidate-quality` passed | true | - |

##### Resolution Links

E02 resolves E01. E05 resolves E04. E07 resolves E06. E11 resolves E10.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0011 | accept | accepted | E02,E03,E05,E07,E08,E09,E11,E12,E16,E17,E18,E19 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-02. PR A and PR B merged with their checks, then owner acceptance.

#### Handoff

##### Promotion Receipt

Pending.

##### Next Owner

@buenhyden. The next input for this workspace is C08-RUNNERS-BOTS; it is not executed automatically.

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
