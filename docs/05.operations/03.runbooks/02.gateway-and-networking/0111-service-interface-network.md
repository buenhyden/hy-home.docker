---
title: 'Service Interface Network Runbook'
version: 0.1.0
type: operation/runbook
status: draft
owner: '@buenhyden'
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: '2026-11-29'
layer: operations
artifact_id: RUN-0111
created: '2026-11-29'
next_review_at: '2027-05-27'
---

# Service Interface Network Runbook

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

#### Trigger and Scope

##### Trigger

서버 B가 `<서비스>.hy.home.arpa`를 LAN DNS로 풀게 하거나, `restricted-direct` LAN 포트(Loki 3100, Tempo 3200, Alloy OTLP 4317·4318, mng-valkey 26379)를 서버 A 안의 소비자만 쓰게 제한할 때 쓴다. 끝나면 B는 A의 DNS에서 `hy.home.arpa` 이름만 받고, LAN의 다른 호스트는 위 포트에 새 연결을 맺지 못한다.

##### Targets

- 서버 A(`enp4s0` `192.168.0.13`)의 host 설정만 다룬다: `/etc/dnsmasq-hy-home-lan.conf`, `dnsmasq-hy-home-lan.service`, `/usr/local/sbin/lan-port-guard.sh`, `hyhome-lan-port-guard.service`. 원본은 `infra/01-gateway/lan-access/`와 `infra/01-gateway/lan-access/lan-port-guard.sh`다.
- 기존 loopback dnsmasq(`/etc/dnsmasq-hy-home.conf`, `127.0.0.1:5353`)와 systemd-resolved 설정은 바꾸지 않는다.
- 서버 B의 NRPT 규칙·CA 신뢰·hosts 정리는 NET-W03이 소유한다.
- 정책 정본: [POL-0111](../../02.policies/02.gateway-and-networking/0111-service-interface-network.md). 분류 원장은 `infra/09-platform-ops/service-integration/interface-policy.json`이다.

#### Preflight

##### Authority

서버 A의 root 권한이 필요하고 소유자 @buenhyden이 직접 실행한다. 이 runbook은 secret을 읽지 않는다. 실행 전 SSH 관리 세션을 하나 더 열어 둔다(규칙은 22번 포트를 건드리지 않지만 복구 경로를 남긴다).

##### Environment

읽기 전용으로 시작 상태를 기록한다.

```bash
cd ~/data/hy-home.docker
ss -Hlntu | grep -E '192\.168\.0\.13:53 |:5353 '   # LAN 53은 비어 있어야 한다
sudo ufw status | head -3                           # active이면 2단계의 allow가 필요하다
sudo iptables -S DOCKER-USER                        # 적용 전 규칙을 Task에 기록
docker info --format '{{json .FirewallBackend}}'    # Driver가 iptables여야 한다
```

nftables backend이면 이 runbook을 멈춘다. iptables 규칙을 그대로 옮기지 않는다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | LAN DNS 설정 설치와 문법 확인 | `dnsmasq: syntax check OK.` | 설치한 파일을 지우고 멈춘다 |
| 2 | UFW가 active이면 LAN에서 53 허용 | 규칙 추가 | 규칙을 지우고 멈춘다 |
| 3 | `dnsmasq-hy-home-lan` 시작 | `192.168.0.13:53` UDP·TCP listen | `systemctl disable --now` 후 로그 확인 |
| 4 | A에서 이름 확인 | A는 `192.168.0.13`, AAAA 없음, 외부 이름 REFUSED | 3단계 롤백 |
| 5 | B에서 이름 확인(NET-W03이 NRPT 설정 후) | B의 기본 resolver로 `192.168.0.13` | NET-W03에 인계 |
| 6 | port guard 설치와 `plan` 확인 | 포트 다섯 개의 DROP 규칙과 `DOCKER-USER` jump | 멈춘다 |
| 7 | `apply`, 지속 unit 설치 | `verify`가 chain과 jump를 출력 | `rollback` |
| 8 | B에서 거부, A 안의 소비자 정상 확인 | B: 3100·3200·4317·4318·26379 실패, 443 성공. `hy-home.k8s` 수집 정상 | `rollback` 후 소유자에게 알림 |

1·3단계 명령:

```bash
sudo install -m 0644 infra/01-gateway/lan-access/dnsmasq-hy-home-lan.conf /etc/dnsmasq-hy-home-lan.conf
sudo dnsmasq --test --conf-file=/etc/dnsmasq-hy-home-lan.conf
sudo install -m 0644 infra/01-gateway/lan-access/dnsmasq-hy-home-lan.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now dnsmasq-hy-home-lan
ss -Hlntu | grep '192.168.0.13:53 '
```

2단계(UFW active일 때만): `sudo ufw allow from 192.168.0.0/24 to 192.168.0.13 port 53 comment 'hy.home.arpa LAN DNS'`.

4단계: 서버 A에서 Python으로 LAN 주소에 직접 묻는다.

```bash
python3 - <<'PY'
import socket, struct
def ask(name, qtype):
    q = b''.join(bytes([len(p)]) + p.encode() for p in name.split('.')) + b'\0'
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(3)
    s.sendto(struct.pack('>HHHHHH', 7, 0x0100, 1, 0, 0, 0) + q + struct.pack('>HH', qtype, 1), ('192.168.0.13', 53))
    r = s.recv(512); return r[3] & 15, struct.unpack('>H', r[6:8])[0]
for name, t in [('grafana.hy.home.arpa', 1), ('grafana.hy.home.arpa', 28), ('example.com', 1)]:
    print(name, t, 'rcode=%d answers=%d' % ask(name, t))
PY
```

기대: `grafana` A는 rcode 0·answers 1, AAAA는 rcode 0·answers 0, `example.com`은 rcode 5.

5단계 B(PowerShell): `Resolve-DnsName grafana.hy.home.arpa -Server 192.168.0.13`. 기본 resolver 적용은 NET-W03의 NRPT 규칙(`.hy.home.arpa` → `192.168.0.13`)이 맡는다.

6·7단계:

```bash
sudo install -m 0755 infra/01-gateway/lan-access/lan-port-guard.sh /usr/local/sbin/lan-port-guard.sh
sudo /usr/local/sbin/lan-port-guard.sh plan
sudo /usr/local/sbin/lan-port-guard.sh apply
sudo install -m 0644 infra/01-gateway/lan-access/hyhome-lan-port-guard.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable hyhome-lan-port-guard
sudo iptables -S DOCKER-USER
```

8단계 B(PowerShell): `3100,3200,4317,4318,26379,443 | % { Test-NetConnection 192.168.0.13 -Port $_ -InformationLevel Quiet }`는 앞 다섯 개 `False`, 443 `True`여야 한다. A 쪽은 `hy-home.k8s`의 Loki·Tempo·OTLP·Valkey 소비자가 오류 없이 보내는지 그 저장소의 확인 절차로 본다. k3s pod 트래픽은 `cni0`로 들어오므로 `enp4s0` 규칙에 걸리지 않는다.

##### Stop Conditions

- `DOCKER-USER` chain이 없거나 firewall backend가 iptables가 아니다.
- 192.168.0.13:53을 다른 프로세스가 이미 쓰고 있다.
- 적용 뒤 `hy-home.k8s` 수집이 실패하거나 관리 세션이 끊긴다.
- B에서 443까지 막힌다.

#### Verification

##### Expected Results

- 각 단계의 명령·시각·종료 코드와 `iptables -S DOCKER-USER` 전후, B의 `Test-NetConnection`·`Resolve-DnsName` 결과를 SPEC-0273 TSK-0002에 기록한다. secret과 전체 렌더링 설정은 기록하지 않는다.
- 재부팅이나 Docker 재시작 뒤 `systemctl status hyhome-lan-port-guard`와 `lan-port-guard.sh verify`가 다시 통과한다.

##### Unverified Conditions

- 이 runbook의 root 단계는 아직 서버 A에서 실행되지 않았다. 2026-11-29에 저장소에서 확인한 것은 dnsmasq 설정의 문법과 loopback 시험 포트에서의 응답(A 192.168.0.13, AAAA 없음, 외부 이름 REFUSED), 그리고 `lan-port-guard.sh plan`의 규칙이다.
- Docker 재시작 시 `DOCKER-USER`의 jump 유지는 관찰하지 않았다. unit의 `PartOf=docker.service`가 다시 적용하는지 재시작 뒤 확인한다.

#### Escalation

##### Next Owner

root 단계는 @buenhyden, B 쪽 resolver와 CA는 NET-W03, 통합 수용은 NET-W04가 받는다.

##### Recovery or Forward Repair

```bash
sudo /usr/local/sbin/lan-port-guard.sh rollback
sudo systemctl disable --now hyhome-lan-port-guard dnsmasq-hy-home-lan
sudo rm /etc/systemd/system/hyhome-lan-port-guard.service /etc/systemd/system/dnsmasq-hy-home-lan.service /etc/dnsmasq-hy-home-lan.conf
sudo systemctl daemon-reload
```

롤백은 데이터를 바꾸지 않는다. loopback DNS와 Docker가 만든 규칙은 그대로 남는다.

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
