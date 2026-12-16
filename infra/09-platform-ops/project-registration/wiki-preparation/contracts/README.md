---
title: "Wiki 준비 계약 목록"
version: "1.1.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-01"
---

# Wiki 준비 계약 목록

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

이 폴더는 P09의 여섯 준비 산출물로 연결되는 단일 계약 진입점입니다. 실제 앱, resource, credential, schedule 또는 blog-data write를 만들지 않습니다. 형식 schema와 pure helper의 semantic 결과는 분리되며, 어느 PASS도 원천 진위·권리·운영 readiness를 증명하지 않습니다.

###### Audience
<!-- core-payload-level:4 -->

인프라 담당자, 미래 consumer 작성자와 독립 검토자입니다.

###### Scope
<!-- core-payload-level:4 -->

준비 문서·기계 schema·합성 검증에 한정합니다.

###### Structure
<!-- core-payload-level:4 -->

1. [제품 intake](../product-intake/README.md)
2. [미래 consumer manifest](../consumer-contract/README.md)
3. [source/artifact 계약](../source-artifact-contract/README.md)
4. [job/outbox/generation 모델](../job-outbox-generation/README.md)
5. [미래 사용자 흐름·E2E 수용](../future-flows/README.md)
6. [readiness matrix](../readiness/README.md)

blog-data 후보 인계는 이 패키지에서 은퇴했습니다(2026-12-01). WIKI-01-H04는 blog-data의 `wiki-proposal/1`을 씁니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| helper Idempotency Result Contract | 준비 패키지의 pure helper | 미래 consumer (다음 source/job 호출) | `admission_idempotency_key`, `admission_sha256`, versioned receipt entries와 `state_record`를 반환한다. | immutable admission digest 변경이나 같은 revision의 다른 payload는 충돌이며 I/O 검증은 `NOT_RUN`이다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

비밀값과 실제 환경 변수는 입력하지 않습니다.

###### Security Boundary
<!-- core-payload-level:4 -->

없음: 이 디렉터리는 Markdown 문서와 합성 JSON만 두며 Compose 서비스·포트·네트워크·Docker Secret·접근 제어를 정의하지 않는다. 비밀값과 실제 환경 변수는 입력하지 않는다.

#### Usage

##### Prerequisites

기존 Python·jsonschema와 오프라인 JSON 문서를 사용합니다.

##### Selected Start

미래 consumer는 이 목록에서 책임 계약을 선택하고, 실제 resource 변경 전에 별도 수용 조건과 권한을 갖춰야 합니다.

###### Idempotency Result Contract
<!-- core-payload-level:4 -->

helper는 `admission_idempotency_key`, `admission_sha256`, versioned receipt entries와 `state_record`를 반환합니다. Source `admission_idempotency_key`는 `H(project_id, contract, repository, ref, path)`이며 raw source idempotency key는 현재 content SHA로 보존하되 admission scope에는 넣지 않습니다. Source revision, content hash, timestamp와 processing version은 admission digest에서 제외합니다. Job admission은 raw dedup key를 유지한 stable non-state anchor를 사용합니다. Versioned receipt는 admission scope/anchor와 revision receipt를 함께 보존합니다. Source `state_record`는 `{admission_sha256, request_sha256, revision, state, history, surface_watermarks, artifact}`이고 `artifact`는 `{source_revision, content_sha256, versions}`입니다. Raw job dedup key와 blog document receipt key는 보존합니다.

다음 source/job 호출은 `admission_idempotency_key`로 key된 parsed `prior_states`와 complete `prior_receipts`를 제공해야 합니다. Source revision은 `generation`과 `evaluated_sequence`, 모든 surface watermark의 단조 증가를 포함합니다. caller policy의 `versions`는 최대 128개의 정확한 `{parser, chunker, embedding}` mapping allowlist이며, 각 값은 비어 있지 않고 `*` 문자를 포함할 수 없으며 중복 mapping은 허용하지 않습니다. 값은 exact 문자열로만 비교합니다. document `versions`는 그 중 하나와 정확히 같아야 합니다. 같은 generation에서는 `{source_revision, content_sha256, versions}` artifact 전체가 불변이고, 더 높은 source generation에서만 갱신된 caller policy가 허용하는 artifact revision/content/version 조합으로 바꿀 수 있습니다. allowed는 revoked/deleted로만, revoked는 revoked/deleted로만 진행하고 deleted는 terminal이며 history는 prior history의 prefix여야 합니다. Job revision은 `generation`, `transition_count`, `outbox_sequence`, `attempt`, `deletion_watermark`, `generation_watermark`의 단조 증가와 history prefix를 포함하며 terminal state는 reopen하지 않습니다. Stable admission anchor는 job의 non-state field와 backfill/retry/timeout/outbox identity를 묶습니다. Immutable admission digest 변경은 충돌이며, 같은 state revision에서 전체 payload가 다르면 충돌입니다.

helper는 caller가 제공한 authoritative frontier만 검사합니다. atomic store completeness, source authenticity, authorization, 실제 delete/restore 또는 I/O는 `NOT_RUN`이며 미래 exact Task에서 검증합니다. 이 문단이 idempotency와 frontier의 유일한 계약 정의입니다.

#### Checks

##### Readiness

`../fixtures/expectations.json`은 각 fixture의 schema와 helper semantic 기대 결과를 분리합니다. 기존 generic registration schema와 validator는 test harness가 제공하는 parsed 입력으로만 사용합니다. 저장소 루트에서 활성화한 격리 venv에 `python -m pip install -r scripts/requirements.txt`를 실행한 뒤 `python -m unittest tests.lib.ops.test_wiki_preparation tests.validation.test_wiki_preparation_contracts -v`를 실행합니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

[준비 패키지](../README.md), [schema](../schemas/README.md), [fixture](../fixtures/README.md)

###### Observability and Recovery
<!-- core-payload-level:4 -->

없음: 실행되는 서비스가 아니므로 헬스체크·지표·로그가 없고, 이 패키지를 대상으로 하는 운영 런북도 `docs/05.operations/03.runbooks`에 없다. 계약 문서가 어긋나면 위 Checks의 단위 검사 실패로 드러나며, 복구는 Git 이력에서 해당 문서 변경을 되돌리는 것이다.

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
