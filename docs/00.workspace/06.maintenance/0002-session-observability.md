---
title: "Session Observability Maintenance"
version: "2.1.7"
type: "governance/workspace-maintenance-guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-MNT-0002"
created: "2026-12-01"
---

# Session Observability Maintenance

## Purpose and Scope

사람(운영자)이 세션 캡처, 정기 세션 분석, 후보 만료, 실행 로그 및 개선 후보를 정상 상태로 유지하고 `observe` 보고서를 해석하는 방법을 정의합니다. 각 도구의 CLI와 출력 계약은 해당 스크립트에 남고, 캡처는 에이전트 정책 소유권을 유지하며, 제어 평면 아키텍처는 [WS-AD-0004](../02.architecture/01.descriptions/0004-shared-memory-and-session-observability.md)에 기술됩니다. 캡처와 후보는 근거 자료일 뿐이며 메모리, 정책, 승인 또는 Task 인수가 아닙니다.

## 대상 자산과 보존 기간(TTL)

### Prerequisites

포함 대상은 `scripts/lib/hooks/session_capture.py`, `scripts/operations/session_analysis.py`, `scripts/operations/observe.py` 및 [layout resolver](0003-shared-memory.md#store-layout-and-migration)가 지정하는 세션 저장소(레이아웃 마이그레이션 전 `.workspace-capture/`, 이후 `.workspace-memory/`)입니다. 제외 대상은 제품 서비스, 백업 및 승인·게이트·Task 인수입니다. [Approval boundaries](../04.quality/0001-approval-boundaries.md)가 계속 적용됩니다.

### Session capture

`scripts/lib/hooks/session_capture.py`는 이 워크스페이스의 사용자 프롬프트와 가시적 최종 응답(시크릿 값 마스킹 적용), 그리고 공유 훅 디스패처의 이벤트 메타데이터를 세션 저장소(`.workspace-memory/sessions.sqlite3`)에 기록합니다. 각 텍스트는 전체 마스킹 후 16 KiB로 절단되고 다시 마스킹되며, 절단된 텍스트는 `content_state`가 `truncated`로 표시됩니다. 디렉터리는 권한 `0700`이며 Git과 백업에서 제외됩니다. 텍스트와 지문(fingerprint)은 이벤트 발생 30일 후 제거(`content_state` `expired`)되고 레코드는 90일 후 조정(reconciliation) 및 각 분석 실행 시 삭제됩니다. 저장소가 256 MiB를 초과하면 메타데이터만 유지합니다(`content_state` `quota`). 실패한 도구 호출은 도구 이름과 실패 텍스트(마스킹 및 4 KiB 절단)만 보존합니다: Claude는 `PostToolUseFailure`, Codex는 셸 종료 코드가 0이 아닐 때 `PostToolUse`, Antigravity는 `error`가 있을 때 `PostToolUse`로 전달합니다. 숨겨진 추론(hidden reasoning), 중간 응답, 도구 입력 및 성공한 도구 출력은 복사하지 않으며, 다른 개인 세션 파일은 읽지 않습니다. 이벤트 ID는 워크스페이스·공급자·세션·이벤트 종류와 실제 발생(occurrence)을 결합합니다: 네이티브 턴 또는 도구 호출 ID를 우선 사용하고, 없으면 트랜스크립트 파일 식별자와 이벤트 시점 바이트 크기를, 그것도 없으면 동일 재전송을 60초간 재사용하는 ingress receipt를 사용합니다. `SessionStart`의 `source`(`resume` 등)는 시작 유형만 나타내므로 서로 다른 트랜스크립트 오프셋의 두 재개는 서로 다른 이벤트입니다. ID는 캡처된 텍스트, 버전 또는 본문 다이제스트만으로 생성하지 않으며 receipt 다이제스트는 윈도우 경과 후 첫 정리 시 삭제됩니다. 스키마 5 이전 행은 충돌하지 않는 이전 네임스페이스 ID를 유지하며, 이전 체크아웃에서 텍스트 기반으로 ID가 생성된 프롬프트 행은 다음 연결 시 재키잉(rekey)되고 다음 분석 실행이 참조를 갱신합니다. 스키마 5는 nullable `occurrence_id`, `native_kind`, `provider_surface`, `model_name` 및 공유 메모리 플랜 계약 2.0.0의 `field_observations`를 추가합니다. 훅 페이로드가 전달하지 않은 필드는 null과 `unobserved`로 남고, 모델 이름은 공급자 버전으로 저장하지 않으며, 기존 모호한 `gemini` 행은 재태깅하지 않습니다. 업그레이드 후 첫 연결은 이전 저장소를 1회 마이그레이션하여 ingest sequence를 추가하고 저장된 프롬프트를 다시 마스킹·절단하며 미마스킹 텍스트 다이제스트를 교체합니다. 연결된 워크트리는 기본 체크아웃의 저장소를 공유하므로 구 코드 체크아웃이 시퀀스 없이 행을 써도 현행 코드의 다음 연결이 동일하게 편입하고 분석은 1회만 읽습니다.

```bash
python3 -m scripts.lib.hooks.session_capture status
python3 -m scripts.lib.hooks.session_capture reconcile
```

`status`의 각 세션 `completeness`는 `complete`, `partial` 또는 `unavailable`이며 `reason`이 누락 사유를 표시합니다. Codex는 트랜스크립트 형식에서 사용자 프롬프트를 분리할 수 없으므로 훅으로만 캡처되어 `partial`로 유지되며, 단일 종료 훅만으로는 캡처가 `complete`가 되지 않습니다. `capture_failures`가 증가하면 `degraded.log`(레이아웃 마이그레이션 후 `logs/degraded.log`)에서 원인을 확인합니다. 저장소 상태나 세대(generation) 게이트가 거부한 쓰기(fence, 구 세대, 토큰 없는 `verify_only`)는 `gate_refused`와 해당 코드로 기록되고 `capture_failures`가 아니라 `gate_refusals`로 집계됩니다. `status`는 읽기 전용이며 없는 저장소를 생성하거나 마이그레이션하지 않습니다. 캡처 실패는 훅 결과나 개발 작업을 절대 차단하지 않으며, 캡처는 근거일 뿐 메모리·정책·승인·Task 인수가 아닙니다. 실제 훅을 실행하는 테스트는 운영 캡처에 테스트 세션이 유입되지 않도록 `HY_HOME_CAPTURE_DIR`을 임시 디렉터리로 지정해야 합니다.

### Provider coverage and capture cost

이벤트 ID는 원본 이벤트만 식별합니다. 업그레이드 마이그레이션처럼 저장된 텍스트를 재마스킹·재절단하는 작업은 저장된 본문을 제자리에서 갱신하며 새 이벤트를 만들지 않고, 동일 원본 이벤트의 중복 수집은 ID로 무시됩니다. 보류 중인 후보, 승격 재시도 또는 재수집은 콘텐츠나 레코드 만료 기한을 연장하지 않습니다.

| Provider | Capture route | Observed state |
| --- | --- | --- |
| Claude | `SessionStart`, `UserPromptSubmit`, `Stop`, `PreCompact`, `PostToolUseFailure` (공유 디스패처 경유) | 캡처됨; 프롬프트와 최종 응답이 `complete` 상태 가능 |
| Codex | 동일 이벤트 및 실패한 셸 호출의 `PostToolUse` | 훅 전용 `partial`; 구독 종료 기간 중 신규 네이티브 관측 보류 |
| Antigravity | `workspacePaths` 항목이 페이로드 `cwd` 및 훅 실행 체크아웃의 정본 Git 루트와 일치할 때 어댑터 공유 봉투(envelope)를 통한 `SessionStart`, `PreInvocation`(신규 사용자 턴을 `UserPromptSubmit`으로 매핑), `PreToolUse`, `error` 포함 `PostToolUse`, `Stop` | 메타데이터 전용 캡처(`conversationId`, `hookEventName`, `modelName`, `toolCall.id` 및 실패 도구의 마스킹된 `error`; `lastUserInput`과 도구 인자는 미저장; surface·parent·도구 결과는 `unobserved`; 백그라운드 reconcile 미기동). 2026-12-18~2026-12-19 기간 훅 실행·캡처 관측 완료; deny 효과는 미관측 |

디스패처에서 캡처 호출은 동기적이지만 상한이 제한되며(1초 busy wait 및 모듈 내 비차단 잠금), stdout/stderr를 버리고 종료 코드를 무시하므로 훅 출력이나 결과를 바꾸지 않습니다. `Stop`과 `source`가 `resume`/`compact`인 `SessionStart`는 출력 없는 분리된(detached) reconcile 프로세스를 기동하며, 그 비용은 공급자에 보고되지 않고 실행별 계측도 하지 않습니다.

### Hook inventory

추적된 프로젝트 파일에서 로드되는 저장소 등록 훅 전체 목록입니다(2026-12-22 기준). 각 공급자 행은 직접 또는 1줄 `.claude/hooks/*.sh` 래퍼를 통해 `scripts/hooks/agent-event-hook.sh`를 호출하므로 한 이벤트당 하나의 디스패처가 한 번 실행됩니다. 타임아웃 단위는 모든 공급자에서 초(seconds)입니다. 바인딩은 Provider Registry가 소유하며 렌더러가 이를 바탕으로 `.agents/hooks.json`을 생성합니다.

| Provider | Event | Matcher | Handler in the dispatcher | Output (stdout) | Exit | Timeout |
| --- | --- | --- | --- | --- | --- | --- |
| Claude, Codex | `SessionStart` | `*` | intake 컨텍스트; `resume`/`compact` 시 요청 바인딩 무효화; 캡처 | `additionalContext` | 0 | 15 |
| Claude | `PreToolUse` | `Bash\|Monitor\|Read\|Glob\|Grep\|Edit\|Write\|NotebookEdit\|AskUserQuestion` | 페이로드 디코드, request brief 가드, 훅 규칙, 폴더 가이드, question ledger | `permissionDecision` `deny` 또는 `additionalContext` | 0; 핸들러 자체 실패 시 2; Claude `onFailure: block` | 30 |
| Codex | `PreToolUse` | `Bash\|apply_patch\|exec` | 동일 | `permissionDecision` `deny` 또는 `additionalContext` | Claude와 동일 | 30 |
| Claude | `PostToolUse` | `Write\|Edit\|NotebookEdit\|AskUserQuestion` | question ledger; 변경 파일 검사(`post-tool-validate.sh --check`, `.py`/`.pyi` Ruff 및 선택적 `.md` markdownlint-cli2) | `additionalContext` | 0 | 30 |
| Codex | `PostToolUse` | `Bash\|apply_patch\|exec` | 동일 + 실패한 셸 호출 캡처 | `additionalContext` | 0 | 30 |
| Claude | `PostToolUseFailure` | `*` | question ledger; 캡처 | none | 0 | 10 |
| Claude, Codex | `UserPromptSubmit` | `*` (Codex: none) | 요청 관측, 스킬 라우팅; 캡처 | `additionalContext`, 1 MiB 초과 시 `decision: block` | 0 | 10 |
| Claude | `PreCompact` | `*` | 요청 무효화; 캡처 | 평문 텍스트(Claude가 압축 요약 지침으로 사용) | 0 | 10 |
| Codex | `PreCompact` | `*` | 요청 무효화; 캡처 | `systemMessage` | 0 | 10 |
| Claude, Codex | `Stop` | `*` (Codex: none) | 논리 커밋 게이트, 리마인더; 캡처 및 분리 reconcile | `reason` 포함 `decision: block`, 또는 `systemMessage` | 0 | 30 |
| Antigravity | `SessionStart` | none | intake 컨텍스트; 캡처 | `injectSteps` | 0 | 15 |
| Antigravity | `PreInvocation` | none | 신규 사용자 턴(`invocationNum == 0` 및 신규 `lastUserInput`)을 `UserPromptSubmit`으로 매핑해 요청 관측·스킬 라우팅·캡처 수행; 후속 호출은 no-op | `injectSteps`, 1 MiB 초과 시 `terminationBehavior: terminate`, 후속 호출 `{}` | 0 | 10 |
| Antigravity | `PreToolUse` | `*` | 어댑터 봉투 처리 후 공유 `PreToolUse` 핸들러; 캡처 | `decision` `allow` 또는 `deny`, 내부 오류 시 `deny` | 0 | 30 |
| Antigravity | `PostToolUse` | `*` | 도구 `error` 캡처 전용 | `{}`, 오류 시에도 `{}` | 0 | 10 |
| Antigravity | `Stop` | none | 응답 종료 캡처 전용 | `{}`, 오류 시에도 `{}` | 0 | 10 |

Antigravity `PostInvocation`은 바인딩되지 않아 `{}`를 반환합니다. `PreInvocation`은 세션별 `invocationNum == 0`과 새 `lastUserInput`으로 게이팅되어 동일 턴 내 후속 모델 호출이 활성 request brief를 교체하지 않습니다. Antigravity의 `Stop`은 단일 응답 종료만 의미하며 Task 종료나 writer drain의 증거가 아닙니다. Codex는 `permissionDecision: "deny"` 또는 `decision: "block"`으로만 차단하며, `continue: false`, `permissionDecision: "ask"`, `stopReason`, `suppressOutput`은 사용하지 않습니다. `.codex/config.toml`은 훅을 선언하지 않으므로 `.codex/hooks.json`이 유일한 Codex 훅 소스입니다.

차단 경로는 페이로드를 파싱하고 로컬 상태와 Git만 읽으며 네트워크·모델 호출·세션 분석·전체 문서 검사·테스트 스위트를 실행하지 않습니다. `PostToolUse`는 편집된 파일만 검사하고 린터가 없으면 `NOT_RUN`으로 보고합니다. 캡처는 출력과 종료 코드가 공급자에 전달되지 않는 제한된 큐 등록이며 세션 분석은 정기 스케줄로 실행됩니다. 공급자 프로젝트 변수 없이 시작된 디스패처는 훅 프로세스 작업 디렉터리가 아니라 스크립트가 속한 체크아웃을 기준으로 동작하며, 페이로드 `cwd`는 푸시 가드처럼 도구가 직접 건드리는 대상에만 사용합니다. 임시 저장소 기준 본 호스트 실측 소요 시간(각 3회)은 Claude `PreToolUse` Read 91-101 ms, `SessionStart` 160-175 ms, `Stop` 207-245 ms, Antigravity `PreToolUse` 257-274 ms, `PostToolUse` 131-138 ms입니다. Antigravity의 네이티브 타임아웃·크래시·비정상 출력 동작은 관측되지 않았으므로, 핸들러가 deny를 출력하더라도 핸들러 미기동 시 공급자가 fail-closed로 동작한다는 증거는 아닙니다.

공급자 훅 외부의 자동화 표면은 다음과 같습니다.

| Surface | Trigger | What runs |
| --- | --- | --- |
| Git `pre-commit` (공통 `.git/hooks` 내 shim; `core.hooksPath` 미사용) | `git commit` | 스테이징된 파일에만 `.pre-commit-config.yaml` 실행 |
| Git `commit-msg` | `git commit` | `commitizen` 커밋 메시지 검증 |
| Git `pre-push` (`scripts/hooks/install-pre-push-guard.sh` 래퍼) | `git push` | `scripts/hooks/pre-push-guard.sh`만 실행: `refs/heads/main` 갱신·삭제 및 비정상 ref 입력 거부; `pre-push` 스테이지 pre-commit 훅이 없으므로 후보 검증 중복 없음 |
| GitHub Actions | push·PR 시 `ci-quality.yml`, 정기 `greetings.yml`·`pr-labeler.yml`·`stale.yml`, 수동 `publish-release.yml` | 로컬 Git 훅은 우회 가능하므로 원격 CI 게이트가 공유 검사를 최종 검증 |

본 호스트에는 `gitdml` 도구가 설치되어 있지 않으므로(`command -v gitdml` 미검출) 어떤 설정에서도 참조하지 않습니다. 일반 거부 규칙은 고정되어 있습니다: 푸시 가드는 `main`의 모든 갱신·삭제를 거부하고, Claude 네이티브 권한 거부는 강제 푸시와 `main` 지정 푸시를 거부하며, 공유 `PreToolUse` 규칙은 `git commit --no-verify`와 암묵적 `main` 푸시를 거부하고 강제 푸시에 경고합니다(태그 삭제는 로컬 거부 대상 아님). 일회성 컷오버를 위한 exact-ref/OID 예외는 존재하지 않으며 여기에 추가하지 않습니다; 필요 시 별도 승인으로 특정 ref/OID에 한정해 부여하고 이후 회수해야 하며 훅 비활성화나 무제한 권한은 금지됩니다. 이 저장소 외부의 사용자 수준 훅은 여기서 목록화하거나 변경하지 않습니다.

## 정기 점검 및 분석 절차

### Scheduled session analysis

`scripts/operations/session_analysis.py`는 언어 모델 없이 결정론적 규칙만으로 캡처를 분석합니다(소유자 결정, 2026-11-18). 30일 보존 콘텐츠 내 3회 이상 반복된 정규화 프롬프트, 가시적 응답 직후 3회 이상 발생한 정정(correction), 동일 도구·동일 첫 오류 행의 3회 이상 도구 실패, 정본 스킬이나 내장 명령이 아닌 `/name` 호출 3회 이상(`missing-skill`, 이름 기준 키), 미완료 세션 및 캡처 실패를 후보(candidates)로 변환하며 각 후보에 원본 이벤트 ID, 빈도, 조건, 제안, 위험 및 인수 테스트를 기록합니다. 원본 이벤트는 누적만 되며 레코드가 만료된 건은 `candidates`에서 `source_expired`로 집계됩니다. 후보의 캡처된 `pattern`은 콘텐츠 만료와 함께 지워지며, 후보는 생성 후 90일, 결정 후 30일, 가장 오래된 원본 레코드의 90일 중 가장 이른 시점에 삭제됩니다(만료 시각 도달·경과 즉시 만료). Task 링크, 보류 결정, 보류 승격 또는 신규 원본 이벤트는 만료 기한을 연장하지 않으며(ENVIRONMENT-CONSTRAINTS R146), 조회·리뷰·링크·효과·승격·재시도는 모두 만료 처리를 먼저 적용합니다. 분석은 정리 전이라도 30일이 지난 캡처 콘텐츠를 절대 읽지 않습니다. 결과는 분석 저장소(세션 저장소 옆 `analysis.sqlite3`)에 기록되며 마지막 실행 상태는 `analysis-status.json`(레이아웃 마이그레이션 후 `runtime/` 하위)과 systemd 저널에 남습니다.

```bash
python3 scripts/operations/session_analysis.py install-timer
python3 scripts/operations/session_analysis.py run
python3 scripts/operations/session_analysis.py status
python3 scripts/operations/session_analysis.py candidates
python3 scripts/operations/session_analysis.py decide "<candidate ID>" rejected --owner "<reviewer>"
python3 scripts/operations/session_analysis.py promote
python3 scripts/operations/session_analysis.py promote --include-earlier
python3 scripts/operations/session_analysis.py link "<candidate ID>" --task "<Task ID>" --check "<evidence row>"
python3 scripts/operations/session_analysis.py effect "<candidate ID>" unchanged --sample 3
```

`install-timer`는 매일 03:00 Asia/Seoul에 실행되는 사용자 systemd 타이머 `hy-home-session-analysis-<workspace key>.timer`를 설치하며, `Persistent=true`로 누락된 실행을 다음 시작 시 보완합니다. 키는 체크아웃 경로에서 파생되며 서비스는 해당 작업 디렉터리와 캡처 저장소를 명시하고, 연결된 워크트리에서의 실행은 거부합니다. 이 체크아웃의 구 고정 이름 `hy-home-session-analysis` 유닛은 이전하되 다른 체크아웃을 가리키는 유닛은 건드리지 않습니다. 서비스에 `Restart`가 없으므로 실패가 반복되지 않습니다. 1회 실행은 ingest-sequence 커서 이후 최대 5,000건의 이벤트와 바이트 오프셋 이후 실패 로그를 읽고 후보와 함께 원자적으로 커밋하므로 마지막 실행과 같은 초에 발생한 이벤트도 정확히 1회 읽습니다. `status`는 `cursor_start`, `cursor_end` 및 미처리 `backlog`를 표시하며 다음 실행이 이어서 처리합니다. 리스가 유지 중이면 중복 실행은 종료 코드 75로 종료하고, 리스를 상실한 실행은 아무것도 쓰지 않으며(fenced), SIGTERM은 취소로 기록됩니다. `decide ... accepted`는 결정과 전체 승격 요청을 함께 기록한 뒤 메모리 CLI를 통해 미검토 `candidate` 레코드 1건으로 기록합니다. 레코드에는 캡처된 프롬프트 원문이 아니라 검토된 제안만 담기며 원본 이벤트와 콘텐츠 만료 시각이 함께 명시됩니다. 쓰기가 거부되면 의도(intent)는 사유와 함께 `pending` 상태로 남아 종료 코드 1로 끝나며, 동일 request key를 재사용하는 `promote` 재실행으로 중복 쓰기나 삭제된 레코드 부활 없이 재시도합니다. 검토된 필드가 변경된 후보는 `stale`로 표시되어 승격되지 않습니다. `--include-earlier`는 outbox 도입 전에 승인된 후보들의 의도를 먼저 기록하며 소유자 결정이 있을 때만 실행합니다. 레코드를 `current`로 전환하려면 소유자 검토와 소스 핀이 필요하며, 정책·스킬·검사기 변경은 별도 Task와 승인을 거쳐야 합니다. `link`는 승인된 후보를 변경을 수행하는 Task와 검증 근거 행에 연결하고, `effect`는 사후 비교와 표본 크기 확보 후에만 `improved`, `unchanged`, `worsened`를 기록합니다(그 전에는 null이며 성공이나 0이 아니라 미관측으로 집계). 캡처 누락이나 분석 실패는 커밋·푸시·다른 작업을 차단하지 않습니다. 타이머 제거는 `systemctl --user disable --now hy-home-session-analysis-<workspace key>.timer`를 사용합니다.

### Observe report

`scripts/operations/observe.py report`는 지정된 기간(기본 최근 24시간) 동안 캡처 저장소, 세션 분석 실행, 예측 결과, 셸 및 네이티브 디스패치 보고서(네이티브는 디스패처 상태 폴더 기준), 그리고 `hyhome-backup.service`와 이 체크아웃의 `hy-home-session-analysis-<workspace key>.service` 저널을 집계합니다. 각 장애는 소유 문서와 다음 조치를 명시합니다: 백업 장애는 RUN-0021로, 그 외는 이 가이드로 안내됩니다. 저널 행은 건수만 세며 로그 텍스트·프롬프트·시크릿을 복사하거나 이동하지 않습니다. 보고서는 자체 실행 시간을 관측 비용으로 기록하고 측정 불가 항목(디스패치 외부 큐 대기, 컨텍스트 로딩, 과금 비용)을 명시합니다. 읽을 수 없는 저장소, 행을 숨기는 저널, 29시간(30분 타이머 지연 + 최대 4시간 실행 허용) 동안 실행이 없는 일일 유닛은 0이 아니라 실패로 보고됩니다. `degraded.log`의 `gate_refused` 행은 `capture_failures`가 아니라 `gate_refusals`로 집계됩니다. 구 고정 이름 분석 유닛의 실행도 현재 유닛으로 합산됩니다. 디스패치 보고서는 워커가 쓸 수 있으므로 고정 형식 필드만 복사합니다. 시작 전 차단된 유닛(brief·plan·admission 거부)은 `blocked`로 집계되며 이런 유닛만 있는 실행은 `failed`가 아니라 `blocked`입니다. 디스패치 섹션은 실행·유닛 소요 초, 실행 시작부터 각 유닛 시작까지의 대기 시간, 공급자별 CLI 자체 비용 추정치·턴 수·비용 미보고 유닛 수를 표시하며 실제 과금 비용은 미측정으로 유지합니다. 분석 `chain`은 원본 이벤트에서 리뷰·Task 링크·효과까지의 흐름을 집계하며 미관측 효과는 별도 분리합니다. 실행·대기·스케줄·만료는 서로 다른 상태로 구분됩니다. 감시 대상 각 유닛은 타이머의 마지막 트리거, 다음 실행 예정 시각, 서비스의 마지막 결과를 표시하며 다음 실행이 없는 타이머는 실패입니다. 분석 실행은 트리거별로 집계되므로 수동 실행이 정기 실행을 대체하지 못하며, 백업 실행의 타이머/수동 구분은 미측정입니다. `expiry`는 90일·30일 한도를 넘긴 후보와 만료된 캡처 텍스트(다음 분석 실행이 삭제), 상태별 승격 outbox를 집계하며 적체(backlog)는 실패입니다. `forecast`는 완료 표본 수를 표시하고 20건 미만은 기능 누락이 아닌 상태로서 `insufficient sample`로, 완료 표본이 없으면 `cold_start`로 표기하며, 재개된 시도로 구성된 결과는 `resumed_outcomes`로 각 1표본씩 집계합니다. 다른 목적의 테이블을 가진 저장소는 사용 불가로 보고하고 바이트 단위로 손대지 않으며, 보고서는 없는 저장소를 생성하지 않습니다. 네이티브 유닛은 부모 공급자에 따라 `native:<provider>`(`claude`, `codex`, `antigravity`)로 집계되며 공급자 미상은 다른 공급자에 섞지 않고 `native`로 남깁니다. `improvement_candidates`는 사람 검토 전용으로, 완료된 Task 3건 이상에서 기록된 `check` 단계가 전체 단계 시간의 절반을 넘긴 작업 유형(`gate-over-selection`)을 열거할 뿐 저장하거나 승격하지 않으며 변경은 검토된 Task를 따릅니다. 보고서는 검증이나 승인이 아니며 각 실패는 해당 소유 레코드에서 해결합니다.

```bash
python3 scripts/operations/observe.py report --since 2026-11-12T00:00:00+00:00
```

## 장애 복구 및 롤백 절차

각 장애는 소유 문서와 다음 조치를 안내합니다: 백업 장애는 RUN-0021, 나머지는 이 가이드를 따릅니다([Observe report](#observe-report)). 거부된 승격 쓰기는 사유와 함께 `pending`으로 남으며 동일 request key를 재사용하는 `promote`를 재실행합니다. 분석 서비스에는 `Restart`가 없으므로 실패한 실행이 무한 반복되지 않고 `Persistent=true`가 다음 시작 시 누락 실행을 보완하며 다음 실행은 커서에서 이어갑니다([Scheduled session analysis](#scheduled-session-analysis)).

### Verification

`python3 -m scripts.lib.hooks.session_capture status`와 `python3 scripts/operations/session_analysis.py status`를 실행하고, 실패는 소유 레코드에서 해결합니다. 이 가이드는 유지보수 명령을 직접 실행하지 않으며 런타임 또는 소유자 인수를 완료하지 않습니다.

#### Refresh Triggers

- 위 도구의 명령어, 저장소 경로, 보존 기간 또는 종료 코드가 변경될 때
- 세션 관측성 도구 집합에 도구가 추가되거나 은퇴할 때

## 중단 조건(Stop Conditions)

- 리스가 유지 중이면 중복 분석 실행은 종료 코드 75로 종료하며, 리스를 상실한 실행은 아무것도 쓰지 않습니다([Scheduled session analysis](#scheduled-session-analysis)).
- `install-timer`는 연결된 워크트리에서 실행을 거부합니다([Scheduled session analysis](#scheduled-session-analysis)).
- `status`는 읽기 전용이며 없는 저장소를 생성·마이그레이션하지 않고([Session capture](#session-capture)), `observe` 보고서 역시 없는 저장소를 생성하지 않으며 다른 목적의 저장소를 변경하지 않습니다([Observe report](#observe-report)).
- 캡처 누락이나 분석 실패는 커밋·푸시·다른 작업을 차단하지 않으며, 실패는 소유 레코드에서 해결합니다.

## Related Documents

- [Harness maintenance](0001-harness-maintenance.md)
- [Shared memory maintenance](0003-shared-memory.md)
- [Task execution maintenance](0004-task-execution.md)
- [Shared memory and session observability architecture](../02.architecture/01.descriptions/0004-shared-memory-and-session-observability.md)
- [RUN-0021 Backup and Restore](../../05.operations/03.runbooks/10.platform-and-backup/0021-backup-and-restore.md)
- [Environment constraints](../../../.agents/governance/environment-constraints.md)
