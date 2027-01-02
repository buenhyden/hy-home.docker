---
title: "Task Execution Maintenance"
version: "2.0.5"
type: "governance/workspace-maintenance-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-MNT-0004"
created: "2026-12-01"
---

# Task Execution Maintenance

## Purpose and Scope

사람(운영자)이 작업(Task)을 계획하고 실행하는 방법(완료 예측, 디스패치 계획의 작업 분해·의존성 그래프, 네이티브 서브에이전트 디스패치 `claim`/`settle`/`release`/`integrate`, 셸 디스패치, 리스, 통합, 취소 및 관리 실행 복구)을 정의합니다. 각 도구의 CLI와 출력 계약은 해당 스크립트에 남고, 에이전트의 디스패치 절차는 `.agents/governance/`에 있으며, 제어 평면 아키텍처는 [WS-AD-0005](../02.architecture/01.descriptions/0005-managed-execution-and-parallel-dispatch.md)에 기술됩니다.

## 대상 자산과 보존 기간(TTL)

### Prerequisites

포함 대상은 `scripts/operations/task_forecast.py`, `scripts/operations/work_dispatch.py`, `scripts/lib/ops/environment_admission.py`, `scripts/lib/ops/dispatch_process.py` 및 레이아웃 해석기(`scripts/lib/ops/memory_layout.py`)가 지정하는 저장소와 `$XDG_STATE_HOME/hy-home/dispatch/`입니다. 제외 대상은 제품 서비스와 승인·게이트·Task 인수입니다. 예측이나 디스패치 결과는 승인이 아니며 [approval boundaries](../04.quality/0001-approval-boundaries.md)가 계속 적용됩니다.

## 정기 점검 및 분석 절차

### Task forecasts

`scripts/operations/task_forecast.py`는 작업 시작 전에 P30·P50·P80 완료 소요 시간(분)을 기록하고, 종료 후 결과를 1회 기록하여 각 분위수(quantile)를 채점합니다. P30·P50·P80은 진행률이 아니라 각각 0.3, 0.5, 0.8 확률로 작업이 완료되는 소요 시간입니다. 예측에는 `--assumptions`(예상 차단 대기 포함)와 `--reference-class`가 필수이며, 저장소는 그 이전에 완료된 동일 유형·동일 시간 기준의 작업 수(`comparable_prior`)를 세어 20건 미만이면 `uncalibrated prior`로 표시합니다. 레코드는 레이아웃 해석기가 지정하는 런타임 `forecast` 저장소(전환 후 `.workspace-memory/runtime/forecast.sqlite3`)에 저장되며 Git과 백업에서 제외됩니다. 기본 시간 기준은 경과 시간(`elapsed`)이며 순수 작업 시간만 측정하려면 결과 기록 시 `--time-basis active`와 `--active-minutes`를 사용합니다.

```bash
python3 scripts/operations/task_forecast.py forecast TASK-REF --type ci-run --p30 10 --p50 15 --p80 25 --assumptions "one runner, no queue" --reference-class "hosted CI runs of this repository"
python3 scripts/operations/task_forecast.py observe TASK-REF --status completed --started-at 2026-11-18T10:00:00+09:00 --finished-at 2026-11-18T10:18:00+09:00
python3 scripts/operations/task_forecast.py score --type ci-run --time-basis elapsed
```

예측 변경은 새 리비전을 추가하며 기존 값을 수정하거나 덮어쓸(REPLACE) 수 없고, 이미 결과가 기록된 작업은 새 예측을 받지 않습니다. 이 보호는 SQL 편집만 차단하며 트리거 삭제나 저장소 파일 교체까지 막지는 못합니다. 분(minutes)은 유한수여야 하며 미래 종료 시각이나 경과 시간보다 긴 활성 시간은 거부됩니다. 결과 상태는 `completed`, `failed`, `cancelled`, `blocked`(권한·결정 대기로 종료) 중 하나이며 작업 시작 전 마지막 확정 리비전을 저장해 이를 기준으로 채점합니다(시작 이후 예측만 있는 결과는 거부). `score`는 분위수별 표본 크기, 실제 값이 예측 이하인 비율(coverage)과 95% Wilson 신뢰구간, pinball loss를 보고하며 실패·취소·차단 작업은 중도절단(censored) 표본으로, 결과 없는 예측은 `open`으로 분리 집계합니다. 작업 유형과 시간 기준 그룹별로 표시하되 경과·활성 혼합은 `mixed time bases`, 완료 표본 20건 미만은 `insufficient sample`, 작업 유형 혼합은 `pooled across types`로 표시하여 어느 것도 보정된 80% 보장으로 오독되지 않게 합니다. 예측 오류는 커밋을 차단하지 않으며 그룹별 과소·과대 추정은 `observe` 보고서에서 확인합니다. 예측은 계획 참고치일 뿐 마감일·승인·필수 검증 생략 사유가 아니며, 병렬 작업의 완료 분포는 개별 작업 P80의 단순 합이 아닙니다.

`plan WBS.json --concurrency N [--integration M]`은 작업 분해(WBS)를 시작 전에 시뮬레이션합니다. 각 유닛은 고유 P30/P50/P80 분, `depends_on`, 그리고 워커 슬롯을 점유하지 않고 지연만 유발하는 선택적 외부 `wait`(승인·러너 대기)을 가집니다. 고정 시드 몬테카를로 실행이 의존성 그래프 위 N개 슬롯에 준비된 유닛을 리스트 스케줄링하여 시뮬레이션 완료 시간의 분위수로 P30 <= P50 <= P80을 산출합니다. 출력에는 직렬 합, 유닛 P50 임계 경로, 가정, 비교 가능 표본(`--type`으로 읽기 전용 집계, 0이면 `cold_start`)이 함께 표시됩니다. `--record TASK-REF --type T`를 지정하면 실행 전 예측 리비전으로 고정되어 사후 결과와 비교되며 수정할 수 없습니다.

결과 기록에는 `--provider`(`claude`, `codex`, `antigravity`), `--provider-surface`, `--task-id`, `--parent-session`, `--native-child`, `--occurrence-id` 봉투 정보를 첨부할 수 있습니다. 동일 `occurrence_id`의 재전송은 기록된 결과를 반환(`duplicate: true`)하고 1회만 집계하며, 동일 ID로 다른 본문을 보내면 거부합니다. `--segments`는 재개된 시도 목록(각 `occurrence_id` 포함, 마지막 외 중단)을 기록하며 전체를 1개 표본으로 보아 활성 시간을 합산하고 사이 공백을 `interruption_minutes`로 보고합니다. `--phases`는 `queue`, `setup`, `check`, `post`, `hook_sync`, `cache_restore`, `cache_save`, `external_wait`별 초를 기록하며 `score`는 각 단계의 n과 중앙값을 표시하고 p95는 완료 작업 20건 이상일 때만 산출합니다. `observe` 결과는 동결된 P30/P50/P80, 사용 표본 수 및 실제 시간의 P80 이내 여부를 보고하며, 실패·취소·차단 결과는 실제 분이 없으므로 0분 완료로 집계되지 않습니다.

`score`는 저장소를 읽기 전용으로 엽니다: 없는 저장소는 생성하지 않고 빈 `cold_start` 점수를 반환하며, 다른 목적의 저장소는 수정 없이 거부합니다. 표본은 예측이 수락된 세대 안에서만 집계되므로 세대 전환(P17) 이후 새 세대는 0표본 `cold_start`로 시작하며 방법론과 중립 설정만 유지되고 이전 보정은 복원하지 않습니다.

### Parallel work dispatch

`scripts/operations/work_dispatch.py`는 JSON 계획의 작업 유닛을 실행합니다. 유닛은 셸 `command` 또는 `native` 유닛 중 하나이며 단일 계획에는 한 종류만 담깁니다. 둘 다 의존성, 소유 경로, 공유 자원(예: `port:5432`, `registry:writer`)을 명시하며, 네이티브 계획은 브리프의 `session`, `request_revision`, `brief_revision`도 함께 지정합니다. 외부 공급자 CLI 워커, API 키, 모델 SDK 또는 USD 예산은 관여하지 않습니다.

셸 유닛은 네트워크 없는 bubblewrap 격리 하의 독립 Git 워크트리에서 `command`를 실행하고 그 패치를 베이스 커밋에 통합합니다. 네이티브 유닛 `{"id": ..., "native": {"role": "<canonical role>", "provider": "<id>"}, "owned_paths": [...], "depends_on": [...], "timeout": seconds}`은 공유 작업 트리에서 부모 공급자 세션의 서브에이전트가 실행합니다. 디스패처가 호출 세션을 직접 관측할 수 없으므로 `provider`는 필수이며 부모와 동일한 공급자(`claude`, `codex`, `antigravity`, 계획당 1종)를 지정합니다. 디스패처는 3단계로만 중개합니다: `claim`은 메인 체크아웃의 워크스페이스 identity(`.worktrees/` 연결 워크트리에서도 가능)를 수락해 `workspace_id`와 세대를 기록하고, 유닛 소유 경로에 대해 브리프 `check ... dispatch`를 실행해 불허 시 실패시키며, 리스를 획득하고 자식용 봉투(유닛·역할·공급자·소유 경로·펜스·`workspace_id`·세대·브리프 식별자)를 출력합니다. `settle --child CHILD_ID [--outcome completed|failed|cancelled]`는 클레임의 워크스페이스·세대를 재수락한 뒤 변경 경로·HEAD·리스를 검증하고 리스를 해제하며 공급자·자식 ID·클레임/정산 시각·출력 다이제스트·적용된 검사를 기록합니다. `release`는 취소 처리하며 자식 프로세스 중지는 부모가 직접 수행합니다. `fenced` identity는 `WRITE_FENCED`, `maintenance`는 `STATE_DISALLOWED`, 더 새 세대는 `STALE_GENERATION`, 변경된 워크스페이스는 `WORKSPACE_MISMATCH`로 거부되며 거부된 정산은 유닛을 실행 중 상태로 둡니다. 자식이 무엇을 보고하든 모든 정산 검사가 실행됩니다: 변조된 `.git` 포인터, 이동한 HEAD, 소유 범위 외 변경 또는 소유 심볼릭 링크는 각 위반을 `violations`에 담아 `rejected` 및 비영(non-zero) 종료로 정산되며 `verification`에는 통과한 검사만 나열됩니다. 실패·취소된 자식은 `failed`/`cancelled`로 정산되고 절대 통합되지 않습니다.

`claim`은 작업 트리 외부의 절대 Git 및 공통 디렉터리를 기록하며, `settle`과 `integrate`는 자식이 덮어쓸 수 있는 `.git` 포인터 대신 이 경로로 Git을 실행합니다. 모든 Git 실행 전후에 Git 제어 파일들을 클레임 스냅샷과 대조해 변조 시 Git을 실행하지 않고 거부합니다. Git은 시스템·전역 설정과 replace object 없이 `core.fsmonitor=false`, `core.hooksPath=/dev/null`, `core.attributesFile=/dev/null`, `core.autocrlf=false`로 실행되며, HEAD는 트리 ID와 함께 기록되고 모든 추적 경로는 원시 바이트로도 대조됩니다; `filter.*.process|clean|smudge` 드라이버나 `include`/`includeIf` 항목은 `claim` 시점부터 거부됩니다. 변경 사항은 저장소 외부의 임시 인덱스로 HEAD와 비교하며 실제 인덱스의 항목과 플래그도 다이제스트에 포함되어 `assume-unchanged`나 `skip-worktree`로 은폐할 수 없습니다. 이미 정산된 형제 유닛의 경로는 출력 다이제스트가 그대로 유지될 때만 허용됩니다. `integrate`는 통합 검사 전후에 동일 게이트(제어 파일·HEAD·미정산 변경·출력 다이제스트)를 수행해 그사이 발생한 모든 경로·제어 변경을 실패 처리합니다. 네이티브 자식은 부모와 같은 OS 사용자로 실행되므로 이 검사는 권한 경계가 아니라 디스패치 판정 무결성을 보호하며(의도적 적대적 동일 사용자 자식은 범위 외), 우발적·부주의한 범위 이탈 쓰기를 차단합니다. 검증 토큰(`HY_HOME_VERIFY_TOKEN`)은 컷오버 제어용이므로 네이티브 작업에서는 `VERIFY_TOKEN_NOT_DELEGABLE`로 거부되고 봉투에 포함되지 않습니다. 자식 ID는 스크립트가 임의 생성하지 않고 공급자가 보고한 값만 사용합니다. 클레임 스냅샷은 변경·미추적·무시 파일의 인덱스 상태·권한 및 `.git` 항목, 공통 `config`·`info/exclude`·`info/attributes`·`hooks`, 워크트리 `HEAD`·`commondir`·`gitdir`·`config.worktree`·`info/sparse-checkout`을 포함하며, 변경은 해당 유닛 소유 경로·실행 중 형제 소유 경로·정산된 형제가 기록한 정확 경로 안에서만 허용되고 소유 심볼릭 링크는 거부됩니다. 무시되거나 중첩 저장소인 디렉터리 내부 변경은 소유 경로나 `.venv`·`venv`·`node_modules`·`__pycache__`가 아닌 한 보지 않습니다.

`integrate`는 이미 성공 통합된 계획을 거부하고 각 클레임 세대를 재수락하며 첫 클레임 이후 어떤 정산 유닛도 기록하지 않은 변경이 있으면 거부한 뒤, 부모 권한으로 계획의 검사들을 각 `integration_timeout` 내에 실행(초과 시 프로세스 그룹 종료)하고 `cancel`을 존중합니다. 네이티브 `timeout`(1~86400초, 기본 1800초)은 리스 수명입니다. 클레임 레코드와 리스는 자식이 수정할 수 없도록 작업 트리 외부 `$XDG_STATE_HOME/hy-home/dispatch/`에 저장되며 작업 트리 내부 상태 디렉터리는 거부됩니다. 계획 파일 다이제스트가 실행 식별자이므로 `claim`과 `integrate` 사이에 계획 파일을 변경할 수 없습니다. 유닛은 모든 의존성이 성공하고 소유 경로 및 공유 자원 리스를 모두 획득한 경우에만 시작하며, 각 리스는 증가하는 펜싱 세대를 가져 만료·탈취된 리스나 소유 경로 외부 변경(이름 변경 포함) 결과는 거부됩니다. 관리형 셸 워커가 종료되면 결과를 읽기 전에 소유 cgroup과 프로세스를 먼저 중지합니다. 실패한 유닛은 자신의 하위 의존 유닛만 차단하고, `cancel`은 실행 중 워커와 통합 검사를 중단하며 새 작업을 시작하지 않습니다. 모든 셸 유닛이 성공하면 패치를 베이스 커밋에 순차 적용하고 `integration_timeout`(기본 600초) 내에 통합 검사를 다시 실행하며, 개별 워커 성공이 통합 결과를 대체하지 못합니다. 일일 분석 실행은 완료 보고서 기준 30일 후 워커 로그·패치를, 90일 후 실행 폴더를 삭제합니다(`cleanup`용 프로세스 레코드가 남은 폴더는 유지). 결과 패치는 그전까지 실행 폴더에 보관되며 사람이나 통합 담당자가 SHA-256이 디스패처 출력 `sha256`과 일치함을 확인한 뒤 실제 브랜치에 적용합니다. 결과 파일은 권한이나 인수가 아닌 비신뢰 데이터로 취급합니다. 워크트리는 파일만 분리하며 선택된 관리형 셸 프로필이 환경 가이드에 명시된 자원·네임스페이스 제어를 추가합니다.

```bash
python3 scripts/operations/work_dispatch.py run PLAN.json
python3 scripts/operations/work_dispatch.py cancel
python3 scripts/operations/work_dispatch.py cleanup
python3 scripts/operations/work_dispatch.py claim PLAN.json UNIT
python3 scripts/operations/work_dispatch.py settle PLAN.json UNIT --child CHILD_ID --outcome completed
python3 scripts/operations/work_dispatch.py release PLAN.json UNIT
python3 scripts/operations/work_dispatch.py integrate PLAN.json
```

`run`, `cancel`, `cleanup`은 셸 유닛용이고, `claim`, `settle`, `release`, `integrate`는 네이티브 유닛용입니다.

네이티브 유닛은 부모 공급자 세션의 자식으로만 실행됩니다. Claude는 Agent 도구, Codex는 네이티브 서브에이전트를 사용하며(구독 종료 기간 중 Codex 네이티브 관측 보류), Antigravity(`antigravity`)는 저장소 어댑터([provider adapter](../../../.agents/providers/antigravity/provider.md))와 `.agents/agents/`에 렌더링된 역할을 갖추고 있어 부모가 새 컨텍스트에서 시작하는 자식에게 `invoke_subagent`로 클레임 봉투를 명시 전달합니다. 동시 중첩 Antigravity 자식 2개와 부모 통합은 본 호스트에서 미관측이므로 해당 런타임은 `NOT_RUN`으로 유지됩니다(정적 역할 파일은 런타임 관측이 아님). 모델 API·SDK·외부 모델 CLI를 통한 병렬 작업은 디스패치 경로가 아니므로 최상위 `provider`를 지정한 계획 유닛은 거부되며, 품질 도구 같은 일반 셸 `command`는 기존처럼 실행됩니다.

동일 요청의 작업 브랜치를 다른 세션이나 공급자에 인계할 때 수신자는 이미 부여된 해당 요청 승인 범위 안에서 새 브리프를 작성하며 이미 답변된 질문을 다시 묻지 않습니다([approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records)). 현재 브랜치·Task·현재 소유자를 기준으로 작업하며, 소스 참조가 더 이상 해석되지 않는 이전 커밋은 필수 입력이 아닙니다.

메모리·캡처·분석·예측·디스패치 리스 저장소는 쓰기 전에 읽기 전용 목적 검사를 통해 타 목적 DB를 거부합니다([shared memory](0003-shared-memory.md#providers-handoff-and-store-purpose)). 네이티브 클레임 레코드는 DB가 아니라 작업 트리 외부의 JSON 파일이며 워크스페이스·세대 바인딩은 위 수락 절차로 강제합니다.

셸 리스와 실행 레코드는 레이아웃 해석기가 지정하는 런타임 `dispatch` 폴더(전환 후 `.workspace-memory/runtime/dispatch/`, 이전 `.workspace-capture/dispatch/`)에 위치합니다. `cleanup`은 디스패처가 비정상 종료된 셸 실행의 워커를 중지하고 워크트리를 제거하며 소유 자원 부재가 확인된 뒤에만 경로 리스를 해제합니다; 네이티브 리스는 `settle`, `release` 또는 타임아웃으로 종료됩니다. 네이티브 실행 보고서는 네이티브 상태 디렉터리에 남아 `observe`가 읽습니다. 환경 예약은 자식/cgroup이 활성 또는 미상인 동안 계속 과금(charged) 상태로 유지됩니다. 병렬화 이득은 설정과 통합을 포함해 동일 계획의 단일 워커 실행 대비로 측정하며 표본 크기를 함께 명시합니다.

### Verification

`python3 scripts/operations/task_forecast.py score --type <type> --time-basis elapsed`와 디스패처 실행 보고서를 확인합니다; 통합 검사를 통과하기 전까지 결과는 비신뢰 데이터입니다. 이 가이드는 유지보수 명령을 직접 실행하지 않으며 런타임 또는 소유자 인수를 완료하지 않습니다.

#### Refresh Triggers

- 위 도구의 명령어, 저장소 경로, 한도 또는 종료 코드가 변경될 때
- Task 실행 도구 집합에 도구가 추가되거나 은퇴할 때

## 장애 복구 및 롤백 절차

### Managed execution recovery

런타임 라이브러리 [`environment_admission.py`](../../../scripts/lib/ops/environment_admission.py)와 [`dispatch_process.py`](../../../scripts/lib/ops/dispatch_process.py)는 이 가이드를 통해 유지보수되며 등록된 Compose/LAB/디스패치 진입점에서만 소비됩니다. 설정과 경계 의미는 [environment guide](../05.environment/0001-onboarding.md#managed-execution-and-shared-resource-admission)가 소유하며, 제품 한도와 서비스 수명주기는 제품 정책과 LAB 절차에 속합니다. 이 등록은 문서 소유권일 뿐 실행 권한 부여나 인수가 아닙니다.

수락(admission) 저장소는 디스패치 계획의 경로 리스나 LAB의 출처 원장과 분리되어 호스트 네임스페이스의 비공개 pending/live 소유권과 수치 예약을 보관합니다. 각 실행에는 기존 러너의 상태 확인·정리 진입점을 사용하며, 가용 용량을 확보할 목적으로 저장소를 삭제하거나 토큰을 강제 만료하지 않습니다. 재시도 전에 소스·데몬 식별자, 현재 소유권 및 활성 자원을 조정(reconcile)합니다. 알 수 없거나 접근 불가한 자원은 계속 점유(charged) 상태로 유지하고 누락된 관측이나 권한을 구체적으로 보고합니다.

관리형 워커는 영속 토큰과 안정적 프로세스 식별자로 게이팅되어 시작합니다. 취소·타임아웃 시 예약을 해제하기 전에 토큰 일치 cgroup과 네임스페이스를 먼저 중지합니다. 재사용된 PID, 만료된 프로세스 그룹, 불일치 LAB 토큰은 소유권이 아닙니다. 컨트롤러 중단 후에는 기존 복구 경로로 기록된 식별자와 소유 자원을 점검하고 부재가 확인된 경우에만 해제합니다. LAB 정리는 무관한 프로젝트와 영속 데이터를 보존하며, 전역 프룬이나 운영 루트 자동 해체는 복구 절차에 포함되지 않습니다.

루트 운영 기동 명령은 결과가 불확실할 때 복구 토큰을 출력합니다. 이 체크아웃에서 `python3 scripts/operations/compose-start.py recover --token <token>`을 실행합니다. 복구는 일치하는 컨트롤러 범위만 중지하며 실행 중인 선택 컨테이너 전부가 현재 라이브 인벤토리에서 확인된 뒤에만 예약을 해제합니다. 부분 기동은 해제되면서 누락·실패 서비스가 `incomplete_services`로 보고되며, 알 수 없는 컨트롤러나 미확인 실행 컨테이너가 있으면 예약이 유지됩니다. 토큰 출력 전 강제 종료된 기동은 `--token` 없이 `recover`를 실행해 프로세스가 종료된 소유 기동 클레임을 각각 조정합니다. 복구는 현재 루트 정의 대비 실행 중 컨테이너를 집계하므로, 서비스가 삭제·개명된 실행 중 선택 컨테이너는 측정할 수 없어 클레임이 유지됩니다; 정의를 복원해 복구한 뒤 편집을 다시 적용합니다. 복구는 운영 Compose 프로젝트를 절대 해체하지 않습니다.

이 라이브러리 변경 시 미러링된 동작 회귀 테스트와 실제 LAB/Compose/디스패치 소비자를 선택해 검증합니다. 임시 더미 환경은 수락·읽기/쓰기 경계·준비성·소유 정리를 증명할 수 있으나 제품 인증·영속성·백업·전체 서비스 헬스를 증명하지는 못합니다. 실제 명령, 범위 및 실패 처리는 현재 Task에 기록하고 완료된 소유 프로브는 삭제합니다. 영속 상태와 테스트는 유지합니다.

## 중단 조건(Stop Conditions)

- 실패한 유닛은 자신의 하위 의존 유닛만 차단하며, `cancel`은 실행 중 워커와 통합 검사를 중단하고 새 작업을 시작하지 않습니다([Parallel work dispatch](#parallel-work-dispatch)).
- `fenced` identity는 `WRITE_FENCED`, `maintenance`는 `STATE_DISALLOWED`, 더 새 세대는 `STALE_GENERATION`, 변경된 워크스페이스는 `WORKSPACE_MISMATCH`로 거부됩니다([Parallel work dispatch](#parallel-work-dispatch)).
- 가용 용량 확보를 위해 수락 저장소를 삭제하거나 토큰을 만료하지 않으며, 미상·접근 불가 자원은 계속 점유 상태로 두고 누락된 관측이나 권한을 구체적으로 보고합니다([Managed execution recovery](#managed-execution-recovery)).

## Related Documents

- [Harness maintenance](0001-harness-maintenance.md)
- [Managed execution and parallel dispatch architecture](../02.architecture/01.descriptions/0005-managed-execution-and-parallel-dispatch.md)
- [Environment onboarding](../05.environment/0001-onboarding.md)
- [Session observability maintenance](0002-session-observability.md)
- [Environment constraints](../../../.agents/governance/environment-constraints.md)
