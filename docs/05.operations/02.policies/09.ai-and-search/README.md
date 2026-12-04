---
title: "AI와 검색 정책"
version: "1.0.2"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-04"
layer: "operations"
---

# AI와 검색 정책

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

독자는 아래 역할 본문에서 이 문서가 제공하는 정보와 판단을 확인합니다.

### 책임과 적용 범위

적용 대상과 유지 책임은 frontmatter와 역할 본문의 범위 선언이 소유합니다.

## 내용 계약

### 입력과 전제

실제 입력과 전제는 아래 역할 본문의 해당 항목을 따릅니다.

### 본문과 규칙

#### Responsibility

##### Purpose

###### Purpose and Readers
<!-- core-payload-level:4 -->

AI와 검색의 적용 범위의 필수 통제, 승인, 예외와 검토 기준을 확인한다.

###### Inputs and Outputs
<!-- core-payload-level:4 -->

이 폴더는 아래 문서의 정책 역할만 소유한다. 구현과 운영 결과는 각 소유 문서와 Task에서 확인한다.

##### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

#### Current Contents

##### Paths

| Path | Purpose |
| --- | --- |
| `0034-qdrant.md` | 이 정책은 root-active `HOME` Qdrant 운영 기준을 정의한다. 기준은 Qdrant Compose 구현의 단일 service, exact `ai`/`ai-llm`/`qdrant` profiles, `ai_net`, API key sec |
| `0056-ollama.md` | 이 문서는 Ollama 운영 정책을 정의한다. 제한된 GPU 자원에서 안정적으로 추론 서비스를 제공하기 위해 모델 도입 기준, 리소스 사용 한계, 장애 대응 기준을 규정한다. |
| `0058-ai-optimization-hardening.md` | 이 문서는 `08-ai` 계층의 최적화/하드닝 운영 정책을 정의한다. gateway 경계 보안, Ollama GPU 보호, Open WebUI LAB 경계, 모델 승격/접근 통제/로그 보존 정책을 통제한다. |
| `0073-open-notebook.md` | Open Notebook은 OPTIONAL 지식/모델 워크스페이스다. 콘텐츠, 데이터베이스, provider 자격 증명, 암호화 키가 하나의 복구 경계를 이룬다. |
| `0081-comfyui.md` | 퇴역한 ComfyUI의 상태와 재도입 조건을 정의한다. |
| `0091-crawl4ai.md` | Crawl4AI는 SSRF가 가능한 서비스다. 검토된 consumer가 필요로 할 때까지 격리하고 인증을 적용한 채 사용하지 않는 상태로 유지한다. |
| `0110-searxng.md` | SearXNG는 HOME의 공유 메타검색 서비스다. 들어오는 경로를 internal `search_net`과 호스트 loopback 두 가지로 제한한다. |
| `0113-firecrawl.md` | Firecrawl은 SSRF 가능 서비스다. 고정 판본과 검토된 패치로 빌드하고 전용 저장소·전용 egress로 격리한다. |

###### Current Items
<!-- core-payload-level:4 -->

| 문서 | 식별자 | 한 줄 역할 |
| --- | --- | --- |
| [Qdrant Operations Policy](0034-qdrant.md) | `POL-0034` | 이 정책은 root-active `HOME` Qdrant 운영 기준을 정의한다. 기준은 Qdrant Compose 구현의 단일 service, exact `ai`/`ai-llm`/`qdrant` profiles, `ai_net`, API key sec |
| [Ollama Operations Policy](0056-ollama.md) | `POL-0056` | 이 문서는 Ollama 운영 정책을 정의한다. 제한된 GPU 자원에서 안정적으로 추론 서비스를 제공하기 위해 모델 도입 기준, 리소스 사용 한계, 장애 대응 기준을 규정한다. |
| [08-AI Optimization Hardening Operations Policy](0058-ai-optimization-hardening.md) | `POL-0058` | 이 문서는 `08-ai` 계층의 최적화/하드닝 운영 정책을 정의한다. gateway 경계 보안, Ollama GPU 보호, Open WebUI LAB 경계, 모델 승격/접근 통제/로그 보존 정책을 통제한다. |
| [Open Notebook Operations Policy](0073-open-notebook.md) | `POL-0073` | Open Notebook은 OPTIONAL 지식/모델 워크스페이스다. 콘텐츠, 데이터베이스, provider 자격 증명, 암호화 키가 하나의 복구 경계를 이룬다. |
| [ComfyUI Policy](0081-comfyui.md) | `POL-0081` | 퇴역한 ComfyUI의 상태와 재도입 조건을 정의한다. |
| [Crawl4AI Operations Policy](0091-crawl4ai.md) | `POL-0091` | Crawl4AI는 SSRF가 가능한 서비스다. 검토된 consumer가 필요로 할 때까지 격리하고 인증을 적용한 채 사용하지 않는 상태로 유지한다. |
| [SearXNG Operations Policy](0110-searxng.md) | `POL-0110` | SearXNG는 HOME의 공유 메타검색 서비스다. 들어오는 경로를 internal `search_net`과 호스트 loopback 두 가지로 제한한다. |
| [Firecrawl Operations Policy](0113-firecrawl.md) | `POL-0113` | Firecrawl은 SSRF 가능 서비스다. 고정 판본과 검토된 패치로 빌드하고 전용 저장소·전용 egress로 격리한다. |

###### Classification
<!-- core-payload-level:4 -->

이 폴더의 문서는 모두 정책 역할이며 `POL-NNNN` 식별자를 쓴다. 같은 subject의 다른 역할 문서는 있는 경우 같은 번호와 slug로 다른 역할 폴더에 있다.

##### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [상위 정책 분류](../README.md)
- [운영 문서](../../README.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [문서 작성 계약](../../../00.workspace/03.process/documentation-protocol.md)
- [README 템플릿](../../../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

##### Checks

###### Create and Review
<!-- core-payload-level:4 -->

1. 식별자와 문서 제목으로 대상을 고른다.
2. 적용 범위의 필수 통제, 승인, 예외와 검토 기준을 확인한다.
3. 변경 시 원래 식별자와 생성일을 보존하고 이 목록과 현재 링크를 함께 갱신한다.
4. 문서 경로·메타데이터·링크·운영 카탈로그 검사와 소유 Task의 실제 검증 결과를 확인한다.

###### Transition and Exit
<!-- core-payload-level:4 -->

문서는 `operational-policy` 수명주기(draft, in-review, active, deprecated, superseded, retired)를 따른다. superseded 또는 retired에 이른 문서는 [은퇴 전제 조건](../../../00.workspace/03.process/documentation-protocol.md#retirement-preconditions)을 모두 충족할 때에만 남아야 할 내용을 소유 문서에 요약한 뒤 삭제하고, 번호를 Registry `reserved_history`에 추가하며, 이 목록의 행과 링크를 같은 변경에서 제거한다.

## 적용과 확인

### 적용 방법

아래 역할 본문의 절차나 탐색 순서에 따라 사용합니다.

### 확인 기준

해당 문서에 선언된 확인 기준과 한계만 적용하며 실행·검증·인수를 구분합니다.

## 관계와 출처

### 관련 문서

현재 소유자와 의존 문서의 연결은 아래 역할 본문의 링크가 소유합니다.

### 외부 근거

외부 출처와 적용 한계는 아래 역할 본문에 선언된 범위이며 권한을 부여하지 않습니다.
