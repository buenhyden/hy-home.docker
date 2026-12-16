---
title: "08-AI Optimization Hardening Usage Guide"
version: "2.2.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "GDE-0058"
parent_ids:
- "POL-0058"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# 08-AI Optimization Hardening Usage Guide

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the guide payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose

##### Audience

`08-ai` 계층의 최적화/하드닝 변경을 적용하는 SRE/Platform Operator, DevOps Engineer, AI Platform Owner.

##### Outcome

이 문서는 `08-ai` 계층의 최적화/하드닝 변경을 운영자와 개발자가 재현 가능하게 적용하기 위한 가이드다. gateway 경계 보안, GPU concurrency 제어, stateful 템플릿 일관성, health 기반 검증 절차를 제공한다.

**대상**

- SRE / Platform Operator
- DevOps Engineer
- AI Platform Owner

**목적**

- HOME에 Ollama 서비스·route·자격이 다시 생기지 않게 한다. Ollama는 Windows 호스트의 native 서비스다([Ollama Operations Policy](../../02.policies/09.ai-and-search/0056-ollama.md)).
- `ollama-exporter`가 그 Ollama의 지표를 읽는지 확인한다.
- Open WebUI LAB(`labs/open-webui/docker-compose.yml`)의 LAB 경계와 native OIDC 설정을 같은 08-ai 검사로 지킨다.
- AI 하드닝 회귀를 script/CI로 조기 차단한다.
- 카탈로그 확장 항목(모델 승격/접근 분리/로그 정책)을 운영 기준으로 반영한다.

###### Boundaries
<!-- core-payload-level:4 -->

- Declared parent: [08-AI Optimization Hardening Operations Policy](../../02.policies/09.ai-and-search/0058-ai-optimization-hardening.md) (`POL-0058`)
- Governing authority: [08-AI Optimization Hardening Operations Policy](../../02.policies/09.ai-and-search/0058-ai-optimization-hardening.md)
- Subject peers: [Policy](../../02.policies/09.ai-and-search/0058-ai-optimization-hardening.md) (`POL-0058`), [Runbook](../../03.runbooks/09.ai-and-search/0058-ai-optimization-hardening.md) (`RUN-0058`)

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.

- [Operations index](../../README.md)
- [Operations policy](../../02.policies/09.ai-and-search/0058-ai-optimization-hardening.md)

#### Prerequisites

##### Environment

###### 사전 조건
<!-- core-payload-level:4 -->

- Docker / Docker Compose 실행 환경
- Traefik middleware(`gateway-standard-chain`, `sso-errors`, `sso-auth`) 준비

###### 현재 08-ai 실행 흐름
<!-- core-payload-level:4 -->

- **추론(외부)**: 모델 저장소와 GPU는 서버 B의 native Ollama에 있다. HOME 서비스와 서버 A host 프로그램은 `http://192.168.0.22:11434`를 호출하고, HOME에는 추론 container나 fallback engine이 없다. HOME은 `ollama-exporter`(`ai`·`ai-llm`·`ollama` profile)만 두며 이 exporter가 서버 B API를 읽어 `obs_net`에 지표를 낸다. 서버 B가 내려가면 모든 모델 호출자가 실패한다.
- **이미지 생성**: ComfyUI는 퇴역했으며 HOME에 서비스가 없다.
- **실험 추적**: `mlflow`와 일회성 `mlflow-db-provision`은 opt-in `mlops`/`data-science` profile이다. metadata는 `mng-pg`, artifact는 SeaweedFS S3 bucket(기본 `mlflow-artifacts`)에 있으므로 두 저장소를 함께 복구한다. browser route는 `gateway-standard-chain@file,sso-errors@file,sso-auth@file`을 쓴다.
- **웹 추출**: `crawl4ai`, `crawl4ai-gate`, `crawl4ai-egress`는 opt-in `crawl4ai` profile이다. `crawl4ai`는 internal network에만 붙고 인터넷에는 `crawl4ai-egress`를 거쳐서만 나간다.
- **Vector store**: Qdrant는 `04-data`가 소유하고 `ai`·`ai-llm` profile이 함께 선택한다. 사용 여부는 명시적으로 설정한 소비자별 계약으로 판단한다. Open WebUI LAB은 Qdrant가 아닌 자체 embedded store를 쓴다.
- **모델 상태**: 소비자 설정에 모델 이름이 있어도 다운로드·적재·동작이 확인된 것은 아니다. 판단은 [Ollama 정책](../../02.policies/09.ai-and-search/0056-ollama.md)의 관측 규칙을 따른다. API를 직접 호출하는 제품 소비자와 agent의 구독 기반 native 모델 위임은 서로 다른 경로다.

##### Authority

- `infra/08-ai` 수정 권한

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | `bash scripts/hardening/check-all-hardening.sh 08-ai`와 `HYHOME_COMPOSE_PROFILES="core ai" bash scripts/validation/validate-docker-compose.sh`로 정적 구성을 점검한다. | Expected Results의 Common Checks가 통과한다. | 문서에 기록 없음 |
| 2 | HOME에 Ollama route·서비스·`ollama-api` 자격이 없는지, Open WebUI LAB에 route가 없고 `LAB_HOST_BIND_IP` 게시와 `home-openwebui` native OIDC 설정이 있는지 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 3 | Ollama 동시성·큐 상한은 Windows 호스트의 native 설정에서 확인/조정한다(HOME Compose에 두지 않음). | 문서에 기록 없음 | 문서에 기록 없음 |
| 4 | LAB Compose가 `template-stateful-med`와 `lab_open_webui_net`만 사용하는지 확인한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 5 | `ollama-exporter`가 [exporter Compose](../../../../infra/08-ai/ollama/docker-compose.yml)의 `OLLAMA_HOST`를 읽고 metrics healthcheck가 `http://localhost:${OLLAMA_EXPORTER_PORT:-8000}/metrics`를 확인하는지 점검한다. | 문서에 기록 없음 | 문서에 기록 없음 |
| 6 | `bash scripts/validation/check-template-security-baseline.sh`와 `python3 scripts/validation/check-document-links.py --mode traceability`로 기준선을 검증한다. | Expected Results의 Common Checks가 통과한다. | 문서에 기록 없음 |
| 7 | 카탈로그 확장 운영 기준(모델 승격 절차, Open WebUI 모델 접근 권한 분리, 대화 로그 보존/마스킹)을 tasks/operations에 반영한다. | 문서에 기록 없음 | 문서에 기록 없음 |

###### 사용 절차
<!-- core-payload-level:4 -->

1. 정적 구성 점검
   - `bash scripts/hardening/check-all-hardening.sh 08-ai`
   - `HYHOME_COMPOSE_PROFILES="core ai" bash scripts/validation/validate-docker-compose.sh`
   - `infra/08-ai/*/docker-compose.yml` 파일은 선언된 network과 root include context에 의존하므로 service-local 단독 `docker compose config` 대상으로 사용하지 않는다.
2. Gateway/SSO 경계 정렬
   - HOME에는 Ollama route가 없다. Ollama는 Windows 호스트의 native 서비스이며 방화벽이 서버 A만 허용한다(PROD-ADR-0023).
     Open WebUI는 2026-11-10부터 독립 LAB이며 gateway route가 없다. `08-ai` 검사는
     `labs/open-webui/docker-compose.yml`에서 route 부재, `LAB_HOST_BIND_IP` 게시와
     `home-openwebui` native OIDC 설정을 확인한다.
3. Ollama 리소스 보호 확인
   - 동시성·적재·큐 상한은 Windows 호스트의 native Ollama 설정에서 확인/조정한다.
4. Open WebUI LAB 일관성 확인
   - LAB Compose가 `template-stateful-med`와 `lab_open_webui_net`만 사용하는지 확인한다.
5. Exporter 안정성 강화 확인
   - `ollama-exporter`가 [exporter Compose](../../../../infra/08-ai/ollama/docker-compose.yml)의 `OLLAMA_HOST`를 읽는지 확인한다(HOME `ollama` 의존성 없음).
   - metrics healthcheck가 exporter 컨테이너 내부 `http://localhost:${OLLAMA_EXPORTER_PORT:-8000}/metrics`를 확인하는지 점검한다.
6. 기준선 검증 실행
   - `bash scripts/validation/check-template-security-baseline.sh`
   - `python3 scripts/validation/check-document-links.py --mode traceability`
7. 카탈로그 확장 운영 기준 반영
   - 모델 승격 절차(실험 -> 운영)를 tasks/operations에 반영한다.
   - Open WebUI 모델 접근 권한 분리 기준을 반영한다.
   - 대화 로그 보존/마스킹 정책을 반영한다.

###### Control evidence boundary
<!-- core-payload-level:4 -->

AI hardening은 일부 소스 문자열만 검사하며 GPU 여유, 사용자별 모델 권한, chat 보존·삭제, password 거부와 추론 성공을 증명하지 않는다. 모델 승격, 역할·환경별 접근 분리, 대화 masking/retention 요구는 유지한다. 소스에는 자동 chat retention과 완성된 모델 접근 분리를 입증할 설정이 부족하다. @buenhyden의 별도 통제·구현 변경과 검증 전에는 준수를 주장하지 않는다. 근거를 채우려고 비공개 대화를 로그에 남기지 않는다. Crawl4AI 격리는(ComfyUI는 퇴역했다) 각 Runbook의 통제를 따른다.

##### Expected Results

###### Common Checks
<!-- core-payload-level:4 -->

- `bash scripts/hardening/check-all-hardening.sh 08-ai`
- `HYHOME_COMPOSE_PROFILES="core ai" bash scripts/validation/validate-docker-compose.sh`
- `bash scripts/validation/check-template-security-baseline.sh`
- `python3 scripts/validation/check-document-links.py --mode traceability`

#### Troubleshooting

##### Symptoms

- Open WebUI LAB에 gateway route를 다시 붙이거나 Ollama에서 proxy auth를 누락하는 실수
- Ollama 상한 없이 고동시성 부하를 허용해 GPU OOM을 유발하는 실수
- Open WebUI LAB을 stateless 템플릿으로 운용해 상태 드리프트를 유발하는 실수
- exporter health 계약 없이 모니터링 신뢰도를 낮추는 실수

###### Runbook Handoff
<!-- core-payload-level:4 -->

반복 실행 절차, 장애 대응, rollback 또는 escalation 기준은 [recovery runbook](../../03.runbooks/09.ai-and-search/0058-ai-optimization-hardening.md)을 따른다.

- [Recovery runbook](../../03.runbooks/09.ai-and-search/0058-ai-optimization-hardening.md)

##### Next Action

증상이 계속되면 [recovery runbook](../../03.runbooks/09.ai-and-search/0058-ai-optimization-hardening.md)의 장애 대응, rollback, escalation 기준을 따른다. 소스에 없는 chat retention과 모델 접근 분리는 `@buenhyden`의 별도 통제·구현 변경과 검증이 필요하다.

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
