---
title: "OpenBao Native TLS Trust Task"
version: 0.9.0
type: sdlc/task
status: completed
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-21"
layer: specs
artifact_id: "SPEC-0003-TSK-0001"
parent_ids:
- "SPEC-0003-PLAN-0001"
created: "2026-12-17"
---

# OpenBao Native TLS Trust Task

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

This Task executes and records the work units W1 to W9 of
[SPEC-0003-PLAN-0001](../plan.md) for the criteria AC-0001 to AC-0010 of
[SPEC-0003](../spec.md). It is the only place execution state and evidence for
the package are written.

##### Inputs and Authority

###### Package Approval
<!-- core-payload-level:4 -->

Source: user. @buenhyden approved SPEC-0003 and SPEC-0003-PLAN-0001 on
2026-12-17 ("진행 승인"), after the package merged in PR #1743, so both
parents are `approved` and this Task became `ready`. The same answer approved
starting W1 and W2. The approval covers the package, not any live window: W7
and W8 each need their own window approval.

###### Work Start
<!-- core-payload-level:4 -->

Source: user. The package approval of 2026-12-17 ("진행 승인") started W1
and W2, so this Task is `in-progress`. On 2026-12-17 the owner asked to review
and continue the next items ("기존의 작업들의 진행 현황을 정리한다. 그리고, 다음
할 일들을 검토하여 진행한다."), which started W3 to W6, and approved merging
the W3 to W5 change with the Prometheus rule reload and the Gatus recreation.

#### Execution Log

##### Work Performed

- W1 (AC-0001): `infra/03-security/openbao/scripts/issue-server-cert.sh`.
  `issue` writes a new P-256 key and a 365-day certificate (SAN
  `DNS:openbao`, `IP:127.0.0.1`, EKU serverAuth, random serial, no `.srl`)
  into a staging directory with a copy of `ca.pem` and rollback copies of the
  live pair; it refuses an encrypted root key and a root that is not the live
  `ca.pem`. `install-staged` re-verifies the staged set without the root key,
  checks the rollback copies still equal the live files and replaces the pair.
  A second subcommand replaces the Plan's single-run install so the rotation
  window can run preflight on staged material first (review finding H4; an
  implementation detail within AC-0001, not an owner decision). After the
  independent security review, `install-staged` writes only through fresh
  `mktemp` names, refuses a material or staging parent directory writable by
  group or others, restores both files from the rollback copies on any failure
  after the first replacement (or reports `rollback-failed`), and `issue`
  removes its staging directory on failure. Output is check names only.
- Merging W2 makes `window-run.sh` step W0 fail on the live material until the
  rotation lands, because the live server certificate (2027-01-10) is inside
  30 days. This is the intended fail-closed result: the W7 rotation runs the
  preflight against the staged set, not through `window-run.sh` W0.
- W2 (AC-0002): `check-tls-material.sh` fails at a server certificate under 30
  days (`-checkend 2592000`) or a root under 180 days (`-checkend 15552000`);
  it already takes any absolute material directory, so it runs on staging.
  Test fixtures that issued one-day certificates now issue 400-day ones.
- W3 (AC-0003): `start-server.sh` is unchanged and keeps its existence-only
  check; a contract test refuses any date tool in it, and PROD-ADR-0024 1.1.0
  states the look-ahead lives in window preflight and the alerts.
- W4 (AC-0004): three rules in `alert_rules.openbao.yml`:
  `OpenBaoServerCertificateExpiringSoon` (Gatus
  `gatus_results_certificate_expiration_seconds{key="security_openbao"}` under
  30 days), `OpenBaoRootCertificateExpiringSoon`
  (`hyhome_openbao_root_not_after_seconds` under 180 days) and
  `OpenBaoRootExpiryMetricMissing` (series absent or the textfile older than two
  days, held 6 hours). `hyhome-backup.sh` writes the root `notAfter` of the
  `ca.pem` the running server mounts to `hyhome_openbao_root.prom` on every run,
  before the success-only block and without touching the backup status.
- W5 (AC-0005): the merged trust file is kept (owner decision 1-A); both Gatus
  configs gain the same `[CERTIFICATE_EXPIRATION] > 720h` condition on the
  OpenBao endpoint and otherwise agree (endpoint lists compared by reading).
- Review of the W3 to W5 change: the writer no longer turns an unreadable root
  or empty date into today's date (a false expired-root alert); the writer is
  now tested by running it with stub tools; promtool covers the staleness
  branch and a fresh series. Accepted consequences recorded for W9: within 30
  days of expiry the Gatus OpenBao endpoint reports failure, which also raises
  `GatusEndpointFailing` (the gateway certificate endpoint already behaves the
  same way); `OpenBaoRootExpiryMetricMissing` can fire once after deployment
  until the writer first runs, so the writer is run once at deployment. W3's
  test is a regression guard: `start-server.sh` has no date logic to test with
  an expiring fixture.
- W6 (AC-0006): `infra/03-security/openbao/scripts/audit-hmac-check.sh`
  compares one HMAC field of a copied audit record with the value
  `sys/audit-hash` computes; the expected hash arrives on stdin and the output
  is only `AUDIT_HMAC MATCH`, `MISMATCH` or `FAIL check=...`. The procedure,
  run by the owner in the W8 window in its clean bash with a token that may
  call `sys/audit-hash` (created in the window and revoked in it):
  1. Create a 10-minute token and keep its token and accessor in shell
     variables only: `bao token create -ttl=10m -policy=default -format=json`,
     then `jq -r .auth.client_token` and `.auth.accessor`.
  2. Use it once: `BAO_TOKEN=<that token> bao token lookup-self >/dev/null`.
  3. Copy the newest `auth/token/lookup-self` response record into a private
     directory (`mktemp -d`, mode 0700): read `audit.json` with `sudo tail`,
     keep one line with `jq -c 'select(.type=="response" and
     .request.path=="auth/token/lookup-self")' | tail -1`. The live file is
     only read.
  4. Positive: `bao write -field=hash sys/audit-hash/p01-file input=<accessor>`
     piped into `audit-hmac-check.sh <copy> .auth.accessor` prints `MATCH`.
  5. Tamper the copy only: a second copy with the last hex digit of
     `.auth.accessor` changed (jq), the same pipe prints `MISMATCH` (exit 1).
  6. Revoke the token, unset the variables and remove both copies
     (`shred -u`). The audit device is never disabled or truncated.
- W8 timing, Source: user. On 2026-12-17 @buenhyden chose to "run SPEC-0003
  W8 combined with SPEC-0001 W3 in one window after W1 (A)". W8's probes run in
  that window before the root is revoked, and SPEC-0001's accepted `-08`
  restore is W8's fresh restore, so the Plan's new restore-client attempt is not
  needed. The window opens only after SPEC-0001 W1 and needs its own approval.
- W8 preparation, 2026-12-21: `native-tls-probes.sh` (`tls`, `audit-failure`) and
  the `owner-window.sh` steps `snapshot-probe` and `hmac-probe` cover the
  REQ-0003 items of AC-0008 and the check of AC-0009; sealing, unseal by the
  owner and the fresh restore are SPEC-0001 W3a's. Rehearsal, not evidence for
  either criterion: `tls` passed 12 probes against the live server with
  unauthenticated requests only, and `audit-failure`, `snapshot-probe` and
  `hmac-probe` passed on scratch servers without a network. E08 and E09 stay
  `NOT_RUN` until the approved window.
- W8 (AC-0008, AC-0009): done on 2026-12-21 in the combined window that
  SPEC-0001-TSK-0001 records, owner-run at commit `cd5f6cf`. The driver ended with
  `probes failed: none`, which it prints only when `tls`, `audit-failure`,
  `snapshot-probe` and `hmac-probe` all exit 0. Sealing, unseal by two owner
  shares and the fresh restore are that window's accepted attempt `-08`.
- W7 (AC-0007), owner-run on 2026-12-17 from 09:2x KST, Source: user (window
  approval in this conversation, "지금 실시해도 되는가?" after the procedure
  was presented; results pasted by the owner). Backup timer stopped; `issue`
  staged `TLS_ISSUE PASS mode=staged`; staged preflight `TLS_MATERIAL PASS`;
  `install-staged` `TLS_ISSUE PASS mode=installed`; server recreated and
  unsealed with two shares (`Sealed false`, Cluster ID unchanged
  `51fbfa38-…`, active since 2026-12-17T00:29:57Z); `agent-restart`
  `issue rc=0`, Agent healthy; Traefik, Prometheus and Gatus recreated and
  healthy; live material `TLS_MATERIAL PASS` with the new certificate valid to
  2027-12-17 00:28:05 UTC, SAN `DNS:openbao`, `IP:127.0.0.1`; backup timer
  re-enabled. The agent then saw `up{job="openbao"}` and
  `up{job="openbao-agent"}` at 1, no firing OpenBao alert, and Gatus OpenBao
  checks `success=true`. The staged directory keeps the rollback copies until
  the next daily backup succeeds. `window-run.sh` W0 passes on the live
  material again. The owner removed the staged directory on 2026-12-17, before
  that backup. The daily backup does not include the OpenBao TLS directory, so
  waiting for it protected nothing; a lost server certificate is issued again
  from the root CA with `issue-server-cert.sh`. The new certificate also served
  after the unplanned restart of 2026-12-20, once the owner unsealed the server
  on 2026-12-21. Recreating Prometheus with plain `docker compose` in W7 dropped
  the generated observation selection, and `ObservationSelectionMissing` fired
  from 2026-12-17T00:38Z. It was restored on 2026-12-21 with the owner's approval
  through `compose-start.py up` for the HOME selection (`STARTED`; Prometheus
  was the only running container replaced; the alert cleared). A later window
  that recreates Prometheus uses that command.

###### Lifecycle Events
<!-- core-payload-level:4 -->

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0003 | draft | approved | #package-approval |
| SPEC-0003-PLAN-0001 | draft | approved | #package-approval |
| SPEC-0003-TSK-0001 | draft | ready | #package-approval |
| SPEC-0003-TSK-0001 | ready | in-progress | #work-start |
| SPEC-0003-TSK-0001 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

Source: user, 2026-12-17 ("결정 1.A, 결정 2.A"). Decision 1: Gatus keeps the
merged trust file for the OpenBao endpoint. Decision 2: the root-expiry metric
is written by the existing backup metric write.

Source: user, 2026-12-17 ("결정 1. A, 결정 2. A, 결정 3. A"). D-H1 = A:
`start-server.sh` keeps its existence-only check, the look-ahead lives in
host preflight and the alerts, and PROD-ADR-0024 is amended in place. D-H2 = A:
this Spec owns every REQ-0003 verification item that no SPEC-0001 criterion
owns. D-URG = A: a rotation-only window before 2026-12-31 (the server
certificate expires 2027-01-10), the full battery window later.

No owner decision is open.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001 | W1 | automated | Issuance script against a throwaway root | Python 3.12 unittest, OpenSSL 3.0 | `python -m unittest tests.validation.test_openbao_tls_issuance` on branch `feat/spec-0003-w1-w2` | 0 | PASS | This Task, 11 cases: contract certificate, no key output, no `.srl`, rollback equal, modes, random serial, refusals leave live untouched, staging cleanup, writable directories refused, changed CA and tampered set refused, no write through a planted name, install-staged; the three review cases fail on the pre-review script | true | - |
| E02 | AC-0002 | W2 | automated | Host preflight at the 30 and 180 day thresholds, staged material | Python 3.12 unittest | `python -m unittest tests.validation.test_openbao_tls_material` on branch `feat/spec-0003-w1-w2` | 0 | PASS | This Task, 30 tests (5 skipped); the threshold case fails on the old script; the Docker-gated rehearsal cases are NOT_RUN here | true | - |
| E03 | AC-0003 | W3 | automated | Start check stays existence-only; ADR amended | Python 3.12 unittest on branch `feat/spec-0003-w3-w5` | `python -m unittest tests.validation.test_openbao_tls_material.NativeTlsContractTests` | 0 | PASS | This Task, `test_start_check_stays_existence_only`; PROD-ADR-0024 1.1.0 item 1 | true | - |
| E04 | AC-0004 | W4 | automated | Alert rules, absence rule and root writer | Cached promtool image `5ce7540c`; Python 3.12 unittest; branch `feat/spec-0003-w3-w5` | `promtool test rules` on `tests/validation/fixtures/openbao-agent-alerts.test.yml` (through `tests.validation.test_openbao_agent_contract`); `NativeTlsContractTests` writer tests | 0 | PASS | This Task, promtool SUCCESS including staleness and fresh cases; the writer writes the synthetic root expiry and, with no container, an unreadable path or a failing openssl, writes nothing and keeps the status; the failure cases fail on the pre-review writer | true | - |
| E05 | AC-0005 | W5 | review | Merged trust file kept; both Gatus configs in parity | Python 3.12 unittest | `test_both_gatus_configs_alert_on_the_openbao_certificate`, `tests.validation.test_gatus_oidc` | 0 | PASS | This Task, both configs carry the condition; no trust change | true | - |
| E06 | AC-0006 | W6 | review | Tampered-HMAC procedure on a copy | Python 3.12 unittest with synthetic records; branch `feat/spec-0003-w6` | `python -m unittest tests.validation.test_openbao_audit_hmac_check` (dry run of the comparison on synthetic audit records) | 0 | PASS | This Task, 4 cases: untouched copy matches, tampered copy and wrong input mismatch without printing values, refusals; the procedure above reads the live log only | true | - |
| E07 | AC-0007 | W7 | observation | Rotation window, staged preflight, stack health | Owner-run on the HOME host; agent read-only checks | `issue-server-cert.sh issue` and `install-staged`, `check-tls-material.sh` on staged and live material, `bao status`, `owner-window.sh agent-restart`, Prometheus `up` and alerts | 0 | PASS | This Task, owner-attested outputs and agent checks of 2026-12-17; new certificate to 2027-12-17 | true | - |
| E08 | AC-0008 | W8 | observation | Three paths, IP-SAN probe, REQ-0003 items, fresh restore | Owner-run `window-run.sh` at `cd5f6cf` | `native-tls-probes.sh tls`, `native-tls-probes.sh audit-failure`, `owner-window.sh snapshot-probe`, `w3a` | 0 | PASS | This Task, owner-attested; restore receipt in SPEC-0001-TSK-0001 | true | - |
| E09 | AC-0009 | W8 | observation | Tampered-HMAC check on a copied audit record | Owner-run `window-run.sh` at `cd5f6cf` | `owner-window.sh hmac-probe` | 0 | PASS | This Task, owner-attested | true | - |
| E10 | AC-0010 | W9 | review | POL-0085 1.5.0 and RUN-0105 1.4.0 against the Plan Promotion Map | Reading; document checks | `check-document-metadata.py --mode check-changed`, `check-document-links.py --mode all` | 0 | PASS | This Task; every Promotion Map item located in the two documents | true | - |
| E11 | AC-0010 | W9 | automated | Document metadata check-changed; revision origin/main 0747cf8 plus uncommitted worktree docs/spec-0003 | Repository scripts | `python scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main` | 0 | PASS | This Task; documentation only, no runtime condition | false | - |
| E12 | AC-0010 | W9 | automated | Document corpus lifecycle; revision origin/main 0747cf8 plus uncommitted worktree docs/spec-0003 | Repository scripts | `python scripts/validation/check-document-corpus-lifecycle.py` | 0 | PASS | This Task; documentation only, no runtime condition | false | - |
| E13 | AC-0010 | W9 | automated | Document links; revision origin/main 0747cf8 plus uncommitted worktree docs/spec-0003 | Repository scripts | `python scripts/validation/check-document-links.py --mode all` | 0 | PASS | This Task; documentation only, no runtime condition | false | - |
| E14 | AC-0010 | W9 | automated | markdownlint on the changed documents; revision origin/main 0747cf8 plus uncommitted worktree docs/spec-0003 | Repository scripts | `npx --no-install markdownlint-cli2 on the README and the package files` | 0 | PASS | This Task; documentation only, no runtime condition | false | - |
| E15 | AC-0010 | W9 | automated | Spec package and registry tests; revision origin/main 0747cf8 plus uncommitted worktree docs/spec-0003 | Repository scripts | `python -m unittest tests.lib.document_governance.test_spec_packages tests.lib.document_governance.test_registry` | 0 | PASS | This Task; documentation only, no runtime condition | false | - |

##### Resolution Links

None: no row resolves an earlier failure.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | accept | accepted | E01 | Owner accepted, 2026-12-21 | @buenhyden | @buenhyden | - |
| AC-0002 | accept | accepted | E02 | Owner accepted, 2026-12-21 | @buenhyden | @buenhyden | - |
| AC-0003 | accept | accepted | E03 | Owner accepted, 2026-12-21 | @buenhyden | @buenhyden | - |
| AC-0004 | accept | accepted | E04 | Owner accepted, 2026-12-21 | @buenhyden | @buenhyden | - |
| AC-0005 | accept | accepted | E05 | Owner accepted, 2026-12-21 | @buenhyden | @buenhyden | - |
| AC-0006 | accept | accepted | E06 | Owner accepted, 2026-12-21 | @buenhyden | @buenhyden | - |
| AC-0007 | accept | accepted | E07 | Owner accepted, 2026-12-21 | @buenhyden | @buenhyden | - |
| AC-0008 | accept | accepted | E08 | Owner accepted, 2026-12-21 | @buenhyden | @buenhyden | - |
| AC-0009 | accept | accepted | E09 | Owner accepted, 2026-12-21 | @buenhyden | @buenhyden | - |
| AC-0010 | accept | accepted | E10 | Owner accepted, 2026-12-21 | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None: AC-0001 to AC-0010 are accepted.

#### Handoff

##### Promotion Receipt

W9, 2026-12-21, in the change that carries this version:

- POL-0085 1.5.0: rules R117 to R122 (one root and three paths, the 30 and 180
  day thresholds, staged installation, the existence-only start check, no mTLS,
  the merged Gatus trust file), the explanation beside them, and the Agent
  metrics exception verified and dated.
- RUN-0105 1.4.0: Server Certificate Rotation (issuance, staged preflight,
  installation, application, verification and the yearly review of the metrics
  exception) and Native TLS Probes.

##### Next Owner

This Task is completed. A separate change retires the package under the
retirement preconditions, after the promotion is on `main`.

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
