---
title: "AI Infrastructure Architecture Description"
version: "3.0.1"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-AD-0008"
parent_ids:
- "REQ-0009"
created: "2026-03-26"
---

# AI Infrastructure Architecture Description

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the architecture-description payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### 설계 대상과 제품 경계

##### Context and Boundaries

###### System Boundary
<!-- core-payload-level:4 -->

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

###### Purpose and Readers
<!-- core-payload-level:5 -->

`08-ai` owns privacy-preserving local inference and the interfaces that use
it: GPU allocation, service boundaries and data flow for local LLM inference,
RAG chat, image workflows, knowledge notebooks, experiment tracking and web
extraction. Local inference uses NVIDIA GPUs; provider or API egress needs
separate authorization.

###### Context
<!-- core-payload-level:5 -->

The root Compose declares a gateway route for MLflow when its optional profiles are selected; Open Notebook with SurrealDB left HOME for the `labs/open-notebook` LAB on 2026-12-05. The tier consumes Ollama on server B over the LAN, `mng-pg` and SeaweedFS for MLflow, Keycloak for SSO, and Qdrant only for explicitly configured consumers. Crawl4AI reaches the internet only through `crawl4ai-egress`. The independent Open WebUI LAB requires a separately approved and reachable Ollama endpoint.

###### Constraints
<!-- core-payload-level:4 -->

Inference uses server B's NVIDIA GPU, which only server A may reach, and provider or API egress needs separate authorization. Multi-node GPU clusters and model training environments are non-goals; Compose resource declarations are source limits, not measured shared-GPU headroom.

#### 컴포넌트 및 데이터 흐름

##### Structure

###### Building Blocks
<!-- core-payload-level:4 -->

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

###### Interfaces
<!-- core-payload-level:4 -->

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Ollama API | Ollama on server B | `n8n-worker`, the docs eval and server A host programs | Native and OpenAI-compatible HTTP at `http://192.168.0.22:11434`, no authentication, Windows firewall admits only server A | Callers fail while server B is down; HOME keeps no fallback engine. |
| `ollama-exporter` metrics | `ollama-exporter` | Prometheus and Grafana | Reads server B's API at `http://192.168.0.22:11434` and exposes metrics on `obs_net`; Gatus checks `Ollama (server B)` | Metrics stop while server B is down. |
| MLflow browser route and SDK path | `mlflow` | The description names no consumer for this interface. | ForwardAuth for the browser route only | The description records service-level recovery only: MLflow coordinates `mng-pg` metadata with SeaweedFS artifacts. |
| Crawl4AI internet egress | `crawl4ai-egress` | `crawl4ai` | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Keycloak SSO | Keycloak (`02-auth`) | The description names no consumer for this interface. | The description links no contract for this interface. | The description records no failure handling for this interface. |
| Qdrant vector store | Qdrant (`04-data`) | Consumers explicitly configured for it | The description links no contract for this interface. | The description records no failure handling for this interface. |

Ollama serves an OpenAI-compatible API that consumers use instead of touching model weights or the GPU driver. The Open WebUI LAB declares native OIDC. The MLflow browser route uses ForwardAuth; Ollama has no authentication and relies on the server B firewall. The Open Notebook LAB uses password-file authentication on the LAB bind address.

##### Runtime Behavior

###### Normal Flow
<!-- core-payload-level:4 -->

###### Runtime View
<!-- core-payload-level:5 -->

```text
Authorized caller -> approved Ollama endpoint (inference or embedding) -> response
```

- The Ollama model store lives on server B; HOME declares no model-store mount and does not back it up.
- The isolated LAB owns Open WebUI state and its access and deployment conditions.
- MLflow coordinates `mng-pg` metadata with SeaweedFS artifacts.

###### Failure and Recovery
<!-- core-payload-level:4 -->

MLflow's SDK path is not authenticated like its browser route (see Risks below). Health checks are process and application signals and do not alone restart a container or prove recovery; Open Notebook and MLflow recovery are coordinated as described under Runtime View.

#### 배포·운영 토폴로지

##### Deployment View

`ai` and `ai-llm` select the `ollama-exporter` and Qdrant. `ollama` selects
only the `ollama-exporter`. The `ai-image` profile has no service because ComfyUI is retired.
`mlops` and
`data-science` (MLflow) and `crawl4ai` are optional capability profiles; `ai`
does not select them. Compose resource declarations are source limits, not
measured shared-GPU headroom.

#### 지속 운영 문서 승격 계획

- [Derived Compose image projection](../../../infra/tech-stack.versions.json)
- This document carries the retired Spec secondary-listener hardening outcome; that package was retired before the P17 cutover.

##### Evolution

Switching Open WebUI to Qdrant or enabling a cloud model path each needs a
Stage 03 change and egress approval.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

#### Quality Attributes

- **Performance:** CUDA acceleration and quantization are workload choices; no
  measured latency or shared-GPU capacity is established.
- **Security:** The Open WebUI LAB declares native OIDC. The MLflow
  browser route uses ForwardAuth; Ollama relies on the server B firewall. Crawl4AI egress and loopback
  publications keep their explicit boundaries.
- **Reliability:** health checks are process and application signals; an
  unhealthy status alone neither restarts a container nor proves recovery.
- **Scalability:** more worker or GPU capacity needs approved resource and
  topology changes; there is no automatic scaling.
- **Observability:** `ollama-exporter` reports model and API metrics; VRAM is
  covered by `dcgm-exporter` under `obs-gpu`.

#### Risks

- MLflow's SDK path on `edge_net`, `ai_net`, `mng_data_net` and `object_net`
  is not authenticated like its browser route.
- `ai` and `ai-llm` select Qdrant. Treat use by any given consumer as a
  separate configuration and runtime question.

#### Trade-offs

- Ollama inference on server B's NVIDIA GPU is the source-default model path for
  privacy-preserving inference; provider or API egress needs separate
  authorization, and cloud paths are separate future contracts, not a
  fallback (Purpose and Readers, Building Blocks, Evolution).
- Multi-node GPU clusters, model training and automatic scaling are not
  provided; more capacity needs approved resource and topology changes, and no
  measured latency or shared-GPU capacity is established (Constraints,
  Quality Attributes).
- MLflow's SDK path on `edge_net`, `ai_net`, `mng_data_net` and `object_net`
  is not authenticated like its browser route (Risks).

## 관계와 출처

### 관련 문서

#### Decisions

- [PROD-ADR-0005 original local AI decision](../02.decisions/0005-ollama-openwebui-local-ai.md)
- [PROD-ADR-0022 current HOME and LAB membership](../02.decisions/0022-home-lab-membership.md)

#### Requirement Mapping

- [REQ-0009 AI requirements](../../01.requirements/0009-ai.md)

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
