---
title: "OpenBao Native TLS Trust Plan"
version: 0.2.0
type: sdlc/plan
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-17"
layer: specs
artifact_id: "SPEC-0003-PLAN-0001"
parent_ids:
- "SPEC-0003"
created: "2026-12-17"
---

# OpenBao Native TLS Trust Plan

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

##### Outcome

This Plan implements PROD-ADR-0024 for the criteria of [SPEC-0003](spec.md).
Code and test units: W1 (issuance script), W2 (host preflight), W3 (start
check stays existence-only, ADR amended), W4 (alerts and root writer), W5 (Gatus trust record), W6
(tampered-HMAC procedure). Live units: W7 (rotation window) and W8 (battery
window). W9 promotes. W1, W2, W4, W5 and W6 are independent of each other and
of every open question, and no question is open.

##### Constraints

- The material reaches the server, Agent, Traefik, Prometheus and Gatus as
  single-file bind mounts, so a replaced file reaches a running container only
  after it is recreated.
- Merging code changes is not inert. `start-server.sh` is bind-mounted from the
  checkout, and `hyhome-backup.service` runs `hyhome-backup.sh` from the
  checkout, so a change to either reaches HOME when the HOME checkout updates.
  The Plan gates deployment: the HOME checkout is updated only on the owner's
  approval, after the tests pass, and not while the backup timer is stopped for
  a window unless the window says so.
- The root-metric writer in `hyhome-backup.sh` writes outside the
  success-only block, must not fail or change the backup status, writes its
  own `.prom` file, and uses a series name no other file exports.
- The issuance script reads the shared root key from its recorded custody on the
  HOME host; tests use a throwaway root. No agent reads the real key,
  `secrets/` or `.env`.
- `check-tls-material.sh` prints only check names and runs on the host; its
  callers are `window-run.sh` (W0) and the RUN-0105 preflight step, not
  `owner-window.sh preflight`.
- The Gatus certificate series exists only for an endpoint with a
  `[CERTIFICATE_EXPIRATION]` condition, which the OpenBao endpoint lacks.
  `config.oidc.yaml` is the deployed file (observability compose); `config.yaml`
  is kept in parity.
- Ordering against SPEC-0001: this Plan's windows follow SPEC-0001's W3, W4 and
  W8 windows, or are agreed with the owner as separate; `window-run.sh` pins a
  `HEAD` (line 132), so each window starts from a re-pinned, reviewed HEAD. W8's
  fresh restore needs a new restore-client attempt target and contract pin;
  SPEC-0001 pinned attempt `-08`.
- Window invariants imported from SPEC-0001: stop the backup timer, no backup
  while sealed, fence writers, keep the Raft identity and cluster ID, and
  revoke every root token created in the window.
- The server certificate expires 2027-01-10; the rotation (W7) must land before
  then.

#### Dependencies

##### Prerequisites

- The owner's approval of this package.
- PROD-ADR-0024 as the source decision.
- Owner decisions of 2026-12-17: D-H1 = A, D-H2 = A, D-URG = A.
- For W7 and W8, a valid owner-attested custody record and the owner's
  per-window approval.

##### Shared Resources

- `infra/03-security/openbao/` scripts and compose, `infra/06-observability/`
  Gatus configuration, Prometheus rules and the textfile directory.
- POL-0085 and RUN-0105, the promotion targets.
- The Task [SPEC-0003-TSK-0001](01.tasks/tsk-0001-native-tls.md), the only
  place evidence is written.

#### Work Breakdown

##### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Offline issuance script and test against a throwaway root | None | SPEC-0003-TSK-0001 | New script and test under `infra/03-security/openbao/` | AC-0001 | CHK-0001 |
| W2 | Look-ahead in `check-tls-material.sh`, runnable on staged material | None | SPEC-0003-TSK-0001 | `check-tls-material.sh`, its test | AC-0002 | CHK-0002 |
| W3 | Start check stays existence-only; PROD-ADR-0024 amended in place | None | SPEC-0003-TSK-0001 | PROD-ADR-0024, a `start-server.sh` test | AC-0003 | CHK-0003 |
| W4 | Server-cert, root-expiry and absence alerts; root writer in `hyhome-backup.sh` | None | SPEC-0003-TSK-0001 | Gatus configs, Prometheus rules and rule test, `hyhome-backup.sh` | AC-0004 | CHK-0004 |
| W5 | Gatus trust kept and recorded; both configs in parity | None | SPEC-0003-TSK-0001 | `config.oidc.yaml`, `config.yaml` | AC-0005 | CHK-0005 |
| W6 | Tampered-HMAC procedure on a copy via `sys/audit-hash` | None | SPEC-0003-TSK-0001 | Procedure text and its test inputs | AC-0006 | CHK-0006 |
| W7 | Rotation window: issue, staged-material preflight, apply, health | W1, W2 | SPEC-0003-TSK-0001 | Live host under the owner's approval; Task evidence only | AC-0007 | CHK-0007 |
| W8 | Battery window: three paths, IP-SAN probe, REQ-0003 items, fresh restore, W6 check | W3, W4, W5, W6, W7 | SPEC-0003-TSK-0001 | Live host under the owner's approval; Task evidence only | AC-0008, AC-0009 | CHK-0008, CHK-0009 |
| W9 | POL-0085 contract, RUN-0105 steps, Gatus decision and exception review | W8 | SPEC-0003-TSK-0001 | POL-0085, RUN-0105 | AC-0010 | CHK-0010 |

##### Dependency Edges

**W1: issuance script.**

- Offline, no OpenBao call, no network. Reads the root and its key from paths
  given as arguments; random `-set_serial`; no `.srl` in `secrets/`; no
  passphrase on argv.
- Writes `server.pem` and `server-key.pem` to a staging directory with owner and
  mode that uid 100 and gid 1000 can read (the native-user-read probe), keeps
  the previous pair as staged rollback copies, and moves new files only after
  its post-issue check passes. Output is check names only.
- Stop: any failed check leaves the live material directory untouched.

**W2: host preflight look-ahead.**

- Replace the `-checkend 0` calls with 30-day (server) and 180-day (root)
  thresholds; the script accepts the staged directory as its material path.
- Stop: a rotation window runs it against the staged new material, not the
  expiring mounted one, and does not proceed on a failure.

**W3: start check.**

- Owner decision D-H1 = A: no image change; `start-server.sh` keeps its
  existence-only check because the owned image cannot read certificate dates
  offline. The ADR is amended in place; a test shows an expiring fixture does
  not stop the start check.

**W4: alerts.**

- Add `[CERTIFICATE_EXPIRATION] > 720h` to the OpenBao endpoint in
  `config.oidc.yaml` and `config.yaml`, and a Prometheus rule on the series
  under 30 days.
- The backup script writes the root `notAfter` from `ca.pem` into its own `.prom`
  file outside the success-only block; a rule fires under 180 days, and an
  absence or staleness rule fires when the series is missing or old. The
  writer's failure is swallowed and cannot change backup status.
- Deployment of the script change reaches HOME with the checkout and is gated
  by the owner (see Constraints).

**W5: Gatus trust.**

- Owner decision 2026-12-17: keep the merged trust file. Record it and confirm
  that both configs agree; make no trust change.

**W6: tampered-HMAC procedure.**

- Define the check on a copy of an audit record with `sys/audit-hash`: no live
  audit mutation, no disabling or truncating the audit device. The required
  token is created in the window and revoked in it.

**W7: rotation window.**

- Not started until W1 and W2 are merged and the owner approves the window.
- Steps: issue on the host to the staging directory; run
  `check-tls-material.sh` on the staged material; replace the files; recreate
  the server; the owner unseals by hand; `agent-restart`; recreate Traefik,
  Prometheus and Gatus; confirm health. Invariants imported from SPEC-0001
  apply. The window may reuse SPEC-0001's procedures where they fit.
- Owner decision D-URG = A: a rotation-only window before 2026-12-31 (expiry
  2027-01-10) that needs only W1, W2 and SPEC-0001's window invariants, not
  W3 to W6. It may be combined with a SPEC-0001 window only by separate owner
  approval.
- Stop: a failed step returns to the earliest failing unit. Rollback restores
  the kept previous material, recreates the services, and the owner unseals.

**W8: battery window.**

- Gateway path (`check-token`), loopback CLI path (verified name `openbao`) plus
  an explicit `IP:127.0.0.1` probe, in-network path, negative probes for a wrong
  CA and a wrong SAN, and every REQ-0003 item per D-H2 = A (wrong CA and SAN rejection, expiry and
  denial, sealing, audit failure, restricted snapshot-token issuance and
  renewal) with SPEC-0001 criteria named where they already cover an item.
- A fresh restore, unseal and audit check with a new restore-client attempt
  target and contract pin, and the W6 tamper check once.

**W9: promotion.**

- POL-0085: the contract rules, and the Agent metrics exception that already
  exists is verified and updated in place, not added. RUN-0105: issuance,
  rotation, verification steps, the staged-material preflight and the yearly
  review of the metrics exception at each server certificate rotation. Receipts
  go to the Task.

#### Verification Plan

##### Selected Checks

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | The script issues the right certificate offline, leaks no key, keeps the previous material and sets readable modes | Throwaway root in a temp directory, script output, openssl inspection, file modes | Throwaway root only; the real root key is never read by the test | W1 | Test result rows |
| CHK-0002 | Host preflight fails at server under 30 days or root under 180 days, and reads the staged material when given it | Generated certificates around both thresholds | Offline fixtures | W2 | Test result rows |
| CHK-0003 | `start-server.sh` stays existence-only and the ADR states the amendment | The start script, a test with an expiring fixture, the ADR text | Offline fixtures; not a live restart | W3 | Test result and review rows |
| CHK-0004 | Server-cert, root-expiry and root-absence alerts fire only at their conditions; the writer never changes backup status | promtool rule tests, writer test with a failing and a passing backup | Rule and script logic only; not live delivery | W4 | Test result rows |
| CHK-0005 | The merged trust file is kept and both Gatus configs stay in parity | `config.oidc.yaml`, `config.yaml`, observability compose | Configuration only | W5 | Review row |
| CHK-0006 | The tampered-HMAC procedure is defined on a copy and mutates no live audit | Procedure text, a dry run against a test audit record | Documented procedure; no live audit | W6 | Review row and test result |
| CHK-0007 | The rotation window applied staged-checked material and the stack is healthy | Window output, container state, health | Live host; owner-run | W7 | Observation rows |
| CHK-0008 | Every REQ-0003 item has a passing check; the three paths and the IP-SAN probe verify with fresh inputs | Battery output, REQ item mapping table | Live host; owner-run | W8 | Observation rows |
| CHK-0009 | The tampered HMAC is detected | The W6 procedure | Live host; owner-run | W8 | Observation row |
| CHK-0010 | Promotion text matches the Promotion Map | POL-0085 and RUN-0105 diff | Documentation only | W9 | Review row |

##### Evidence Plan

Evidence goes to the Task with an honest result from the Registry result
domain. W1, W2, W4 run in this repository's checks and are `automated`; W7 and
W8 are owner-run `observation`; W5, W6 and W9 are `review`, W3 `automated` plus `review`. Merging W3 or W4 can change HOME through the checkout, so
the deployment gate above applies before any of it counts as applied.

#### Promotion Map

##### Durable Owners

On acceptance: POL-0085 holds the contract rules (single shared root, three
trust paths, thresholds, no mTLS now), the Gatus trust decision (merged trust
file kept) and the Agent metrics exception already recorded there, verified and
updated in place. RUN-0105 holds the issuance, rotation (staged-material
preflight first) and verification steps as one work unit, and the yearly review
of the metrics exception.

##### Consumer Updates

- POL-0085 and RUN-0105: updated in W9, with receipts in
  [SPEC-0003-TSK-0001](01.tasks/tsk-0001-native-tls.md).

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
