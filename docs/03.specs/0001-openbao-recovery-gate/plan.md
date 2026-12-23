---
title: "OpenBao Recovery Gate Plan"
version: 0.2.6
type: sdlc/plan
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-23"
layer: specs
artifact_id: "SPEC-0001-PLAN-0001"
parent_ids:
- "SPEC-0001"
created: "2026-12-17"
---

# OpenBao Recovery Gate Plan

## Overview

### Outcome

This Plan orders the five criteria of [SPEC-0001](spec.md) into six work
units: W1 custody and site A restore, W2 the restore client update, W3 a real
snapshot restore, W4 a cold boot, W5 a rotation and capacity observation, and
W6 the first backup after the cold boot. The live units select existing steps
of
[RUN-0105](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md)
and
[RUN-0103](../../05.operations/03.runbooks/04.security-and-secrets/0103-openbao-renderer-delivery.md)
and define no new live procedure; W2 is the one source change. The work unit
names W1 to W6 are not RUN-0105 step names; RUN-0105 steps are always written
with the prefix "RUN-0105", for example RUN-0105 W3a.

### Constraints

Facts, from RUN-0105, the scripts and the host at this revision:

- HOME runs the Compose-pinned `hy-home/openbao` 2.7.3 r1 (manifest digest
  `sha256:240e4a88…`, observed 2026-12-17). The client compares its old
  image with the local image ID, not the manifest digest. Until W2 the restore client pinned the 2026-11-24 pair (old image 2.7.1 r1, attempt `p01-restore-20261124-07`). W2 set the old image to 2.7.3 r1 and the attempt to `p01-restore-20261217-08` (`protected-semantic-restore.py`).
- The upgrade steps RUN-0105 W4 and W5 are not used. RUN-0105 W2 (snapshot
  token issuance) is skipped once the existing token's renewal is confirmed.
- The window steps need the W1 root token: `roles-plan` and `roles-apply`
  read it (`roles-diff` reads the `roles-plan` output), `w3a` takes it on a
  file descriptor, and `audit-list` needs it. RUN-0105
  then requires `root-sweep` after W1 in every window and W7 `revoke-root`
  before `cleanup`, which refuses to run without the
  `ROOT_REVOKED_OPERATOR_HEALTHY` receipt.
- RUN-0105 forbids starting a snapshot unless `state.json` reads
  `RENDERER_ROLES_APPLIED`, and only `roles-apply` (RUN-0105 W1c) writes that
  state, so it runs after `roles-plan` in every snapshot window.
- The restore client revokes its tokens and removes its containers, volumes,
  network and `/dev/shm` working directory before it prints
  `RESTORE_ACCEPTED`. The target directory with the restored Raft data stays
  until an approved deletion (RUN-0105 step 3).
- A stopped Agent's one-time SecretID is used up. The Agent comes back only
  through `agent-restart` with a freshly delivered SecretID (RUN-0103
  delivery step 3), after every window that stops it and after the cold boot.
- `hyhome-backup.timer` has `Persistent=true`, so a stopped timer starts again
  at boot and may run a missed backup.
- A window is 120 minutes with stop times from the window start T: the W1
  root ceremony by T+15, RUN-0105 W3b started by T+45, RUN-0105 W3a started
  by T+55
  ([time boxes](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#time-boxes-and-stop-times)).
- The audit directory is mode 0700 and owned by UID 100, so its reads need
  privilege. `logrotate.timer` runs hourly; the rule rotates daily, keeps 14
  copies and expects about 1 GB on disk.

Owner decisions of 2026-12-17: the full RUN-0105 root procedure runs in the
snapshot window, with `roles-apply` after `roles-plan` every time; the
tampered-HMAC check moves to the native TLS package; the restore client update is a
prerequisite change; the cold boot needs no writer fence; the capacity limits
are 80% filesystem use and 1536 MiB for the audit file set, sampled daily for 14 days
with a 48-hour wait for a natural rotation, and the owner runs the privileged
reads; the restore's elapsed seconds from `w3a` start to `RESTORE_ACCEPTED`
are measured against a target the owner sets before the window; only the first backup after the cold boot counts for
AC-0005.

Authority: every live step needs the owner's approval for that window. Agents
never unseal, hold a share, run a share prompt or print a secret value; they
record value-free owner statements. Credential handling follows
[POL-0085](../../05.operations/02.policies/04.security-and-secrets/0085-openbao.md#maintenance-window-credential-handling).
This Plan grants no approval.

## Dependencies

### Prerequisites

- A valid custody record (CHK-0001), an approved window time, and the owner
  present for any share entry.
- RUN-0105
  [W0 Preflight](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#w0-preflight)
  passes before every live window, and its record includes the running image
  ID (`docker image inspect --format '{{.Id}}'`).
- Writers fenced and recorded for W3: `openbao-agent` stopped, no new
  operator OIDC login from RUN-0105 W3 to the end of RUN-0105 W3a, and the
  hy-home.k8s login principal stopped by a separate cluster operator under
  per-window approval
  ([K8s writer stop](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#k8s-writer-stop)).
  If it cannot be stopped, the window does not open.
- The inputs of `agent-restart` ready before W3 and W4: the issuer helper
  reinstalled at the approved commit (RUN-0103 step 2) so that
  `issuer_commit` equals `P01_COMMIT`, the Agent volume, the issuance journal
  and a fresh operator credential.
- The clean shell and path variables of
  [Window Shell and Path Variables](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#window-shell-and-path-variables).

### Shared Resources

- The HOME OpenBao server, its Raft mount and the audit mount, used by W3 to
  W6. No two live windows overlap; W5 and W6 only read.
- The backup timer and the snapshot directory
  ([capture](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#snapshot-directory-and-capture)).
- The R2 repository, read in W1 and written by the W3 artifact upload.
- The Task [SPEC-0001-TSK-0001](01.tasks/tsk-0001-recovery-gate.md), the only
  place evidence is written.

## Work Breakdown

### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | A valid custody record answering every RUN-0105 custody row, and an R2 listing plus one-file restore from site A values only | None | SPEC-0001-TSK-0001 | Task evidence only; no host change | AC-0003 | CHK-0001, CHK-0004 |
| W2 | The restore client pins the running image as its old image and a new unused attempt target, reviewed and merged as the new approved commit | None | SPEC-0001-TSK-0001 | `infra/03-security/openbao/scripts/protected-semantic-restore.py`, its pin in `p01-bootstrap.sh`, its tests and the RUN-0105 W3a attempt record | AC-0002 | CHK-0003 |
| W3 | Real snapshot under fenced writers, stored off-host, restored and accepted in the new empty target within the owner's recovery-time target, root revoked and the Agent restarted | W1, W2 | SPEC-0001-TSK-0001 | Task evidence; owner-approved HOME runtime and the new isolated target | AC-0002 | CHK-0001, CHK-0003 |
| W4 | HOME cold boot with the backup timer disabled, manual unseal, Agent restart and post checks, in its own window | W1, W3 | SPEC-0001-TSK-0001 | Task evidence; owner-approved HOME host restart | AC-0001 | CHK-0001, CHK-0002 |
| W5 | A natural audit rotation and 14 daily capacity samples within the limits | None | SPEC-0001-TSK-0001 | Task evidence; owner-run privileged reads | AC-0004 | CHK-0005 |
| W6 | The first backup unit after W4 snapshots OpenBao | W4 | SPEC-0001-TSK-0001 | Task evidence; read-only host observation | AC-0005 | CHK-0006 |

### Dependency Edges

Abort handling for every live window is RUN-0105
[Abort and Cleanup Rules](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#abort-and-cleanup-rules):
re-enable the backup timer, clear silences after recording their alerts,
restart the K8s login principal, revoke operator and root tokens, and record
the stop time, the remaining steps and any token not revoked. Window evidence
is copied by
[Evidence Copy and Cleanup](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#evidence-copy-and-cleanup)
before secret files are shredded; the `$P01_INPUTS` copy that `evidence` does
not make is taken by hand. An `INDETERMINATE` exit follows
[Indeterminate Exit Recovery](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#indeterminate-exit-recovery).

**W1: custody record and site A R2 restore (no host change).**

- Preconditions: the owner at a device that is not the HOME host, holding the
  site A values; clipboard history and sync off.
- Steps: the
  [1인 관리자 custody 절차](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#1인-관리자-custody-절차)
  and the
  [Custody Precondition](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#custody-precondition).
- Stop: an empty row is `NOT_RUN` and any "no" is `FAIL`; either opens no
  later window. A value appearing in output stops the step and counts as an
  exposure. Rotating an exposed credential is a separate owner-approved action
  outside this package, after which the custody record restarts.
- Repair: re-place the missing item at site A and repeat the record.
- Evidence: an `owner-attested` custody row; the R2 listing's snapshot count
  and the one-file restore date, without content.

**W2: restore client update (source change, no host change).**

- Change: in `protected-semantic-restore.py`, set the old image to the running
  image ID recorded at W0 and the old version to 2.7.3 r1, and set `ATTEMPT`,
  `TARGET` and `LEDGER` to the unused `p01-restore-20261217-08`; update the
  client's SHA-256 pin in the `p01-bootstrap.sh` manifest; replace the `-07`
  references in the RUN-0105 residue-check commands and record the new
  attempt in the RUN-0105 W3a attempt record. The review settles how the client's upgrade check behaves
  when the old and owned versions are the same.
- Checks: the client's unit tests and the repository gates; every
  `p01-bootstrap.sh` manifest hash recomputed against its file; an independent
  review; the merge commit becomes the new `P01_APPROVED_COMMIT`.
- Stop: a review finding that the client cannot restore into the same version
  without a larger change returns to @buenhyden before W3 is planned.

**W3: real snapshot and accepted restore (one window).**

- Preconditions: W1 `PASS`; W2 merged; the main checkout `HEAD` equals
  `P01_APPROVED_COMMIT` (if main moved after W2, the approved commit is
  chosen again and reviewed); preflight passes; the target attempt unused;
  snapshot token renewal confirmed; backup timer stopped and recorded with
  `hyhome-backup.service` inactive;
  writers fenced; R2 headroom within the byte cap; the owner's recovery-time
  target recorded; the owner's approval of the exact artifact and target.
- Steps, in order: the Alertmanager silence at the window start (RUN-0105);
  `token w1` and `w1` (root ceremony, by T+15);
  `root-sweep`; `audit-list`; `roles-plan`; `roles-diff` and the owner's recorded
  acceptance when the plan touches `hy-home-operator`, `renderer` or the
  AppRole; `roles-apply`, until `state.json` reads `RENDERER_ROLES_APPLIED`;
  RUN-0105
  [W3](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#w3-pre-upgrade-snapshot)
  with the running version;
  [W3b](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#w3b-exact-artifact-custody);
  `w3a-inputs` and
  [W3a](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#w3a-isolated-semantic-restore);
  `token w7`, `check-token w7` and `revoke-root`; `agent-restart` (RUN-0103
  delivery step 3); then
  [Finish](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#finish),
  `evidence`, the manual `$P01_INPUTS` copy, `cleanup`, and re-enabling
  `hyhome-backup.timer` after confirming the service is inactive.
- Stop: a preflight `WARN` or exit 1; the K8s writer cannot be stopped; the
  root ceremony unfinished by T+15; RUN-0105 W3b not started by T+45 or W3a
  not started by T+55; `INDETERMINATE` on any step; the Raft mount identity or
  cluster ID changing; an audit backend failure; the Agent not healthy after
  `agent-restart`.
- Repair: forward repair only. Unfinished work leaves the server as it is,
  revokes the root and records the sealed or stopped state; the rest moves to
  the next window. An Agent that does not come back is repaired through
  RUN-0103 before the window closes, or the window records it down.
  Unrepairable Raft corruption holds HOME and returns to @buenhyden.
- Evidence: `DELIVERED`, the `root-sweep` counts, the `audit-list` result,
  `RENDERER_ROLES_APPLIED`, `SAVED`, `W3B_STORED`, `RESTORE_ACCEPTED`, the
  owner's `date -u` times and the elapsed seconds, the retained target
  directory and its deletion approval or retention decision, `ROOT_REVOKED_OPERATOR_HEALTHY`, `ESO_GATE_PASS`, the
  Agent health, the silence ID and the receipt copies, all value-free.

**W4: HOME cold boot (its own window).**

- Preconditions: W1 still valid; W3 accepted, with its snapshot and R2
  artifact kept as the recovery point; the last `hyhome-backup.service` run
  succeeded, read with
  `systemctl show hyhome-backup.service -p Result,ExecMainExitTimestamp` because
  the preflight only prints it; after that run the R2 repository size is below
  the byte cap by at least the margin the owner sets for the window (the refused
  copy of 2026-12-23 was estimated at about 194 MB), and any space was freed
  before that run, since a later copy can upload removed snapshots again;
  `P01_APPROVED_COMMIT` chosen again and reviewed if main moved after the last
  window, with the issuer helper reinstalled at that commit; preflight passes; the backup timer's
  enabled state recorded, `systemctl disable --now hyhome-backup.timer` run
  and `hyhome-backup.service` inactive; an Alertmanager silence covering
  `OpenBaoSealed` for the reboot; host swap off under RUN-0105 W0, and off
  again after the reboot before any share or token is entered; no writer fence, since nothing is
  snapshotted or restored; the owner
  present with the shares; the pre-boot Raft mount identity and cluster ID
  recorded.
- Steps: RUN-0105
  [W8 Cold Boot](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#w8-cold-boot)
  (restart, manual unseal by the owner); `agent-restart` (RUN-0103 delivery
  step 3); then
  [W7 Post Check](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#w7-post-check),
  re-enabling the backup timer and, after cleanup, host swap, and
  [Finish](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#finish).
- Stop: the server does not unseal after two distinct shares; the Raft mount
  identity or cluster ID differs; an audit backend fails; the Agent does not
  re-authenticate; a backup unit starts while the server is sealed. This
  Plan's own rule: no restart after T+80.
- Repair: fix forward on the current image and never attach an older image to
  current data. Unrepairable corruption holds HOME, and the W3 artifact is
  restored under a separate approval
  ([RUN-0085 Recovery or Forward Repair](../../05.operations/03.runbooks/04.security-and-secrets/0085-openbao.md#recovery-or-forward-repair)).
- Evidence: `bao status`, the identity comparison, the Agent health, the
  post-check outputs and the timer state before and after, value-free.

**W5: natural rotation and capacity observation (can start once approved).**

- Preconditions: the owner's approval to start; the owner runs the privileged
  reads of the audit directory; no forced rotation.
- Steps: RUN-0105
  [W6 Audit and Logrotate Check](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#w6-audit-and-logrotate-check)
  as the observation method, under the
  [Audit Rotation Contract](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#audit-rotation-contract):
  record the inode and size of `audit.json` before and after the next natural
  rotation, then take one sample a day for 14 days of `df` use for
  `/home/hyunyoun/storage` and `du -b` of `audit.json*`.
- Stop: no rotation within 48 hours of the first sample; the rotated inode
  keeps growing; the filesystem reaches 80% use or the audit file set reaches
  1536 MiB. Each records `FAIL`.
- Repair: repair space, permission and reopen without disabling the audit
  device or using `copytruncate`, through RUN-0105.
- Evidence: timestamped inode, size and capacity samples.

**W6: the first backup after the cold boot (read-only).**

- Preconditions: W4 finished with the backup timer enabled.
- Steps: read the journal of the first `hyhome-backup.service` run after W4, and
  the size of `/src/state/exports/openbao-raft.snap` in the `hyhome-state`
  Restic snapshot that this run saved locally. A successful OpenBao snapshot
  logs nothing, so a journal without an error message is not evidence alone.
- Stop: that local Restic snapshot holds no `openbao-raft.snap`, or an empty
  one, for any reason. The journal can name it (`snapshot token absent`,
  `openbao not running: snapshot skipped`, `OpenBao snapshot failed`), or the run
  can end before or during the local Restic backup. AC-0005 is then `FAIL`,
  because only the first backup counts, and @buenhyden decides how it is
  repeated.
- A unit that saved that file locally but failed at any other step, such as a
  refused R2 copy, does not fail AC-0005. Record that failure in the Task and repair it
  through the backup runbook.
- Evidence: the unit result and the snapshot size.

A stop in W2 or W3 holds W4 and W6; a stop in W4 holds W6. W1 and W5 are
independent. Only W2 changes repository source, and a source revert is never
treated as data recovery.

## Verification Plan

### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Every row of the RUN-0105 custody table is answered and valid | Owner's value-free custody table | Owner statement only | Before W3 and W4 | `owner-attested` Evidence row |
| CHK-0002 | The host restarted and recovered under manual unseal with the Agent back | RUN-0105 W8 and W7 outputs, identity before and after, timer state | Not other hosts or other outages | W4 | Observation rows |
| CHK-0003 | The real artifact restores semantically in the new empty target within the owner's target | The W2 change, RUN-0105 W3, W3b and W3a receipts, elapsed seconds | Not HOME volume replacement | W2, W3 | Review record, receipt copies, elapsed seconds |
| CHK-0004 | Site A values alone reach R2 and restore one file | Owner run on a device that is not the HOME host | Not lock rules or bucket survival | W1 | `owner-attested` row |
| CHK-0005 | A natural rotation and 14 daily capacity samples stay within the limits | Inode, size and capacity samples | Not an optimal retention | W5 | Observation rows |
| CHK-0006 | The first backup after W4 snapshotted OpenBao | Unit journal and snapshot metadata | Not a restore proof | W6 | Observation row |

### Evidence Plan

All evidence goes to the Task, value-free, one Evidence row per observation
with an honest result from the Registry result domain. Live checks run only in
their owner-approved window; none runs at commit, push, pull request or merge.
At those stages the document checks (metadata, links, lifecycle,
markdownlint) validate this package as static text only, and W2's source
change runs its own tests and gates. A window that did not finish leaves its
rows `NOT_RUN` or `FAIL`, never `PASS`.

## Promotion Map

### Durable Owners

On acceptance, the observations become durable in RUN-0105 Unverified
Conditions (the recovery items leave that list), in the REQ-0003 open
obligation paragraph (the recovery half is removed; the trust half left it on
2026-12-21) and in POL-0085 where it names them as open. The new attempt
identifier is recorded in RUN-0105 W3a.

### Consumer Updates

- RUN-0105 Unverified Conditions and W3a attempt record: update after
  acceptance, with the receipt in
  [SPEC-0001-TSK-0001](01.tasks/tsk-0001-recovery-gate.md).
- REQ-0003 open obligation: close after acceptance, with the same Task
  receipt.
- The P06 block is lifted by the owner once this package passes; this Plan does
  not lift it.
