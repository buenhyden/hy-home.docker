---
title: "데이터베이스와 저장소 런북"
version: "1.1.2"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
---

# 데이터베이스와 저장소 런북

## Responsibility

### Purpose

데이터베이스와 저장소의 상황별 전제, 명령, 기대 결과, 중단 조건, 검증과 복구를 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0019-opensearch.md](0019-opensearch.md) | 2026-12-05 퇴역한 HOME 단일 노드 OpenSearch의 기록이다. 실행 중인 서비스가 아니다. |
| [0024-seaweedfs.md](0024-seaweedfs.md) | SeaweedFS 스택의 정적 진단, 경보 대응, 최초 활성화, 백업·격리 복구 절차를 다룬다. |
| [0028-management-database.md](0028-management-database.md) | management database의 정적 진단, 계획된 백업·격리 복구, monitor 계정과 경보 대응 절차를 다룬다. |
| [0030-data-optimization-hardening.md](0030-data-optimization-hardening.md) | data tier(`infra/04-data`)의 정적 hardening 점검 절차와 회귀 대응을 다룬다. 서비스 실행과 데이터 복구는 포함하지 않는다. |
| [0033-neo4j.md](0033-neo4j.md) | 단일 Community `neo4j`의 health triage와 offline dump 격리 복원 rehearsal 계약을 다룬다. |
| [0035-storage-exhaustion.md](0035-storage-exhaustion.md) | 디스크 부족 경보·쓰기 거부 시 데이터를 삭제하지 않고 원인 owner를 가려 조치를 정하는 triage 절차다. |
| [0076-redisinsight.md](0076-redisinsight.md) | RedisInsight의 gateway 접근, 설정 보존, inspector 비밀 회전, 업그레이드와 복구 절차를 다룬다. |
| [0100-development-database.md](0100-development-database.md) | `dev-db` source 변경의 정적 사전 검사와 DEV 지표 경보·중지 절차를 다룬다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 런북 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
