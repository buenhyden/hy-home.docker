---
title: "OpenBao Recovery Gate"
version: 0.1.0
type: sdlc/spec
status: draft
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-17"
layer: specs
artifact_id: "SPEC-0001"
parent_ids:
- "REQ-0003"
- "PROD-AD-0003"
- "PROD-ADR-0010"
- "PROD-ADR-0013"
created: "2026-12-17"
---

# OpenBao Recovery Gate

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the spec payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Overview

##### Goal

This Spec closes the recovery half of the OpenBao trust and recovery
obligation that [REQ-0003](../../01.requirements/0003-security.md) carried
forward on 2026-12-16 (HOME cold boot, independent custody and an accepted
real restore). It also closes the recovery items of the
[RUN-0105 Unverified Conditions](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#unverified-conditions)
list. It makes five conditions of the secret store observable and judgeable
under the existing design. It makes concrete these constraints:

- REQ-0003-FR-0003: unsealing stays a manual, threshold-based operator
  procedure, and shares and recovery credentials stay in their approved
  custody ([PROD-ADR-0010](../../02.architecture/02.decisions/0010-openbao-unseal-method.md)).
- REQ-0003-FR-0004: every request is audited without plaintext secret values,
  and the audit file's rotation and capacity are observed on the deployed
  server.
- REQ-0003-NFR-0005: a real restore is measured in elapsed seconds against a
  recovery-time target the operator sets before the authorized run.
- [PROD-ADR-0013](../../02.architecture/02.decisions/0013-openbao-as-secrets-manager.md)
  and [PROD-AD-0003](../../02.architecture/01.descriptions/0003-security-architecture.md):
  OpenBao is the secrets manager and recovery does not depend on the service
  being recovered.

The value is a recovery claim backed by observations on the real host instead
of isolated synthetic trials, which RUN-0105 states are not evidence of HOME
custody, cold boot or recovery.

##### Consumers

- @buenhyden, who judges each criterion and accepts the requirement.
- The operator who runs the owner-approved windows described in the Plan.
- [RUN-0105](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md)
  and
  [RUN-0103](../../05.operations/03.runbooks/04.security-and-secrets/0103-openbao-renderer-delivery.md),
  which own the live procedures this Spec only selects and orders.
- The future consumer owners of P06 (RUN-0106), who wait on this Spec and
  SPEC-0002.

#### Scope

##### In Scope

1. HOME cold boot (RUN-0105 W8) after a valid custody record.
2. An accepted real snapshot restore, with its elapsed time.
3. An R2 restore using only site A values: an R2 snapshot listing plus a
   one-file restore, from the half-yearly check.
4. A natural audit rotation (new inode growing, rotated inode not growing) and
   the HOME capacity trend.
5. The first backup unit after the cold boot snapshotting OpenBao.

The live work runs under the existing design and runbook steps. The one source
change is the restore client update that W2 of the Plan prepares: its pinned
image pair and attempt identifier date from 2026-11-24, when HOME ran 2.7.1,
and HOME now runs 2.7.3.

##### Out of Scope

- The second half of the obligation: one native TLS endpoint and CA trust
  contract for the store, its agent, metrics, operational clients and the
  gateway backend, with bootstrap trust and the server key provisioned
  independently of the store. It becomes SPEC-0002, which starts with
  PROD-ADR-0024. SPEC-0002's final verification battery repeats the restore,
  unseal and audit checks under that contract with fresh inputs.
- The tampered-HMAC audit verification. By owner decision of 2026-12-17 it
  runs once, in the SPEC-0002 battery, and not here.
- Consumer expansion onto the store (P06). It stays blocked until SPEC-0001
  and SPEC-0002 both pass. A pass of this Spec alone lifts nothing.
- A server upgrade, rekey, new credential class, new key custody layout or
  any change to the unseal method. RUN-0105 W1b rekey and the upgrade steps
  RUN-0105 W4 and W5 are excluded.
- The remaining owner decisions RUN-0105 lists (ESO 403 cause, OIDC identity
  policy, renderer token scope, cleanup and retention inputs).
- Authority. This Spec grants no approval. Every live step needs the owner's
  approval per window, and an agent never unseals, holds a share, or prints a
  secret value.

#### Behavior Contract

##### Inputs and Outputs

Preconditions for any live step:

- A valid owner-attested custody record exists with every row of the RUN-0105
  custody table answered, and no custody change event or lapsed half-yearly
  deadline since
  ([custody procedure](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#1인-관리자-custody-절차),
  [precondition](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#custody-precondition)).
  Without it no window opens.
- The owner approves the specific window in advance, is present for any
  unseal share entry, and names the stop times.
- Writers are fenced as RUN-0105 requires when a snapshot or restore needs a
  quiet store, and the backup timer state is recorded before and restored
  after.

Outputs are observations only. Each lands as a value-free Evidence row in the
current Task with a result from the Registry result domain. A value (share,
token, key, credential, restored content) never enters a record, a command
argument, a terminal log or the repository. Evidence that comes from an owner
statement is labelled `owner-attested`; the repository cannot authenticate it.

Invariants: the server's Raft identity and cluster ID do not change; no
audit device is disabled or truncated to make a step pass; Git revert is not
treated as data recovery; in-place downgrade of a newer data directory is
never a rollback; every root token created in a window is revoked in that
window.

##### Failure Behavior

- A failed or indeterminate step stops the window. Cleanup, abort records and
  forward repair follow RUN-0105
  [Abort and Cleanup Rules](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#abort-and-cleanup-rules)
  and
  [Indeterminate Exit Recovery](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#indeterminate-exit-recovery).
  The step is not retried automatically and exit 2 (`INDETERMINATE`) keeps
  its custody for review.
- A missing, expired or unverifiable custody record makes the result
  `NOT_RUN` (empty field) or `FAIL` (any "no"), and no window opens.
- A condition that cannot be observed stays open with its honest result
  (`NOT_RUN` or `ERROR`). A synthetic or isolated rehearsal never closes a
  criterion that asks for a real HOME observation.
- Stop and hand to @buenhyden when a credential, a destructive storage change,
  a remote change or a missing backup blocks safe progress.
- Raft data corruption that a new owned image cannot repair holds HOME and
  returns to the owner; restoring into an older-version image is a separate
  approval.

#### Acceptance Criteria

##### Criteria

- **AC-0001**: A real HOME cold boot runs in its own owner-approved window
  after a valid custody record. The backup timer is disabled before the
  restart and re-enabled only after the post check, and no backup unit runs
  while the server is sealed. The owner enters two distinct shares manually,
  and the window ends with `Sealed false`, the same Raft mount identity and
  cluster ID as before the restart, the Agent restarted with a freshly
  delivered SecretID (RUN-0103 delivery step 3) and re-authenticated, and the
  RUN-0105 W7 post check passing. A simulated cold start does not satisfy
  this.
- **AC-0002**: A real snapshot of the HOME server, taken with writers fenced
  and the running image ID recorded at preflight, is stored off-host with its
  receipt (RUN-0105 W3b). The restore client, at the approved commit that
  pins the running image and the new attempt target, restores it into a new
  empty isolated target (attempt `-08`) with the RUN-0105 W3a checks: canary read from the
  original cluster, restricted-permission denial, renderer re-authentication
  and manual unseal by two shares. The step ends `RESTORE_ACCEPTED`. The
  elapsed seconds from the start of `w3a` to `RESTORE_ACCEPTED`, timed by the
  owner with `date -u` before and after, are recorded against a recovery-time
  target that the owner sets before the window; the seconds from the start of
  the snapshot to `RESTORE_ACCEPTED` are reported alongside. The window's root token is swept and revoked
  (`ROOT_REVOKED_OPERATOR_HEALTHY`). A synthetic-only or Git-revert result does
  not satisfy this.
- **AC-0003**: From a device that is not the HOME host, using only the site A
  values, the owner lists the R2 snapshots and restores one small file into a
  temporary directory, then removes it, without printing a value or restored
  content. The result is recorded as `owner-attested` with the date. A
  restore that used the host's copy of the values does not satisfy this.
- **AC-0004**: Measured on the audit filesystem `/home/hyunyoun/storage`
  (`/dev/sdb`) and the audit file set `audit.json*` in the audit directory,
  with `du -b` summed and reported in MiB and the use percentage from `df`:
  a natural rotation happens within 48 hours of the first sample, after which
  the new inode grows with new audited requests and the rotated inode does
  not grow; and 14 daily samples each show the filesystem below 80% use and
  the audit file set below 1536 MiB. A missed sample day extends the period
  by one day. Any breach is `FAIL`. A forced `logrotate -f` and a `SIGHUP`
  delivery alone do not satisfy this.
- **AC-0005**: The first backup unit that runs after the cold boot of AC-0001
  completes its OpenBao snapshot successfully (no `snapshot token absent`,
  non-empty snapshot, server unsealed), and the backup timer is enabled.

##### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Every row of the RUN-0105 custody table is answered and valid | Owner's value-free custody table | Owner statement only; the repository cannot authenticate storage | Before every live window | `owner-attested` Evidence row |
| CHK-0002 | The host restarted and recovered under manual unseal with the Agent back | RUN-0105 W8 and W7 outputs, `bao status`, Raft mount identity before and after, timer state | Does not prove other hosts or a different outage | AC-0001 | Observation rows with status strings and identity comparison |
| CHK-0003 | The real artifact restores semantically in an empty isolated target within the owner's recovery-time target | RUN-0105 W3, W3b and W3a receipts, `RESTORE_ACCEPTED`, elapsed seconds | Not HOME volume replacement | AC-0002 | Receipt copies without credentials, elapsed seconds |
| CHK-0004 | Site A values alone reach R2 and restore one file | Owner run on a device that is not the HOME host | Not a statement about the lock rules or bucket survival | AC-0003 | `owner-attested` row with listing count and date, no content |
| CHK-0005 | A natural rotation and 14 daily capacity samples stay within the limits | Inode and size before and after the rotation, daily `df` and `du -b` samples | Not a claim about retention optimum | AC-0004 | Observation rows with timestamps, inodes, sizes |
| CHK-0006 | The first backup after the cold boot snapshotted OpenBao | Backup unit journal and result, snapshot file metadata | Not a restore proof | AC-0005 | Observation row with unit result and snapshot size |

Each criterion is accepted only by the owner's decision in the current Task,
against a PASS row and no unresolved required non-PASS row. The static
documentation checks of the package do not prove any runtime condition.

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
