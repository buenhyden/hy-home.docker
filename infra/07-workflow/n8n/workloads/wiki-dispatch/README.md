---
title: "LLM Wiki 작업 dispatch"
version: "1.2.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-02"
---

# LLM Wiki 작업 dispatch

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

독립 LLM Wiki(project ID `hy-home-llm-wiki`)의 원천 갱신 작업을 n8n이 일정에 따라 Wiki 작업 API에 맡기는 비활성 흐름입니다. 작업 저장소·worker·재시도 횟수는 Wiki 앱이 소유하고, n8n은 접수 요청·결과 대조·통지만 맡습니다. Airflow는 쓰지 않습니다. 같은 작업을 두 엔진이 예약하지 않도록 검사기가 Airflow DAG를 함께 확인합니다.

| 응답 | 처리 |
|---|---|
| 202·201·200에 `job_id` | 접수로 기록합니다. 완료가 아닙니다 |
| 409에 `job_id` | 같은 멱등키의 기존 작업을 이어받습니다 |
| 412 | 원천 판본이 바뀌었으므로 다음 실행에 새 판본으로 맡깁니다 |
| 429·503 | `Retry-After`를 초 단위와 HTTP 날짜 모두 해석하고 서버가 요구한 시각보다 앞당기지 않습니다. 흐름은 실행 안에서 기다리지 않고(실행 제한 60초) 그 시각을 송신 의도의 `next_attempt_at`에 저장한 뒤 끝납니다. 다음 실행은 그 시각 전에는 아무것도 보내지 않습니다. 헤더가 없으면 시도 횟수에 따른 backoff를 씁니다. 시도 한도(3회)를 넘으면 dead letter로 둡니다 |
| 그 밖의 4xx | 정의 오류로 보고 재시도하지 않습니다 |
| 5xx·timeout·연결 오류·응답 유실 | 결과를 모르므로 의도를 `unknown`으로 저장하고 다시 보내지 않고 멱등키로 조회합니다. 다음 실행도 먼저 조회합니다. 의도를 저장한 뒤 결과를 기록하기 전에 실행이 죽어 `sending`으로 남은 의도도 전송됐을 수 있으므로 같은 방식으로 먼저 조회합니다. Wiki API가 이 키의 작업이 없다고 답한 authoritative 404(`code: idempotency_key_not_found`와 같은 `idempotency_key`)일 때만 다음 실행에서 저장한 같은 키·본문을 다시 보냅니다. 본문 없는 404, proxy 404, 권한을 가린 404는 미접수 근거가 아닙니다 |

작업 성공은 검증된 generation이 담긴 receipt가 있어야 인정합니다. 기한을 넘긴 작업은 취소를 요청하고 dead letter로 보냅니다. 통지 실패는 작업 결과와 따로 기록합니다. 이 표는 [`dispatch_policy.py`](dispatch_policy.py)가 실행 가능한 형태로 소유하고, 흐름과 Wiki 앱이 함께 따릅니다. 공개 흐름은 재시도를 반복하지 않습니다. 결과를 모르거나 제한에 걸린 실행은 조회 후 끝나고, 다음 일정이 같은 날짜 키로 다시 맡깁니다.

###### Audience
<!-- core-payload-level:4 -->

인프라 담당자, Wiki 앱 작성자, 등록·활성화 승인자입니다.

###### Scope
<!-- core-payload-level:4 -->

정의·binding·검사만 둡니다. 실제 n8n 등록과 활성화는 Wiki 앱 endpoint와 자격(WIKI-04)이 확정된 뒤 별도 승인으로 합니다.

###### Structure
<!-- core-payload-level:4 -->

- [`binding.json`](binding.json): 엔진 역할, 작업 정의 판본, 원천, 멱등키, endpoint·secret 참조, 등록 ID와 활성 상태.
- 송신 의도 저장소: n8n Data Table `wiki_dispatch_intent`(binding의 `intent_store`). 첫 전송 전에 원 키·본문·본문 SHA-256·`scheduled_at`·`deadline_at`·시도 횟수·`next_attempt_at`·상태를 저장합니다. 저장에 실패하면 실행이 멈추고 아무것도 보내지 않습니다. 열린 의도가 있으면 다음 실행은 날짜가 바뀌어도 새 키를 만들지 않고 그 의도를 이어 갑니다. 이 표는 이 흐름만 씁니다(2026-12-02 사용자 결정, v6.5 P12-T03). 표는 등록 단계에서 활성화 전에 만듭니다.
- [`workflow.json`](workflow.json): `active:false`인 n8n 흐름. endpoint는 해석되지 않는 `wiki-api.invalid` 자리표시자입니다.
- [`dispatch_policy.py`](dispatch_policy.py): 응답별 다음 행동 표.
- [`check-wiki-dispatch.py`](../../../../../scripts/validation/check-wiki-dispatch.py): 등록 전 검사기.
- [`test_wiki_dispatch.py`](../../../../../tests/validation/test_wiki_dispatch.py): 검사기·정책 시험과 격리 import 시험.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `POST /v1/jobs` (계획) | `n8n-worker`의 이 흐름 | Wiki 작업 API | `Idempotency-Key: source-refresh:<처음 계획한 실행의 UTC 날짜>`, 본문은 작업 종류·정의 판본·키·`scheduled_at`·`deadline_at`·원천 4개입니다. 본문에는 시도 횟수를 넣지 않아 다시 보내도 같은 본문(같은 SHA-256)입니다. `Plan Operation`은 열린 의도가 있으면 그 키·시각을 그대로 쓰고, 없을 때만 새 키를 만듭니다. 자정을 넘기거나 재시작해도 같은 키·본문으로 조정합니다 | 위 응답 표를 따릅니다 |
| `GET /v1/jobs?idempotency_key=` (계획) | 이 흐름 | Wiki 작업 API | 결과를 모를 때 기존 작업을 찾습니다. 미접수 응답은 `404`와 `{"code": "idempotency_key_not_found", "idempotency_key": <같은 키>}`로 계획하며, 이 형식은 Wiki API 소유자(P05·P06)에 인계합니다 | authoritative 404일 때만 다음 실행에서 같은 키·본문으로 다시 맡깁니다 |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

공개 JSON에는 credential을 넣지 않고, 사설 import 사본에서 `wiki-dispatch-api` header 자격을 연결합니다. 실행 데이터 저장은 모두 끕니다. 검사기는 다음을 등록 전에 거부합니다.

- 바인딩한 endpoint 밖의 URL, `.invalid`가 아닌 미확정 endpoint
- 선언하지 않은 secret, 공개 JSON에 묶인 credential
- 재사용 작업 계약(`job-outbox-handoff`)과 다른 입력 schema
- 소비 계약이 허용하지 않은 원천, 본문과 binding이 다른 원천 목록
- Code·명령 실행·파일 접근 등 허용 목록 밖의 node
- `retryOnFail` 사용, 멱등키 없는 제출
- 활성 정의, 등록과 endpoint 확정 전 활성화, Airflow의 같은 작업 예약
- 의도를 저장하지 않고 제출에 닿는 경로, 저장 실패를 무시하는 저장 node, 의도 조회 없이 계획하는 trigger, 오류 출력이 없는 HTTP node, 같은 실행 안에서 조회에서 제출로 가는 경로, 시도 횟수를 담은 본문, 선언하지 않은 Data Table

###### Security Boundary
<!-- core-payload-level:4 -->

조회한 자료는 실행하지 않습니다. 흐름에는 Code node가 없으므로 task runner를 쓰지 않습니다. HTTP·IF·Set·Data Table node는 main·worker 프로세스에서 실행되며 runner 거부 시험의 대상이 아닙니다(runner 거부와 잘못된 token 시험은 별도 격리 fixture가 맡습니다). runner는 내부 `n8n_worker_runner_net`에만 연결되고, node의 환경 변수 접근·builtin·external module이 막혀 있습니다. 비밀값은 Git이나 출력에 남기지 않습니다.

#### Usage

##### Prerequisites

n8n main·worker(queue mode)와 Wiki 작업 API, `wiki-dispatch-api` 자격입니다. 정확한 이미지와 버전은 [n8n Compose](../../docker-compose.yml) 선언이 소유합니다.

##### Selected Start

endpoint가 정해지면 `binding.json`의 endpoint를 `CONFIRMED`로 바꾸고 흐름의 URL을 같은 값으로 바꾼 뒤 검사기를 실행합니다. 등록은 공식 import로 하고, 활성화 전에 같은 프로젝트에 Data Table `wiki_dispatch_intent`를 binding의 `intent_store.columns`로 만든 다음(`attempt`는 숫자, 나머지는 문자열), 등록 ID를 `deployments`에 적고 활성화합니다. 표가 없으면 첫 조회에서 실행이 멈추고 아무것도 보내지 않습니다. 되돌릴 때는 비활성화한 뒤 등록 사본을 지웁니다. 공개 JSON은 계속 원본으로 남습니다.

#### Checks

##### Readiness

```bash
python3 scripts/validation/check-wiki-dispatch.py
python3 -m unittest tests.validation.test_wiki_dispatch
HYHOME_INTEGRATION=1 python3 -m unittest tests.validation.test_wiki_dispatch.IsolatedN8nImportTests tests.validation.test_wiki_dispatch.IsolatedApiStubTests
```

검사 통과와 격리 import는 정의가 맞다는 뜻입니다. 실제 등록·실행·색인·Vault 적용·통지 성공을 뜻하지 않습니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

없음: 등록 전 정의이므로 runbook이 없습니다.

###### Observability and Recovery
<!-- core-payload-level:4 -->

등록 전에는 관측 대상이 없습니다. 잘못된 정의는 commit을 되돌려 복구합니다.

## 적용과 확인

### 적용 방법

역할 본문이 제시한 절차나 읽기 순서를 따릅니다.

### 확인 기준

이 문서가 명시한 확인 기준과 한계만 적용하며 실행·검증·수용은 서로 구분합니다.

## 관계와 출처

### 관련 문서

역할 본문은 현재 소유자와 의존 문서 참조를 유지합니다.

### 외부 근거

외부 근거와 그 한계는 역할 본문의 기술을 따르며, 인용은 권한을 부여하지 않습니다.
