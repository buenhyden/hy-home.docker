---
title: "메일과 통지 런북"
version: "1.0.2"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
---

# 메일과 통지 런북

## Responsibility

### Purpose

메일과 통지의 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0084-mailpit.md](0084-mailpit.md) | 이 런북은 Mailpit의 캡처 실패, database lock·손상, 보존 한도 이상을 진단하고, 승인된 export·restore·upgrade를 수행하는 절차를 정의한다. 저장소 루트에서 작업하며 캡처된 콘텐츠를 증거로 노출하지 않는다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 런북 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
