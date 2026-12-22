---
title: "OpenBao Implementation"
version: "1.1.2"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
---

# OpenBao

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

독자는 아래 역할 본문에서 이 문서가 제공하는 정보와 판단을 확인합니다.

### 책임과 적용 범위

적용 대상과 유지 책임은 frontmatter와 역할 본문의 범위 선언이 소유합니다.

## 내용 계약

### 입력과 전제

실제 입력과 전제는 아래 역할 본문의 해당 항목을 따릅니다.

### 본문과 규칙

#### Service

##### Purpose

###### Overview
<!-- core-payload-level:4 -->

secret 제어 평면은 Raft storage와 AppRole Agent를 사용합니다. bootstrap 의존성이며 sealed 컨테이너의 healthcheck 통과가 secret 전달 준비 완료를 의미하지는 않습니다.

Lifecycle: **HOME**. 루트 Compose가 이 정의를 include하며, 명시적 profile이 활성화를 제어합니다.

###### Audience
<!-- core-payload-level:4 -->

구현, 설정, 검증을 검토하는 Operator와 Developer.

###### Scope
<!-- core-payload-level:4 -->

로컬 서비스 정의와 구현 내비게이션을 다룹니다. 운영 통제와 복구는 `GDE-0085`, `POL-0085`, `RUN-0085`(OpenBao 운영 가이드/정책/런북) 소관이며 [문서 인덱스](../../../docs/README.md)를 통해 접근합니다.

###### Structure
<!-- core-payload-level:4 -->

- `config/`: [Agent 설정](config/agent.hcl)과 template 소스를 담은 디렉터리입니다.
- `config/policies/`: 추적되는 ACL 정책입니다. 운영자가 적용하며 컨테이너에 mount하지 않습니다.
  - [renderer](config/policies/renderer.hcl): Agent AppRole이며 렌더링되는 7개 KV data와 해당 metadata 경로를 읽습니다.
  - [operator](config/policies/operator.hcl): `hy-home-operator`, OIDC 사용자용 정책입니다. Prometheus API credential 교체와 Kiali Grafana token 재발급을 포함합니다.
  - [prometheus](config/policies/prometheus.hcl): SEC-002 scrape token이며 `sys/metrics`만 읽습니다.
  - [eso-read-platform](config/policies/eso-read-platform.hcl): hy-home.k8s External Secrets용이며 `secret/platform/{argocd,postgres-app,notifications,prometheus-api,grafana-api,k8s-otlp}`를 읽습니다.
  - [renderer-issuer](config/policies/renderer-issuer.hcl)·[renderer-cleanup](config/policies/renderer-cleanup.hcl): 5분 비갱신 renderer SecretID의 발급·정리용입니다.
  - [k8s-bootstrap](config/policies/k8s-bootstrap.hcl): 수명이 짧은 클러스터 bootstrap token입니다.
  - [backup-snapshot](config/policies/backup-snapshot.hcl): snapshot read와 자기 lookup·renew·revoke만 허용합니다.
  - [wiki-api](config/policies/wiki-api.hcl)·[wiki-worker](config/policies/wiki-worker.hcl)·[wiki-migrator](config/policies/wiki-migrator.hcl): 독립 LLM Wiki(project `hy-home-llm-wiki`)의 AppRole용 정책입니다. migrator 자격은 짧게 쓰는 migration job만 읽고, 상시 실행되는 API와 worker는 읽지 못합니다. `secret/projects/hy-home-llm-wiki/` 아래 정확한 KV 경로만 읽습니다. 아직 적용하지 않았으며 bootstrap 목록에 없습니다. 격리 dev 서버 시험은 `tests/validation/test_wiki_access.py`가 맡습니다.
- [audit rotation](config/logrotate/openbao): 이 HOME의 UID/GID 매핑과 고정 container ID를 검증하는 host 규칙입니다. 실제 등록·schedule·재개방 결과는 Runbook에서 확인합니다.
- [hourly logrotate](config/systemd/logrotate-hourly.conf): host `logrotate.timer` drop-in입니다. 일정만 시간 단위로 바꾸며 owner가 sudo로 설치합니다(RUN-0105 W0).
- [logrotate result](config/systemd/logrotate-result.conf): host `logrotate.service` drop-in입니다. 실행마다 성공 여부를 node-exporter textfile에 써서 `HostLogrotateFailed`·`HostLogrotateNotRunning` 경보가 보게 하며 owner가 sudo로 설치합니다(RUN-0105).
- window overlay: [Traefik](../../01-gateway/traefik/compose.window-ca.override.yml). Compose pin이 CA mount를 이미 갖고 있으며, 이 파일은 Traefik을 2026-10-14의 이전 image로 되돌릴 때만 쓰는 `x-hyhome-overlay` 두 번째 `-f`입니다. Prometheus는 2026-10-20부터 Compose pin에서 CA mount를 갖고 있어 overlay가 없습니다.
- [renderer role helper](./scripts/protected-renderer-roles.py): W1c에서 root로 renderer 정책·token role·AppRole을 `plan` 후 `apply`합니다.
- [window driver](./scripts/window-run.sh): RUN-0105 window의 준비부터 Finish까지를 `owner-window.sh` 단계로 순서대로 실행하며, 실패하면 멈춥니다.
- [restore input producer](./scripts/protected-restore-inputs.py): W3a용 quiescence lease·Agent bundle·보안 receipt·restore contract를 새 0600/0400 파일로 만듭니다.
- [owned build](build/README.md): 인증된 공개 입력과 패치된 Go·x/net로 두 번 빌드해 전체 OCI identity를 비교합니다. 실제 산출물 수용은 별도입니다.
- [renderer request](./scripts/renderer-request.sh): 검증된 메모리 바이트로 실행하며 token은 컨테이너 tmpfs의 보호 파일과 stdin으로 전달합니다.
- [docker-compose.yml](docker-compose.yml)
- [소비자 이관 계약](consumer-migration/README.md): 값 없는 wave·receipt schema와
  합성 검증 경로입니다. 실제 pilot·복구·삭제·회전은 별도 수용 증거가 필요합니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| 내부 API endpoint `https://openbao:${OPENBAO_PORT:-8200}` | `openbao` | Agent, metrics, Gatus, Traefik | 같은 port와 검증된 CA로 TLS 연결하며 SAN `DNS:openbao`와 `IP:127.0.0.1`을 요구한다 | healthcheck `bao status`(interval 15s)로 확인하고 복구는 RUN-0085를 따른다 |
| Agent 렌더링 출력 `openbao-agent-out` (`${DEFAULT_SECURITY_DIR}/openbao/out`) | `openbao-agent` | 이 README는 소비자를 기록하지 않는다. | `agent.hcl`의 template별 `destination`·`perms`로 파일을 렌더링한다 | symlink나 `/openbao/out/` 밖 경로가 있으면 Agent를 시작하지 않으며 healthcheck는 `health-agent.sh`(interval 30s)이다 |
| 공개 secret catalog `secret-catalog.json` | OpenBao 패키지(`secret-catalog.json`과 schema) | catalog CLI `scripts/operations/secret-catalog.py` | 값 없는 공개 분류·보존·미결정 mapping이며 `render`는 `.agent-work/p02-views`에 네 파일만 쓴다 | `COMM-002`와 `COMM-003`의 재생성을 거부하며 실제 명령과 중단 조건은 `RUN-0085`가 소유한다 |

###### Configuration
<!-- core-payload-level:4 -->

| Service | Profiles | Networks | Host ports | Secret references |
| --- | --- | --- | --- | --- |
| `openbao` | `security, secrets, core, local, dev` | `secrets_net, edge_net, obs_net` | 호스트 게시 없음 | Compose Secret 부여 없음; 구성된 bootstrap 파일 메타데이터를 확인하십시오 |
| `openbao-agent` | `security, secrets, core, local, dev` | `secrets_net, obs_net` | 호스트 게시 없음 | Compose Secret 부여 없음; 구성된 bootstrap 파일 메타데이터를 확인하십시오 |

Persistence:

- `openbao-data`: `${DEFAULT_SECURITY_DIR}/openbao/data`
- `openbao-audit`: `${DEFAULT_SECURITY_DIR}/openbao/audit`
- `openbao-agent-data`: `${DEFAULT_SECURITY_DIR}/openbao/agent`
- `openbao-agent-out`: `${DEFAULT_SECURITY_DIR}/openbao/out`

환경 키 이름과 기본값은 Compose와 [공개 환경 예시](../../../.env.example)에 선언되어 있습니다. Compose의 마운트 권한과 healthcheck 명령은 구현을 설명할 뿐이며 설정 검사 통과가 runtime 준비 완료를 증명하지는 않습니다. 비공개 환경 값, credential 파일, 원본 렌더링된 설정은 출력하지 마십시오.

###### P01 native trust and bootstrap
<!-- core-payload-level:5 -->

내부 endpoint는 `https://openbao:${OPENBAO_PORT:-8200}`이며 Agent·metrics·Gatus·Traefik이
같은 port와 검증된 CA를 사용합니다. 외부 custody의 `ca.pem`, `server.pem`,
`server-key.pem`을 `${DEFAULT_SECURITY_DIR}/openbao/tls`에 먼저 준비하며 SAN `DNS:openbao`와 `IP:127.0.0.1`을
요구합니다. 이 source 경로는 실제 인증서 발급/존재를 뜻하지 않습니다.
[start-server](./scripts/start-server.sh), [start-agent](./scripts/start-agent.sh),
[health-agent](./scripts/health-agent.sh), [wrapped reissue](./scripts/issue-renderer-secret-id.sh)가
port/trust·새 인증·제한 fetch/render 경계를 구현합니다.
Agent는 내용이 같은 출력 파일을 다시 쓰지 않으므로 `start-agent.sh`가 시작 때
[agent.hcl](./config/agent.hcl)의 template별 `destination`·`perms`를 읽어 이미 있는 일반 파일에만
`chmod`를 적용합니다. symlink나 `/openbao/out/` 밖 경로가 있으면 Agent를 시작하지 않습니다.
server·Agent·snapshot CLI의 버전은 Compose의 고정 image를 따릅니다. operator의 직접 SecretID
발급을 제거하고 5분 비갱신 issuer/cleanup role로 분리합니다. host helper는 Agent volume 밖의
영속 journal을 API 호출 전에 기록하며 새 process 기능 readiness와 accessor 정합화 후에만
완료합니다. source checkout은 신뢰 설치 경로가 아니므로
[installer](./scripts/install-renderer-issuer.sh)는 승인 commit의 blob에서 읽고,
`RUN-0103`의 operator-private 설치 절차를 따릅니다. checkout의 installer를 직접 실행하지 않습니다.
격리 시험은 HOME 배포·cold boot·독립 custody 확인과 별개입니다. 실제 consumer 적용은 별도입니다.

config-owned HMAC audit는 `openbao-audit`에 기록합니다. 한 backend가 실패하면 audited
요청이 차단될 수 있어 외부 rotation/용량/알림이 필요합니다. HOME custody·cold boot·
실제 복구는 운영 Runbook `RUN-0085`([운영 문서 인덱스](../../../docs/05.operations/README.md))을 따르며
P06 확대 전제입니다. 임시 고정 버전 시험은 HOME 완료 증거가 아닙니다.

###### P01 protected maintenance clients
<!-- core-payload-level:5 -->

[protected-maintenance.py](./scripts/protected-maintenance.py)는 인증된 root ceremony의
보호 입력·custody·중단 경계를 구현합니다. 고정 HTTPS gateway, 숫자 connect IP와 검토된
공개 CA SHA256을 먼저 확인하고 OIDC token과 두 share를 숨겨진 prompt 또는 서로 다른
보호 FD로 받습니다. 디코딩한 root의 별도 self-lookup이 root-only identity를 확인해야
완료를 보고합니다. mutation 이후 cleanup·출력 실패는 `INDETERMINATE`로 보존합니다.
별도 [token helper](./scripts/protected-token-operations.py)는 제한 snapshot token을 발급하고
고정 HOME 대상에 한 번만 전달합니다. root 폐기는 별도의 현재 OIDC 관리자 입력과
600초 이상 TTL을 폐기 직전·직후에 확인해야 완료합니다. 운영 명령은 `RUN-0105`가
소유합니다. [snapshot helper](./scripts/protected-raft-snapshot.py)는 보호 FD token으로
검증·갱신·bounded save를 수행하고 snapshot과 receipt를 덮어쓰기 없이 게시합니다.
저장 후 불확실성에서는 산출물과 lock을 보존하며 writer 정지·offsite·복구는 실행하지 않습니다.
[semantic restore helper](./scripts/protected-semantic-restore.py)는 검토된 snapshot·receipt와
유효한 writer 정지 lease를 고정하고, 선택한 빈 격리 대상에서 복구·canary·Agent 재인증을
검증합니다. 실행 peer와 renderer 3파일·인접 receipt를 검증한 동일 바이트로 구성하며,
한 번의 시도 이후 불확실성에서는 대상과 ledger를 보존합니다. 실제 실행 절차는 `RUN-0105`가
소유합니다. 단위시험 통과는 HOME 복구 성공을 뜻하지 않습니다.
운영자 `buenhyden`은 서로 다른 share와 off-host 보관 준비를 확인했습니다. 실제 현재 인증과
share 입력은 보호 client에서만 처리하며, 준비 확인을 발급·upgrade·semantic restore 성공으로
취급하지 않습니다.

###### P01 versioned issuance journal compatibility
<!-- core-payload-level:5 -->

v3 issuer의 새 발급은 journal 문서에 `schema_version: 3`과 `issuance_id`를 기록합니다.
`issuance_id`는 기존 `nonce`와 같은 값인 호환 별칭이며, accessor metadata에는
`issuance_schema: "3"`, `issuance_id`, 기존 `sec01_nonce`를 함께 기록합니다. 둘의 값은
반드시 같아야 합니다. v2 journal은 값이 `2`인 호환 형태입니다. 과거 v1 journal과 anchor는 version 필드 없이 기존 정확한 형태로
읽을 때 byte를 보존하고, 상태 또는 generation을 갱신할 때도 legacy 형태로 저장합니다.

journal과 활성 anchor는 version·identity가 정확히 일치해야 하며, 실제 accessor metadata는
해당 journal version에서 유도한 전체 metadata와 정확히 일치해야 합니다. v1/v2 혼합,
별칭 불일치, 중복 accessor는 어떤 accessor도 폐기하기 전에 차단합니다. completion witness는
중단된 정리의 복구를 허용하는 별도 기록입니다. 이전 발급을 정합화한 같은 실행은 새 ID를
발급하지 않습니다. 이는 source 계약이며, 실제 HOME 대상·custody·복구 입력은 아직 확정되지
않았습니다.

###### P02 공개 secret catalog
<!-- core-payload-level:5 -->

[secret-catalog.json](secret-catalog.json)과 [schema](secret-catalog.schema.json)는 값 없는
공개 분류·보존·미결정 mapping을 소유합니다. 각 항목의 원본 기록 날짜와 실행 증거를
구분합니다. Agent 전달이 확인된 항목은 `DEPLOYED`로 실제 mount·KV path·field·출력
UID/GID·mode를 기록하고, 나머지는 미확정입니다. `BLOCKED_P01`은 실제 권한이나 전달
완료가 아닙니다.

[catalog CLI](../../../scripts/operations/secret-catalog.py)는 catalog, schema, 기존 공개
secret 표, support matrix 네 추적 입력을 검사합니다. `render`는 승인된
`.agent-work/p02-views` 안에 공개 예시·값 없는 local view·JSON summary·README 네 파일만
씁니다. 해당 staging 파일은 credential 원본이나 운영 파일로 사용하지 않습니다.
실제 명령과 중단 조건은 기존 `RUN-0085`가 소유하며 운영 문서 인덱스를 통해 접근합니다.

canonical `COMM-002`와 source-retired alias `COMM-003`의 재생성을 거부합니다.
alias는 별도 credential 또는 KV 대상을 만들지 않으며 실제 파일 폐기는 SMTP01 소관입니다.
공개 catalog와 합성 검사 통과는 HOME 인증·소비·이관·rotation·복구를 증명하지 않습니다.

###### Security Boundary
<!-- core-payload-level:4 -->

이 서비스 정의에는 `secrets` 참조가 없다. 호스트로 게시하는 포트 선언은 없다. (출처: `infra/03-security/openbao/docker-compose.yml`의 `openbao`, `openbao-agent` 서비스)

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

런타임 고정 값은 [Compose](docker-compose.yml)와 그것이 참조하는 build 소스에 속합니다. [버전 레지스트리](../../../infra/tech-stack.versions.json)는 파생된 Compose 이미지 투영이며 배포 매니페스트가 아닙니다.

##### Selected Start

###### Usage
<!-- core-payload-level:4 -->

Compose, build 소스, 공개 환경 키, secret 참조를 일관되게 유지하십시오. 변경 전에 gateway 인증, 지속성, 리소스 예산, 버전 예외를 검토하십시오. 여기에 명령을 중복 작성하지 말고 기존 운영 subject를 갱신하십시오.

#### Checks

##### Readiness

###### Validation
<!-- core-payload-level:4 -->

저장소 루트에서 문서화된 profile을 선택해 `scripts/validation/validate-docker-compose.sh`를 사용하십시오. 대상 runtime 확인과 승인 후 복구는 소유 운영 Runbook을 사용하십시오. 누락된 마운트, 예기치 않은 노출, 초기화 실패 시 중단하십시오.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

이 서비스의 런북은 다음과 같다.

- RUN-0085: `docs/05.operations/03.runbooks/04.security-and-secrets/0085-openbao.md`
- RUN-0103: `docs/05.operations/03.runbooks/04.security-and-secrets/0103-openbao-renderer-delivery.md`
- RUN-0104: `docs/05.operations/03.runbooks/04.security-and-secrets/0104-openbao-metrics-credential.md`
- RUN-0105: `docs/05.operations/03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md`
- RUN-0106: `docs/05.operations/03.runbooks/04.security-and-secrets/0106-openbao-consumer-catalog.md`

###### Related Documents
<!-- core-payload-level:4 -->

- [인프라 인덱스](../../../infra/README.md)
- [문서 인덱스](../../../docs/README.md)
- [공개 secret 계약](../../../secrets/README.md)

###### Observability and Recovery
<!-- core-payload-level:4 -->

헬스체크: `openbao` 서비스는 `bao status >/dev/null 2>&1` (interval 15s); `openbao-agent` 서비스는 `/bin/sh /openbao/scripts/health-agent.sh` (interval 30s).

## 적용과 확인

### 적용 방법

아래 역할 본문의 절차나 탐색 순서에 따라 사용합니다.

### 확인 기준

해당 문서에 선언된 확인 기준과 한계만 적용하며 실행·검증·인수를 구분합니다.

## 관계와 출처

### 관련 문서

현재 소유자와 의존 문서의 연결은 아래 역할 본문의 링크가 소유합니다.

### 외부 근거

외부 출처와 적용 한계는 아래 역할 본문에 선언된 범위이며 권한을 부여하지 않습니다.
