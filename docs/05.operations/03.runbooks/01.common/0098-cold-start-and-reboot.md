---
title: "Cold Start and Reboot Runbook"
version: "1.3.5"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-30"
layer: "operations"
artifact_id: "RUN-0098"
created: "2026-09-25"
next_review_at: "2027-05-13"
---

# Cold Start and Reboot Runbook

## Trigger and Scope

### Trigger

호스트를 계획된 이유로 재부팅하기 전과 재부팅 직후, HOME Docker Compose 스택과
같은 호스트의 hy-home.k8s(k3d) 컨테이너를 안전한 순서로 다시 세우고, 각 단계
사이의 health gate를 확인할 때 사용한다. 정전이나 예정에 없던 재부팅 뒤 같은
순서로 상태를 점검할 때도 쓴다.

### Targets

- 과거 구현·리허설 근거: P17 전환 전에 퇴역한 Spec의 기록
- 현재 결정: [POL-0085](../../02.policies/04.security-and-secrets/0085-openbao.md)
- 관련 runbook: [RUN-0085 OpenBao](../04.security-and-secrets/0085-openbao.md),
  [RUN-0021 Backup and Restore](../10.platform-and-backup/0021-backup-and-restore.md),
  [RUN hy-home.k8s Integration](../10.platform-and-backup/0096-k8s-integration.md)

- [Operations index](../../README.md)
- [Implementation: root Compose](../../../../docker-compose.yml),
  [OpenBao Compose](../../../../infra/03-security/openbao/docker-compose.yml),
  [common optimizations](../../../../infra/common-optimizations.yml)

## Preflight

### Authority

이 런북은 unseal share, SecretID, root token,
KV 값을 출력하거나 요청하지 않는다; 실제 재부팅 실행은 owner가 감독 아래
수행하며 이 문서의 범위가 아니다.

Unseal 방식은 [POL-0085](../../02.policies/04.security-and-secrets/0085-openbao.md)의
결정을 따른다: 수동 Shamir unseal 유지, share 3개 threshold 2개,
`secrets/security/openbao/openbao_unseal_keys.txt`(SEC-003)에 보관. auto-unseal은
채택되지 않았으므로 이 런북의 모든 단계는 owner가 직접 unseal과 SecretID 전달을
수행한다고 전제한다.

### Environment

재부팅 전에 확인할 항목:

#### 0. Preconditions (재부팅 전, owner-run)

재부팅 전에 pgBackRest 백업, Restic 백업, `restic check`을 새로 남긴다.
[RUN-0021](../10.platform-and-backup/0021-backup-and-restore.md) step 4의
`hyhome-backup.service`가 세 가지를 모두 한 번에 수행한다: pgBackRest 백업,
Restic 백업, 그리고 `restic check`(`infra/09-platform-ops/restic/bin/hyhome-backup.sh`
안의 `restic check` 호출).

명령과 기대 결과는 [RUN-0021 step 4](../10.platform-and-backup/0021-backup-and-restore.md#4-run-or-verify-a-backup)를
그대로 사용한다. 실패하면 재부팅을 진행하지 않고
[RUN-0021](../10.platform-and-backup/0021-backup-and-restore.md)의 문제 해결
절차를 따른다(잠금, 디스크 공간, `BACKUP_STATE_MAX_GIB` 예산 초과 등).

#### P01 external trust and bootstrap prerequisite

재부팅 전에 OpenBao 외부 CA/server key 자료, 유효한 RUN-0105 5단계 custody 기록(유효 조건은 POL-0085 위험 비례 재조정)과 제한
재발급 신원을 확인한다. Agent process cache는 새 process/host boot를 넘지 않는다.
[RUN-0103](../04.security-and-secrets/0103-openbao-renderer-delivery.md#renderer-secretid-delivery)의 60초 wrapping 전달 helper를
사용하고, source health·KV version·render·실제 consumer 적용을 구분한다. Keycloak/DB는
기존 Docker Secret bootstrap을 유지하므로 OIDC 발급 경로가 Agent 출력에 의존하지
않는다. 이전 재부팅 receipt는 역사 증거이며 현재 P01 HOME cold boot 성공이 아니다.

## Procedure

### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 재부팅 직후 Docker와 Compose 컨테이너 상태 확인(`docker compose ps -a --format json`) | 예상 지속 실행 service가 복귀하고 job은 의도한 종료 상태다 | 누락·추가·Exited·반복 재시작은 owner와 확인하고 missing/failed service는 service RUN의 승인된 mutation 분기로 처리한다 |
| 2 | Overlay 적용 점검: root `.env`의 `COMPOSE_FILE`이 base만 가리키는지 확인 | `grep -c` 결과가 `1`이거나 `COMPOSE_FILE=` 줄 수가 `0`이다 | 해당 줄을 `COMPOSE_FILE="docker-compose.yml"`로 고치거나 지운다 |
| 3 | Overlay 적용 점검: `OPSFLOW_SECRET_DIR` 설정 확인 | `grep -c '^OPSFLOW_SECRET_DIR=.' .env`가 `1`이다 | 없으면 빈 placeholder가 mount돼 DAG가 읽기 시점에 실패한다 |
| 4 | Overlay 적용 점검: `docker compose --profile workflow --profile mng config` 렌더링을 값 없이 검증 | `airflow-worker`에 `dev_data_net`·`object_net`·`/run/opsflow`, `n8n-worker`는 `n8n_ollama_net` 없이 `n8n_net`(`ollama` service와 network는 서버 B 이전으로 HOME에 없음), `mng-valkey`에 `mng_valkey_n8n_password` | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | Overlay 적용 점검: 유지보수 overlay는 소유 Runbook의 창 안에서만 적용하고 끝나면 base만으로 다시 만든다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 6 | Overlay 적용 점검: 서비스 재생성은 별도 승인 작업으로 처리 | `.env` 편집만으로 실행 중 컨테이너는 바뀌지 않는다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 7 | 데이터와 인증 기반(`mng-pg`, `mng-valkey`, Traefik, Keycloak) 확인과 종료 청결 로그 확인 | `mng-pg`는 `accepting connections`, 나머지 세 컨테이너는 `healthy`, 로그에는 `database system was shut down at …`만 나온다 | `not properly shut down`이나 `tini` 오류는 이전 종료가 깨끗하지 않았던 것이다. 안정되지 않으면 OIDC 로그인 단계가 실패한다 |
| 8 | OpenBao sealed 상태와 Agent 재시작 상태 확인(`bao status`) | 시작 뒤 `bao status`로 sealed/unsealed를 구분하며 sealed 종료 코드 2는 `unhealthy`다 | `Exited (255)`이면 `docker start openbao`로 시작한 뒤 4단계로 간다 |
| 9 | Owner unseal: 숨김 프롬프트로 share 2개 입력(`bao operator unseal`) | 두 번째 명령 뒤 `Sealed  false`이고 시작·종료 시간을 Task에 기록한다 | unseal이 실패하면 중단한다 |
| 10 | Owner OIDC 로그인(role `home-admin`) | 결과 정책이 `default`와 `hy-home-operator`뿐이고 `root`가 아니다 | Keycloak이 `healthy`가 아니면 이 로그인은 실패한다 |
| 11 | Wrapped SecretID 발급과 Agent 전달(owner-run, 60초 이내) | `health-agent.sh` exit 0, unsealed, token lookup, template 출력과 KV 값·version 일치, 파일 권한 0640/0600 | RUN-0103의 실패 처리를 따르고 replay·만료 시 새 wrap을 재발급한다 |
| 12 | hy-home.k8s(k3d) 컨테이너와 External Secrets 확인 | External Secrets Operator pod가 `Running`이고 `k3d-hyhome` 네트워크에는 `k3d-hyhome-*` 컨테이너만 있다 | 컨테이너가 없으면 cluster inventory와 이전 stop 의도를 확인하고 중단한다. `k3d-hyhome-server-0`만 멈춰 있으면 아래 "k3d 서버의 주소 충돌"을 따른다 |

실행 중인 checkout의 저장소 root에서 명령을 수행한다. secret file, unseal share,
SecretID, token, 렌더링된 Compose model을 출력하지 않는다. 현재 Task에 host·project·
승인된 profile/service와 재부팅 전 expected container 집합을 기록한다.

#### 1. Docker와 Compose 컨테이너 (재부팅 직후)

지속 실행 service는 선택한 template의 `restart: unless-stopped` 등 실제 선언을
따른다. 초기화·migration 같은 one-shot job의 `restart: "no"`는 자동 복귀 대상이
아니다. Docker daemon은 각 container의 실제 restart policy와 이전 중지 상태에
따라 복귀시킨다. 전체 선언이나 과거 실행 수를 현재 expected 집합으로 간주하지 않는다.

Docker 자체의 부팅 활성화는 이 저장소가 아니라 host systemd 설정에 있다.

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

#### Overlay 적용 점검 절차

규칙과 등록부는 [POL-0078](../../02.policies/01.common/0078-compose-profile-vocabulary.md#home-compose-overlay-등록부와-적용-규칙)이 소유한다. 이 절은 절차만 둔다. 값은 출력하지 않는다.

1. root `.env`의 `COMPOSE_FILE`이 base만 가리키는지 센다. 둘 중 하나여야 한다.
   `grep -c '^COMPOSE_FILE="\?docker-compose.yml"\?$' .env`가 `1`이거나,
   `grep -c '^COMPOSE_FILE=' .env`가 `0`이다. 그 밖이면 해당 줄을 `COMPOSE_FILE="docker-compose.yml"`로
   고치거나 지운다. 선택기는 그 밖의 값을 `compose_file_overlay_forbidden`으로 거부한다.
2. Opsflow Worker의 보호 디렉터리를 쓰려면 `.env`에 `OPSFLOW_SECRET_DIR=<저장소 밖 경로>`를 둔다
   (`grep -c '^OPSFLOW_SECRET_DIR=.' .env`가 `1`). 없으면 추적된 빈 placeholder가 mount돼 DAG가 읽기 시점에 실패한다.
3. 렌더링을 값 없이 검증한다. 결과는 이미지·망·mount 대상만 출력한다.

```bash
docker compose --profile workflow --profile mng config --format json | python3 -c '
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

#### 2. 데이터와 인증 기반: `mng-pg`, `mng-valkey`, Traefik, Keycloak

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
단계(5)가 실패한다.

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

#### 3. OpenBao: sealed 상태와 Agent 재시작 상태 확인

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

#### 4. Owner unseal (대화형, hidden input)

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

#### 5. Owner OIDC 로그인

[RUN-0085 Human Login](../04.security-and-secrets/0085-openbao.md#human-login-and-normal-root-recovery)의
[guide](../../01.guides/04.security-and-secrets/0085-openbao.md)를 따라 role `home-admin`으로
OIDC 로그인한다. 결과 정책이 `default`와 `hy-home-operator`뿐이고 `root`가
아님을 확인한다. Keycloak(2단계)이 `healthy`가 아니면 이 로그인은 실패한다.

#### 6. Wrapped SecretID 발급과 Agent 전달 (owner-run, 60초 이내)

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

#### 7. hy-home.k8s(k3d) 컨테이너

k3d 클러스터 노드는 같은 호스트의 Docker 컨테이너(`k3d-hyhome-*`)로 돈다.
이 저장소에는 k3d 노드의 시작을 규정하는 문서나 systemd 단위가 없다.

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

#### 호스트의 메모리와 쓰기 설정

부팅할 때 컨테이너가 한꺼번에 뜨거나 이미지를 빌드하면 HDD 쓰기와 스왑이 몰린다. 다음 두 설정은 이를 줄이려는 것이며,
부팅할 때마다 적용된다. 소스는 `infra/09-platform-ops/host-tuning/`이고 설치는 owner가 한다. 재시작은 필요 없다.

- `91-hyhome-writeback.conf`: 메모리에 쌓이는 쓰기를 512 MB로 제한하고 128 MB부터 쓰기 시작한다. 메모리 한도가 있는
  컨테이너의 몫은 더 작으므로, 큰 복원이나 적재가 느려지는지 본다.
- `hyhome-zswap.conf`: 스왑으로 나갈 page를 먼저 메모리에서 압축한다. 스왑 파일은 그대로 쓴다.

```bash
sudo install -o root -g root -m 0644 infra/09-platform-ops/host-tuning/91-hyhome-writeback.conf /etc/sysctl.d/
sudo install -o root -g root -m 0644 infra/09-platform-ops/host-tuning/hyhome-zswap.conf /etc/tmpfiles.d/
sudo sysctl -p /etc/sysctl.d/91-hyhome-writeback.conf
sudo systemd-tmpfiles --create /etc/tmpfiles.d/hyhome-zswap.conf
grep . /sys/module/zswap/parameters/{enabled,compressor}
```

예상 결과: `enabled`는 `Y`, `compressor`는 `zstd`이다.

되돌리기:

```bash
sudo rm /etc/sysctl.d/91-hyhome-writeback.conf /etc/tmpfiles.d/hyhome-zswap.conf
sudo sysctl -w vm.dirty_ratio=20 vm.dirty_background_ratio=10
echo N | sudo tee /sys/module/zswap/parameters/enabled
```

압력과 처리량은 Grafana `Infrastructure/host-health`, 디스크 사용률은 `Infrastructure/node-exporter`에서 비교한다. 2026-12-27~29의
HDD 사용률은 평균 39%, p95 92%였다.

#### 빌드와 시험의 상한

2026-12-30에 상한 없는 Android 빌드와 컨테이너 시험이 겹쳐 스왑이 차고 HDD가 약 15분 막혔다. k3s의 DB 조회 하나가 76초 걸렸고 파드 21개가 준비되지 않았다.
이 호스트에서 하는 빌드와 무거운 시험은 저장소와 상관없이 `hyhome-build`로 실행한다. 설치는 owner가 하며 sudo와 재시작은 필요 없다.

- `hyhome-build.slice`: 안에서 도는 것을 모두 합쳐 메모리 6 GB, 스왑 0, CPU 6개로 제한한다. 메모리를 넘기면 그 빌드만 종료된다.
- `hyhome-build`: 상한이 적용되지 않았거나, 쓸 수 있는 메모리가 9 GB보다 적거나, 디스크 대기(1분 평균)가 10% 이상이거나, Gradle·Kotlin
  상주 프로세스나 다른 빌드가 있으면 시작하지 않고 75로 끝난다. 끝나면 빌드가 남긴 상주 프로세스도 종료한다.

```bash
install -D -m 0644 infra/09-platform-ops/host-tuning/hyhome-build.slice ~/.config/systemd/user/hyhome-build.slice
install -D -m 0755 infra/09-platform-ops/host-tuning/hyhome-build ~/.local/bin/hyhome-build
systemctl --user daemon-reload
systemctl --user show hyhome-build.slice -p MemoryMax -p MemorySwapMax
hyhome-build true && echo ok
```

예상 결과: `MemoryMax=6442450944`, `MemorySwapMax=0`, `ok`. 쓰는 방법은 원래 명령 앞에 붙이는 것이다: `hyhome-build ./gradlew assembleDebug`.

막지 못하는 것:

- 컨테이너와 이미지 빌드는 Docker가 실행하므로 이 상한 밖이다. 시험 컨테이너는 `--memory`, `--memory-swap`(같은 값), `--cpus`를 주고, 이미지 빌드는 한가할 때 하나씩 한다.
- 시작할 때만 여유를 본다. HDD 읽기와 쓰기에는 양의 상한이 없고 가장 낮은 우선순위만 준다.
- `hyhome-build`를 붙이지 않고 실행한 명령은 막지 않는다.

2026-12-30 18:50에 설치했고, 상한이 적용된 것과 남은 프로세스가 종료되는 것을 작은 명령으로 확인했다. 6 GB로 Android 빌드가 끝나는지는 확인하지 않았다. 종료되면 Gradle의 JVM 메모리와 동시 작업 수를 먼저 줄인다.

되돌리기: `rm ~/.config/systemd/user/hyhome-build.slice ~/.local/bin/hyhome-build && systemctl --user daemon-reload`.

#### k3d 서버의 주소 충돌

`k3d-hyhome-server-0`만 `Exited`이고 오류가 `Address already in use`이면, 먼저 켜진 다른 k3d 컨테이너가 서버의 고정 주소를 가져간 것이다. k3d는 서버에만 고정 주소를 주기 때문이며, 스스로 회복되지 않는다. 2026-12-28 Docker 패키지 교체 뒤에 있었다.

```bash
docker inspect k3d-hyhome-server-0 --format '{{.State.Error}} {{json .NetworkSettings.Networks}}'
docker network inspect k3d-hyhome --format '{{range .Containers}}{{.Name}} {{.IPv4Address}}{{println}}{{end}}'
```

- **회복**: 서버의 고정 주소를 가진 컨테이너를 멈추고, 서버를 시작한 뒤, 그 컨테이너를 다시 시작한다. 승인된 시작이다.
- **예방**: 나머지 네 컨테이너(agent 셋과 `serverlb`)도 지금 쓰는 주소로 고정한다. 클러스터를 다시 만들면 풀리므로 다시 한다. 한 번에 하나씩, 노드가 `Ready`가 된 뒤 다음으로 간다. 승인된 변경이다.

```bash
C=k3d-hyhome-agent-0
IP=$(docker inspect "$C" --format '{{(index .NetworkSettings.Networks "k3d-hyhome").IPAddress}}')
echo "$C $IP" && docker stop "$C" && docker network disconnect k3d-hyhome "$C" &&
  docker network connect --ip "$IP" k3d-hyhome "$C" && docker start "$C"
```

예상 결과: `docker inspect`의 `IPAMConfig`에 그 주소가 있고 `kubectl get nodes`가 모두 `Ready`이다. 2026-12-29에 임시 네트워크에서 같은 충돌을 재현해, 고정한 뒤에는 나쁜 순서로 켜도 충돌하지 않는 것을 확인했다. 같은 날 10:30~10:34 KST에 실제 클러스터의 agent 셋과 `serverlb`에 하나씩 적용했고, 그때마다 노드 넷이 모두 `Ready`였다. 고정한 뒤의 Docker 재시작이나 재부팅은 아직 관찰하지 않았다. 클러스터를 다시 만들면 고정이 사라지므로 다시 적용한다.

#### 타이밍 요약

| 단계 | 근거 | 예상 소요 |
| --- | --- | --- |
| 1. Docker/Compose 컨테이너 복귀 | 각 서비스 healthcheck `start_period` | 현재 선택·host 상태에 따라 달라짐. 2026-09-30 리허설에서는 daemon 복귀 약 16.5분, healthy 약 19분이었으며 현재 SLA가 아님 |
| 3. OpenBao sealed 및 Agent 상태 확인 | `openbao` healthcheck `interval 15s`, `start_period 20s` | health 상태와 실제 unsealed/auth 결과를 각각 관찰; 고정 완료 시간 없음 |
| 4. Owner unseal | 대화형, 소요 시간은 owner 입력 속도에 좌우 | **owner 확인 필요**; 현재 Task에 기록 |
| 6. Wrapped SecretID 발급과 전달 | wrapping TTL 60초; 내부 SecretID 10분, 1회용 | wrap 만료 전에 시작 |
| 7. hy-home.k8s 확인 | k3d 컨테이너 자체 기동 시간 문서화 안 됨 | **owner 확인 필요** |

#### 엔진·daemon 재시작 뒤 의존 순서 재기동

Docker Engine이나 containerd를 재시작한 뒤에는 모든 컨테이너가 HDD에서 한꺼번에 올라와 IO 압력이 크게 오른다. 2026-12-06 Docker Engine 패키지 갱신(퇴역한 Spec의 업그레이드 Task) 뒤 재시작 폭주가 있었다: `oauth2-proxy` 11회, `gatus` 11회, `kafbat-ui` 7회, `firecrawl-api` 5회. 같은 IO 압력에서 첫 `agent-restart`는 `rolled_back`으로 끝났다. 다음 순서로 기동을 확인한다.

재시작 전에 두 가지를 지킨다.

- **부팅 직후에는 Docker를 다시 시작하지 않는다.** 2026-12-28에 부팅 34초 뒤 재시작하자 dockerd가 제때 멈추지 못해 강제 종료됐고 컨테이너 41개가 멈춘 채 남았다. 모든 컨테이너가 돌아온 뒤에 한다.
- **멈춤 대기 시간을 10분으로 둔다.** 호스트의 `/etc/systemd/system/docker.service.d/20-stop-timeout.conf`가 `TimeoutStopSec=600`을 정한다. `systemctl show docker -p TimeoutStopUSec`가 `10min`이어야 한다. 기본값 90초는 이 디스크에서 모자란다.

재시작 전에 `docker ps --format '{{.Names}}' | sort`를 저장해 두면, 뒤에 돌아오지 않은 컨테이너를 바로 찾을 수 있다.

1. 공유 DB와 Valkey(`mng-pg`, `dev-pg`, `mng-valkey`, `dev-valkey`)가 `healthy`인지 먼저 확인한다.
2. 그다음 소비자(`oauth2-proxy`, `gatus`, `kafbat-ui`, `firecrawl-api` 등)를 확인한다. 재시작을 반복하는 소비자는 의존 대상이 `healthy`가 된 뒤 그 서비스만 다시 시작한다.
3. OpenBao는 4단계 unseal로 연다. IO 압력(`/proc/pressure/io`의 `some avg10`)이 약 40 아래로 내려간 뒤 6단계 RUN-0103 `agent-restart`를 실행한다. 압력이 계속 높으면 k3d 클러스터를 잠시 멈춘 뒤 실행하고 다시 시작한다.
4. `k3d-hyhome-server-0`이 켜졌는지 본다. 멈춰 있으면 위 "k3d 서버의 주소 충돌"을 따른다.
5. cAdvisor는 Docker보다 먼저 켜지면 컨테이너를 보지 못한다. 상태 검사가 이를 알아채 1~2분 안에 스스로 다시 시작한다. `CadvisorBlind`가 15분 넘게 남으면 `docker restart cadvisor`를 실행한다.

### Stop Conditions

0단계 백업이나 `restic check`이 실패하면 재부팅을 진행하지 않는다. 4단계 unseal이 실패하면 중단한다. 6단계 SecretID 전달이 실패하거나 시간을 넘기면 RUN-0103의 실패 처리를 따른다. 7단계에서 `k3d-hyhome-*` 컨테이너가 없으면 현재 cluster inventory와 이전 stop 의도를 확인하고 중단한다.

## Verification

### Expected Results

단계별 기대 결과는 지속 실행 service의 복귀와 job의 의도한 종료 상태, 재부팅 직후 `bao status`가 sealed(종료 코드 2, `unhealthy`)를 보고하고 unseal 뒤 `Sealed false`, `k3d-hyhome-*` 컨테이너 Up이다. 마지막 전체 리허설 결과는 아래 Verification Record에 요약한다.

#### Verification Record

새로운 리허설은 현재 Task에 별도 기록하며, 아래 요약은 현재 readiness나 실행 권한을 제공하지 않는다.

가장 최근의 완료된 전체 리허설은 2026-09-30 실행으로, 0단계 사전 조건부터 7단계 k3d 확인까지 모두 PASS였다. 단계별 소요의 참고값은 위 타이밍 요약에 있으며 현재 SLA가 아니다.

#### Evidence

각 단계의 실행 시각, `docker ps`/`docker inspect`/`bao status`의 상태 문자열,
grep 결과(개수만)를 현재 Task에 기록한다. 원문 로그, secret 값, unseal share,
SecretID, token 값은 기록하지 않는다.

### Unverified Conditions

이 런북에서 아직 관측되지 않은 항목은 다음과 같다.

- 현재 재부팅의 단계별 결과: 이 문서에는 2026-09-30 리허설 요약만 있고 현재 readiness나 실행 권한을 제공하지 않는다. 새 리허설 결과는 현재 Task의 시각·상태 문자열 기록으로 검증한다.
- Overlay 렌더링과 서비스 재생성: 서비스 재생성은 별도 승인 작업이며 이 문서에는 실행 결과가 기록되어 있지 않다.
- Owner unseal, OIDC 로그인, wrapped SecretID 전달: owner가 직접 수행하는 단계이며 현재 실행 결과는 문서에 기록되어 있지 않다. `Sealed false`와 `health-agent.sh` exit 0으로 검증한다.
- k3d 컨테이너 시작과 External Secrets 동기화: 시작에는 별도 승인이 필요하며 소요 시간은 문서에 "owner 확인 필요"로 남아 있다. ESO pod `Running`과 hy-home.k8s 0096 runbook의 7단계 확인으로 검증한다.
- 호스트의 메모리와 쓰기 설정: 2026-12-29 15:28에 설치해 두 값과 zswap `Y`·`zstd`를 확인했다. 효과와 재부팅 뒤의 적용은 아직 관찰하지 않았다.
- 데이터 integrity와 복원 가능성, pod Running 이상의 클러스터 전체 건강은 이 문서의 검사로 증명되지 않는다.

## Escalation

### Next Owner

Unseal share, SecretID, root token 발급 승인이 필요하거나, k3d 자동 시작
여부처럼 이 런북이 owner 확인으로 남긴 항목이 실제로 막히면 @buenhyden에게
알린다.

### Recovery or Forward Repair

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
