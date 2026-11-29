---
title: "NET-W03 Native Clients Task"
version: "0.2.0"
type: "sdlc/task"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-30"
layer: "specs"
artifact_id: "SPEC-0273-TSK-0003"
parent_ids:
- "SPEC-0273-PLAN-0001"
created: "2026-11-30"
---

# NET-W03 Native Clients Task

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

Own AC-0010 to AC-0012 and W10 to W12 in the [Spec](../spec.md) and [Plan](../plan.md): prompt NET-W03 of the v10 task package, work units NET-W03-T01 to NET-W03-T05, and handoffs NET-W03-H01 to H03.

##### Inputs and Authority

On 2026-11-30 the user asked to run `prompts/active/NET-W03_native_clients.md`, limited to its scope, through merge. Work ran in the primary checkout on branch `feat/net-w03-client-contract` from `main` `b699540fa`; brief `net-w03-client-contract` bound the changed files. Client configs were read for URLs and key names only; no `.env`, token or key value was read or printed. Server B is not reachable from this session. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Change |
| --- | --- |
| Inventory (T01) | Hermes Agent v0.23.5 on A (user unit `hermes-gateway`, system unit `hyhome-hermes-dashboard`), OpenClaw 2026.11.5 node host on A (user unit `openclaw-node`, gateway mode remote). On B, OpenClaw, blog-data and an MCP client appear only through server-side logs. Hermes configures no MCP server |
| Compatibility (T02) | Hermes model providers stay as configured (cloud default and fallbacks, a custom provider on B's Ollama `/v1`). OpenClaw uses B's native Ollama API with `api: ollama` and no `/v1`, as its docs require. Four sources added to RES-0002-m0005 |
| Trust and DNS (T03) | On A the OS store holds the HOME root CA: curl and the bundled Python verify; the OpenClaw node sets `NODE_EXTRA_CA_CERTS` to the OS bundle. Server B steps (NRPT, `.cer` import, Node CA settings, rollback) added to RUN-0111 as steps 9 to 12 |
| Implementation (T04) | No client setting changed: every A contract already met its interface. Server B steps wait for the owner |
| Ledger | `clients` with five consumers and their uses; checker validates interface references, status vocabulary and evidence for VERIFIED; POL-0111 R14 to R16 |

##### Blockers and Decisions

- BLOCKED: server B client checks and steps 9 to 12 (no access); they follow RUN-0111 step 3 on server A.
- IMPLEMENTED_UNVERIFIED: the Hermes attestation POST and ingestion webhook (no call in the log window).
- No restart test of Hermes or OpenClaw was run, to avoid interrupting the running agents; NET-W04 records restart persistence.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0010 | W10 | observation | Server A, 2026-11-30 | systemctl, hermes, openclaw | `hermes --version`; `openclaw --version`; unit ExecStart and Environment with secrets masked; config URLs and key names | 0 | PASS | Versions, runtimes and endpoints as in the ledger | true | - |
| E02 | AC-0010 | W10 | automated | Branch | Python 3 | `python3 -m unittest tests.validation.test_interface_policy`; `python3 scripts/validation/check-interface-policy.py` | 0 | PASS | 8 tests OK; violations=0 | true | - |
| E03 | AC-0011 | W11 | observation | Server A as hyunyoun, 2026-11-30 | curl, Python | SearXNG loopback JSON search; crawl4ai `/health`; B Ollama `/api/tags` and a gemma4:e2b chat; Hermes dashboard | 0 | PASS | 59 results; 200; models listed and the chat answered; dashboard 302 to its login | true | - |
| E04 | AC-0011 | W11 | observation | Prometheus inside its container, 2026-11-30 | wget | `increase(otelcol_receiver_accepted_spans_total[24h])` by receiver | 0 | PASS | otlp.hermes about 18,165 spans; otlp.openclaw about 4,268 | true | - |
| E05 | AC-0011 | W11 | observation | Server A, 2026-11-30 | curl, openssl | searxng-api without and with a wrong credential; qdrant-api, blog-export-read and openclaw-otlp from A; prometheus-api wrong credential; Alloy 4320 without the bearer; an unrelated CA and a wrong hostname | 0 | PASS | 302, 401, 403, 403, 403, 401, 401; verify codes 21 and 62 | true | - |
| E06 | AC-0012 | W12 | observation | Server B (pwsh, non-elevated), 2026-11-30 01:12 to 01:13 KST, output pasted in chat | PowerShell | RUN-0111 steps 9 and 10 | 1 | FAIL | `Add-DnsClientNrptRule` refused: NRPT needs an elevated session; `certutil -decode rootCA.pem` found no file because the root CA was not yet copied to B, so `Get-PfxCertificate` and `Import-Certificate` had no input. Default resolution still comes from the hosts file: `Resolve-DnsName grafana.hy.home.arpa` shows the hosts aliases as a CNAME to qdrant.hy.home.arpa with A 192.168.0.13 | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0010 | accept | pending | E01,E02 | #remaining-conditions | - | @buenhyden | - |
| AC-0011 | accept | pending | E03,E04,E05 | #remaining-conditions | - | @buenhyden | - |
| AC-0012 | accept | pending | E06 | #remaining-conditions | - | @buenhyden | - |

##### Remaining Conditions

Rerun RUN-0111 steps 9 and 10 on server B as corrected (elevated PowerShell for NRPT; copy rootCA.pem first), then steps 11 and 12 (E06 FAIL until then). NET-W04 records restart persistence and the full B acceptance.

#### Handoff

##### Promotion Receipt

The ledger `clients`, POL-0111 R14 to R16 and RUN-0111 steps 9 to 12 hold the result.

##### Next Owner

@buenhyden for RUN-0111 on servers A and B; NET-W04 for NET-W04-H01 and H02 and the restart checks.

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
