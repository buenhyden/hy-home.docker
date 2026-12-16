---
title: "운영 가이드"
version: "1.0.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-11-29"
layer: "operations"
---

# 운영 가이드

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

#### Responsibility

##### Purpose

###### Purpose and Readers
<!-- core-payload-level:4 -->

Guide는 서비스와 작업 공간의 정상 사용 맥락을 소유한다. 이 인덱스는 현재 목적별 폴더의 README로 연결하고, 개별 문서와 같은 subject의 Policy·Runbook은 각 폴더에서 찾는다.

###### Audience
<!-- core-payload-level:4 -->

- 운영자
- 개발자
- SREs
- 보안 담당자

###### Inputs and Outputs
<!-- core-payload-level:4 -->

- 포함: 아래 15개 목적별 폴더의 현재 문서와 폴더 README.
- 각 폴더에서 subject 번호·slug와 문서 역할로 대상을 찾는다. 같은 subject는
  Guide·Policy·Runbook에서 같은 번호와 slug를 사용한다.

##### Excluded Responsibilities

- LAB는 문서 형식·경로·설명만 포함한다. LAB runtime·서비스 설정·이미지·비밀값·
  데이터의 변경이나 실행을 이 인덱스가 승인하지 않는다.

#### Current Contents

##### Paths

###### Current Items
<!-- core-payload-level:4 -->

현재 문서는 아래 표의 `01.common/`부터 `15.labs/`까지 실제 번호 폴더에 있다.
폴더 README가 개별 문서 목록을 소유하고 서비스별 적용 조건·다른 역할·구현 원본을
연결한다. 기존 01–13 서비스 티어 제목은 `infra/` 분류의 탐색 anchor이며, 문서
목적 폴더의 번호와 구분한다. 이 인덱스는 subject나 구현 소유권을 추가하지 않는다.

###### Cross-cutting system and lifecycle
<!-- core-payload-level:4 -->

현재 문서는 아래의 목적별 번호 폴더에서 찾습니다.

###### Cross-cutting workspace
<!-- core-payload-level:4 -->

작업 공간과 공통 운영 문서도 해당 번호 폴더에서 찾습니다.

###### 01 Gateway
<!-- core-payload-level:4 -->

게이트웨이와 네트워크 문서는 `02.gateway-and-networking/`에 있습니다.

###### 02 Auth
<!-- core-payload-level:4 -->

인증과 접근 문서는 `03.identity-and-access/`에 있습니다.

###### 03 Security
<!-- core-payload-level:4 -->

보안과 비밀값 문서는 `04.security-and-secrets/`에 있습니다.

###### 04 Data
<!-- core-payload-level:4 -->

데이터베이스와 저장소 문서는 `05.databases-and-storage/`에 있습니다.

###### 05 Messaging
<!-- core-payload-level:4 -->

메시징과 CDC 문서는 `06.messaging-and-cdc/`에 있습니다.

###### 06 Observability
<!-- core-payload-level:4 -->

관측 문서는 `07.observability/`에 있습니다.

###### 07 Workflow
<!-- core-payload-level:4 -->

워크플로와 자동화 문서는 `08.workflows-and-automation/`에 있습니다.

###### 08 AI
<!-- core-payload-level:4 -->

AI와 검색 문서는 `09.ai-and-search/`에 있습니다.

###### 09 Platform Operations
<!-- core-payload-level:4 -->

플랫폼과 백업 문서는 `10.platform-and-backup/`에 있습니다.

###### 10 Communication
<!-- core-payload-level:4 -->

메일과 통지 문서는 `11.mail-and-notifications/`에 있습니다.

###### 11 Quality
<!-- core-payload-level:4 -->

시험과 품질 문서는 `12.testing-and-quality/`에 있습니다.

###### 12 Analytics
<!-- core-payload-level:4 -->

분석과 데이터 품질 문서는 `13.analytics-and-data-quality/`에 있습니다.

###### 13 Experience
<!-- core-payload-level:4 -->

디자인 시스템 문서는 `14.design-system/`에 있습니다.

###### Cross-cutting connectivity
<!-- core-payload-level:4 -->

교차 연결 문서는 해당 번호 폴더에서 찾습니다.

###### 목적별 폴더
<!-- core-payload-level:4 -->

| Path | Purpose |
| --- | --- |
| [공통 운영](01.common/README.md) | 기동 선택, 명명·환경·버전 관리와 작업 공간의 공통 전제를 확인한다. |
| [게이트웨이와 네트워크](02.gateway-and-networking/README.md) | Traefik gateway와 네트워크·포트의 역할을 이해한다. |
| [인증과 접근](03.identity-and-access/README.md) | Keycloak·OAuth2 Proxy의 SSO, OIDC와 기계 인증 경계를 이해한다. |
| [보안과 비밀값](04.security-and-secrets/README.md) | OpenBao, 제한 자격 전달과 독립 복구 자료의 역할을 이해한다. |
| [데이터베이스와 저장소](05.databases-and-storage/README.md) | DEV·MNG 데이터 소유권과 PostgreSQL·Valkey·객체 저장의 용도를 구분한다. |
| [메시징과 CDC](06.messaging-and-cdc/README.md) | Kafka·CDC의 원천, topic·slot·offset과 소비 흐름을 이해한다. |
| [관측](07.observability/README.md) | Alloy·Prometheus·Grafana와 로그·추적·프로파일 신호의 의미를 이해한다. |
| [워크플로와 자동화](08.workflows-and-automation/README.md) | Airflow 배치와 n8n 통지, 실행 주체·재시도·outbox 의미를 이해한다. |
| [AI와 검색](09.ai-and-search/README.md) | Ollama·Qdrant의 사용·데이터·GPU 경계를 이해한다. ComfyUI는 퇴역해 설정 기록만 남았다. |
| [플랫폼과 백업](10.platform-and-backup/README.md) | 플랫폼 도구, 이미지 공급망과 backup·restore의 사용 전제를 이해한다. |
| [메일과 통지](11.mail-and-notifications/README.md) | 공용 SMTP, mail capture와 수락·외부 배달 상태를 구분한다. |
| [시험과 품질](12.testing-and-quality/README.md) | k6·WireMock·Pact Broker·Conftest와 성능 시험의 역할·경계를 이해한다. |
| [분석과 데이터 품질](13.analytics-and-data-quality/README.md) | MLflow 실험 추적의 사용 전제를 이해한다. |
| [디자인 시스템](14.design-system/README.md) | Storybook, 공유 UI와 문서 MCP의 사용 전제를 이해한다. |
| [독립 LAB 문서](15.labs/README.md) | 데이터 클러스터·부하·분석·SAST·메일 서버 독립 LAB의 목적·한계와 문서상 운영 경계를 확인한다. |

###### Classification
<!-- core-payload-level:4 -->

분류는 `01.common/`부터 `15.labs/`까지 15개 번호 폴더이며 이 인덱스는 Guide 역할만 소유한다. 같은 subject의 다른 역할 문서는 있는 경우 같은 번호와 slug로 다른 역할 인덱스에 있다.

##### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`이다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않는다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [Operations](../README.md)
- [Policies](../02.policies/README.md)
- [Runbooks](../03.runbooks/README.md)
- [Incidents](../04.incidents/README.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [Documentation protocol](../../00.workspace/03.process/0003-documentation-protocol.md#role-specific-authoring)
- [README 템플릿](../../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

##### Checks

###### Create and Review
<!-- core-payload-level:4 -->

1. 새 Guide는 [Guide template](../../99.templates/02.templates/05.operations/guide.template.md)으로 시작한다.
2. 새 subject 번호는 subject마다 하나를 발급하고 그 subject의 역할 문서가 같은 번호와 slug를 쓴다.
3. 문서를 추가, 이동, 삭제하면 이 인덱스에 한 줄로 반영한다. 검증기는 모든 구성원이 정확히 한 번 연결되었는지 확인한다.
4. Compose 서비스가 연결된 subject는 Guide/Policy/Runbook 세 역할을 모두 유지한다.
   서비스 연결이 없는 공통·작업 공간 subject는 필요한 역할만 두고 빈 문서를 만들지 않는다.
   공통 통제·절차는 소유 문서로 연결하고 서비스별 적용 조건과 차이를 각 역할에 남긴다.

###### Transition and Exit
<!-- core-payload-level:4 -->

문서는 `operational-policy` 수명주기(draft, in-review, active, deprecated, superseded, retired)를 따른다. superseded 또는 retired에 이른 문서는 [은퇴 전제 조건](../../00.workspace/03.process/0003-documentation-protocol.md#retirement-preconditions)을 모두 충족할 때에만 남아야 할 내용을 소유 문서에 요약한 뒤 삭제하고, 번호를 Registry `reserved_history`에 추가하며, 이 목록의 행과 링크를 같은 변경에서 제거한다. 검증기는 모든 구성원이 정확히 한 번 연결되었는지 확인한다.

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
