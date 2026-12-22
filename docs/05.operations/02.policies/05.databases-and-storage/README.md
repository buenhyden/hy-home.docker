---
title: "데이터베이스와 저장소 정책"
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

# 데이터베이스와 저장소 정책

## Responsibility

### Purpose

데이터베이스와 저장소의 적용 범위의 필수 통제, 승인, 예외와 검토 기준을 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0019-opensearch.md](0019-opensearch.md) | 2026-12-05 퇴역한 HOME 단일 노드 OpenSearch의 기록이다. 실행 중인 서비스가 아니다. |
| [0024-seaweedfs.md](0024-seaweedfs.md) | 이 정책은 현재 소스 구성을 데이터 보호, 보안, 리소스, 생명주기와 독립적으로 검증 가능한 운영 통제에 묶는다. |
| [0028-management-database.md](0028-management-database.md) | 이 정책은 현재 소스 구성을 데이터 보호, 보안, 리소스, 생명주기와 독립적으로 검증 가능한 운영 통제에 묶는다. |
| [0030-data-optimization-hardening.md](0030-data-optimization-hardening.md) | 이 정책은 현재 소스 구성을 데이터 보호, 보안, 리소스, 생명주기와 독립적으로 검증 가능한 운영 통제에 묶는다. |
| [0033-neo4j.md](0033-neo4j.md) | 이 정책은 root-active `OPTIONAL` Neo4j 운영 기준을 정의한다. |
| [0076-redisinsight.md](0076-redisinsight.md) | RedisInsight는 OPTIONAL 자격 증명 보유 관리자 클라이언트다. Gateway 접근은 각 대상 데이터베이스에 대한 최소 권한 부여를 대체하지 않는다. |
| [0100-development-database.md](0100-development-database.md) | `dev-pg`·`dev-valkey`의 관리 데이터 분리, 최소 권한 provision, 승인 전 실행 금지 경계를 정한다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 정책 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
