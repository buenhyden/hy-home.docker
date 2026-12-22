---
title: "Architecture Decision Records"
version: "2.2.3"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "architecture"
---

# Architecture Decision Records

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

`docs/02.architecture/02.decisions`는 중요한 아키텍처 선택의 맥락과 동인,
고려한 대안, 선택, 근거, 결과, 확인 방법과 supersession을 기록한다.
ADR은 구현 명세나 운영 절차가 아니다.

###### Audience
<!-- core-payload-level:4 -->

- System Architects
- Developers
- Reviewers

###### Inputs and Outputs
<!-- core-payload-level:4 -->

이 디렉터리는 개발 중인 ADR을 보유한다. 각 ADR은 하나의 material
choice를 소유하고 실제 Architecture Description을 parent로 연결한다.
개수는 유지 기준이 아니므로 아래 Current Inventory와 실제 파일 목록이
권위이다.

##### Excluded Responsibilities

ADR은 구현 명세나 운영 절차가 아니므로 이 디렉터리는 그것을 소유하지 않는다.

#### Current Contents

##### Paths

| Path | Purpose |
| --- | --- |
| [0001-traefik-nginx-hybrid.md](0001-traefik-nginx-hybrid.md) | Traefik과 Nginx hybrid gateway를 정한 accepted decision |
| [0002-keycloak-oauth2-proxy-choice.md](0002-keycloak-oauth2-proxy-choice.md) | IAM·SSO에 Keycloak과 OAuth2 Proxy를 택한 accepted decision |
| [0003-postgresql-ha-patroni.md](0003-postgresql-ha-patroni.md) | PostgreSQL HA에 Spilo/Patroni를 택한 accepted decision |
| [0004-airflow-n8n-hybrid-workflow.md](0004-airflow-n8n-hybrid-workflow.md) | Airflow와 n8n의 hybrid workflow 전략을 정한 accepted decision |
| [0005-ollama-openwebui-local-ai.md](0005-ollama-openwebui-local-ai.md) | 로컬 AI 인프라에 Ollama와 Open WebUI를 택한 accepted decision |
| [0006-auth-hardening-runtime-and-fail-closed.md](0006-auth-hardening-runtime-and-fail-closed.md) | 02-Auth runtime hardening과 fail-closed 정책을 정한 accepted decision |
| [0007-observability-hardening-and-ha-expansion-strategy.md](0007-observability-hardening-and-ha-expansion-strategy.md) | 관측성 hardening과 HA 확장 전략을 정한 accepted decision |
| [0008-local-isolated-readiness-evidence.md](0008-local-isolated-readiness-evidence.md) | local-isolated readiness evidence 전략을 채택한 accepted decision |
| [0009-selective-native-oidc-for-native-auth-apps.md](0009-selective-native-oidc-for-native-auth-apps.md) | Keycloak을 중앙 IdP로 유지하면서 Gateway ForwardAuth와 application-native OIDC를 서비스별로 선택하고 Airflow/Kafbat UI의 이중 인증을 금지하는 accepted decision |
| [0010-openbao-unseal-method.md](0010-openbao-unseal-method.md) | auto-unseal을 연기하고 수동 Shamir unseal을 유지하는 accepted decision |
| [0011-capability-tiers-and-quality-boundary.md](0011-capability-tiers-and-quality-boundary.md) | Quality 신설과 관리·연구 패키지의 기능별 tier 재배치를 정한 accepted decision |
| [0012-dev-timescale-influx-retirement-and-load-tools.md](0012-dev-timescale-influx-retirement-and-load-tools.md) | DEV TimescaleDB 결과 저장, InfluxDB 퇴역, k6 기본·Locust LAB 선택을 정한 accepted decision |
| [0013-openbao-as-secrets-manager.md](0013-openbao-as-secrets-manager.md) | OpenBao와 `openbao-agent`를 secrets manager로 채택하며 퇴역한 ADR을 supersede한 accepted decision |
| [0014-kafka-only-messaging-broker.md](0014-kafka-only-messaging-broker.md) | KRaft 모드 Kafka를 유일한 messaging broker로 두고 RabbitMQ를 철회하는 accepted decision |
| [0015-observability-storage-on-seaweedfs.md](0015-observability-storage-on-seaweedfs.md) | LGTM stack과 Alloy를 유지하고 Loki·Tempo object store를 SeaweedFS S3로 두는 accepted decision |
| [0016-mailpit-home-stalwart-lab.md](0016-mailpit-home-stalwart-lab.md) | HOME SMTP trap은 Mailpit, Stalwart는 미승격 LAB으로 두는 accepted decision |
| [0017-segmented-per-flow-networks.md](0017-segmented-per-flow-networks.md) | `10.250.0.0/16` 안의 흐름별 `/24` 분리 network와 필요한 곳에만 고정 IP를 두는 accepted decision |
| [0018-offsite-backup-target-and-size-cap.md](0018-offsite-backup-target-and-size-cap.md) | Cloudflare R2 offsite 사본과 10 GB 상한 아래 7.5 GB upload 거부를 정한 accepted decision |
| [0019-native-oidc-open-webui-and-airflow.md](0019-native-oidc-open-webui-and-airflow.md) | Open WebUI와 Airflow UI를 ForwardAuth 없이 native OIDC로 두고 workflow·AI 하드닝을 잇는 accepted decision |
| [0020-hermes-report-source-contract.md](0020-hermes-report-source-contract.md) | Hermes `source_text`를 확정된 전체 일일 보고서 원문으로 두고 receipt 집합은 비공개 감사 기록으로 보존하는 accepted decision |
| [0021-dedicated-ingress-for-sso-only-backends.md](0021-dedicated-ingress-for-sso-only-backends.md) | `sso-auth`만으로 보호되는 Traefik backend를 공유 `edge_net`에서 빼고 Traefik만 함께 붙는 전용 내부 ingress 망에 두는 accepted decision |
| [0022-home-lab-membership.md](0022-home-lab-membership.md) | HOME 구성원을 root include로, LAB을 `labs/`로 나누는 퇴역한 ADR 규칙을 유지하면서 comfyui·neo4j·open-notebook·pact-broker·wiremock·terrakube를 LAB으로 옮기고 단일 노드 opensearch 등을 퇴역시키는 accepted decision |
| [0023-ollama-on-server-b.md](0023-ollama-on-server-b.md) | Ollama를 서버 B(192.168.0.22)의 native 설치로 옮기고 Windows 방화벽으로 서버 A만 허용하며, HOME의 `ollama`·`comfyui`를 걷어내고 `ollama-exporter`는 남기는 accepted decision |
| [0024-openbao-native-tls-trust.md](0024-openbao-native-tls-trust.md) | OpenBao native TLS 신뢰 계약: 공용 내부 root CA 하나를 기준으로 gateway·loopback CLI·내부 network 세 경로를 계약으로 하고, server 인증서는 HOME host의 offline script로 발급(1년, 만료 30일·root 180일 전 사전 검사와 경보, 보관 변경 없음), Agent metrics 평문 HTTP는 종료 조건이 있는 예외, mTLS는 보류 |

###### Current Items
<!-- core-payload-level:4 -->

```text
docs/02.architecture/02.decisions/
├── 0001-traefik-nginx-hybrid.md
├── 0002-keycloak-oauth2-proxy-choice.md
├── 0003-postgresql-ha-patroni.md
├── 0004-airflow-n8n-hybrid-workflow.md
├── 0005-ollama-openwebui-local-ai.md
├── 0006-auth-hardening-runtime-and-fail-closed.md
├── 0007-observability-hardening-and-ha-expansion-strategy.md
├── 0008-local-isolated-readiness-evidence.md
├── 0009-selective-native-oidc-for-native-auth-apps.md
├── 0010-openbao-unseal-method.md
├── 0011-capability-tiers-and-quality-boundary.md
├── 0012-dev-timescale-influx-retirement-and-load-tools.md
├── 0013-openbao-as-secrets-manager.md
├── 0014-kafka-only-messaging-broker.md
├── 0015-observability-storage-on-seaweedfs.md
├── 0016-mailpit-home-stalwart-lab.md
├── 0017-segmented-per-flow-networks.md
├── 0018-offsite-backup-target-and-size-cap.md
├── 0019-native-oidc-open-webui-and-airflow.md
├── 0020-hermes-report-source-contract.md
├── 0021-dedicated-ingress-for-sso-only-backends.md
├── 0022-home-lab-membership.md
├── 0023-ollama-on-server-b.md
├── 0024-openbao-native-tls-trust.md
└── README.md
```

###### Current Inventory
<!-- core-payload-level:4 -->

- `PROD-ADR-0001`부터 `PROD-ADR-0008`: 기본 tier와 service selection, hardening, HA, network,
  readiness evidence decisions. 위 Current Items의 파일 목록이 현재 남은 번호이다.
- 옛 번호 체계의 퇴역한 ADR은 P17 전환 뒤의 새 번호 체계에 남지 않으며 `adr` identity space의
  `reserved_history`는 비어 있다. 대체된 결정에서 남길 내용은 대체 ADR의 `Supersession`이
  요약해 소유한다(PROD-ADR-0013, PROD-ADR-0014~PROD-ADR-0019, PROD-ADR-0022, WS-ADR-0001,
  WS-ADR-0003, WS-ADR-0008). LAB 배치는 PROD-ADR-0022가 정한다.
- [`PROD-ADR-0008`](0008-local-isolated-readiness-evidence.md):
  local-isolated readiness evidence 전략을 채택한 accepted decision.
- [`PROD-ADR-0009`](0009-selective-native-oidc-for-native-auth-apps.md):
  Keycloak을 중앙 IdP로 유지하면서 Gateway ForwardAuth와 application-native
  OIDC를 서비스별로 선택하고 Airflow/Kafbat UI의 이중 인증을 금지하는
  accepted decision.
- [`PROD-ADR-0010`](0010-openbao-unseal-method.md):
  auto-unseal을 연기하고 수동 Shamir unseal을 유지하는 accepted decision.
  owner와 재검토 trigger를 담는다.
- [`PROD-ADR-0011`](0011-capability-tiers-and-quality-boundary.md):
  Quality 신설과 관리·연구 패키지의 기능별 tier 재배치를 정한 accepted decision. LAB 배치는 PROD-ADR-0022가 정한다.
- [`PROD-ADR-0012`](0012-dev-timescale-influx-retirement-and-load-tools.md):
  DEV TimescaleDB 결과 저장, InfluxDB 퇴역, k6 기본·Locust LAB 선택을 정한 accepted decision.
- [`PROD-ADR-0013`](0013-openbao-as-secrets-manager.md):
  OpenBao와 `openbao-agent`를 secrets manager로 채택하며 퇴역한 ADR을 supersede한 accepted decision.
- [`PROD-ADR-0014`](0014-kafka-only-messaging-broker.md):
  KRaft 모드 Kafka를 유일한 messaging broker로 두고 RabbitMQ를 철회하는 accepted decision. 소유자가 2026-11-06에 채택했다.
- [`PROD-ADR-0015`](0015-observability-storage-on-seaweedfs.md):
  LGTM stack과 Alloy를 유지하고 Loki·Tempo object store를 SeaweedFS S3로 두는 accepted decision. 소유자가 2026-11-06에 채택했다.
- [`PROD-ADR-0016`](0016-mailpit-home-stalwart-lab.md):
  HOME SMTP trap은 Mailpit, Stalwart는 미승격 LAB으로 두는 accepted decision. 소유자가 2026-11-06에 채택했다.
- [`PROD-ADR-0017`](0017-segmented-per-flow-networks.md):
  `10.250.0.0/16` 안의 흐름별 `/24` 분리 network와 필요한 곳에만 고정 IP를 두는 accepted decision. 소유자가 2026-11-06에 채택했다.
- [`PROD-ADR-0018`](0018-offsite-backup-target-and-size-cap.md):
  Cloudflare R2 offsite 사본과 10 GB 상한 아래 7.5 GB upload 거부를 정한 accepted decision. 소유자가 2026-11-06에 채택했고 2026-11-25에 상한을 9 GB에서 7.5 GB로 낮췄다.
- [`PROD-ADR-0019`](0019-native-oidc-open-webui-and-airflow.md):
  Open WebUI와 Airflow UI를 ForwardAuth 없이 native OIDC로 두고 workflow·AI 하드닝을 잇는 accepted decision. 소유자가 2026-11-06에 채택했다.
- [`PROD-ADR-0020`](0020-hermes-report-source-contract.md):
  Hermes `source_text`를 확정된 전체 일일 보고서 원문으로 두고 receipt 집합은 비공개 감사 기록으로 보존하는 accepted decision. 소유자가 2026-11-06에 채택했다.
- [`PROD-ADR-0021`](0021-dedicated-ingress-for-sso-only-backends.md):
  `sso-auth`만으로 보호되는 Traefik backend를 공유 `edge_net`에서 빼고 Traefik만 함께 붙는 전용 내부 ingress 망에 두는 accepted decision.
- [`PROD-ADR-0022`](0022-home-lab-membership.md):
  HOME 구성원을 root include로, LAB을 `labs/`로 나누는 퇴역한 ADR 규칙을 유지하면서 comfyui·neo4j·open-notebook·pact-broker·wiremock·terrakube를 LAB으로 옮기고 단일 노드 opensearch 등을 퇴역시키는 accepted decision.
- [`PROD-ADR-0023`](0023-ollama-on-server-b.md):
  Ollama를 서버 B의 native 설치로 옮기고 HOME에는 `ollama-exporter`만 남기는 accepted decision.
- [`PROD-ADR-0024`](0024-openbao-native-tls-trust.md):
  OpenBao native TLS 신뢰 계약을 정한 accepted decision.

###### Classification
<!-- core-payload-level:4 -->

이 디렉터리의 문서는 모두 ADR 유형이며 `PROD-ADR-NNNN` 식별자를 쓴다. 새 번호 체계에서 삭제되는 번호는 Registry `reserved_history`가 보관하며, 삭제된 본문은 현재 지식이나 복구 경로로 쓰지 않는다.

이 Stage의 Description과 ADR은 개발 중의 임시 산출물이며 영구 정본이나 역사 보존
기록이 아니다. 현재 사실은 승격된 durable 소유자(`docs/00.workspace/`, Stage 05 운영
문서와 실제 구현)가 소유한다. 승격이 끝난 member는 남길 내용을 현재 소유자에 요약한
뒤 삭제하고 이 README에서 링크를 지운다. 새 작업은 최종 새 번호 체계의 1번부터
시작한다. `accepted`·`approved` 같은 상태 표기만으로 살아 있는 의무가 완료되지 않는다.

##### Owners

이 README의 소유자는 frontmatter `owner`의 `@buenhyden`이다. 목록에 있는 각 항목의 소유자는 이 README가 따로 기록하지 않는다.

#### Usage

##### Entry Points

###### Upstream and Downstream
<!-- core-payload-level:4 -->

- [Architecture](../README.md)
- [Architecture Descriptions](../01.descriptions/README.md)
- [Product Requirements](../../01.requirements/README.md)
- [Specifications](../../03.specs/README.md)
- [Operations](../../05.operations/README.md)

###### Policy and Templates
<!-- core-payload-level:4 -->

- [에이전트 작업 규칙](../AGENTS.md)
- [Product ADR Template](../../99.templates/02.templates/02.architecture/product-architecture-decision.template.md)
- [문서 작성 계약](../../00.workspace/03.process/0003-documentation-protocol.md#readme-and-agentsmd): README와 AGENTS.md의 역할 구분
- [README 템플릿](../../99.templates/02.templates/93.common/readme-stage.template.md): 이 README의 양식 원본이며 형식은 Stage 99 Registry의 profile이 소유합니다

##### Checks

###### Authoring Flow
<!-- core-payload-level:4 -->

1. 상위 [Architecture Description](../01.descriptions/README.md)을 확인한다.
2. 기존 ADR이 같은 선택을 이미 소유하는지 확인한다.
3. 새 ADR은 [`product-architecture-decision.template.md`](../../99.templates/02.templates/02.architecture/product-architecture-decision.template.md)를 사용하고 `PROD-ADR-####` 식별자를 쓴다.
4. 선택, alternatives, rationale와 consequences를 보존한다.
5. 이전 결정을 대체하면 새 ADR의 Decision `Authority and Effect` 아래
   `Supersession` 제목에 대체한 내용을 요약하고, 이전
   ADR은 삭제한 뒤 번호를 Registry `reserved_history`에 둔다. `supersedes`,
   `superseded_by` metadata와 `deprecated`·`superseded` 상태는 쓰지 않는다.

###### Documentation Standards
<!-- core-payload-level:4 -->

- `<4-digit-id>-<slug>.md`, `artifact_id: PROD-ADR-<4-digit-id>`,
  `type: sdlc/architecture-decision`을 일치시킨다.
- `parent_ids`는 실제 Architecture Description만 포함한다.
- 구현 계약과 검증 기준은 관련 Spec, 운영 절차는 Stage 05에 둔다.
- 결정 확인 근거가 없는 runtime 상태는 주장하지 않는다.

###### Transition and Exit
<!-- core-payload-level:4 -->

ADR는 `architecture-decision` 수명주기를 따라 proposed에서 accepted 또는 rejected로 전이하며 둘 다 종료 상태이다. 승격이 끝났거나 다른 ADR이 대체한 ADR은 남아야 할 내용을 현재 소유자나 대체 ADR에 두고 삭제하며 번호를 Registry `reserved_history`에 추가한다.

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
