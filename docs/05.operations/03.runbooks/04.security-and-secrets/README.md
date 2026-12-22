---
title: "보안과 비밀값 런북"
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

# 보안과 비밀값 런북

## Responsibility

### Purpose

보안과 비밀값의 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0085-openbao.md](0085-openbao.md) | OpenBao 상태 점검, 기동·중지, initial bootstrap, 사람 로그인과 root 복구, break-glass, 복구 |
| [0103-openbao-renderer-delivery.md](0103-openbao-renderer-delivery.md) | renderer SecretID wrapping 전달과 Agent 재시작 |
| [0104-openbao-metrics-credential.md](0104-openbao-metrics-credential.md) | Prometheus `sys/metrics` token 발급·검증·회전·폐기 |
| [0105-openbao-maintenance-window.md](0105-openbao-maintenance-window.md) | 업그레이드·정책 변경용 W0–W8·Finish, TLS·audit gate, 1인 custody |
| [0106-openbao-consumer-catalog.md](0106-openbao-consumer-catalog.md) | P06 소비자 이관 운영 경계와 P02 secret catalog 점검 |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 런북 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
