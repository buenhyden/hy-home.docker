---
title: "08-AI Optimization Hardening Architecture Description"
version: "3.0.0"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-16"
artifact_id: "PROD-AD-0019"
parent_ids:
- "REQ-0009"
created: "2026-03-28"
---

# 08-AI Optimization Hardening Architecture Description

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

- **Owns**: the Open WebUI LAB access and stateful storage boundaries, the
  `ollama-exporter` metrics view of Ollama on server B (PROD-ADR-0023), and the `08-ai` checks of the hardening gate.
- **Consumes**: the `01-gateway` standard middleware chain, the `02-auth`
  ForwardAuth middleware and Keycloak OIDC.
- **Does not own**: model training or fine-tuning, Qdrant schema and index
  operation, and the other `08-ai` packages (Crawl4AI, MLflow; ComfyUI is retired by PROD-ADR-0023, and Open
  Notebook is a LAB since 2026-12-05), whose boundaries are recorded by their own owners; Open Notebook
  and MLflow are in [PROD-AD-0021](0021-laboratory-optimization-hardening-architecture.md).
- **Non-goals**: a distributed GPU scheduler and parallel external LLM
  providers.

###### Purpose and Readers
<!-- core-payload-level:5 -->

This Description records the hardening scope for the HOME `ollama-exporter` (Ollama itself runs on server B, PROD-ADR-0023) and the independent Open WebUI LAB. It covers
their distinct access and identity boundaries, GPU concurrency limits,
stateful storage and the shared hardening gate.
Requirement owners, implementers and operators share these concerns; the tier
structure itself is in [PROD-AD-0008](0008-ai-architecture.md).

###### Context
<!-- core-payload-level:5 -->

HOME has no Ollama route; the engine runs on server B behind a Windows firewall that admits only server A. Open WebUI uses a separate
LAB bind, native Keycloak OIDC, and an approved, reachable Ollama endpoint
for generation and embedding. The LAB has no gateway route or HOME network
attachment.

###### Constraints
<!-- core-payload-level:4 -->

LAB login requires a separately approved HTTPS origin and matching identity
redirect.
Static hardening evidence covers configuration, while service health and
login require an actual runtime check.

#### 컴포넌트 및 데이터 흐름

##### Structure

###### Building Blocks
<!-- core-payload-level:4 -->

- **Ingress**: no Ollama route exists in HOME. Open WebUI uses the bind in
  [`labs/open-webui/docker-compose.yml`](../../../labs/open-webui/docker-compose.yml)
  and native Keycloak OIDC with the login form and OAuth sign-up disabled.
- **Inference and RAG**: Open WebUI calls Ollama for generation and embedding
  (`RAG_EMBEDDING_ENGINE: ollama`). It sets no external vector database, so its
  vector store is the default embedded store inside its own data volume.
- **Control**: the gateway and identity middleware, the hardening script and
  CI job, and the Operations guide, policy and runbook.

###### Interfaces
<!-- core-payload-level:4 -->

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Open WebUI LAB bind | Open WebUI | The description names no consumer for this interface. | [`labs/open-webui/docker-compose.yml`](../../../labs/open-webui/docker-compose.yml) with native Keycloak OIDC | The description records no failure handling for this interface. |
| `LAB_OPEN_WEBUI_OLLAMA_BASE_URL` generation and embedding endpoint | Approved, reachable Ollama endpoint | Open WebUI | The description links no contract for this interface. | LAB health checks do not order startup across projects; verify access to the approved Ollama endpoint before accepting chat or embedding. |
| SSO and identity | `02-auth` ForwardAuth middleware and Keycloak OIDC | Open WebUI | [PROD-ADR-0019](../02.decisions/0019-native-oidc-open-webui-and-airflow.md) for Open WebUI native Keycloak OIDC | The description records no failure handling for this interface. |
| Metrics | `ollama-exporter` | The description names no consumer for this interface. | The description links no contract for this interface. | The description records no failure handling for this interface. |

- Open WebUI uses its independent LAB bind.
- Open WebUI uses `LAB_OPEN_WEBUI_OLLAMA_BASE_URL` for generation and embedding.
- Ollama concurrency and context limits are set on server B (RUN-0056).

##### Runtime Behavior

###### Normal Flow
<!-- core-payload-level:4 -->

###### Runtime View
<!-- core-payload-level:5 -->

- **Entities**: model artifacts, conversation and session metadata, and
  embedding vectors.
- **Storage**: the Ollama model store lives on server B; Open WebUI state,
  including its embedded vector store, is bound from
  `${LAB_DATA_DIR}/open-webui/data`.
- **Concurrency**: Ollama on server B runs `OLLAMA_NUM_PARALLEL=2` and
  `OLLAMA_MAX_LOADED_MODELS=2` (RUN-0056).

###### Failure and Recovery
<!-- core-payload-level:4 -->

LAB health checks do not order startup across projects. Verify access to the
approved Ollama endpoint before accepting chat or embedding. Losing the Open WebUI data bind
loses the embedded RAG index and application state. The operations owners
linked under 지속 운영 문서 승격 계획 govern change and recovery.

#### 배포·운영 토폴로지

##### Deployment View

- **Platform**: root Compose includes `infra/08-ai/ollama` (`ollama-exporter` only). Open WebUI lives in a separate Compose project and
  `lab-open-webui` profile with its own network and data root.
- **Evidence**: `scripts/validation/validate-docker-compose.sh`,
  `scripts/hardening/check-all-hardening.sh 08-ai` and the CI
  `infrastructure-hardening` job. These are static checks; they prove no
  running service or login.

#### 지속 운영 문서 승격 계획

- **Tier Architecture Description**: [PROD-AD-0008 AI Infrastructure Architecture Description](0008-ai-architecture.md)
- **Open WebUI Architecture Description**: [PROD-AD-0013](0013-open-webui-architecture.md)
- **Guide**: [AI optimization hardening guide](../../05.operations/01.guides/09.ai-and-search/0058-ai-optimization-hardening.md)
- **Policy**: [AI optimization hardening policy](../../05.operations/02.policies/09.ai-and-search/0058-ai-optimization-hardening.md)
- **Runbook**: [AI optimization hardening runbook](../../05.operations/03.runbooks/09.ai-and-search/0058-ai-optimization-hardening.md)

##### Evolution

- **Ollama**: a model cache and storage policy, a GPU scheduling ceiling and a
  model promotion procedure from experiment to production.
- **Open WebUI**: role- or environment-based model access and a conversation
  log retention and masking policy.

Runtime pins are owned by Compose/Dockerfile declarations; the [derived Compose image projection](../../../infra/tech-stack.versions.json) supplies Compose-image drift verification.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

#### Quality Attributes

- **Performance**: the Ollama concurrency ceiling on server B bounds GPU load.
- **Security**: Ollama has no authentication and relies on the server B firewall.
  Open WebUI uses its LAB bind and native OIDC.
- **Reliability**: each project has its own health checks and requires a
  reachable dependency where applicable.
- **Observability**: `ollama-exporter` supplies metrics, and the hardening gate
  detects contract drift.

#### Risks

- Open WebUI relies on its own OIDC configuration rather than gateway
  ForwardAuth, so a change to that configuration changes its access boundary.
- The embedded vector store shares the Open WebUI volume; losing it loses the
  RAG index along with the application state.

#### Trade-offs

- The Ollama concurrency ceiling on server B (`OLLAMA_NUM_PARALLEL=2`,
  `OLLAMA_MAX_LOADED_MODELS=2`) bounds GPU load; a
  distributed GPU scheduler is a non-goal (Runtime View, System Boundary).
- Open WebUI relies on its own OIDC configuration rather than gateway
  ForwardAuth, so a change to that configuration changes its access boundary
  (Risks).
- Open WebUI sets no external vector database; the embedded store shares its
  data volume, so losing that bind loses the RAG index with the application
  state (Risks, Failure and Recovery).
- Static hardening evidence covers configuration only; service health and
  login require an actual runtime check (Constraints).

## 관계와 출처

### 관련 문서

#### Decisions

- **Identity decision**: [PROD-ADR-0019](../02.decisions/0019-native-oidc-open-webui-and-airflow.md)
- **Current placement**: [PROD-ADR-0022](../02.decisions/0022-home-lab-membership.md)

#### Requirement Mapping

- **PRD**: [REQ-0009](../../01.requirements/0009-ai.md)

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
