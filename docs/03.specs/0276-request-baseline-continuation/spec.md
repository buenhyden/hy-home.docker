---
title: 'Request Baseline Continuation'
version: 0.35.0
type: sdlc/spec
status: approved
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-12-03'
layer: specs
artifact_id: 'SPEC-0276'
parent_ids:
- 'REQ-0004'
- 'REQ-0005'
- 'REQ-0024'
- 'REQ-0026'
- 'REQ-0027'
- 'AD-0004'
- 'AD-0030'
created: '2026-11-30'
---

# Request Baseline Continuation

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

Continue the request-baseline and reconciliation record of SPEC-0212, which reached the Stage 03 limit of 128 Task records on 2026-11-30. New request-baseline, D-series follow-up and SPEC-0212 closeout work is recorded here; SPEC-0212 keeps its history and its open Tasks.

##### Consumers

The owner, later D-series and closeout prompts, and readers tracing a SPEC-0212 criterion to its current state.

#### Scope

##### In Scope

- The SPEC-0212 closeout of 2026-11-30 (TSK-0001): finished, superseded and re-observed Tasks.
- Later request-baseline work that would otherwise need a new SPEC-0212 Task, including the Codex request-brief binding defect found by the TSK-0106 probe on 2026-11-30 (TSK-0002), and the research submission retry that refused the 2026-11-29 DevOps report (TSK-0003), and the C02A-HOOKS hook contract and cost repair of package 3.2.0 (TSK-0004), and the C03-PARALLEL replacement of the external CLI worker with native subagents (TSK-0005), and the C03A-SKILLS scope and content alignment of the canonical skills (TSK-0006), and the C04 analysis candidate expiry repair (TSK-0007), and the C05 document ownership split (TSK-0008), and the C06 reference, version and lifecycle contracts (TSK-0009), and the C07 resolution equivalence and change-closure selection (TSK-0010), and the C08 runner and automation-actor record (TSK-0011), and the C09 observation states (TSK-0012), and the C10 product boundaries (TSK-0013), and the C11 cutover consumers (TSK-0014), and the C12 readiness judgement (TSK-0015), and the LLM Wiki v6.5 P12-I01 re-review (TSK-0016) and P12-L01 re-disposition (TSK-0017), and the P12-T01 readiness refresh (TSK-0018), and the P12-T02 alias fencing and resource re-judgement (TSK-0019), and the P12-T03 durable dispatch intent (TSK-0020), and the P12-T04 state backup and restore binding (TSK-0021), and the P12-T05 handoff currency (TSK-0022), and the C01 to C12 re-review of 2026-12-03 (TSK-0023), and the LLM Wiki v6.7 P12-I01 re-review (TSK-0024) and P12-L01 re-disposition (TSK-0025), and the P12-T01 readiness refresh (TSK-0026), and the P12-T02 Kafka no-allocation record (TSK-0027), and the P12-T03 dispatch engine re-review (TSK-0028), and the P12-T04 recovery re-review (TSK-0029), and the P12-T05 handoff currency (TSK-0030), and the D-WS workspace baseline of task prompt package v11 (TSK-0031), and the D-NET Crawl4AI machine API gate, `web-access-error/1` and interface delta of the same package (TSK-0032).

##### Out of Scope

- Rewriting terminal SPEC-0212 records or earlier owner acceptances.
- Work owned by another package (SPEC-0271 to SPEC-0275).

#### Behavior Contract

##### Inputs and Outputs

- Input: the owner's decisions in chat and read-only observations.
- Output: SPEC-0212 Task states that match their criteria, with each change recorded in a Task of this package.

##### Failure Behavior

- A criterion whose evidence cannot support acceptance stays pending or keeps its Task open; no gate is relaxed.

#### Acceptance Criteria

##### Criteria

- **AC-0001**: Each SPEC-0212 Task the closeout touches has a state and criterion disposition that match its evidence and the owner's decision, with the reason recorded (C-01).
- **AC-0002**: Each new observation names its source, time and result (C-02).
- **AC-0003**: A session whose sandbox cannot write the private brief binding can bind its brief through the edit hook with the same validation, an invalid or non-regular draft is refused with its reason, and the same Codex probe that failed in TSK-0106 E16 passes the first-edit gate (C-03).
- **AC-0004**: After a `source_quality` refusal, the research submission prompt tells the agent to resubmit with the report_path of its first call, never the stored report path from the result, and the deploy tests hold that text (C-04).
- **AC-0005**: A matching hook rule adds a short message naming its title, rule id and rule file instead of its document, one event's advisory guidance stays within 2 KiB and names what it omits, and a denial is evaluated every time; the SDLC owner path, the full-SHA action pin, the Hangul heading exemption, the parity check closure and the Stop rule's `enabled` match their owners, and every enabled rule is an active document; the dispatcher reads at most 1 MiB plus one byte and refuses a larger pre-tool input; the capture failure log keeps two private generations of at most 64 KiB and about 30 days and is read from its tail; a post-edit linter that is not installed is reported as NOT_RUN once per session, never as a pass; and the Stop hook timeout follows its measured cost (C-05).
- **AC-0006**: The dispatcher starts no model CLI and calls no model API: a provider unit is refused, a native unit is claimed only when the bound brief allows dispatch to every owned path and its leases are free, the parent hands the envelope to a native subagent of its own session, and settle records the provider-reported child id and refuses a change outside every unit's owned paths, a moved HEAD and a lost lease; release cancels, integrate runs the checks once every unit settled, and shell command units, leases, fencing, cancellation and integration keep working; two real native children of one parent run overlapping on disjoint owned paths and settle and integrate (C-06).
- **AC-0007**: The infra-validate helper refuses a run without a scope, lints only the changed tracked infra shell and YAML files for `--paths` or `--base`, renders the root Compose graph only when a changed path is a graph input and names it, keeps `--full` as an explicit audit and keeps its safe snapshot, secret exclusion, timeouts and no-service-start; the skills whose text required superseded document links, version history as the reference, a retired generator narrative, a historical ADR or the retired CLI worker envelope follow the current contracts; every one of the 24 skills has a recorded disposition and the canonical, Claude and OpenAI surfaces still match (C-07).
- **AC-0008**: An analysis candidate expires 90 days after creation or 30 days after its decision, whichever comes first, with no extension for a Task link or a pending promotion; its outbox row goes with it, and every review, promotion, retry, link and effect step applies that expiry first, so a 120-day pending promotion and a 38-day linked candidate leave without being promoted; the memory, capture and analysis stores keep their separate roles, and each refuses an existing database holding a table it does not own, read-only and before any pragma, DDL or migration, leaving that database byte-for-byte unchanged (C-08).
- **AC-0009**: Each mixed workspace rule has one owner: reference direction in `document-relations.md`, version grammar in `document-versioning.md`, check routing in `validation-routing.md`, and shared memory, session observability and task execution in their own maintenance guides, each registered and created before any reference; the source documents keep only their own responsibility and point to the new owner instead of restating it; the two vocabularies define each term once; agent governance no longer names Git history as the record of removed content; durable documents and configuration that cited docs02 for current product behaviour cite the docs05 owner that now holds it; and no rule meaning changes in the move (C-09).
- **AC-0010**: The shared document core 1.1.0 and the Docker payload adapter stay separate and unchanged; the workspace reference contract 1.0.0 is adopted unchanged with a local adoption binding, and one check classifies each link and frontmatter relation and refuses a durable document's reference into `docs/02.architecture` or `docs/03.specs` (except exact anchor-free stage-root navigation), a reference into `_workspace`, a Spec, Plan or Task reference from outside its package and a temporary-architecture reference from outside its bundle, reporting each exact unchanged pre-existing temporary-to-temporary reference listed for P17 removal as PENDING_DISPOSITION rather than PASS; durable profiles take only durable parents; document versions are strict `X.Y.Z`; each lifecycle status maps to one common phase; Release stays a product operation, not a document stage; and no SSH-only acceptance gate remains (C-10).
- **AC-0011**: A later PASS resolves an earlier non-PASS on the same Work Unit only with the same Check or a declared equivalent one (same method, the same tool at an equal or newer version, the same or an extended command, and the earlier row named), so an equivalent new observation closes an old obligation while a newer review of unrelated content, another tool, an older version or a narrower command never does and the original rows keep their text; and a change confined to the wiki consumer contract selects the checks of that contract's real consumers instead of the broad infrastructure, document and Compose suites, while every consumer that reads it is still selected; and the hosted docs-reference-direction gate and the local docs-traceability gate record listed pending-disposition references as PENDING_DISPOSITION in its evidence, never as PASS, with the required verdict accepting only PASS and PENDING_DISPOSITION (C-11).
- **AC-0012**: GitHub governance records the runners, automation actors, events, base and head, credentials, required check and merge path as observed, marks configured but inactive actors not applicable, keeps every job GitHub-hosted with the PR candidate and main-push security jobs not repeating each other, and requires an Action pin change to move the workflow SHA and its contract allowlist entry together while a failed or cancelled candidate never counts as success (C-12).
- **AC-0013**: The observe report keeps the existing forecast, active and elapsed split and read-only reading, and shows as separate states the scheduled timers' last trigger, next run and last result, analysis runs by trigger, the expiry backlog and promotion outbox, native as well as shell dispatch runs, and the forecast's completed sample labelled `insufficient sample` below 20 as a state rather than a missing feature; runtime timeouts, retries, queue and capacity limits and loop guards stay apart from forecasts, and the P16 ledger rows reflect current observations (C-13).
- **AC-0014**: The Wiki consumer checker refuses a Wiki allocation that names a workspace agent store (memory, capture, capacity) or another owner's database or schema and keeps the Wiki provision identity its own; the inactive Wiki dispatch runs against an API stub with one keyed submit and a reconcile without resend, and a Code node inside the hardened external runner cannot reach the environment, host modules, peers or egress, while a wrong runner token runs nothing; Compose selection keeps its explicit dependency closure without a whole-stack start; and the operations owners name who closes the private readiness, the registry binding, the live allocation and the removal of the locked R2 memory copies after their lock ends, without deleting them early (C-14).
- **AC-0015**: After a numbering cutover the Registry names the closed namespace's last commit, so allocation and the history check read only the active namespace and a new SPEC-0001 can be issued without knowing the earlier numbers; a closed-namespace package leaves only when none of its members is open, so unfinished obligations such as SPEC-0274 keep blocking; no real number changes before P17, and the locked R2 copies and foreign worktrees stay required conditions (C-15).
- **AC-0016**: The P16 ledger corrects stale unobserved entries and judges the P08, P10 and P12 acceptances, the hooks, skills and SQLite purpose boundaries and the open product conditions with registration, synthetic checks, recorded past observation, current direct observation and owner acceptance kept apart; it states `P17_READY:false` with every open reason (locked R2 copies, the Wiki integration, open Stage 03 packages, the representative skill run) and hides none behind a disposition (C-16).
- **AC-0017**: The accepted Docker engine, runner, resource and operations features of the Wiki consumption contract are re-judged against current evidence: each keeps or changes its disposition with its source acceptance, current evidence and owner; completed work is not re-implemented, no improvement is claimed without a same-baseline measurement, a green backup is not taken as Wiki or memory protection, and the separate memory ledgers stay apart (C-17).
- **AC-0018**: The legacy, deprecated and retired Docker engine, runner, resource and operations items are re-judged against their current direct, indirect and dynamic consumers and retention duties: each keeps or changes its disposition with its evidence and owner; no retired item (Nginx gateway, `COMPOSE_FILE` overlays, runner data volumes, `blog-data-handoff`) is restored, nothing in use is removed on a string search alone, and `opsflow_dev`, the shared memory and the dedicated networks stay as they are (C-18).
- **AC-0019**: The Docker readiness map for the Wiki is refreshed against current evidence: preparation contracts, declared resources, recorded operation results and this run's direct observations are kept apart for each area, a sample namespace, a schema PASS or an HTTP 200 is not taken as operation or Wiki acceptance, resolved items are reused rather than re-implemented, and the open integration, allocation and readiness gaps stay with their owners (C-19).
- **AC-0020**: The Qdrant alias switch requires a monotonic fencing token from the publisher lease and refuses, before any write and under the single-publisher lock on the one host that holds the management key, a token not greater than the highest one accepted or a ledger whose published generation is not the expected one; the embedding model's full digest, output dimension and preprocessing are observed against the recorded contract without forcing a re-index; and the other Wiki resource items keep dispositions without live allocation, model installs or reassignment of existing resources (C-20).
- **AC-0021**: The Wiki dispatch workflow persists its sender intent (original key, body and digest, deadline, attempt, next_attempt_at) in the n8n Data Table the owner chose before any submit, sends nothing when that write fails, reuses an open intent's key and body on later runs and days, reconciles an unknown outcome by key without resending in the same run, resends the same key and body only after an authoritative 404 for that key, and stores a Retry-After time without shortening it; the public workflow stays inactive and unbound, with no Code node or second runner (C-21).
- **AC-0022**: The Wiki operations contract gives the n8n dispatch intent store and the Qdrant alias fence ledger a backup class, mechanism and restore rule; the restore order keeps or safely recreates the fence ledger before an alias publication and sets restored open dispatch intents to reconcile before any resend; the existing secret, access, backup and restore evidence keeps its scope, with no live restore, snapshot decrypt, secret read or rotation (C-22).
- **AC-0023**: The direct consumer documents of the P12-T02 to P12-T04 changes state the current alias fencing and dispatch intent behaviour, no current document repeats the replaced statements, each file keeps its single writer, and every open Wiki item is handed to its owner with its environment axis (local, isolated, hosted, live) and resume condition, without marking live, product or P17 work complete (C-23).
- **AC-0024**: A re-review of C01 to C12 against `main` on 2026-12-03 records each requirement as done, divergent or owner-held; the capture store refuses, read-only and before any pragma or write, a store that already holds another workspace's events (D04A, owner decision); the C02A capture bounds are recorded with their code; and the P16 ledger states the 2026-12-03 readiness, without re-running merged work or P17 (C-24).
- **AC-0025**: The accepted Docker Wiki-consumption features are re-judged for LLM Wiki v6.7 against `main` on 2026-12-03: the counterexamples of SPEC-0274 TSK-0008 are judged with the fences, dispatch intent and restore binding of SPEC-0274 TSK-0011 to TSK-0013 and this package's TSK-0019 to TSK-0022, the consumer changes since TSK-0016 (n8n-worker metrics network, Grafana criteria 32 and 33, the Kafka non-adoption) keep or change a disposition with evidence, and no merged work is re-implemented, no improvement is claimed without a same-baseline measurement, a green backup is not taken as Wiki or memory protection and the memory ledgers stay apart (C-25).
- **AC-0026**: The legacy, deprecated and retired Docker Wiki-consumption items are re-judged for LLM Wiki v6.7 against `main` and this host on 2026-12-03: each keeps or changes its disposition with its consumers and evidence; the `N8N_RUNNERS_ENABLED` setting that the installed n8n 2.49.7 marks safe to remove leaves its only consumer, the isolated runner harness, whose task request timeout no longer expires before the runner's readiness retry; no retired item is restored, nothing in use is removed on a string search alone, and `opsflow_dev`, the shared memory and the dedicated networks stay as they are (C-26).
- **AC-0027**: The Docker Wiki readiness map is refreshed for LLM Wiki v6.7 against `main` and this host on 2026-12-03: declarations, recorded operation and this run's direct observation stay apart per area; the fence, dispatch intent and restore binding accepted in TSK-0019 to TSK-0022 are reused as implemented without being taken as live allocation; the n8n worker readiness is observed directly; the HOME Kafka baseline (single KRaft broker, replication 1, PLAINTEXT, Kafbat broad read, HOME CDC and Connect retired, NET-W02-H04 NO_CHANGE) is recorded with no Wiki topic, group or credential and no Wiki readiness inferred from it; and the server display names are added to the host identity without changing a stable ID, endpoint, client or secret reference (C-27).
- **AC-0028**: The Wiki resource contract is re-judged for LLM Wiki v6.7: the fence, model identity, namespace refusals, payload index and private readiness acceptances of TSK-0019 are reused; the Wiki consumer checker refuses any Wiki resource on the Kafka broker, its init job, its exporter or its UI while Kafka is not selected, with a witnessed RED and GREEN; the contract records the non-adoption and the messaging owner's issuing boundary for a later selection; and no topic, group, principal, ACL, retention, network or live Wiki resource is issued (C-28).
- **AC-0029**: The Wiki dispatch engine is re-judged for LLM Wiki v6.7 against `main` and the installed n8n 2.49.7: the durable sender intent, HTTP outcome wiring and runner applicability accepted in TSK-0020 are reused after the isolated import, API stub and runner suites run again on the installed images; the node allowlist is shown to refuse Kafka and Code nodes, so no Kafka trigger or second dispatcher can enter the workflow while Kafka is not selected; the public workflow stays inactive and unbound; and the Opsflow, Hermes and Notifier contracts and networks stay as they are (C-29).
- **AC-0030**: The Wiki secret, backup, restore and telemetry contracts are re-judged for LLM Wiki v6.7 against `main` and this host: the data classes, restore order, fence ledger and dispatch intent binding, access validator and alert contracts accepted in TSK-0021 are reused; a green backup job, the dev stanza's backups and the declared receivers are recorded apart from any Wiki backup or restore, which do not exist yet; the Wiki OTLP receiver stays PLANNED_OUTPUT and is not met by the Hermes, OpenClaw, quality or k8s receivers; and Kafka, which is not selected, adds no data class, restore step or receiver (C-30).
- **AC-0031**: The direct consumer documents of the LLM Wiki v6.7 P12 changes (TSK-0024 to TSK-0029) are current: each change has its consumer updated or a NO_CHANGE reason; RUN-0112 hands off the Kafka non-adoption, the checker refusal and the issuing boundary for a later selection without making the unselected path block other work; local, isolated, hosted and live results stay apart; and the P16 ledger keeps `P17_READY:false` on the locked R2 copies and the Wiki integration, without counting a date, a public check or a PR as their completion (C-31).
- **AC-0032**: The D-WS workspace baseline of task prompt package v11 is recorded against `main` on 2026-12-03: the baseline, the reused completion evidence and the open residuals (D09 criteria 104 and 105, SPEC-0274 AC-0032 to AC-0034, this package's AC-0025 to AC-0031) are listed with their owners and the next prompt that consumes them; the stale D09 signature sentence is corrected without accepting criterion 105; representative document, Compose and selector changes select only their checks under the always-present aggregate gate and no workflow is path-filtered; the staging README states the R169 to R172 cleanup rule; and no merged work, D13 product or retired D14 item is re-opened (C-32).
- **AC-0033**: D-NET of task prompt package v11: the current root closure and the interface ledger agree with the gate added; `crawl4ai-api` admits only `POST /crawl` on `crawl4ai.hy.home.arpa` through `crawl4ai-gate`, which authenticates each consumer by its own revocable bearer, holds the only upstream token, refuses caller config and non-public URLs, never retries and returns each URL's outcome by `web-access-error/1`; monitor, token, UI, browser and raw 11235 stay unrouted; POL-0091-R9 is superseded by the confirmed Q07 decision; and the loopback removal and consumer moves are handed to D-CLIENT and D-N8N (C-33).

##### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| C-01 | Task states and criterion dispositions are valid and traceable | Document metadata, corpus lifecycle and link checks | Document structure | After each change | Automated |
| C-02 | New observations are real | Prometheus, systemd and journal readbacks named in each row | Read-only observation at the stated time | When an observation is recorded | Observation |
| C-03 | The sandbox bind route works | `request_brief` unit tests, hook routing suites, governance contract, and the TSK-0106 Codex probe | Unit fixtures and one native Codex run on this host | After the change | Automated and observation |
| C-04 | The retry instruction is unambiguous | `hermes-blog-ingestion` deploy tests | Prompt text; not a live Hermes run | After the change | Automated |
| C-05 | Hook rules, dispatcher bounds and capture log behave as stated | Hook rule, capture, observe and routing suites, native parity test, governance contract and a local timing run | Unit fixtures, the real dispatcher on temporary state, and this host's timing | After the change | Automated and observation |
| C-08 | Candidate expiry cannot be extended and no store opens another's database | Session capture, analysis, observe and memory suites, and a read-only guard pass over this host's three stores | Synthetic temporary stores only | After the change | Automated |
| C-09 | Each rule has one owner and durable documents stand on current owners | Document lifecycle, metadata, alignment and command link checks, governance contract, renderer `--check`, and a census of durable links to docs02 | Repository documents only | After each change | Automated |
| C-10 | Durable documents never depend on temporary artifacts and contracts validate with one rule set | Reference-direction check, document metadata and link checks, registry and contract tests | Repository documents and contracts only | After each change | Automated |
| C-11 | Equivalent observations resolve and selection follows real consumers | Generation 7 Evidence tests, corpus lifecycle, gate contract and runner tests, and a before/after selection comparison for one wiki contract change | Repository records and the gate contract; hosted CI for the changed profile | After each change | Automated and observation |
| C-12 | The recorded runners, automation actors and required check match the repository | Read-only `gh api` reads of protection, Actions permissions and security fixes, workflow and Action pin comparison, pull request history, document checks | Remote settings read at the stated time; repository files | After the change | Observation and automated |
| C-13 | The observe report shows execution, waiting, schedule and expiry as separate states and the P16 ledger matches current observations | Selected observe and forecast regressions, a real read-only observe report and unit reads, document checks | Temporary stores and fake journal and timers; this host's stores and units | After the change | Automated and observation |
| C-14 | Product boundaries hold: Wiki resources stay out of workspace stores and other owners' namespaces, the n8n dispatch and runner boundaries behave in isolation, Compose selection keeps its explicit dependency closure, and the owners of the remaining Wiki and R2 conditions are recorded in the operations owners | Selected Wiki consumer, Wiki dispatch (with owner-approved isolated containers) and Compose consumer regressions, a read-only private readiness run and a plan without start, document checks | Repository and this host; throwaway containers removed | After the change | Automated and observation |
| C-15 | Allocation, the history check and package retirement read the current namespace, and active obligations still block the cutover | Selected identity history, Spec Package and Registry regressions, a throwaway-worktree rehearsal, a read-only retirability count, document checks | Repository and a removed throwaway worktree | After the change | Automated and observation |
| C-16 | The P16 ledger shows current readiness with separate fields and keeps `P17_READY:false` while conditions are open | Read-only current observations (store guards on copies, observe report, private readiness, this session's hooks), document checks | This host and session | After the change | Observation and automated |
| C-17 | Each accepted Docker engine, runner, resource and operations feature has a current disposition; no improvement is claimed without a same-baseline measurement | Wiki suites, read-only current observations, document checks | Repository and this host | After the change | Automated and observation |
| C-18 | Each legacy, deprecated or retired Docker engine, runner, resource and operations item has a current disposition with its consumers and retention; nothing retired is restored and nothing in use is removed | Runner isolation tests, read-only repository and host observations, document checks | Repository and this host | After the change | Automated and observation |
| C-19 | The Docker Wiki readiness map shows each area with preparation, declared resources, recorded operation and current direct observation apart | Preparation and Wiki suites, read-only repository and host observations, document checks | Repository and this host | After the change | Automated and observation |
| C-20 | A late Qdrant alias publisher is refused at the mutation boundary, the embedding model identity matches the recorded contract, and the remaining resource items keep their dispositions | Shared-resource regressions with RED and GREEN, read-only Ollama observations, document checks | Repository, temporary ledgers and the user-confirmed model host | After the change | Automated and observation |
| C-21 | The Wiki dispatch stores its sender intent before the first send, reuses the original key and body across runs, resends only after an authoritative 404 and keeps Retry-After durably | Dispatch checker and policy regressions with RED and GREEN, owner-approved isolated n8n runs against a loopback stub | Repository and throwaway containers from the installed n8n image | After the change | Automated |
| C-22 | Every Wiki state store has a backup class, mechanism and restore rule, and the restore order keeps the fence ledger and reconciles restored dispatch intents | Operations contract regressions with RED and GREEN, the Wiki suites, document checks | Repository | After the change | Automated |
| C-23 | Direct consumer documents state the current fencing and dispatch behaviour, and every open Wiki item has an owner, an environment axis and a resume condition | Document checks and a search for stale statements | Repository | After the change | Automated and review |
| C-24 | The C01 to C12 requirements are met or carry an owner, the capture store refuses another workspace's store before any write, and the ledger states the current readiness | Capture store regressions with RED and GREEN, the store suites, document checks and a read-only audit | Repository | After the change | Automated and review |
| C-25 | Each accepted feature keeps or changes its disposition with source acceptance, current evidence and owner, and open Wiki items stay with their owners | The Wiki suites, private readiness, backup and memory observation, document checks and a read-only review | Repository and host observation | After the change | Automated and review |
| C-26 | Each item keeps or changes its disposition with consumers, retention and evidence, the deprecated setting is gone from its only consumer, and the isolated runner tests pass repeatedly | Repository and host search, the isolated runner tests before and after, the Wiki suites and document checks | Repository and host observation | After the change | Automated and review |
| C-27 | Each area keeps declaration, recorded operation and direct observation apart, the Kafka baseline is recorded without implying Wiki readiness, and the host identity carries the display names with stable IDs unchanged | Repository and host observation, the interface policy check and tests, the preparation and Wiki suites, document checks | Repository and host observation | After the change | Automated and review |
| C-28 | Kafka stays unallocated for the Wiki and the checker refuses a Wiki resource on it, and the reused resource acceptances stay valid | The consumer contract tests with RED and GREEN, the Wiki suites, a read-only model observation and document checks | Repository and host observation | After the change | Automated and review |
| C-29 | The accepted dispatch behaviour still holds on the installed images, Kafka and Code nodes are refused, and the workflow stays inactive and unbound | The isolated dispatch suites, a checker probe, the Wiki suites and document checks | Repository and isolated runtime | After the change | Automated and review |
| C-30 | Each protection axis keeps declaration, recorded operation and direct observation apart, no green job or other receiver is taken as Wiki protection, and no restore, rotation or receiver change is made | The access checker, the Wiki suites, host observation of the backup, the dev stanza and Alloy, document checks | Repository and host observation | After the change | Automated and review |
| C-31 | Every v6.7 P12 change has its consumer updated or a NO_CHANGE reason, RUN-0112 hands off Kafka, and P17 stays false with its owners | A consumer search per change, document checks and the ledger read | Repository | After the change | Automated and review |
| C-32 | The baseline, residual owners and handoff are recorded, check selection stays scoped with failures reaching the aggregate, and the staging cleanup rule matches its owner | Selector `--explain` on representative diffs in a throwaway worktree, the workflow trigger read, document checks | Repository | After the change | Automated and review |
| C-33 | Only POST /crawl reaches the crawler through the gate with per-consumer bearers, no retry and classified outcomes, and the ledger and route match | `test_crawl4ai_gate`, `check-interface-policy.py`, `test_interface_policy`, Compose, hardening and catalog checks, HOME probes through Traefik | Gate unit fixtures and HOME on server A; not the native clients or n8n | After a gate, route or ledger change | Automated and observation |
| C-07 | Scoped infra checks and current skill contracts | Helper and routing suites, renderer `--check`, governance contract and document checks | Unit fixtures with stub tools; no Docker service starts | After the change | Automated |
| C-06 | Native units are brokered, not spawned, and two real children integrate | `work_dispatch`, `dispatch_process`, observe and analysis suites, manifest and governance checks, and one native run of two children in this session | Unit fixtures and this Claude Code session's Agent children | After the change | Automated and observation |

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
