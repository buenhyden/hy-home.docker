---
title: "Environment Onboarding"
version: "3.0.11"
type: "governance/workspace-environment-spec"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-ENV-0001"
created: "2026-11-19"
---

# Environment Onboarding

## Purpose and Scope

기여자가 본 워크스페이스 작업을 시작하기 전에 1회 준비해야 하는 환경과 준비 상태를 확인하는 최초 점검 절차를 안내합니다. 세부 설치 절차는 각 소유 문서([repository README](../../../README.md)의 Docker 호스트·`.env`·시크릿 배치, [scripts README](../../../scripts/README.md)의 검증 툴체인, [tests README](../../../tests/README.md)의 테스트 실행)가 유지하며 본 문서는 이들을 연결하고 환경 간 경계를 명시합니다.

## 지원 OS 및 툴체인 매트릭스

### Prerequisites

포함 대상: Git, Docker Engine, Docker Compose CLI 플러그인, Python 3 및 Bash가 설치된 Linux 로컬 개발 체크아웃. 제외 대상: 운영 호스트 서비스, 실제 시크릿 값, 공급자 계정, 호스팅 CI(로컬 실행으로 대체 불가).

이 활성 `ws-environment-spec` 문서는 로컬 설정 안내 경로만 소유하며 하네스 변경의 런타임 권한을 부여하지 않습니다. [approval boundaries](../04.quality/0001-approval-boundaries.md)가 항상 적용됩니다.

### Supported environment

| Need | Source of truth |
| --- | --- |
| Git, Docker Engine, Docker Compose CLI 플러그인, `.env.example` 기반 로컬 `.env`, `secrets/` 필수 파일 | [Repository README prerequisites](../../../README.md#prerequisites) |
| Python 및 Node.js 버전 | `.python-version`(uv) 및 `.nvmrc`(nvm) — 테스트가 `.github/workflows/ci-quality.yml`과 일치 검증 |
| Python 검증 의존성 | `scripts/requirements.txt`(해시 락 `scripts/requirements-controller.lock` 설치) |
| 선택 통합 테스트 | `tests/requirements-integration.txt` 및 Docker 데몬 |

### Python environment

해시 락 의존성을 전용 venv에 설치하고 스크립트·테스트 실행 전에 해당 venv의 `bin`을 `PATH` 최앞단에 배치합니다. 배포판 기본 Python 패키지는 구버전(예: `jsonschema` 4.10의 `referencing` 부재)일 수 있으므로 시스템 인터프리터에 직접 설치하지 마세요.

```bash
python3 -m venv .venv
.venv/bin/pip install --require-hashes -r scripts/requirements-controller.lock
export PATH="$PWD/.venv/bin:$PATH"
```

`.venv/`는 Git 무시 대상입니다. `run-ci-gate.py`는 `.github/workflows/ci-quality.yml`의 `python-version`과 일치하고 memfd sealing을 지원하는 빌드([actions/python-versions releases](https://github.com/actions/python-versions/releases)의 `linux-<Ubuntu version>-x64` 아카이브, SHA-256 검증 후 저장소 외부 압축 해제 및 `patchelf --set-rpath` 적용)를 요구합니다. `origin/main` 대비 변경이 없는 브랜치에서 `changed` 프로필이 아무것도 실행하지 않고 exit 0으로 종료하는 것은 PASS가 아닙니다.

### First checks

먼저 Git 훅과 push 가드를 설치한 뒤([local setup](../../../CONTRIBUTING.md#local-setup-and-verification)) 저장소 루트에서 아래 읽기 전용 점검을 실행합니다. 실행 중인 서비스는 변경하지 않습니다.

```bash
bash scripts/validation/validate-docker-compose.sh --preflight
python3 scripts/validation/run-ci-gate.py --profile changed --explain
PYTHONPATH=. python3 -m unittest tests.lib.test_surface_ownership
```

preflight는 `.env`·필수 시크릿/인증서·디렉터리·외부 네트워크 존재만 확인하며 생성하지 않습니다. 로컬 결과는 로컬 증거일 뿐이며 후보 수용은 PR 호스팅 CI가 소유합니다.

## AI Agent 샌드박스 및 권한 경계

### Environment boundaries

- 워크트리, HOME 운영 체크아웃, LAB 토폴로지는 서로 다른 환경이므로 한 환경의 결과가 다른 환경의 증거가 되지 않습니다.
- 로컬 에이전트 도구는 [harness maintenance](../06.maintenance/0001-harness-maintenance.md)([shared memory](../06.maintenance/0003-shared-memory.md), [session observability](../06.maintenance/0002-session-observability.md), [task execution](../06.maintenance/0004-task-execution.md)) 절차로 유지보수합니다.
- 시크릿 값은 체크아웃·로그·증거에 절대 복사하지 않으며 경로와 식별자만 기록합니다.
- 브랜치·워크트리는 소스 상태만 격리할 뿐 파일시스템·네트워크·Docker 샌드박스를 제공하지 않습니다.
- 런타임 준비도는 실제 실행으로만 증명합니다. 로컬 격리 준비도 레인은 합성 입력으로 정확한 서비스 집합만 기동·정리하며([validation routing](../04.quality/0004-validation-routing.md#observed-cost-and-readiness-lanes)) 전체 스택을 기동하지 않습니다.

### Independent review environment

리뷰 대상 선정과 결과 재사용은 [review risk standard](../04.quality/0002-quality-standards.md#11-review-risk)와 [review procedure](../../../.agents/governance/workflows.md#review-risk)를 따릅니다. 네이티브 문법은 [Codex adapter](../../../.codex/provider.md), [Claude adapter](../../../.claude/provider.md), [Antigravity adapter](../../../.agents/providers/antigravity/provider.md)에 있으며 생성된 역할 이름만으로 실행 경계가 강제되지 않습니다.

소유된 일회용 소스 스냅샷에 선택된 추적 소스·실제 diff·지배 요구사항·관련 검사만 배치하고 실제 시크릿 파일·자격 증명·개인 트랜스크립트·Docker 소켓·프로덕션 엔드포인트는 제외합니다. 대표 관찰 한도는 최대 600초·실제 워커 2개(공급자 순차 관찰)이며 CI·Git 이벤트마다 모델 프로브를 실행하지 않습니다. 관찰 완료 후 판정과 권한 이벤트를 현재 Task에 남기고 소유 스냅샷과 임시 출력물을 정리합니다.

## 러너(Runner) 및 시크릿 경계

### Managed execution and shared resource admission

등록된 Compose/LAB 및 디스패처 진입점은 `scripts/lib/ops/environment_admission.py`가 구현하는 비공개 호스트 승인(admission)을 공유하며 운영·복구는 [task execution guide](../06.maintenance/0004-task-execution.md#managed-execution-recovery)가 소유합니다. 워크스페이스 식별자는 실제 Git 공통 디렉터리에서 해석하고 호스트 승인 상태는 `~/.hy-home-execution/`에 보관하여 독립 클론 간 CPU·메모리·디스크 예약을 공유합니다.

작업 전 소유 토큰과 대기 예약을 원자적으로 기록하며 서비스 기동에는 의존성 폐포(dependency closure)를 사용합니다. 디스크 승인은 선언된 실행 추정치와 파일시스템 가용량(10% 예비율 적용)을 확인하며 데이터 누락 시 기동을 거부합니다. 일반 셸 워커는 토큰 명명 systemd 사용자 cgroup(`/usr/bin/systemd-run --user`)과 Bubblewrap(`/usr/bin/bwrap`) 파일시스템·네트워크 경계를 사용해 운영 홈 데이터·Docker 소켓·임의 네트워크 접근을 차단합니다(대표 프로필: 최대 워커 2개, 각 1 CPU / 512 MiB 메모리 / 256 MiB 스크래치 / 최대 600초). 필수 제어 도구 누락 시 무제한 자식으로 폴백하지 않고 실행을 거부합니다.

중단·만료·실패 레코드는 리소스 해제 확인 전까지 점유 상태를 유지하며, 정리는 일치하는 토큰과 안정적 프로세스/컨테이너 소유권 확인을 요구합니다.

## 미지원·미관측 경계

### Provider sessions and host capability

각 공급자는 소유자의 현재 구독 세션으로 실행되며 저장소는 공급자 자격 증명을 저장하지 않습니다. 실제 호스트와 설치된 공급자가 제공하는 기능만 관찰해 기록합니다.

| Provider | Current state |
| --- | --- |
| Claude | 작성된 [Claude adapter](../../../.claude/provider.md); 기록된 범위에서 읽기 전용 리뷰 경로 관찰 완료 |
| Codex | 작성된 [Codex adapter](../../../.codex/provider.md) 및 설정 유지; 구독 종료(2026-12-13)로 신규 네이티브 관찰 유예 |
| Antigravity | 작성된 [Antigravity adapter](../../../.agents/providers/antigravity/provider.md); 공급자 ID `antigravity`(`agy` 설치, `~/.gemini/antigravity`), Gemini CLI 및 모델명과 무관. 훅 실행·세션 캡처·역할 탐색 관찰 완료([capability matrix](../../../.agents/governance/provider-capability-matrix.md)); 미관찰 동작은 제한 관찰 전까지 미확인 유지 |

제한 셸 워커는 `/usr/bin/systemd-run --user` cgroup과 `/usr/bin/bwrap`을 요구하며 둘 중 하나라도 없으면 실행을 거부합니다([task execution](../06.maintenance/0004-task-execution.md)).

### Verification

#### Provenance

2026-11-19 은퇴한 Spec Task가 저장소·스크립트·테스트 README를 바탕으로 최초 작성했으며(당시 시스템 `python3`의 `referencing` 누락으로 9개 테스트 실패, 해시 락 venv 적용 후 통과), 현재는 본 가이드가 절차의 정본입니다.

#### Refresh Triggers

- 소유 README에서 전제 조건, 락 파일 또는 최초 점검 명령이 변경될 때
- 새로운 환경 계층이 추가될 때

## Related Documents

- [Harness maintenance](../06.maintenance/0001-harness-maintenance.md)
- [Shared memory maintenance](../06.maintenance/0003-shared-memory.md)
- [Task execution maintenance](../06.maintenance/0004-task-execution.md)
- [Managed execution and parallel dispatch architecture](../02.architecture/01.descriptions/0005-managed-execution-and-parallel-dispatch.md)
- [Infrastructure, Compose and supply-chain architecture](../02.architecture/01.descriptions/0006-infrastructure-compose-and-supply-chain.md)
- [Implemented Docker platform architecture](../02.architecture/01.descriptions/0007-implemented-docker-platform-architecture.md)
- [Repository README](../../../README.md)
- [Scripts README](../../../scripts/README.md)
- [Tests README](../../../tests/README.md)
