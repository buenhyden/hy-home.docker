---
title: "OpenBao Native TLS Trust"
version: 0.2.0
type: sdlc/spec
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-17"
layer: specs
artifact_id: "SPEC-0003"
parent_ids:
- "REQ-0003"
- "PROD-ADR-0024"
created: "2026-12-17"
---

# OpenBao Native TLS Trust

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

[REQ-0003](../../01.requirements/0003-security.md) carries an open obligation:
one coherent native TLS endpoint and CA contract for the OpenBao server, its
Agent, metrics, operational clients and the gateway backend, with bootstrap
trust and the server key provisioned independently of the store. PROD-ADR-0024
chose how: one shared root, three named trust paths, an offline issuance
script, look-ahead expiry checks and two alerts. This Spec implements that
decision and runs the final verification battery under it. It does not
re-decide it, except for the start-check amendment the owner decided on 2026-12-17 (D-H1).

Today no repository script issues the server certificate, host preflight tests
only "not already expired", and nothing warns before expiry.

Observed state (owner read, 2026-12-17; no key material): the current server
certificate expires `2027-01-10 17:14:12 GMT` with SAN `DNS:openbao` and
`IP:127.0.0.1`, and the shared root expires 2036-09-16. The server certificate
is therefore already inside the 30-day look-ahead, so a rotation must happen
before 2027-01-10 and the live window (W7) is urgent. The owner chose a separate early rotation window (D-URG = A).

##### Consumers

- @buenhyden, who approves the change, runs the issuance script and the
  maintenance windows, and judges the criteria.
- The window helpers (`owner-window.sh`, `window-run.sh`,
  `check-tls-material.sh`) and the observability stack (Gatus, Prometheus).
- POL-0085 and RUN-0105, which receive the promoted contract.

#### Scope

##### In Scope

1. An offline issuance script under `infra/03-security/openbao/scripts/`, run
   by the owner on the HOME host outside every container with no call to
   OpenBao. It issues `server.pem` and `server-key.pem` from the shared root
   (`ca.pem` is its public certificate; the root key stays in host `secrets/`
   and the host backup as POL-0085 records): validity one year, SAN
   `DNS:openbao` and `IP:127.0.0.1`, extended key usage serverAuth. It uses a
   random serial (`-set_serial`, no `.srl` file written into `secrets/`), never
   takes a passphrase on a command line, never prints key material, stages the
   new files, keeps the previous `server.pem` and `server-key.pem` as staged
   rollback copies (never printed), and sets owner and mode so uid 100 and gid
   1000 can read the key, matching the native-user-read probe of
   `check-tls-material.sh`.
2. Look-ahead in host preflight: `check-tls-material.sh` fails when the server
   certificate expires within 30 days or the root within 180 days. Its callers
   are `window-run.sh` (W0) and the RUN-0105 preflight step;
   `owner-window.sh preflight` does not call it. A rotation window runs it
   against the staged new material, not the expiring mounted one.
3. The start check stays existence-only (owner decision D-H1 = A); the look-ahead lives in host preflight and the alerts, and PROD-ADR-0024 is amended to say so.
4. Alerts: the server certificate from the Gatus certificate-expiry series (a
   `[CERTIFICATE_EXPIRATION]` condition added to the OpenBao endpoint in
   `config.oidc.yaml`, the deployed file, with `config.yaml` kept in parity),
   and the root from a new root-expiry metric, plus an absence or staleness
   alert for that metric.
5. The root-expiry metric writer. Owner decision 2026-12-17: it is the
   existing backup metric write (`hyhome-backup.sh`, daily, into the
   node-exporter textfile directory). It reads one named root file (`ca.pem`;
   it is identical to `secrets/certs/rootCA.pem` today), writes its own `.prom`
   file with a series name used nowhere else, writes outside the success-only
   block, and never fails the backup or changes its status.
6. Gatus trust for the OpenBao endpoint. Owner decision 2026-12-17: keep the
   merged trust file. Reasons: it is the working state; a single-label name such
   as `openbao` cannot be issued a public-CA certificate, so the public bundle
   cannot vouch for it; and the only alternative (pinning the root) would have
   meant a process-wide bundle, because `gatus/docker-entrypoint.sh` builds one
   `SSL_CERT_FILE` for the whole process. The decision is recorded and the
   configuration is kept in parity.
7. A defined tampered-HMAC audit check (W6): on a copy of an audit record, via
   `sys/audit-hash`, with no live audit mutation and no disabling or truncating
   of the audit device. Its token is created in the window and revoked in it.
8. The final verification battery under the contract: the gateway, loopback CLI
   and in-network paths; the name `openbao` on the loopback CLI path
   (`BAO_TLS_SERVER_NAME`) plus an explicit probe of the `IP:127.0.0.1` SAN;
   and the REQ-0003 items, mapped in the table below.
9. Rotation and battery windows, ordered against SPEC-0001 as stated in the
   Plan.
10. Promotion on acceptance: contract rules to POL-0085, whose Agent metrics
    exception already exists and is verified and updated in place, and the
    issuance, rotation, verification steps and the yearly exception review to
    RUN-0105.

##### Out of Scope

- Changing the unseal method, the custody of shares or of the root key, or the
  gateway's public certificate.
- A dedicated OpenBao CA, a CA service, mTLS, or TLS on the Agent metrics
  listener.
- The root rollover before 2036-09-16 and the pinned-root hash it would change.
- The External Secrets endpoint and trust, configured outside this repository.
- Consumer expansion onto the store (P06), blocked until SPEC-0001 and this
  Spec both pass.
- Authority. This Spec grants no approval. Applying material needs the owner's
  approval per window; an agent never unseals, holds a share, reads the root
  key or prints a secret value.

#### Behavior Contract

##### Inputs and Outputs

Inputs: the shared root certificate and, for issuance only, its key from its
recorded custody on the HOME host; the material directory
`${DEFAULT_SECURITY_DIR}/openbao/tls/`; the current server, Agent, Traefik,
Prometheus and Gatus configuration.

Outputs: the issuance script and its test; the extended
`check-tls-material.sh`; the start-check amendment (D-H1 = A); the root-expiry writer and
the alert rules; the W6 procedure; Task evidence of the windows and the
battery; promoted POL-0085 and RUN-0105 text.

Window invariants imported from SPEC-0001: stop the backup timer for the
window, take no backup while the server is sealed, fence writers, keep the Raft
identity and cluster ID, and revoke every root token created in the window.

The trust contract the battery checks (from PROD-ADR-0024):

| Path | Client | Endpoint and server name | Trust anchor |
| --- | --- | --- | --- |
| Gateway | Host helpers (`check-token`, `protected-*.py`); Traefik backend | `openbao.hy.home.arpa:443` pinned to the root SHA-256; `openbao-tls` transport with name `openbao` | Shared root |
| Loopback CLI | `bao_as` steps and the backup snapshot, inside the server container | `https://127.0.0.1:8200`, verified name `openbao` (`BAO_TLS_SERVER_NAME`); IP SAN probed separately | Shared root |
| In-network | Agent, Prometheus, Gatus | `https://openbao:8200`, server name `openbao` | Shared root; Gatus through its merged trust file |

##### Failure Behavior

- The issuance script exits non-zero without touching the live material
  directory when the root, its key or the output location is unusable, when a
  post-issue check (SAN, EKU, validity, key match, readable mode) fails, or on
  a tool error; it prints only check names, never a certificate body, hash or
  key.
- Host preflight fails closed at server under 30 days or root under 180 days.
  The start check stays existence-only, so an unplanned restart never depends on a date check.
- The root-metric writer failing or the root file being unreadable never fails
  or changes the backup status; the absence alert shows it instead.
- A battery path that does not verify, a REQ-0003 item without a passing
  check, or a tamper that is not detected is a FAIL and returns to the earliest
  owner.
- A window stops at the first failed step and never continues past a sealed
  server the owner has not unsealed. Rollback restores the kept previous
  material and recreates the services.
- No step prints, logs or commits private key material or a share.

REQ-0003 item to criterion mapping (items from REQ-0003 line 190 that no
SPEC-0001 criterion owns; decided D-H2 = A: this Spec owns all of them):

| REQ-0003 item | Criterion | Probe (testable) |
| --- | --- | --- |
| Wrong CA rejected | AC-0008 | A client pinned to a different CA fails to verify the endpoint on each path |
| Wrong SAN rejected | AC-0008 | A probe with a name outside `DNS:openbao` and `IP:127.0.0.1` fails verification |
| Expiry and denial | AC-0002, AC-0008 | Look-ahead tests on fixtures; a probe against an expired fixture is refused |
| Sealing | AC-0008 | Seal state observed, unseal by the owner, health restored |
| Audit failure | AC-0008 | Audit-device failure behavior observed without mutating or disabling the live device |
| Restricted snapshot-token issuance and renewal | AC-0008 | A restricted snapshot token is issued and renewed in the window and revoked after; SPEC-0001 criteria named in the Task where they already cover it |

#### Acceptance Criteria

##### Criteria

- **AC-0001**: The issuance script runs offline with no OpenBao call. Against a
  throwaway root it issues a one-year certificate with SAN exactly `DNS:openbao`
  and `IP:127.0.0.1` and EKU serverAuth, with a random serial, no `.srl` file
  and no passphrase on a command line; it keeps the previous material as staged
  copies, sets owner and mode so uid 100 and gid 1000 can read the key, never
  writes the root key anywhere and never prints key material.
- **AC-0002**: `check-tls-material.sh` fails for a server certificate expiring
  within 30 days and for a root expiring within 180 days, passes otherwise, and
  can be run against staged material.
- **AC-0003**: `start-server.sh` keeps its existence-only check with no date
  tool, a test shows an unplanned restart does not depend on a date check, and
  PROD-ADR-0024 states that the look-ahead is enforced by window preflight and
  the alerts.
- **AC-0004**: A server-certificate alert fires under 30 days from the Gatus
  series, a root alert fires under 180 days from the new metric, and an absence
  or staleness alert fires when the root metric is missing; the rules pass
  promtool tests, and the writer never fails or changes the backup status.
- **AC-0005**: The Gatus trust for the OpenBao endpoint is recorded as the kept
  merged trust file, and `config.oidc.yaml` and `config.yaml` agree.
- **AC-0006**: The tampered-HMAC check procedure is defined on a copy of an
  audit record through `sys/audit-hash`, mutates no live audit, creates its
  token in the window and revokes it there.
- **AC-0007**: In an owner-approved rotation window, preflight passes on the
  staged new material, the material is applied (server recreated, unsealed by
  the owner, `agent-restart` run, Traefik, Prometheus and Gatus recreated), and
  server, Agent and the OpenBao Gatus endpoint are healthy, before 2027-01-10.
- **AC-0008**: After the rotation, the three trust paths verify against the
  shared root with the expected name (including the name `openbao` on the
  loopback path and an explicit `IP:127.0.0.1` probe), every REQ-0003 item in
  the mapping table (wrong CA and SAN rejection, expiry and denial, sealing,
  audit failure, restricted snapshot-token issuance and renewal) has its own
  passing probe, and a fresh restore, unseal and audit
  check passes with a new restore-client attempt target and contract pin.
- **AC-0009**: The W6 tampered-HMAC check runs once and detects the tamper.
- **AC-0010**: On acceptance, POL-0085 holds the contract rules and its
  existing metrics exception is verified and updated in place, and RUN-0105
  holds the issuance, rotation, verification (staged-material preflight) steps
  and the yearly exception review, as in the Promotion Map.

##### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | The script issues the right certificate offline, leaks no key, keeps the previous material and sets readable modes | Throwaway root in a temp directory, script output, openssl inspection, file modes | Throwaway root only; the real root key is never read by the test | AC-0001 | Test result rows |
| CHK-0002 | Host preflight fails at server under 30 days or root under 180 days, and reads the staged material when given it | Generated certificates around both thresholds | Offline fixtures | AC-0002 | Test result rows |
| CHK-0003 | `start-server.sh` stays existence-only and the ADR states the amendment | The start script, a test with an expiring fixture, the ADR text | Offline fixtures; not a live restart | AC-0003 | Test result and review rows |
| CHK-0004 | Server-cert, root-expiry and root-absence alerts fire only at their conditions; the writer never changes backup status | promtool rule tests, writer test with a failing and a passing backup | Rule and script logic only; not live delivery | AC-0004 | Test result rows |
| CHK-0005 | The merged trust file is kept and both Gatus configs stay in parity | `config.oidc.yaml`, `config.yaml`, observability compose | Configuration only | AC-0005 | Review row |
| CHK-0006 | The tampered-HMAC procedure is defined on a copy and mutates no live audit | Procedure text, a dry run against a test audit record | Documented procedure; no live audit | AC-0006 | Review row and test result |
| CHK-0007 | The rotation window applied staged-checked material and the stack is healthy | Window output, container state, health | Live host; owner-run | AC-0007 | Observation rows |
| CHK-0008 | Every REQ-0003 item has a passing check; the three paths and the IP-SAN probe verify with fresh inputs | Battery output, REQ item mapping table | Live host; owner-run | AC-0008 | Observation rows |
| CHK-0009 | The tampered HMAC is detected | The W6 procedure | Live host; owner-run | AC-0009 | Observation row |
| CHK-0010 | Promotion text matches the Promotion Map | POL-0085 and RUN-0105 diff | Documentation only | AC-0010 | Review row |

Each criterion is accepted only by the owner's decision in the current Task.
The static documentation checks do not prove any runtime condition.

**Decided by the owner (2026-12-17, Source: user):** Gatus keeps the merged
trust file for the OpenBao endpoint (AC-0005); the root-expiry metric is
written by the existing backup metric write (AC-0004).

**Decided by the owner (2026-12-17, Source: user, "결정 1. A, 결정 2. A, 결정 3. A"):**

- **D-H1 = A.** `start-server.sh` keeps its existence-only check, because the
  owned image has no tool to read certificate dates offline and the script runs
  under `set -eu` from the checkout. The look-ahead lives only in the host-side
  window preflight (`check-tls-material.sh`) and in the alerts. No image
  change. PROD-ADR-0024 is amended in place to say so.
- **D-H2 = A.** This Spec owns every REQ-0003 final-verification item that no
  SPEC-0001 criterion owns (mapping table above, AC-0008).
- **D-URG = A.** The rotation is a separate, earlier window (W7), run before
  2026-12-31 because the server certificate expires 2027-01-10; the full
  battery window (W8) comes later. The rotation window may be combined with a
  SPEC-0001 window only by separate owner approval.

**Open questions:** none.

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
