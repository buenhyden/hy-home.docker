---
title: "AI와 검색 런북"
version: "1.1.3"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
---

# AI와 검색 런북

## Responsibility

### Purpose

AI와 검색의 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0034-qdrant.md](0034-qdrant.md) | 범위: root에 포함된 Qdrant 서비스의 상태, SSO 뒤의 REST route 전제, 영속 경로, 증거 수집을 파괴적 데이터 작업 없이 점검한다. 이 런북은 health triage와 별도 승인 후 수행할 Qdrant snapshot의 격리 복 |
| [0055-gpu-recovery.md](0055-gpu-recovery.md) | 서버 A HOME의 GPU 컨테이너(현재 `dcgm-exporter`) 가속 복구 절차다. |
| [0056-ollama.md](0056-ollama.md) | 이 런북은 서버 B의 Ollama 추론 계층 장애에 대한 실행 절차를 제공한다. API 무응답, GPU 미적재(CPU fallback), VRAM 부족, 모델 누락을 진단하고 소비자 영향을 최소화한다. |
| [0058-ai-optimization-hardening.md](0058-ai-optimization-hardening.md) | 이 런북은 `08-ai` 하드닝 항목에서 발생하는 회귀를 즉시 복구하기 위한 실행 절차를 제공한다. gateway/SSO 체인 누락, HOME에 되살아난 Ollama route·서비스, Open WebUI LAB 경계 드리프트, exporter 지표 실패, CI 게이트 실패를 중심으로 점검/복구한다. |
| [0081-comfyui.md](0081-comfyui.md) | 퇴역한 ComfyUI의 재도입·복원 순서를 다룬다. 실행 중인 서비스의 런북이 아니다. |
| [0091-crawl4ai.md](0091-crawl4ai.md) | 이 런북은 OPTIONAL `crawl4ai`(`crawl4ai`, `crawl4ai-egress`, profile `crawl4ai`)의 시작 실패, 토큰 노출, 메모리 압박 대응과 consumer 연결·해제, 제거 절차를 다룬다. |
| [0110-searxng.md](0110-searxng.md) | 이 런북은 공유 `searxng`(profile `searxng`)의 기동 실패, 소비자의 연결 거부, 빈 검색 결과, 소비자 연결·해제와 제거를 다룬다. |
| [0113-firecrawl.md](0113-firecrawl.md) | Firecrawl 빌드(SSD 빌더)·기동·진단·설정 확인 절차다. |
| [0112-llm-wiki.md](0112-llm-wiki.md) | 이 런북은 독립 LLM Wiki(project `hy-home-llm-wiki`)의 서버 B 모델·Wiki 앱 경보 대응과 독립 대상 복원 순서를 다룬다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 런북 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
