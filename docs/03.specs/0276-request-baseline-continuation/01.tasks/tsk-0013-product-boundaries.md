---
title: "Product Boundaries Task"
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
artifact_id: "SPEC-0276-TSK-0013"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-02"
---

# Product Boundaries Task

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

Own AC-0014 and W13 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-12-02 the user asked, in this chat, to run `prompts/docker/C10-PRODUCT.md` of package 3.2.0 (designs D10 and D10-BLOG-WIKI) through merge, and approved running throwaway n8n and runner containers for the isolated dispatch runs. Work runs on branch `feat/c10-product-boundaries` from `main` `9612146dd` under brief c10-product. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

- Kept and not repeated: schema 2, the approved registry check, the public and private check split, the Qdrant fingerprint, index drift, single-host lock and alias receipt, and the accepted isolation runs of SPEC-0274.
- Wiki namespaces: `check-wiki-consumer.py` now refuses a Wiki allocation that names `memory.sqlite3`, `capacity.sqlite3`, `capture.sqlite3` or `.workspace-capture`, or a database or schema owned by another dev-pg project or the n8n metadata database, and checks that the Wiki provision manifest keeps its own database, schema and roles. Planned allocations stay apart from real ones.
- Dispatch and runner (the missing SPEC-0274 TSK-0012 E08 runs): `test_wiki_dispatch.py` gains opt-in isolated tests. A copy of the inactive workflow runs against a loopback API stub; a Code node runs through the pinned runners 2.49.7 image with the Compose hardening on a test-only internal network. n8n accepted a runner of another release at run time (E06); the same-release rule rests on the static pin check. TSK-0012 is completed, so its own E08 row stays as recorded; the runs are recorded here.
- Compose model: the existing selection already resolves the explicit dependency closure with `service_healthy` and `service_completed_successfully` and one-shot jobs; a plan without start for `n8n-worker` adds `n8n` as `dependency:n8n-worker`; no change was needed.
- Operations owners: RUN-0021 section 8.5.1 holds the one-pass removal of the 30 locked R2 memory copies after 2026-12-10 with exact targets and no lock bypass; RUN-0112 lists the private readiness (`NOT_READY`, Blog provider), the registry binding (Wiki owner), the live allocation (Docker after the Wiki app) and that the alias lock is single-host only.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0013 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0013 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0013 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The private readiness stays `NOT_READY` until the Blog provider supplies the complete listing and disposes the unprocessed entries; the public checker passing does not replace it.
- The real Wiki app, the integration criteria, the registry binding and the live allocation stay with their owners; the locked R2 copies are not removed before their lock ends.
- No Wiki job exists, so the timeout, cancel and expiry case of the dispatch (package case AC-P12-T03-03) stays NOT_RUN.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0014 | W13 | automated | New namespace tests before the change | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract` | 1 | FAIL | Witnessed RED: 5 failures and 1 error (no namespace or provision check) | true | - |
| E02 | AC-0014 | W13 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_wiki_consumer_contract` | 0 | PASS | 15 tests OK; the repository contract has 0 violations | true | E01 |
| E03 | AC-0014 | W13 | observation | The untracked private input on this host, 2026-12-02 | `check-wiki-consumer.py --private-readiness` | `python scripts/validation/check-wiki-consumer.py --private-readiness` | 1 | FAIL | `NOT_READY`: unprocessed entries; listing not supplied, digest not recomputed. Owned by the Blog provider; no path or value recorded | false | - |
| E04 | AC-0014 | W13 | automated | Candidate | Python 3.12 (.venv), `HYHOME_INTEGRATION=1`, owner-approved throwaway containers | `python -m unittest tests.validation.test_wiki_dispatch` | 0 | PASS | 20 tests OK, 5 isolated: import inactive; one keyed POST on accept; POST then GET by the same key on failure, no resend; environment, `fs`, `http`, peer and egress refused in the runner; a wrong token gets 403 and runs nothing. No container or network left | true | - |
| E05 | AC-0014 | W13 | automated | Candidate | Python 3.12 (.venv) unittest | `python -m unittest tests.validation.test_service_runtime_compatibility -k n8n_instances_and_runners` | 0 | PASS | n8n instances and runners share one pinned release | true | - |
| E06 | AC-0014 | W13 | observation | runners 2.46.6 with the right token against n8n 2.49.7, throwaway containers | Docker, test-only internal network | Runner of another release | 0 | FAIL | It registered and ran the Code node: n8n does not refuse another runner release at run time; E05 holds the same-release rule | false | - |
| E07 | AC-0014 | W13 | automated | Candidate | Python 3.12 (.venv) unittest; plan without start | `python -m unittest tests.lib.ops.test_compose_start tests.lib.ops.test_compose_core_readiness tests.lib.ops.test_compose_observation tests.lib.ops.test_environment_admission` | 0 | PASS | 114 tests OK; `compose-start.py plan --target n8n-worker` selects `n8n` as `dependency:n8n-worker`; nothing started | true | - |
| E09 | AC-0014 | W13 | observation | PR #1409 head `107a85890`, hosted candidate-core | `gh api` job log | `gh pr checks 1409` with the candidate-core job log | 2 | FAIL | `ci-gate-adapter-tests-skipped`: the two new opt-in classes were not declared as optional runtime classes of `leaf.wiki-contract-regressions` | true | - |
| E10 | AC-0014 | W13 | automated | Candidate with the two classes declared | Python 3.12 (.venv) unittest | `python -m unittest tests.lib.gate.test_github_workflow_contract tests.lib.gate.test_ci_gate_contract tests.lib.test_surface_ownership tests.validation.test_wiki_dispatch tests.validation.test_wiki_consumer_contract` | 0 | PASS | 165 tests OK, 5 opt-in skips; the leaf now declares eight optional classes | true | - |
| E11 | AC-0014 | W13 | observation | PR #1409 head `72ca846de`, hosted candidate-core | `gh api` job log | `gh pr checks 1409` with the candidate-core job log | 0 | PASS | candidate-core and candidate-quality pass with the eight optional classes declared | true | E09 |
| E08 | AC-0014 | W13 | automated | Candidate | Python 3.12 (.venv) | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | No violation; lifecycle, links and governance contract also checked | true | - |

##### Resolution Links

E02 resolves E01 with the same check. E09 is resolved by the hosted candidate on the fixed head (E11).

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0014 | accept | accepted | E02,E04,E05,E07,E08,E10,E11 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The owner, @buenhyden, accepted this criterion in chat on 2026-12-02. Owner acceptance. The Wiki integration (private readiness, registry binding, live allocation, the real app and its integration criteria) and the R2 removal after 2026-12-10 stay open with the owners named in RUN-0112 and RUN-0021, and block P17 until closed.

#### Handoff

##### Promotion Receipt

The namespace rules in `check-wiki-consumer.py`, the isolated dispatch and runner tests, RUN-0021 section 8.5.1 and the RUN-0112 readiness table.

##### Next Owner

@buenhyden. The next input for this workspace is C11-PREPARE-CUTOVER; it is not executed automatically.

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
