---
title: "Harness Maintenance"
version: "3.0.10"
type: "governance/workspace-maintenance-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-03"
artifact_id: "WS-MNT-0001"
created: "2026-11-19"
---

# Harness Maintenance

## Purpose and Scope

워크스페이스의 로컬 에이전트 도구를 유지보수하기 위한 진입점 문서입니다. 유지보수 담당자를 각 영역별 가이드로 안내하고, 작업 종료 정리(end-of-work cleanup)와 장애 분기 규칙을 유지하며, 각 도구의 CLI 옵션과 출력 계약은 해당 스크립트에 둡니다. 에이전트가 이 도구들을 사용하는 절차는 `.agents/governance/`에 있으며, 제품 백업 및 복구 절차는 [RUN-0021](../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)에 유지됩니다.

## 대상 자산과 보존 기간(TTL)

### Prerequisites

포함 대상은 `.workspace-memory/` 하위의 로컬 저장소와 세 영역별 가이드가 명시하는 도구들입니다. 제외 대상은 제품 서비스, 백업(RUN-0021이 기록하듯 공유 메모리 저장소는 백업에서 제외됨), 그리고 승인·게이트·Task 인수 판정입니다. 여기의 어떤 저장소도 승인이나 인수의 증거가 아닙니다.

이 활성 `ws-maintenance-guide` 문서와 세 영역별 가이드는 자신을 지정하는 매니페스트 항목의 등록된 문서 소유자입니다. 세션 캡처는 에이전트 정책 소유권을 유지합니다. 이러한 등록은 해당 도구의 실행 권한을 부여하거나 인수하는 것이 아니며, [approval boundaries](../04.quality/0001-approval-boundaries.md)가 계속 적용됩니다.

### End-of-work cleanup

Task나 실행이 종료되면 영구 소유자 외부에 생성한 산출물을 목록화합니다: 프로브(probes), 일회성 테스트·스크립트, 덤프, 트레이스, 복사된 픽스처, `.workspace-tmp/` 하위의 임시 요청 작업물([DOCUMENTATION-PROTOCOL-R266](../03.process/0003-documentation-protocol.md#document-retention-and-retirement)), 그리고 남아 있을 수 있는 레거시 무시 경로 `_workspace/repo-support/<task>/` 출력이 해당합니다. 각 항목에 대해 소유자, 여전히 읽는 소비자, 종료 조건을 기록합니다(ENVIRONMENT-CONSTRAINTS R169-R172). 지속되어야 할 결론은 먼저 정본(canonical) 소유자로 옮긴 뒤, `.workspace-tmp/` 디렉터리 자체를 포함해 제거(`sh scripts/harness/packs/posix-shell/clean-workspace-tmp.sh`)하고 해당 Task가 소유하며 아무도 읽지 않는 산출물만 삭제합니다. `.workspace-memory/`, `.workspace-sessions/`, 예약된 유닛, 현행 회귀 테스트, LAB 데이터 및 다른 Task의 자료는 보존하며, 디스패치 실행 폴더는 자체 스케줄에 따라 만료됩니다. 정확한 경로만 삭제하고 심볼릭 링크나 마운트 외부를 따라가지 않으며 호스트 전체 프룬을 수행하지 않습니다. 장애 복구용으로 유지하거나 후속 단계가 읽는 입력 패키지는 소유자, 작업 재개 시점, 삭제 조건을 명시합니다. `git ls-files _workspace/` 결과가 0건이고 `.workspace-tmp/`가 존재하지 않음을 확인합니다.

## 정기 점검 및 분석 절차

### Maintenance areas

각 영역은 하나의 가이드를 가지며, 이 문서는 진입점, 작업 종료 정리, 장애 분기만 담당합니다.

- 공유 에이전트 메모리 저장소, 용량 원장(capacity ledger), 선택적 조회, 베이스라인 및 삭제: [shared memory maintenance](0003-shared-memory.md).
- 세션 캡처, 마스킹(redaction), 보존 기간, 정기 분석, 후보 만료, 실행 로그, 개선 후보 및 observe 보고서: [session observability maintenance](0002-session-observability.md).
- Task 예측(forecasts), 작업 분해(WBS), 네이티브·셸 디스패치, 리스(leases), 통합, 취소 및 관리 실행 복구: [task execution maintenance](0004-task-execution.md).

각 스크립트의 절차와 매니페스트 권한은 아래 명시된 가이드에 귀속됩니다.

| Script | Procedure |
| --- | --- |
| `scripts/operations/agent_memory.py`, `scripts/lib/ops/memory_cli.py`, `scripts/lib/ops/memory_capacity.py` | [shared memory maintenance](0003-shared-memory.md) |
| `scripts/operations/session_analysis.py`, `scripts/operations/observe.py` | [session observability maintenance](0002-session-observability.md) |
| `scripts/operations/task_forecast.py`, `scripts/operations/work_dispatch.py`, `scripts/lib/ops/dispatch_process.py`, `scripts/lib/ops/environment_admission.py`, `scripts/operations/worktree-bootstrap.sh` | [task execution maintenance](0004-task-execution.md) |
| `scripts/harness/packs/posix-shell/clean-workspace-tmp.sh`, `scripts/lib/harness/workspace_scratch.py`, `scripts/lib/harness/sandbox_runner.py`, `scripts/lib/harness/workspace_sessions.py`, `scripts/lib/harness/deep_guards.py` | [End-of-work cleanup](#end-of-work-cleanup) |

### 4계층 AI Agent 샌드박스 및 런타임 복구

- **4계층 샌드박스(`sandbox_runner.py`)**: ① 활성 `.worktrees/<id>` 및 허용 런타임 경로 외 쓰기·`.env`/시크릿 경로 차단, ② Secret-Blind 환경변수 화이트리스트 및 외부 송신 허용 목록, ③ 호스트 `/usr/bin/bwrap` 주문형 무네트워크 실행기 및 `.claude/settings.json`·`.codex/config.toml` 네이티브 샌드박스 설정, ④ `verify-fast.sh` 내 `sandbox:check` 양성·음성 셀프 테스트로 구성합니다.
- **세션 런타임 및 크래시 복구(`workspace_sessions.py`, `worktree-bootstrap.sh`)**: 모든 `.worktrees/<id>`는 `git rev-parse --git-common-dir`로 최상위 `.workspace-memory/` 및 `.workspace-sessions/`에 단일 바인딩하며, 부트스트랩 및 세션 시작 시 죽은 PID 잠금·만료 TTL 잠금·고아 `.workspace-tmp/`를 자동 회수합니다.
- **심층 하네스 가드(`deep_guards.py`)**: 루트 영구 폴더 `README.md` 드리프트 검사, 루트 폴더 화이트리스트 감사(`.agent-work/` `POL-0085-R108` 보존), 15건 Golden Eval 카나리 실행, 구조화 독립 검수 계약(`VERDICT`/`VIOLATIONS`/`ACTIONABLE_FIXES`), `template-manifest.json` 3-Way 해시 검증을 제공합니다.

워크스페이스 템플릿 개선 사항의 주간 보고는 유지보수 영역이 아닙니다. 해당 절차는 [template-feedback skill](../../../.agents/skills/template-feedback/SKILL.md)이 소유하며, 보고 시점이 되면 세션 시작 시 이를 안내합니다.

### Verification

#### Provenance

메모리, 캡처, 분석, 예측, 디스패치 및 observe 절차는 2026-11-19에 RUN-0021에서 이 가이드로 이동했으며, 2026-12-01에 명령어·제한·종료 코드를 변경하지 않고 위의 세 영역별 가이드로 분리되었습니다. RUN-0021은 제품 백업·복구와 공유 메모리의 백업 제외 규칙을 유지합니다. 이 가이드는 유지보수 명령을 직접 실행하지 않으며, 남아 있는 런타임 또는 소유자 인수를 완료하지 않습니다.

#### Refresh Triggers

- 영역별 가이드가 추가·은퇴·이름 변경될 때
- 작업 종료 정리 또는 장애 분기 절차가 변경될 때
- 공유 메모리의 백업 제외 규칙이 변경될 때

## 장애 복구 및 롤백 절차

장애는 해당 영역의 가이드에서 해결합니다. 백업 장애는 RUN-0021로, 메모리 장애는 공유 메모리 유지보수 가이드로, 캡처·분석·observe 장애는 세션 관측성 유지보수 가이드로, 예측·디스패치·수락(admission) 장애는 Task 실행 유지보수 가이드로 라우팅합니다. 이러한 장애는 단독으로 커밋·푸시나 다른 작업을 차단하지 않으며, 어떤 저장소도 승인이나 인수의 증거가 아닙니다.

## 중단 조건(Stop Conditions)

없음: 이 진입점 문서는 자체 중단 조건을 두지 않으며, 각 영역별 가이드가 고유한 중단 조건을 보유합니다. 장애는 해당 영역의 가이드에서 해결합니다([Failure branches](#장애-복구-및-롤백-절차)).

## Related Documents

- [Shared memory maintenance](0003-shared-memory.md)
- [Session observability maintenance](0002-session-observability.md)
- [Task execution maintenance](0004-task-execution.md)
- [Shared memory and session observability architecture](../02.architecture/01.descriptions/0004-shared-memory-and-session-observability.md)
- [Managed execution and parallel dispatch architecture](../02.architecture/01.descriptions/0005-managed-execution-and-parallel-dispatch.md)
- [Environment onboarding](../05.environment/0001-onboarding.md)
- [RUN-0021 Backup and Restore](../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)
- [Environment constraints](../../../.agents/governance/environment-constraints.md)
- [Scripts README](../../../scripts/README.md)
