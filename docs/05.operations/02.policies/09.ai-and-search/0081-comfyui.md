---
title: "ComfyUI Policy (retired service)"
version: "3.0.0"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-11-29"
layer: "operations"
artifact_id: "POL-0081"
parent_ids:
- "AD-0008"
created: "2026-09-19"
next_review_at: "2027-05-13"
---

# ComfyUI Policy

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the policy payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose and Scope

##### Objective

ComfyUI는 HOME에서 퇴역했다(ADR-0064, SPEC-0271 W7). 이 정책은 퇴역 상태와 재도입 조건을 정한다.

###### Authority
<!-- core-payload-level:4 -->

- 상위 아키텍처: [AD-0008](../../../02.architecture/01.descriptions/0008-ai-architecture.md)
- 퇴역 결정: [ADR-0064](../../../02.architecture/02.decisions/0064-ollama-on-server-b.md)
- 설정 기록: [GDE-0081](../../01.guides/09.ai-and-search/0081-comfyui.md)가 제거된 Dockerfile과 Compose 원본을 보존한다.

##### Applies To

HOME 루트 Compose에는 `comfyui` 서비스, `ai-image` 프로필 서비스, `comfyui_*` 네트워크가 없다.
이 정책은 그 퇴역 상태, 남은 자원의 정리, 나중의 재도입에 적용한다.

###### Exclusions
<!-- core-payload-level:4 -->

없음: 이 정책 본문에는 명시된 제외 대상이 없다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0081-R1 | 항상 | 필수: HOME은 ComfyUI 컨테이너, `comfyui` 라우트, `ai-image` 서비스를 실행하지 않는다. 재도입 시에도 gateway 인증을 유지한다 | none | none |
| POL-0081-R2 | 재도입 시 기본 Compose | 필수: host port를 게시하지 않는다 | none | none |
| POL-0081-R3 | 재도입 시 loopback 게시 | 허용: 승인된 유지보수 overlay로만 붙인다 | 수동 | none |
| POL-0081-R4 | 재도입 시 노출이나 gateway 변경 | 필수: 범위, 만료, 롤백을 담은 승인된 예외를 갖춘다 | 수동 | none |
| POL-0081-R5 | 재도입 시 | 필수: 커스텀 노드를 서드파티 실행 코드로 취급한다 | none | none |
| POL-0081-R6 | 재도입 시 설치나 업데이트 전 | 필수: 출처, 리비전, 의존성, 라이선스를 검토한다 | 수동 | none |
| POL-0081-R7 | 재도입 시 | 필수: 알려진 정상 노드 집합을 재현할 수 있을 만큼 인벤토리를 유지한다 | none | none |
| POL-0081-R8 | 재도입 시 | 필수: `user`, `input`, `output`을 사용자 데이터로 보존한다 | none | none |
| POL-0081-R9 | 재도입 시 | 필수: 모델 소스/체크섬과 커스텀 노드 리비전 인벤토리를 보존한다 | 수동 | none |
| POL-0081-R10 | 재도입 시 승인된 복구 계획 없음 | 금지: 진단 중 Hugging Face와 Torch 캐시 삭제 | none | none |
| POL-0081-R11 | 재도입 시 마이그레이션 전 | 필수: 영속 사용자 데이터를 백업한다 | none | none |
| POL-0081-R12 | 재도입 시 마이그레이션 전 | 필수: 먼저 격리된 저장소로만 복구한다 | none | none |
| POL-0081-R13 | 재도입 시 업그레이드 전 | 필수: upstream 릴리스 노트와 이미지 호환성을 검토한다 | none | none |
| POL-0081-R14 | 재도입 시 업그레이드 후 수용 전 | 필수: 헬스와 승인된 대표 워크플로가 성공할 때까지 이전 이미지와 데이터 인벤토리를 보유한다 | none | none |
| POL-0081-R15 | 재도입 시 선택형 실행 | 필수: 라우팅 인증, 기본 Compose의 host port 미게시, GPU 접근, 소스 리소스 제한을 명시적으로 남긴다 | none | none |
| POL-0081-R16 | 항상 | 금지: 리소스 제한을 측정된 여유분으로 해석 | none | none |
| POL-0081-R17 | 재도입 시 백업 | 필수: 워크플로/사용자 설정, 입력/출력, 커스텀 노드 리비전 인벤토리, 정확한 모델 출처를 하나의 릴리스 세트로 백업한다 | none | none |
| POL-0081-R18 | 재도입 시 캐시 폐기 | 허용: 모든 아티팩트를 재현할 수 있을 때만 캐시를 폐기한다 | none | none |
| POL-0081-R19 | 재도입 시 백업·복구·업그레이드·노드 변경·모델 마이그레이션 전 | 필수: queue 유입을 일시 중지하고 활성 job을 기다리거나 취소한다 | none | none |
| POL-0081-R20 | 재도입 시 | 금지: 실행 가능한 노드를 라이브 복구 세트에 직접 설치 | none | none |
| POL-0081-R21 | 재도입 시 복구/리허설 | 필수: 공개 경로가 없는 격리된 마운트/프로젝트에서 수행한다 | none | none |
| POL-0081-R22 | 재도입 시 교체 전 | 필수: 헬스, GPU, 필요한 노드, 모델 체크섬/라이선스, 대표 워크플로를 검증한다 | none | none |
| POL-0081-R23 | 퇴역 후 잔존 자원 제거 | 필수: 마운트 삭제 전 사용자 데이터 처리, 아티팩트 출처 내보내기, 경로 종료, 자격 증명 폐기, 명시적 승인을 갖춘다 | 수동 | none |
| POL-0081-R24 | 재도입 시 | 필수: 새 ADR과 Spec을 먼저 승인받고 [GDE-0081](../../01.guides/09.ai-and-search/0081-comfyui.md)의 기록을 재도입 설정의 출발점으로 쓴다 | 수동 | none |
| POL-0081-R25 | 재도입 근거가 되는 이미지 경로가 기록과 어긋날 때 | 필수: @buenhyden의 승인 아래 중단하고 전체 상태를 보존한다 | 수동 | none |
| POL-0081-R26 | 항상 | 금지: @buenhyden의 승인 없이 남은 ComfyUI 컨테이너·volume·호스트 데이터를 삭제하거나 prune에 포함 | 수동 | none |

- HOME은 ComfyUI를 실행하지 않는다. 다시 도입하려면 새 ADR과 Spec이 먼저 필요하다.
- R2-R22는 재도입한 ComfyUI에 적용하는 조건이며 퇴역 이전 규칙의 의미를 이어 간다.
- R23과 R26은 퇴역 후 남은 컨테이너, volume, 호스트 데이터 `~/storage/volumes/ai/comfyui`의 정리를 다룬다.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

예외에는 소유자, 범위, 위험, 만료, 복구 조건이 있어야 한다.

###### Approval and Review
<!-- core-payload-level:4 -->

재도입 결정 시, 그리고 이 기록을 바꾸기 전에 검토한다. 예외·통제 변경에는 기존 범위별 승인 기록이 필요하며 문서 수정은 승인 근거가 아니다.

#### Enforcement

##### Mechanisms

퇴역 상태는 배포 전 소스·메타데이터 점검과 운영 카탈로그 검사가 확인한다. 런타임 정리와 재도입에는 별도로 승인된 대상과 마스킹된 증거가 필요하다.

##### Limits

- 정책은 규칙별 검사를 지정하지 않는다. R3-R4, R6, R9, R23-R26은 수동 검토나 승인에 의존하고 나머지에는 지정된 검사가 없다.
- 정적 점검은 호스트 데이터 삭제나 live 자원 제거를 증명하지 않는다.
- 재도입 규칙(R2-R22)은 실행된 적 없는 계획이며 `NOT_RUN` 상태다.

#### Ownership

##### Owner

책임 소유자는 **@buenhyden**이다.

##### Review Triggers

- [가이드](../../01.guides/09.ai-and-search/0081-comfyui.md), [런북](../../03.runbooks/09.ai-and-search/0081-comfyui.md)
- [중앙 백업 정책](../10.platform-and-backup/0021-backup-and-restore.md)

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
