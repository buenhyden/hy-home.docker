---
title: "AI와 검색 런북"
version: "1.0.2"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-11-30"
layer: "operations"
---

# AI와 검색 런북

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

AI와 검색의 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.

###### Inputs and Outputs
<!-- core-payload-level:4 -->

이 폴더는 아래 문서의 런북 역할만 소유한다. 구현과 운영 결과는 각 소유 문서와 Task에서 확인한다.

##### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

#### Current Contents

##### Paths

| Path | Purpose |
| --- | --- |
| `0034-qdrant.md` | 범위: root에 포함된 Qdrant 서비스의 상태, SSO 뒤의 REST route 전제, 영속 경로, 증거 수집을 파괴적 데이터 작업 없이 점검한다. 이 런북은 health triage와 별도 승인 후 수행할 Qdrant snapshot의 격리 복 |
| `0055-gpu-recovery.md` | > Scope: `infra/08-ai`의 `ollama` NVIDIA GPU 가속 복구. 이 런북은 Ollama 컨테이너가 NVIDIA GPU를 인식하지 못하거나 CPU fallback으로 동작할 때 실행한다. 호스트 드라이버, NVIDIA Cont |
| `0056-ollama.md` | 이 런북은 Ollama 추론 계층 장애에 대한 즉시 실행 절차를 제공한다. GPU 미인식, VRAM OOM, API 장애를 신속히 진단·복구하고 상위 서비스 영향도를 최소화한다. > 범위: Ollama 추론 서비스 - Ollama |
| `0058-ai-optimization-hardening.md` | 이 런북은 `08-ai` 하드닝 항목에서 발생하는 회귀를 즉시 복구하기 위한 실행 절차를 제공한다. gateway/SSO 체인 누락, Ollama concurrency 설정 누락, Open WebUI stateful 드리프트, exporter heal |
| `0073-open-notebook.md` | 이 런북은 OPTIONAL Open Notebook(`open_notebook`, `surrealdb`, profile `notebook`)의 장애 진단, 백업·격리 복원, 업그레이드 절차를 다룬다. 데이터베이스와 앱 데이터, 암호화 키가 하나의 복구 |
| `0081-comfyui.md` | 퇴역한 ComfyUI의 재도입·복원 순서를 다룬다. 실행 중인 서비스의 런북이 아니다. |
| `0091-crawl4ai.md` | 이 런북은 OPTIONAL `crawl4ai`(`crawl4ai`, `crawl4ai-egress`, profile `crawl4ai`)의 시작 실패, 토큰 노출, 메모리 압박 대응과 consumer 연결·해제, 제거 절차를 다룬다. |
| `0110-searxng.md` | 이 런북은 공유 `searxng`(profile `searxng`)의 기동 실패, 소비자의 연결 거부, 빈 검색 결과, 소비자 연결·해제와 제거를 다룬다. |
| `0113-firecrawl.md` | Firecrawl 빌드(SSD 빌더)·기동·진단·설정 확인 절차다. |
| `0112-llm-wiki.md` | 이 런북은 독립 LLM Wiki(project `hy-home-llm-wiki`)의 서버 B 모델·Wiki 앱 경보 대응과 독립 대상 복원 순서를 다룬다. |

###### Current Items
<!-- core-payload-level:4 -->

| 문서 | 식별자 | 한 줄 역할 |
| --- | --- | --- |
| [Qdrant Health and Recovery Triage Runbook](0034-qdrant.md) | `RUN-0034` | 범위: root에 포함된 Qdrant 서비스의 상태, SSO 뒤의 REST route 전제, 영속 경로, 증거 수집을 파괴적 데이터 작업 없이 점검한다. 이 런북은 health triage와 별도 승인 후 수행할 Qdrant snapshot의 격리 복 |
| [AI GPU Recovery Runbook](0055-gpu-recovery.md) | `RUN-0055` | > Scope: `infra/08-ai`의 `ollama` NVIDIA GPU 가속 복구. 이 런북은 Ollama 컨테이너가 NVIDIA GPU를 인식하지 못하거나 CPU fallback으로 동작할 때 실행한다. 호스트 드라이버, NVIDIA Cont |
| [Ollama Runbook](0056-ollama.md) | `RUN-0056` | 이 런북은 Ollama 추론 계층 장애에 대한 즉시 실행 절차를 제공한다. GPU 미인식, VRAM OOM, API 장애를 신속히 진단·복구하고 상위 서비스 영향도를 최소화한다. > 범위: Ollama 추론 서비스 - Ollama |
| [08-AI Optimization Hardening Runbook](0058-ai-optimization-hardening.md) | `RUN-0058` | 이 런북은 `08-ai` 하드닝 항목에서 발생하는 회귀를 즉시 복구하기 위한 실행 절차를 제공한다. gateway/SSO 체인 누락, Ollama concurrency 설정 누락, Open WebUI stateful 드리프트, exporter heal |
| [Open Notebook Recovery Runbook](0073-open-notebook.md) | `RUN-0073` | 이 런북은 OPTIONAL Open Notebook(`open_notebook`, `surrealdb`, profile `notebook`)의 장애 진단, 백업·격리 복원, 업그레이드 절차를 다룬다. 데이터베이스와 앱 데이터, 암호화 키가 하나의 복구 |
| [ComfyUI Runbook](0081-comfyui.md) | `RUN-0081` | 퇴역한 ComfyUI의 재도입·복원 순서를 다룬다. 실행 중인 서비스의 런북이 아니다. |
| [Crawl4AI Recovery Runbook](0091-crawl4ai.md) | `RUN-0091` | 이 런북은 OPTIONAL `crawl4ai`(`crawl4ai`, `crawl4ai-egress`, profile `crawl4ai`)의 시작 실패, 토큰 노출, 메모리 압박 대응과 consumer 연결·해제, 제거 절차를 다룬다. |
| [SearXNG Recovery Runbook](0110-searxng.md) | `RUN-0110` | 이 런북은 공유 `searxng`(profile `searxng`)의 기동 실패, 소비자의 연결 거부, 빈 검색 결과, 소비자 연결·해제와 제거를 다룬다. |
| [Firecrawl Recovery Runbook](0113-firecrawl.md) | `RUN-0113` | Firecrawl 빌드(SSD 빌더)·기동·진단·설정 확인 절차다. |
| [LLM Wiki Operations Runbook](0112-llm-wiki.md) | `RUN-0112` | 이 런북은 독립 LLM Wiki(project `hy-home-llm-wiki`)의 서버 B 모델·Wiki 앱 경보 대응과 독립 대상 복원 순서를 다룬다. |

###### Classification
<!-- core-payload-level:4 -->

이 폴더의 문서는 모두 런북 역할이며 `RUN-NNNN` 식별자를 쓴다. 같은 subject의 다른 역할 문서는 있는 경우 같은 번호와 slug로 다른 역할 폴더에 있다.

##### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [상위 런북 분류](../README.md)
- [운영 문서](../../README.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [문서 작성 계약](../../../00.workspace/03.process/documentation-protocol.md)
- [README 템플릿](../../../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

##### Checks

###### Create and Review
<!-- core-payload-level:4 -->

1. 식별자와 문서 제목으로 대상을 고른다.
2. 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.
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
