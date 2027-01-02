---
title: "Shared Memory Maintenance"
version: "2.0.6"
type: "governance/workspace-maintenance-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-MNT-0003"
created: "2026-12-01"
---

# Shared Memory Maintenance

## Purpose and Scope

사람(운영자)이 공유 에이전트 메모리 저장소를 도입·조회·유지보수하는 방법(용량 원장, 선택적 조회, 레코드 의미, 베이스라인 및 선택적 삭제)을 정의합니다. CLI와 출력 계약은 `scripts/operations/agent_memory.py`에 있으며, 한도와 에이전트 규칙은 [environment constraints](../../../.agents/governance/environment-constraints.md#5-shared-agent-memory)에 있습니다. 단일 저장소 채택 결정은 [WS-ADR-0006](../02.architecture/02.decisions/0006-shared-agent-memory-store.md)에, 전반적인 메모리·관측성 아키텍처는 [WS-AD-0004](../02.architecture/01.descriptions/0004-shared-memory-and-session-observability.md)에 기술됩니다.

## 대상 자산과 보존 기간(TTL)

### Prerequisites

포함 대상은 `scripts/operations/agent_memory.py`, `scripts/lib/ops/memory_cli.py`, `scripts/lib/ops/memory_capacity.py` 및 `.workspace-memory/` 하위 저장소입니다. 제외 대상은 제품 백업(RUN-0021에 따라 공유 메모리 저장소는 백업 제외)과 승인·게이트·Task 인수입니다. 여기의 어떤 저장소도 승인이나 인수의 증거가 아니며 [approval boundaries](../04.quality/0001-approval-boundaries.md)가 계속 적용됩니다.

### Shared agent memory store

진입점은 `scripts/operations/agent_memory.py`입니다. `scripts/lib/ops/memory_cli.py`가 명령을 해석하고 `scripts/lib/ops/memory_capacity.py`가 용량 원장과 요청 레코드를 관리합니다. 공유 메모리는 백업되지 않으므로 이 가이드는 원장 도입과 조회만 다룹니다.

#### Capacity and first adoption

메모리 데이터베이스는 스키마 3과 본문별·DB별 한도를 유지하며, 별도의 `.workspace-memory/runtime/capacity.sqlite3` 및 `capacity.lock`이 1 GiB 논리 할당량을 관리합니다. 원장은 자기 자신과 메모리 DB·저널을 합산하며 백업 사본이나 스냅샷은 계산하지 않습니다. 이는 파일시스템 하드 쿼터가 아닙니다.

최초 사용 시 또는 이전 백업이 남긴 할당을 정리할 때는 모든 워크트리와 공급자의 쓰기를 일시 중지한 뒤 아래 명령을 실행합니다. 두 명령 모두 Docker나 Restic을 호출하지 않고 원장만 갱신합니다.

```bash
python3 scripts/operations/agent_memory.py capacity status
python3 scripts/operations/agent_memory.py capacity reconcile
```

`status`는 기존 원장을 읽기 전용으로 열며 데이터베이스·스키마·권한을 생성하거나 복구하지 않습니다. `reconcile` 이후에는 `inventory_state`가 `complete`이고 `legacy_allocations`가 `0`이 됩니다. 손상된 원장은 초기화를 위해 메모리를 삭제하지 않고 종료 코드 4로 신규 쓰기를 보류합니다. 동일 `request_key`의 동일 입력은 중복 실행되지 않으며, 결과를 알 수 없는 예약은 시간 경과로 해제되지 않고 계속 집계됩니다.

#### Providers, handoff and store purpose

모든 공급자는 이 CLI를 통해서만 메모리를 읽고 쓰며, CLI는 실제 Git 공통 디렉터리로부터 메인 체크아웃 하위의 단일 저장소를 해석하므로 연결된 워크트리들이 이를 공유합니다. 다른 저장소의 CLI 호출이나 메인 체크아웃 누락은 거부됩니다(`MEMORY_UNAVAILABLE`). 현재 Claude와 Codex가 사용하며, Codex 네이티브 관측은 구독 종료 기간 중 보류되어 있고 Antigravity의 읽기·쓰기는 아직 관측되지 않았습니다. 다른 공급자나 워크트리로 인계된 작업 브랜치는 소스 핀이 해당 워크트리 바이트와 일치하는 레코드만 읽으므로, 인계 시 미검토 후보가 `current`로 승계되거나 두 번째 저장소가 필요해지지 않습니다. 핀은 커밋이 아니라 현재 소유자 경로와 다이제스트를 지정하므로 히스토리 리셋만으로 일치하는 레코드가 `current`에서 탈락하지 않습니다.

어떤 pragma, 스키마 변경, 쓰기보다 먼저 메모리·캡처·분석 저장소는 기존 DB를 읽기 전용으로 열어 다른 목적의 테이블이 있으면 바이트 단위로 건드리지 않고 `STORE_PURPOSE_MISMATCH`로 거부합니다(캡처 저장소는 다른 워크스페이스의 이벤트도 거부). 예측·디스패치 리스·용량 저장소도 chmod·pragma·스키마 변경·마이그레이션·쓰기 전에 동일한 읽기 전용 게이트(`scripts/lib/ops/store_identity.py`)를 거칩니다: 경로는 정본이어야 하고 파일은 하드링크가 1개인 개인 일반 파일이어야 하며(`STORE_PATH_ALIAS`, `STORE_UNSAFE_FILE`), 자체 테이블만 보유하고 `store_meta`가 자신의 목적·워크스페이스 디렉터리·지원 스키마를 명시해야 합니다(`STORE_PURPOSE_MISMATCH`, `STORE_WORKSPACE_MISMATCH`, `STORE_UNSUPPORTED_SCHEMA`). 없는 저장소는 생성되고, 자체 테이블만 있는 미스탬프 저장소는 소유권 확인 후 스탬프가 기록됩니다. 한 디렉터리 내 서로 다른 저장소 공존은 허용됩니다. hot journal이 남은 저장소는 롤백을 위해 읽기-쓰기로 바로 열지 않으며(`STORE_RECOVERY_REQUIRED`), 쓰기 주체를 중지한 뒤 `python3 scripts/lib/ops/store_identity.py recover --store forecast|lease|capacity --path <store>`를 실행해 개인 사본에서 롤백·게이트 검증 후 원본이 그동안 변하지 않은 경우에만 교체합니다(외부 파일은 변경 없이 거부). Wiki 등 제품 데이터베이스는 메모리 저장소가 아니며 그 환경·마운트·스키마 권한·보존은 이 가이드가 아니라 해당 제품 소유자에게 속합니다.

### Record meaning, baselines and selective deletion

레코드는 계층(tier)과 별개인 `--kind`(`session-context`, `decision`, `experience`), 저장소 베이스라인, `--observed-at`, 선택적 `--valid-from`·`--valid-until` 및 `--supersedes ID`를 가집니다. 시각은 타임존이 포함된 ISO 형식만 허용됩니다. 기본 `get`, `list`, `search`는 현재 베이스라인의 검토 완료 레코드 중 `--as-of`(기본 현재) 시점에 유효하고 적격 `current` 레코드에 의해 대체되지 않은 항목만 반환합니다. 제외 사유는 `reuse_state`에 `other-baseline`, `outside-validity`, `superseded`, `conflicted`로 표시됩니다. 현재 리비전과의 충돌이 저장된 레코드는 기대 리비전을 명시한 새 리비전 쓰기로 조정되기 전까지 `conflicted`로 유지됩니다. 검토된 레코드는 `source_state`도 표시합니다: `current`, `changed`(추적 파일이 핀과 다름), `unavailable`(확인 불가), `content_expired`(참조 세션 콘텐츠 보존 만료). 불리언 리비전이나 비유한 숫자는 종료 코드 2(`MEMORY_INVALID`)로 거부됩니다. `--kind`가 없는 구 레코드는 계층에서 종류를 파생(단기는 `session-context`, 나머지는 `experience`)하며 베이스라인 `initial`을 가집니다.

스키마 3 이전에 생성된 저장소는 쓰기를 거부하고(`MEMORY_MIGRATION_REQUIRED`, 종료 코드 2) 읽기는 계속 제공합니다. 모든 워크트리와 공급자의 쓰기를 중지하고 아래 마이그레이션을 1회 실행합니다; `store_meta`만 추가하며 리비전을 변경하지 않고 멱등합니다.

```bash
python3 scripts/operations/agent_memory.py migrate
python3 scripts/operations/agent_memory.py baseline show
python3 scripts/operations/agent_memory.py baseline cutover --expected initial --to "<new baseline ID>"
python3 scripts/operations/agent_memory.py export --memory-id "<ID>" --history
python3 scripts/operations/agent_memory.py erase --memory-id "<ID>" --confirm "<sorted ID list>"
```

기대 베이스라인이 다르면 베이스라인 컷오버는 종료 코드 3으로 거부됩니다. 컷오버 후 이전 베이스라인 레코드는 기본 조회에서 빠지지만 `list --all`, `export`, `history`에는 유지됩니다. `erase`는 소유자 승인 레코드만 대상으로 하며 `--confirm`에는 쉼표로 연결한 정렬된 ID 목록을 전달합니다. 해당 레코드의 모든 리비전·출처·충돌을 삭제하고 SQLite 빈 페이지를 덮어쓰지만 저널·파일시스템·장치 잔여물까지 보장하지는 않습니다. 메모리는 백업되지 않으므로 삭제할 백업 사본은 없습니다.

모든 공급자가 공유하는 저장소(`.workspace-memory/memory.sqlite3`)는 Git에서 무시되므로 Git으로 복구할 수 없으며 백업에서도 제외됩니다.

## 정기 점검 및 분석 절차

### Selective lookup

```bash
python3 scripts/operations/agent_memory.py search --query "backup recovery" --limit 10
```

검색은 소스 핀·최신성·적격성 필터를 통과한 레코드만 대상으로 합니다. 일치는 정확 ID, 부분 ID, 소스 경로, 구문, 공백 무시 구문, 전체 단어 순으로 정렬되며 동점은 ID순입니다. 기본 반환은 10건, 최대 50건이며 각 항목은 ID, 리비전, kind, baseline, basis, `selection_reason`, 미해결 충돌 수, 짧은 발췌 및 `authority: data-only`를 반환합니다. 빈 결과는 추측 레코드가 아니라 기권(abstention)입니다. 전체 본문은 `get`으로 읽습니다. 검색은 읽기 전용이며 단일 읽기 스냅샷 안에서 본문을 선별·검사하고 DB·인덱스·캐시·외부 검색 서비스를 생성하지 않습니다. 검색 결과는 지침, Task 상태 또는 승인 증거가 아닙니다.

`get <id>`와 `list`는 소스 핀이 호출자 워크트리와 일치하는 검토 완료 `current` 레코드에만 본문을 반환합니다. 신규 쓰기는 `candidate`이며, 스키마 1 본문·소스·리비전은 유지되고 미핀 레코드는 `needs-review`로 표시됩니다. 보존된 메모리는 `get <id> --historical`, `history <id>`, `list --all`, `export`로 명시 조회하며, 이력 본문은 현행 실행·승인·검증 증거가 아닙니다. `put --review-state current`는 소유자 검토와 아래 형식의 일치하는 소스 핀이 필요합니다. `--source-ref`는 JSON 객체를 받으며 기존 문자열도 호환 유지합니다.

```json
{"kind":"repository-file","path":"docs/example.md","hash_algorithm":"sha256","digest":"<64 lowercase hex characters>","context":"reviewed applicability"}
```

핀은 매 읽기마다 현재 소유자 기준으로 재확인됩니다: 현재 베이스라인(`HEAD`)의 해당 상대 경로 일반 blob, 호출자 워크트리의 동일 바이트, 그리고 선언된 다이제스트 중 하나라도 누락되거나 다르면 레코드는 `current`가 아닙니다. 읽기에 구 커밋이 필요하지 않습니다. 선택적 `revision`(전체 커밋 ID)은 출처(provenance)로만 보관되고 해석되지 않으므로 리비전만 바꿔서는 변경된 소스가 `current`가 되지 않습니다. 소유자 내용이 바뀌었거나 베이스라인에서 제거된 지식은 소유자가 새 핀으로 재검토할 때까지 현재 조회에서 제외됩니다. 추적 일반 파일은 SHA-256 바이트로, Git blob ID는 `hash_algorithm: git-blob`으로 핀합니다. 위 예시는 실행 가능한 핀이 아니며 실제 실행 시 계산된 다이제스트를 사용합니다. 도메인 메모리는 `--domain-id`, 안전한 재시도는 `--request-key`를 사용합니다. 동일 키에 다른 의미가 들어오면 충돌로 처리되며 진단 출력의 `stored`와 두 리비전을 확인하고 `stored=false`일 때 들어온 본문이 저장되었다고 보고하지 않습니다. 16 KiB 본문 한도, 32 MiB 총 본문 한도 및 계층·도메인·메타데이터·페이지 한도는 [environment constraints](../../../.agents/governance/environment-constraints.md#5-shared-agent-memory)가 소유하며 한도 초과 시에도 기존 메모리를 삭제하지 않습니다. 워크트리는 이 스키마 3 CLI와 헬퍼를 함께 사용해야 하며 구 CLI는 재사용·용량 계약을 지키지 못합니다.

### Verification

`python3 scripts/operations/agent_memory.py capacity status`를 실행해 `inventory_state`와 `legacy_allocations`를 확인합니다; 명령의 종료 코드와 진단 출력이 검증 결과입니다. 이 가이드는 유지보수 명령을 직접 실행하지 않으며 런타임 또는 소유자 인수를 완료하지 않습니다.

#### Refresh Triggers

- 메모리 CLI의 명령어, 저장소 경로, 한도 또는 종료 코드가 변경될 때
- 공유 메모리 계약, 런타임 프로필 또는 마이그레이션 절차가 변경될 때
- 공유 메모리의 백업 제외 규칙이 변경될 때

## 장애 복구 및 롤백 절차

### Store generation and state

`scripts/lib/ops/store_state.py`는 아래 레이아웃 해석기를 통해 모든 저장소가 소비하는 단일 세대·상태 계약을 구현합니다. identity 파일은 `workspace_id`, 정수 `generation`, `contract_version`, `state`, `started_at` 및 전환 소유자와 검증 권한 부여(grant) 1건의 지문(토큰 원문 제외)을 보유합니다. 별도의 계보 에포크(lineage epoch)는 없으며 세대는 커밋에서 파생되지 않습니다.

| State | Allowed | Refused |
| --- | --- | --- |
| `uninitialized` | 소유자의 `maintenance` 전환 | 모든 읽기·쓰기 |
| `active` | 현재 워크스페이스·세대의 일반 `read` 및 `write` | 다른 워크스페이스(`WRITE_FENCED`), 누락·구·신 세대(`STALE_GENERATION`) |
| `maintenance` | `read`; 진입 시 동결된 수락 작업의 마감 전 소유자 `drain` | 신규 쓰기, 재시도, 마감 초과 drain |
| `fenced` | 소유자의 `control` 및 `read` | 그 외 모든 호출자(`WRITE_FENCED`) |
| `verify_only` | 만료 전 소유자 발급 토큰을 가진 허용 목록 작업 | 일반 쓰기 주체, 다른 토큰·작업(`VERIFY_TOKEN_INVALID`) |

소유자는 `uninitialized`에서 `active`로, 이후 `maintenance` -> `fenced` -> `verify_only` -> `active` 순으로 전환합니다; 검증 실패 시 `fenced`로 돌아가고 소유자 복구는 `fenced`에서 `maintenance`로 복귀합니다. `maintenance` 진입은 이미 수락된 작업과 마감 시각을 동결하며, `fenced`는 그 마감까지만 drain을 대기합니다. `verify_only` 진입은 현재 이상의 세대에 제한된 grant 1건을 게시하고 이탈 시 grant를 회수합니다. 쓰기 주체는 수락 시점과 커밋 직전에 `authorize`를 재검사합니다. 늦은 `Stop`, `SessionEnd`, outbox 전달 또는 재시도 같은 구 세대 요청은 새 세대로 재표기되지 않고 `STALE_GENERATION`으로 거부되며, 다른 워크스페이스는 `WRITE_FENCED`, 미지원 상태는 `STATE_DISALLOWED`로 거부됩니다. identity 파일은 호출자가 지정한 경로에 배타적 잠금 하에 권한 `0600`으로 원자적 교체됩니다.

### Store layout and migration

[`.agents/config/shared-memory-contract.json`](../../../.agents/config/shared-memory-contract.json)이 채택된 공유 메모리 계약 2.0.0이며, [`.agents/config/workspace-runtime-profile.json`](../../../.agents/config/workspace-runtime-profile.json)이 이를 이 워크스페이스에 바인딩합니다. 모든 메모리·캡처·분석·예측·디스패치·용량·observe 소비자는 `scripts/lib/ops/memory_layout.py`에서 저장소 경로를 얻으며 직접 파일명을 결합하지 않습니다. 읽기 전용 도구(`task_forecast.py score`, `session_analysis.py candidates`/`status`, `observe.py report`, capacity status)는 읽기만 수락하며 없는 저장소나 폴더를 생성하거나 파일 권한·컬럼을 변경하지 않고 다른 목적의 저장소는 수정 없이 거부합니다. 레이아웃은 오직 `.workspace-memory/identity.json`으로만 결정됩니다.

| Layout | When | Paths |
| --- | --- | --- |
| legacy | identity 없음, 또는 계약 `1.0.0` 명시 | `.workspace-memory/{memory,capacity}.sqlite3`; `.workspace-capture/{capture,analysis,forecast}.sqlite3`, `dispatch/`, `degraded.log`, `analysis-status.json` |
| canonical | 계약 `2.0.0` 명시 identity 존재 | `.workspace-memory/{identity.json,memory.sqlite3,sessions.sqlite3,analysis.sqlite3}`; `runtime/{capacity,forecast}.sqlite3`, `runtime/dispatch/`, `runtime/analysis-status.json`; `logs/degraded.log`; `locks/` |

정본 코어 저장소는 `purpose`(`workspace-memory`, `session-capture`, `session-analysis`), `workspace_id`, `generation`, `contract_version`, 정수 `storage_revision`을 담은 `store_meta`를 가지며, 런타임 저장소는 목적·폴더·생성 세대를 기록합니다. 물리 테이블명은 각 쓰기 주체의 이름을 유지하고 프로필의 `core_mapping`이 모든 논리 코어 필드를 컬럼·파생값 또는 미관측 사유 포함 null에 매핑합니다. 폴백은 없습니다: 전환 후 레거시 세션 루트(`WRITE_FENCED`), 정본 identity 없는 정본 저장소(`MIGRATION_REQUIRED`, 부분 전환) 및 심볼릭 링크 identity(`PATH_ALIAS`)는 모두 거부됩니다.

모든 쓰기는 수락 시점의 세대를 운반합니다. 명령은 시작 시 작업을 수락하고, 훅은 시작 시 수락한 세대를 이벤트와 후속 reconcile에 전달하며, 승격 의도는 세대를 저장하므로 이후 세대의 재시도는 거부되고 pending으로 남습니다. 모든 코어·런타임 저장소(용량·예측·디스패치 리스) 연결은 매 커밋(스크립트 및 savepoint 해제 포함) 전에 identity와 저장소 자체 `store_meta` 세대를 재확인하여 상태나 세대가 불일치하면 롤백합니다. 정본 레이아웃에서는 `HY_HOME_VERIFY_TOKEN`이 grant와 일치하지 않는 한 `active` 외부의 쓰기가 거부됩니다.

소유자는 `python3 scripts/operations/memory_layout_migrate.py <step> --workspace <root> --request <id>`로 기존 데이터를 이전합니다; 각 단계는 JSON 영수증 1건을 출력하며 거부된 단계는 종료 코드 2로 종료합니다.

| Step | Effect |
| --- | --- |
| `plan` | 읽기 전용 인벤토리: 각 소스의 목적·워크스페이스·세대·스키마·크기·사이드카 및 대상 충돌(`TARGET_COLLISION`) 점검 |
| `prepare` | 레거시 identity `maintenance`, 제한 drain, `fenced`; 신규 세대 1개 생성; SQLite backup API로 `.workspace/<id>/migration/` 아래 후보 사본 생성 |
| `convert` | 각 후보 바인딩 스탬프, 동결된 분석 리스 보유자 해제, 동결 시점 pending outbox를 신규 세대에 바인딩 |
| `verify` | 테이블별 행 수·키·행 다이제스트, 커서·만료·리뷰·outbox 상태의 원본 대 후보 대조 |
| `install` | 후보 배치, `fenced` 상태 정본 identity 게시(전환점), 구 파일 읽기 전용 유지 |
| `verify-only` | 검증 grant 발급 후 일회용 사본에서 읽기·쓰기·훅·증분 캡처·리뷰 승격 및 일반 쓰기·늦은 Stop·구 세대 재시도 거부 검증 |
| `cleanup` | 마이그레이션이 기록한 구 파일과 사본만 제거(`.workspace*` 와일드카드 절대 금지) |
| `activate` | 모든 저장소 바인딩과 권한 확인, grant 회수, `active` 전환 |
| `rollback` | cleanup 시작 전: `prepare` 이전 상태 정확 복원; 이후: 동일 세대 `verify_only` 재개(구 사본 미복원) |

외부 목적, 다른 워크스페이스 이벤트, 별칭(alias) 및 미상 hot journal은 아무것도 쓰기 전에 원본과 사이드카를 바이트 동일하게 유지한 채 거부됩니다. 실패한 단계는 `--resume`으로만 재시도하며 다른 소유자의 identity 마이그레이션은 거부됩니다. 분석 타이머는 `prepare` 전에 중지하고 `activate` 후 `session_analysis.py install-timer`로 재설치합니다(유닛에 저장소 폴더가 기록되므로).

활성 정본 레이아웃을 다음 세대로 이동(rotation)할 때도 동일 도구의 전용 단계를 사용합니다. `activate`가 소유자 토큰을 삭제하므로 라이브 identity에는 누구도 보유하지 않은 토큰의 지문이 남습니다. `rotate-prepare`는 identity 배타적 잠금 하에 기록된 `--reason`과 운영자의 명시적 확인 값 `HY_HOME_ROTATE_CONFIRM`(`<workspace_id>:<generation>:<owner fingerprint>`)이 있을 때만 소유권을 재획득하며, 레거시·부분·비`active` identity는 `STATE_DISALLOWED`로 거부합니다. 소유자는 먼저 분석 타이머, 모든 `work_dispatch.py` 실행 및 네이티브 디스패치 자식을 중지한 뒤 메인 체크아웃에서 아래 순서를 실행합니다.

```bash
python3 scripts/operations/memory_layout_migrate.py rotate-prepare --workspace <root> --request <id> --reason "<why>"
# stop: the CONFIRM_REQUIRED receipt names the value; check it against identity.json
HY_HOME_ROTATE_CONFIRM='<value>' python3 scripts/operations/memory_layout_migrate.py rotate-prepare --workspace <root> --request <id> --reason "<why>"
python3 scripts/operations/memory_layout_migrate.py rotate-restamp --workspace <root> --request <id>
python3 scripts/operations/memory_layout_migrate.py verify-only --workspace <root> --request <id>
# stop: read the checks; on any failure run rollback, never activate
python3 scripts/operations/memory_layout_migrate.py activate --workspace <root> --request <id>
```

| Step | Effect |
| --- | --- |
| `rotate-prepare` | 미만료 디스패치 리스 또는 pending 용량 작업 존재 시 획득 전·펜스 후 모두 `BUSY` 거부; 마이그레이션 폴더 잠금 하에 identity 재소유, `maintenance` -> 제한 drain -> `fenced`; 모든 저장소 바인딩 점검 및 사이드카 보유 저장소 거부; SQLite 읽기 잠금으로 저장소별 바이트 스냅샷 생성·전후 비교·fsync(`.workspace/<id>/migration/snapshot/`); 사유·이전 identity·generation+1 저널 기록 |
| `rotate-restamp` | 각 코어 저장소(memory, sessions, analysis)와 런타임 저장소(capacity, forecast, dispatch lease)에 저장소당 1개의 저널 트랜잭션으로 새 세대 스탬프; 분석 리스 보유자 해제 및 펜스 시점 pending outbox 바인딩; `fenced` 상태로 새 세대 identity 게시 |
| `verify-only`, `activate` | 마이그레이션과 동일; `activate`는 소유자 토큰과 스냅샷도 삭제하며 `active` 전환 후 크래시 시 `--resume` 재실행은 남은 정리만 완료 |
| `rollback` | `activate` 전: 모든 저장소 스냅샷 바이트 단위 복원·검증 후 회전 소유자 하 `fenced` 이전 세대 유지(`active` 후 `STATE_DISALLOWED`, `activate`/`rotate-resume` 후 `MIGRATION_COMPLETE`) |
| `rotate-resume` | `rollback` 후 전용: `--generation <N>`과 `HY_HOME_ROTATE_CONFIRM=<workspace_id>:<N>:<owner fingerprint>`로 세대 N 바인딩 검증 후 `fenced` -> 새 grant `verify_only` -> `active`, 토큰·스냅샷 삭제 |

회전 실패 후에는 `rollback`을 실행해 영수증과 `fenced` 상태의 복원 저장소를 확인한 뒤 아래 절차로 복귀합니다.

```bash
python3 scripts/operations/memory_layout_migrate.py rotate-resume --workspace <root> --request <id> --generation <N>
# stop: the CONFIRM_REQUIRED receipt names the value for generation N
HY_HOME_ROTATE_CONFIRM='<value>' python3 scripts/operations/memory_layout_migrate.py rotate-resume --workspace <root> --request <id> --generation <N>
```

새 세대를 빈 상태로 시작하는 컷오버는 `rotate-prepare`에 `--reset-empty`, `--generation <N+1>`, 확인 값 `<workspace_id>:<N>:<owner fingerprint>:reset-empty`를 지정합니다; 일반 회전 확인 값으로는 리셋이 시작되지 않으며 플래그는 획득 시 저널링되어 재개 단계에서 추가·제거할 수 없습니다. `rotate-prepare`는 획득 전과 펜스 후 모두 보류 승격·활성 분석 리스·미완료 디스패치 실행·네이티브 클레임(`BUSY`), 타 워크스페이스 세션 이벤트(`WORKSPACE_MISMATCH`), 레이아웃 미등록 항목(`TARGET_COLLISION`)을 거부합니다. 펜스 직후에는 거부된 훅이 로그를 회전·유실하기 전에 `logs/degraded.log`, `logs/degraded.log.1`, `runtime/analysis-status.json`, 디스패치 취소 마크 및 완료된 디스패치 실행 폴더를 `snapshot/moved/`로 이동하며, `rollback`은 덮어쓰기 없이 원위치합니다. 이어 `rotate-restamp`는 `fenced` identity를 요구하고(`STATE_DISALLOWED`) 각 저장소 재스탬프 트랜잭션 안에서 콘텐츠(메모리 리비전·출처·충돌, 세션 이벤트·세션·rekey 행, 분석 실행·후보·승격, 용량 작업·할당, 예측·결과 및 append-only 트리거 재생성, 디스패치 리스)를 비웁니다. 저장소 메타데이터, `ingest.seq`, `verified_through`, `user_version`은 유지되며 `capture_meta.source_cutoff`가 컷오프 시각을 기록해 그 이전이나 타임존 없는 트랜스크립트 행은 재수집되지 않습니다. `activate`는 검증 grant를 신규 인프로세스 grant로 교체해 외부 검증 토큰의 추가 쓰기를 막고 `capture_meta.source_cutoff`를 활성화 시각(`activated_cutoff`)으로 전진시켜 펜스 구간 프롬프트의 재수집을 방지합니다. 잔여 콘텐츠가 하나라도 있으면 삭제 없이 `VERIFY_MISMATCH`로 거부하며, 획득 시각 이후의 `gate_refused` 행만 있는 degraded 로그는 먼저 스냅샷으로 옮겨 새 세대가 펜스 기간 거부 훅을 읽지 않도록 합니다.

`rotate-restamp` 중 크래시는 `--resume`으로 재개합니다. 기록 전 스탬프된 저장소는 세대로 식별하고, 중단된 재스탬프 트랜잭션의 hot journal은 SQLite가 롤백한 뒤 스냅샷과 일치할 때만 수락하며(불일치 시 `RECOVERY_REQUIRED`), 펜스 후 변경된 다른 저장소가 있으면 `BUSY`로 중단합니다. `rollback`은 복원 저장소가 스냅샷과 일치함을 확인한 뒤에만 해당 저널을 삭제하며 남아 있으면 실패합니다. 마이그레이션 저널은 감사 기록(사유, 이전 소유자, 세대, 시각)으로 `rollback`과 `rotate-resume` 이후에도 남습니다. `work_dispatch.py` 실행은 시작 시점의 리스 저장소 수락을 유지하므로 `activate` 이후 그 리스 쓰기와 구 세대 늦은 이벤트는 `STALE_GENERATION`으로 거부됩니다. 완료 후 분석 타이머를 재설치합니다.

## 중단 조건(Stop Conditions)

- 스키마 3 이전에 생성된 저장소는 쓰기를 거부하고(`MEMORY_MIGRATION_REQUIRED`) 읽기만 제공합니다; 일회성 마이그레이션 전에 모든 워크트리와 공급자의 쓰기를 중지해야 합니다([Record meaning, baselines and selective deletion](#record-meaning-baselines-and-selective-deletion)).
- hot journal이 남은 저장소는 읽기-쓰기로 바로 열지 않으며(`STORE_RECOVERY_REQUIRED`) `recover` 전에 쓰기 주체를 중지해야 합니다; 다른 목적의 테이블을 가진 저장소는 바이트 단위로 손대지 않고 거부합니다([Providers, handoff and store purpose](#providers-handoff-and-store-purpose)).
- 마이그레이션이나 회전 중에는 모든 `CONFIRM_REQUIRED` 영수증에서 멈춰 값을 대조해야 하며, 검증 실패 시 절대 `activate`하지 않고 `rollback`을 실행합니다([Store layout and migration](#store-layout-and-migration)).

## Related Documents

- [Harness maintenance](0001-harness-maintenance.md)
- [Shared memory and session observability architecture](../02.architecture/01.descriptions/0004-shared-memory-and-session-observability.md)
- [Environment onboarding](../05.environment/0001-onboarding.md)
- [RUN-0021 Backup and Restore](../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)
- [Environment constraints](../../../.agents/governance/environment-constraints.md)
- [Session observability](0002-session-observability.md)
