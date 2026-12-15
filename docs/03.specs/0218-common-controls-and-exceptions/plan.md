---
title: "Common Controls and Exceptions Plan"
version: "2.2.0"
type: "sdlc/plan"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0218-PLAN-0001"
parent_ids:
- "SPEC-0218"
created: "2026-10-09"
---

# Common Controls and Exceptions Plan

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the plan payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Goal and Boundary

Convert the schema and validator first, then fix leaves one control at a
time, each proven by a real run, then record budgets and the remaining
exceptions. Each unit is one commit.

W1–W8 are assigned to TSK-0001 and W9–W16 to TSK-0002. Public preparation may begin now;
measurements and mutation wait for each service's exact readiness and lease.

W1–W8 establish schema-v2 exceptions and effective-control validation with
targeted leaf, Conftest and operations changes. P07 W9–W16 reuse the root
inventory for consumer assessment, read-only observations, measured budgets
and least privilege, then reviewed leaf changes and bounded recovery/rollout;
no new LAB execution or blanket resource adjustment is included.

2026-12-15: W9 to W16 are superseded and cancelled with
[TSK-0002](01.tasks/tsk-0002-p07-root-resource-optimization.md); the SPEC-0276
D-TUNE, D-STORAGE and D-UPGRADE steps replaced the P07 lane plan.
2026-12-16: W17 assigns criteria 6 to 10 to
[TSK-0003](01.tasks/tsk-0003-p07-closure.md), which records the owner's
not-required decision for them.

Parent Spec:

- [Spec](spec.md)

##### Assumptions

The plan works under the approved SPEC-0218; it assumes no authority beyond it. Public preparation may begin now; measurements and mutation wait for each service's exact readiness and lease.

#### Dependencies

##### Prerequisites

The plan needs the approved Spec, the existing root inventory for P07 consumer assessment, and each service's exact readiness and lease before any measurement or mutation; no new LAB execution is included.

##### Dependency Order

W1 has no dependency. W2, W3 and W6 start after W1; W4 has none. W5 starts after W3, W7 after W5, and W8 after W1 to W7. For P07, W9 has no dependency; W10 starts after W9, W11 after W9 and W10, and W12 and W13 after W11. W14 starts after W12 and W13, W15 after W14, and W16 after W9 to W15. W17 has no dependency.

#### Implementation Strategy

##### Work Breakdown

| Work Unit | Criteria | Work | Dependencies | Task | Verification |
| --- | --- | --- | --- | --- | --- |
| W1 | 1, 2 | Schema v2, effective-control validator, quick-win retirement | None | TSK-0001 | Task evidence |
| W2 | 3 | Healthchecks the images can run | W1 | TSK-0001 | Task evidence |
| W3 | 3 | Secrets group only where a secret is read | W1 | TSK-0001 | Task evidence |
| W4 | 4 | Conftest URL-credential rule and LAB corpus | None | TSK-0001 | Task evidence |
| W5 | 2, 3 | DB templates drop all capabilities; proven leaf sets; data-group exceptions | W3 | TSK-0001 | Task evidence |
| W6 | 3 | GPU template security base and GPU exceptions | W1 | TSK-0001 | Task evidence |
| W7 | 3 | PID limits as initial budgets | W5 | TSK-0001 | Task evidence |
| W8 | 5 | Documents, ledger and changed gate | W1, W2, W3, W4, W5, W6, W7 | TSK-0001 | Task evidence |
| W9 | 6 | Admit P07; classify current root consumers, roles and demand using the existing inventory | None | TSK-0002 | Input-bound classification and blocker record |
| W10 | 7 | Public measurement schema, synthetic fixtures and bounded source assessment with TDD after W9 admission; final classification may remain blocked | W9 | TSK-0002 | RED/GREEN, refusal boundaries and meaningful coverage |
| W11 | 6, 7, 8 | Sanitized read-only baseline observations with exact attribution, read-only tool permission and a recorded window against concurrent rollout | W9, W10 | TSK-0002 | Exact target, numeric facts and observation receipts; no load or mutation |
| W12 | 7 | Measure resource/application overhead and existing GPU workloads after workload/recovery readiness | W11 | TSK-0002 | Before/after latency, throughput, OOM, throttling, PID and recovery facts |
| W13 | 8 | Prove per-service UID/capability/rootfs/secret/socket least privilege after functional/recovery readiness | W11 | TSK-0002 | Functional and negative permission evidence; no blanket mutation |
| W14 | 9 | Single-writer leaf changes and exact common-control/exception proposals after owner lease and independent review | W12, W13 | TSK-0002 | Effective root model and exact reviewed exception evidence |
| W15 | 3, 10 | Changed-service rollout, rollback, backup and empty-target recovery after exact target authorization | W14 | TSK-0002 | Actual bounded service receipts and restored usability/function |
| W16 | 9, 10 | Reconcile owned projections and current-head review/delivery after inventory integration | W9, W10, W11, W12, W13, W14, W15 | TSK-0002 | Selected registered gates, local-staged and independent reviews |
| W17 | 6, 7, 8, 9, 10 | P07 closure: record the owner's not-required decision for the criteria the cancelled TSK-0002 held | None | TSK-0003 | Owner decision review and corpus readiness |

##### Change and Rollback

Rollback is a revert of the merge; recreated services then
return to their previous definitions on the next recreation.

For P07, a source revert does not restore data, privileges or application
state. Each changed service needs its own compatible rollback and verified
backup/empty-target restore plan. Preserve accepted outbox/data and other
writers. Never use whole-stack up/down, volume deletion, prune, recursive
chown, broad credential rotation or a historical recreation list as rollback.

#### Verification Plan

##### Verification Matrix

Unit tests for the validator, the Conftest verify run, real LAB runs through
`lab.py` with synthetic inputs, exact-image runs for root services that are
not running, read-only checks of running HOME containers, and the
changed-profile local gate in a clean worktree.

That paragraph describes the earlier slice; P07 runs no LAB runtime checks.
Reuse the registered ComposeControlsTests and new dedicated source tests after
their files exist. Measure representative root workloads only after recording
the service window, budgets, output sanitization and restoration boundary.
The initial helper admits bounded public numeric/JSON inputs and refuses
private environment, raw logs, credentials and ambient runtime access.

Prefer exact root leaf changes. A proposed common-template change requires
a static comparison proving zero LAB effective-config delta and preservation
of existing LAB exception rows; no LAB runtime execution is authorized.

##### Stage Placement

Future delivery uses one PR for its owning Spec. Before that PR merges, refresh
it to the current target head and obtain its applicable current-head CI and an
independent review.

#### Risks

##### Risks and Mitigations

The template changes reach HOME services only when they are recreated. The
group removal could break a service that reads or writes through group 1000;
data-directory writers keep the group through recorded exceptions.

##### Escalation

Work stops and returns to the owner when a required check fails or an approval is missing, per the stop rules in `docs/03.specs/AGENTS.md`; a missing service readiness, lease or exact target authorization blocks the dependent measurement or mutation.

#### Promotion Map

##### Durable Meaning

Schema-v2 exceptions and effective-control validation (W1 to W8) and the P07 measured budgets and least-privilege results (W9 to W16) are the lasting meaning; TSK-0001 and TSK-0002 record the evidence.

##### Owner and Receipt

Owner @buenhyden. Receipts are in TSK-0001 (W1 to W8) and TSK-0002 (W9 to W16); TSK-0003 (W17) records that no durable update is needed.

- [Task](01.tasks/tsk-0001-common-controls-and-exceptions.md)
- [P07 root resource optimization](01.tasks/tsk-0002-p07-root-resource-optimization.md)
- [P07 closure](01.tasks/tsk-0003-p07-closure.md)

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
