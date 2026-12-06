---
title: "Cold Start and Reboot Runbook"
version: "1.1.0"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-01"
layer: "operations"
artifact_id: "RUN-0098"
created: "2026-09-25"
next_review_at: "2027-05-13"
---

# Cold Start and Reboot Runbook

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

호스트를 계획된 이유로 재부팅하기 전과 재부팅 직후, HOME Docker Compose 스택과
같은 호스트의 hy-home.k8s(k3d) 컨테이너를 안전한 순서로 다시 세우고, 각 단계
사이의 health gate를 확인할 때 사용한다. 정전이나 예정에 없던 재부팅 뒤 같은
순서로 상태를 점검할 때도 쓴다.

##### Targets

- 과거 구현·리허설 근거: SPEC-0182
  criterion 11, Plan W11,
  Task 0003
- 현재 결정: [POL-0085](../../02.policies/04.security-and-secrets/0085-openbao.md)
- 관련 runbook: [RUN-0085 OpenBao](../04.security-and-secrets/0085-openbao.md),
  [RUN-0021 Backup and Restore](../10.platform-and-backup/0021-backup-and-restore.md),
  [RUN hy-home.k8s Integration](../10.platform-and-backup/0096-k8s-integration.md)

- [Operations index](../../README.md)
- [Implementation: root Compose](../../../../docker-compose.yml),
  [OpenBao Compose](../../../../infra/03-security/openbao/docker-compose.yml),
  [common optimizations](../../../../infra/common-optimizations.yml)

#### Preflight

##### Authority

이 런북은 unseal share, SecretID, root token,
KV 값을 출력하거나 요청하지 않는다; 실제 재부팅 실행은 owner가 감독 아래
수행하며 이 문서의 범위가 아니다.

Unseal 방식은 [POL-0085](../../02.policies/04.security-and-secrets/0085-openbao.md)의
결정을 따른다: 수동 Shamir unseal 유지, share 3개 threshold 2개,
`secrets/security/openbao/openbao_unseal_keys.txt`(SEC-003)에 보관. auto-unseal은
채택되지 않았으므로 이 런북의 모든 단계는 owner가 직접 unseal과 SecretID 전달을
수행한다고 전제한다.

##### Environment

재부팅 전에 확인할 항목:

###### 0. Preconditions (재부팅 전, owner-run)
<!-- core-payload-level:4 -->

재부팅 전에 pgBackRest 백업, Restic 백업, `restic check`을 새로 남긴다.
[RUN-0021](../10.platform-and-backup/0021-backup-and-restore.md) step 4의
`hyhome-backup.service`가 세 가지를 모두 한 번에 수행한다: pgBackRest 백업,
Restic 백업, 그리고 `restic check`(`infra/09-platform-ops/restic/bin/hyhome-backup.sh`
안의 `restic check` 호출).

명령과 기대 결과는 [RUN-0021 step 4](../10.platform-and-backup/0021-backup-and-restore.md#4-run-or-verify-a-backup)를
그대로 사용한다. 실패하면 재부팅을 진행하지 않고
[RUN-0021](../10.platform-and-backup/0021-backup-and-restore.md)의 문제 해결
절차를 따른다(잠금, 디스크 공간, 5 GiB 예산 초과 등).

###### P01 external trust and bootstrap prerequisite
<!-- core-payload-level:4 -->

재부팅 전에 OpenBao 외부 CA/server key 자료, 유효한 RUN-0105 5단계 custody 기록(SPEC-0242, 유효 조건은 POL-0085 위험 비례 재조정)과 제한
재발급 신원을 확인한다. Agent process cache는 새 process/host boot를 넘지 않는다.
[RUN-0103](../04.security-and-secrets/0103-openbao-renderer-delivery.md#renderer-secretid-delivery)의 60초 wrapping 전달 helper를
사용하고, source health·KV version·render·실제 consumer 적용을 구분한다. Keycloak/DB는
기존 Docker Secret bootstrap을 유지하므로 OIDC 발급 경로가 Agent 출력에 의존하지
않는다. 이전 재부팅 receipt는 역사 증거이며 현재 P01 HOME cold boot 성공이 아니다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 재부팅 직후 Docker와 Compose 컨테이너 상태 확인(`docker compose ps -a --format json`) | 예상 지속 실행 service가 복귀하고 job은 의도한 종료 상태다 | 누락·추가·Exited·반복 재시작은 owner와 확인하고 missing/failed service는 service RUN의 승인된 mutation 분기로 처리한다 |
| 2 | Overlay 적용 점검: root `.env`의 `COMPOSE_FILE`이 base만 가리키는지 확인 | `grep -c` 결과가 `1`이거나 `COMPOSE_FILE=` 줄 수가 `0`이다 | 해당 줄을 `COMPOSE_FILE="docker-compose.yml"`로 고치거나 지운다 |
| 3 | Overlay 적용 점검: `OPSFLOW_SECRET_DIR` 설정 확인 | `grep -c '^OPSFLOW_SECRET_DIR=.' .env`가 `1`이다 | 없으면 빈 placeholder가 mount돼 DAG가 읽기 시점에 실패한다 |
| 4 | Overlay 적용 점검: `docker compose --profile workflow config` 렌더링을 값 없이 검증 | `airflow-worker`에 `dev_data_net`·`object_net`·`/run/opsflow`, `n8n-worker`는 `n8n_ollama_net` 없이 `n8n_net`(`ollama` service와 network는 서버 B 이전으로 HOME에 없음), `mng-valkey`에 `mng_valkey_n8n_password` | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | Overlay 적용 점검: 유지보수 overlay는 소유 Runbook의 창 안에서만 적용하고 끝나면 base만으로 다시 만든다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 6 | Overlay 적용 점검: 서비스 재생성은 별도 승인 작업으로 처리 | `.env` 편집만으로 실행 중 컨테이너는 바뀌지 않는다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 7 | 데이터와 인증 기반(`mng-pg`, `mng-valkey`, Traefik, Keycloak) 확인과 종료 청결 로그 확인 | `mng-pg`는 `accepting connections`, 나머지 세 컨테이너는 `healthy`, 로그에는 `database system was shut down at …`만 나온다 | `not properly shut down`이나 `tini` 오류는 이전 종료가 깨끗하지 않았던 것이다. 안정되지 않으면 OIDC 로그인 단계가 실패한다 |
| 8 | OpenBao sealed 상태와 Agent 재시작 상태 확인(`bao status`) | 시작 뒤 `bao status`로 sealed/unsealed를 구분하며 sealed 종료 코드 2는 `unhealthy`다 | `Exited (255)`이면 `docker start openbao`로 시작한 뒤 4단계로 간다 |
| 9 | Owner unseal: 숨김 프롬프트로 share 2개 입력(`bao operator unseal`) | 두 번째 명령 뒤 `Sealed  false`이고 시작·종료 시간을 Task에 기록한다 | unseal이 실패하면 중단한다 |
| 10 | Owner OIDC 로그인(role `home-admin`) | 결과 정책이 `default`와 `hy-home-operator`뿐이고 `root`가 아니다 | Keycloak이 `healthy`가 아니면 이 로그인은 실패한다 |
| 11 | Wrapped SecretID 발급과 Agent 전달(owner-run, 60초 이내) | `health-agent.sh` exit 0, unsealed, token lookup, template 출력과 KV 값·version 일치, 파일 권한 0640/0600 | RUN-0103의 실패 처리를 따르고 replay·만료 시 새 wrap을 재발급한다 |
| 12 | hy-home.k8s(k3d) 컨테이너와 External Secrets 확인 | External Secrets Operator pod가 `Running`이고 `k3d-hyhome` 네트워크에는 `k3d-hyhome-*` 컨테이너만 있다 | 컨테이너가 없으면 cluster inventory와 이전 stop 의도를 확인하고 중단한다 |

실행 중인 checkout의 저장소 root에서 명령을 수행한다. secret file, unseal share,
SecretID, token, 렌더링된 Compose model을 출력하지 않는다. 현재 Task에 host·project·
승인된 profile/service와 재부팅 전 expected container 집합을 기록한다.

###### 1. Docker와 Compose 컨테이너 (재부팅 직후)
<!-- core-payload-level:4 -->

지속 실행 service는 선택한 template의 `restart: unless-stopped` 등 실제 선언을
따른다. 초기화·migration 같은 one-shot job의 `restart: "no"`는 자동 복귀 대상이
아니다. Docker daemon은 각 container의 실제 restart policy와 이전 중지 상태에
따라 복귀시킨다. 전체 선언이나 과거 실행 수를 현재 expected 집합으로 간주하지 않는다.

Docker 자체의 부팅 활성화는 이 저장소가 아니라 host systemd 설정에 있다.

> Historical evidence (not current authority; source: Git history):
> Source: `c26bc8026254dffd7d51fc45b4081a1f80f855f2`, RUN-0098 step1, 2026-09-25.
> 2026-09-25 host에서 `systemctl is-enabled docker.service docker.socket`은 둘 다
> `enabled`였다.

재부팅 전에 같은 명령으로 다시 확인한다.

Daemon이 개별 컨테이너를 되살리는 방식은 각 서비스의 `depends_on: condition:
service_healthy`(예: `openbao-agent`가 `openbao`를, `mng-valkey-exporter`가
`mng-valkey`를 기다리는 것)를 다시 평가하지 않는다; 그 조건은 `docker compose up`이
새로 컨테이너를 만들 때만 적용된다. 재부팅 뒤에는 아래 순서대로 각 service의 health와 readiness를
확인한다. `docker compose up -d`는 단순 순서 검사가 아니라 생성·시작·재생성 및
선택에 따라 init job 실행을 일으킬 수 있다. missing/failed service는 해당 owner가
정확한 project/profile/service와 dependency를 확인하고 service RUN의 승인된
mutation 분기로 처리한다. 저장소에 재부팅 직후 전체 `up -d`를 실행하는 systemd
단위는 없다.

```bash
docker compose ps -a --format json
```

예상 결과: 현재 project의 예상 지속 실행 service가 복귀하고 job은 의도한 종료
상태다. 누락·추가·Exited·반복 재시작은 owner와 확인한다. `start_period`는 실패
계수의 유예 기간이며 시작 완료 SLA가 아니다. 상태 JSON의 이름·상태만 기록한다.

###### Overlay 적용 점검 절차
<!-- core-payload-level:4 -->

규칙과 등록부는 [POL-0078](../../02.policies/01.common/0078-compose-profile-vocabulary.md#home-compose-overlay-등록부와-적용-규칙)이 소유한다. 이 절은 절차만 둔다. 값은 출력하지 않는다.

1. root `.env`의 `COMPOSE_FILE`이 base만 가리키는지 센다. 둘 중 하나여야 한다.
   `grep -c '^COMPOSE_FILE="\?docker-compose.yml"\?$' .env`가 `1`이거나,
   `grep -c '^COMPOSE_FILE=' .env`가 `0`이다. 그 밖이면 해당 줄을 `COMPOSE_FILE="docker-compose.yml"`로
   고치거나 지운다. 선택기는 그 밖의 값을 `compose_file_overlay_forbidden`으로 거부한다.
2. Opsflow Worker의 보호 디렉터리를 쓰려면 `.env`에 `OPSFLOW_SECRET_DIR=<저장소 밖 경로>`를 둔다
   (`grep -c '^OPSFLOW_SECRET_DIR=.' .env`가 `1`). 없으면 추적된 빈 placeholder가 mount돼 DAG가 읽기 시점에 실패한다.
3. 렌더링을 값 없이 검증한다. 결과는 이미지·망·mount 대상만 출력한다.

```bash
docker compose --profile workflow config --format json | python3 -c '
import json, sys
for n, s in json.load(sys.stdin)["services"].items():
    if n in ("airflow-worker", "airflow-scheduler", "n8n-worker", "mng-valkey"):
        print(n, s.get("image"), sorted(s.get("networks") or []),
              sorted(v.get("target", "") for v in s.get("volumes", [])),
              sorted(x["source"] for x in s.get("secrets", [])))'
```

   기대: `airflow-worker`에 `dev_data_net`·`object_net`·`/run/opsflow`, `n8n-worker`는 `n8n_ollama_net` 없이 `n8n_net`, `mng-valkey`에 `mng_valkey_n8n_password`.
4. 유지보수 overlay는 소유 Runbook이 정한 창 안에서만 `docker compose -f docker-compose.yml -f <overlay> ...`로
   적용하고, 끝나면 base만으로 해당 서비스를 승인된 창에서 다시 만든다.
5. 서비스 재생성은 별도 승인 작업이다. `.env` 편집만으로 실행 중 컨테이너는 바뀌지 않는다.

###### 2. 데이터와 인증 기반: `mng-pg`, `mng-valkey`, Traefik, Keycloak
<!-- core-payload-level:4 -->

이 service들은 이후 OpenBao OIDC·hy-home.k8s 기능의 기반이다. `mng-pg`는
`mng_data_net`의 관리 DB 경로를 사용한다. 모든 기반 service가 `secrets_net`과
`edge_net`을 공유한다고 가정하지 않고 해당 Compose membership을 확인한다.

```bash
docker exec mng-pg sh -c 'pg_isready -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
docker inspect --format '{{.State.Health.Status}}' mng-valkey traefik keycloak
```

예상 결과: `mng-pg`는 `accepting connections`; 나머지 세 컨테이너는
`healthy`. Keycloak의 healthcheck는 `interval 15s`/`timeout 30s`로
`/health/ready`를 확인한다. 이 단계가 안정되지 않으면 이후의 OIDC 로그인
단계(4)가 실패한다.

종료가 깨끗했는지도 확인한다. `mng-pg`·`dev-pg`의 init은 root로, 서버는
`postgres`로 돌므로 init이 신호를 전달하려면 `KILL` capability가 있어야 한다.
2026-11-09 재부팅에서는 이 capability가 없어 init이 `Operation not permitted`로
죽었고 PostgreSQL이 체크포인트 없이 끝나 부팅 뒤 crash recovery(fsync)에 약
24분이 걸렸다. DB 템플릿의 `stop_grace_period`는 60초다.

```bash
docker logs --since 30m mng-pg 2>&1 | grep -E 'was shut down at|not properly shut down|tini'
```

예상 결과: `database system was shut down at …`만 나온다. `not properly shut down`이나
`tini` 오류가 있으면 이전 종료가 깨끗하지 않았던 것이다.

###### 3. OpenBao: sealed 상태와 Agent 재시작 상태 확인
<!-- core-payload-level:4 -->

`infra/03-security/openbao/docker-compose.yml`의 `openbao` healthcheck는
`bao status`의 종료 코드 0(unsealed)만 healthy로 본다
(`interval 15s`, `timeout 10s`, `retries 10`, `start_period 20s`).
sealed(2) 상태에서는 새 `docker compose up`의 `openbao-agent`가 `service_healthy` 의존성을 통과하지 못한다. Docker daemon의 기존 컨테이너 자동 재시작은 이 의존성을 재평가하지 않아 Agent가 먼저 시작할 수 있다.

```bash
docker inspect --format '{{.State.Health.Status}}' openbao
docker compose exec -T openbao bao status
```

예상 결과: OpenBao가 시작한 뒤 `bao status`로 sealed/unsealed를 구분한다.
sealed의 종료 코드 2는 서버가 살아 있어도 `unhealthy`인 상태다. 4단계의 owner unseal 뒤
서버 health가 회복되어야 새 Compose 기동의 Agent가 시작된다. 기존 Agent의 daemon 자동 재시작은 먼저 일어날 수 있고, 새 entrypoint는 이전 token sink를 제거하고 새 wrapped SecretID를 요구하므로
현재 인증·renewal·렌더링을 별도로 검증한다. 재부팅 뒤 새 SecretID 필요 여부는 RUN-0085로 판단한다.

`openbao`가 `Exited (255)`로 남아 있으면 Docker가 그 컨테이너를 수동 중지로 기록한
것이다. `docker kill`은 HUP처럼 멈추지 않는 신호에도 이 표시를 남겨
`unless-stopped`가 재부팅 뒤 컨테이너를 되살리지 않는다. 2026-11-09까지 audit
logrotate가 매일 `docker kill --signal=HUP`을 보내 이 상태였고, 지금은
`docker exec … kill -HUP 1`을 쓴다. 남아 있으면 `docker start openbao`로 시작한 뒤
4단계로 간다.

###### 4. Owner unseal (대화형, hidden input)
<!-- core-payload-level:4 -->

[RUN-0085](../04.security-and-secrets/0085-openbao.md)의 수동 unseal 계약을 따른다. 기존
초기화된 storage를 사용하며 bootstrap/init·root 재발급을 시작하지 않는다: share 2개(threshold)를 대화형 터미널의 숨김 프롬프트에
붙여넣는다. share를 인자로 넘기지 않는다.

```bash
docker compose exec openbao bao operator unseal
docker compose exec openbao bao operator unseal
docker compose exec -T openbao bao status
```

예상 결과: 두 번째 명령 뒤 `Sealed  false`. 이 단계는 owner가 직접 수행하며
시간(시작·종료)을 현재 Task에 기록한다.

###### 5. Owner OIDC 로그인
<!-- core-payload-level:4 -->

[RUN-0085 Human Login](../04.security-and-secrets/0085-openbao.md#human-login-and-normal-root-recovery)의
[guide](../../01.guides/04.security-and-secrets/0085-openbao.md)를 따라 role `home-admin`으로
OIDC 로그인한다. 결과 정책이 `default`와 `hy-home-operator`뿐이고 `root`가
아님을 확인한다. Keycloak(2단계)이 `healthy`가 아니면 이 로그인은 실패한다.

###### 6. Wrapped SecretID 발급과 Agent 전달 (owner-run, 60초 이내)
<!-- core-payload-level:4 -->

[RUN-0103 Renderer SecretID Delivery](../04.security-and-secrets/0103-openbao-renderer-delivery.md#renderer-secretid-delivery)의
현재 `host stop Agent → hidden issuer input/helper → TTL 내 start Agent → health` 절차와 검증 항목 전체를 실행한다. UI 로그인만으로 발급자 신원을 대신하지 않는다.
제한 issuer가 60초 wrapping token을 전달하며, 내부 SecretID 설정은 10분·1회지만 고정 버전의 만료 결함 때문에 TTL 거부를 완료로 취급하지 않는다([RUN-0105 Current candidate and preserved residual](../04.security-and-secrets/0105-openbao-maintenance-window.md#current-candidate-and-preserved-residual)).
wrap 만료 전에 Agent를 시작하고 replay·만료 시 새 wrap을 재발급한다.

```bash
docker exec openbao-agent sh /openbao/scripts/health-agent.sh
```

exit 0, unsealed, token lookup, `agent.hcl`의 각 template 출력과 KV 값·version 일치, `.txt` 출력 0640·`.version` 출력 0600 권한을 확인한다.
raw 로그·token·렌더링 값 대신 시각·version·일치 boolean만 현재 Task에 기록한다.
SecretID 파일 부재나 옛 sink의 존재로 성공을 판정하지 않는다. 실제 소비자 적용은
별도 증거이며 P01에서 mount를 바꾸지 않는다.

###### 7. hy-home.k8s(k3d) 컨테이너
<!-- core-payload-level:4 -->

k3d 클러스터 노드는 같은 호스트의 Docker 컨테이너(`k3d-hyhome-*`)로 돈다.
이 저장소에는 k3d 노드의 시작을 규정하는 문서나 systemd 단위가 없다.

> Historical evidence (not current authority; source: Git history):
> Source: `c26bc8026254dffd7d51fc45b4081a1f80f855f2`, RUN-0098 step7, 2026-09-25.
> 2026-09-25
> host에서 `k3d-hyhome-server-0`, `agent-0`~`agent-2`, `serverlb`의 재시작 정책은
> 모두 `unless-stopped`였으므로 Docker daemon이 시작하면 함께 돌아온다.

재부팅 전
`docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' <name>`으로 다시 확인하고,
재부팅 뒤 아래로 확인한다.

```bash
docker ps --format '{{.Names}} {{.Status}}' | grep '^k3d-hyhome-'
```

없으면 현재 cluster inventory와 이전 stop 의도를 확인하고 중단한다. 기존 cluster
시작이 승인된 경우에만 hy-home.k8s owner가 그 저장소 절차에 따라
`k3d cluster start hyhome`을 실행한다. 이는 상태 변경이며 cluster 재구축 권한은 아니다.
클러스터가 떠 있으면, [hy-home.k8s 통합 runbook](../10.platform-and-backup/0096-k8s-integration.md)의
읽기 전용 확인을 사용해 External Secrets 동기화를 확인한다. 위 통합 runbook이 기록한 대로
hy-home.k8s의 External Secrets는 Kubernetes auth로 OpenBao를 읽으므로, 4단계
unseal 전에는 동기화하지 못한다.

```bash
# 이미 승인된 KUBECONFIG/context를 사용한다. kubeconfig write는 실행하지 않는다.
kubectl get pods -A | grep -i external-secrets
docker network inspect k3d-hyhome --format '{{range .Containers}}{{.Name}} {{end}}'
```

예상 결과: External Secrets Operator pod가 `Running`이고, 이후 owner가
[0096 runbook](../10.platform-and-backup/0096-k8s-integration.md)의 7단계
(fresh ESO 인증/동기화와 선택 consumer 검증)을 이어서 확인한다.
Prometheus 시리즈 count나 pod Running만으로 클러스터 전체 건강을 선언하지 않는다. `k3d-hyhome` 네트워크에는 `k3d-hyhome-*` 컨테이너만 있어야
한다.

###### 타이밍 요약
<!-- core-payload-level:4 -->

| 단계 | 근거 | 예상 소요 |
| --- | --- | --- |
| 1. Docker/Compose 컨테이너 복귀 | 각 서비스 healthcheck `start_period` | 현재 선택·host 상태에 따라 달라짐. 2026-09-30 리허설의 약 16.5분 daemon 복귀/약19분 healthy는 아래 과거 기록에만 적용되며 현재 SLA가 아님 |
| 3. OpenBao sealed 및 Agent 상태 확인 | `openbao` healthcheck `interval 15s`, `start_period 20s` | health 상태와 실제 unsealed/auth 결과를 각각 관찰; 고정 완료 시간 없음 |
| 4. Owner unseal | 대화형, 소요 시간은 owner 입력 속도에 좌우 | **owner 확인 필요**; 현재 Task에 기록 |
| 6. Wrapped SecretID 발급과 전달 | wrapping TTL 60초; 내부 SecretID 10분, 1회용 | wrap 만료 전에 시작 |
| 7. hy-home.k8s 확인 | k3d 컨테이너 자체 기동 시간 문서화 안 됨 | **owner 확인 필요** |

###### 엔진·daemon 재시작 뒤 의존 순서 재기동
<!-- core-payload-level:4 -->

Docker Engine이나 containerd를 재시작한 뒤에는 모든 컨테이너가 HDD에서 한꺼번에 올라와 IO 압력이 크게 오른다. 2026-12-06 Docker Engine 패키지 갱신(D-UPGRADE W4) 뒤 재시작 폭주가 있었다: `oauth2-proxy` 11회, `gatus` 11회, `kafbat-ui` 7회, `firecrawl-api` 5회. 같은 IO 압력에서 첫 `agent-restart`는 `rolled_back`으로 끝났다. 다음 순서로 기동을 확인한다.

1. 공유 DB와 Valkey(`mng-pg`, `dev-pg`, `mng-valkey`, `dev-valkey`)가 `healthy`인지 먼저 확인한다.
2. 그다음 소비자(`oauth2-proxy`, `gatus`, `kafbat-ui`, `firecrawl-api` 등)를 확인한다. 재시작을 반복하는 소비자는 의존 대상이 `healthy`가 된 뒤 그 서비스만 다시 시작한다.
3. OpenBao는 4단계 unseal로 연다. IO 압력(`/proc/pressure/io`의 `some avg10`)이 약 40 아래로 내려간 뒤 6단계 RUN-0103 `agent-restart`를 실행한다. 압력이 계속 높으면 k3d 클러스터를 잠시 멈춘 뒤 실행하고 다시 시작한다.

##### Stop Conditions

0단계 백업이나 `restic check`이 실패하면 재부팅을 진행하지 않는다. 4단계 unseal이 실패하면 중단한다. 6단계 SecretID 전달이 실패하거나 시간을 넘기면 RUN-0103의 실패 처리를 따른다. 7단계에서 `k3d-hyhome-*` 컨테이너가 없으면 현재 cluster inventory와 이전 stop 의도를 확인하고 중단한다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

단계별 기대 결과는 지속 실행 service의 복귀와 job의 의도한 종료 상태, 재부팅 직후 `bao status`가 sealed(종료 코드 2, `unhealthy`)를 보고하고 unseal 뒤 `Sealed false`, `k3d-hyhome-*` 컨테이너 Up이다. 과거 실행 기록은 아래와 같다.

###### Verification Record
<!-- core-payload-level:4 -->

아래 표는 2026-09-30 실행 기록을 원문 그대로 보존한 것이다. 새로운 리허설은
현재 Task에 별도 기록하며 이 표가 현재 readiness나 실행 권한을 제공하지 않는다.

> Historical evidence (not current authority; source: Git history):
> Source: `c26bc8026254dffd7d51fc45b4081a1f80f855f2`, RUN-0098 Verification Record, 2026-09-30.

<!-- Historical evidence table (not current authority; source: Git history). -->

| Date | Stage | Start | End | Result |
| --- | --- | --- | --- | --- |
| 2026-09-30 | 0. Preconditions | 09:37:52 KST | 09:39:07 KST | PASS: pgBackRest diff, two Restic snapshots, `restic check` no errors |
| 2026-09-30 | 1. Docker and containers | 09:44:30 KST (boot) | 10:03:53 KST | PASS: `docker.service` active at 10:01:23 (started 09:44:47; the API did not answer while it restored containers); the 54 containers running before are back, none missing or extra; five dependants of Keycloak and the DB restarted 4-5 times, then all healthy |
| 2026-09-30 | 2. `mng-pg`, `mng-valkey`, Traefik, Keycloak | 10:03:53 KST | 10:03:53 KST | PASS: accepting connections; three healthy |
| 2026-09-30 | 3. OpenBao sealed start | 09:45:14 KST | 10:03:53 KST | PASS: `openbao` and `openbao-agent` healthy, `Sealed true` |
| 2026-09-30 | 4-5. Unseal and OIDC login (owner) | not recorded | before 10:10:05 KST | PASS: `Sealed false`, active leader; owner reported the `home-admin` login |
| 2026-09-30 | 6. SecretID delivery (owner, RUN-0085) | before 10:30:27 KST | 10:30:29 KST | PASS: Agent restarted 10:30:27, `authentication successful` 10:30:29, SecretID `consumed`, token renewed, no error after the restart |
| 2026-09-30 | 7. k3d | 10:03:53 KST | 10:31 KST | PASS: five `k3d-hyhome-*` Up, 38 pods Running; `vault-backend` revalidated `Ready=True` at 10:11:17 after the unseal, and all six ExternalSecrets `SecretSynced` |

###### Evidence
<!-- core-payload-level:4 -->

각 단계의 실행 시각, `docker ps`/`docker inspect`/`bao status`의 상태 문자열,
grep 결과(개수만)를 현재 Task에 기록한다. 원문 로그, secret 값, unseal share,
SecretID, token 값은 기록하지 않는다.

##### Unverified Conditions

이 런북에서 아직 관측되지 않은 항목은 다음과 같다.

- 현재 재부팅의 단계별 결과: 이 문서에는 2026-09-30 실행 기록(Verification Record)만 과거 증거로 보존되어 있고 현재 readiness나 실행 권한을 제공하지 않는다. 새 리허설 결과는 현재 Task의 시각·상태 문자열 기록으로 검증한다.
- Overlay 렌더링과 서비스 재생성: 서비스 재생성은 별도 승인 작업이며 이 문서에는 실행 결과가 기록되어 있지 않다.
- Owner unseal, OIDC 로그인, wrapped SecretID 전달: owner가 직접 수행하는 단계이며 현재 실행 결과는 문서에 기록되어 있지 않다. `Sealed false`와 `health-agent.sh` exit 0으로 검증한다.
- k3d 컨테이너 시작과 External Secrets 동기화: 시작에는 별도 승인이 필요하며 소요 시간은 문서에 "owner 확인 필요"로 남아 있다. ESO pod `Running`과 hy-home.k8s 0096 runbook의 7단계 확인으로 검증한다.
- 데이터 integrity와 복원 가능성, pod Running 이상의 클러스터 전체 건강은 이 문서의 검사로 증명되지 않는다.

#### Escalation

##### Next Owner

Unseal share, SecretID, root token 발급 승인이 필요하거나, k3d 자동 시작
여부처럼 이 런북이 owner 확인으로 남긴 항목이 실제로 막히면 @buenhyden에게
알린다.

##### Recovery or Forward Repair

- 4단계(unseal)가 실패하면 중단하고 [RUN-0085](../04.security-and-secrets/0085-openbao.md)의 credential·
  cluster 상태 진단과 owner escalation을 따른다. unseal 실패만으로 Raft snapshot을
  복원하지 않는다. 데이터 손상 근거와 별도 복구 승인이 있을 때만 격리된 restore를 사용한다.
- 6단계(SecretID 전달)가 실패하거나 시간을 넘기면
  [RUN-0103](../04.security-and-secrets/0103-openbao-renderer-delivery.md#renderer-secretid-delivery)의 실패 처리를 따라 새
  SecretID를 발급한다. CLI 세션이 끝났으면 그 절차의 1단계부터 다시 시작한다.
  Agent volume의 `role_id`를 유지한다. 새 entrypoint가 이전 token sink를 제거하므로
  그 파일을 복사해 인증을 되살리지 않는다.
- 0단계의 백업이 실패한 상태로 재부팅을 강행하지 않는다: 재부팅 전 backup과
  `restic check`이 성공할 때까지 재시도한다.
- 데이터베이스나 OpenBao의 복구(스냅샷 복원)는 각각
  [RUN-0021](../10.platform-and-backup/0021-backup-and-restore.md)과
  [RUN-0085](../04.security-and-secrets/0085-openbao.md)가 소유한다.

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
