---
title: "LAN 접근 호스트 설정"
version: "1.0.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-02"
created: "2026-11-29"
---

# LAN 접근 호스트 설정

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

서버 A(`192.168.0.13`)의 Compose 밖 host 설정 원본입니다. 서버 B가
`<서비스>.hy.home.arpa`를 LAN DNS로 풀게 하고, `restricted-direct` LAN 포트를
서버 A 안의 소비자만 쓰게 제한합니다. 규칙과 분류는 `POL-0111` Service Interface
Network Policy, 설치와 롤백은 `RUN-0111`이 소유하며 둘 다
[문서 진입점](../../../docs/README.md)에서 찾습니다.

###### Audience
<!-- core-payload-level:4 -->

서버 A host 설정을 적용하는 운영자와 LAN 소비자 연결을 검토하는 담당자입니다.

###### Scope
<!-- core-payload-level:4 -->

이 폴더의 파일은 저장소에 있을 뿐 서버에 자동 설치되지 않습니다. root 단계는
소유자가 `RUN-0111`로 실행합니다. 기존 loopback dnsmasq(`127.0.0.1:5353`)와
Docker가 만든 iptables 규칙은 바꾸지 않습니다.

###### Structure
<!-- core-payload-level:4 -->

- [dnsmasq-hy-home-lan.conf](dnsmasq-hy-home-lan.conf): `192.168.0.13:53`에서 `hy.home.arpa`만 답하는 설정. 재귀·상위 서버·다른 이름 응답이 없습니다.
- [dnsmasq-hy-home-lan.service](dnsmasq-hy-home-lan.service): 위 설정을 실행하는 systemd unit.
- [lan-port-guard.sh](lan-port-guard.sh): `HYHOME-LAN-GUARD` chain의 `plan`·`apply`·`verify`·`rollback`. `plan`만 root 없이 실행된다.
- [hyhome-lan-port-guard.service](hyhome-lan-port-guard.service): Docker 시작 뒤 `/usr/local/sbin/lan-port-guard.sh apply`를 실행하고 정지 시 `rollback`하는 oneshot unit.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| LAN DNS `192.168.0.13:53` UDP·TCP | `dnsmasq-hy-home-lan` | 서버 B의 NRPT 규칙(`.hy.home.arpa`) | `hy.home.arpa`의 이름에 A `192.168.0.13`만 답하고 AAAA는 빈 응답, 다른 이름은 REFUSED | 서비스가 멈추면 B는 이름을 못 풀고, 공용 DNS로 넘어가지 않는다 |
| `HYHOME-LAN-GUARD` chain | `lan-port-guard.sh` | `DOCKER-USER` | `enp4s0`로 들어온 새 연결 중 원래 목적지가 `192.168.0.13:3100·3200·4317·4318·4322·26379`인 것을 버린다 | chain이 없으면 포트가 LAN에 다시 열린다; `verify`가 실패한다 |

###### Security Boundary
<!-- core-payload-level:4 -->

DNS 인스턴스는 한 zone만 답하므로 open resolver가 되지 않습니다. port guard는
Docker bridge와 k3s `cni0`로 들어오는 서버 A 안의 트래픽을 건드리지 않고, 22·80·443은
규칙 대상이 아닙니다. 어느 파일도 secret을 담지 않습니다.

#### Usage

##### Prerequisites

서버 A의 root 권한, iptables firewall backend, `/usr/sbin/dnsmasq`(2.91에서 확인).

##### Selected Start

```sh
infra/01-gateway/lan-access/lan-port-guard.sh plan
dnsmasq --test --conf-file=infra/01-gateway/lan-access/dnsmasq-hy-home-lan.conf
```

`plan`과 문법 확인은 root 없이 실행됩니다. 설치·적용·롤백은 `RUN-0111`을 따릅니다.

#### Checks

##### Readiness

```sh
python3 -m unittest tests.validation.test_lan_access
```

시험은 계획된 규칙이 interface 정책 원장의 LAN `restricted-direct` 포트와 같은지,
root 없이 적용 모드를 거부하는지, DNS 설정이 한 zone만 답하는지를 확인합니다. 실제
서버 적용과 서버 B의 거부는 증명하지 않습니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- [문서 진입점](../../../docs/README.md): `RUN-0111` 설치·확인·롤백과 `POL-0111` 규칙.
- [Docker with iptables](https://docs.docker.com/engine/network/firewall-iptables/)

###### Observability and Recovery
<!-- core-payload-level:4 -->

`lan-port-guard.sh verify`와 `systemctl status dnsmasq-hy-home-lan hyhome-lan-port-guard`로 상태를 봅니다. 롤백은 `RUN-0111`의 Recovery 절차이며 데이터를 바꾸지 않습니다.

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
