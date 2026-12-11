---
title: "Storybook LAB"
version: "3.0.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-10"
created: "2026-10-03"
---

# Storybook LAB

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

Storybook LAB은 검토된 공유 UI story와 문서의 정적 빌드(`storybook`), 그 빌드의
manifest를 문서 tool로 제공하는 읽기 전용 MCP(`storybook-mcp`), 그리고 소스
[`nextjs/`](nextjs/README.md)(`packages/ui`, `mcp/`, Dockerfile)를 함께 소유한다.
2026-12-10 소유자 결정으로 HOME `13-experience`에서 옮겼다(SPEC-0276 TSK-0054).
HOME route와 `experience_ingress_net`은 없고, LAB은 기본 정지 상태다.

| Item | Value |
| --- | --- |
| Project | `hy-home-lab-storybook` |
| Services | `storybook`, `storybook-mcp` |

###### Audience
<!-- core-payload-level:4 -->

공유 UI 개발자, 디자인 검토자와 LAB 운영자.

###### Scope
<!-- core-payload-level:4 -->

LAB Compose, 두 image 선언, LAB 입력, promotion manifest와 소스 작업공간을 소유한다.
신규 공공데이터·공무원·언어 학습 앱은 외부 프로젝트가 소유한다.

###### Structure
<!-- core-payload-level:4 -->

```text
storybook/
├── docker-compose.yml # 독립 LAB 진입점(root include 없음)
├── promotion.yaml     # SPEC-0263 승격 manifest(kind add → 13-experience)
├── README.md          # 이 LAB 계약
└── nextjs/            # Storybook 앱, packages/ui, mcp/, Dockerfile, npm lockfile
```

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| `${LAB_HOST_BIND_IP}:${LAB_STORYBOOK_HOST_PORT}` 정적 Storybook | `storybook`(내부 8080) | LAB 운영자 브라우저 | 읽기 전용 정적 빌드 결과; gateway·SSO 없음 | health 실패 시 RUN-0101 |
| `${LAB_HOST_BIND_IP}:${LAB_STORYBOOK_MCP_HOST_PORT}` `/mcp`·보호 자원 metadata | `storybook-mcp`(내부 7613) | 운영자가 둔 HTTPS 앞단 뒤의 Codex·Claude Code | `https://${LAB_STORYBOOK_MCP_HOST}/mcp` audience, issuer, 만료, 서명, `/admins` 그룹의 bearer token만 허용 | 401/403; 다른 Host는 403 |
| `packages/ui` | `nextjs/` | 외부 프로젝트 | 검토된 패키지 계약(private, UNLICENSED)을 소비하며 소스를 무관리 복사하지 않음 | 이 README는 기록하지 않음 |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

입력은 [labs/.env.example](../.env.example)의 `LAB_HOST_BIND_IP`,
`LAB_STORYBOOK_HOST_PORT`(18100), `LAB_STORYBOOK_MCP_HOST_PORT`(18101),
`LAB_STORYBOOK_MCP_HOST`, `LAB_STORYBOOK_MCP_ISSUER`, `LAB_STORYBOOK_CA_FILE`이다.
MCP 서버는 https resource와 issuer만 받으므로 resource host가 필수이며, 원격
클라이언트용 HTTPS 앞단은 이 LAB이 만들지 않는다. 영속 volume과 secret은 없다.
두 서비스는 공통 읽기 전용 저자원 템플릿(0.5 CPU, 256 MiB)을 상속하고 image는
`pull_policy: never`인 소스 커밋 tag다.

###### Security Boundary
<!-- core-payload-level:4 -->

두 서비스는 자체 `lab_storybook_net`에만 연결되고 `traefik.enable: 'false'`이며
host port는 LAB bind 주소에만 게시한다. MCP는 서버에서 bearer token을 검증하고
Host header가 resource host와 다르면 거부한다. secret은 선언하지 않는다.

#### Usage

##### Prerequisites

| Category | Technology | Notes |
| --- | --- | --- |
| 이미지 | `hy-home/storybook:<source-SHA>`, `hy-home/storybook-mcp:<source-SHA>` | `scripts/operations/storybook_image.py build`로 같은 커밋에서 빌드 |
| 서버 | 비특권 정적 NGINX, Node MCP | [Dockerfile](nextjs/Dockerfile) |
| 인증 | MCP 서버의 Keycloak bearer 검증 | 정적 Storybook은 LAB bind 주소만으로 제한 |

##### Selected Start

1. `python3 scripts/operations/storybook_image.py verify`로 두 image의 커밋, OCI label, revision과 manifest hash를 대조한다.
2. LAB 입력을 채운 뒤 `python3 scripts/operations/lab.py`로 `labs/storybook/docker-compose.yml`을 선택해 기동한다. 검토가 끝나면 정지한다.
3. 결과는 승인된 운영 Task와 RUN-0101 evidence handoff에 기록한다.

#### Checks

##### Readiness

```bash
python3 -m unittest tests.validation.test_lab_layout tests.validation.test_lab_isolation
bash scripts/hardening/check-all-hardening.sh 13-experience
bash scripts/validation/check-storybook-contract.sh
```

정적 검증은 LAB 실행이나 브라우저·MCP 클라이언트 수용의 증거가 아니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- [LAB source](../README.md)
- [13 경험 자산](../../infra/13-experience/README.md)
- [15-labs runbooks](../../docs/05.operations/03.runbooks/15.labs/README.md): RUN-0101 storybook

###### Observability and Recovery
<!-- core-payload-level:4 -->

두 서비스 모두 `wget` 기반 Compose 헬스체크를 선언한다. HOME Prometheus는 LAB을 수집하지 않는다. 복구는 RUN-0101을 따른다.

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
