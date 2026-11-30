---
title: "Vault Retirement from the Readiness Rig Task"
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
artifact_id: "SPEC-0275-TSK-0001"
parent_ids:
- "SPEC-0275-PLAN-0001"
created: "2026-11-30"
---

# Vault Retirement from the Readiness Rig Task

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

Own AC-0001 to AC-0003 and W1 to W3 in the [Spec](../spec.md) and [Plan](../plan.md).

##### Inputs and Authority

On 2026-11-30, reviewing every prompt of the v10 task package, the user asked to finish the two open Renovate pull requests and added: Vault was replaced by OpenBao, so everything Vault-related is to be investigated, checked, removed and retired. Asked in this chat, the owner chose to retire the Vault parts only and to keep the rig's render defect open. This reverses the earlier decision that kept the rig on Vault (SPEC-0182). Work ran on branch `feat/retire-vault-readiness` from `main` `c6ea2bc1c`; brief `vault-retire` bound the changed files. No runtime, secret or host data was changed. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Result |
| --- | --- |
| Runtime survey | No Vault container, image or volume on HOME; the data tree under the storage root is absent, disposed of on 2026-09-25 (POL-0021) |
| Inventory | HashiCorp Vault remained only in the compose-core-readiness rig (override, environment example, library, runner, tests) and the sample delivery rehearsal that consumes its handoff. Other hits are OpenBao's Vault-compatible interface (`VAULT_ADDR`, the agent's `vault` stanza), history in terminal Tasks, ADR-0050 and the Stage 90 research pack, or blog-data's Obsidian vault, and stay |
| W1 rig | `vault`, `vault-agent`, their volumes, four synthetic secrets, two HCL configurations, port 18200, two image identities, the unseal and root-token helpers, Vault start and initialisation, the agent output preparation, the `vault-restart-recovery` scenario and the recovery exit class 40 are removed. `start_readiness_services` starts `keycloak`, `oauth2-proxy` and `traefik`; the verdict keeps schema version 2 with `recovery_status` `not_applicable` |
| W1 delivery rehearsal | The expected readiness handoff is now `startup-readiness` with `recovery_status` `not_applicable` over three services and three endpoints; the fixture follows. The delivery keeps its own recovery boundary in `recovery-verdict.json` |
| W1 tests | Eight Vault-only tests are removed; tests that used Vault as a sample service now use Keycloak or Traefik; the identity-row count follows the expected configuration digests instead of a literal |
| W2 digest | Traefik `sha256:63f61f60…` becomes `sha256:00c97349…` in the override, the identity list and the test support. Both indexes carry the same amd64 manifest `sha256:2e288bd4…` with configuration `sha256:01cfccde…` and version v3.8.0; only the riscv64 entry differs, so no ledger row changes |
| W3 documents | AD-0003 (3.0.1) and the security README (2.0.1) no longer describe a preserved Vault data path; the sample service comment names OpenBao |

###### Rig Render Defect

The rig cannot run its scenarios on the current root Compose, independent of Vault: its environment example lacks `DEFAULT_CERT_DIR`, which Traefik requires since `b8d3ea818` (2026-10-13); with that input supplied, validation still fails on a duplicated `group_add` in the Traefik service; and the root `core` profile now selects eleven services (OpenBao, mng-pg, mng-valkey and their companions) while the rig asserts an exact three-service set. Repairing or retiring the rig is a separate owner decision.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0275 | draft | approved | #criterion-decisions |
| SPEC-0275-PLAN-0001 | draft | approved | #criterion-decisions |
| SPEC-0275-TSK-0001 | draft | ready | #inputs-and-authority |
| SPEC-0275-TSK-0001 | ready | in-progress | #work-performed |
| SPEC-0275-TSK-0001 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- Open: the rig render defect above.
- Renovate PR #1342 is closed as superseded by this change; its digest refresh is carried here.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001 | W1 | automated | `main` `c6ea2bc1c` | Python 3 (.venv) | `python -m unittest tests.lib.ops.test_compose_core_readiness tests.validation.test_compose_core_readiness tests.validation.test_sample_service_delivery_rehearsal` before the change | 0 | PASS | 101 tests OK; baseline | false | - |
| E02 | AC-0001 | W1 | automated | Branch | Python 3 (.venv) | Same command after the change | 0 | PASS | 93 tests OK | true | - |
| E03 | AC-0001 | W1 | automated | Branch | Python 3 (.venv), shellcheck | `python -m unittest tests.lib.gate.test_ci_gate_adapters tests.validation.test_ci_gate_model tests.validation.test_ci_gate_plan tests.validation.test_service_wiring_contracts tests.validation.test_validator_entrypoints tests.validation.test_script_manifest`; `check-script-manifest.py`; shellcheck on the three scripts | 0 | PASS | 228 tests OK; manifest valid; no shellcheck finding | true | - |
| E04 | AC-0001 | W1 | automated | Branch | git | `git grep` for `hashicorp/vault`, `vault-agent`, `VAULT_` variables, `crr-vault`, `vault-restart` and `vault_` secret names outside the archive, terminal Tasks and this package | 0 | PASS | 15 files, all OpenBao's Vault-compatible interface or history, none a HashiCorp Vault component | true | - |
| E05 | AC-0002 | W2 | observation | Docker Hub, 2026-11-30 | docker buildx imagetools | `imagetools inspect` of both Traefik indexes and the amd64 manifest | 0 | PASS | Same amd64 manifest and configuration; only riscv64 differs | true | - |
| E06 | AC-0003 | W3 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, approved SPEC-0275 and its Plan and accepted the criteria below in chat on 2026-11-30.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | accept | accepted | E01,E02,E03,E04 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0002 | accept | accepted | E05 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0003 | accept | accepted | E06 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None for AC-0001 to AC-0003. The rig render defect stays open outside these criteria for the owner's repair-or-retire decision.

#### Handoff

##### Promotion Receipt

The rig contract lives in its library, runner and tests; AD-0003 and the security README state that no Vault component remains.

##### Next Owner

@buenhyden for the rig render decision (repair or retire). The criteria are accepted and this Task is completed.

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
