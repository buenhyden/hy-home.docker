---
title: "OpenBao Renderer SecretID Delivery"
version: "1.1.3"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "RUN-0103"
parent_ids:
- "POL-0085"
created: "2026-10-28"
next_review_at: "2027-05-13"
---

# OpenBao Renderer SecretID Delivery

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the runbook payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Trigger and Scope

##### Trigger

이 런북은 OpenBao Agent의 renderer AppRole SecretID를 wrapping으로 다시 전달하고 Agent를 다시 시작하는 절차를 다룬다. `agent.hcl` 변경 반영, Agent token 유실, W5 재발급에 쓴다. 공통 상태 점검과 기동·중지는 [RUN-0085](0085-openbao.md)가 소유한다.

Agent 설정이 바뀌어 다시 시작해야 하거나, Agent가 재인증하지 못하거나, maintenance window의 W5에서 SecretID를 다시 전달할 때 사용한다.

##### Targets

- 공통 OpenBao 운영: [RUN-0085](0085-openbao.md)
- [Implementation](../../../../infra/03-security/openbao/docker-compose.yml)과 [version projection](../../../../infra/tech-stack.versions.json)이 런타임 고정 버전을 소유한다.
- [Guide](../../01.guides/04.security-and-secrets/0085-openbao.md), [Policy](../../02.policies/04.security-and-secrets/0085-openbao.md)
- 관장 정책: [POL-0085](../../02.policies/04.security-and-secrets/0085-openbao.md)

- [운영 인덱스](../../README.md)

#### Preflight

##### Authority

승인된 issuer helper가 operator 전용 디렉터리에 설치돼 있어야 하고 현재 OIDC operator credential을 받을 수 있어야 한다. 해당 문장은 Environment에 함께 있으며 credential 값은 기록하지 않는다. issuer/cleanup token role의 권한 범위는 Steps의 Issuer and Cleanup Token Roles에 있다.

##### Environment

OpenBao가 initialized·unsealed이고, 승인된 issuer helper가 operator 전용 디렉터리에 설치돼 있으며, 현재 OIDC operator credential을 받을 수 있어야 한다. 진행 중인 issuance journal이 있으면 그 실행은 이전 발급을 정합화만 하고 새로 발급하지 않으며, 불명확·복수 결과·sealed·권한 거부는 새 발급을 막는다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Delivery Steps: TLS·unseal·renderer ACL의 7개 소비자 KV/version·Agent named volume·RoleID와 journal 디렉터리 준비 | journal 디렉터리는 Agent data/out volume 밖에 영속 보관되며 owner mode 0700이다 | journal과 completion anchor를 따로 삭제·초기화하지 않고 Agent 자동 재시작이나 sink 존재를 준비 완료로 판단하지 않는다 |
| 2 | Delivery Steps: 검토한 전체 commit SHA로 host helper를 operator-private 디렉터리에 설치(`install-renderer-issuer.sh`) | wrapper·Python helper·request shell의 Git blob 세 개만 읽고 mode 0500/0400과 공개 hash receipt를 남긴다 | 기존 목적지와 symlink를 덮어쓰지 않고 쓰기 가능한 checkout 경로를 다시 열어 실행하지 않는다 |
| 3 | Delivery Steps: Agent 중지 후 issuer/cleanup token 발급과 `owner-window.sh agent-restart`로 helper에 전달 | 끝나면 `issue rc`, 최대 90초 기다린 Docker health, `out` 아래 파일의 mode와 이름만 출력한다 | 중간에 실패하면 Agent가 멈춰 있을 수 있으므로 원인을 고친 뒤 다시 실행한다. root·renderer·application token은 helper 입력으로 쓰지 않는다 |
| 4 | Delivery Steps: helper가 Agent를 시작하고 `StartedAt`·TLS·unsealed·fetch/render·KV version sentinel을 검증 | 같은 nonce·생성 시간의 accessor 소비/폐기와 부재를 확인한 뒤에만 completion witness를 기록하며 전체 budget은 240초다 | 전달 성공만으로 journal을 없애지 않는다 |
| 5 | Delivery Steps: SIGTERM/SIGKILL·reboot 후 같은 journal로 재실행해 이전 발급을 정합화 | 그 실행에서는 새 SecretID를 만들지 않고 정확한 단일 accessor만 폐기한다 | 불명확·복수 결과·시간/nonce 불일치·sealed·권한 거부·journal 유실은 실패로 유지하고 새 발급을 차단하며 승인된 관리 신원의 custody/API 대조 복구가 필요하다 |
| 6 | Renderer delivery from an existing integration session: 기존 RUN-0096 세션도 같은 제한 발급자와 response wrapping 사용 | 문서에 기록 없음 | wrapping helper 하나만 사용하고 중복 발급하지 않는다. raw `-field=secret_id` 전달과 root UID volume 수정은 현재 경로가 아니다 |

###### Renderer SecretID Delivery
<!-- core-payload-level:4 -->

Renderer SecretID 전달의 token role, 단계와 journal 계약은 아래와 같다.

###### Issuer and Cleanup Token Roles
<!-- core-payload-level:5 -->

현재 source는 60초 wrapping, issuer/cleanup 분리, 영속 journal을 함께 사용한다.
`operator`는 renderer SecretID를 직접 만들 수 없다. 두 token role은 각각 정확한 policy만
허용하며 5분·비갱신·default policy 없음·explicit max TTL 5분을 요구한다.
[issuer role](../../../../infra/03-security/openbao/config/renderer-issuer-token-role.json),
[cleanup role](../../../../infra/03-security/openbao/config/renderer-cleanup-token-role.json),
[issuer policy](../../../../infra/03-security/openbao/config/policies/renderer-issuer.hcl),
[cleanup policy](../../../../infra/03-security/openbao/config/policies/renderer-cleanup.hcl)를
[RUN-0105](0105-openbao-maintenance-window.md) window의 W1c가 root로 먼저 적용한다. HOME 적용 여부는 별도이며 source를 배포 증거로 쓰지 않는다.
cleanup의 자원 권한은 해당 renderer accessor 목록·조회·폐기뿐이다. 두 token의
`lookup-self`는 정확한 policy·TTL·비갱신 신원을 검사하며 다른 KV나 AppRole을 열지 않는다.

###### Delivery Steps
<!-- core-payload-level:5 -->

1. TLS·unseal·renderer ACL의 7개 소비자 KV/version·정확한 Agent named volume과 RoleID를 준비한다.
   기존 Agent 자동 재시작이나 sink 존재를 준비 완료로 판단하지 않는다. 운영자가 지정한
   journal 디렉터리는 Agent data/out volume 밖에 영속 보관하고 owner mode 0700을 요구한다.
   journal과 completion anchor를 따로 삭제·초기화하지 않는다. 값·token·accessor는 기록하지 않는다.
2. 검토한 전체 commit SHA로 host helper를 operator-private 디렉터리에 설치한다.
   source checkout의 group-writable 경로는 token을 받는 실행 경로로 신뢰하지 않는다.
   installer는 wrapper·Python helper·request shell의 Git blob 세 개만 읽고 mode 0500/0400과 공개 hash receipt를 남긴다.
   기존 목적지와 symlink를 덮어쓰지 않는다. 부모 디렉터리는 운영자가 소유한 0700이어야 한다.

   ```bash
   # issuer_commit과 operator_tools는 owning Task에서 확정한 운영자 입력이다.
   p01_run "$issuer_commit" infra/03-security/openbao/scripts/install-renderer-issuer.sh \
     /home/hyunyoun/data/hy-home.docker "$issuer_commit" "$operator_tools/$issuer_commit"
   ```

   승인 SHA는 checkout의 현재 HEAD와 별개로 owning Task에서 검토한 full commit이다.
   [`p01_run`](0085-openbao.md#reviewed-script-runner)이 저장소 identity와 그 commit을 확인하고
   installer blob을 그 commit에서 꺼내 실행하므로, installer는 승인 commit으로 고정된다. installer가
   검증한 request shell도 token 입력 전에 같은 bytes로 고정한다. 쓰기 가능한 checkout 경로를 다시 열어
   실행하지 않는다.

3. 새 발급 전에 Agent를 중지한다. 현재 operator 인증을 통해
   `auth/token/create/renderer-issuer`와 `auth/token/create/renderer-cleanup`에서
   token을 별도로 발급한다. JSON 입력의 `policies`는 각각 정확한 policy 문자열이며,
   `ttl="5m"`, `explicit_max_ttl="5m"`, `renewable=false`, `no_default_policy=true`를
   함께 요구한다. 발급 응답을 출력하지 않고 보호된 stdin/custody로 처리한다.
   root·renderer·application token을 helper 입력으로 사용하지 않는다. 운영자 token만 숨김
   입력으로 받고, 두 짧은 token은 server 안의 CLI가 만들어 변수로 바로 받으므로 화면에
   나오지 않는다. CLI의 `policies=…`는 문자열로 보내져 operator 정책의 허용 형식과 맞는다.

   [RUN-0105 window 셸](0105-openbao-maintenance-window.md#window-shell-and-path-variables) 규칙대로 깨끗한 환경의 bash에서 실행한다.

   [window script](../../../../infra/03-security/openbao/scripts/owner-window.sh)의 `agent-restart`가
   이 순서를 실행한다. operator credential을 숨김 입력으로 받아 `hy-home-operator` 정책인지 먼저
   확인하고(아니면 Agent를 멈추지 않는다), Agent 중지 → 두 token 발급 → 설치된
   `issue-renderer-secret-id.sh`에 stdin으로 전달한다. image 인자는 OpenBao Compose 파일의 고정
   image 한 줄(두 service가 같아야 함)에서 읽는다. 끝나면 `issue rc`, 최대 90초 기다린 Docker
   health, `out` 아래 파일의 mode와 이름만 출력한다. 중간에 실패하면 Agent가 멈춰 있을 수 있다고
   알리며, 원인을 고친 뒤 다시 실행한다.

   script는 mutable checkout이 아니라 검토한 commit 객체에서
   [`p01_run`](0085-openbao.md#reviewed-script-runner)으로 실행한다.

   ```bash
   issuer_commit=… operator_tools=… agent_volume=… issuance_journal=… \
     p01_run <검토한 40자리 commit> infra/03-security/openbao/scripts/owner-window.sh agent-restart
   ```

   window 안이면 같은 입력을 앞에 붙여
   `issuer_commit=… operator_tools=… agent_volume=… issuance_journal=… bash "$P01_SCRIPT_DIR/owner-window.sh" agent-restart`로
   실행한다. 입력은 Task에 기록한 값이며 셸 변수로만 두면 script가 보지 못한다.

   `agent_volume`와 `issuance_journal`은 Task에 확정한 실제 대상이다. helper는 이미지의
   amd64 manifest·server·Agent volume binding·entrypoint를 확인한다. API 호출 전에
   secret-free version-derived record를 journal에 atomic/fsync 저장한다.
   Docker socket은 host helper만 사용하며 Agent에 주지 않는다. 전달 helper container는
   network none·pull never·UID100·cap drop·read-only를 유지한다.
4. helper가 Agent를 시작하고 새 `StartedAt`·TLS·unsealed·제한 fetch/render와 KV version
   sentinel을 검증한다. 전달 성공만으로 journal을 없애지 않는다. 같은 nonce·생성 시간의
   accessor 소비/폐기와 부재를 확인한 후만 completion witness를 기록한다.
   전체 작업 budget은 240초이며 token 만료 전 여유를 남긴다. consumer 적용은 별도 증거다.
5. SIGTERM/SIGKILL·reboot 후 같은 journal로 재실행하면 먼저 이전 발급을 정합화하고
   그 실행에서는 새 SecretID를 만들지 않는다. 정확한 단일 accessor만 폐기한다.
   전달 후 시작 전에는 stopped 상태를, 시작 후 기록 전에는 발급 이후의 새 generation과
   기능 readiness를 증명한다. 불명확·복수 결과·시간/nonce 불일치·sealed·권한 거부·journal
   유실은 실패로 유지하고 새 발급을 차단한다. 자동으로 journal을 지우거나 광범위 accessor를
   폐기하지 않는다. 해당 상태는 승인된 관리 신원의 custody/API 대조 복구가 필요하다.

###### Journal v2 Contract
<!-- core-payload-level:5 -->

v2 journal(호환 형태)은 `schema_version: 2`, `issuance_id`, 기존 `nonce`를 함께 보관하며 두
identity 값은 같아야 한다. 실제 accessor metadata도 `issuance_schema: "2"`,
`issuance_id`, `sec01_nonce`를 모두 포함한다. v1 journal과 anchor는 version 필드 없이
기존 형태로 보존한다. 정합화 시 journal과 활성 anchor의 version·identity가
정확히 일치하고, accessor metadata가 해당 journal version에서 유도한 전체 metadata와
정확히 일치해야 한다. completion witness는 중단된 정리의 복구를 허용하는 별도 기록이다.
v1/v2 혼합, alias 불일치, 복수 accessor가 있으면 어느 accessor도 폐기하지 말고 중단한다.
이전 발급을 정합화한 같은 실행에서는 새 SecretID를 발급하지 않는다.

###### Journal v3
<!-- core-payload-level:5 -->

journal v3는 commit `4f2e7f9badf2db592de91d20146d68f87a228213`(B4)부터 source에 있다. 실제로
쓰이는 것은 설치된 issuer commit이며 owning Task가 그 값을 기록한다. 2026-10-28에 확인한 설치본은
v2 `422b4adfd`였다. `window-run.sh`는 window의 승인 commit에서 issuer를 설치하므로, 그 뒤의 window가
무엇을 설치했는지는 발급 전에 `owner-window.sh status`의 `schema=`로 확인한다. 설치본이 v2면 위 v2 계약이
적용되고, v3로 바꾸려면 새 commit의 P01 승인과 2단계 설치가 먼저 필요하다.

v3 helper는 새 journal을 `schema_version: 3`으로 쓰고 metadata `issuance_schema`도 `"3"`이다.
단계는 `prepared → issuing → delivered → verified → revoking → complete`이고, 실패하면
`rolling_back → rolled_back`이다.

- **이전 token 보관.** 발급 전에 정지된 Agent sink의 이전 token을 network·log driver 없는
  읽기 전용 container로 읽는다. owner 전용 0600 tmpfs custody(`/run/user/<uid>`)에 두며,
  custody 이름은 server·volume·journal 디렉터리에 묶인다.
- **사전 확인.** 그 token이 살아 있는 renderer AppRole token인지와 revoke-self 권한을 확인한다.
- **기록 범위.** journal에는 token·accessor 대신 이전 token의 생성 시간만 남는다.
- **완료.** 새 generation이 검증되면 이전 token을 revoke-self로 폐기하고 곧바로 custody를 지운다.
- **rollback.** 검증에 실패하면 이전 token은 유지하고, 이 실행이 만든 새 token만 사전 확인 뒤
  revoke-self로 폐기한다.
- **v1/v2 호환.** v1/v2 journal은 그대로 읽는다. `delivered`에서 Agent가 정지되고 SecretID가
  소비되거나 만료된 경우도 helper가 rollback으로 스스로 정합화한다.
- **차단되는 경우.** 다음 경우는 차단되고 owner 대조가 필요하다.
  - reboot로 custody가 사라진 `revoking`
  - 이 실행의 것이 아닌 Agent 시작
  - 살아 있는 이전 generation이 둘 이상인 경우

sink가 이미 지워진 뒤(예: Agent 재시작 후)에는 v3도 이전 token을 회수하지 못한다. 그 token은
갱신되지 않으므로 24시간 period 안에 만료된다.

이 프로토콜은 아직 HOME에서 수행하지 않았다. 운영 실패 시 journal·completion witness·
보호된 snapshot과 관리 인증을 보존한다. 재시작을 반복하거나 오래된 sink를 PASS로 처리하지 않는다.

###### Renderer delivery from an existing integration session
<!-- core-payload-level:4 -->

기존 RUN-0096 세션을 사용할 때도 위 Renderer SecretID Delivery와 같은 제한 발급자와
response wrapping을 사용한다. raw `-field=secret_id` 전달과 root UID로 volume을 고치는
옛 대안은 현재 경로가 아니다. wrapping helper 하나만 사용하고 중복 발급하지 않는다.
기존 세션·root 폐기·integration receipt는 과거 관찰이며 새 P01 결과가 아니다.

##### Stop Conditions

진행 중인 issuance journal이 있으면 이전 발급의 정합화만 하고, 불명확·복수 결과·sealed·권한 거부는 새 발급을 막는다(Environment). v1/v2 혼합, alias 불일치, 복수 accessor가 있으면 어느 accessor도 폐기하지 않고 중단한다(Steps의 Journal v2 Contract). 안전한 진행이 불가능하면 중단하고 @buenhyden에게 연락한다(Escalation).

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

`issue rc=0`, Agent `healthy`, 렌더 파일의 mode와 KV version 일치, issuance anchor `complete`를 확인한다.

역할 경계를 섞지 않는다. OpenBao는 KV v2의 원 secret을 보관하고, Agent는 AppRole token을
`/openbao/agent/token`(0600) sink에 두고 `agent.hcl`이 선택한 승인 template만
`/openbao/out/<consumer>/`(host `${DEFAULT_SECURITY_DIR}/openbao/out`)에 렌더한다. Gateway(Traefik)는
OpenBao UI의 외부 TLS와 라우팅만 맡으며 이 전달 경로에 관여하지 않는다. Docker health나 sink
존재는 render 성공이 아니므로, 렌더 결과는 파일 이름·mode·KV version처럼 값을 드러내지 않는
신호로만 확인한다.

###### Evidence
<!-- core-payload-level:4 -->

Service Checks의 확인 결과를 값 없이 Task에 기록한다. 전달이 실패하면 journal·completion witness·보호된 snapshot과 관리 인증을 보존한다(Recovery or Forward Repair의 Failed Delivery).

##### Unverified Conditions

이 런북에서 아직 관측되지 않은 항목은 다음과 같다.

- Journal v3 프로토콜: 문서는 이 프로토콜을 아직 HOME에서 수행하지 않았다고 기록하며 2026-10-28에 확인한 설치본은 v2였다. 현재 설치본은 `owner-window.sh status`로 확인한다. v3 사용에는 새 commit의 P01 승인과 설치가 필요하고, 수행 뒤 journal 단계와 이전 token 폐기 결과로 검증한다.
- Issuer/cleanup token role의 HOME 적용: 문서는 HOME 적용 여부가 별도이며 source를 배포 증거로 쓰지 않는다고 기록한다. 적용된 role의 `lookup-self` 정책·TTL·비갱신 확인으로 검증한다.
- 실제 전달(`agent-restart`): Agent를 멈추고 SecretID를 발급하는 런타임 변경이며 이 문서에는 실행 결과가 기록되어 있지 않다. `issue rc=0`, Agent `healthy`, 렌더 파일 mode와 KV version 일치, issuance anchor `complete`로 검증한다.
- 중단 뒤 정합화: SIGTERM/SIGKILL·reboot 후 재실행 결과는 이 문서에 기록되어 있지 않다. 단일 accessor 폐기와 journal 상태로 검증한다.
- 소비자 적용과 기존 RUN-0096 세션: consumer 적용은 별도 증거이며 기존 세션·root 폐기·integration receipt는 과거 관찰이지 새 P01 결과가 아니라고 문서에 기록되어 있다.

#### Escalation

##### Next Owner

credential, 파괴적 스토리지 변경, remote 변경, 또는 backup 부재로 안전한 진행이 불가능하면
중단하고 @buenhyden에게 연락한다.

##### Recovery or Forward Repair

복구 상황별 절차는 다음과 같다.

###### Failed Delivery
<!-- core-payload-level:4 -->

전달이 실패하면 journal·completion witness·보호된 snapshot과 관리 인증을 보존한다. 재시작을 반복하거나 오래된 sink를 성공으로 처리하지 않고, 같은 journal로 정합화한 뒤에만 다시 발급한다. 불명확·복수 결과·시간/nonce 불일치·sealed·권한 거부·journal 유실은 새 발급을 막고 custody/API 대조 복구로 넘긴다.

###### Containerd or Docker Restart
<!-- core-payload-level:4 -->

containerd나 Docker 재시작으로 `openbao`가 종료되면 server를 다시 시작하고 수동으로
unseal한다. Agent는 restart policy로 다시 시작되지만 시작 스크립트가 sink를 지우고, SecretID는
이미 소비되었다. 따라서 `no known secret ID`로 인증을 반복하며 `OpenBaoAgentAuthFailure`가
발생한다. 이때 복구 순서는 다음과 같다.

1. server를 다시 시작하고 수동으로 unseal한다.
2. 설치된 issuer로 위 3단계 `agent-restart`를 실행한다.

2026-10-28 사례는 P17 전환 전에 퇴역한 Spec Task가 기록했다.

## 적용과 확인

### 적용 방법

Use the procedures or reading order stated in the role payload.

### 확인 기준

Apply only this document's stated checks and limits; execution, verification and acceptance remain separate.

## 관계와 출처

### 관련 문서

The role payload retains the current owner and dependency references.

### 외부 근거

External basis and its limits remain those stated in the role payload; a citation grants no authority.
