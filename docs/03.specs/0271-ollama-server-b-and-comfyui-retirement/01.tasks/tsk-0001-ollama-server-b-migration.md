---
title: 'Ollama Server B Migration Task'
version: 0.7.0
type: sdlc/task
status: completed
owner: '@buenhyden'
document_scope:
  subject: 'hy-home.docker'
  layer: workspace
document_lifecycle: draft
updated: '2026-11-29'
layer: specs
artifact_id: 'SPEC-0271-TSK-0001'
parent_ids:
- 'SPEC-0271-PLAN-0001'
created: '2026-11-28'
---

# Ollama Server B Migration Task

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

Own W1 to W7 of the [Plan](../plan.md) for [SPEC-0271](../spec.md) and decide AC-0001 to AC-0005.

##### Inputs and Authority

On 2026-11-28 the user asked in this chat to remove the HOME Ollama, use the Ollama on 192.168.0.22 from OpenClaw and every HOME consumer, review what was set up on 192.168.0.22, keep Ollama and ComfyUI only as Stage 05 documents, and remove the ComfyUI configuration and Dockerfile. Asked here, the user chose LAN access limited by the Windows firewall, OpenClaw on both servers, deleting ComfyUI data after removal, the models `embeddinggemma-2:740m-q8_0`, `gemma4:e2b` and `tev1:0.8b-q8_0` with `lfm2.5:8b`, `d1:3b`, `tev1:0.8b` and `minicpm-v4.6:1b` removed, and approved the plan. Brief `ollama-server-b` binds each change. Direct user authorization is authority; this record is not.

#### Execution Log

##### Work Performed

- Discovery on server A: HOME `ollama` 0.40.18 with eight models (25.1 GB); consumers `n8n-worker` (internal `n8n_ollama_net`), Open Notebook, docs eval, LAB Open WebUI, Hermes `lfm` alias on `127.0.0.1:11434`; OpenClaw on server A has no Ollama provider. Server B already runs Ollama 0.40.19 reachable from server A.
- W1 drafted: ADR-0064, this package and the registry allocation.
- W1: REQ-0009 (FR-0001 on server B's GPU, FR-0002 reachability check instead of an exporter) and AD-0008 (external inference, ComfyUI retired, one Ollama API interface row) updated.
- W2: RUN-0056 section Server B Ollama (settings, firewall, models, checks from server A, consumers, rollback).
- W3: `notebook_models.py` and `_workspace_model_connections.py` accept only `http://192.168.0.22:<port>` and `embeddinggemma-2:740m-q8_0`; the Open Notebook policy file and Compose `OLLAMA_API_BASE`, and the docs eval defaults, point at server B; GDE-0073 names the new tag. The LAB Open WebUI endpoint stays in `labs/.env`, outside this repository change.
- W5 and W6 as one change (owner, 2026-11-29): server B's OpenClaw and blog-data call `127.0.0.1:11434`, the loopback proxy is gone, and the source removes the `ollama` service, its `ollama` and `ollama-api` routes, `ollama-api-auth`, `traefik_ollama_api_htpasswd`, catalog entries `INFRA-009`, `AI-012`, `AI-013`, `ollama_ingress_net`, `n8n_ollama_net`, the restic model-catalog backup and the Ollama hardening exception. The owner chose to keep metrics: `ollama-exporter` stays in `infra/08-ai/ollama/docker-compose.yml` reading `192.168.0.22:11434`, with its Prometheus job and Grafana dashboard, and Gatus checks `/api/version`. The SEC01 ledger archives the `ollama` row in `historical_lab_entries`; the tech-stack registry and the m0021 inventory are regenerated; the Ollama Guide, Policy, Runbook, README and related documents describe server B.

###### Lifecycle Events
<!-- core-payload-level:4 -->

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0271 | draft | approved | #inputs-and-authority |
| SPEC-0271-PLAN-0001 | draft | approved | #inputs-and-authority |
| SPEC-0271-TSK-0001 | draft | ready | #inputs-and-authority |
| SPEC-0271-TSK-0001 | ready | in-progress | #work-performed |
| SPEC-0271-TSK-0001 | in-progress | completed | #criterion-decisions |

##### Blockers and Decisions

- The owner approved the Spec, Plan and ADR-0064 in chat on 2026-11-28; they were recorded as approved and accepted on 2026-11-29.
- The owner pulled `gemma4:e2b` and `tev1:0.8b-q8_0` and limited port 11434 to server A on 2026-11-29 (E03 to E05).
- The owner chose `bonsai-2:9b-q2_0` for Hermes's `lfm` alias and set it; server B's default context was raised to 32768 for it (E12, E13).

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0001 | W2 | observation | Server B from server A, 2026-11-28 | curl | `GET http://192.168.0.22:11434/api/version` and `/api/tags` | 0 | FAIL | Ollama 0.40.19 answers; `embeddinggemma-2:740m-q8_0`, `gemma4:e4b`, `bonsai-2:9b`, `mimo-v2.6:9b` present; `gemma4:e2b` and `tev1:0.8b-q8_0` missing | true | - |
| E02 | AC-0002 | W3 | automated | Server A and server B Ollama, 2026-11-28 | Python 3 urllib | `POST /api/embed` model `embeddinggemma-2:740m` on both hosts for three inputs (English, English, Korean); cosine of the 768-dimension vectors | 0 | PASS | Same digest `f4981a15b998` on both; cosine 0.999916, 0.999909, 0.99994 | true | - |
| E03 | AC-0001 | W2 | observation | Server B from server A, 2026-11-29 after the owner's pulls | curl | `GET http://192.168.0.22:11434/api/version` and `/api/tags` | 0 | PASS | Ollama 0.40.19; `gemma4:e2b` digest `b37049369adf` and `tev1:0.8b-q8_0` digest `abc31fdb0bf5`, both equal to server A's; `embeddinggemma-2:740m-q8_0` `f4981a15b998` | true | E01 |
| E04 | AC-0001 | W2 | observation | Server B from server A, 2026-11-29 | curl | `POST /api/generate` `gemma4:e2b`; `POST /v1/systemone` `tev1:0.8b-q8_0` with the Guide's sample ticket; `GET /api/ps` | 0 | PASS | `gemma4:e2b` answered `ok` (first load 18 s) and `/api/ps` shows it fully in GPU memory; `tev1:0.8b-q8_0` chose `bug` at probability 0.997 | true | - |
| E05 | AC-0001 | W2 | observation | Owner readback on server B, 2026-11-29 00:29 | Windows Defender Firewall | `Get-NetFirewallPortFilter` rules on port 11434 with their address filters; `Get-Process ollama*`; `Get-NetFirewallHyperVRule` | 0 | PASS | Ollama runs natively (`ollama.exe`); `WSL Mirrored Mode Allow` opened 11434 from Any and the owner removed 11434 from it (1234 kept); only `Ollama from server A` (192.168.0.13, 192.168.0.14) allows 11434; Hyper-V rules allow only WSL ICMP and mDNS. Server A host and a Docker bridge container still reach `/api/version`. No blocked host was available to test from, so this rests on the readback | true | - |
| E06 | AC-0002 | W3 | automated | Tests switched to `http://192.168.0.22:11434` and `embeddinggemma-2:740m-q8_0` before the code change | Python 3 venv | `python -m unittest tests.lib.ops.test_notebook_models tests.lib.ops.test_workspace_model_connections tests.lib.ops.test_docs_retrieval_eval tests.validation.test_p03_notebook_effects` | 1 | FAIL | 3 failures and 16 errors: the policy readers accepted only `http://ollama:<port>` | true | - |
| E07 | AC-0002 | W3 | automated | After the code and config change | Python 3 venv | `python -m unittest tests.lib.ops.test_notebook_models tests.lib.ops.test_workspace_model_connections tests.lib.ops.test_docs_retrieval_eval tests.validation.test_p03_notebook_effects` | 0 | PASS | 51 tests OK; the readers check the provider name and the server B host separately | true | E06 |
| E08 | AC-0002 | W3 | observation | `n8n-worker` on HOME, 2026-11-29 | node fetch inside the container | `GET /api/tags`; `POST /api/embed` `embeddinggemma-2:740m-q8_0`; `POST /api/chat` `gemma4:e2b` at `http://192.168.0.22:11434` | 0 | PASS | 8 models, 768-dimension embedding, chat answered `ok` over `n8n_net` | true | - |
| E09 | AC-0002 | W3 | observation | Throwaway container on `ai_net`, Open Notebook's network, 2026-11-29 | BusyBox wget | `POST http://192.168.0.22:11434/api/embed` `embeddinggemma-2:740m-q8_0` | 0 | PASS | Embedding returned; Open Notebook itself is not running, so its own call stays for its next start | true | - |
| E10 | AC-0002 | W3 | observation | n8n stored Ollama credential | n8n UI | Base URL `http://192.168.0.22:11434` and one Ollama node run | - | NOT_RUN | Owner change in the n8n UI pending | true | - |
| E11 | AC-0002 | W3 | observation | Owner report in chat, 2026-11-29 | n8n UI | Base URL `http://192.168.0.22:11434` and one Ollama node run | - | PASS | The owner changed the stored Ollama credential's Base URL to `http://192.168.0.22:11434`; owner-reported, no agent-run node | true | E10 |
| E12 | AC-0002 | W4 | observation | Hermes on server A, `lfm` alias already set by the owner to `bonsai-2:9b-q2_0` at `http://192.168.0.22:11434/v1` | Hermes CLI | `timeout 600 hermes chat -Q -m lfm -q "Reply with exactly: PONG"` | 0 | FAIL | Server B refused the request as too large: its default context was 4,096 tokens and Hermes sends about 23k | true | - |
| E13 | AC-0002 | W4 | observation | After the owner set `OLLAMA_CONTEXT_LENGTH=32768`, `OLLAMA_FLASH_ATTENTION=1` and `OLLAMA_KV_CACHE_TYPE=q8_0` on server B and restarted Ollama, 2026-11-29 | Hermes CLI | `timeout 600 hermes chat -Q -m lfm -q "Reply with exactly: PONG"` | 0 | PASS | `PONG` in 17 s; `/api/ps` shows `bonsai-2:9b-q2_0` at context 32768 with 3.15 GiB all in GPU memory | true | E12 |
| E14 | AC-0002 | W4 | observation | OpenClaw 2026.11.5 on server A after adding `models.providers.ollama` (`api: ollama`, `http://192.168.0.22:11434`, `gemma4:e2b` and `bonsai-2:9b-q2_0`, contextWindow 32768) with `openclaw config patch` (dry run first) | OpenClaw CLI | `openclaw agent --local --model ollama/gemma4:e2b -m "Reply with exactly: PONG"` | 0 | PASS | `PONG`, stopReason stop; server B loaded `gemma4:e2b` at context 32768; the default model stays `anthropic/claude-opus-5-5` | true | - |
| E15 | AC-0003 | W5 | observation | Server B callers after the owner's changes, 2026-11-29 | OpenClaw CLI on server B, Traefik access log on server A | `openclaw agent --model ollama/gemma4:e2b` on server B; `ollama-api@docker` lines in the Traefik log | 0 | PASS | Server B OpenClaw answered `PONG` (owner-reported) with `gemma4:e2b` loaded on server B; blog-data set to `http://127.0.0.1:11434`; no `ollama-api` request since 2026-11-28 22:46 KST | true | - |
| E16 | AC-0003 | W5 | observation | Owner readback on server B, 2026-11-29 01:52 | PowerShell | Stop the `ollama-basic-proxy.cjs` node process; remove `%USERPROFILE%\.ollama-api`; `Get-ScheduledTask "Ollama loopback proxy"`; `Get-NetTCPConnection -LocalPort 11435 -State Listen` | 0 | PASS | Process stopped, folder removed, no task, nothing listening on 11435 | true | - |
| E21 | AC-0003 | W5 | observation | blog-data report on the shared page, 2026-11-29, and the Traefik log on server A | blog-data CLI and plugin on server B; Traefik access log | blog-data `status`, index update and semantic search at `http://127.0.0.1:11434`; `ollama@docker` and `ollama-api@docker` lines from 192.168.0.22 | 0 | PASS | blog-data PR #1151: model `embeddinggemma-2:740m-q8_0`, no Basic header, plugin 0.3.3 removed the Ollama Basic setting and its stored value, `VAULT_SEARCH_OLLAMA_BASIC_AUTH` removed from server B `.env`; index update 853 notes, 0 changed, 7,178 points kept; search returned 5 related notes (0.72-0.73). Server A saw its three pre-switch `GET /api/version` calls answered 401 by the SSO router (02:08-02:27 KST) and nothing since | true | - |
| E17 | AC-0004 | W6 | automated | Branch with the `ollama` service, routes, credentials, networks and model backup removed and the exporter kept | Python 3 venv, Docker Compose | `validate-docker-compose.sh`; `python -m unittest tests.validation.test_compose_baseline_gates tests.validation.test_service_wiring_contracts tests.validation.test_p02_service_contracts tests.validation.test_sec01_version_contract tests.lib.supply_chain.test_update_gates tests.validation.test_tech_stack_version_contract` | 0 | PASS | Compose valid (283 services); the suites pass with a replacement test that fails if an `ollama` service, route, network or Basic secret returns or the exporter stops reading server B | true | - |
| E18 | AC-0004 | W6 | automated | Branch | Python 3 venv | `python -m unittest tests.validation.test_secret_metadata_sync.PublicSecretSchemaTests` | 1 | FAIL | `test_literal_secret_references_are_declared_granted_and_registered` and `test_public_ids_paths_and_env_keys_have_unique_owners`: `secrets/SENSITIVE_ENV_VARS.md.example` still lists `INFRA-009`, `AI-012`, `AI-013`, which only the owner edits. Other tests in the module need the `referencing` module absent here and run in hosted CI | true | - |
| E20 | AC-0004 | W6 | automated | After the owner removed the four `INFRA-009`, `AI-012`, `AI-013` lines from `secrets/SENSITIVE_ENV_VARS.md.example` (numstat 0 added, 4 deleted; content not read) | Python 3 venv | `python -m unittest tests.validation.test_secret_metadata_sync.PublicSecretSchemaTests` | 0 | PASS | OK | true | E18 |
| E19 | AC-0004 | W6 | observation | HOME after merge | docker, Traefik, Prometheus, Gatus | Remove the `ollama` container; recreate `ollama-exporter`, `traefik` and `gatus`; reload Prometheus; check the exporter target, the Gatus endpoint and that no `ollama` router remains | - | NOT_RUN | Live steps wait for the owner's approval | true | - |
| E22 | AC-0004 | W6 | observation | HOME after PR #1323, owner-approved, 2026-11-29 | docker, Traefik, Prometheus, Gatus | Remove the `ollama` container; recreate `ollama-exporter`, `traefik` and `gatus`; reload Prometheus; check the exporter target, the Gatus endpoint and that no `ollama` router remains | 0 | PASS | `ollama-exporter` and `n8n-worker` recreated (n8n-worker no longer on `n8n_ollama_net`, reaches server B 0.40.19); `ollama` container stopped and removed (model store kept on disk); `traefik` and `gatus` recreated; Prometheus reloaded; `ollama_ingress_net` and `n8n_ollama_net` removed. `up{job="ollama-exporter"}` 1 with 9 server B models; Gatus `Ollama (server B)` success every minute; `https://ollama.hy.home.arpa/api/tags` 404 while Grafana still answers 302; all services healthy and no alert firing | true | E19 |
| E23 | AC-0004 | W7 | automated | Branch with `infra/08-ai/comfyui/` and its networks, overlay, backup trees, exceptions, tech-stack row and ledger row removed | Python 3 venv, Docker Compose | `validate-docker-compose.sh`; `python -m unittest tests.validation.test_p02_service_contracts tests.validation.test_compose_baseline_gates tests.lib.supply_chain.test_update_gates tests.lib.ops.test_compose_start; check-operations-catalog.py` | 0 | PASS | Compose valid (282 services); a replacement test fails if a `comfyui` service, network, overlay or folder returns | true | - |
| E24 | AC-0005 | W7 | automated | Stage 05 after the ComfyUI and Ollama rewrites | Python 3 | `check-operations-catalog.py`; `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment` | 0 | PASS | GDE-0081 keeps the removed Dockerfile, Compose file and egress overlay verbatim without a Compose binding; RUN-0081 is the reinstall runbook; POL-0081 the retired-state rules; GDE/POL/RUN-0056 describe server B | true | - |
| E25 | AC-0004 | W7 | observation | HOME after merge | docker, Traefik | Remove the stopped `comfyui` container and its 7 volume definitions; recreate `traefik`; remove `comfyui_ingress_net` and `comfyui_egress_net`; owner deletes `~/storage/volumes/ai/comfyui` | - | NOT_RUN | Live steps after merge | true | - |
| E26 | AC-0004 | W7 | observation | HOME after PR #1325; the owner ran the commands (the agent's `docker volume rm` was refused by the native deny rule), 2026-11-29 | docker, Traefik | Remove the stopped `comfyui` container and its 7 volume definitions; recreate `traefik`; remove `comfyui_ingress_net` and `comfyui_egress_net`; owner deletes `~/storage/volumes/ai/comfyui` | 0 | PASS | No `comfyui` container, volume or network remains; `~/storage/volumes/ai/comfyui` is gone; Traefik healthy; `https://comfyui.hy.home.arpa/` 404 while Grafana answers 302. The one firing alert, `HermesResearchBlocked` (devops job, report validation), is unrelated: that job uses Hermes's default model, not Ollama | true | E25 |
| E27 | AC-0005 | W1 | automated | ADR-0064, REQ-0009, AD-0008 and this package on `main` `6e5710e5b`, 2026-11-29 | Python 3 | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `check-document-links.py --mode alignment` | 0 | PASS | Decision record accepted and linked; requirement and architecture describe inference on server B and ComfyUI retired; links aligned | true | - |
| E28 | AC-0005 | W2 | automated | GDE/POL/RUN-0056 on `main` `6e5710e5b`, 2026-11-29 | Python 3 | `check-operations-catalog.py`; `check-document-links.py --mode alignment` | 0 | PASS | Operations catalog PASS: GDE-0056 binds only `ollama-exporter`; RUN-0056 holds the server B settings, firewall, models, checks and callers | true | - |

##### Resolution Links

E03 resolves E01. E07 resolves E06. E11 resolves E10. E13 resolves E12.

#### Acceptance Decision

##### Criterion Decisions

The owner, @buenhyden, accepted AC-0001 to AC-0005 in chat on 2026-11-29 after the server B checks, the consumer moves, the live HOME Ollama and ComfyUI removals and the Stage 05 records.

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0001 | accept | accepted | E01,E03,E04,E05 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0002 | accept | accepted | E02,E06,E07,E08,E09,E10,E11,E12,E13,E14 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0003 | accept | accepted | E15,E16,E21 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0004 | accept | accepted | E17,E18,E19,E20,E22,E23,E25,E26 | #criterion-decisions | @buenhyden | @buenhyden | - |
| AC-0005 | accept | accepted | E24,E27,E28 | #criterion-decisions | @buenhyden | @buenhyden | - |

##### Remaining Conditions

None for SPEC-0271. Server A's unused Ollama model data (`~/fast-volumes/ai/ollama`,
26 GB) and its `hy-home-infra_ollama-data` volume entry are the owner's to delete.

#### Handoff

##### Promotion Receipt

- AC-0001, AC-0002, AC-0003 (W2-W5): RUN-0056, GDE-0056 and POL-0056 describe
  server B's Ollama, its firewall, models and callers (PRs #1321, #1322, #1323).
- AC-0004 (W6, W7): ADR-0064, AD-0008, REQ-0009 and the infra READMEs record
  that HOME runs no Ollama or ComfyUI (PRs #1319, #1321, #1323, #1325).
- AC-0005 (W7): GDE-0081 keeps ComfyUI's removed files, RUN-0081 the reinstall
  and POL-0081 the retired-state rules (PR #1325).

##### Next Owner

None; SPEC-0271 is accepted and this Task is completed. Embedding model,
firewall or Qdrant key changes are announced to blog-data first (RUN-0056).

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
