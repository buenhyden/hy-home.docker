---
title: "Readiness Rig Render Repair Task"
version: "0.1.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-30"
layer: "specs"
artifact_id: "SPEC-0275-TSK-0002"
parent_ids:
- "SPEC-0275-PLAN-0001"
created: "2026-11-30"
---

# Readiness Rig Render Repair Task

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

Own AC-0004 and W4 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-11-30 the user asked for options for the readiness rig and chose, in this chat, to repair it and prove it with a real isolated run. Work ran on branch `fix/readiness-rig-render` from `main` `6e8808a44`, and the runs used a linked worktree at `.claude/worktrees/readiness-run`, as the rig requires. Only an isolated project on loopback ports was started; HOME was not touched. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Cause | Repair |
| --- | --- |
| The rig rendered the whole root `core` profile, which grew from five to eleven services, while it asserts an exact three-service set | `render_core_model` renders only `CRR_EXPECTED_SERVICES` |
| The override replaced the root `networks`, `volumes` and `secrets`, so other root services referred to undefined entries and Compose rejected the project | The three maps merge; each rig service still overrides its own networks, volumes and secrets, and the three-service render keeps only `crr_net`, one rig volume and three rig secrets |
| Root Compose interpolates inputs the rig never supplied: `DEFAULT_CERT_DIR` (required since 2026-10-13), `DEFAULT_MANAGEMENT_DIR` and the data and security roots | The environment example supplies rig-owned placeholder paths, unused by the rig's mounts |
| `CERT_GROUP_GID` and `SECRETS_GID` both default to 1000, which duplicates a `group_add` entry | The environment example uses the `.env.example` values 1001 and 1000 |
| Root Compose reserves 864 MiB for Keycloak, above the rig's 768 MiB cap, so the start failed | The rig resets `deploy` on its three services and keeps its own `cpus` and `mem_limit` |

The two pinned images not already local (Keycloak and OAuth2 Proxy) were pulled by digest; the rig verifies their identities and never pulls.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0275-TSK-0002 | draft | ready | #inputs-and-authority |
| SPEC-0275-TSK-0002 | ready | in-progress | #work-performed |
| SPEC-0275-TSK-0002 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The unprefixed `x-` interpolation warnings for unrelated roots (`DEFAULT_OBSERVABILITY_DIR` and others) are warnings only and do not affect the three-service model.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0004 | W4 | automated | Branch | Python 3 (.venv), shellcheck | `python -m unittest tests.lib.ops.test_compose_core_readiness tests.validation.test_compose_core_readiness tests.validation.test_sample_service_delivery_rehearsal`; shellcheck on the library | 0 | PASS | 93 tests OK | true | - |
| E02 | AC-0004 | W4 | observation | Linked worktree at `f9fff2cc8` | bash, docker compose 5.6.1 | `bash scripts/operations/check-compose-core-readiness.sh --preflight` | 0 | PASS | Three services, loopback ports 18000, 18443, 18082 and 18083, image identities verified | true | - |
| E03 | AC-0004 | W4 | observation | Linked worktree at `f9fff2cc8` | bash, docker compose 5.6.1 | `bash scripts/operations/check-compose-core-readiness.sh --scenario startup-readiness` | 20 | FAIL | Keycloak start refused: memory reservation above the limit; cleanup passed | true | - |
| E04 | AC-0004 | W4 | observation | Linked worktree at `43ea6093f` | bash, docker compose 5.6.1 | `bash scripts/operations/check-compose-core-readiness.sh --scenario startup-readiness` | 0 | PASS | `ready` in 189 s; three services healthy, three endpoints passed, cleanup and redaction passed | true | E03 |
| E05 | AC-0004 | W4 | observation | Linked worktree at `43ea6093f` | bash, docker compose 5.6.1 | `bash scripts/operations/check-compose-core-readiness.sh --scenario negative-timeout` | 30 | PASS | `timed_out` as designed; cleanup passed; no rig container, network or volume left | true | - |

##### Resolution Links

E04 resolves E03 with the same command after the reservation fix.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted the criterion below in chat on 2026-11-30.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0004 | accept | accepted | E01,E02,E04,E05 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None for AC-0004.

#### Handoff

##### Promotion Receipt

The rig's override, environment example and library hold the repair; RUN-0009's `--preflight` step works again.

##### Next Owner

None; AC-0004 is accepted and this Task is completed.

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
