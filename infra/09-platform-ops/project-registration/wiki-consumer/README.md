---
title: "LLM Wiki 소비 계약"
version: "1.7.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-04"
---

# LLM Wiki 소비 계약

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

독립 LLM Wiki가 이 워크스페이스에서 소비할 것을 한 파일에 기록하는 계약입니다.
기본 Git 원천 4개의 ref·불변 revision·권리·수집 경로, Git 수집 완전성 규칙, 공유 자원과
접근 범위, 소비자(Hermes·OpenClaw, 둘 다 서버 B; Hermes는 퇴역한 Spec Task에서 이전), 원본·파생 데이터 소유권, 운영 값, 인계와
후속 업무를 담습니다. 정해지지 않은 값은 `null`로 두고 상태와 소유자를 함께 적습니다.

| 상태 | 뜻 |
|---|---|
| `CONFIRMED` | 실제 값이 확인되어 기록됨 |
| `PLANNED_OUTPUT` | 지정 업무가 앞으로 만들 값. 실존 자원으로 쓰지 않음 |
| `BLOCKED` | 소유자의 결정이나 입력이 있어야 진행됨 |

인계 상태 `PRODUCER_READY`는 생산자 쪽 직접 수용만 끝났다는 뜻이며 소비자 통합
완료가 아닙니다. `BLOCKED_DEPENDENCY`는 다른 생산자의 산출물을 기다리는 상태입니다.

###### Audience
<!-- core-payload-level:4 -->

인프라 담당자, 독립 Wiki 앱 작성자, blog-data·Project-Template 소유자와 WIKI-02~07 실행자입니다.

###### Scope
<!-- core-payload-level:4 -->

계약 문서와 검사만 둡니다. 자원 생성·자격 발급·Wiki 저장소 생성·일정 활성화는 하지 않습니다.
준비 패키지(`wiki-preparation/`)의 합성 schema·helper·fixture는 그대로 재사용하며 바꾸지 않습니다.

###### Structure
<!-- core-payload-level:4 -->

- [`contract.schema.json`](contract.schema.json): 알 수 없는 필드를 거부하는 계약 형식.
- [`wiki-consumer.json`](wiki-consumer.json): 2026-11-30 기준 실제 계약.
- [`check-wiki-consumer.py`](../../../../scripts/validation/check-wiki-consumer.py): schema와 의미 규칙 검사기.
- [`test_wiki_consumer_contract.py`](../../../../tests/validation/test_wiki_consumer_contract.py): 정상 1건과 거부 사례 시험.
- [`access-policy.json`](access-policy.json): 주체·route·method·scope·host별 접근 계약, 자격 수명·회전·철회, Qdrant 토큰 발급 규칙, NET-W02·NET-W03 인계.
- [`retrieval-response.schema.json`](retrieval-response.schema.json)과 [`fixtures/retrieval-cases.json`](fixtures/retrieval-cases.json): 검색 응답 상태 계약과 합성 사례. 유효 근거가 없으면 답변 생성을 호출하지 않고, 권한 판단에 실패하면 cache를 쓰지 않으며, 삭제된 근거는 반환하지 않습니다.
- [`operations-contract.json`](operations-contract.json): 상관 ID, 지표 이름과 허용 label, 금지 field, health 기준, 경보 경로, 데이터별 백업·삭제·복원 순서, 자원 예산.
- [`check-wiki-access.py`](../../../../scripts/validation/check-wiki-access.py)와 [`test_wiki_access.py`](../../../../tests/validation/test_wiki_access.py): 접근 계약·응답 상태 검사기와 격리 OpenBao 시험. OpenBao 정책은 프로젝트 namespace 안쪽만 보지 않고 모든 `path` 블록을 읽어, 선언된 저장소가 요구하는 정확한 data·metadata 경로 집합과 비교합니다. 다른 프로젝트·`sys/`·`auth/` 경로, 중복 블록, 블록 밖 구문은 거부합니다. 응답의 span과 해석된 시간 범위는 시작이 끝보다 늦으면 거부합니다.
- 작업 기록: P17 전환 전에 퇴역한 Spec Task가 남겼고 이후 작업은 현재 Task가 기록합니다 ([문서 색인](../../../../docs/README.md)).

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `wiki-consumer.json` | 이 워크스페이스(WIKI-01) | 독립 Wiki 앱, WIKI-02~07 | 원천·자원·소비자·소유권·운영 값과 인계 상태 | 검사기가 위반을 하나씩 출력하고 종료 코드 1을 반환 |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

검사기는 계약, schema, 서비스 interface 원장
(`infra/09-platform-ops/service-integration/interface-policy.json`)과 재사용 schema 3개(consumer-manifest·source-artifact·job-outbox-handoff; blog-data-handoff는 2026-12-01 은퇴)만 읽고 아무것도 쓰지 않습니다.
다음 경우를 실패로 처리합니다.

- 소유자가 없거나 등록되지 않은 소유자
- 자원 종류를 넘는 접근(예: vector에 `migrate`), schema에 없는 `manage` 권한, 다른 소유자의 `vault-notes` 재사용
- 원장에 없는 서비스·소비자 또는 없는 재사용 파일
- Kafka(`kafka-1`·`kafka-init`·`kafka-exporter`·`kafbat-ui`)에 둔 Wiki 자원. 초기 Wiki는 Kafka를 채택하지 않았으므로(LLM Wiki v6.7 D09) topic·group·principal·ACL을 발급하지 않습니다. 채택은 새 결정이며 `backlog`의 kafka 항목이 그 조건과 기존 messaging 담당의 발급 경계를 적습니다
- 재사용 schema의 `$id` 불일치, 기본 원천 4개의 ref 불일치와 원천 등록 계약에 없는 원천
- `PLANNED_OUTPUT`·`BLOCKED` 값이 채워짐, project ID 확정 전 자원 확정
- 권리 허가 기록 없는 수집 허용, 잘린 tree에서 수집 허용, 제외하지 않은 submodule
- 차단 요소가 남은 `READY`·`PRODUCER_READY` 인계, 차단 요소 없는 `BLOCKED` 인계

Generic 등록 schema(`../schema.json`)는 project ID와 자원이 승인된 뒤 등록 문서로 사용하며, 이 계약은 등록 문서를 대신하지 않습니다.

###### Security Boundary
<!-- core-payload-level:4 -->

비밀값·토큰·실제 환경 변수를 기록하지 않습니다. Qdrant는 collection 단위 r/rw 권한만 계약하고 관리 토큰과 master key는 앱이나 데스크톱에 두지 않습니다.
Compose 서비스·포트·네트워크·Docker Secret을 정의하지 않습니다.

#### Usage

##### Prerequisites

Python과 저장소의 기존 `jsonschema` 의존성만 사용합니다.

##### Selected Start

값이 정해지면 같은 변경에서 상태를 `CONFIRMED`로 바꾸고 값을 채운 뒤 검사기를 실행합니다.
원천 revision을 갱신할 때는 tree의 잘림 여부, 항목 수, submodule·symlink·LFS를 다시 확인해 함께 기록합니다.
blog-data 원천은 손으로 적은 목록이 아니라 blog-data가 비공개로 제공하는 manifest가 정합니다(#1368).
blog-data는 비공개 저장소이고 이 저장소는 공개이므로 여기에는 저장소 이름, 권리, 수집 여부와 목록의 SHA-256(`provision.listing`)만 둡니다.
판본, 범위, 규칙은 커밋하지 않는 `blog-data.private.json`에 둡니다. 공개 검사는 이 파일을 읽지 않으므로, 공개 검사 통과는 비공개 입력이 있다거나 완전하다는 증거가 아닙니다. 비공개 입력을 가진 배포 주체는 `check-wiki-consumer.py --private-readiness --listing <제공 목록>`으로 따로 확인합니다. 이 검사는 입력의 존재, 필수 필드, 저장소·ref, commit과 revision 일치, 공개 digest와 digest 방식 일치, 잘림·미처리 항목, 현재 승인일 이후 관측 여부, 제공 목록의 canonical digest와 개수를 확인합니다. 결과는 `READY`, `NOT_READY`, `BLOCKED_DEPENDENCY` 중 하나이며 필드 이름만 출력합니다.
기본 원천 네 개는 항상 필요합니다. 그 밖의 원천은 `source_registry.binding`이 Wiki의 원천 등록 계약(v6.1 P05-T01) 판본과 digest로 `CONFIRMED`된 뒤 `approved`에 같은 저장소와 ref로 올라 있을 때만 받습니다. 템플릿 계보(`lineage`)는 승인이 아닙니다.
모델 자원은 `transport`에 local/cloud 구분, endpoint, 자격 참조, 송신 범위와 `fail-partial` fallback을 둡니다. cloud는 자격 참조와 승인이 없으면 거부합니다. 임베딩(`wiki-embedding`)과 추론(`wiki-generation`)은 서로 다른 자원입니다.
공개 항목에 판본·범위·tree·주제를 다시 적으면 검사기가 거부합니다.

#### Checks

##### Readiness

```bash
python3 scripts/validation/check-wiki-consumer.py
python3 -m unittest tests.validation.test_wiki_consumer_contract
```

검사 통과는 계약의 형식과 참조가 맞다는 뜻입니다. 자원 생성, 검색 성공이나 운영 완료를 뜻하지 않습니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

계약 검사가 실패하면 검사기 출력의 위반 항목을 계약에서 고친 뒤 다시 실행합니다. Wiki 경보 대응은 RUN-0112를 따릅니다.

###### Alert responses
<!-- core-payload-level:4 -->

Wiki 경보 대응과 복원 순서는 RUN-0112(LLM Wiki Operations Runbook)가 소유합니다([문서 색인](../../../../docs/README.md)).

###### Observability and Recovery
<!-- core-payload-level:4 -->

계약 자체는 관측 대상이 아닙니다. 잘못된 변경은 해당 commit을 되돌려 복구합니다. Wiki 데이터 복원은 `operations-contract.json`의 `restore_order`를 따릅니다.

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
