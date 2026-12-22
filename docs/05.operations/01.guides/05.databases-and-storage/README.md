---
title: "데이터베이스와 저장소 가이드"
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

# 데이터베이스와 저장소 가이드

## Responsibility

### Purpose

데이터베이스와 저장소의 정상 구성과 사용 전제를 이해하고 필요한 통제와 실행 절차로 연결한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0019-opensearch.md](0019-opensearch.md) | 2026-12-05 퇴역한 HOME 단일 노드 OpenSearch의 기록이다. 실행 중인 서비스가 아니다. |
| [0024-seaweedfs.md](0024-seaweedfs.md) | SeaweedFS는 S3 object store이며 퇴역한 Spec에서 MinIO를 대체했다. |
| [0028-management-database.md](0028-management-database.md) | management database는 인증, 워크플로, 도구를 위한 6개 서비스(PG 엔진·init·monitor provision·exporter, Valkey 엔진·exporter)로 구성된 HOME 의존성이다. |
| [0030-data-optimization-hardening.md](0030-data-optimization-hardening.md) | data tier 전반의 static hardening 제어(profile, persistence, secret, health, 리소스, 네트워크, 복구 소유권)가 무엇을 증명하는지 설명한다. |
| [0033-neo4j.md](0033-neo4j.md) | root에 include된 OPTIONAL 단일 Community `neo4j`(`graph` profile)의 route, Bolt 경계, secret, healthcheck를 설명한다. |
| [0076-redisinsight.md](0076-redisinsight.md) | RedisInsight는 `admin`과 `admin-data` 하위의 OPTIONAL admin UI이다. |
| [0100-development-database.md](0100-development-database.md) | 미래 외부 프로젝트용 선택형 개발 엔진 `dev-pg`·`dev-valkey`와 provision·지표 job의 경계를 설명한다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 가이드 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
