---
title: 'Request Baseline Continuation Plan'
version: 0.81.0
type: sdlc/plan
status: approved
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
updated: '2026-12-15'
layer: specs
artifact_id: 'SPEC-0276-PLAN-0001'
parent_ids:
- 'SPEC-0276'
created: '2026-11-30'
---

# Request Baseline Continuation Plan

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

Delivers [SPEC-0276](spec.md): the SPEC-0212 closeout and a home for later request-baseline work.

##### Constraints

- Fact: SPEC-0212 holds 128 Task records, the Stage 03 limit.
- Authority: the owner chose on 2026-11-30 to close what is done, re-check what can be observed, dispose of the 2026-11-15 P-series and open this package.

#### Dependencies

##### Prerequisites

SPEC-0212 and its Plan.

##### Shared Resources

SPEC-0212 Task files touched by W1; no runtime state.

#### Work Breakdown

##### Work Units

| Work Unit | Outcome | Depends On | Owner | Write Scope | Acceptance | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | Close or cancel the finished and superseded SPEC-0212 Tasks and record the observations that resolve open rows | None | TSK-0001 | SPEC-0212 Task files named in TSK-0001, this package, the Stage 03 index, the Registry | AC-0001, AC-0002 | C-01, C-02 |
| W2 | Let the edit hook bind a sandboxed session's draft, name the route in AGENTIC-R51 and the Codex adapter, and rerun the Codex probe | None | TSK-0002 | `scripts/lib/hooks/request_brief.py`, its test, `.agents/governance/agentic.md`, `.codex/provider.md`, TSK-0106, this package | AC-0003 | C-03 |
| W3 | Name the first call's report_path in the research retry instruction and test it | None | TSK-0003 | The research submission prompt and its deploy tests, this package | AC-0004 | C-04 |
| W4 | Shorten hook rule messages and bound one event's advisory, align the changed rules with their owners, bound dispatcher input and the capture failure log, report missing post-edit linters as NOT_RUN, and set the Stop timeout from its measured cost | None | TSK-0004 | `scripts/hooks/`, `scripts/lib/hooks/session_capture.py` and `folder_guides.py`, `scripts/operations/observe.py`, the changed hook rules, the Registry and both native hook files, their tests, `.github/workflow-contract.yml`, TSK-0106, this package | AC-0005 | C-05 |
| W5 | Replace the external CLI worker with native subagent units brokered by claim, settle, release and integrate, retire the provider module and egress path, and run two real native children | None | TSK-0005 | `scripts/operations/work_dispatch.py`, `scripts/lib/ops/dispatch_process.py`, `scripts/lib/ops/dispatch_providers.py` (deleted), `scripts/operations/observe.py`, `scripts/manifest.yaml`, their tests, `.github/workflow-contract.yml`, `.agents/governance/environment-constraints.md`, `docs/00.workspace/06.maintenance/harness-maintenance.md`, TSK-0110, TSK-0114, this package | AC-0006 | C-06 |
| W6 | Scope the infra-validate helper and align seven skill texts with the current contracts | None | TSK-0006 | `.agents/skills/infra-validate/`, the seven changed `SKILL.md` files, the routing tests, this package | AC-0007 | C-07 |
| W7 | Make one candidate expiry that the outbox and Task links cannot extend, applied before every analysis step, and refuse a foreign database before any store change | None | TSK-0007 | `scripts/operations/session_analysis.py`, `scripts/lib/hooks/session_capture.py`, `scripts/operations/agent_memory.py`, their tests, `.agents/governance/environment-constraints.md`, this package | AC-0008 | C-08 |
| W8 | Split mixed docs00 and agent rules into single owners, dedupe the vocabularies, and move current product knowledge from docs02 to its docs05 owner with its durable consumers | None | TSK-0008 | `docs/00.workspace/`, the changed `.agents/` governance and knowledge documents, `docs/99.templates/registry.json`, the docs05 owners and durable consumers named in TSK-0008, this package | AC-0009 | C-09 |
| W9 | Remove durable dependencies on temporary artifacts, adopt the reference contract with a direction check and pending-disposition list, and map lifecycle statuses to common phases | None | TSK-0009 | durable documents named in TSK-0009, `docs/99.templates/registry.json`, `docs/99.templates/01.contracts/`, `scripts/lib/document_governance/`, `scripts/validation/check-document-links.py`, their tests, `.github/workflow-contract.yml`, `docs/00.workspace/03.process/document-relations.md`, this package | AC-0010 | C-10 |
| W10 | Resolve on declared equivalence instead of identical Check text, and select checks from the changed contract's real consumers | None | TSK-0010 | `scripts/lib/document_governance/spec_packages.py`, `scripts/lib/gate/ci_gate_contract.py`, `.github/workflow-contract.yml`, their tests, `docs/00.workspace/03.process/sdlc.md`, the glossary, SPEC-0212 TSK-0106, this package | AC-0011 | C-11 |
| W11 | Record the observed runners and automation actors and the Action pin pairing rule | None | TSK-0011 | `docs/00.workspace/03.process/github-governance.md`, this package | AC-0012 | C-12 |
| W12 | Show schedule, expiry, forecast sample and native dispatch states in the observe report and refresh the P16 ledger | None | TSK-0012 | `scripts/operations/observe.py`, its tests, `.agents/governance/environment-constraints.md`, `docs/00.workspace/06.maintenance/session-observability.md`, SPEC-0212 TSK-0114, this package | AC-0013 | C-13 |
| W13 | Close the Docker-owned product boundaries: Wiki namespace checks, isolated dispatch and runner runs, Compose model confirmation, and the owners of the remaining Wiki and R2 conditions | None | TSK-0013 | `scripts/validation/check-wiki-consumer.py`, `tests/validation/test_wiki_consumer_contract.py`, `tests/validation/test_wiki_dispatch.py`, RUN-0021, RUN-0112, this package | AC-0014 | C-14 |
| W14 | Make allocation, the history check and package retirement read the current namespace, rehearse SPEC-0001 issuance, and refresh the P17 conditions | None | TSK-0014 | `scripts/lib/document_governance/identity_history.py`, `metadata/reference.py`, `spec_packages.py`, the profile schema, their tests, DOCUMENTATION-PROTOCOL, SPEC-0212 TSK-0114, this package | AC-0015 | C-15 |
| W15 | Judge current readiness and close the traceability table in the P16 ledger | None | TSK-0015 | SPEC-0212 TSK-0114, this package | AC-0016 | C-16 |
| W16 | Re-judge the accepted Wiki-consumption features for P12-I01 of LLM Wiki v6.5 | None | TSK-0016 | This package | AC-0017 | C-17 |
| W17 | Re-judge the legacy and retired Wiki-consumption items for P12-L01 of LLM Wiki v6.5 | None | TSK-0017 | This package | AC-0018 | C-18 |
| W18 | Refresh the Docker Wiki readiness map for P12-T01 of LLM Wiki v6.5 | None | TSK-0018 | This package | AC-0019 | C-19 |
| W19 | Fence the Qdrant alias switch and re-judge the Wiki resource contract for P12-T02 of LLM Wiki v6.5 | None | TSK-0019 | `infra/04-data/qdrant/provision/collection.py`, its tests and README, RUN-0112, this package | AC-0020 | C-20 |
| W20 | Persist the Wiki dispatch sender intent and wire its HTTP outcomes for P12-T03 of LLM Wiki v6.5 | None | TSK-0020 | `infra/07-workflow/n8n/workloads/wiki-dispatch/`, `scripts/validation/check-wiki-dispatch.py`, its tests, this package | AC-0021 | C-21 |
| W21 | Bind the new Wiki state to backup and restore and re-judge P12-T04 of LLM Wiki v6.5 | None | TSK-0021 | `infra/09-platform-ops/project-registration/wiki-consumer/operations-contract.json`, its tests, RUN-0112, this package | AC-0022 | C-22 |
| W22 | Align consumer documents and hand off open Wiki items for P12-T05 of LLM Wiki v6.5 | None | TSK-0022 | RUN-0112, this package | AC-0023 | C-23 |
| W23 | Re-review C01 to C12 against main, add the D04A workspace check to the capture store and refresh the P16 ledger | None | TSK-0023 | `scripts/lib/hooks/session_capture.py`, its tests, SPEC-0212 TSK-0114, this package | AC-0024 | C-24 |
| W24 | Re-judge the accepted Wiki-consumption features for P12-I01 of LLM Wiki v6.7 | None | TSK-0024 | This package | AC-0025 | C-25 |
| W25 | Re-judge the legacy and retired Wiki-consumption items for P12-L01 of LLM Wiki v6.7 and remove the deprecated runner setting from the isolated harness | None | TSK-0025 | `tests/validation/test_wiki_dispatch.py`, this package | AC-0026 | C-26 |
| W26 | Refresh the Docker Wiki readiness map for P12-T01 of LLM Wiki v6.7, with the Kafka baseline and the server display names | None | TSK-0026 | `infra/09-platform-ops/service-integration/interface-policy.json`, this package | AC-0027 | C-27 |
| W27 | Re-judge the Wiki resource contract for P12-T02 of LLM Wiki v6.7 and refuse Wiki resources on Kafka while it is not selected | None | TSK-0027 | `scripts/validation/check-wiki-consumer.py`, its tests, `wiki-consumer.json` and its README, this package | AC-0028 | C-28 |
| W28 | Re-judge the Wiki dispatch engine for P12-T03 of LLM Wiki v6.7 on the installed n8n | None | TSK-0028 | `tests/validation/test_wiki_dispatch.py`, this package | AC-0029 | C-29 |
| W29 | Re-judge the Wiki secret, backup, restore and telemetry contracts for P12-T04 of LLM Wiki v6.7 | None | TSK-0029 | This package | AC-0030 | C-30 |
| W30 | Align consumer documents and hand off open Wiki items, including Kafka, for P12-T05 of LLM Wiki v6.7 | None | TSK-0030 | RUN-0112, this package | AC-0031 | C-31 |
| W31 | Record the D-WS workspace baseline, residual audit, check selection and staging cleanup rule of task prompt package v11 | None | TSK-0031 | SPEC-0212 TSK-0052, `_workspace/README.md`, this package | AC-0032 | C-32 |
| W32 | Add the Crawl4AI gate and route, `web-access-error/1`, the retry-free machine chain, the ledger rows and handoffs, and apply on HOME (D-NET v11) | None | TSK-0032 | `infra/08-ai/crawl4ai/`, `infra/01-gateway/traefik/`, root Compose, `infra/09-platform-ops/service-integration/`, secret catalog, `scripts/validation/check-interface-policy.py`, tests, POL-0078, POL/GDE/RUN-0091, m0021 | AC-0033 | C-33 |
| W33 | Apply the SearXNG pin, measure and keep the engine, timeout and suspension settings, add `searxng-gate` with per-consumer budgets and classified results behind `searxng-api`, and document the contract and recovery (D-SEARX v11) | None | TSK-0033 | `infra/08-ai/searxng/`, `infra/01-gateway/traefik/`, root Compose, `infra/09-platform-ops/service-integration/`, the SEC01 ledger, tests, POL-0013, POL-0078, GDE-0079, POL/GDE/RUN-0110, m0021 | AC-0034 | C-34 |
| W34 | Build Firecrawl from the pinned commit with reviewed patches, run it with dedicated stores and egress on HOME, let RedisInsight read its queue store, and record the ledgers and operations documents (D-FIRE v11 stage 1) | None | TSK-0034 | `infra/08-ai/firecrawl/`, `infra/04-data/redisinsight/`, root Compose, `infra/09-platform-ops/`, secret catalog, tests, POL-0078, GDE/POL/RUN-0113, m0021 | AC-0035 | C-35 |
| W35 | Bind every Docker CI Python execution path to CPython 3.14.10 with one pin, a resolved interpreter and contract checks for drift and missing setup (D-CI v12) | None | TSK-0035 | `.github/workflows/`, `.github/workflow-contract.yml`, `scripts/lib/gate/github_workflow_contract.py`, its tests, this package | AC-0036 | C-36 |
| W36 | Put `firecrawl-gate` with its receipt ledger in front of Firecrawl, route it on the retry-free machine chain and apply it on HOME (D-FIRE stage 2) | W34 | TSK-0034 | `infra/08-ai/firecrawl/`, root Compose, Traefik, `infra/09-platform-ops/`, secret catalog, tests, POL/GDE/RUN-0113, GDE-0079, POL-0078, m0021 | AC-0037 | C-37 |
| W37 | Move Hermes to native Windows B: inventory, server-side routes and ledgers (phase 1), plugin port (phase 2), cutover and loopback removal (phase 3) | None | TSK-0036 | `infra/01-gateway/traefik/`, `.env.example`, `infra/09-platform-ops/`, `infra/06-observability/alloy/`, the hermes-blog-ingestion workload, tests, operations documents | AC-0038 | C-38 |
| W38 | Type target refusals and the per-host wait in `firecrawl-gate` and hand the real metric ports and API to D-OBS, D-CLIENT and D-N8N (D-FIRE stage 3) | W36 | TSK-0034 | `infra/08-ai/firecrawl/firecrawl_gate.py`, `tests/validation/test_firecrawl_gate.py`, POL/GDE-0113 | AC-0039 | C-39 |
| W39 | Let a declared, commit-cited replacement of a removed procedure resolve an earlier required non-PASS (SDLC, glossary, `spec_packages`, tests) | None | TSK-0037 | `docs/00.workspace/03.process/sdlc.md`, `docs/00.workspace/01.project/glossary.md`, `docs/99.templates/registry.json`, `scripts/lib/document_governance/spec_packages.py`, `tests/lib/document_governance/test_generation7.py` | AC-0040 | C-40 |
| W40 | Reconcile Windows .22 access to Linux .13 services: ledger dispositions, POL/RUN-0111, the stale-handoff and D-WDB owner rules, the DB handoff and the Windows-side check handoff (D-WLAN) | None | TSK-0038 | `infra/09-platform-ops/service-integration/interface-policy.json`, `scripts/validation/check-interface-policy.py`, `tests/validation/test_interface_policy.py`, POL/RUN-0111 | AC-0041 | C-41 |
| W41 | Retire the HOME OpenSearch and move open-notebook with SurrealDB to the `labs/open-notebook` LAB (owner decisions of 2026-12-05) | None | TSK-0039 | `docker-compose.yml`, `labs/open-notebook/`, `labs/opensearch-cluster/`, `infra/03-security/openbao/secret-catalog.json`, the interface and security-update ledgers, GDE/POL/RUN-0073 and 0080 | AC-0042 | C-42 |
| W42 | Add the Windows operator read-only logins and the PUBLIC CONNECT revoke as on-demand provision jobs, and prove the future LAN DB route in isolation (D-WDB) | None | TSK-0040 | `infra/04-data/mng-db/`, `infra/04-data/dev-db/`, root Compose, secret catalog, interface ledger, POL-0078, GDE-0028 and 0100, tests | AC-0043 | C-43 |
| W43 | Add the app database account onboarding procedure, its read-only plan script and guide (D-WDB stage 2) | None | TSK-0040 | `scripts/operations/app-db-account.py`, `scripts/manifest.yaml`, workflow contract, GDE-0100 and RUN-0100, dev-db and mng-db READMEs, tests | AC-0044 | C-44 |
| W44 | Add the read-only dataset inventory, generalise the write-rate collector with receipts, and revise POL-0102-R7 to the measured SSD gate (D-STORAGE stage 1) | None | TSK-0041 | `scripts/operations/storage-inventory.py`, `scripts/lib/ops/storage_inventory.py`, `scripts/lib/ops/storage_write_rate.py`, `scripts/manifest.yaml`, workflow contract, POL-0102, ops READMEs, tests | AC-0045 | C-45 |
| W45 | Join HOME services with official releases, classify every target, plan the update waves, and add the release-age gate with the Q12 security exception (D-UPGRADE stage 1) | None | TSK-0042 | `scripts/lib/supply_chain/release_age_gate.py`, `scripts/manifest.yaml`, workflow contract, POL-0086, tests | AC-0046 | C-46 |
| W46 | Split the SearXNG API budget into hermes and openclaw under one global total and add measured web engines | None | TSK-0043 | `infra/08-ai/searxng/searxng_gate.py`, `settings.yml`, README, POL/GDE/RUN-0110, tests | AC-0047 | C-47 |
| W47 | Observe the search services from their real surfaces: gate log metrics, search and host rules, dashboard, isolated NuQ restore; no network shared with the Firecrawl API | None | TSK-0044 | rule files, Alloy configs, dashboard, Grafana README, Firecrawl stack test | AC-0048 | C-48 |
| W48 | D-TUNE stage 1: reconcile the service population, compare declared and running limits, take a read-only baseline, decide each running service, and prepare a draft PR of measured CPU-limit changes | None | TSK-0045 | TSK-0045; draft PR #1504 (airflow and observability Compose files) | AC-0049 | C-49 |
| W49 | Wire n8n main and worker to the three gates and add reusable search and collect workflows with a guarded Firecrawl cloud fallback | W45 | TSK-0046 | `infra/07-workflow/n8n/docker-compose.yml`, `infra/07-workflow/n8n/workloads/search-tools/`, `tests/validation/test_n8n_search_tools.py` | AC-0050 | C-50 |
| W50 | Reconcile the Windows client ledger, prepare the HERMES-MOVE-H01 webhook cleanup, and write the Windows work order with the free-credit fallback guards (D-CLIENT stage 1) | None | TSK-0047 | interface ledger; draft PR #1506 (Hermes webhook route, ingress test, workload README) | AC-0051 | C-51 |
| W51 | Classify the 16 Claude Code and Codex access rows, add the fixed-origin agent helper with the self-hosted-first Firecrawl fallback and its budget guard, and design the per-consumer credentials and the agent-to-n8n boundary (D-AGENT stage 1) | None | TSK-0048 | `scripts/lib/ops/agent_service_call.py`, `scripts/operations/agent-service-call.py`, tests, script manifest, workflow contract | AC-0052 | C-52 |
| W52 | Take in the Wiki consumer contracts, confirm the existing Docker-side Wiki base read-only and hand the missing contract fields to the Wiki owner (D-WIKI stage 1) | None | TSK-0049 | `01.tasks/tsk-0049-d-wiki.md` | AC-0053 | C-53 |
| W53 | Recheck the running Firecrawl against `main` for the v15 D-FIRE prompt: services, images, pin, egress refusals and handoffs, with no new acceptance claim | W38 | TSK-0050 | `01.tasks/tsk-0050-d-fire-v15-recheck.md` | AC-0054 | C-54 |
| W54 | Recheck Windows .22 access to Linux .13 against `main` for the v15 D-WLAN prompt: ledger diff, census, host-name probe, listeners and handoffs, with no route change | W40 | TSK-0051 | `01.tasks/tsk-0051-d-wlan-v15-recheck.md` | AC-0055 | C-55 |
| W55 | Give the Attester a persistent cursor with resume against blog-data's queue contract, and map each route to its authenticated producer with an offline cross-credential refusal before any Publisher activation (joint agreement with Hermes and blog-data) | W54 | TSK-0052 | `01.tasks/tsk-0052-attester-queue-fairness-producer-auth.md` | AC-0056 | C-56 |
| W56 | Recheck D-UPGRADE for the v15 prompt: rejoin HOME with the declared services, recheck every target and the security exception against releases since the stage 1 selection, and give every locally built service a versioned local tag checked against its Dockerfile base (oauth2-proxy, k6) | W45 | TSK-0042 | `scripts/lib/supply_chain/local_image_tags.py`, `scripts/lib/supply_chain/ledger_rebind.py`, their tests, the oauth2-proxy and k6 Compose files, the update ledger, `infra/tech-stack.versions.json`, `01.tasks/tsk-0042-d-upgrade.md` | AC-0057 | C-57 |
| W57 | Protect the research pipeline found in the 2026-12-08 analysis: add the Gateway's own online backup to `hyhome-backup.sh` with a host integrity check, let every Attester run leave its result for node-exporter, and alert on a job with no 07:00 KST outcome and on a failing or stopped Attester | W47 | TSK-0044 | `infra/09-platform-ops/restic/bin/hyhome-backup.sh`, `deploy/hermes-attester.service`, `alert_rules.local.infra.yml`, their tests and fixture, POL-0021, the restic and workload READMEs, `01.tasks/tsk-0044-d-obs.md` | AC-0058 | C-58 |
| W58 | D-TUNE stage 2 for the v15 prompt: RabbitMQ one scheduler and a 60 s health check, NuQ PostgreSQL HDD planner values, the `airflow-dag-processor` reservation at its measured need; then per-service approved applies, the `dev-pg` values after W2, load profiles and the before/after comparison | W48 | TSK-0045 | `infra/08-ai/firecrawl/docker-compose.yml`, `infra/07-workflow/airflow/docker-compose.yml`, the update ledger, the service inventory, `tests/validation/test_compose_baseline_gates.py`, `01.tasks/tsk-0045-d-tune.md` | AC-0059 | C-59 |
| W59 | D-N8N for the v15 prompt: an inactive Gmail label ingestion (`gmail.readonly`, producer `gmail`) and an inactive research report email delivery over the registered SMTP with a definite-failure fallback, an inactive per-job Telegram delivery on the same ledger, their ledger DDL and tests; production steps after W3 | W49 | TSK-0046 | `infra/07-workflow/n8n/workloads/research-mail/`, `tests/validation/test_n8n_research_mail.py`, the workflow contract and its test, `01.tasks/tsk-0046-d-n8n.md` | AC-0060 | C-60 |
| W60 | Host ownership realignment: status audit, ownership matrix, Hermes-only ingest with the Publisher off, document corrections; then Attester notes, delivery cutover runbook, integrated metrics and handoffs | W55, W59 | TSK-0053 | `hermes-blog-ingestion/deploy/route-producers.json`, its `test_route_producers.py` and README, `deploy/update-hermes-plugin.sh`, `01.tasks/tsk-0053-host-ownership-realignment.md` | AC-0061 | C-61 |
| W61 | D-CLIENT stage 2 (v18): single search provider policy with invariant tests, the Windows client ledger brought to current evidence, and the Windows recovery work order for the 2026-12-10 failures | W50, W60 | TSK-0047 | `infra/09-platform-ops/service-integration/search-provider-policy.json`, `interface-policy.json`, `tests/lib/ops/test_agent_service_call.py`, `01.tasks/tsk-0047-d-client.md` | AC-0062 | C-62 |
| W62 | D-AGENT (v18): the helper consumes the search provider policy: ledger planned fields and states, refund only on proof of no send, rate-limit hold, step 2a/2b budgets | W51, W61 | TSK-0048 | `scripts/lib/ops/agent_service_call.py`, `tests/lib/ops/test_agent_service_call.py`, `search-provider-policy.json`, `01.tasks/tsk-0048-d-agent.md` | AC-0063 | C-63 |
| W63 | D-STORYBOOK-LAB (v18): move Storybook to `labs/storybook`, stop the HOME instance, and align CI, update policy, ledgers and documents | W62 | TSK-0054 | `labs/storybook/`, root `docker-compose.yml`, `infra/13-experience/README.md`, ledgers, GDE/POL/RUN-0101, `01.tasks/tsk-0054-storybook-lab.md` | AC-0064 | C-64 |
| W64 | D-ACCEPT (v18): final Docker status, Wiki branch, pending criteria and hand-off | W63 | TSK-0055 | `01.tasks/tsk-0055-d-accept.md` | AC-0065 | C-65 |
| W65 | D-TRAEFIK T06 (v20): per-leaf audit of every current Traefik setting (static, Compose, file provider, labels) with disposition, v3.8 source, verification state and recovery; no setting changed | W61 | TSK-0056 | `01.tasks/tsk-0056-d-traefik-config-audit.md` | AC-0066 | C-66 |
| W66 | A01-RECONCILE (6.1.0): execution baseline, exclusions, obligations, refs for A12, `.workspace` migration, step order | W64 | TSK-0057 | `01.tasks/tsk-0057-a01-reconcile-610.md`, `.gitignore` | AC-0067 | C-67 |
| W67 | A02-DOCUMENTS (6.1.0): promotion into operations owners, `docs/00.workspace` rows, naming plan, references disposition, template comparison | W66 | TSK-0058 | `01.tasks/tsk-0058-a02-documents-610.md`, `docs/05.operations/**`, `docs/00.workspace/**`, `tests/lib/document_governance/test_references.py` | AC-0068 | C-68 |
| W68 | A02A-SSOT-CONTRACT (6.1.0): core 1.1.1, ownership registry 1.0.1 and validator, Git-history quotation retirement | W67 | TSK-0059 | `01.tasks/tsk-0059-a02a-ssot-contract-610.md`, `docs/99.templates/**`, `scripts/lib/document_governance/**`, `tests/lib/document_governance/**`, `docs/05.operations/**`, `docs/00.workspace/**` | AC-0069 | C-69 |
| W69 | A02B (6.1.0, owner addition): ten templates, folder prefixes, archive and references reset, four checks | W68 | TSK-0060 | `01.tasks/tsk-0060-a02b-architecture-archive-610.md`, `docs/99.templates/**`, `scripts/lib/document_governance/**`, `tests/lib/document_governance/**`, `tests/validation/lifecycle/test_occupancy.py`, `docs/02.architecture/` READMEs and guide, `docs/98.archive/README.md`, documentation protocol | AC-0070 | C-70 |
| W70 | A03-NATIVE (6.1.0): task question ledger and gateway, Antigravity provider, adapter and projections | W69 | TSK-0061 | `01.tasks/tsk-0061-a03-native-610.md`, `.agents/**`, `scripts/lib/hooks/**`, `scripts/hooks/agent-event-hook.sh`, `scripts/lib/agent_governance/**`, `scripts/operations/provider_surface_renderer.py`, `tests/lib/hooks/**`, `tests/validation/` governance tests, `.claude/settings.json`, approval boundaries | AC-0071 | C-71 |
| W71 | A04-MEMORY-SESSIONS (6.1.0): store gates, capture identity and retention, Antigravity envelope, source pins, Wiki store isolation, state control | W70 | TSK-0062 | `01.tasks/tsk-0062-a04-memory-sessions-610.md`, `scripts/lib/ops/**`, `scripts/lib/hooks/**`, `scripts/operations/{task_forecast,work_dispatch,session_analysis}.py`, `scripts/validation/check-wiki-consumer.py`, `infra/07-workflow/airflow/Dockerfile.dockerignore`, tests, maintenance guides, environment constraints | AC-0072 | C-72 |
| W72 | A04A-MEMORY-LAYOUT (6.1.0): contract and profile, resolver, generation fence, migration tool, live move | W71 | TSK-0063 | `01.tasks/tsk-0063-a04a-memory-layout-610.md`, `.agents/config/**`, `scripts/lib/ops/**`, `scripts/lib/hooks/session_capture.py`, `scripts/operations/{agent_memory,session_analysis,task_forecast,work_dispatch,observe,memory_layout_migrate}.py`, tests, maintenance guides, ownership register | AC-0073 | C-73 |
| W73 | A05-PARALLEL-ROLES (6.1.0): native generation binding, provider, settle envelope, RL01-RL03 role assignment | W72 | TSK-0064 | `01.tasks/tsk-0064-a05-parallel-roles-610.md`, `scripts/operations/work_dispatch.py`, `tests/validation/test_work_dispatch.py`, `docs/00.workspace/06.maintenance/task-execution.md`, `.agents/roles/{workflow-supervisor,hook-developer,code-reviewer}.md` and their rendered projections | AC-0074 | C-74 |
| W74 | A06-HOOKS (6.1.0): hook inventory, resume identity and fence through the hook entry, Antigravity PostToolUse/Stop, process-cwd independence, gate/capture split | W73 | TSK-0065 | `01.tasks/tsk-0065-a06-hooks-610.md`, `scripts/hooks/agent-event-hook.sh`, `scripts/lib/hooks/{antigravity_hook,session_capture}.py`, `tests/lib/hooks/{test_antigravity_hook,test_capture_identity}.py`, `.agents/governance/providers/registry.yaml`, `.agents/hooks.json`, `docs/00.workspace/06.maintenance/session-observability.md` | AC-0075 | C-75 |
| W75 | A07-SKILLS (6.1.0): 24-skill audit, repository script reference check, SK01-SK08 in existing owners, near-miss routing, Antigravity skill discovery boundary | W74 | TSK-0066 | `01.tasks/tsk-0066-a07-skills-610.md`, `.agents/skills/{execution-plan-agent,knowledge-map-agent,infra-validate,workspace-audit-revalidation,ops-runbook-agent,stateful-recovery-contract-review,docker-compose-patterns,compose-stack-agent}/SKILL.md`, `.claude/skills/`, `scripts/lib/agent_governance/agent_governance_contract.py`, `tests/validation/test_agent_governance_ci_routing.py`, `.agents/providers/antigravity/provider.md` | AC-0076 | C-76 |
| W76 | A08-QUALITY-GIT (6.1.0): image-pin field route and leaf split, local lineage classification, aggregate and range review, timing samples | W75 | TSK-0067 | `01.tasks/tsk-0067-a08-quality-git-610.md`, `.github/workflow-contract.yml`, `scripts/lib/gate/ci_gate_contract.py`, `scripts/validation/ci_gate_runner.py`, `tests/lib/gate/`, `tests/validation/test_ci_gate_{plan,model}.py`, `tests/validation/test_{sec01,p08}_ci_routing.py`, `docs/00.workspace/04.quality/validation-routing.md` | AC-0077 | C-77 |
| W77 | A09-RUNNERS-BOTS (6.1.0): release-age policy file, gate and Renovate major rule with parity, workflow and bot table, remote-reset writer freeze interface | W76 | TSK-0068 | `01.tasks/tsk-0068-a09-runners-bots-610.md`, `infra/09-platform-ops/renovate/release-age-policy.json`, `renovate.json5`, `scripts/lib/supply_chain/release_age_gate.py`, `tests/lib/supply_chain/test_release_age_gate.py`, `docs/05.operations/02.policies/10.platform-and-backup/0086-dependency-version-management.md`, `docs/00.workspace/03.process/github-governance.md` | AC-0078 | C-78 |
| W78 | A10-FORECAST-OBSERVABILITY (6.1.0): read-only consumers, provider/occurrence/resume envelope, WBS DAG plan quantiles, phase fields, generation cold start, review-only candidates | W76 | TSK-0069 | `01.tasks/tsk-0069-a10-forecast-observability-610.md`, `scripts/operations/{task_forecast,observe,session_analysis,work_dispatch}.py`, `tests/validation/test_{task_forecast,observe,session_analysis,work_dispatch}.py`, `docs/00.workspace/06.maintenance/{task-execution,session-observability,shared-memory}.md` | AC-0079 | C-79 |

##### Dependency Edges

W1 to W52 are independent except W36, which builds on W34, W38, which builds on W36, and W49, which merges only after the W3 n8n upgrade of W45. Rollback is reverting each merge commit.

#### Verification Plan

##### Selected Checks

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
| C-34 | searxng-api reaches SearXNG only through the gate with per-consumer budgets, refused query syntax, no retry and classified results; the engine set, timeouts and suspension follow the recorded measurement; the ledgers match | `test_searxng_gate`, `SharedSearchContractTests`, `check-interface-policy.py`, `test_interface_policy`, Compose, ledger, hardening and catalog checks, HOME measurement and probes through Traefik | Gate unit fixtures and HOME on server A; not the native clients or n8n | After a gate, settings, route or ledger change | Automated and observation |
| C-35 | Firecrawl runs from the pinned commit with the reviewed patches on internal networks with egress as the only way out, refuses unsafe targets and leaks no query or path to logs, and the ledgers match | `test_firecrawl_stack`, `check-interface-policy.py`, supply-chain, catalog and document checks, HOME probes inside the API container | Static fixtures and HOME on server A; no consumer path yet | After a build, patch, Compose or ledger change | Automated and observation |
| C-36 | Every Python job sets up the one exact pin first and runs the resolved interpreter, drift and missing setup are refused, and the hosted lock install and gates pass on it | `test_github_workflow_contract` with witnessed RED and GREEN, `test_ci_gate_evidence`, `test_p09_ci_routing`, hosted CI Quality Gates on the PR | Static fixtures and GitHub-hosted runners; no release is published | After a workflow, interpreter or contract change | Automated |
| C-37 | Only the gate reaches Firecrawl, with per-consumer expiring bearers, an exact path list, normalized bodies, owned jobs and reconciled receipts, and the route has no retry | `test_firecrawl_gate` with witnessed RED and GREEN, compose controls, interface, SEC01 and catalog checks, HOME probes through Traefik | Gate unit fixtures and HOME on server B; not the native clients or n8n | After a gate, ledger or route change | Automated and observation |
| C-38 | Every A coupling of Hermes is listed and the server side admits Hermes from B on its own routes, with the dashboard retired and the ledgers and documents consistent | Inventory review, `check-interface-policy.py`, route-auth, interface, Wiki and workload route tests, document checks, B acceptance from B after the merge | Repository and HOME; not the Windows host | After a route, ledger or document change for the move | Automated, review and observation |
| C-39 | A target refusal through the gate is a typed `upstream_target` error, never relayed page content, and a target 429 holds that host for every consumer without calling the API | `test_firecrawl_gate` with witnessed RED and GREEN, HOME observation of the API reply shape | Gate unit fixtures and the HOME API loopback; not a consumer probe through Traefik | After a gate classification change | Automated and observation |
| C-40 | A removed procedure's FAIL is closed only by a declared, commit-cited replacement on the same Work Unit and method | `test_generation7` with witnessed RED and GREEN, document metadata, independent rules review | Governance fixtures and SPEC-0276 | After a change to the resolution rule | Automated and review |
| C-41 | Every root service and registered interface has a Windows disposition that matches current source, finished handoffs are not waited on, and DB access is handed to D-WDB | `test_interface_policy` with witnessed RED and GREEN, `check-interface-policy.py`, `test_lan_access`, A-side TLS probe, document checks | Repository and HOME from A; Windows checks belong to D-WLAN-H02 | After a ledger, policy or guard change for Windows access | Automated and observation |
| C-42 | The root renders without OpenSearch, open-notebook and SurrealDB, no current ledger or catalog row names them as HOME, and the open-notebook LAB passes its isolation check | Compose validation, `check-interface-policy.py`, operations catalog, supply-chain and secret catalog tests, lab tests, `lab.py check open-notebook`, document checks | Repository; the LAB check runs in the main checkout, where the LAB secret files exist | After a HOME or LAB membership change for these services | Automated |
| C-43 | Windows operators read dev-pg and mng-pg only through dedicated read-only logins on the existing SSH path, PUBLIC no longer reaches other operations databases, and the future LAN route is proven in isolation before any production publication | `test_windows_db_readers` with witnessed RED and GREEN, compose and interface checks, catalog suites, isolated Traefik STARTTLS passthrough test, owner-run apply and Windows SQL | Repository, an isolated container fixture and HOME after approval; no production LAN route | After a change to the Windows DB logins, the PUBLIC grants or the LAN DB route | Automated, observation |
| C-44 | An app whose name, cluster, accounts and runtime are undecided gets its database account plan from one read-only script that reuses the dev-pg engine's own validation and never reads or writes a secret value | `test_app_db_account` with witnessed RED and GREEN, script manifest and workflow contract checks | Repository only; no database or secret change | After a change to the onboarding script, the dev-pg project engine or the app database account procedure | Automated |
| C-45 | Every Docker dataset is mapped to its physical SSD or HDD without root or secret reads, the write-rate collector finds every container and its cgroup and leaves verifiable receipts, and zero, unknown, short, rebooted or replaced samples stay DEFER | `test_storage_inventory` and `test_storage_write_rate` with witnessed RED and GREEN, script manifest and workflow contract checks, one read-only inventory run on HOME | Repository and a read-only host read; no data move, mount or container change | After a change to either storage command or to POL-0102 placement rules | Automated and observation |
| C-46 | Every running service has one honest target class backed by the runtime join and official release data, and an early update passes the age gate only through a valid exact-target, single-use security exception | `test_release_age_gate` with witnessed RED and GREEN, script manifest and workflow contract checks, a read-only runtime join and release lookup | Repository and read-only HOME and registry reads; no pin change or recreate | After a change to the age gate, the exception rules or a wave's targets | Automated and observation |
| C-07 | Scoped infra checks and current skill contracts | Helper and routing suites, renderer `--check`, governance contract and document checks | Unit fixtures with stub tools; no Docker service starts | After the change | Automated |
| C-06 | Native units are brokered, not spawned, and two real children integrate | `work_dispatch`, `dispatch_process`, observe and analysis suites, manifest and governance checks, and one native run of two children in this session | Unit fixtures and this Claude Code session's Agent children | After the change | Automated and observation |

##### Evidence Plan

Static checks run at commit and in hosted CI; observations are recorded in TSK-0001 and the SPEC-0212 Task they resolve.

#### Promotion Map

##### Durable Owners

SPEC-0212 Tasks keep their own records; this package records the closeout.

##### Consumer Updates

The Stage 03 index lists this package.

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
