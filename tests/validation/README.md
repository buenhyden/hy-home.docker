---
title: "Validation Contract Tests"
version: "2.0.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2026-09-27"
---

# tests/validation

## Purpose

### Audience

- Developers
- QA Engineers

### Outcome

#### Project Role

이 트리는 검증기와 entrypoint의 동작을 소유합니다. CLI 파싱, 렌더링, 실행
context 라우팅, 여러 검사를 묶는 gate 실행이 여기에 해당합니다. 개별
library의 단위 테스트는 짝이 되는 `tests/lib/<domain>/`에 둡니다.

#### Boundaries

- 포함: `scripts/validation/`과 `scripts/operations/` entrypoint의 동작,
  gate 계획과 실행 context, 여러 계약을 함께 확인하는 테스트.
- 제외: 단일 library 모듈의 내부 동작 테스트.

## Getting Started

### Prerequisites

Python 3와 [scripts/README.md](../../scripts/README.md)의 hash lock(`requirements-controller.lock`)을 설치한 venv가 필요합니다. `tests/validation/test_mng_pg_init_sql.py` opt-in 통합 테스트에는 Docker daemon과 `tests/requirements-integration.txt`의 의존성이 추가로 필요합니다.

### First Use

1. 새 entrypoint나 gate 동작을 바꾸면 이 트리에 실패하는 테스트를 먼저
   추가합니다.
2. 픽스처는 테스트 안에서 필요한 최소 입력만 만들어 씁니다.
3. 실행은 `python3 -m unittest discover -s tests/validation -t . -p 'test_*.py'`
   로 합니다.

P02의 `test_secret_catalog_contract.py`는 발급 ID 전체와 공개 참조 표의 일치, 닫힌 스키마 및 실제 운영 상태를 주장하지 않는 준비 계약을 검증합니다.
`test_smtp_lock_inheritance.py`는 synthetic parent-death 경계에서 SMTP held-lock descriptor를 검증하며, P2 lock 수정의 통과 증거는 helper patch가 확정된 뒤 별도로 기록합니다.

P03의 `test_port_contract.py`는 CLI·schema·공개 root closure와 합성 입력의 허용·거부 경계를 검증합니다.

P04의 `test_opsflow_airflow_contract.py`는 paused DAG·격리 workload override와
합성 task 경계를 검증합니다. 실제 이미지 import·게시·복구 결과는 포함하지 않습니다.

P06의 `test_openbao_consumer_migration_contract.py`는 bounded 공개 stdin CLI와
닫힌 synthetic schema를 검증합니다. 비밀값 이관·삭제·회전 결과는 포함하지 않습니다.

P07의 `test_root_resource_contract.py`는 공개 schema·합성 fixture·평가기 CLI의
허용·거부 경계를 검증합니다. 실제 측정과 자원·권한 변경의 수용은 별도입니다.

## Repository Map

### Current Paths

#### Directories

직접 구성원은 `test_*.py` 테스트 모듈과 테스트 전용 지원 모듈입니다.
`lifecycle/` 하위 디렉터리는 문서 수명주기 CLI의 테스트를 담습니다. 각
테스트가 검증하는 스크립트는 [Script Manifest](../../scripts/manifest.yaml)의
`tests` 항목이 소유합니다.

#### Canonical Entry Points

개별 library의 단위 테스트는 [tests/lib](../lib/README.md)가 소유합니다.

### Owners

이 문서의 유지 책임은 frontmatter의 `owner`인 `@buenhyden`에게 있습니다.

## Support

### Help

이 문서는 별도의 문의·이슈 보고 경로를 기록하지 않습니다.

### Related Documentation

- [Test Surface](../README.md)
- [Library tests](../lib/README.md)
