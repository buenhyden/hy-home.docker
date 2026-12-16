---
title: "Ollama Inference Engine"
version: "3.0.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-02"
created: "2025-11-12"
---

# Ollama Inference Engine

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

#### Service

##### Purpose

이 경로는 서버 B(192.168.0.22)의 native Ollama(PROD-ADR-0023)를 HOME에서 관측하는 `ollama-exporter` 하나만 담당한다. Ollama engine·모델·GPU는 서버 B에 있으며 이 경로에 없다. 서버 B가 내려가면 모든 소비자가 실패하고 HOME에는 fallback engine이 없다.

###### Audience
<!-- core-payload-level:4 -->

이 README의 주요 독자:

- **AI Engineers**: 모델 지표 확인
- **DevOps Engineers**: exporter 운영과 관측 연동

###### In Scope
<!-- core-payload-level:4 -->

- `docker-compose.yml`: `ollama-exporter` 컨테이너 선언(obs_net, 서버 B API 읽기)
- Prometheus job `ollama-exporter`, Grafana 대시보드 Applications/ollama, Gatus `Ollama (server B)`가 보는 대상

###### Out of Scope
<!-- core-payload-level:4 -->

- Ollama engine, 모델, GPU 설정(서버 B, [AI·검색 runbook 목록](../../../docs/05.operations/03.runbooks/09.ai-and-search/README.md)과 [AI·검색 가이드 목록](../../../docs/05.operations/01.guides/09.ai-and-search/README.md)의 Ollama 문서)
- LLM 애플리케이션 로직 (Open WebUI 등 상위 서비스)
- 모델 학습 및 미세 조정 (Fine-tuning)
- 벡터 데이터베이스 구성 (`04-data` 계층 담당)

###### Structure
<!-- core-payload-level:4 -->

```text
ollama/
├── docker-compose.yml  # ollama-exporter 컨테이너 설정
└── README.md           # 이 파일 (인프라 진입점)
```

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| exporter 지표 `${OLLAMA_EXPORTER_PORT:-8000}` (`obs_net`) | `ollama-exporter` | Prometheus job `ollama-exporter`, Grafana 대시보드 Applications/ollama | 서버 B `http://192.168.0.22:11434`를 읽어 지표를 노출한다. | Compose 헬스체크가 선언되어 있다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

`ollama-exporter`는 `obs_net`에서 `${OLLAMA_EXPORTER_PORT:-8000}`으로 지표를 노출하고 환경 변수 `OLLAMA_HOST=192.168.0.22:11434`로 서버 B를 읽습니다. 설정 변수는 아래와 같습니다.

###### Environment Variables
<!-- core-payload-level:4 -->

| Variable | Required | Default | Description |
| :--- | :---: | :--- | :--- |
| `OLLAMA_EXPORTER_PORT` | No | `.env.example`에서 8000 | exporter 지표 수집 포트; 설정하지 않으면 compose의 기본값은 `8000`입니다 |

###### Security Boundary
<!-- core-payload-level:4 -->

exporter는 호스트로 포트를 게시하지 않고 `obs_net`에서만 접근됩니다. Docker Secret은 선언되지 않습니다. 서버 B의 Ollama API는 Windows 방화벽 규칙이 서버 A 두 주소만 허용하며 인증이 없습니다.

#### Usage

##### Prerequisites

서버 B에서 Ollama가 `0.0.0.0:11434`로 응답해야 하고 서버 A에서 `http://192.168.0.22:11434`에 닿아야 합니다. 서버 B 설정은 RUN-0056이 소유합니다.

##### Selected Start

1. 상위 사용 가이드인 Ollama usage guide (`docs/05.operations/01.guides/09.ai-and-search/0056-ollama.md`)를 먼저 읽는다.
2. 모델 거버넌스는 Ollama operations policy (`docs/05.operations/02.policies/09.ai-and-search/0056-ollama.md`)를 따른다.
3. 서버 B 장애는 Ollama runbook (`docs/05.operations/03.runbooks/09.ai-and-search/0056-ollama.md`)에 따라 복구한다.
4. exporter 시작: `docker compose --profile ollama up -d ollama-exporter`

#### Checks

##### Readiness

- Ollama에 영향을 주는 README나 Compose 참조 변경 후에는 `bash scripts/hardening/check-all-hardening.sh 08-ai`를 실행합니다.
- 현재 루트에서 활성화된 프로필 범위를 확인하려면 `HYHOME_COMPOSE_PROFILES="core ai" bash scripts/validation/validate-docker-compose.sh`를 실행합니다.
- 서비스 문서와 운영 링크를 동기화하려면 `python3 scripts/validation/run-ci-gate.py --profile changed`를 실행합니다.

###### Testing
<!-- core-payload-level:4 -->

```bash
# 서버 B API 확인(서버 A에서)
curl -fsS http://192.168.0.22:11434/api/version

# exporter 지표(obs_net 안에서)
docker compose exec ollama-exporter sh -lc 'wget -q -O- "http://localhost:${OLLAMA_EXPORTER_PORT:-8000}/metrics" | head'
```

런타임 고정 값은 Compose/Dockerfile 선언이 소유하며 [파생된 Compose 이미지 프로젝션](../../tech-stack.versions.json)으로 드리프트를 검증합니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- **Guide**: Ollama usage guide (`docs/05.operations/01.guides/09.ai-and-search/0056-ollama.md`)
- **Policy**: Ollama operations policy (`docs/05.operations/02.policies/09.ai-and-search/0056-ollama.md`)
- **Runbook**: Ollama recovery runbook (`docs/05.operations/03.runbooks/09.ai-and-search/0056-ollama.md`)
- [Documentation index](../../../docs/README.md)

###### Observability and Recovery
<!-- core-payload-level:4 -->

- AI compose 계약을 확인하려면 `bash scripts/hardening/check-all-hardening.sh 08-ai`로 시작합니다.
- 이 서비스 로컬 compose 파일을 독립 설정 검사로 실행하지 않습니다. 루트 네트워크 컨텍스트에 의존합니다.
- 설정이나 시크릿 참조를 변경하기 전에 컨테이너 로그와 연결된 런북을 확인합니다.
- 모델·API·GPU 오류: 서버 A에서 `curl -fsS http://192.168.0.22:11434/api/tags`와 `/api/ps`를 확인하고 서버 B 조치는 RUN-0056을 따릅니다.
- exporter 오류: `docker logs --tail=200 ollama-exporter`와 `OLLAMA_HOST` 값을 확인합니다.

###### Convergence contract
<!-- core-payload-level:4 -->

- Classification: **HOME**. Exact profiles: `ai`, `ai-llm`, `ollama`.
- Source authority: 이 패키지의 Compose와 선택된 이미지/빌드 입력. `infra/tech-stack.versions.json`은 파생 프로젝션입니다.
- Root preflight: `docker compose --profile ai config --quiet`. Root targeted start: `docker compose --profile ollama up -d ollama-exporter`.
- Stable entry point: [docs/README.md](../../../docs/README.md). Exact Stage 05 path `docs/05.operations/01.guides/09.ai-and-search/0056-ollama.md`; ID: `GDE-0056`, `POL-0056`, `RUN-0056`.
- 모델 저장소는 서버 B에만 있으며 HOME은 백업하지 않습니다. exporter는 영속 상태가 없습니다.

###### Service Readiness
<!-- core-payload-level:4 -->

| Field | Evidence |
| --- | --- |
| Purpose | `08-ai`의 Ollama exporter 서비스 leaf; 서비스: `ollama-exporter`; [root docker-compose.yml](../../../docker-compose.yml) -> `infra/08-ai/ollama/docker-compose.yml` 경로로 무조건 루트 include되며 프로필로 선택됨 |
| Config files | `docker-compose.yml` |
| Config values | env 키: `OLLAMA_HOST`(`192.168.0.22:11434`); 프로필: `ai`, `ai-llm`, `ollama` |
| Compose linkage | [root docker-compose.yml](../../../docker-compose.yml) -> `infra/08-ai/ollama/docker-compose.yml` 경로로 무조건 루트 include되며 프로필로 선택됨 |
| Networks | `obs_net` |
| Volumes | 없음(`read_only`, `tmpfs /tmp`) |
| Ports | 호스트 게시 없음; `${OLLAMA_EXPORTER_PORT:-8000}`을 `obs_net`에 노출 |
| Labels | `hy-home.tier` |
| Secret refs | 선언되지 않음 |
| Healthcheck | `ollama-exporter`에 Compose 헬스체크가 선언되어 있음 |
| Operations | Guide (`docs/05.operations/01.guides/09.ai-and-search/0056-ollama.md`), Policy (`docs/05.operations/02.policies/09.ai-and-search/0056-ollama.md`), Runbook (`docs/05.operations/03.runbooks/09.ai-and-search/0056-ollama.md`) |
| Validation | [validate-docker-compose.sh](../../../scripts/validation/validate-docker-compose.sh); [run-ci-gate.py](../../../scripts/validation/run-ci-gate.py) (`python3 scripts/validation/run-ci-gate.py --profile changed`) |
| Troubleshooting | `bash scripts/hardening/check-all-hardening.sh 08-ai`로 시작한 뒤 서비스 로그와 연결된 운영/런북 근거를 확인합니다. |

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
