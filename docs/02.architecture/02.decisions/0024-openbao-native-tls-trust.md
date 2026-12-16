---
title: "OpenBao Native TLS Trust Contract"
version: "1.1.0"
type: "sdlc/product-architecture-decision"
status: "accepted"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-17"
artifact_id: "PROD-ADR-0024"
parent_ids:
- "PROD-AD-0003"
created: "2026-12-17"
---

# PROD-ADR-0024: OpenBao Native TLS Trust Contract

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the decision payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 개발 맥락과 제약

##### Context

###### Problem and Drivers
<!-- core-payload-level:4 -->

[REQ-0003](../../01.requirements/0003-security.md) carried forward on
2026-12-16 an open obligation: one coherent native TLS endpoint and CA
contract for the OpenBao server, its Agent, metrics, operational clients and
the gateway backend, with bootstrap trust and the server key provisioned
independently of the store. Policy already requires native internal TLS with a
verified CA and SAN (POL-0085-R68) and forbids bootstrap trust that depends on
that OpenBao. No architecture decision records how the contract is met.

Observed at this revision:

- **One shared root CA.** The OpenBao trust file
  `${DEFAULT_SECURITY_DIR}/openbao/tls/ca.pem` and the edge root
  `secrets/certs/rootCA.pem` are the same certificate (SHA-256 fingerprint
  `25:32:26:DD…`, valid to 2036-09-16; owner comparison 2026-12-17). Its key
  is the shared internal TLS root key in host `secrets/` and the host backup,
  as the RUN-0105 custody table and the POL-0085 custody exception record.
- **Server listener.** TLS on, TLS 1.2 minimum, certificate and key from
  `${DEFAULT_SECURITY_DIR}/openbao/tls/`, `api_addr` and `cluster_addr` on
  `https://openbao`, no client certificate requirement, port not published
  (`infra/03-security/openbao/docker-compose.yml`).
- **Three trust paths**, all verifying against the shared root:
  1. Gateway path: the window helpers that call the API from the host
     (`check-token`, the `protected-*.py` helpers) reach
     `openbao.hy.home.arpa:443` with a pinned SHA-256 of the root; Traefik
     verifies the backend through the `openbao-tls` transport with server
     name `openbao`.
  2. Loopback CLI path: most window steps (`bao_as` in `owner-window.sh`,
     including unseal, `root-sweep`, `audit-list`, `cleanup` and
     `agent-restart`) and the backup snapshot run `bao` inside the server
     container against `https://127.0.0.1:8200` with `BAO_CACERT`, which is
     why the server certificate carries `IP:127.0.0.1`.
  3. In-network path: the Agent, Prometheus and Gatus reach
     `https://openbao:8200` with server name `openbao`. Gatus merges the
     public CA bundle, the hy-home root and `ca.pem` into one trust file.
- The External Secrets endpoint and its trust are configured outside this
  repository; the hy-home.k8s setup runbook uses the gateway and the root
  (unverified here).
- No repository script issues or rotates the server certificate; it is
  prepared by hand. Expiry is checked only as "not already expired" at window
  preflight (`check-tls-material.sh`), `start-server.sh` checks only that the
  files exist, and nothing warns before expiry.
- The certificate, key and `ca.pem` reach the server, Agent, Traefik,
  Prometheus and Gatus as single-file bind mounts, so a replaced file reaches a
  running container only after it is recreated.
- The Agent's `metrics_only` listener on port 8100 is plain HTTP, not
  published, and scraped by Prometheus over the internal network.

Drivers:

- Bootstrap trust and the server key never depend on the store they protect.
- Issuance is reproducible and keeps the root key in its recorded custody.
- Expiry is seen early enough to plan a window.
- No new long-running service for a single-host lab.
- Existing working trust paths change only where a gap exists.

###### Sources
<!-- core-payload-level:5 -->

- [POL-0085](../../05.operations/02.policies/04.security-and-secrets/0085-openbao.md)
- [RUN-0105](../../05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md)

###### Decision Scope
<!-- core-payload-level:4 -->

This decision covers four questions: how the server certificate is issued and
rotated, which trust anchor and paths are the contract, whether the Agent
metrics listener needs TLS, and whether clients must present certificates. It
does not change the unseal method, the custody of shares or of the root key,
or the gateway's public certificate. SPEC-0003 implements it and runs the
final verification battery.

#### 검토한 기술 대안

##### Options

###### Considered Options
<!-- core-payload-level:4 -->

- Issuance: (1a) keep manual issuance and add a runbook, look-ahead and
  alert; (1b) an offline script on the HOME host issues the server
  certificate from the shared root, whose key stays where it is; (1c) a
  dedicated OpenBao CA with its key in a new custody place; (1d) a separate CA
  service such as step-ca.
- Trust: (2a) one shared root with the three paths documented as the
  contract; (2b) move the operational clients to the native endpoint only;
  (2c) split the store onto its own CA (same as 1c).
- Agent metrics: (3a) keep plain HTTP as a bounded exception; (3b) give the
  Agent a certificate and serve HTTPS.
- Client certificates: (4a) not now; (4b) require mTLS for the backend and
  clients.

###### Trade-offs
<!-- core-payload-level:4 -->

| Option | Benefit | Cost and Risk | Reason |
| --- | --- | --- | --- |
| 1a manual issuance | No new code | Not reproducible | Rejected |
| 1b offline script, shared root | Reproducible; no custody change; no new service | A small script and runbook | Selected |
| 1c dedicated CA | Store compromise stays separate from other endpoints | Custody change, new custody record, five-consumer cutover | Rejected |
| 1d CA service | Automated renewal | Another stateful service with its own bootstrap trust | Rejected |
| 2a shared root, three paths | Matches the working state; port stays unpublished | Root key compromise impersonates every internal endpoint (already accepted in custody) | Selected |
| 2b native endpoint only | One path | Publishes the port or adds an FQDN SAN; pinned helper code changes | Rejected |
| 3a bounded metrics exception | No change | Plain HTTP on the internal network | Selected |
| 3b Agent HTTPS | Uniform TLS | A second certificate to issue and rotate | Rejected |
| 4a no mTLS now | No client certificate fleet | Clients authenticate by token and policy only | Selected |
| 4b mTLS | Stronger transport identity | A certificate for every client | Deferred |

#### 선택과 근거

##### Decision

###### Chosen Option
<!-- core-payload-level:4 -->

1. **Issuance (1b).** An offline script, run by the owner on the HOME host
   outside every container and with no call to OpenBao, issues the server
   certificate from the shared root. The root key stays in host `secrets/` and
   the host backup as POL-0085 records. The server certificate lasts one year
   and carries `DNS:openbao` and `IP:127.0.0.1` with extended key usage
   serverAuth. Window preflight fails when the server certificate expires
   within 30 days or the root within 180 days. The server start check stays an
   existence check because the owned image has no tool to read certificate
   dates offline; the look-ahead is enforced by window preflight and the
   alerts, so an unplanned restart never depends on a date check. Alerts fire at the same
   thresholds: the server certificate from the existing Gatus certificate
   expiry metric, the root from a separate metric that SPEC-0003 adds.
2. **Trust (2a).** The shared root is the single anchor. The gateway,
   loopback CLI and in-network paths above are the contract, each verifying
   the server name `openbao` or `127.0.0.1` against that root. SPEC-0003
   decides whether Gatus keeps its merged trust file or pins the root for the
   OpenBao endpoint.
3. **Agent metrics (3a).** The `metrics_only` listener stays plain HTTP while
   it is unpublished, scraped only from the internal network, and serves no
   secret material. The exception ends when the listener is published or a
   scraper outside the host is added, and it is reviewed at each yearly
   server certificate rotation. It is recorded in the POL-0085 Exceptions
   with that scope, risk and closing condition.
4. **Client certificates (4a).** No mTLS now. Clients authenticate with
   tokens and policies; mTLS is reconsidered when a consumer outside the host
   joins (P06).

###### Authority and Effect
<!-- core-payload-level:4 -->

@buenhyden decided options 1b, 2a, 3a and 4a on 2026-12-17, the shared-root
form after the fingerprint comparison of that day. The decision was accepted
on 2026-12-17 once the POL-0085 exception entry for 3a and the REQ-0003
obligation text reconciled with it were recorded. It grants no runtime
change: SPEC-0003 implements the script, the look-ahead checks and the alerts,
and its windows apply new material under per-window approval. On
2026-12-17 the owner amended item 1: the start check stays existence-only
(the owned image cannot read certificate dates offline), instead of warning
at the look-aheads.

#### 운영 영향 및 이관 대상

##### Consequences

###### Impacts
<!-- core-payload-level:4 -->

- Positive: issuance becomes reproducible without trusting the store and
  without a custody change; expiry is seen 30 days (server) and 180 days
  (root) ahead.
- Positive: no new service and no change for clients that already verify
  correctly.
- Negative: a yearly server certificate rotation needs a maintenance window,
  because the material is bind-mounted: recreate the server, unseal it by
  hand, run `agent-restart`, and recreate Traefik, Prometheus and Gatus.
- Negative: the root rollover before 2036-09-16 needs an overlap period in
  which every consumer and the edge trust both roots, and it changes the
  pinned root hash in `owner-window.sh` and the `protected-*.py` helpers. It
  is a separate future decision.
- Negative: a compromise of the shared root key impersonates every internal
  TLS endpoint; this risk is already accepted in the RUN-0105 custody table.
- Neutral: the metrics exception and the absence of mTLS are recorded limits
  with closing conditions.

###### Follow-up
<!-- core-payload-level:4 -->

- SPEC-0003: the issuance script, the look-ahead checks in window preflight, the two alerts, the Gatus trust choice, and the
  final verification battery under this contract, including the tampered-HMAC
  audit check moved from SPEC-0001.
- On acceptance, the contract moves to POL-0085 (rules and the metrics
  exception) and RUN-0105 (issuance, rotation and verification steps).

###### Compliance
<!-- core-payload-level:5 -->

Reviewed against the server, Agent, Traefik, Prometheus and Gatus
configuration, `owner-window.sh`, the `protected-*.py` helpers and the backup
script at this revision, and against the owner's fingerprint comparison of
2026-12-17. The External Secrets configuration is outside this repository and
unverified. The documentation checks do not prove any runtime condition.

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
