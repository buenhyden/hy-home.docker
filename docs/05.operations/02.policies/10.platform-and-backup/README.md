---
title: "플랫폼과 백업 정책"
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

# 플랫폼과 백업 정책

## Responsibility

### Purpose

플랫폼과 백업의 적용 범위의 필수 통제, 승인, 예외와 검토 기준을 확인한다.

### Excluded Responsibilities

실행 권한, 비밀값 원문, 새로운 서비스와 빈 분류 문서는 포함하지 않는다.

## Current Contents

### Paths

| Path | Purpose |
| --- | --- |
| [0021-backup-and-restore.md](0021-backup-and-restore.md) | 이 policy는 현재 source configuration을 data protection, security, resource, lifecycle, 독립적으로 검증 가능한 operator control에 묶는다. 이 policy는 보존되는 모든 HOM |
| [0060-iac-deployment.md](0060-iac-deployment.md) | 이 정책은 `09-platform-ops`의 OpenTofu CLI helper를 이용한 IaC 변경의 승인, state, secret, evidence 기준을 정의한다. |
| [0063-tooling-optimization-hardening.md](0063-tooling-optimization-hardening.md) | 이 문서는 `09-platform-ops`·`11-quality`의 최적화/하드닝 운영 정책을 정의한다. 관리 경로 보안, 네트워크 경계, 테스트 도구 안정성, 카탈로그 확장 승인 게이트를 통제한다. |
| [0065-registry.md](0065-registry.md) | Registry는 `HOME` 아티팩트 저장소다. 현재 추적 중인 엔드포인트는 네이티브 TLS/인증을 갖추지 않았으므로 명시적으로 격리된 신뢰 네트워크에서만 서비스할 수 있다. |
| [0074-laboratory-optimization-hardening.md](0074-laboratory-optimization-hardening.md) | 이 문서는 여러 tier의 관리·실험 기능 최적화/하드닝 운영 정책을 정의한다. 관리 UI 보안 경계, 실험성 서비스 운영 통제, 카탈로그 확장 승인 게이트를 명문화한다. |
| [0082-opentofu.md](0082-opentofu.md) | OpenTofu는 명시적인 `iac` job이다. 정적 선택과 검증은 provider 계정을 읽거나 원격 인프라를 변경할 권한을 결코 뜻하지 않는다. |
| [0083-renovate.md](0083-renovate.md) | Renovate는 원격 저장소 쓰기 권한을 가지며 명시적으로 선택하는 `dependency-update` job이다. HOME이나 일반 도구 기동에는 절대 포함되지 않는다. |
| [0086-dependency-version-management.md](0086-dependency-version-management.md) | 인프라 버전 변경은 하나의 HOME/DEV 호스트에서 검토 가능하고 재현 가능해야 한다. 버전 업데이트가 배포나 데이터 마이그레이션을 승인하지는 않는다. |
| [0096-k8s-integration.md](0096-k8s-integration.md) | hy-home.k8s 클러스터는 host 주소상의 고정된 엔드포인트 집합과 두 개의 OpenBao 인증 경로를 사용한다. 이 정책은 그 집합과 인증 방식, 두 저장소 사이를 오가는 자격 증명의 처리 방식을 고정한다. |
| [0102-host-storage-placement.md](0102-host-storage-placement.md) | 이 정책은 개인 PC 호스트에서 Docker·containerd 저장소와 서비스 데이터를 SSD와 HDD 중 어디에 둘지, 그리고 저장소를 SSD로 옮기는 조건을 정한다. |

### Owners

작성·검토 책임은 `@buenhyden`에게 있다. 같은 통제나 절차의 정본을 복제하지 않는다.

## Usage

### Entry Points

- [상위 정책 분류](../README.md)
- [운영 문서](../../README.md)

### Checks

문서의 추가·이동·삭제 절차와 수명주기는 [상위 분류](../README.md#checks)를 따른다.
