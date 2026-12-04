---
title: "Ollama Usage Guide"
version: "4.2.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-04"
layer: "operations"
artifact_id: "GDE-0056"
parent_ids:
- "POL-0056"
implementation_services:
  infra/08-ai/ollama/docker-compose.yml:
  - ollama-exporter
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# Ollama Usage Guide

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

서버 B Ollama 모델 운용, API/exporter 점검, 소비자(Open Notebook 등) 연동 준비를 맡는 AI Engineer, 개발자, 운영자, agent 튜닝 담당자.

##### Outcome

이 문서는 `hy-home.docker` AI 계층의 추론 엔진인 서버 B(192.168.0.22)의 Ollama 사용 방법을 설명한다. 엔진은 서버 B의 native 설치(ADR-0064)이며 HOME에는 `infra/08-ai/ollama/docker-compose.yml`의 `ollama-exporter`만 남는다. exporter는 `ai`, `ai-llm` 또는 `ollama` profile을 선택할 때 기동된다. 모델 라이프사이클, GPU 적재 확인, 소비자 연동, exporter 관측 흐름은 서버 A에서 서버 B API를 호출하는 방식으로 수행한다.

**대상**

- AI Engineer
- Developer
- Operator
- Agent-tuner

**목적**

- 서버 B Ollama 모델 운용 절차를 표준화한다.
- API/CLI/관측(Exporter, Gatus) 경로를 일관된 방식으로 점검한다.
- 소비자 연동 전에 필요한 추론 계층 준비 상태를 확보한다.

###### Boundaries
<!-- core-payload-level:4 -->

- Declared parent: [Ollama Operations Policy](../../02.policies/09.ai-and-search/0056-ollama.md) (`POL-0056`)
- Governing authority: [Ollama Operations Policy](../../02.policies/09.ai-and-search/0056-ollama.md)
- Subject peers: [Policy](../../02.policies/09.ai-and-search/0056-ollama.md) (`POL-0056`), [Runbook](../../03.runbooks/09.ai-and-search/0056-ollama.md) (`RUN-0056`)

- [Ollama Compose](../../../../infra/08-ai/ollama/docker-compose.yml)(`ollama-exporter`만 선언)
- [Ollama server configuration](https://docs.ollama.com/faq#how-do-i-configure-ollama-server): `OLLAMA_HOST`로 listener 주소와 포트를 함께 지정한다.
- [Ollama release notes](https://github.com/ollama/ollama/releases), [tev1 model page](https://ollama.com/library/tev1)
- 서버 B 배치는 [Ollama 정책](../../02.policies/09.ai-and-search/0056-ollama.md)이 소유한다. HOME에는 fallback engine이 없다.

#### Prerequisites

##### Environment

이 가이드가 전제하는 환경과 개념은 아래와 같다.

###### 사전 조건
<!-- core-payload-level:4 -->

- 서버 B(Windows, RTX 4060 8 GB)에서 Ollama(현재 0.40.19 <!-- runtime-version-exception: advisory — 서버 B 설치 버전의 기록이며 이 저장소가 pin하지 않는다 -->)가 `0.0.0.0:11434`로 listen하고, 방화벽 규칙 `Ollama from server A`가 192.168.0.13·`192.168.0.14`만 허용해야 한다.
- 서버 B 설정(owner 적용): `OLLAMA_NO_CLOUD=1`, `OLLAMA_MAX_LOADED_MODELS=2`, `OLLAMA_NUM_PARALLEL=2`, `OLLAMA_CONTEXT_LENGTH=32768`, `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0`.
- 기본 endpoint:
  - 서버 A와 HOME 소비자: `http://192.168.0.22:11434`; 서버 B의 프로그램: `http://127.0.0.1:11434`
  - Exporter: `OLLAMA_EXPORTER_PORT`는 연결한 Compose와 공개 `.env.example`이 소유한다. `obs_net`의 내부 지표 listener이며 모델 추론을 중계하지 않는다.
- exporter를 쓰려면 root `docker-compose.yml`이 include하는 `infra/08-ai/ollama/docker-compose.yml`에서 `ai`, `ai-llm` 또는 `ollama` profile을 선택한다.

##### Authority

모델 변경(`ollama pull` 등)은 서버 B에서 owner가 Ollama Operations Policy의 승인된 rehearsal 뒤에만 실행한다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 소비자(Open Notebook, n8n 등)가 `http://192.168.0.22:11434`를 가리키는지 확인 | 소비자 설정이 서버 B endpoint다 | `RUN-0056`으로 넘긴다 |
| 2 | 소비자 화면이나 API에서 모델 목록이 정상 조회되는지 확인 | 모델 목록이 정상 조회된다 | 서버 B API(`/api/tags`)를 먼저 확인하고 `RUN-0056`으로 넘긴다 |
| 3 | 모델이 보이지 않으면 서버 B의 Ollama 상태와 방화벽을 먼저 확인 | `/api/version` 응답 | `RUN-0056`으로 넘긴다 |

###### Actions
<!-- core-payload-level:4 -->

정상 사용과 확인 절차는 아래 항목을 따른다.

###### 사용 절차
<!-- core-payload-level:4 -->

사용 절차는 아래 항목을 따른다.

###### Service & GPU Health Check
<!-- core-payload-level:5 -->

```bash
B=http://192.168.0.22:11434
curl -fsS $B/api/version
# 적재 모델과 GPU 적재: size_vram이 size와 같으면 GPU에 다 실린 것이다
curl -fsS $B/api/ps
```

###### Model Lifecycle (CLI)
<!-- core-payload-level:5 -->

```bash
# 서버 A에서 모델 목록과 digest 확인
curl -fsS $B/api/tags | python3 -c 'import json,sys; [print(m["name"], m["digest"][:12]) for m in json.load(sys.stdin)["models"]]'
# 모델 받기와 삭제는 서버 B에서 owner가 수행한다
#   ollama pull <name>
```

모델 변경(`ollama pull` 등)은 [Ollama Operations Policy](../../02.policies/09.ai-and-search/0056-ollama.md)가 요구하는 승인 없이 실행하지 않는다. 절차는 [Ollama runbook](../../03.runbooks/09.ai-and-search/0056-ollama.md)을 따른다.

###### Inference API Check
<!-- core-payload-level:5 -->

```bash
curl -fsS $B/api/chat -d '{"model":"gemma4:e2b","stream":false,"messages":[{"role":"user","content":"Reply with one word: ok"}],"options":{"num_predict":8}}'
curl -fsS $B/api/embed -d '{"model":"embeddinggemma-2:740m-q8_0","input":"probe"}' | head -c 80
```

###### Decision API Smoke
<!-- core-payload-level:5 -->

[Ollama release notes](https://github.com/ollama/ollama/releases)의 `/v1/systemone`은 선택 또는 점수형 결정을 지원한다. 아래 요청은 실제 업무 데이터 없이 [tev1:0.8b-q8_0](https://ollama.com/library/tev1)를 확인하며, `keep_alive: 0`으로 요청 뒤 모델을 내린다.

```bash
curl --fail-with-body --max-time 120 $B/v1/systemone \
  -H 'Content-Type: application/json' \
  -d '{"model":"tev1:0.8b-q8_0","state":"Our checkout returns HTTP 500 errors.","questions":{"label":{"type":"choice","instructions":"Classify this ticket.","criteria":{"bug":"Software errors","billing":"Payments and refunds"}}},"keep_alive":0}'
```

선택값은 `criteria` 안에 있어야 하고, 확률은 유한한 `0`~`1` 값이며 합계가 약 `1`인지 확인한다. `confidence`와 선택 확률은 모델 판단값이지 정확도나 보정된 신뢰도가 아니다.

[tev1:0.8b-q8_0](https://ollama.com/library/tev1)이 없으면 승인된 rehearsal에서만 서버 B에서 `ollama pull tev1:0.8b-q8_0`로 가져온 뒤 위 요청을 실행한다.

###### Consumer Integration Check
<!-- core-payload-level:5 -->

1. 소비자(Open Notebook은 `OLLAMA_API_BASE`, n8n은 저장된 Ollama Credential의 Base URL)가 `http://192.168.0.22:11434`를 가리키는지 확인.
2. 소비자 화면이나 API에서 모델 목록이 정상 조회되는지 확인.
3. 모델 미노출 시 서버 B API와 방화벽을 먼저 확인.

Open WebUI는 2026-11-10부터 독립 LAB이며 HOME network에 합류하지 않는다. LAB의 승인된 endpoint
(`LAB_OPEN_WEBUI_OLLAMA_BASE_URL`)는 이제 서버 B다([GDE-0057](../15.labs/0057-open-webui.md)).

서버 A의 Hermes(`lfm` alias, `bonsai-2:9b-q2_0`, `http://192.168.0.22:11434/v1`; 서버 B로 옮긴 뒤에는 같은 host의 `http://127.0.0.1:11434/v1`, SPEC-0276 TSK-0036)와 OpenClaw(`models.providers.ollama`, `api: ollama`, contextWindow 32768)는 서버 B를 직접 부른다. 서버 B의 OpenClaw와 blog-data는 `http://127.0.0.1:11434`를 Basic 인증 없이 부른다. Traefik 경로(`ollama.${DEFAULT_URL}`)는 없다.

###### Exporter Observability Check
<!-- core-payload-level:5 -->

```bash
# exporter는 obs_net에서만 지표를 제공하며 host에 게시하지 않는다.
docker compose exec ollama-exporter sh -lc 'wget -q -O- "http://localhost:${OLLAMA_EXPORTER_PORT:-8000}/metrics"'
```

- 주요 관측 대상: 모델 로드 수, 메모리 사용량, scrape 상태. Prometheus job `ollama-exporter`, Grafana 대시보드 Applications/ollama, Gatus `Ollama (server B)`(`/api/version`)가 같은 대상을 본다.

###### Source-backed operating contract
<!-- core-payload-level:4 -->

- **목적·분류**: 엔진은 서버 B의 native Ollama이고, `ollama-exporter`는 소유자가 확인한 HOME metric 서비스다.
- **profile·구현 소유권**: `ai`/`ai-llm`/`ollama` profile은 `ollama-exporter`만 선택한다. [Compose](../../../../infra/08-ai/ollama/docker-compose.yml)가 exporter 구현을 소유하고 서버 B 설치는 Ollama 정책과 RUN-0056이 기록한다.
- **흐름·의존성**: HOME client는 LAN으로 서버 B를 호출하고 exporter는 Prometheus에 제공할 metric을 위해 서버 B API를 읽는다. 서버 B가 내려가면 모든 소비자가 실패한다.
- **상태·환경 설정**: 모델 manifest/blob은 서버 B에만 있고 HOME restic은 백업하지 않는다. model 이름, source, digest, license와 호환성 evidence를 보존한다. 설정 변수는 secret이 아니다.
- **자원·보안**: Ollama에는 인증이 없으며 방화벽 규칙이 유일한 경계다. 허용 주소는 서버 A의 192.168.0.13·`192.168.0.14`뿐이다. 서버 A와 서버 B 사이 LAN 트래픽은 암호화되지 않는다. 검토하지 않은 model/tool content를 실행하지 않는다.
- **정상 사용·수명 주기**: 서버 A에서 `/api/tags`와 대표 inference를 검증하고 exporter 신호를 관찰한다. 갱신이나 model migration 전에 digest와 출처를 기록하고, 변경 뒤 inference와 소비자 연동을 다시 확인한다.
- **공식 문서·license**: 공식 [Ollama 저장소](https://github.com/ollama/ollama)와 release note를 따른다. Ollama에는 MIT license가 적용된다. 각 model의 별도 조건도 기록하고 검토해야 한다.

###### Load, queue and GPU memory
<!-- core-payload-level:4 -->

서버 B의 RTX 4060은 VRAM 8 GB다. `OLLAMA_MAX_LOADED_MODELS=2`는 chat과 embedding 모델을 함께 싣고, `OLLAMA_NUM_PARALLEL=2`와 `OLLAMA_CONTEXT_LENGTH=32768`, `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0`이 32k context의 KV cache를 줄인다. 2026-11-29 측정에서 `bonsai-2:9b-q2_0`은 32k context로 3.15 GiB를 모두 GPU에 실었다. 기본 context는 4,096 token이라 긴 prompt는 이 설정 없이는 거부된다. 요청마다 `num_ctx`를 보내는 client(OpenClaw `ollama` adapter)는 자기 값을 쓴다. `OLLAMA_NO_CLOUD=1`은 ollama.com cloud 모델과 sign-in을 꺼서 prompt가 서버 B 밖으로 나가지 않게 한다.

적재 상태는 `/api/ps`의 `size_vram`(GPU에 실린 byte)과 `size`(전체)를 비교한다. 같으면 모두 GPU에 있고 작으면 일부가 CPU에서 돈다. 서비스 모델은 `embeddinggemma-2:740m-q8_0`(embedding, 768차원), `gemma4:e2b`(chat), `tev1:0.8b-q8_0`(`/v1/systemone`), `bonsai-2:9b-q2_0`(Hermes `lfm` alias)이다. `lfm2.5:8b`, `d1:3b`, `tev1:0.8b`, `minicpm-v4.6:1b`는 서비스에서 빠졌다. 서버 B에는 서비스 밖 추가 모델 `gemma4:e4b`, `mimo-v2.6:9b`, `tev1:4b-q4_K_M`, `huihui_ai/qwen3.5-abliterated:4B-q4_K`도 있다(목록과 크기는 RUN-0056 3단계). 6 GiB대인 `gemma4:e4b`, `mimo-v2.6:9b`는 embedding과 함께 실으면 GPU에 다 들어가지 않을 수 있으니 `/api/ps`로 확인한다.

모델 blob은 서버 B에만 있고 HOME에서 백업하지 않는다. 잃어버린 뒤에는 서버 B에서 모델을 이름으로 다시 받고 digest를 비교한다. embedding digest `f4981a15b998`은 HOME이 쓰던 것과 같아 Qdrant에 저장된 vector가 유효하다.

###### Exceptions
<!-- core-payload-level:4 -->

예외와 제한 사항은 아래 항목에 정리한다.

###### Model and exporter capacity boundary
<!-- core-payload-level:4 -->

`ollama-exporter`는 `ai`/`ai-llm`/`ollama`가 선택하는 HOME 서비스다. 모델·추론은 서버 B의 Ollama가 소유하고 병렬·loaded-model 설정은 context 크기와 8 GB 공유 GPU 메모리와 함께 평가한다. 한도는 실측 여유가 아니며 과부하 요청은 실패할 수 있다. Exporter는 서버 B API에서 모델 목록·실행 모델·VRAM metric을 읽어 제공한다. Model volume, Docker Secret, 사용자 route나 독립 복구 상태는 없고 추론 proxy 또는 token throughput 증거도 아니다. Upgrade에는 metric 호환성과 제한된 추론 검증이 필요하다. 모델 삭제·download·driver 변경은 서버 B에서 owner가 수행한다.

##### Expected Results

- 서버 B API는 방화벽이 허용한 서버 A(192.168.0.13, 192.168.0.14)에서만 접근하고, 서버 B의 프로그램은 `127.0.0.1`을 쓴다. 인증은 없으며 방화벽이 경계다.

- `bash scripts/hardening/check-all-hardening.sh 08-ai`
- `HYHOME_COMPOSE_PROFILES="core ai" bash scripts/validation/validate-docker-compose.sh`
- 서버 A에서 `curl -fsS http://192.168.0.22:11434/api/tags`

#### Troubleshooting

##### Symptoms

- **GPU 미적재**: `/api/ps`의 `size_vram`이 `size`보다 작아 CPU 추론으로 강등됨.
- **VRAM 부족**: 대형 모델 동시 로드 시 응답 실패/지연.
- **모델 태그 불일치**: 소비자 설정 모델명과 서버 B 실제 태그 불일치.
- **무응답**: 서버 B 트레이 앱 미실행, 환경 변수, 방화벽 규칙 점검. 서버 B가 `192.168.0.22`로 자기 자신을 부르면 방화벽에 막힌다.
- **Exporter 미수집**: host-published 포트로 오해해 localhost에서 직접 조회하는 경우. exporter는 `obs_net` 내부 scrape 경로를 기준으로 확인한다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

반복 실행 절차, 장애 대응, rollback 또는 escalation 기준은 [recovery runbook](../../03.runbooks/09.ai-and-search/0056-ollama.md)을 따른다.

- [Operations index](../../README.md)
- [Operations policy](../../02.policies/09.ai-and-search/0056-ollama.md)
- [Recovery runbook](../../03.runbooks/09.ai-and-search/0056-ollama.md)

##### Next Action

증상이 계속되거나 점검 결과가 기대와 다르면 [RUN-0056](../../03.runbooks/09.ai-and-search/0056-ollama.md)의 진단, 재시작, rollback, escalation 기준을 따른다. GPU 유지보수는 [RUN-0055](../../03.runbooks/09.ai-and-search/0055-gpu-recovery.md)가 맡는다.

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
