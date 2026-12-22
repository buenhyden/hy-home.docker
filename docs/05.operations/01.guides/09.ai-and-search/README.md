---
title: "AI와 검색 가이드"
version: "1.1.5"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
---

# AI와 검색 가이드

## Responsibility

### Purpose

AI와 검색의 정상 구성과 사용 전제를 이해하고 필요한 통제와 실행 절차로 연결한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0034-qdrant.md](0034-qdrant.md) | 이 문서는 root compose에 active include된 [Qdrant Compose 구현](../../../../infra/04-data/qdrant/docker-compose.yml)을 설명한다. |
| [0056-ollama.md](0056-ollama.md) | 서버 B native Ollama의 모델 운용과 HOME `ollama-exporter` 관측 경로를 안내한다. |
| [0058-ai-optimization-hardening.md](0058-ai-optimization-hardening.md) | 이 문서는 `08-ai` 계층의 최적화/하드닝 변경을 운영자와 개발자가 재현 가능하게 적용하기 위한 가이드다. gateway 경계 보안, GPU concurrency 제어, stateful 템플릿 일관성, health 기반 검증 절차를 제공한다. |
| [0059-rag-workflow.md](0059-rag-workflow.md) | 독립 LAB Open WebUI 안의 RAG 흐름을 설명한다. HOME RAG는 Qdrant와 n8n이 맡는다. |
| [0081-comfyui.md](0081-comfyui.md) | 퇴역한 ComfyUI(PROD-ADR-0023)의 설정 기록이다. 실행 중인 서비스가 아니다. |
| [0091-crawl4ai.md](0091-crawl4ai.md) | `crawl4ai`로 선택하는 크롤러의 접근 조건이다. 소비자는 `crawl4ai-api`로 호출하는 Hermes·OpenClaw와 n8n이다. |
| [0110-searxng.md](0110-searxng.md) | SearXNG를 공유 HOME 메타검색으로 쓰는 방법이다. 컨테이너는 internal `search_net`, 다른 host의 프로그램은 `searxng-api`로 JSON API를 호출한다. |
| [0113-firecrawl.md](0113-firecrawl.md) | 자체 호스팅 Firecrawl의 구성·내부 확인·검색 응답 코드다. 소비자는 `firecrawl-gate`를 거쳐 호출한다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 가이드 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
