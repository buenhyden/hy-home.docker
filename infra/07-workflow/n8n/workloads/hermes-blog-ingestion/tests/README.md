---
title: "Hermes 수집 전송 합성 시험"
version: "1.3.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
---

# Hermes 수집 전송 합성 시험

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

로컬 파일 보존과 전송 상태 처리, 비활성 흐름의 보안 경계를 검증합니다.
고정된 Gateway 계약·Fixture에 대한 합성 호환성을 확인합니다. 실제 엔진
가져오기·서버 간 통신과 영속 수신 성공은 별도 증거입니다.

###### Scope
<!-- core-payload-level:4 -->

임시 합성 산출물과 가짜 전송 연결을 사용합니다. 실제 비밀값·원본 내용·외부
엔드포인트는 필요하지 않습니다. 실제 원본을 사용한 검증을 수행하면 합성 결과와
분리하여 작업 기록에 남깁니다. 기존 조사·이메일·서비스 중단 시험은 실행하지 않습니다.

###### Structure
<!-- core-payload-level:4 -->

- [test_workflow.py](test_workflow.py): 비활성 흐름과 입력 선별, 분기, 고정 대상,
  영속 수신 응답을 합성 데이터와 빈 Node VM으로 검증합니다.
- `email_consumer_model.py`와 `test_email_consumer_model.py`: 별도 이메일 소비자
  제안의 가상 증거 결속과 임시 원장·가짜 발송 대상의 실패 경계를 시험합니다.
  버전·정책·필수 Export·매니페스트 해시·ACK 식별자와 시각·신선도를 합성으로
  분류하고 새 합성 예약 경로에 연결합니다. 시험에서는 사건과 조회 모두 같은 최대
  기간을 적용하며 실제 만료 정책은 합의가 필요합니다. 모의 신뢰 정책 목록에서
  버전과 필수 Export 집합을 대조하며 실제 정책 배포·인증은 구현하지 않습니다.
  발급자 문자열은 인증이
  아닙니다. 기존 단일 ACK 예약은 별도 역사 시험용이며 실제 Blog-data 계약이나
  n8n·Mailpit·Gmail 실행의 검증은 아닙니다.
- [test_dns_resolver.py](test_dns_resolver.py): Linux Attester의 DNS 자식 시간 제한,
  종료·회수, 부모 종료와 혼합 공용·사설 주소 거부를 격리해 시험합니다. 실제 systemd
  설치나 운영 DNS 확인은 아닙니다.
- [test_gateway_adapter.py](test_gateway_adapter.py)와
  [test_gateway_transport.py](test_gateway_transport.py): 고정 계약 어댑터와
  동일 요청 재전송·Outbox 처리를 합성 방식으로 검증합니다.
- [합성 보고서](fixtures/synthetic-report.json)와 같은 디렉터리의 계약 파일: Blog-data `dev` 커밋
  `a6d0957ad380f179f73bdd2a60ff23792d53f7ae`에서 고정한 계약과 합성 보고서입니다.
  `ingestion-v1.schema.json`만 `source_quotes`가 들어간 Blog-data `dev` `ecc6c6518a`의
  `scripts/lib/ingestion/contracts/ingestion-v1.schema.json`을 바이트 그대로 복사했습니다.
- [attestation-v2.vectors.json](fixtures/attestation-v2.vectors.json): Blog-data `dev` 커밋
  `b372de374ec589b1bec2ff8096ae2f7272461248`의 `scripts/lib/ingestion/contracts/attestation-v2.vectors.json`을
  바이트 단위로 그대로 복사한 v2 증명 벡터입니다. 합성 키만 담으며 수정하지 않습니다.

- [test_ingress_route.py](test_ingress_route.py): 적용된 Traefik 경로가 흐름의 정확한
  경로·POST·서버 B 출발지·본문·속도 제한만 허용하는지 확인합니다.
- [test_export_route.py](test_export_route.py): 적용된 Export 경로가 Windows 조회·ACK와
  호스트 Attestation 쓰기·조회의 허용된 요청 형태, 출발지, 본문, 속도 제한만 허용하는지 확인합니다.
- [test_attestation.py](test_attestation.py): Blog-data 코드로 계산한
  [교차 언어 벡터](fixtures/attestation-v2.vectors.json)와의 메시지 일치, 신뢰 판정,
  서명 키 보관, 응답 분류를 검증합니다.
- [test_source_fetch.py](test_source_fetch.py), [test_source_check.py](test_source_check.py),
  [test_attester.py](test_attester.py), [test_deploy_units.py](test_deploy_units.py): 원본 가져오기 방어,
  항목 검사, 대기열 Attester(재시도·재전송·격리 건너뜀), 배포 단위를 검증합니다.
- [install-check.sh](install-check.sh): 보호 설치 시험입니다.
- [gateway-image.sh](gateway-image.sh): Blog-data Dockerfile의 빌드 컨텍스트 허용 목록대로
  정확한 커밋을 Sparse Checkout하여 Gateway 이미지를 빌드하는 공통 함수입니다.
- [e2e-ingress.sh](e2e-ingress.sh): 일회용 Traefik·n8n·Gateway로 직접 제출 경로와
  Attestation·Export·ACK 경로 전체를 합성 Token과 합성 키로 확인합니다.
- [e2e_attest_harness.py](e2e_attest_harness.py): 일회용 E2E에서 실제 `GatewayReader`와 `attester.run`을
  가짜 원본으로 구동하는 시험 전용 도구입니다(TLS 검증 생략은 이 파일과 `e2e_collect_harness.py`에만 있음).
- [e2e-upgrade.sh](e2e-upgrade.sh): 이전 고정본의 schema 3 저장소를 백업·제자리
  업그레이드·새 볼륨 복원하는 일회용 시험입니다.

그 밖의 준비·대기함·전송 시험 파일은 이 디렉터리의 전체 탐색 명령으로 함께
실행합니다. 실제 검증기의 누락·변경은 의존성 실패로 보고합니다.

##### Interfaces

###### Inputs and Outputs
<!-- core-payload-level:4 -->

입력은 `fixtures/`의 합성 보고서·계약 파일과 시험이 만드는 임시 산출물이고 출력은 `unittest` 결과뿐입니다. 이 디렉터리는 서비스 API나 포트를 제공하지 않습니다.

###### Security Boundary
<!-- core-payload-level:4 -->

이 디렉터리는 서비스 포트나 Compose 정의를 두지 않고 경계를 시험으로 검증합니다. `test_ingress_route.py`는 적용된 Traefik 경로가 정확한 경로·POST·서버 B 출발지·본문·속도 제한만 허용하는지, `test_export_route.py`는 Export 경로의 허용된 요청 형태·출발지·본문·속도 제한을, `test_attestation.py`는 서명 키 보관과 신뢰 판정을, `test_source_fetch.py`는 원본 가져오기 방어를 확인합니다. 시험은 합성 Token·합성 키와 가짜 전송 연결만 쓰고, 일회용 E2E는 임의 접미사의 네트워크·볼륨·컨테이너를 만든 뒤 종료 시 지우며 운영 스택·비밀·Traefik 디렉터리는 건드리지 않습니다(Selected Start 참조).

#### Usage

##### Prerequisites

Python 표준 라이브러리 `unittest`와 빈 Node VM으로 합성 시험을 실행합니다. 보호 설치·직접 제출 경로·업그레이드 시험(`install-check.sh`, `e2e-ingress.sh`, `e2e-upgrade.sh`)만 Docker가 필요하며 추가 요구 사항은 아래 Selected Start에 적혀 있습니다.

##### Selected Start

저장소 루트에서 실행합니다.

```bash
python3 -m unittest discover -s infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests -v
```

`windows/`의 Windows 백엔드 시험은 같은 명령으로 탐색되지만 Windows가 아니면 모듈 단위로
건너뜁니다(`test_acl_policy.py`만 순수 로직이라 모든 플랫폼에서 실행). Windows에서는
`deploy/update-hermes-plugin.sh`의 `FILES`·`SHARED` 목록대로 임시 `research_report`
패키지를 조립해 배포 형태를 시험합니다.

흐름 소스만 확인하려면 다음 명령을 사용합니다.

```bash
python3 -m unittest discover -s infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests -p test_workflow.py -v
```

보호 설치 시험은 Docker와 PyPI 접근이 필요하며 일회용 root 컨테이너에서 커밋
하나를 설치한 뒤 별도 Publisher·Hermes 계정으로 쓰기 불가와 약화 시 거부를
확인합니다. 운영 호스트를 바꾸지 않습니다.

```bash
infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests/install-check.sh [commit]
```

직접 제출 경로 시험은 Docker, 비공개 Blog-data 저장소의 `gh` 접근과 로컬 n8n
이미지가 필요합니다. 고정 커밋에서 Gateway 이미지를 빌드하고 임의 접미사의
네트워크·볼륨·컨테이너를 만든 뒤 종료 시 모두 지웁니다. 운영 스택, 네트워크,
비밀, Traefik 디렉터리는 건드리지 않습니다. n8n은 같은 이미지의 기본 진입점으로
실행합니다. hy-home 진입점은 운영 비밀을 요구하므로 쓰지 않습니다.

```bash
infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests/e2e-ingress.sh [blog-data-commit]
infra/07-workflow/n8n/workloads/hermes-blog-ingestion/tests/e2e-upgrade.sh [previous-blog-data-commit]
```

Gateway 컨테이너는 Compose에서 렌더링한 사용자·읽기 전용 루트·권한·제한으로
실행합니다. 일회용 시험에서는 한 호스트가 Windows B와 서버 A 서명자를 함께 대신하므로
라우터별 출발지 분리는 `test_export_route.py`가 확인합니다. 실제 Windows 수신기,
운영 Traefik과 Compose 고정 시험 이미지의 버전 차이는 이 시험이 증명하지 않으며
측정값은 작업 기록에 둡니다.

전체 시험 결과·측정 범위·독립 검토는 작업 기록을 따릅니다. 합성 검증은
운영 n8n Queue·외부 Runner·실제 인증이나 운영 Gateway의 영속 수신을 증명하지 않습니다.
일부 시험은 별도 고정 검증기 또는 로컬 합성 HTTP/TLS 환경이 필요합니다.

#### Checks

##### Readiness

이 디렉터리의 시험 자체가 검사입니다. Selected Start의 `unittest discover` 명령이 전체 검사이며, 통과는 합성 호환성만 뜻합니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- [수집 전송 소스](../README.md)
- [로컬 발행기](../publisher/README.md)
- n8n Runbook: `docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`(RUN-0053)

###### Observability and Recovery
<!-- core-payload-level:4 -->

없음: 상주 서비스가 아니므로 헬스체크·지표가 없고 복구할 운영 상태도 없습니다. 실패는 `unittest` 출력과 일회용 시험의 컨테이너 로그로 확인하며, 수집 전송 서비스 자체의 런북은 [수집 전송 소스](../README.md)에서 찾습니다.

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
