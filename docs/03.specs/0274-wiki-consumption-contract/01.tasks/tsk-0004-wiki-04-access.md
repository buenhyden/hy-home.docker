---
title: "WIKI-04 Wiki Access, Credentials and Retrieval States Task"
version: "0.2.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-11-30"
layer: "specs"
artifact_id: "SPEC-0274-TSK-0004"
parent_ids:
- "SPEC-0274-PLAN-0001"
created: "2026-11-30"
---

# WIKI-04 Wiki Access, Credentials and Retrieval States Task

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

Own AC-0017 to AC-0021 and W17 to W21 in the [Spec](../spec.md) and [Plan](../plan.md): prompt WIKI-04 of the v10 task package, work units WIKI-04-T01 to WIKI-04-T05.

##### Inputs and Authority

On 2026-11-30 the user asked to run `prompts/active/WIKI-04_auth_clients_provenance.md`, limited to its scope, through merge, and to close what is missing or differs from the requirements. Work ran in the primary checkout on branch `feat/wiki-04-access` from `main` `72a7ef601`; brief `wiki-04-access` bound the changed files. The Wiki app and its endpoint do not exist, and the owner held live resource creation in WIKI-02, so no policy was applied, no credential was issued and no route or client file changed; NET-W02 owns the router and NET-W03 the client files. No secret was read. Direct user authorization is the authority; this record is not.

#### Execution Log

##### Work Performed

| Area | Result |
| --- | --- |
| Principals (T01) | `access-policy.json` separates the UI user, the operator, the two retrieval clients, the n8n dispatch, the API and worker services and the provisioner. Five proposed routes carry their methods, scopes and source hosts: UI and operator use Keycloak SSO; MCP, retrieval and jobs need a bearer; jobs and admin stay A-only; server B principals only read |
| Credentials (T02) | OpenBao 2.7.3 already runs AppRole agents with exact-path read policies and Kubernetes auth for hy-home.k8s; the Wiki reuses AppRole. New `wiki-api.hcl`, `wiki-worker.hcl` and `wiki-migrator.hcl` read exact entries under `secret/projects/hy-home-llm-wiki/`. An automated security review of the first push found that `wiki-worker.hcl` also read the migrator credential while the contract declared a runtime role; the migrator credential moved to `wiki-migrator.hcl` for a short-lived migration job, and the checker now requires each policy's paths to equal the items its principal's stores need; they are not in the bootstrap hash list, so nothing applies them. AppRole tokens last 1 h (4 h max) and secret IDs 30 days. Client tokens last at most 90 days, the app keeps only their hashes, and rotation issues a second token before the old hash is deleted. No OpenBao delivery path to server B exists: the owner places the OpenClaw header on B, as for the OTLP bearer |
| Store grants (T03) | Readers get Qdrant r on the alias, collectors rw on the generation collection, each with an exp of at most 24 h; `vault-notes` is refused and its tokens without exp stay the SPEC-0212 TSK-0129 acceptance. Database grants name runtime or reader roles; owner and migrator are refused. The isolated r, rw, management, expiry and RLS refusals of TSK-0002 are reused |
| Retrieval states (T04) | `retrieval-response.schema.json` and 17 synthetic cases: ANSWERED needs evidence and a generation call; NO_EVIDENCE, TIME_SCOPE_UNRESOLVED, AUTH_DENIED, AUTH_UNAVAILABLE and SEARCH_ERROR carry no answer, no evidence, no cache and no generation call; tombstoned evidence and evidence whose ACL check predates its indexing are refused. Each evidence item carries source revision, span, effective, recorded and indexed times, generation, ACL check time, conflict and tombstone |
| Clients (T05) | Hermes Agent v0.23.5 supports `hermes mcp add --url --auth header` or `--auth oauth`; OpenClaw 2026.11.5 supports `openclaw mcp add --url --transport streamable-http --header` and OAuth. OAuth there is an interactive login, so machine access uses a per-client bearer header. The NET-W03 handoff names the URL, the HOME root CA fingerprint, the auth reference, scopes, tools, a 30 s timeout, the error states and a revocation test |
| Checker | `check-wiki-access.py` refuses a policy whose paths differ from its principal's stores, the migrator role outside the migration job, a Qdrant token for the migration job, a browser session on a machine route, server B on A-only routes or with writes, manage outside the provisioner, a credential without lifetime, rotation or revocation, an over-long Qdrant lifetime, vault-notes, owner roles, a missing, writable or wildcard OpenBao policy, and each invalid retrieval case |

###### External Sources

| ID | Source | Checked | Installed | Applied |
| --- | --- | --- | --- | --- |
| W-01 | [PostgreSQL 18 Row Security Policies](https://www.postgresql.org/docs/18/ddl-rowsecurity.html) | 2026-11-30 | 18.7 | Grants name runtime or reader roles; RLS was proven with the runtime role in TSK-0002 |
| W-02 | [Qdrant Security](https://qdrant.tech/documentation/security/) | 2026-11-30 | v1.20.2 | r on the alias, rw on the collection, exp required; a missing access claim means manage, so issuance rules forbid it |
| W-08 | [OpenBao AppRole](https://openbao.org/docs/auth/approle/) | 2026-11-30 | OpenBao 2.7.3 | AppRole with bound secret IDs and short tokens; secret ID destroy and token revoke proven in isolation |
| W-11 | [MCP Authorization 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) | 2026-11-30 | Hermes v0.23.5, OpenClaw 2026.11.5 | MCP is chosen because both clients support it; the token audience is `hy-home-llm-wiki-api` and the token is never passed to upstream services |
| W-13 | [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) | 2026-11-30 | Not applicable to a contract | Default deny, per-request checks and no cached allow after a failed check |
| N-18 | [Import-Certificate](https://learn.microsoft.com/ko-kr/powershell/module/pki/import-certificate?view=windowsserver2025-ps) | 2026-11-30 | Server B, done in NET-W03 | The HOME root CA is already trusted on B with the recorded fingerprint |
| N-19 | [Node.js CLI](https://nodejs.org/api/cli.html) | 2026-11-30 | OpenClaw on Node | The handoff forbids `--ssl-verify false`; OpenClaw keeps the NET-W03 CA settings |
| N-20 | [HTTPX SSL](https://www.python-httpx.org/advanced/ssl/) | 2026-11-30 | Hermes on Python | Hermes verifies through the OS store, as measured in NET-W03 |

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0274-TSK-0004 | draft | ready | #inputs-and-authority |
| SPEC-0274-TSK-0004 | ready | in-progress | #work-performed |
| SPEC-0274-TSK-0004 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- BLOCKED: applying the policies, creating the AppRoles and issuing credentials wait for the owner's approval of live creation (WIKI-02) and the Wiki app.
- BLOCKED_DEPENDENCY: the route (NET-W02), the client MCP entries on A and B (NET-W03) and the live retrieval, evidence, refusal and revocation runs (WIKI-07) wait for the Wiki endpoint.
- Decision: per-client bearer header over MCP streamable-http, because both installed clients support it and neither supports a non-interactive OAuth flow.
- Product enforcement of search, cache, citation and export ACLs belongs to the Wiki app; the contract and fixtures are its acceptance input.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0017 | W17 | automated | Branch | Python 3 (.venv) | `.venv/bin/python -m unittest tests.validation.test_wiki_access` | 0 | PASS | SSO on a machine route, server B on jobs, B writes, opening jobs to B, admin scope for a client, manage by the worker are refused | true | - |
| E02 | AC-0018 | W18 | automated | Throwaway OpenBao dev server from image `240e4a8870b2`, network none | Python 3 (.venv), docker | `HYHOME_INTEGRATION=1 .venv/bin/python -m unittest tests.validation.test_wiki_access.IsolatedOpenBaoTests` | 0 | PASS | wiki-api reads its entry; worker entry, another consumer's entry, write and list denied; a new secret ID logs in, the destroyed old one is refused, the revoked token is refused, the renderer consumer keeps reading; token TTL within 1 h. With another consumer's path added to the policy the test fails (RED); no container left | true | - |
| E03 | AC-0018 | W18 | automated | Branch | Python 3 (.venv) | `.venv/bin/python -m unittest tests.validation.test_wiki_access` | 0 | PASS | A 365-day client token, a missing revocation, an unknown client, a missing policy, a writable and a wildcard policy are refused | true | - |
| E04 | AC-0019 | W19 | automated | Branch | Python 3 (.venv) | `.venv/bin/python -m unittest tests.validation.test_wiki_access` | 0 | PASS | Owner role, rw for the reader, zero lifetime and tokens without exp are refused | true | - |
| E05 | AC-0020 | W20 | automated | Branch | Python 3 (.venv) | `.venv/bin/python -m unittest tests.validation.test_wiki_access` | 0 | PASS | 7 valid cases cover every status; 10 invalid cases are each refused for their stated reason | true | - |
| E06 | AC-0021 | W21 | observation | Server A, 2026-11-30 | hermes, openclaw | `hermes mcp --help`, `hermes mcp add --help`, `openclaw mcp --help`, `openclaw mcp add --help` | 0 | PASS | Both clients support HTTP MCP with header auth; OAuth is interactive | true | - |
| E07 | AC-0021 | W21 | automated | Branch | Python 3, bash | `python3 scripts/validation/check-wiki-access.py`; `check-script-manifest.py`; `bash scripts/hardening/check-all-hardening.sh`; `.venv/bin/python -m unittest tests.lib.gate.test_github_workflow_contract tests.lib.test_surface_ownership` | 0 | PASS | violations=0; manifest valid; hardening passed (no wildcard policy); pinned optional count 35 | true | - |
| E08 | AC-0021 | W21 | automated | Branch | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode language`, `--mode alignment`, `--mode commands`; `check-document-corpus-lifecycle.py` | 0 | PASS | No violation | true | - |
| E09 | AC-0018 | W18 | automated | Branch after the security review | Python 3 (.venv) | `.venv/bin/python -m unittest tests.validation.test_wiki_access` | 0 | PASS | The migrator credential added back to `wiki-worker.hcl` is refused as a path and store mismatch; the migrator role for the worker and a Qdrant token for the migration job are refused; with the store mapping emptied the repository contract fails (RED) | true | - |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, approved SPEC-0274 and its Plan and accepted the criteria below in chat on 2026-11-30 as producer acceptance after the WIKI-07 rerun on `main` `bae840a57`; integration stays with TSK-0007.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0017 | accept | accepted | E01 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0018 | accept | accepted | E02,E03,E09 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0019 | accept | accepted | E04 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0020 | accept | accepted | E05 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0021 | accept | accepted | E06,E07,E08 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

The criteria are accepted. The items below stay open as owner or integration steps; TSK-0007 tracks them:

The owner approves and accepts AC-0017 to AC-0021. Live policy, AppRole and credential issue follow the WIKI-02 creation approval; the client entries and the live retrieval, refusal and revocation runs follow the Wiki endpoint.

#### Handoff

##### Promotion Receipt

`access-policy.json`, `retrieval-response.schema.json`, `fixtures/retrieval-cases.json`, `wiki-api.hcl`, `wiki-worker.hcl`, `wiki-migrator.hcl`, `check-wiki-access.py` and `test_wiki_access.py` hold the result.

##### Next Owner

@buenhyden for applying the policies and issuing credentials; NET-W02 for the `wiki.hy.home.arpa` route with the A-only paths; NET-W03 for the Hermes and OpenClaw MCP entries; the Wiki app for per-request enforcement and the retrieval states; WIKI-07 for the live runs.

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
