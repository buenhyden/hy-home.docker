---
title: "Ollama Operations Policy"
version: "4.2.4"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: "operations"
artifact_id: "POL-0056"
parent_ids:
- "REQ-0009"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Ollama Operations Policy

## Purpose and Scope

### Objective

이 문서는 서버 B(192.168.0.22)의 native Ollama 운영 정책을 정의한다. 제한된 GPU 자원(RTX 4060 8 GB)에서 안정적으로 추론 서비스를 제공하기 위해 모델 도입 기준, 리소스 사용 한계, 장애 대응 기준을 규정한다.

#### Authority

- Declared parent: [Ollama Usage Guide](../../01.guides/09.ai-and-search/0056-ollama.md)

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.

### Applies To

Ollama 추론 엔진 운영 전반:

- 모델 도입/승격/퇴출 기준
- GPU/VRAM 자원 통제
- 추론 계층 변경 승인 및 검증

- **Systems**: 서버 B의 Ollama, HOME의 `ollama-exporter`와 Gatus `Ollama (server B)` 점검. HOME에는 Ollama engine이 없다. Open WebUI LAB은 승인된 endpoint(서버 B)로만 접근한다.
- **Environments**: 로컬·개발·홈랩과 운영 환경에 준하는 rehearsal

## Rules

### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0056-R1 | 항상 | 필수: 서버 B의 11434 접근은 방화벽 규칙(`Ollama from server A`)이 서버 A의 192.168.0.13·`192.168.0.14`만 허용하도록 한다 | 수동 | none |
| POL-0056-R2 | HOME·서버 A 소비자 | 필수: 소비자는 `http://192.168.0.22:11434`를 쓰고 서버 B의 프로그램은 `http://127.0.0.1:11434`를 쓴다 | none | none |
| POL-0056-R3 | 다른 기기 소비자 | 필수: 다른 기기가 필요하면 방화벽 `-RemoteAddress`에 주소를 더하는 승인을 받는다 | none | none |
| POL-0056-R4 | 모델 변경 전 | 필수: 승인된 local/dev rehearsal에서 성능 및 안정성 검증을 수행한다 | 수동 | none |
| POL-0056-R5 | 운영 모델 | 필수: 검증된 태그/소스만 사용한다 | 수동 | none |
| POL-0056-R6 | 항상 | 필수: VRAM/메모리 사용량을 exporter 및 대시보드로 상시 관측한다 | 운영 중 VRAM 과점유/응답 지연/모델 로드 실패율 모니터링 | none |
| POL-0056-R7 | `ai` profile로 AI 서비스 기동 | 필수: runtime 승인 후 `ollama-exporter`를 기동한다 | 수동 | none |
| POL-0056-R8 | 항상 | 허용: 승인된 경량/양자화 모델 배포 | 수동 | none |
| POL-0056-R9 | 항상 | 허용: `keep_alive` 정책 기반 모델 언로드 최적화 | none | none |
| POL-0056-R10 | 항상 | 금지: 방화벽 허용 주소 밖(서버 A 두 주소 외)에 Ollama API를 열거나 Ollama에 인증 대신 다른 개방 규칙(예: Any 허용)을 두는 구성 | none | none |
| POL-0056-R11 | 항상 | 금지: 승인 없는 대형 모델 상시 로드 | 수동 | none |
| POL-0056-R12 | 항상 | 금지: 출처 불명/무검증 모델 운영 반영 | 수동 | none |
| POL-0056-R13 | 운영 시간대 | 금지: 무단 리소스 상향 | 수동 | none |
| POL-0056-R14 | 항상 | 필수: HOME에는 `ollama-exporter`와 Gatus 점검만 두고 Ollama engine·route·Basic 계정·GPU 예약을 두지 않는다 | none | none |
| POL-0056-R15 | 모델 추가·교체 | 필수: source/digest/model-card·license, 자원 적합성과 대표 품질·안전 근거를 갖춘다 | 수동 | none |
| POL-0056-R16 | blob 재구축 가능 여부 | 필수: 정확한 artifact를 재현할 수 있을 때만 blob을 재구축 가능 자산으로 보고 그렇지 않으면 서버 B 모델 저장소를 보존한다. HOME은 모델을 백업하지 않는다 | none | none |
| POL-0056-R17 | Upgrade 전 | 필수: Ollama 버전, 모델 digest와 GPU/driver 호환성을 기록하고 복구 가능한 모델 집합을 보존한다. embedding 모델 digest가 바뀌면 blog-data에 미리 알리고 재색인 계획을 갖춘다 | none | none |
| POL-0056-R18 | Upgrade 수용 | 필수: API/exporter/대표 추론/소비자 연동을 검증한 뒤 수용한다 | none | none |
| POL-0056-R19 | 항상 | 금지: 한도·예약을 여유 증거로 해석 | none | none |
| POL-0056-R20 | 동시성 확대 | 필수: 공유 GPU에서 CPU/RAM/VRAM·latency·실패를 측정한 근거를 갖춘다 | none | none |
| POL-0056-R21 | 제거 시 | 필수: 모델 보존 결정, 출처 export, client 중지와 서버 B 모델 삭제 승인을 갖춘다 | 수동 | none |
| POL-0056-R22 | 항상 | 필수: 병렬·loaded-model·queue 설정을 context 크기와 공유 GPU 메모리와 함께 평가한다 | none | none |
| POL-0056-R23 | 모델 삭제·download·driver 변경 | 필수: 기존 승인·출처 및 GPU 복구 경계를 따른다 | 수동 | none |
| POL-0056-R24 | 다른 host의 프로그램 접근 | 필수: 서버 A 프로그램은 방화벽이 허용한 주소에서 서버 B로 직접 호출하고, 서버 B의 프로그램은 `127.0.0.1`을 쓴다. Ollama에는 인증이 없어 방화벽이 유일한 경계이며 Traefik 경로·Basic 계정은 없다 | 수동 | none |
| POL-0056-R25 | 서버 B 장애 | 필수: HOME에는 fallback 추론 engine이 없으므로 서버 B를 복구한다. HOME에 `ollama`·`comfyui` 서비스나 route를 다시 만들지 않고, Ollama 경유 cloud 경로나 직접 cloud 경로를 fallback으로 쓰지 않는다(각각 별도 변경과 egress 승인이 필요하다) | none | none |
| POL-0056-R26 | 모델 상태 판단 | 필수: 소비자 설정·문서의 모델 선언을 다운로드·적재·동작의 증거로 보지 않는다. 존재(`/api/tags`), GPU 적재(`/api/ps`), 동작(`/api/chat`·`/api/embed`)을 각각 관측해 기록한다 | none | none |
| POL-0056-R27 | 소비자 구분 | 필수: 이 정책의 소비자는 Ollama API를 직접 호출하는 제품·프로그램(`n8n-worker`, docs retrieval eval, Open Notebook LAB, 서버 A·B의 host 프로그램)이다. agent의 구독 기반 native 모델 위임은 Ollama 소비자가 아니며 이 endpoint의 대체나 fallback으로 다루지 않는다 | 수동 | none |
| POL-0056-R28 | Open WebUI | 필수: Open WebUI는 HOME network 밖의 독립 LAB이며 `VECTOR_DB`를 설정하지 않은 자체 local store를 쓴다. HOME 주 UI나 Qdrant 기본 통합으로 취급하지 않고, Qdrant 사용은 명시적으로 설정한 소비자별 계약으로만 판단한다 | none | none |

- **Required**:
  - 서버 B의 API는 방화벽이 서버 A 두 주소만 허용한다. 소비자는 서버 B 주소를, 서버 B의 프로그램은 `127.0.0.1`을 쓴다.
  - 모델 변경 전 승인된 local/dev rehearsal에서 성능 및 안정성 검증을 수행해야 한다.
  - 운영 모델은 검증된 태그/소스만 사용해야 한다.
  - VRAM/메모리 사용량을 exporter 및 대시보드로 상시 관측해야 한다.
  - `ai` profile 선택으로 `ollama-exporter`를 기동하는 것은 runtime 승인 후 수행해야 한다.
- **Allowed**:
  - 승인된 경량/양자화 모델 배포.
  - `keep_alive` 정책 기반 모델 언로드 최적화.
- **Disallowed**:
  - 방화벽 허용 주소 밖에 Ollama API를 여는 구성.
  - 승인 없는 대형 모델 상시 로드.
  - 출처 불명/무검증 모델 운영 반영.
  - 운영 시간대 무단 리소스 상향.

#### 추론 engine을 Ollama로 둔 이유

local 자원 사용, data privacy와 RAG 확장성을 가장 중요하게 보았고, 상용 cloud API는
비용과 보안 때문에 제외했다. 소유자 `@buenhyden`이 2026-03-26부터 적용한 결정이다.
실행 위치는 이 정책의 규칙이 정한다.

| 선택 | 결과 | 이유 |
| --- | --- | --- |
| Ollama | 채택 | 모델 배포가 쉽고 GPU 가속과 OpenAI 호환 API를 지원하며 API token 비용이 없다. 대신 GPU driver에 의존하고, local 모델은 상용 모델보다 성능과 context 길이에 한계가 있다 |
| vLLM | 거절 | 처리량은 뛰어나지만 구성이 복잡하고 VRAM을 계속 많이 쓰며 모델 관리가 Ollama보다 번거롭다 |
| LocalAI | 거절 | 지원 모델 종류는 넓지만 성능 최적화가 Ollama보다 약하고 배포 구성이 상대적으로 무겁다 |
| 상용 cloud API | 거절 | 비용과 data 유출 우려가 있다 |

다시 볼 때: 처리량 요구를 Ollama로 감당할 수 없거나 cloud 모델 경로를 승인하려 할 때.

#### Ollama를 서버 B에 둔 이유

서버 A의 GTX 1060(6 GB, compute 6.1)은 CUDA 12 경로에 library 고정과 warm-up entrypoint가 필요했고
8B 모델을 올리면 여유가 거의 없었다. 서버 B의 RTX 4060(8 GB)은 이미 Ollama를 돌리고 있었고, 가장
무거운 호출자 두 개(OpenClaw, blog-data)가 있어 서버 A의 Basic 인증 route와 loopback proxy를 거치고
있었다. 서버 A의 다른 GPU 사용자였던 ComfyUI는 더 쓰지 않았다. LAN에 GPU 추론 engine 하나를 두고,
HOME 서비스는 endpoint만 바꾸며, Qdrant에 저장한 embedding을 유지하는 것이 조건이었다. 소유자
`@buenhyden`이 2026-11-28에 승인했고 2026-11-29부터 적용한다.

| 선택 | 결과 | 이유 |
| --- | --- | --- |
| 서버 B native Ollama, `0.0.0.0:11434`에서 듣고 방화벽이 서버 A만 허용 | 채택 | 더 강한 GPU의 engine 하나를 쓰고 서버 B의 호출은 local이며 HOME은 endpoint만 바꾼다 |
| 서버 A에 Ollama 유지 | 거절 | GTX 1060이 모델을 제한하고 서버 B 호출자는 Basic route와 loopback proxy를 계속 거친다 |
| 서버 B에 Basic 인증 proxy를 두기 | 거절(당시 기준) | 모든 HOME client에 credential과 header 지원이 필요하고 Windows에서 proxy를 운영해야 한다. 이 LAN에서는 방화벽 제한으로 충분하다고 보았다 |

받아들인 비용은 다음과 같다. Ollama에는 인증이 없어 방화벽 규칙이 유일한 접근 통제이고 LAN
구간은 암호화되지 않는다. HOME은 Ollama runtime, 버전, 모델 저장소를 더는 관리하지 않는다. 서버
B가 멈추면 모든 모델 호출자가 멈춘다(`POL-0056-R25`).

다시 볼 때: 서버 A 두 주소 밖의 호출자가 늘거나 LAN 구간의 인증·암호화가 필요해질 때.

#### Lifecycle and data controls

- HOME에는 exporter와 Gatus 점검만 둔다. 모델 추가·교체에는 source/digest/model-card·license, 자원 적합성과 대표 품질·안전 근거가 필요하다.
- 정확한 artifact를 재현할 수 있을 때만 blob을 재구축 가능 자산으로 본다. 그렇지 않으면 서버 B 모델 저장소를 보존한다. Prompt·생성 결과는 사용하는 애플리케이션이 소유한다.
- Upgrade 전에 Ollama 버전, 모델 digest와 GPU/driver 호환성을 기록하고 복구 가능한 모델 집합을 보존한다. embedding 모델 digest 변경은 blog-data에 미리 알리고 재색인 계획을 갖춘다. API/exporter/대표 추론/소비자 연동을 검증한 뒤 수용한다.
- 한도·예약은 여유 증거가 아니다. 동시성 확대에는 공유 GPU에서 CPU/RAM/VRAM·latency·실패를 측정한 근거가 필요하다.
- 제거에는 모델 보존 결정, 출처 export, client 중지와 서버 B 모델 삭제 승인이 필요하다.

#### Model and exporter capacity boundary

용량과 exporter 경계의 설명은 [가이드](../../01.guides/09.ai-and-search/0056-ollama.md#model-and-exporter-capacity-boundary)가 소유한다. 이 정책은 병렬·loaded-model·queue 설정을 context 크기와 공유 GPU 메모리와 함께 평가하고, 한도를 실측 여유로 해석하지 않을 것을 요구한다. 모델 삭제·download·driver 변경은 서버 B에서 owner가 기존 승인·출처 경계에 따라 수행한다.

### Exceptions

- 장애 복구 목적의 단기 예외(예: 임시 모델 fallback)는 온콜 승인 하에 허용.
- 예외 종료 후 기본 정책으로 즉시 복귀하고 기록을 남겨야 한다.

#### Approval and Review

- **Quarterly**: 모델 포트폴리오/자원 정책 검토
- **Per Model Change**: 모델 도입/교체 건별 검토

예외·통제 변경에는 기존 범위별 승인 기록이 필요하며 문서 수정은 승인 근거가 아니다.

## Enforcement

### Mechanisms

- 배포 전:
  - `bash scripts/hardening/check-all-hardening.sh 08-ai`
  - `tests/validation/test_compose_baseline_gates.py::OllamaPortContractTests::test_ollama_runs_on_server_b_and_home_keeps_only_its_exporter`와 `tests/validation/test_p02_service_contracts.py::SsoOnlyIngressContractTests::test_comfyui_is_retired_from_home`: HOME Compose에 `ollama` 또는 `comfyui` service나 route가 남으면 실패
  - `HYHOME_COMPOSE_PROFILES="core ai" bash scripts/validation/validate-docker-compose.sh`
  - 서버 A에서 `/api/tags` 응답 정상, `/api/ps`의 `size_vram`이 `size`와 같음
  - 대상 모델 추론 smoke test 성공
- 운영 중:
  - Gatus `Ollama (server B)`, exporter 지표, VRAM 과점유, 응답 지연, 모델 로드 실패율 모니터링
- 증적:
  - 배포 로그, 모델 태그 기록, hardening/compose 검증 결과, 롤백 결과

통제 실패나 복구 증거 누락은 수용을 중단하고 정제된 증거로 에스컬레이션한다.

### Limits

이 정책은 배포 전 검사 명령을 명시하지만 어느 규칙을 검증하는지 지정하지 않아 아래 항목은 기계적으로 강제되지 않는다.

- 노출과 접근(POL-0056): R1, R24는 수동 검토나 승인에 의존한다; R2-R3에는 정책이 지정한 검사가 없다.
- 모델 변경 검증(POL-0056): R4-R5은 수동 검토나 승인에 의존한다.
- 승인(POL-0056): R7은 수동 검토나 승인에 의존한다.
- 허용 사항(POL-0056): R8은 수동 검토나 승인에 의존한다; R9에는 정책이 지정한 검사가 없다.
- 금지 사항(POL-0056): R11-R13은 수동 검토나 승인에 의존한다; R10에는 정책이 지정한 검사가 없다.
- 모델 lifecycle(POL-0056): R15, R21은 수동 검토나 승인에 의존한다; R14, R16-R20에는 정책이 지정한 검사가 없다.
- 장애·모델 상태·소비자 구분(POL-0056): R27은 수동 검토나 승인에 의존한다; R25-R26, R28에는 정책이 지정한 검사가 없다.
- 용량 경계(POL-0056): R23은 수동 검토나 승인에 의존한다; R22에는 정책이 지정한 검사가 없다.
- 두 계약 테스트는 HOME Compose 렌더링에서 `ollama`·`comfyui` service와 route의 부재만 확인하며 서버 B의 방화벽, 모델, GPU 상태는 증명하지 않는다.
- 배포 전 `check-all-hardening.sh 08-ai`, `validate-docker-compose.sh`, `/api/tags`, 추론 smoke test는 Mechanisms에 나열될 뿐 규칙별로 지정되지 않는다.
- VRAM/응답 지연/모델 로드 실패율 모니터링은 운영 중 관측이며 통과 기준이 되는 검사 이름이 없다.
- 동시성 확대와 한도 적정성은 측정 근거를 요구하나 이를 검사하는 자동 점검은 지정되어 있지 않다.
- 분기·모델 변경별 검토는 정기 수동 검토이며 자동 점검이 없다.

## Ownership

### Owner

책임 소유자는 **@buenhyden**이다.

### Review Triggers

- Subject peers: [Guide](../../01.guides/09.ai-and-search/0056-ollama.md) (`GDE-0056`), [Runbook](../../03.runbooks/09.ai-and-search/0056-ollama.md) (`RUN-0056`)

- [Ollama API authentication](https://docs.ollama.com/api/authentication): local API의 무인증 동작과 cloud API 인증을 구분한다.
- [Operations index](../../README.md)
- [Usage guide](../../01.guides/09.ai-and-search/0056-ollama.md)
- [Recovery runbook](../../03.runbooks/09.ai-and-search/0056-ollama.md)
