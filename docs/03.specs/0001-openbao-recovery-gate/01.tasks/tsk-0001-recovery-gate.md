---
title: "OpenBao Recovery Gate Task"
version: 0.5.16
type: sdlc/task
status: in-progress
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-31"
layer: specs
artifact_id: "SPEC-0001-TSK-0001"
parent_ids:
- "SPEC-0001-PLAN-0001"
created: "2026-12-17"
---

# OpenBao Recovery Gate Task

## Scope

### Objective and Parent

This Task executes and records the work units W1 to W6 of
[SPEC-0001-PLAN-0001](../plan.md) for the criteria AC-0001 to AC-0005 of
[SPEC-0001](../spec.md). It is the only place execution state and evidence for
the package are written. One live window ran on 2026-12-21. The state of
each work unit is in the [Execution Log](#execution-log).

### Inputs and Authority

#### Package Approval

Source: user. @buenhyden approved SPEC-0001 and SPEC-0001-PLAN-0001 on
2026-12-17 ("SPEC-0001 승인"), after the package merged in PR #1735, so both
parents are `approved` and this Task became `ready`. The approval covers the
package, not any live window.

Source: user. On 2026-12-17 @buenhyden answered "N1–N4 A", which approved
starting W2 (decision N2, the restore client update as a reviewed source
change) and W5 (decision N3, the daily owner-run audit sample), so this Task
is `in-progress`.

#### Window Authority

No live step is authorized by this Task. Each live window needs the owner's
approval for that window, recorded here with its exact scope when given;
@buenhyden is the approver and the owner of every judgment. Agents never
unseal, hold a share or print a secret value. Naming an authorization here
only records it.

Source: user. On 2026-12-21 @buenhyden answered "창 승인" to the combined window
at commit `cd5f6cf7d8b48025805436cea635396913e756f5`: root token issue and
revocation, stop and restart of three Kubernetes controllers and the Agent,
the R2 artifact, and one isolated restore. The approval is used up.

## Execution Log

### Work Performed

State on 2026-12-30:

- W1 custody and site A restore: done, AC-0003 accepted.
- W2 restore client update: done.
- W3 snapshot and restore: done, AC-0002 accepted.
- W4 cold boot: not started; needs an owner-approved window at the next planned
  restart.
- W5 rotation and capacity: in progress; 9 of 14 daily sample days are done
  (S1 to S10 across 9 KST dates, 5 left), and the rotation part is observed (E10).
- W6 first backup after W4: not started; waits for W4.

#### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0001 | draft | approved | #package-approval |
| SPEC-0001-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0001-TSK-0001 | draft | ready | #package-approval |
| SPEC-0001-TSK-0001 | ready | in-progress | #w2-restore-client-update |

- W1, custody record and site A R2 restore (AC-0003): done. Source: user.
  On 2026-12-17 @buenhyden confirmed that site A for the backup and R2 values
  is the owner's separate Windows desktop, as RUN-0105 states, and that
  restic 0.20.0 is installed there; W1 runs from that desktop.
  Owner run on 2026-12-17 10:46 KST on that desktop, values entered by hidden
  prompt from the desktop copies only: the R2 snapshot listing returned 65
  snapshots, newest 2026-12-16T18:59:20Z, and one README restored into a
  temporary directory (9256 bytes) and was deleted; the environment variables
  and clipboard were cleared. The first password attempt was refused (`wrong
  password or no key found`) and the second, the BKP-003 copy, succeeded. The
  owner stated that every value is outside the HOME host. On
  2026-12-21 the owner answered that site A's recovery means (emergency kit,
  2FA recovery codes) are outside both site A and the host, and that BKP-002
  and the Cloudflare account access were both confirmed retrievable that day
  and are outside the host. Every row of the RUN-0105 custody record is
  answered, so E01 is `PASS`.
- W2, restore client update to the running image and attempt `-08`
  (AC-0002): done; see [W2 Restore Client Update](#w2-restore-client-update).
- W3, real snapshot and accepted restore with elapsed seconds (AC-0002): done
  on 2026-12-21 in the combined window; see
  [Combined Window Result](#combined-window-result).
- Combined window, Source: user. On 2026-12-17 @buenhyden chose to "run
  SPEC-0003 W8 combined with SPEC-0001 W3 in one window after W1 (A)". One
  window runs this Task's W3 (root ceremony, `roles-apply`, writer fence,
  snapshot, R2 storage, accepted restore into the `-08` target) and, before the
  root is revoked, SPEC-0003 W8: its three trust paths and IP-SAN probe, the
  REQ-0003 negative probes, restricted snapshot-token issuance and renewal, and
  the W6 tampered-HMAC check. The `-08` restore is SPEC-0003's fresh restore,
  so no second restore-client change is needed. The window still opens only
  after W1 and needs its own window approval.
  Recovery-time target, Source: user. On 2026-12-21 @buenhyden set 30 minutes,
  measured from the start of `w3a` to `RESTORE_ACCEPTED`.
- W4, HOME cold boot (AC-0001): planned. Source: user. On 2026-12-21
  @buenhyden chose option A: AC-0001 stays as written, the unplanned restart of
  2026-12-20 does not replace it, and the window is opened when the host next
  needs a restart, such as for a kernel update, with its own approval.
- W5, natural audit rotation and 14 daily capacity samples (AC-0004):
  in progress; see [W5 Observation Start](#w5-observation-start).
- W6, the first backup after W4 (AC-0005): planned.

- Combined window preparation, Source: user. On 2026-12-21 @buenhyden chose
  that the owner stops and restarts the hy-home.k8s OpenBao writers with
  `k8s-writers.sh` (option A) and approved the driver and runbook change. The
  driver no longer upgrades the server: it stops the writers before W3, starts
  them again after `RESTORE_ACCEPTED`, reissues the Agent SecretID, runs the
  SPEC-0003 W8 probes and prints the restore seconds against the 1800-second
  target. The ExternalSecret count is now eight (read from the cluster on
  2026-12-21; the runbook said six). The SEC01 seven-day lookup applies to W4
  and W5 only, so this window does not need it. The window itself is not
  approved.

#### W2 Restore Client Update

Started 2026-12-17 under owner decision N2 (see Package Approval). The restore client now uses the
running image ID `sha256:240e4a88…` (2.7.3 r1, the Compose pin) as its old
image and version, and the unused attempt `p01-restore-20261217-08` for
`ATTEMPT`, `TARGET` and `LEDGER`; the parent identity (device 2064, inode
115612004) was re-read unchanged. The `p01-bootstrap.sh` manifest pins the new
client SHA-256 (`b8ca7119…`), and RUN-0105 records the new attempt and
retires `-07`, which ran on 2026-11-25 and left its ledger `accepted`; its
target directory was removed afterwards and no container, volume or network
with its attempt label remains (checked 2026-12-17). The snapshot and maintenance helpers
already accept 2.7.3, so they are unchanged. While the old and candidate
images are the same, the second W3a phase is a same-version reopen, not
upgrade evidence; RUN-0105 W3a says so. The change merges through its own
pull request; its merge commit becomes the new `P01_APPROVED_COMMIT`.

#### W5 Observation Start

Started 2026-12-17 under owner decision N3 (see Package Approval). The owner runs one read-only
sample a day with sudo and passes the value-free output on; samples are
recorded here as owner-attested rows every few days.

Sample days are counted by KST date, one per day: 2026-12-17 (S1 and S2), 12-21
(S3), 12-22 (S4), 12-23 (S5), 12-24 (S6), 12-26 (S7), 12-27 (S8), 12-30 (S9)
and 12-31 (S10), so 9 of 14 daily sample days are done (5 left). Missed days extend the period
one-for-one.

A sample needs no sudo and prints no audit content:

```bash
date -u +%FT%TZ; df -h /home/hyunyoun/storage | tail -1
docker exec openbao sh -c 'stat -c "%n %i %s" /openbao/audit/audit.json*' |
  awk '{print; n++; s += $3} END {printf "%d files, %.1f MiB\n", n, s/1048576}'
```

The rotation part of AC-0004 is observed (E10). A rotation ran at
2026-12-17T15:00Z, 20 hours after the first sample. After the rotation of
2026-12-21T15:00Z the new inode grew from 82,897,736 to 227,129,527 bytes in
13.5 hours, while the rotated inode stayed at 38,870,393 bytes.

#### Combined Window Result

Owner-run on 2026-12-21, T0 22:08:42 KST, finished 22:34 KST, from the approved
commit; statuses pasted by the owner and re-read by the agent afterwards.

- Root ceremony `DELIVERED`. The first `root-sweep` stopped before any
  revocation: one accessor answered `permission denied` to the root. The agent
  reproduced that answer on a scratch server for an accessor whose token entry
  no longer exists, and that `auth/token/tidy` removes only the leftover entry.
  That repair was not in the approval; it was offered to the owner with that
  statement, the owner ran it (audit record 13:15:49Z), and the sweep passed.
- `RENDERER_ROLES_APPLIED`, all seven targets unchanged.
- Snapshot saved 2026-12-21T13:20:16Z with the writers at zero: 70,174 bytes,
  SHA-256 `9f8a536d…`, version 2.7.3 r1, cluster ID `51fbfa38-…`. R2 receipt
  `W3B_STORED`, snapshot `befc52f6…`, both hashes read back equal.
- Attempt `-08`: ledger `accepted`, bound to that snapshot hash. 195 seconds
  from the start of `w3a` (target 1800), 246 seconds from the snapshot start.
- Writers restored to 1/1/1; the eight ExternalSecrets refreshed on their own
  hourly schedule after the restart, so no forced refresh was used.
- Agent healthy with a new SecretID; the four W8 probe groups passed.
- `ROOT_REVOKED_OPERATOR_HEALTHY`; stage tokens gone; silence expired; backup
  timer active. The server was not restarted, and its Raft mount (2064/115612005)
  and cluster ID are unchanged.
- Alerts during the window: `OpenBaoAgentMetricsScrapeFailing` (expected, Agent
  stopped) and `OpenBaoTooManyPendingTokens`; none is active afterwards.
- Kept: the snapshot directory `openbao-p01-20261221`, the receipts in the
  owner's evidence directory, and the `-08` attempt ledger. The owner deleted the
  `-08` target directory the same day.
- Two driver stops had no effect: one prompt was not answered `yes`, and one
  restart named `sweep` instead of `resume` and was interrupted at its prompt.

#### Retired Packages

Source: user. On 2026-12-21 @buenhyden asked for the change that removes the two
completed packages. Their numbers are reserved in the Registry; where this Task
names SPEC-0003 it means the second one.

| Package | Criteria | Kept in |
| --- | --- | --- |
| SPEC-0002, Hermes plugin hotfixes | AC-0001 to AC-0003 accepted 2026-12-21 | The Hermes ingestion workload README: source relation, pins and report directory |
| SPEC-0003, OpenBao native TLS | AC-0001 to AC-0010 accepted 2026-12-21 | POL-0085 R117 to R122 and exceptions; RUN-0105 Server Certificate Rotation, Native TLS Probes and Unverified Conditions; PROD-ADR-0024; REQ-0003 |

#### Unplanned Host Restart

The host restarted on 2026-12-20 (08:16 to 13:41 KST, new kernel) outside any
approved window. OpenBao sealed at 2026-12-19T23:15Z and stayed sealed until
the owner entered two shares on 2026-12-21; the Agent logged in again at
2026-12-21T11:16:45Z after the owner ran `agent-restart`. Afterwards
`Sealed false`, cluster ID `51fbfa38-…` and the Raft mount identity (device
2064, inode 115612005 for the container data mount) were read by the agent.
This is not W4: there was no window or prior custody record, the backup timer
stayed enabled, and the 2026-12-21 03:46 KST backup ran while the server was
sealed and lost its OpenBao snapshot. AC-0001 and AC-0005 stay open and W4
still needs its own window.

Independently, the R2 copy was refused at its 7.5 GB cap from 2026-12-18 to
2026-12-21. On 2026-12-21 the owner's `trim 2026-11-20` removed one R2
snapshot (`d0f50bdd`, `hyhome-state`, 2026-10-13); four others were refused under
the 30-day bucket lock. The owner then removed unused R2 data
and ran the backup, which succeeded at 20:33 KST and copied the missing days.
The later R2 capacity facts and the owner decision of 2026-12-22 belong to the
backup runbook ([RUN-0021](../../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)).

#### Backup Failure of 2026-12-23

The `hyhome-backup.service` run of 2026-12-23 03:49 KST ended with exit 1. The
R2 copy was refused at 03:54 KST: up to 7,519,936,559 bytes after the upload
against the 7,500,000,000-byte cap, with the repository at 7,326,094,643 bytes.
The run logged no OpenBao snapshot failure and saved its local snapshots. The
last run that also reached R2 is that of 2026-12-22, and `HyhomeBackupStale`
has been active since 2026-12-23 05:57 KST. Read by the agent from the unit journal and
Prometheus on 2026-12-23; nothing was changed.

This is not a W6 observation, because no cold boot preceded it. It does hold W4: the
Plan now requires a successful backup and room in R2 before the window. The
owner frees the space through
[RUN-0021](../../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md).

The run of 2026-12-24 failed the same way: the R2 copy was refused at 03:40 KST, up to
7,708,460,021 bytes after the upload, with the repository unchanged at 7,326,094,643
bytes.

The owner then raised the cap to 8,500,000,000 bytes (pull request 1824). A run that
started at 10:32 KST ended with success at 12:05 KST, its R2 copy included, and
`HyhomeBackupStale` cleared. The repository holds 7,765,348,221 bytes. No cold boot
preceded it, so it is no W6 observation. W4 still needs the R2 margin from the owner.

### Blockers and Decisions

Source: user. On 2026-12-23 @buenhyden was shown four document corrections and
answered "위 문서 네 곳을 고치고 오늘의 백업 실패를 Task에 기록하는 PR". Two of
them change the Plan. W4 now names the backup, R2 room and approved-commit
conditions. W6 judges AC-0005 by the OpenBao snapshot of the first backup, as
the Spec does, and no longer by the result of the whole unit. This removes the
earlier route of waiting for the next successful unit: a first backup without
that snapshot is `FAIL`. The owner has not set the R2 margin for W4 yet.

Owner decisions of 2026-12-17, applied in the Plan: the full RUN-0105 root
procedure runs in the snapshot window with `roles-apply` every time; the tampered-HMAC check moves to
SPEC-0003; the restore client update is a prerequisite change (W2); the
capacity limits are 80% filesystem use and 1536 MiB for the audit file set,
sampled daily for 14 days with a 48-hour wait for a natural rotation, and the
owner runs the privileged reads; the restore's elapsed seconds from `w3a`
start to `RESTORE_ACCEPTED` are measured against a target the owner sets before the window; only the first backup
after the cold boot counts for AC-0005. Decision Q1 (source: user, 2026-12-17,
"go with Q1"): the `-07` restore accepted on 2026-11-25 is historical context
only and is not AC-0002 evidence, because it measured no elapsed time, restored
the pre-upgrade server's snapshot, and its record lived only in Tasks retired
at P17; W3 therefore
ran on 2026-12-21. No live window is approved now; W4 needs its own.

## Verification Evidence

### Results

E01 is the required evidence for AC-0003, which the owner accepted, and E08 for
AC-0002; AC-0001, AC-0004 and AC-0005 have no complete
evidence yet. E02, E03 and E05 are W2 source checks. E04, E06, E07, E09, E11,
E12 to E16 are the W5 samples S1 to S10 across 9 KST dates, and E10
the rotation; they count toward AC-0004 only together with the remaining 5
daily sample days. The draft package passed the static document
checks (`check-document-metadata.py --mode check-changed`,
`check-document-corpus-lifecycle.py`, `check-document-links.py` in the
`all`, `direction`, `alignment` and `commands` modes, and markdownlint) on
branch `docs/spec-0001-openbao-recovery-gate`; they prove the text only and
no runtime condition.

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0003 | W1 | observation | Owner custody record and site A R2 restore | Owner-run on the separate Windows desktop, restic 0.20.0 | `restic --no-lock snapshots`, `restic --no-lock restore latest --include <README>` | 0 | PASS | owner-attested, this Task, 2026-12-17: 65 snapshots listed, one file restored (9256 bytes) and deleted, all values off-host; recovery means outside site A and the host (2026-12-21); BKP-002 and the Cloudflare access confirmed retrievable (2026-12-21) | true | - |
| E02 | AC-0002 | W2 | automated | `protected-semantic-restore.py` at the W2 change | Python 3.12 unittest | `python -m unittest tests.validation.test_openbao_protected_semantic_restore` | 0 | PASS | This Task, 37 tests | false | - |
| E03 | AC-0002 | W2 | automated | Every `p01-bootstrap.sh` manifest hash recomputed against its file at the W2 change | Python 3.12 unittest | `python -m unittest tests.validation.test_openbao_window_overrides` | 0 | PASS | This Task, 13 tests | false | - |
| E05 | AC-0002 | W2 | automated | Restore contract fixture at 2.7.3 against the W2 client | Python 3.12 unittest | `python -m unittest tests.validation.test_openbao_protected_restore_inputs tests.validation.test_openbao_owner_scripts` | 0 | PASS | This Task, 23 and 22 tests, 4 opt-in rehearsals skipped | false | - |
| E04 | AC-0004 | W5 | observation | Owner sample S1, 2026-12-16T18:53:47Z: `audit.json` inode 115607670 at 41,329,203 bytes; `audit.json.1` inode 115607686 at 246,800,809 bytes, last written 00:00:10 KST; 15 files, 410.8 MiB; `/dev/sdb` 17% | sudo stat, find, df | - | 0 | PASS | This Task, owner-attested | false | - |
| E06 | AC-0004 | W5 | observation | Owner sample S2, 2026-12-17T01:56:15Z: `audit.json` inode 115607670 at 116,287,711 bytes; `audit.json.1` inode 115607686 at 246,800,809 bytes; 15 files, 482.3 MiB; `/dev/sdb` 17% | sudo stat, find, df | - | 0 | PASS | This Task, owner-attested | false | - |
| E07 | AC-0004 | W5 | observation | Sample S3, 2026-12-21T11:31:22Z: `audit.json` inode 115610106 at 2,951,065 bytes; `audit.json.1` inode 115607686 at 88,152,782 bytes; 15 files, 223.2 MiB; `/dev/sdb` 17% | stat, ls, du in the `openbao` container; df on the host | - | 0 | PASS | This Task, agent-read; no secret content read | false | - |
| E09 | AC-0004 | W5 | observation | Sample S4, 2026-12-21T22:46:22Z: `audit.json` inode 115607686 at 82,897,736 bytes; `audit.json.1` inode 115610106 at 38,870,393 bytes, last written 2026-12-22 00:00 KST; 15 files, 245.6 MiB; `/dev/sdb` 17% | stat, ls, du in the `openbao` container; df on the host | - | 0 | PASS | This Task, agent-read; no secret content read | false | - |
| E10 | AC-0004 | W5 | observation | Natural rotation, read 2026-12-22T12:20:21Z: `audit.json` inode 115607686 at 227,129,527 bytes (82,897,736 in S4); `audit.json.1` inode 115610106 at 38,870,393 bytes, unchanged since S4; a copy rotated at 2026-12-17T15:00:13Z is present; 15 files, 383.1 MiB; `/dev/sdb` 17% | stat, ls in the `openbao` container; df on the host | - | 0 | PASS | This Task, agent-read; same KST day as S4, so not a new sample; no secret content read | false | - |
| E11 | AC-0004 | W5 | observation | Sample S5, 2026-12-22T23:24:52Z (2026-12-23 08:24 KST): `audit.json` inode 115609123 at 89,332,182 bytes; `audit.json.1` inode 115607686 at 255,277,895 bytes, last written 2026-12-23 00:00 KST; 15 files, 449.2 MiB; `/dev/sdb` 17% | stat in the `openbao` container; df on the host | - | 0 | PASS | This Task, agent-read; no secret content read | false | - |
| E12 | AC-0004 | W5 | observation | Sample S6, 2026-12-23T16:35:06Z (2026-12-24 01:35 KST): `audit.json` inode 115607686 at 16,812,765 bytes; `audit.json.1` inode 115609123 at 254,003,733 bytes, last written 2026-12-24 00:00 KST; 15 files, 378.8 MiB; `/dev/sdb` 17% | stat in the `openbao` container; df on the host | - | 0 | PASS | This Task, agent-read; no secret content read | false | - |
| E13 | AC-0004 | W5 | observation | Sample S7, 2026-12-26T01:59:06Z (2026-12-26 10:59 KST): `audit.json` inode 115607686 at 112,760,551 bytes; `audit.json.1` inode 115607754 at 228,045,765 bytes, last written 2026-12-26 00:03 KST; 15 files, 445.5 MiB; `/dev/sdb` 17% | stat, ls, du in the `openbao` container; df on the host | - | 0 | PASS | This Task, agent-read; no secret content read | false | - |
| E14 | AC-0004 | W5 | observation | Sample S8, 2026-12-26T23:05:55Z (2026-12-27 08:05 KST): `audit.json` inode 115607754 at 86,523,792 bytes; `audit.json.1` inode 115607686 at 213,909,960 bytes, last written 2026-12-27 00:00 KST; 15 files, 405.9 MiB; `/dev/sdb` 17% | stat in the `openbao` container; df on the host | - | 0 | PASS | This Task, agent-read; no secret content read | false | - |
| E15 | AC-0004 | W5 | observation | Sample S9, 2026-12-30T03:54:07Z (2026-12-30 12:54 KST): `audit.json` inode 115607686 at 133,791,510 bytes; `audit.json.1` inode 115607754 at 255,111,586 bytes, last written 2026-12-30 00:19 KST; 15 files, 484.6 MiB; `/dev/sdb` 10% | stat in the `openbao` container; df on the host | - | 0 | PASS | This Task, agent-read; no secret content read | false | - |
| E16 | AC-0004 | W5 | observation | Sample S10, 2026-12-31T02:44:27Z (2026-12-31 11:44 KST): `audit.json` inode 115607754 at 121,206,120 bytes; `audit.json.1` inode 115607686 at 252,705,069 bytes, last written 2026-12-31 00:21 KST; 15 files, 470.5 MiB; `/dev/sdb` 10% | stat in the `openbao` container; df on the host | - | 0 | PASS | This Task, agent-read; no secret content read | false | - |
| E08 | AC-0002 | W3 | observation | Snapshot `9f8a536d…` of the HOME server and the empty target `p01-restore-20261217-08` | Owner-run `window-run.sh` at `cd5f6cf` | `window-run.sh cd5f6cf7…`: `SAVED`, `W3B_STORED`, `RESTORE_ACCEPTED`, `ROOT_REVOKED_OPERATOR_HEALTHY` | 0 | PASS | This Task, owner-attested and re-read by the agent; 195 s against the 1800 s target | true | - |

### Resolution Links

None: no row resolves an earlier failure.

## Acceptance Decision

### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0002 | accept | accepted | E08 | Owner accepted, 2026-12-21 | @buenhyden | @buenhyden | - |
| AC-0003 | accept | accepted | E01 | Owner accepted the W1 result as complete, 2026-12-21 | @buenhyden | @buenhyden | - |
| AC-0004 | undecided | pending | - | - | - | @buenhyden | - |
| AC-0005 | undecided | pending | - | - | - | @buenhyden | - |

### Remaining Conditions

AC-0002 and AC-0003 are accepted; AC-0001, AC-0004 and AC-0005 are open. The trust half of the OpenBao obligation and the
tampered-HMAC check passed in SPEC-0003, now retired; consumer expansion (P06)
stays blocked until this package passes.

## Handoff

### Promotion Receipt

None yet. The durable targets are named in the Plan Promotion Map: RUN-0105
Unverified Conditions and the W3a attempt record, the REQ-0003 open
obligation and POL-0085.

### Next Owner

@buenhyden:

- W5: 5 more daily sample days (9 of 14 KST days done through 2026-12-31; S1 and S2 share 2026-12-17 KST), then judge AC-0004.
- R2 space: free it through RUN-0021 and set the margin W4 needs. The copy of
  2026-12-31 was refused at the cap, so the newest R2 copy is that of 2026-12-30;
  the local backup succeeded.
- W4: open the cold boot window at the next planned host restart. On 2026-12-30
  the owner put it off until hy-home.k8s closes its inc-0002: a restart begins its
  72 hours without slow SQL anew, and they end on 2027-01-02 at 18:12:05 KST at
  the earliest: slow statements came again on 2026-12-30 at 14:36, from 15:46 to
  15:48, at 16:02 and from 18:05 to 18:12, while memory and swap were nearly full and several builds and
  checks ran. The host reports no pending restart. To settle before the window: the
  steps point to Finish of RUN-0105, whose check of the external secrets needs a
  state that only `k8s-writers.sh stop` makes, and W4 does not stop the writers.
  Before the window, choose the approved commit again and
  reinstall the issuer helper at it: since the window commit `cd5f6cf`, comments
  and messages in four OpenBao scripts and two hashes in the `p01-bootstrap.sh`
  manifest have changed.
- W6: read the first backup after W4, then judge AC-0001 and AC-0005.
- After every criterion is accepted: the Plan Promotion Map, then retire this
  package.
