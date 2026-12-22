---
title: 'Service Interface Network Runbook'
version: "0.6.1"
type: operation/runbook
status: draft
owner: '@buenhyden'
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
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

서버 B가 `<서비스>.hy.home.arpa`를 LAN DNS로 풀게 하거나, `restricted-direct` LAN 포트(Loki 3100, Tempo 3200, Alloy OTLP 4317·4318·4322, mng-valkey 26379)를 서버 A 안의 소비자만 쓰게 제한할 때 쓴다. 끝나면 B는 A의 DNS에서 `hy.home.arpa` 이름만 받고, LAN의 다른 호스트는 위 포트에 새 연결을 맺지 못한다.

SSO에만 의존하는 routed backend의 ingress network나 backend binding을 추가·변경·복구할 때도 아래 "SSO 전용 backend ingress 변경" 절을 쓴다.

##### Targets

- 서버 A(`enp4s0` `192.168.0.13`)의 host 설정만 다룬다: `/etc/dnsmasq-hy-home-lan.conf`, `dnsmasq-hy-home-lan.service`, `/usr/local/sbin/lan-port-guard.sh`, `hyhome-lan-port-guard.service`. 원본은 `infra/01-gateway/lan-access/`와 `infra/01-gateway/lan-access/lan-port-guard.sh`다.
- 기존 loopback dnsmasq(`/etc/dnsmasq-hy-home.conf`, `127.0.0.1:5353`)와 systemd-resolved 설정은 바꾸지 않는다.
- 서버 B(Windows `192.168.0.22`)의 클라이언트 설정: 9~12단계의 NRPT 규칙, HOME root CA 신뢰, 이름별 hosts 줄 정리. 소비자별 계약은 원장의 `clients`가 소유한다.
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
| 6 | port guard 설치와 `plan` 확인 | 포트 여섯 개의 DROP 규칙과 `DOCKER-USER` jump | 멈춘다 |
| 7 | `apply`, 지속 unit 설치 | `verify`가 chain과 jump를 출력 | `rollback` |
| 8 | B에서 거부, A 안의 소비자 정상 확인 | B: 3100·3200·4317·4318·4322·26379 실패, 443 성공. `hy-home.k8s` 수집 정상 | `rollback` 후 소유자에게 알림 |
| 9 | B 관리자 PowerShell에서 NRPT 규칙 추가 | `Get-DnsClientNrptRule`에 `.hy.home.arpa` → `192.168.0.13` | `Remove-DnsClientNrptRule`로 되돌린다 |
| 10 | B에서 HOME root CA 신뢰(지문 대조) | 지문이 원장 NET-W03-H03 값과 같고 브라우저·Node가 검증 | 인증서를 저장소에서 지운다 |
| 11 | B 프로그램별 이름·TLS·기능 확인 | OpenClaw OTLP·blog-data·MCP가 기존처럼 동작 | 이름별 hosts 줄을 되살린다 |
| 12 | B의 `hy.home.arpa` 이름별 hosts 줄 정리 | hosts 없이 11단계가 그대로 통과 | 지운 줄을 되살린다 |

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
sudo systemctl enable --now hyhome-lan-port-guard
sudo iptables -S DOCKER-USER
```

8단계 B(PowerShell): `3100,3200,4317,4318,4322,26379,443 | % { Test-NetConnection 192.168.0.13 -Port $_ -InformationLevel Quiet }`는 앞 여섯 개 `False`, 443 `True`여야 한다. A 쪽은 `hy-home.k8s`의 Loki·Tempo·OTLP·Valkey 소비자가 오류 없이 보내는지 그 저장소의 확인 절차로 본다. k3s pod 트래픽은 `cni0`로 들어오므로 `enp4s0` 규칙에 걸리지 않는다.

9~12단계는 서버 B에서 그 프로그램을 실행하는 계정으로 한다(Windows native와 WSL은 신뢰 저장소가 다르다). 9단계는 "관리자 권한으로 실행"한 PowerShell에서만 된다. 일반 창에서는 `NRPT 정보를 로드하지 못했습니다`로 거부된다(2026-11-30 관찰). 3단계 뒤에 실행한다:

```powershell
Add-DnsClientNrptRule -Namespace ".hy.home.arpa" -NameServers "192.168.0.13"
Get-DnsClientNrptRule | Where-Object Namespace -Contains ".hy.home.arpa"
Resolve-DnsName grafana.hy.home.arpa
```

10단계: 서버 A의 `$(mkcert -CAROOT)/rootCA.pem`만 B로 옮긴다(`rootCA-key.pem`은 옮기지 않는다). `Import-Certificate`는 `.cer`를 받으므로 PEM을 바꿔 넣는다. 먼저 이미 신뢰하고 있는지 본다. Windows 저장소의 Thumbprint는 SHA-1이며 HOME root CA는 `D52C07158497B798CF8A84CF7826E47EA72B6D62`다.

```powershell
Get-ChildItem Cert:\CurrentUser\Root, Cert:\LocalMachine\Root | Where-Object Thumbprint -eq 'D52C07158497B798CF8A84CF7826E47EA72B6D62'
scp hyunyoun@192.168.0.13:.local/share/mkcert/rootCA.pem .
certutil -decode rootCA.pem hy-home-root.cer
(Get-PfxCertificate hy-home-root.cer).GetCertHashString('SHA256')   # 원장 지문과 대조
Import-Certificate -FilePath hy-home-root.cer -CertStoreLocation Cert:\CurrentUser\Root
```

Node 프로그램(OpenClaw, MCP client)은 시작 환경에 `NODE_EXTRA_CA_CERTS=<rootCA.pem 경로>`를 두거나 `NODE_USE_SYSTEM_CA=1`로 Windows 저장소를 쓴다. 두 값은 프로세스 시작 때만 읽히므로 설정 뒤 프로그램을 다시 시작한다. WSL은 `/usr/local/share/ca-certificates/hy-home-root.crt`와 `sudo update-ca-certificates`를 쓴다. TLS 검증을 끄지 않는다.

12단계 전에는 hosts 파일이 NRPT보다 먼저 답한다. `Resolve-DnsName`이 한 hosts 줄의 이름들을 CNAME으로 보여 주면 아직 hosts에서 온 답이다. 11단계: OpenClaw OTLP는 Alloy `otlp.openclaw` 수신 지표, blog-data는 export 조회 200과 qdrant-api 결과, MCP client는 `/mcp` 초기화로 본다. 서버 A의 Traefik 접근 로그에서 출발지 `192.168.0.22`의 해당 router 응답 코드로 함께 확인한다.

13단계(수용 확인): 서버 B의 PowerShell 7에서 `infra/09-platform-ops/service-integration/b-acceptance.ps1`을 실행한다. 실제 자격 없이 routed FQDN마다 LAN DNS 응답·TLS 검증·기대 상태를, 그리고 틀린 자격·A 전용 경로·위조 전달 헤더·AAAA·재귀·포트 17개(열려야 할 80·443 포함)를 확인하고 `N PASS, M FAIL`과 `hy-home-b-acceptance.csv`를 남긴다. 서버 A의 Traefik 접근 로그에서 같은 시각의 출발지 `192.168.0.22` 응답 코드로 대조한다.

###### SSO 전용 backend ingress 변경
<!-- core-payload-level:4 -->

`sso-auth@file`만으로 보호되는 backend의 network 연결을 바꿀 때 쓴다. 자체 login·native OIDC·API
credential이 있는 backend는 `edge_net`에 남으므로 이 절의 대상이 아니다.

1. 루트 `docker-compose.yml`에 `<service>_ingress_net`을 `internal: true`와 사용하지 않은 명시
   `10.250.<n>.0/24` subnet으로 선언한다(`10.250.0.0/24`는 예약).
2. Traefik과 그 backend만 이 network에 붙이고 backend label에 `traefik.docker.network: <service>_ingress_net`을
   둔다. backend를 `edge_net`에서 뗀다. backend가 자기 outbound 호출에 다른 peer가 필요하면 그 흐름만 담은
   network를 따로 붙인다.
3. 같은 변경에서 [GDE-0077](../../01.guides/02.gateway-and-networking/0077-ip-address-management.md)의 현재 network map과
   `infra/09-platform-ops/service-integration/interface-policy.json`의 해당 행·flow를 갱신한다.
4. 정적 확인: `bash scripts/validation/validate-docker-compose.sh`,
   `python3 -m unittest tests.validation.test_compose_baseline_gates.NetworkSegmentationContractTests`,
   `python3 scripts/validation/check-interface-policy.py`가 모두 통과한다.
5. runtime 반영은 대상 Traefik·backend 재생성에 대한 별도 승인 뒤에만 한다. 반영 뒤 쿠키 없는 브라우저 요청이
   Keycloak authorization endpoint로 가고 upstream 내용이 노출되지 않는지, Prometheus scrape처럼 그 backend에
   필요한 다른 흐름이 유지되는지 확인한다.
6. 실패하면 변경한 Compose·원장·GDE-0077 행을 직전 커밋으로 되돌리고 같은 승인 범위에서 대상만 다시 만든다.
   network를 지우는 것은 사용 서비스가 모두 떠난 뒤 별도 승인으로 한다.

Compose profile이나 read-only Docker socket mount는 보안 경계가 아니다. 경계는 peer별 network membership과
router 인증이다.

##### Stop Conditions

- `DOCKER-USER` chain이 없거나 firewall backend가 iptables가 아니다.
- 192.168.0.13:53을 다른 프로세스가 이미 쓰고 있다.
- 적용 뒤 `hy-home.k8s` 수집이 실패하거나 관리 세션이 끊긴다.
- B에서 443까지 막힌다.

#### Verification

##### Expected Results

- 각 단계의 명령·시각·종료 코드와 `iptables -S DOCKER-USER` 전후, B의 `Test-NetConnection`·`Resolve-DnsName` 결과를 현재 Task에 기록한다. secret과 전체 렌더링 설정은 기록하지 않는다.
- 재부팅이나 Docker 재시작 뒤 `systemctl status hyhome-lan-port-guard`와 `lan-port-guard.sh verify`가 다시 통과한다.

##### Unverified Conditions

- root 단계와 B 설정은 적용됐다(원장 NET-W02-H01·H02, NET-W03-H03). 다시 설치할 때 각 단계를 다시 확인한다. 적용 전 2026-11-29에 저장소에서 확인한 것은 dnsmasq 설정의 문법과 loopback 시험 포트에서의 응답(A 192.168.0.13, AAAA 없음, 외부 이름 REFUSED), 그리고 `lan-port-guard.sh plan`의 규칙이다.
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

서버 B 쪽 되돌리기(관리자 PowerShell): `Get-DnsClientNrptRule | Where-Object Namespace -Contains ".hy.home.arpa" | Remove-DnsClientNrptRule -Force`, 이름별 hosts 줄 복원. CA 신뢰를 거두려면 `Cert:\CurrentUser\Root`에서 같은 지문의 인증서를 지운다.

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
