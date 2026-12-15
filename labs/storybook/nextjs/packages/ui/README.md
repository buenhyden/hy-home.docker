---
title: "Storybook 공유 UI 패키지"
version: "1.2.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-10"
created: "2026-10-03"
---

# Storybook 공유 UI 패키지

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

`@hy-home/storybook-ui`는 검토된 `Button`, `AsyncState` 컴포넌트와 디자인 토큰을 제공하는 내부 전용 npm workspace 패키지입니다. Storybook URL이나 manifest는 코드 배포 수단이 아닙니다. 2026-12-10부터 [Storybook LAB](../../../README.md) 안에 있습니다.

###### Audience
<!-- core-payload-level:4 -->

내부 UI 개발자와 패키지 소비 계약 검토자입니다.

###### Scope
<!-- core-payload-level:4 -->

`Button`, `AsyncState`, TypeScript 선언, 토큰을 포함한 CSS만 내보냅니다. 토큰 값의 권위는 `src/styles.css`의 `--hy-*` 변수입니다. 이 패키지는 `private: true`, `UNLICENSED`이며 외부 또는 공개 npm 배포를 허용하지 않습니다.

###### Structure
<!-- core-payload-level:4 -->

`src/Button.tsx`와 `src/AsyncState.tsx`가 컴포넌트 원본, `src/styles.css`가 토큰과 스타일 진입점, `src/index.ts`가 유일한 코드 export입니다. `dist/`는 빌드 산출물입니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `@hy-home/storybook-ui` tarball | `npm pack --workspace @hy-home/storybook-ui` | 외부 프로젝트 | 검토된 버전의 tarball을 고정하고 소비 프로젝트 lockfile이 integrity hash를 기록한다 | 소비 프로젝트의 UI 시험이 실패하면 이전 tarball을 유지한다 |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

React 19 peer dependency와 TypeScript 6 빌드를 사용합니다. 실제 버전은 이 폴더의 `package.json`과 상위 `labs/storybook/nextjs/package-lock.json`이 소유합니다. 소비자는 `Button`을 패키지에서 import하고 CSS를 한 번 별도로 import합니다.

```tsx
import { Button } from '@hy-home/storybook-ui';
import '@hy-home/storybook-ui/styles.css';

<Button label="확인" onClick={() => {}} />
```

###### Security Boundary
<!-- core-payload-level:4 -->

공개 레지스트리 업로드는 별도 배포 승인이 없으므로 하지 않습니다. 소스를 복사하지 않고 tarball로만 소비합니다.

#### Usage

##### Prerequisites

상위 작업공간에서 `npm ci --prefix labs/storybook/nextjs`로 workspace를 설치합니다.

##### Selected Start

컴포넌트 API, 토큰 이름 또는 CSS를 변경하면 버전과 상태별 story를 함께 검토합니다. 0.2.0은 Button의 `primary`, `backgroundColor`를 `variant`, `disabled`, `loading`으로 대체한 호환되지 않는 변경이며 색은 prop이 아니라 토큰 재정의로 바꿉니다. 조사 기준 Project-Template(`6b1c739`)에는 이 패키지의 소비자가 없었습니다.

```sh
npm run build:ui
npm pack --workspace @hy-home/storybook-ui --pack-destination <소비 프로젝트의 vendor 경로>
# 소비 프로젝트: npm install ./vendor/hy-home-storybook-ui-0.2.0.tgz
```

#### Checks

##### Readiness

`npm run build:ui` 뒤 `npm run test:artifacts`로 실행 export와 선언·스타일 계약을 확인합니다. 외부 프로젝트의 합성 소비 시험은 로컬 `npm pack` 산출물로 수행합니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- [상위 Storybook 작업공간](../../README.md)
- [Storybook LAB](../../../README.md)

###### Observability and Recovery
<!-- core-payload-level:4 -->

없음: 소스 패키지라 직접 관측 대상이 없다. 새 버전은 소비 프로젝트에서 tarball과 lockfile을 함께 바꾸고 해당 프로젝트의 UI 시험을 통과한 뒤 반영합니다.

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
