---
title: "Open WebUI Architecture Description"
version: "3.0.1"
type: "sdlc/product-architecture-description"
status: "approved"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: product
updated: "2026-12-22"
artifact_id: "PROD-AD-0013"
parent_ids:
- "REQ-0013"
created: "2026-03-27"
---

# Open WebUI Architecture Description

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

- **Owns:** the web UI and backend, RAG orchestration, and user, chat, upload
  and vector-store data under `/app/backend/data`.
- **Consumes:** an approved, reachable Ollama endpoint for inference and
  embeddings (`RAG_EMBEDDING_ENGINE: ollama`), and native Keycloak OIDC
  through the `home-openwebui` client and Keycloak gateway name.
- **Does not own:** model weights (Ollama) or any Qdrant collection. Compose
  sets no external vector database, so RAG vectors use the application's
  built-in store in its data volume.
- **Non-goals:** model training or fine-tuning.

###### Purpose and Readers
<!-- core-payload-level:5 -->

Open WebUI is an independent LAB for evaluating chat and retrieval-augmented
generation (RAG) with a local Ollama endpoint. Its obligations are owned by
[REQ-0013](../../01.requirements/0013-ai-open-webui.md).

###### Context
<!-- core-payload-level:5 -->

The LAB publishes the UI on its own bind address. It uses the operator's approved Ollama endpoint and reaches the identity provider through the Keycloak gateway name. Successful browser access and authentication require a suitable LAB origin and separate runtime evidence.

###### Constraints
<!-- core-payload-level:4 -->

The service is stateful on local storage; horizontal scaling would first need an external database and vector store. Compose disables password login, signup, email merge and OAuth role/group management. Runtime pins are owned by Compose/Dockerfile declarations; the [derived Compose image projection](../../../infra/tech-stack.versions.json) supplies drift verification.

#### 컴포넌트 및 데이터 흐름

##### Structure

###### Building Blocks
<!-- core-payload-level:4 -->

[`labs/open-webui/docker-compose.yml`](../../../labs/open-webui/docker-compose.yml)
defines the `open-webui` service on `lab_open_webui_net` alone. It declares no
gateway route or HOME network attachment. Its native OIDC entrypoint reads the
LAB-only Compose secret. The former HOME OpenBao Agent output was removed on 2026-11-25.

###### Interfaces
<!-- core-payload-level:4 -->

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Ollama inference and embedding endpoint | Approved Ollama endpoint | `open-webui` | `LAB_OPEN_WEBUI_OLLAMA_BASE_URL` with `RAG_EMBEDDING_ENGINE: ollama` | A missing or unreachable model endpoint blocks chat and embedding acceptance. |
| Native Keycloak OIDC | Keycloak through the Keycloak gateway name | `open-webui` (`home-openwebui` client) | PKCE S256 with a LAB-only client secret; [PROD-ADR-0019 native OIDC decision](../02.decisions/0019-native-oidc-open-webui-and-airflow.md) | The description records no failure handling for this interface. |
| Web UI host publication | `open-webui` | Browsers on the LAB bind address (default `127.0.0.1:18095`) | [`labs/open-webui/docker-compose.yml`](../../../labs/open-webui/docker-compose.yml) | The description records no failure handling for this interface. |
| `/health` on container port `8080` | `open-webui` | The description names no consumer for this interface. | The description links no contract for this interface. | The description records no failure handling for this interface. |

- `LAB_OPEN_WEBUI_OLLAMA_BASE_URL` selects the approved local inference and
  embedding endpoint.
- The native Keycloak OIDC configuration uses PKCE S256 and a LAB-only
  client secret. The declared callback still uses the prior gateway origin.
  LAB login requires a registered redirect for an approved HTTPS origin.
- `/health` on container port `8080` reports application health.

##### Runtime Behavior

###### Normal Flow
<!-- core-payload-level:4 -->

###### Runtime View
<!-- core-payload-level:5 -->

- User input -> Open WebUI -> Ollama (generation).
- Document upload -> Open WebUI -> Ollama (embedding) -> built-in vector store.
- Query -> built-in vector store (retrieval) -> context and prompt -> Ollama.

###### Failure and Recovery
<!-- core-payload-level:4 -->

A missing or unreachable model endpoint blocks chat and embedding acceptance.
Compose does not order Ollama startup across project boundaries. Chat state and
RAG vectors share one data volume. A write-stopped capture and a verified
isolated restore are separate steps under RUN-0057.

#### 배포·운영 토폴로지

##### Deployment View

The independent `lab-open-webui` profile defines `/health` on container port
`8080`. Its host publication defaults to `127.0.0.1:18095`. It uses the CUDA
image pinned in Compose without a GPU reservation. The LAB data bind at
`${LAB_DATA_DIR}/open-webui/data` holds SQLite, uploads, vectors and the
session key. Root Compose excludes the LAB. HOME promotion stays undecided,
and retirement of earlier HOME state requires separate approval under RUN-0057.

#### 지속 운영 문서 승격 계획

- [PROD-AD-0008 AI infrastructure](0008-ai-architecture.md)
- [RUN-0057 LAB operation and separately approved HOME retirement](../../05.operations/03.runbooks/15.labs/0057-open-webui.md)

##### Evolution

Moving RAG vectors to Qdrant would need a Compose change and a new decision;
none is current.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

#### Quality Attributes

- **Security:** native Keycloak OIDC with password login, signup, email merge
  and OAuth role/group management disabled. LAB login depends on approval of
  the secure origin described above.
- **Reliability:** depends on a healthy Ollama service.
- **Recoverability:** preserve the full LAB data root and the corresponding
  credential custody. HOME Restic does not cover LAB state.

#### Risks

- The service is stateful on local storage; horizontal scaling would first need
  an external database and vector store.

#### Trade-offs

- The service is stateful on local storage with RAG vectors in the built-in
  store of its data volume; horizontal scaling would first need an external
  database and vector store (Constraints, Risks).
- Chat state and RAG vectors share one data volume (Failure and Recovery).
- Reliability depends on a healthy Ollama service, and Compose does not order
  Ollama startup across project boundaries (Quality Attributes, Failure and
  Recovery).
- Password login, signup, email merge and OAuth role/group management are
  disabled in favor of native Keycloak OIDC; LAB login depends on approval of
  a secure origin (Quality Attributes).
- HOME Restic does not cover LAB state (Quality Attributes).

## 관계와 출처

### 관련 문서

#### Decisions

- [PROD-ADR-0019 native OIDC decision](../02.decisions/0019-native-oidc-open-webui-and-airflow.md)
- [PROD-ADR-0022 current placement](../02.decisions/0022-home-lab-membership.md)

#### Requirement Mapping

- [REQ-0013 Open WebUI requirement](../../01.requirements/0013-ai-open-webui.md)

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
