---
title: 'LLM Wiki Consumption Contract'
version: 0.15.0
type: sdlc/spec
status: approved
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-12-01'
layer: specs
artifact_id: 'SPEC-0274'
parent_ids:
- 'AD-0031'
created: '2026-11-30'
---

# LLM Wiki Consumption Contract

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

Fix what an independent LLM Wiki consumes from this workspace, as prompt WIKI-01 of the v10 task package asks: accept the completed Wiki preparation assets at their own scope, record the four Git sources with their rights and immutable revisions, name the shared resources, consumers, data owners and open values with one owner each, and hand the product, Vault and template work to their owners. Under [AD-0031](../../02.architecture/01.descriptions/0031-home-development-host.md) the Wiki application is an external workspace; this workspace stays its service provider.

##### Consumers

The repository owner; the future Wiki workspace; blog-data and Project-Template owners; the WIKI-02 to WIKI-07 work; `scripts/validation/check-wiki-consumer.py`.

#### Scope

##### In Scope

- The consumer contract `infra/09-platform-ops/project-registration/wiki-consumer/` (schema, contract and README), its checker and test.
- The requirement crosswalk, the design decision, the source rights and completeness record, the handoffs and the WIKI backlog in TSK-0001.
- The SPEC-0212 clause that limited Wiki work to preparation, revised to point to this package while its historical acceptance keeps its scope.
- WIKI-02: the dev-pg project manifest, the Qdrant collection spec and its idempotent provisioner, isolated tests of both, the object, cache and model dispositions and the resource budget (TSK-0002).
- WIKI-03: engine roles, the inactive n8n dispatch definition and its binding, a pre-registration validator, the dispatch decision policy, the runner isolation check and an isolated n8n import (TSK-0003).
- WIKI-04: the access contract by principal, route, method, scope and host, the Wiki OpenBao policies with isolated issue, rotation and revocation, the Qdrant token rules, the retrieval response states and the client handoff to NET-W03 (TSK-0004).
- WIKI-05: the observability and alert contract, the server B and Wiki alert rules with promtool cases, the per-data backup and deletion contract, an isolated independent restore drill and the resource budget (TSK-0005).
- WIKI-06: the Wiki relevance inventory of every Stage 03 document, the status reconciliation, the agent and hook boundary check, the old D14 disposition and the reference cleanup (TSK-0006).
- WIKI-07: the version binding of the producer handoffs, the regression rerun, and the integrated product, client and recovery acceptance, which waits for the Wiki application (TSK-0007).

##### Out of Scope

- Creating the Wiki repository, its API, workers, Compose or migrations; the Wiki workspace owns them.
- Creating the Wiki database, roles or collection on the live services; the owner held it on 2026-11-30, so WIKI-02 stops at the tested definitions.
- Issuing credentials or schedules; WIKI-03 to WIKI-05 own them.
- Changing blog-data, Project-Template or hy-home.k8s, or deploying the Wiki on Kubernetes.
- Changing the preparation schemas, helpers or fixtures of SPEC-0204 TSK-0008, or restoring the retired local Wiki generator.
- The retired v9 D14 language application.

#### Behavior Contract

##### Inputs and Outputs

- Input: tracked source, the interface ledger, and a read of the four source repositories through the GitHub API on 2026-11-30.
- Output: a contract whose every value is `CONFIRMED` with a value, or `PLANNED_OUTPUT` or `BLOCKED` with `null` and an owner, and a checker that exits 0 only when it holds.
- Invariant: no planned value is presented as an existing resource; no access widens beyond its resource kind; `vault-notes` stays with blog-data.

##### Failure Behavior

- A missing or unknown owner, a widened scope, a service or consumer absent from the ledger, a reused schema whose `$id` differs, a source on another ref, a filled planned value, collection allowed without a rights grant or on a truncated tree, or a handoff state that contradicts its blockers: the checker exits 1 and names each violation.
- A value that needs the owner or the Wiki workspace: the slot stays `BLOCKED` or `PLANNED_OUTPUT`, and only the step that needs it waits.

#### Acceptance Criteria

##### Criteria

- **AC-0001**: Every requirement source (the shared Wiki basis SH-01 to SH-35, SPEC-0204 TSK-0008, SPEC-0212 TSK-0127 and TSK-0129, RES-0002-m0009 and the active Spec clauses) is mapped with its owner and a related, unrelated or conflicting verdict, and the preparation PASS is not promoted to product success (C-02).
- **AC-0002**: The design decision records the skill used, the alternatives, the chosen contract shape and the owner decisions on rights and the repository (C-02).
- **AC-0003**: The consumer contract passes its checker, and each named defect (missing owner, widened scope, absent resource, version mismatch, planned value presented as existing) fails it (C-01).
- **AC-0004**: Each of the four Git sources carries its ref, immutable revision, rights basis, include and exclude paths and tree completeness, and every handoff names producer, consumer, inputs, direct and integrated acceptance, state and recovery without a circular wait (C-01, C-04).
- **AC-0005**: The SPEC-0212 preparation-only clause points to this package, the historical acceptance keeps its scope, and the WIKI-02 to WIKI-07 and NET backlog has one owner per item and no old D14 item (C-02, C-03).
- **AC-0006**: The data, vector, object, cache and model engines are inventoried with version, consumers, backup scope and a reuse, verify, required or not-applied disposition, and a resource budget is recorded without a new graph or search store (C-02, C-05).
- **AC-0007**: The dev-pg project manifest validates, and an isolated run shows that a rerun keeps data, RLS filters the runtime role, cross-project connections, runtime DDL and reader writes are refused, no Wiki role has BYPASSRLS or another elevated attribute, a reader-role logical backup fails instead of dropping RLS rows, and an administrator dump restores every row (C-06).
- **AC-0008**: The Qdrant collection spec matches the embedding contract, and an isolated run shows idempotent provisioning, refusal of a dimension or alias conflict, collector rw and reader r separation, refusal of collection management by either token, of a wrong-dimension vector and of an expired token; a new generation is created beside the served one, the alias moves in one request only from the expected generation to a newer existing one with the same vector parameters, and a rollback needs an explicit flag (C-06).
- **AC-0009**: Object and cache resources record why they are not applied and what would apply them (C-02).
- **AC-0010**: On server B the embedding call succeeds with the recorded model, digest and dimension, with the recorded placement, throughput, concurrency and timeouts, and a missing model, an over-limit input, a client timeout and an unreachable server B end with bounded errors (C-05).
- **AC-0012**: One engine owns each Wiki job's trigger, schedule, dispatch, job store, worker and retry, no job is scheduled by two engines, and the running engines are reused without reinstalling (C-02, C-07).
- **AC-0013**: The dispatch definition version maps to its registration ID, deployment, activation and rollback state, and the validator refuses a wrong endpoint, an undeclared secret, a schema conflict, a disallowed source and activation before registration (C-07).
- **AC-0014**: The decision policy records 202 as acceptance only, adopts a duplicate, reconciles an unknown outcome before any resend, bounds 429 and 503 retries, stops on a source change or a rejection, sends exhausted cases to dead letter, and needs a verified receipt for success (C-07).
- **AC-0015**: The definition runs no code, command or file node, binds no credential in the public JSON, never retries a submit blindly, and the runner stays on its internal network with environment access blocked; a failed notice is kept apart from the job result (C-05, C-07).
- **AC-0016**: The inactive definition imports into the running n8n version in an isolated container and stays inactive and unbound; product registration, execution, indexing, Vault apply and notice stay NOT_RUN until the Wiki app exists (C-08).
- **AC-0017**: Users, operators, collectors, retrieval clients, the dispatch and the provisioner are separate principals with their own routes, methods, scopes, hosts and grants; server B principals only read and cannot reach A-only routes; a browser session is never a machine credential; only the provisioner on server A manages stores (C-09).
- **AC-0018**: Wiki service credentials come from exact-path read-only OpenBao policies through AppRoles whose paths match each principal's declared stores, with the migrator credential readable only by the migration job, and on an isolated dev server a new credential reads only its own entries, an old secret ID and a revoked token are refused, and another consumer keeps working; client tokens have a lifetime, rotation and revocation, and no management key goes to the app, Obsidian or OpenClaw (C-09, C-10).
- **AC-0019**: Qdrant readers get r on the alias and collectors rw on the generation collection with an exp of at most 24 hours; the vault-notes tokens stay a historical acceptance; database grants name runtime or reader roles only, and the RLS and token refusals of TSK-0002 are reused (C-06, C-09).
- **AC-0020**: The retrieval contract returns NO_EVIDENCE, TIME_SCOPE_UNRESOLVED, AUTH_DENIED, AUTH_UNAVAILABLE and SEARCH_ERROR as separate states with no generation call, no answer, no evidence and no cache outside ANSWERED, and never returns tombstoned evidence or evidence checked before it was indexed (C-09).
- **AC-0021**: Hermes on A and OpenClaw on B get an MCP handoff with URL, CA, auth reference, scopes, tools, timeout, errors and a revocation test, recorded against the installed client capabilities; the live retrieval, evidence, refusal and revocation runs stay with NET-W03 and WIKI-07 (C-02).
- **AC-0022**: The Wiki telemetry contract fixes correlation IDs, metric names, bounded label values and forbidden fields, uses OTLP because Alloy reads only this project's container logs, and its rules use only contract metrics and bounded labels (C-11).
- **AC-0023**: Alert rules tell a server B or embedding model failure, lost telemetry, a stale backlog, dead letters, a stale index, retrieval errors and unavailable authorization apart; promtool cases show normal silence, failure, recovery, an intentional stop and an undeployed app; routing uses the existing receivers only (C-12).
- **AC-0024**: Each Wiki data class has a backup mechanism, consistency point, retention, encryption and restore role; derived vectors are regenerated rather than backed up, the vault-notes contract is unchanged, and tombstones apply before any regeneration (C-11).
- **AC-0025**: An isolated drill restores the database to an independent target with an identical digest, refuses a repeated idempotency key, regenerates only live chunks into a new generation behind a recreated alias, and keeps the alias-only reader boundary; the measured time is recorded as synthetic, not as an RTO target (C-13).
- **AC-0026**: The server A and server B budgets are measured, no automatic model fallback is added, the rules load into the running Prometheus after the approved reload, and other HOME rules keep loading (C-05, C-12).
- **AC-0027**: Every Stage 03 document is in the inventory with its Wiki verdict; documents that mention the Wiki carry a path, state, verdict, disposition and handler, the rest are recorded as keyword-negative without a semantic review, and the totals match (C-02).
- **AC-0028**: Active clauses that limited the Wiki to preparation point to SPEC-0274, the SPEC-0271 exporter wording follows NET-W01, the user-completed D05, D06 and D10 Tasks close by owner acceptance while D07 keeps its recorded reason, and no historical FAIL or NOT_RUN is removed (C-03).
- **AC-0029**: Provider projections and the agent governance contract hold; only a reproduced wording ambiguity between the retired index generator and the Wiki application changes, and no hook, runner or generator is recreated (C-14).
- **AC-0030**: The old v9 D14 language application is identified by its package task IDs, has no active document or prompt here, and is not removed by a global string change; links and the Stage 03 index are current (C-02, C-03).
- **AC-0031**: Each producer handoff is bound to the current `main` with a test selection of reused, rerun, unverified and blocked items, and no old SHA, mock or other-host result counts as a product result (C-15).
- **AC-0032**: With the owner's sample topics and the allowed sources, a request runs through collection, indexing, retrieval and evidence with its job, receipt, revision, span, permission and visibility, and injected truncation, missing pages and read errors end PARTIAL or BLOCKED without advancing the checkpoint (C-16).
- **AC-0033**: Hermes on A and OpenClaw on B each search, read evidence, meet authentication and permission refusals and a revoked token, with verified TLS and recorded protocol versions (C-16).
- **AC-0034**: A server B model stop, a worker restart, a duplicate delivery, a credential rotation, a source revocation and a restore to an independent target leave no deleted body, stale cache, duplicate Vault write or exposed management key, and the RPO and RTO are measured (C-16).
- **AC-0035**: Related documents end completed or with a recorded reason, the Git delivery is confirmed, and no blocked step is reported as done (C-03).
- **AC-0036**: Each accepted Docker feature the Wiki consumes (engines, runner, resource manifests, secret references, backup, observability, the agent-memory boundary, folder-guide delivery and the Attester) has a reuse, no-change, adapt or not-verified disposition bound to current evidence; a reproduced gap names its owner instead of being fixed here, and no backup success stands for memory or Wiki data protection (C-02, C-15).
- **AC-0037**: Each legacy, deprecated or retired Docker engine, runner, resource or operations item the Wiki path touches has a retain, update, replace, delete or no-change disposition with its current consumers, retention duty, replacement, rollback and evidence; a deprecation the installed version reports is replaced only with an equivalent setting, and nothing retired is restored or reassigned to the Wiki (C-02, C-15).
- **AC-0038**: The Docker readiness map separates preparation, current source readiness, test residuals, implementation gaps and runtime acceptance for each Wiki-related capability and service; health, readiness, synthetic work and recorded receipts stay separate columns; each Hermes stage from installation to ACK keeps its own evidence; the repository and v6.1 package host aliases are mapped by IP and OS without renaming clients or secret references; and no preparation pass, sample or declaration stands for an application or runtime acceptance (C-02, C-15).
- **AC-0039**: The Wiki resource consumer contract keeps the four base sources required and admits another source only from a source registry bound to its producer version and digest, with the exact ref approved; a separate private-input readiness check alone may report a private source READY, from its actual input, grant date, completeness and recomputed digest, and reports field names only; the Qdrant helper refuses an existing payload index of another type and an embedding change within a recorded generation, switches the alias only under one publisher lock with a last-moment re-read and a verified receipt, and sends a missing alias to creation instead of a switch; embedding and inference models are separate resources with a local, fail-closed transport; and nothing is allocated live (C-02, C-15).
- **AC-0040**: The Wiki dispatch builds one idempotency key, schedule time, deadline and attempt per run in a single planning step that submit and reconcile both reuse, so a submit just before midnight is reconciled under its own key; the decision policy honours Retry-After as seconds or an HTTP-date without shortening it and defers beyond the run's wait budget with the absolute next attempt time; the checker refuses a request node that builds its own key; the existing n8n engine, external runner and Opsflow notifier, networks and role timeouts are reused unchanged; and the public workflow stays inactive and unbound (C-02, C-15).
- **AC-0041**: The provider access check parses every OpenBao policy block and refuses any path, duplicate or statement beyond the exact data and metadata paths its declared stores need, and refuses a reversed evidence span or resolved time range; the Wiki restore order re-applies the current access policy and revocation ledger before vectors return and creates the alias on a target without one instead of switching it; and backup success, memory export, OpenBao snapshot, Wiki data restore and secret rotation each keep their own evidence, with no live restore, rotation or receiver created here (C-02, C-15).
- **AC-0042**: The Docker changes of the v6.1 P12 run are bound to their documents, QA and CI selection: each changed consumer is updated or has a NO_CHANGE reason, the selector reaches each changed provider file, local, hosted, native and live results stay separate, superseded facts stay as dated history next to the current state, closed unmerged proposals are not adopted, no OTLP receiver, secret or port is duplicated, and the single-writer handoff table names each file's owner (C-03).
- **AC-0011**: The contract records the confirmed project ID and repository name, the open visibility and the held creation with their owners, and the isolated containers are removed (C-01, C-03).

##### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | The contract holds and each defect is refused | `check-wiki-consumer.py`, `test_wiki_consumer_contract` | Static contract and ledger; not a resource or a search | After each contract change | Automated |
| C-02 | The crosswalk, decision and backlog match the sources | Review of the package references and repository documents | Reviewer reading | Before delivery | Observation |
| C-03 | Documents meet their profiles and links | Metadata, link and lifecycle checks | Static structure | After document changes | Automated |
| C-04 | Source refs, revisions, rights and trees are as recorded | GitHub API reads of branches, trees, `.gitmodules` and LICENSE | Read on 2026-11-30; later commits move the refs | When a source revision is recorded | Observation |
| C-05 | Engines and the server B model are as recorded | Read-only reads on server A and calls to server B Ollama | One host view at one time; no write to a live service | Before delivery | Observation |
| C-07 | The dispatch binding, definition and policy hold | `check-wiki-dispatch.py`, `test_wiki_dispatch` | Static definition and pure policy; not a live engine | After each dispatch change | Automated |
| C-08 | The definition imports into the running n8n version | `HYHOME_INTEGRATION=1` run of `test_wiki_dispatch.IsolatedN8nImportTests` | Throwaway container without network; not the live n8n | After each definition change | Automated |
| C-09 | The access contract and retrieval states hold | `check-wiki-access.py`, `test_wiki_access` | Static contract, policy files and synthetic cases; not a live API | After each access change | Automated |
| C-10 | The OpenBao policies behave as designed | `HYHOME_INTEGRATION=1` run of `test_wiki_access.IsolatedOpenBaoTests` | Throwaway dev server without network; not the live OpenBao | After each policy change | Automated |
| C-11 | The operations contract and rules agree | `test_wiki_operations` static tests | Static contract and rule text | After each operations change | Automated |
| C-12 | The rules behave as designed | `test_wiki_operations.WikiAlertRuleNativeTests` with the running Prometheus image | Synthetic series in promtool; not live alerts | After each rule change | Automated |
| C-13 | Restore reproduces the data without deleted bodies | `HYHOME_INTEGRATION=1` run of `test_wiki_operations.IsolatedRestoreDrillTests` | Throwaway containers with synthetic rows; not the live services | After each restore-path change | Automated |
| C-14 | Agent and provider surfaces stay consistent | `provider_surface_renderer.py --check`, `check-agent-governance-contract.py` | Static repository surfaces | After an agent document change | Automated |
| C-15 | Producer handoffs hold at the current version | All Wiki checkers and tests, including the opt-in isolated classes, on the current `main`; read-only live regression reads | Current source and isolated containers; not the Wiki application | At each integration attempt | Automated |
| C-16 | The product flow works end to end | Real requests through the Wiki application from Hermes A and OpenClaw B, failure injection and an independent restore | The Wiki application and both hosts | When the Wiki application exists | Observation |
| C-06 | The definitions behave as designed in isolation | `HYHOME_INTEGRATION=1` run of `test_wiki_shared_resources` on throwaway containers from the running images | Synthetic data and dummy keys; not the live services | After each definition change | Automated |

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
