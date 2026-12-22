---
title: "AI와 검색 정책"
version: "1.1.4"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
---

# AI와 검색 정책

## Responsibility

### Purpose

AI와 검색의 적용 범위의 필수 통제, 승인, 예외와 검토 기준을 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0034-qdrant.md](0034-qdrant.md) | 이 정책은 root-active `HOME` Qdrant 운영 기준을 정의한다. 기준은 Qdrant Compose 구현의 단일 service, exact `ai`/`ai-llm`/`qdrant` profiles, `ai_net`, API key sec |
| [0056-ollama.md](0056-ollama.md) | 이 문서는 Ollama 운영 정책을 정의한다. 제한된 GPU 자원에서 안정적으로 추론 서비스를 제공하기 위해 모델 도입 기준, 리소스 사용 한계, 장애 대응 기준을 규정한다. |
| [0058-ai-optimization-hardening.md](0058-ai-optimization-hardening.md) | 이 문서는 `08-ai` 계층의 최적화/하드닝 운영 정책을 정의한다. gateway 경계 보안, Ollama GPU 보호, Open WebUI LAB 경계, 모델 승격/접근 통제/로그 보존 정책을 통제한다. |
| [0081-comfyui.md](0081-comfyui.md) | 퇴역한 ComfyUI의 상태와 재도입 조건을 정의한다. |
| [0091-crawl4ai.md](0091-crawl4ai.md) | Crawl4AI는 SSRF가 가능한 서비스다. 격리와 인증을 유지하고 등록된 consumer만 쓴다. |
| [0110-searxng.md](0110-searxng.md) | SearXNG는 HOME의 공유 메타검색 서비스다. 들어오는 경로를 internal `search_net`과 Traefik `searxng-api`(`searxng-gate`) 두 가지로 제한한다. |
| [0113-firecrawl.md](0113-firecrawl.md) | Firecrawl은 SSRF 가능 서비스다. 고정 판본과 검토된 패치로 빌드하고 전용 저장소·전용 egress로 격리한다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 정책 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
