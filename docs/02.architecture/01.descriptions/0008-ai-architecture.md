---
title: "AI Infrastructure Architecture Description"
version: "3.1.0"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-30"
artifact_id: "PROD-AD-0008"
parent_ids:
- "REQ-0009"
created: "2026-03-26"
---

# AI Infrastructure Architecture Description

## 설계 대상과 제품 경계

- **Owns:** MLflow tracking and its feature-owned PostgreSQL provisioning;
  Crawl4AI with its separate egress gateway; Firecrawl with its
  `firecrawl-egress` gateway; and SearXNG.
- **Consumes:** Ollama on server B (192.168.0.22, PROD-ADR-0023); `mng-pg` and
  SeaweedFS for MLflow metadata and artifacts; Keycloak for SSO; shared Qdrant
  only for consumers explicitly configured for it.
- **Does not own:** the independent Open WebUI LAB, the Qdrant instance
  (`04-data`), the monitoring collectors (`06-observability`), or Jupyter
  notebooks (Analytics LAB).
- **Non-goals:** multi-node GPU clusters and model training environments.

### Purpose and Readers

`08-ai` owns privacy-preserving local inference and the interfaces that use
it: GPU allocation, service boundaries and data flow for local LLM inference,
RAG chat, experiment tracking and web
extraction. Local inference uses NVIDIA GPUs; provider or API egress needs
separate authorization.

### Context

The root Compose declares a gateway route for MLflow when its optional profiles are selected; Open Notebook with SurrealDB left HOME for the `labs/open-notebook` LAB on 2026-12-05. The tier consumes Ollama on server B over the LAN, `mng-pg` and SeaweedFS for MLflow, Keycloak for SSO, and Qdrant only for explicitly configured consumers. Crawl4AI reaches the internet only through `crawl4ai-egress`. The independent Open WebUI LAB requires a separately approved and reachable Ollama endpoint.

### Constraints

Inference uses server B's NVIDIA GPU, which only server A may reach, and provider or API egress needs separate authorization. Multi-node GPU clusters and model training environments are non-goals; Compose resource declarations are source limits, not measured shared-GPU headroom.

## 컴포넌트 및 데이터 흐름

### Building Blocks

1. **Inference (external):** Ollama on server B holds the model store and the
   GPU and serves its native and OpenAI-compatible API at
   `http://192.168.0.22:11434`. HOME keeps no inference container; its setup
   is documented in Stage 05. It has no HOME fallback engine.
2. **LAB neighbor:** [Open WebUI](0013-open-webui-architecture.md) evaluates
   chat and RAG with its own local vector store and isolated data root.
3. **Image:** none; ComfyUI is retired (PROD-ADR-0023) and its setup is kept in
   Stage 05.
4. **Experiments:** `mlflow`
   with `mlflow-db-provision`.
5. **Extraction and search:** `crawl4ai` reaches the internet only through
   `crawl4ai-egress`, and Firecrawl only through `firecrawl-egress`. SearXNG
   answers metasearch queries.

Ollama on server B is the current source-default model path. An Ollama-mediated
cloud path and a direct cloud path are separate future contracts, not a
fallback or an authorized egress path. Stored product-provider state was not
read and is `UNKNOWN`. Consumers use the Ollama API and never touch model
weights or the GPU driver. The proposed Notebook registration names
`gemma4:e2b` for chat and `embeddinggemma-2:740m-q8_0` for 768-dimensional
embeddings; the declaration does not prove either model is downloaded,
registered or working.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Ollama API | Ollama on server B | `n8n-worker`, the docs eval and server A host programs | Native and OpenAI-compatible HTTP at `http://192.168.0.22:11434`, no authentication, Windows firewall admits only server A | Callers fail while server B is down; HOME keeps no fallback engine. |
| `ollama-exporter` metrics | `ollama-exporter` | Prometheus and Grafana | Reads server B's API at `http://192.168.0.22:11434` and exposes metrics on `obs_net`; Gatus checks `Ollama (server B)` | Metrics stop while server B is down. |
| MLflow browser route and SDK path | `mlflow` | The description names no consumer for this interface. | ForwardAuth for the browser route only | The description records service-level recovery only: MLflow coordinates `mng-pg` metadata with SeaweedFS artifacts. |
| Crawl4AI internet egress | `crawl4ai-egress` | `crawl4ai` | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Keycloak SSO | Keycloak (`02-auth`) | The description names no consumer for this interface. | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Qdrant vector store | Qdrant (`04-data`) | Consumers explicitly configured for it | The description links no contract for this interface. | The description records no failure handling for this interface. |

Ollama serves an OpenAI-compatible API that consumers use instead of touching model weights or the GPU driver. The Open WebUI LAB declares native OIDC. The MLflow browser route uses ForwardAuth; Ollama has no authentication and relies on the server B firewall. The Open Notebook LAB uses password-file authentication on the LAB bind address.

### Runtime Behavior

#### Normal Flow

```text
Authorized caller -> approved Ollama endpoint (inference or embedding) -> response
```

- The Ollama model store lives on server B (`OLLAMA_NUM_PARALLEL=2`,
  `OLLAMA_MAX_LOADED_MODELS=2` per `RUN-0056`); HOME declares no model-store
  mount and does not back it up.
- The isolated Open WebUI LAB owns its state and embedded vector store under
  `${LAB_DATA_DIR}/open-webui/data`, reaching Ollama via
  `LAB_OPEN_WEBUI_OLLAMA_BASE_URL` with native Keycloak OIDC (login form and
  OAuth sign-up disabled); losing its data bind loses the embedded RAG index
  along with application state.
- MLflow coordinates `mng-pg` metadata with SeaweedFS artifacts.

#### Failure and Recovery

MLflow's SDK path is not authenticated like its browser route (see Risks below). Health checks are process and application signals and do not alone restart a container or prove recovery; MLflow recovery coordinates the metadata and artifacts described under Normal Flow.

## 배포·운영 토폴로지

`ai` and `ai-llm` select the `ollama-exporter` and Qdrant. `ollama` selects
only the `ollama-exporter`. The `ai-image` profile has no service because ComfyUI is retired.
`mlops` and
`data-science` (MLflow) and `crawl4ai` are optional capability profiles; `ai`
does not select them. Static hardening verification runs via
`scripts/validation/validate-docker-compose.sh`,
`scripts/hardening/check-all-hardening.sh 08-ai`, and the CI
`infrastructure-hardening` job; these prove configuration only, not live
service health or login. Compose resource declarations are source limits, not
measured shared-GPU headroom.

## 지속 운영 문서 승격 계획

- [Open WebUI Architecture Description](0013-open-webui-architecture.md)
- [AI optimization hardening guide](../../05.operations/01.guides/09.ai-and-search/0058-ai-optimization-hardening.md)
- [AI optimization hardening policy](../../05.operations/02.policies/09.ai-and-search/0058-ai-optimization-hardening.md)
- [AI optimization hardening runbook](../../05.operations/03.runbooks/09.ai-and-search/0058-ai-optimization-hardening.md)
- [Derived Compose image projection](../../../infra/tech-stack.versions.json)
- This document carries the retired Spec secondary-listener hardening outcome; that package was retired before the P17 cutover.
- Consolidated and retired the former 08-AI Optimization Hardening Architecture Description (`PROD-AD-0019`) into this description on 2026-12-30.

Switching Open WebUI to Qdrant or enabling a cloud model path each needs a
Stage 03 change and egress approval.

## Quality Attributes

- **Performance:** CUDA acceleration and quantization are workload choices; no
  measured latency or shared-GPU capacity is established.
- **Security:** The Open WebUI LAB declares native OIDC. The MLflow
  browser route uses ForwardAuth; Ollama relies on the server B firewall. Crawl4AI egress
  publications keep their explicit boundaries.
- **Reliability:** health checks are process and application signals; an
  unhealthy status alone neither restarts a container nor proves recovery.
- **Scalability:** more worker or GPU capacity needs approved resource and
  topology changes; there is no automatic scaling.
- **Observability:** `ollama-exporter` reports model and API metrics; VRAM is
  covered by `dcgm-exporter` under `obs-gpu`.

### Risks

- MLflow's SDK path on `mlflow_ingress_net`, `ai_net`, `mng_data_net` and `object_net`
  is not authenticated like its browser route.
- `ai` and `ai-llm` select Qdrant. Treat use by any given consumer as a
  separate configuration and runtime question.

### Trade-offs

- Ollama inference on server B's NVIDIA GPU is the source-default model path for
  privacy-preserving inference; provider or API egress needs separate
  authorization, and cloud paths are separate future contracts, not a
  fallback (Purpose and Readers, Building Blocks, 지속 운영 문서 승격 계획).
- Multi-node GPU clusters, model training and automatic scaling are not
  provided; more capacity needs approved resource and topology changes, and no
  measured latency or shared-GPU capacity is established (Constraints,
  Quality Attributes).
- MLflow's SDK path on `mlflow_ingress_net`, `ai_net`, `mng_data_net` and `object_net`
  is not authenticated like its browser route (Risks).

## Related Documents

### Decisions

- [PROD-ADR-0005 original local AI decision](../02.decisions/0005-ollama-openwebui-local-ai.md)
- [PROD-ADR-0019 Native OIDC for Open WebUI and the Airflow UI](../02.decisions/0019-native-oidc-open-webui-and-airflow.md)
- [PROD-ADR-0022 current HOME and LAB membership](../02.decisions/0022-home-lab-membership.md)

### Requirement Mapping

- [REQ-0009 AI requirements](../../01.requirements/0009-ai.md)
