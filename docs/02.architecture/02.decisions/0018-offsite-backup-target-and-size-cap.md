---
title: "Offsite Backup Target with an Enforced Size Cap"
version: "2.0.8"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-31"
artifact_id: "PROD-ADR-0018"
parent_ids:
- "PROD-AD-0004"
created: "2026-11-06"
---

# PROD-ADR-0018: Offsite Backup Target with an Enforced Size Cap

## 개발 맥락과 제약

Per POL-0021 control 1, the Restic and pgBackRest repositories sit on a
different physical disk from their source, but every copy is on one host. Host
theft, fire, flooding, a power incident, damage to both disks, or ransomware
that encrypts the host would lose every copy; only the offline copies of the
repository keys (BKP-001, BKP-002) would remain.

- `BACKUP_STATE_REPO_DIR` (system SSD) holds the pgBackRest repository
  (`aes-256-cbc`, BKP-001) and the Restic repository for data-disk state
  (BKP-002). Its local budget `BACKUP_STATE_MAX_GIB` is 8 GiB since 2026-10-10,
  when the owner raised it from 5 GiB and excluded the Loki and Tempo SeaweedFS
  collections.
- `BACKUP_HOST_REPO_DIR` (data disk) holds the Restic repository of `secrets/`
  and `.env` (BKP-002), which includes BKP-001 and the OpenBao unseal share
  file (SEC-003).

The offsite copy is implemented. `infra/09-platform-ops/restic/offsite.sh`
copies the snapshots of both local repositories into one Cloudflare R2 Restic
repository, and `restic-offsite` is the only backup job with egress, on its own
`restic_offsite_net`. On 2026-10-20 the owner ruled that the R2 repository must
never pass 10 GB. `offsite.sh` refuses every upload that could take the stored
bytes past 8.5 GB (`max_bytes=8500000000`, raised from 7.5 GB by the owner on
2026-12-24), counts every stored file including
unused packs, fails closed when it cannot read the size, and allows the cap only
to be lowered (`BACKUP_OFFSITE_MAX_BYTES`). The bucket has a 30-day lock.

Drivers:

- Recovery must survive loss of the host.
- Restic and pgBackRest already encrypt client-side, so the remote site sees
  only ciphertext.
- Recovery must not depend on OpenBao, which is lost with the host.
- New credentials stay few, and the operation stays unattended.
- The remote copy must not be deletable by ransomware or mistake.
- The remote repository must never pass the owner's 10 GB ceiling.

### Sources

Size evidence was the `repository sizes` line of the `hyhome-backup.service`
journal (429 to 777 MiB, 2026-09-23 to 25). No runtime state is claimed.

- [PROD-AD-0004 Data architecture](../01.descriptions/0004-data-architecture.md)
- [POL-0021 Backup and restore](../../05.operations/02.policies/10.platform-and-backup/0021-backup-and-restore.md)
- [RUN-0021 Backup and restore](../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)
- [Offsite entrypoint](../../../infra/09-platform-ops/restic/offsite.sh)
- [POL-0085 OpenBao unseal method](../../05.operations/02.policies/04.security-and-secrets/0085-openbao.md#수동-shamir-unseal을-유지하는-이유)
- [Restic repositories](https://restic.readthedocs.io/en/stable/030_preparing_a_new_repo.html)

### Decision Scope

This decision covers the offsite copy of the local Restic and pgBackRest
repositories: the remote target, its size cap, its credentials and its egress
boundary. WAL-level remote RPO through `repo2-type=s3` is left to a new
decision.

## 검토한 기술 대안

Costs are order-of-magnitude list-price estimates from 2026-09-25.

| Option | Monthly cost | Host-loss coverage | Burden | New secrets |
| --- | --- | --- | --- | --- |
| (a) Second local disk or USB rotation | One-time disk | Weak unless the rotated disk is kept elsewhere | Manual rotation | None |
| (b) S3-compatible cloud | About $0 to $7 | Covered | Unattended timer | 1 to 2 keys |
| (c) SFTP or rest-server on a peer device | Peer device | Covered if remote | Peer maintenance and VPN | SSH key or account |
| (d) Defer | $0 | None | None | None |

### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| (a) Second local disk or USB rotation | One-time disk cost and no new secrets. | Weak host-loss coverage unless the rotated disk is kept elsewhere, and rotation is manual. | Rejected; the attached disk shares host incidents, and rotation lapses. |
| (b) S3-compatible cloud | About $0 to $7 monthly, covers host loss, and runs on an unattended timer; Cloudflare R2 has a free tier up to 10 GB, free egress and a bucket-scoped token. | Needs 1 to 2 keys; uploads stop at the cap until the owner prunes, a leaked BKP-002 plus R2 access exposes every secret, and the R2 account is a new single point of failure. | Selected as Cloudflare R2; Backblaze B2 was viable, while Wasabi (1 TB minimum billing) and S3 Glacier Instant Retrieval (retrieval fees on `check` and `prune`) were rejected for a small repository. |
| (c) SFTP or rest-server on a peer device | Covers host loss if the peer is remote. | Needs a peer device, peer maintenance and VPN, and an SSH key or account. | Rejected; depends on a peer's availability, trust and a new network path. |
| (d) Defer | No cost, burden or new secrets. | No host-loss coverage. | Rejected; leaves total loss on host loss. |

- (a) rejected: the attached disk shares host incidents, and rotation lapses.
- (c) rejected: depends on a peer's availability, trust and a new network path.
- (d) rejected: leaves total loss on host loss.
- (b) selected, Cloudflare R2: free tier up to 10 GB, free egress, a
  bucket-scoped token. Backblaze B2 was viable; Wasabi (1 TB minimum billing)
  and S3 Glacier Instant Retrieval (retrieval fees on `check` and `prune`)
  were rejected for a small repository.
- Trade-off: when the cap is reached, uploads stop until the owner prunes; the
  remote copy then ages.
- Trade-off: the remote copy carries all of `secrets/` and SEC-003 under
  BKP-002; a leaked BKP-002 plus R2 access exposes every secret, so BKP-002's
  offline storage matters more.
- Trade-off: the R2 account is a new single point of failure for the offsite
  copy.

## 선택과 근거

1. One remote Restic repository in a Cloudflare R2 bucket receives the state
   and host snapshots by `restic copy` after the local backup and `check`.
2. pgBackRest reaches the remote copy through its repository directory in the
   state set (day-level remote RPO). Since 2026-12-29 the set leaves the WAL segments
   of `mng` out after a backup that carries the WAL it needs. WAL-level remote RPO through
   `repo2-type=s3` needs a new decision.
3. The R2 repository never passes 10 GB. Every upload that could take the
   stored bytes past 8.5 GB is refused; the projection adds 5% for pack
   headers, index files and estimate error. The cap may be lowered, never
   raised, without a new decision. The owner lowered it from 9 GB to 7.5 GB on
   2026-11-25: space is reclaimed by removing unused packs and, when that is not
   enough, by an owner-approved trim of the oldest snapshots on both sides. The
   owner raised it to 8.5 GB on 2026-12-24, because uploads were refused and
   a prune on 2026-12-22 had freed nothing under the 30-day lock.
4. The bucket keeps a 30-day lock, and the host token is scoped to that bucket.
   The daily run never deletes; remote `forget-prune` is a separate,
   owner-run monthly procedure, `prune` is the owner-run removal of packs
   no snapshot uses, `repack` the owner-run rewriting of partly used packs within the
   room below the cap, and `trim` the owner-run removal of snapshots older than
   an approved date, run on the local repositories with the same date so the
   next copy does not upload them again (RUN-0021 8.5). Snapshot times are not upload times, so
   either can meet objects still under the lock.
5. R2 credentials live only as files under `secrets/backup/` (0600, injected
   as Docker Secrets) plus an offline copy; they are never stored in OpenBao.
6. Only `restic-offsite` has egress, on `restic_offsite_net`.

### Authority and Effect

Decided by the owner, @buenhyden; status `accepted`. The owner ruled the 10 GB
ceiling on 2026-10-20; no separate approval record is linked. Effective from
2026-11-06.

#### Supersession

This record replaces an earlier offsite ADR, deleted in the same change (WS-ADR-0007)
and retired before the P17 cutover. That ADR, decided by the owner on 2026-09-25, chose an S3-compatible cloud, Cloudflare
R2, over a second local or rotated disk, an SFTP or rest-server peer, and
deferral; placed one remote Restic repository in R2 filled by `restic copy`
after the local backup and `check`; loaded the pgBackRest repository directory
into the remote Restic (day-level remote RPO, no keys or egress on `mng-pg`);
required a bucket lock, a bucket-scoped token and a manual remote
`forget-prune`; and kept R2 credentials as files under `secrets/backup/`, not in
OpenBao. It sized the copy against a 5 GiB cap that "fits inside the free tier
(10 GB)". Every decision carries forward; the cap is now an enforced upload
limit under the owner's 10 GB ceiling, 9 GB at adoption, 7.5 GB from
2026-11-25 and 8.5 GB since 2026-12-24.

## 운영 영향 및 이관 대상

- Positive: host loss no longer loses every copy.
- Positive: the size cap keeps the copy inside the free tier and fails closed.

### Follow-up

On 2026-11-25 the owner directed a second in-place amendment:
the upload cap moved from 9 GB to 7.5 GB, and remote space is reclaimed by an
owner-run `prune` that deletes only packs no snapshot uses, because the 30-day
lock refused the remote `forget-prune`.

On 2026-12-24 the owner directed a third in-place amendment: the upload cap moved
from 7.5 GB to 8.5 GB. The 10 GB ceiling, the 5% projection and the 30-day lock
stay. The step leaves 1.5 GB below the ceiling and frees no space, so the remote
`forget-prune` of 2026-12-28 stays due.

On 2026-12-29 the owner kept the cap and directed a fourth in-place amendment: an
owner-run `repack`. The trim of that day freed almost nothing, because
2.1 GiB of unused data shares its packs with used data, which `prune` never rewrites, or
is still under the lock.

On the same day the owner directed a fifth in-place amendment: the state set leaves out the
WAL segments of `mng`, after a good backup, and the change log of the SeaweedFS filer. They were most of the daily
growth. A copy restores PostgreSQL to the end of a backup, not to a time between two.

If a cloud KMS is later chosen for OpenBao unseal
([POL-0085](../../05.operations/02.policies/04.security-and-secrets/0085-openbao.md#수동-shamir-unseal을-유지하는-이유)), decide whether it shares the R2
provider account.

#### Compliance

`offsite.sh`, `hyhome-backup.sh` and the Compose baseline tests enforce the cap,
the egress boundary and the no-delete daily run. POL-0021 control 1 records the
remote copy and its RPO; RUN-0021 holds the host-loss recovery order.
