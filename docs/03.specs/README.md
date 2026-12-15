---
title: "명세 패키지"
version: "2.0.16"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-14"
layer: "specs"
---

# 명세 패키지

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

#### Responsibility

##### Purpose

###### Purpose and Readers
<!-- core-payload-level:4 -->

`docs/03.specs`는 범위가 정해진 변경의 명세와 실행 package를 관리합니다.
package마다 Spec이 관찰 가능한 동작과 acceptance를, Plan이 구현 순서와
위험을, Task가 실제 실행·검증·검토 증거를 소유합니다. 오래 유지할 구조와
운영 의미는 Stage 01·02·05의 현재 문서로 승격합니다.

이 README는 현재 package로 가는 길만 안내합니다. package 안의 Spec, Plan,
Task와 그 상태는 각 package가 소유하므로 여기에 옮겨 적지 않습니다.

###### Audience
<!-- core-payload-level:4 -->

현재 Spec Package와 Task를 찾는 작성자·검토자·운영자를 대상으로 합니다.

###### Inputs and Outputs
<!-- core-payload-level:4 -->

- 포함: 진행 중인 변경, 검증이 끝나 삭제 승인을 기다리는 package의
  Spec·Plan·Task와 Spec이 직접 소유하는 실행 가능한 contract.

##### Excluded Responsibilities

- 제외: 운영 절차, 감사·조사 데이터, 이미 삭제된 package의 본문, 이전 경로의
  복제본과 redirect. 운영·참조 자료는 각 Stage의 현재 owner가 소유합니다.
  삭제된 package의 번호는 Registry `reserved_history`에 남고, 본문은 Git
  history가 기록합니다.

#### Current Contents

##### Paths

| Path | Purpose |
| --- | --- |
| [0204-service-integration-security-and-operations/](./0204-service-integration-security-and-operations/) | 공통 서비스 호환성·외부 연결·백업 경계의 승인용 계약 |
| [0212-request-baseline-and-reconciliation/](./0212-request-baseline-and-reconciliation/) | 2026-10-07 요청의 기준선, 서비스 키 인벤토리, 충돌 지도, 후속 package 순서 |
| [0218-common-controls-and-exceptions/](./0218-common-controls-and-exceptions/) | root·LAB 모든 서비스의 최종 control을 정확한 예외와 대조, secret group·capability·PID 예산 정리 |
| [0244-native-memory-controlled-verification/](./0244-native-memory-controlled-verification/) | Claude native memory effective-state와 hook delivery를 설정·메뉴·영수증별로 분리해 통제 검증 |
| [0245-observability-ca-execution/](./0245-observability-ca-execution/) | Prometheus·Gatus의 백업·격리 복원 검증 후 순차 CA 재생성과 rollback 경계 |
| [0255-implementation-alignment-fixes/](./0255-implementation-alignment-fixes/) | 감사에서 확인된 문서와 구현의 차이 중 열린 branch 밖의 항목을 고칩니다: AD-0026 network, 삭제된 Spec을 현재 소유자로 가리키는 문구, 운영 문서의 secret 이름과 database 목록 |
| [0262-analytics-labs-migration/](./0262-analytics-labs-migration/) | Lakehouse, dbt, Superset, JupyterLab, SonarQube, Stalwart를 root Compose에서 독립 LAB entrypoint로 옮기고, 참조와 Stage 05 문서를 `15-labs`로 정리함 |
| [0263-lab-promotion-contract/](./0263-lab-promotion-contract/) | LAB의 표준 구조, 이전 명세, LAB secret 복사본, infra·운영 문서 이동 규칙, 이전 전 자원 공존 점검과 세 가지 이전 절차를 정함 |
| [0271-ollama-server-b-and-comfyui-retirement/](./0271-ollama-server-b-and-comfyui-retirement/) | Ollama를 서버 B(192.168.0.22)로 옮기고 HOME의 `ollama`·`ollama-exporter`·`comfyui`를 걷어내는 계획과 기록 |
| [0272-exam-public-data-app-planning/](./0272-exam-public-data-app-planning/) | 공무원 시험·공공데이터 앱(v10 D13) 기획 연구 RES-0097의 작성 계획과 기록 |
| [0273-service-interface-network-policy/](./0273-service-interface-network-policy/) | root 서비스·router·host publication별 네트워크 분류 원장, 검증기, POL-0111과 NET-W02·03·04 인계(v10 NET-W01) |
| [0274-wiki-consumption-contract/](./0274-wiki-consumption-contract/) | 독립 LLM Wiki의 소비 계약, 공유 자원, 작업 dispatch, 접근·자격, 관측·백업·복원과 문서 정합화(v10 WIKI-01~07, v6.1 P12-I01 완료 기능 판단, P12-L01 legacy 처분, P12-T01 준비도 지도, P12-T02 자원 소비 계약, P12-T03 dispatch 보완, P12-T04 비밀·백업·복원 검증, P12-T05 인계 현행화; 통합 인수는 Wiki 앱 대기) |
| [0275-vault-readiness-retirement/](./0275-vault-readiness-retirement/) | 격리 readiness 시험 도구와 샘플 배포 리허설에 남은 HashiCorp Vault 퇴역(OpenBao로 대체됨) |
| [0276-request-baseline-continuation/](./0276-request-baseline-continuation/) | SPEC-0212 Task 상한 이후의 요구 기준선 후속 기록과 SPEC-0212 정리 |
| [0277-infra-status-mail/](./0277-infra-status-mail/) | 멈춘 GitHub·Docker·Kubernetes 일일 상태 메일을 n8n과 메일 원장으로 복구 |

###### Current Items
<!-- core-payload-level:4 -->

package 하나가 직접 하위 디렉터리 하나입니다. 디렉터리 이름은
`<4자리 번호>-<slug>`이며 package 안의 파일 경로와 역할은
[Stage 99 Registry](../99.templates/registry.json)가 소유합니다.
`design.md`, `tests.md`, 단수형 `task.md`는 package 역할이 아닙니다.

###### 현재 package
<!-- core-payload-level:4 -->

| ID | Package | 목적 |
| --- | --- | --- |
| SPEC-0204 | [서비스 연동·보안·운영](./0204-service-integration-security-and-operations/) | 공통 서비스 호환성·외부 연결·백업 경계의 승인용 계약 |
| SPEC-0212 | [요청 기준선·정합화](./0212-request-baseline-and-reconciliation/) | 2026-10-07 요청의 기준선, 서비스 키 인벤토리, 충돌 지도, 후속 package 순서 |
| SPEC-0218 | [공통 control·예외](./0218-common-controls-and-exceptions/) | root·LAB 모든 서비스의 최종 control을 정확한 예외와 대조, secret group·capability·PID 예산 정리 |
| SPEC-0244 | [Native memory 통제 검증](./0244-native-memory-controlled-verification/) | Claude native memory effective-state와 hook delivery를 설정·메뉴·영수증별로 분리해 통제 검증 |
| SPEC-0245 | [Observability CA 실행](./0245-observability-ca-execution/) | Prometheus·Gatus의 백업·격리 복원 검증 후 순차 CA 재생성과 rollback 경계 |
| SPEC-0255 | [구현 정합성 수정](./0255-implementation-alignment-fixes/) | 감사에서 확인된 문서와 구현의 차이 중 열린 branch 밖의 항목을 고칩니다: AD-0026 network, 삭제된 Spec을 현재 소유자로 가리키는 문구, 운영 문서의 secret 이름과 database 목록 |
| SPEC-0262 | [분석 서비스 LAB 이전](./0262-analytics-labs-migration/) | Lakehouse, dbt, Superset, JupyterLab, SonarQube, Stalwart를 root Compose에서 독립 LAB entrypoint로 옮기고, 참조와 Stage 05 문서를 `15-labs`로 정리함 |
| SPEC-0263 | [LAB 이전 계약](./0263-lab-promotion-contract/) | LAB의 표준 구조, 이전 명세, LAB secret 복사본, infra·운영 문서 이동 규칙, 이전 전 자원 공존 점검과 세 가지 이전 절차를 정함 |
| SPEC-0271 | [Ollama 서버 B 이전·ComfyUI 정리](./0271-ollama-server-b-and-comfyui-retirement/) | Ollama를 서버 B(192.168.0.22)로 옮기고 HOME의 `ollama`·`ollama-exporter`·`comfyui`를 걷어내는 계획과 기록 |
| SPEC-0272 | [시험·공공데이터 앱 기획](./0272-exam-public-data-app-planning/) | 공무원 시험·공공데이터 앱(v10 D13) 기획 연구 RES-0097의 작성 계획과 기록 |
| SPEC-0273 | [서비스 interface 네트워크 정책](./0273-service-interface-network-policy/) | root 서비스·router·host publication별 네트워크 분류 원장, 검증기, POL-0111과 NET-W02·03·04 인계(v10 NET-W01) |
| SPEC-0274 | [LLM Wiki 소비 계약](./0274-wiki-consumption-contract/) | 독립 LLM Wiki의 소비 계약, 공유 자원, 작업 dispatch, 접근·자격, 관측·백업·복원과 문서 정합화(v10 WIKI-01~07, v6.1 P12-I01 완료 기능 판단, P12-L01 legacy 처분, P12-T01 준비도 지도, P12-T02 자원 소비 계약, P12-T03 dispatch 보완, P12-T04 비밀·백업·복원 검증, P12-T05 인계 현행화; 통합 인수는 Wiki 앱 대기) |
| SPEC-0275 | [Vault readiness 퇴역](./0275-vault-readiness-retirement/) | 격리 readiness 시험 도구와 샘플 배포 리허설에 남은 HashiCorp Vault 퇴역(OpenBao로 대체됨) |
| SPEC-0276 | [요구 기준선 후속](./0276-request-baseline-continuation/) | SPEC-0212 Task 상한 이후의 요구 기준선 후속 기록과 SPEC-0212 정리 |
| SPEC-0277 | [일일 인프라 상태 메일](./0277-infra-status-mail/) | 멈춘 GitHub·Docker·Kubernetes 일일 상태 메일을 n8n과 메일 원장으로 복구 |

처분된 package의 본문은 Git 이력에서 찾습니다.
package가 removal review 준비 상태인지는 [SDLC](../00.workspace/03.process/sdlc.md#sequence)
규칙대로 읽을 때 계산하며 표나 frontmatter에 적지 않습니다. 새 lifecycle
상태도, 처분 승인도 아닙니다.

###### 역할 계약
<!-- core-payload-level:4 -->

| 역할 | 책임 |
| --- | --- |
| Spec | 범위가 정해진 관찰 가능한 동작, 범위, 실패 모드, acceptance 계약 |
| Plan | 승인된 실행 순서, 위험, rollback, 완료 기준 |
| Task | 실제 작업 기록, 명령 결과, 검토, commit, 이연 증거 |
| Contract | Spec이 소유하는 등록된 실행 가능 인터페이스 |

##### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`입니다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않습니다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [Requirements](../01.requirements/README.md)
- [Architecture](../02.architecture/README.md)
- [Operations](../05.operations/README.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [에이전트 작업 규칙](AGENTS.md)
- [Stage authoring matrix](../00.workspace/01.project/stage-authoring-matrix.md)
- [Document Registry](../99.templates/registry.json)
- [문서 작성 계약](../00.workspace/03.process/documentation-protocol.md#readme-and-agentsmd): README와 AGENTS.md의 역할 구분
- [README 템플릿](../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

##### Checks

###### Authoring Flow
<!-- core-payload-level:4 -->

1. 관련 Requirement, Architecture Description, ADR을 먼저 읽습니다.
2. 등록된 Spec template으로 `spec.md`를 만들거나 고칩니다.
3. 승인된 변경에만 Plan과 번호가 붙은 Task를 추가합니다.
4. 실제 작업은 현재 Task에만 기록합니다.
5. acceptance 대응과 승격 기록은 현재 Task에 남기고 Stage 01·02·05의 오래
   유지할 갱신을 연결하거나 갱신이 필요 없는 이유를 적습니다.
6. metadata, lifecycle, 링크, 구현 정합성, 등록된 gate profile을 검증합니다.
7. 승격과 acceptance 검증으로 package가 removal review 준비 상태가 되고 삭제가
   승인되면, 현재 문서가 여전히 기대는 의미를 01·02 owner에 요약한 뒤 package를
   삭제하고 Spec 번호를
   `reserved_history`에 추가합니다. clarify, analyze, 구현, 검증 순서는
   [SDLC](../00.workspace/03.process/sdlc.md)를 따릅니다.

###### Package 수명주기
<!-- core-payload-level:4 -->

- 현재 Requirement와 Architecture가 변경 범위를 이미 다루면 그대로
  재사용합니다.
- Spec·Plan·Task의 정확한 상태와 전이는 Registry가 소유합니다.
- 완료 전에 acceptance와 실제 검증 결과를 연결하고 오래 유지할 의미를 현재
  Stage 01·02·05 owner로 승격합니다. 승격 계획은 Plan의 `Promotion Map`,
  승격 영수증은 현재 Task `Handoff`의 `Promotion Receipt`에 기록합니다.
- Spec·Plan 상태는 승인 권한만 기록합니다. 실행 상태는 Task가, 수용 판정은
  Task의 `Criterion Acceptance` 표가 소유합니다.
- removal review 준비가 되고 삭제가 승인된 package는 삭제합니다. 준비 상태는
  모든 criterion이 accepted 또는 `not-required`이고 Promotion Map이 지정한 각
  대상 문서가 Promotion Receipt에 있거나 갱신 불필요 사유가 있는 상태이며
  (receipt가 없는 이전 Task는 삭제하는 Task가 receipt를 기록), typed Criterion
  Acceptance 표가 없는 이전 형식은 모든 criterion이 PASS·accepted이고 해결되지
  않은 required non-PASS가 없으면 준비로 봅니다. 완료 package를 지우라는 사용자
  지시가 그 묶음의 승인이며, 삭제하는 Task가 승인과 package별 criterion 상태를
  기록합니다. Spec 번호는
  Registry `reserved_history`에 추가하고, 현재 문서의 링크는 일반 텍스트로
  바꾸며, 본문은 Git history가 기록합니다. 하나라도 terminal이 아닌 Task가
  있으면 package와 그 완료된 Task는 남깁니다. Stage 98로 옮기지 않습니다.
- terminal Task 본문은 package가 남아 있는 동안 고치지 않습니다. 그 본문이
  나중에 삭제된 package를 가리키는 링크는 고치지 않으며, 링크 검사는 번호가
  예약된 package를 향한 그런 링크만 허용합니다.
- lifecycle generation migration proof는 마지막 generation 6 revision에서 읽으므로,
  proof를 지녔던 package도 같은 조건으로 삭제합니다.
  철회와 완료의 처분 기록은
  [문서 보존 정책](../00.workspace/03.process/documentation-protocol.md#document-retention-and-retirement)을
  따릅니다.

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
