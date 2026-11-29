---
title: "Exam and Public Data App Planning"
version: 0.1.0
type: reference/research-pack
status: draft
owner: '@buenhyden'
document_scope:
  subject: Exam and Public Data App Planning
  layer: reference
updated: '2026-11-29'
layer: references
artifact_id: RES-0097
created: '2026-11-29'
observed_at: '2026-11-29'
---

# Exam and Public Data App Planning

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

공무원 시험·공공데이터 학습 앱(v10 D13)을 만들려면 어떤 범위·공식 자료·권리·
일일 학습 흐름·설계·후속 작업·수용 기준이 필요한가를 다루는 기획 package입니다.
2026-11-29에 공식 페이지를 직접 열어 관찰한 내용과 그에 따른 기획 판단을
D13-T01부터 T05까지 member 하나씩에 기록합니다.

앱의 규범 요구·코드·수집 adapter는 [AD-0031](../../../02.architecture/01.descriptions/0031-home-development-host.md)에
따라 후속 Project-Template 파생 제품 워크스페이스가 소유합니다. 이 package는
그 워크스페이스가 자신의 Requirement Package와 Spec을 작성할 때 쓰는 비규범
입력이며, 이 저장소의 현재 규칙이나 결정이 아닙니다.

##### Excluded Responsibilities

- 앱 코드, 실제 시험자료 대량 수집·다운로드, 제품 저장소 생성, 배포,
  인프라 자원·비밀·route 생성은 하지 않았습니다.
- 공식 파일은 내려받지 않았으므로 문항 수·범위·정확도는 페이지 기재값입니다.
- 권리(OPEN-01~03), 법령 API 조건(OPEN-06), 접근성 국내 기준(OPEN-05),
  공유 대화(D13-R06, 접근 불가) 등 미결 항목은
  [m0001](m0001-scope-and-requirements.md)에 담당자와 함께 남겼습니다.
- 폐기된 구 D14 영어·일본어 학습 앱은 포함하지 않습니다.

#### Current Contents

##### Paths

| Path | Purpose |
| --- | --- |
| [m0001-scope-and-requirements.md](m0001-scope-and-requirements.md) | RES-0097-m0001: D13-T01 범위·사용자·시험 체계·용어·확정/가정/미결과 요구 추적 |
| [m0002-official-source-register.md](m0002-official-source-register.md) | RES-0097-m0002: D13-T02 국가·지방 공식 자료 등록표, 데이터 계약, 정정·격리·복구 규칙 |
| [m0003-daily-learning-flow.md](m0003-daily-learning-flow.md) | RES-0097-m0003: D13-T03 진단부터 복구까지 일일 흐름, 추천 계약, 시나리오, 접근성 수용 |
| [m0004-architecture-and-work-plan.md](m0004-architecture-and-work-plan.md) | RES-0097-m0004: D13-T04 도메인·인터페이스·수집·공유 인프라·예산과 후속 작업표 |
| [m0005-crosscheck-and-acceptance.md](m0005-crosscheck-and-acceptance.md) | RES-0097-m0005: D13-T05 요구·출처·작업·수용 교차 점검과 문서 처리 |

##### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`입니다. 각 member도 frontmatter에 같은 소유자를 기록합니다.

#### Usage

##### Entry Points

- 외부 프로젝트 소유 경계: [AD-0031](../../../02.architecture/01.descriptions/0031-home-development-host.md),
  자원 등록 계약: [project registration](../../../../infra/09-platform-ops/project-registration/README.md).
- 실행 기록: [SPEC-0272 TSK-0001](../../../03.specs/0272-exam-public-data-app-planning/01.tasks/tsk-0001-d13-planning.md).
- 후속 제품 워크스페이스는 m0004의 D13-W01~W08 순서로 진행하며, 이 저장소의
  작업은 프로젝트 ID 승인 뒤의 D13-W03 등록뿐입니다.

##### Checks

방법: v10 D13 프롬프트와 교차표의 D13 행을 읽고, 이 저장소의 Stage 01~03과
AD-0031·등록 계약을 확인하고, `gh`로 Project-Template 메타데이터를 조회하고,
국가·지방 공식 페이지를 각각 열어 확인 사실(C)과 미확인(NC)을 구분했습니다.
주요 출처는 data.go.kr 15168062·15139459, mpm.go.kr 기출 배포 안내와 보도자료,
gongmuwon.gosi.kr 문제/정답·이의제기, local.gosi.go.kr, open.law.go.kr 시행일
법령 API, W3C WCAG 2 개요입니다. 주요 결과: 인사혁신처 기출은 파일데이터로만
제공되고 API는 찾지 못했으며, 정답은 가안→이의제기→최종정답 순서로 게시되고,
지방 시험통계는 공공누리 제4유형이며, 사이버국가고시센터는 2026-04-30에
종료되었습니다. 세부 근거는 각 member의 Versions and Dates 표에 있습니다.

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
