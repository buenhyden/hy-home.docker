---
title: "OpenBao Unseal Method on 2.7"
version: "1.0.0"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-ADR-0025"
parent_ids:
- "PROD-AD-0003"
created: "2026-12-22"
---

# PROD-ADR-0025: OpenBao Unseal Method on 2.7

## 개발 맥락과 제약

### Problem and Drivers

The previous unseal decision kept manual Shamir unseal and named the OpenBao
2.7 upgrade as a trigger for a new decision, because 2.7 moves seal methods out
of the binary. HOME has run the 2.7 series since the 2026-10-22 window, so the
trigger is met.

Observed on 2026-12-22:

- The server is a single-node Raft on the image pinned by
  [Compose](../../../infra/03-security/openbao/docker-compose.yml). It reports
  seal type `shamir`, 3 shares and a threshold of 2. `BAO_LOCAL_CONFIG` has no
  `seal` stanza. The upgrade did not change the seal.
- The first 2.7 release removed the `pkcs11`, `alicloudkms`, `awskms`,
  `azurekeyvault`, `gcpckms` and `ocikms` seals from the binary; each now needs
  an external KMS plugin. The separate HSM distribution ended.
- `static`, `transit` and `kmip` remain built in.
- Shamir is still the default when no `seal` stanza exists, so the current
  method needs no plugin.

Drivers:

- Whether the service must return after a reboot without the owner. It cannot
  today: the owner unseals, and the Agent needs a new single-use SecretID
  because it deletes the file after reading it.
- Unseal material on the same host makes auto-unseal a convenience, not a
  security boundary.
- A new external dependency must not block the recovery path.
- A seal transition is hard to reverse: the shares become recovery keys, which
  cannot unseal.

#### Sources

- Parent: [PROD-AD-0003 Security Architecture](../01.descriptions/0003-security-architecture.md)
- [PROD-ADR-0013 OpenBao as secrets manager](0013-openbao-as-secrets-manager.md)
- [OpenBao seal configuration](https://openbao.org/docs/configuration/seal/),
  [Static Key seal](https://openbao.org/docs/configuration/seal/static/),
  [Transit seal](https://openbao.org/docs/configuration/seal/transit/) and
  [2.7 release notes](https://openbao.org/community/release-notes/2-7-0/),
  read 2026-12-22

### Decision Scope

The unseal method of the single-node OpenBao server. Share custody and its open
exception belong to the
[OpenBao policy](../../05.operations/02.policies/04.security-and-secrets/0085-openbao.md),
and the unseal and SecretID procedures to the
[OpenBao runbook](../../05.operations/03.runbooks/04.security-and-secrets/0085-openbao.md).

## 검토한 기술 대안

### Considered Options

| Option | Reboot without the owner | Key location | Needs on 2.7 |
| --- | --- | --- | --- |
| (a) Keep manual Shamir | No | Host file SEC-003 | Nothing |
| (b) Transit on a second OpenBao | Unseal only | Another device | Built in; a second server, network path and token |
| (c) Cloud KMS | Unseal only | Cloud KMS | External plugin, cloud account, egress |
| (d) Static Key on the same host | Unseal only | Host file mounted into the container | Built in; seal transition |
| (e) PKCS#11 or KMIP | Unseal only | HSM or key server | Plugin for PKCS#11; a device or server HOME does not have |

"Unseal only" means that the owner must still deliver the Agent SecretID.

### Trade-offs

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| (a) Keep manual Shamir | No change and no new dependency; the seal key is not in the container. | The owner is needed at every reboot, and all three shares sit in one file. | Chosen |
| (b) Transit | The key is outside this host. | The second server has its own unseal problem, and this server cannot start while it is down. | Rejected: a new availability dependency costs more than it gives at this scale. |
| (c) Cloud KMS | The key is outside the host, with KMS audit logs. | No start without internet or KMS; credentials on the host; on 2.7 also a plugin to pin and update. | Rejected: as (b), and 2.7 raises the cost. |
| (d) Static Key | No external dependency. | The key is mounted into the container; a snapshot and key in one backup open the store. OpenBao recommends it only where another source of trust exists. | Rejected: more key exposure and no security gain. |
| (e) PKCS#11 or KMIP | The key can stay in hardware. | HOME has no such device; a software token is no better than (d). | Rejected: no device to use. |

## 선택과 근거

### Chosen Option

**(a) Keep manual Shamir unseal**, with 3 shares and a threshold of 2.

- Auto-unseal alone does not give an unattended reboot, because the owner must
  still issue the SecretID.
- The 2.7 plugin change does not touch Shamir. It only makes option (c) more
  expensive than it was.

A version upgrade alone no longer reopens this decision. Whichever of these
comes first does:

- An unplanned reboot or power outage leaves OpenBao sealed for over 24 hours
  while the owner is unavailable.
- hy-home.k8s or another service comes to require OpenBao immediately after
  boot.
- [PROD-ADR-0018](0018-offsite-backup-target-and-size-cap.md) moves to an
  offsite provider that offers a KMS.
- An OpenBao release removes or deprecates Shamir unseal.

### Authority and Effect

Decided by the owner, @buenhyden, on 2026-12-22; status `accepted`. Effective
from 2026-12-22.

#### Supersession

This record replaces the 2026-09-25 unseal decision, which is deleted in the
same change. That decision deferred auto-unseal and kept manual Shamir unseal
for the same reasons, after a comparison made on the 2.6 series, where the
cloud KMS seals were still built in. Its reasons and remaining triggers are
carried above. The share custody history it held, including the owner's
2026-10-14 choice to keep the shares on the host and in the host backup without
a rekey, is kept in the OpenBao policy.

## 운영 영향 및 이관 대상

### Impacts

No runtime change. The cold start order stays: OpenBao starts sealed, the owner
enters two shares, signs in through OIDC and delivers a new SecretID to the
Agent.

### Follow-up

A later seal transition needs a new decision, a protected Raft snapshot, an
isolated recovery rehearsal and updates to the generate-root and break-glass
procedures, the SEC-003 description and the OpenBao backup row together.
