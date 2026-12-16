---
title: "System Operations Guide"
version: "1.6.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "GDE-0099"
parent_ids:
- "POL-0006"
created: "2026-10-01"
next_review_at: "2027-05-13"
---

# System Operations Guide

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the guide payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose

##### Audience

한 호스트에서 HOME 서비스와 개발 작업을 함께 운영하는 사람이 요청 경로, 공통 의존성, 장애 영향을 확인하고 다음 절차를 찾을 때 읽는다.

##### Outcome

이 가이드는 한 호스트에서 HOME 서비스와 개발 작업을 함께 운영할 때 필요한 요청 경로, 공통 의존성, 장애 영향과 다음 절차를 설명한다.

대상 독자는 한 호스트에서 HOME 서비스와 개발 작업을 함께 운영하는 사람이다.
목표는 필요한 선택과 점검을 찾는 것이며, 서비스 기동이나 복구 성공을 선언하는
것이 아니다. 구조와 단일 호스트 한계는 이 가이드가 설명하고 선택·통제는 [POL-0078](../../02.policies/01.common/0078-compose-profile-vocabulary.md)이
소유한다. 실행 전에는 해당 서비스 Guide의 구현 경로와 Policy, Runbook을 확인한다.

[루트 Compose](../../../../docker-compose.yml)는 파일 병합과 공통 network·secret
선언을, 각 fragment는 서비스 선택·mount·접속·의존 조건을 소유한다. 이 Guide는
서비스 소유권을 다시 등록하지 않는다. [역할 인덱스](../../../../README.md)에서 티어를
고른 뒤 subject 행의 세 역할을 따라간다. 서비스가 여러 개 묶인 subject의
초기화·exporter·worker도 같은 소유 문서에서 확인한다.

###### Boundaries
<!-- core-payload-level:4 -->

- [REQ-0018](../../../01.requirements/0018-home-development-host.md): 운영 문서·검증·복구 요구.
- [루트 구현](../../../../docker-compose.yml), [공통 template](../../../../infra/common-optimizations.yml): 선언의 원본.
- [POL-0006](../../02.policies/01.common/0006-infrastructure-optimization-governance.md), [POL-0078](../../02.policies/01.common/0078-compose-profile-vocabulary.md): 공통 통제와 선택의 원본.

- [Operations](../../README.md), [서비스별 Guide](../../../../README.md), [정책](../../02.policies/README.md), [절차](../../03.runbooks/README.md)
- [Incident 탐색](../../04.incidents/README.md): 실제 영향과 사건 증거 기록.

#### Prerequisites

##### Environment

이 가이드가 전제하는 구현과 환경 사실은 아래 항목에 정리한다.

###### Selection and readiness
<!-- core-payload-level:4 -->

HOME의 이름 있는 profile 조합, 각 selector의 목적과 동반 선택·제외 조건은
[POL-0078](../../02.policies/01.common/0078-compose-profile-vocabulary.md#home-activation)이
소유한다. `core`만으로 AI와 workflow를 포함한 HOME 전체가 선택되지는 않는다.
DEV·OPTIONAL·LAB 분류와 실제 profile 이름을 혼동하지 않으며, 필요한 소비자가
있는 기능만 선택한다. update·IaC·backup·부하 작업은 해당 목적의 명시적 실행이다.

현재 root에 포함된 서비스는 모두 profile을 선언한다. profile과 서비스 대상을
모두 지정하지 않으면 서비스가 선택되지 않는다. 여러 profile은 합집합이며,
서비스를 직접 지정하면 profile을 켜지 않아도 그 서비스가 실행 대상이 될 수
있다. 따라서 좁은 profile만으로 실행 부수 효과를 차단했다고 보지 않는다.
선택 의미는 [Docker Compose 공식 설명](https://docs.docker.com/compose/how-tos/profiles/)과
POL-0078을 함께 확인한다. profile은 보안 격리나 별도 호스트가 아니다.

| 확인 수준 | 확인하는 사실 | 아직 증명하지 못하는 것 |
| --- | --- | --- |
| 정적 선택·구성 검증 | include, profile, 참조 경로와 선언된 의존성의 일관성 | 실제 mount, credential, 자원 여유, 애플리케이션 동작 |
| 초기화 작업 완료 | `hy-home.role: job` 작업의 종료 코드 0과 완료 조건 | 이후 daemon의 가용성 또는 데이터 복구 |
| 컨테이너 실행·health | 각 소스가 정의한 검사 통과 | 인증·권한·업무 요청의 성공 |
| 인증된 기능 점검 | 허용 사용자와 대상 기능의 실제 결과 | 다른 기능, 부하 여유 또는 복구 가능성 |
| 보호된 백업과 격리 복원 | 명시한 범위·복구 시점의 복원 및 앱 검증 | 다른 데이터와 전체 호스트 장애 복구 |

역할은 `hy-home.role` label이 정한다. `job`은 종료 코드 0으로 끝나야 완료이고, 그 밖의 서비스는 실행 중이며 선언한 healthcheck를 통과해야 준비된 것이다. `restart` 정책은 Docker의 재시작 동작일 뿐 역할 판정에 쓰지 않는다. `lab.py select`는 선택한 closure의 `jobs`를 보여 주고, `compose_start`와 common controls 검사는 같은 label을 읽는다.

티어 번호는 기동 순서가 아니다. 예를 들어 [Airflow](../../../../infra/07-workflow/airflow/docker-compose.yml)는
`airflow-init`의 `service_completed_successfully`를 기다린다. 관리 DB·broker의 주소를 사용하는 것과
Compose의 `depends_on`으로 기동을 기다리는 것은 별개다. Keycloak과 OAuth2 Proxy,
workflow의 실제 관리 DB·broker 연결도 각 선언에서 확인한다. 조건 의미는
[Compose 기동 순서](https://docs.docker.com/compose/how-tos/startup-order/)를 따른다.
재부팅 뒤에는 [RUN-0098](../../03.runbooks/01.common/0098-cold-start-and-reboot.md)의 단계별 확인을
사용하며, 이전 날짜의 리허설을 현재 상태의 증거로 대신하지 않는다.

###### Isolated readiness rehearsal
<!-- core-payload-level:4 -->

공유 HOME stack을 건드리지 않고 기동·health·정리 계약을 확인하는 저장소 로컬 rehearsal이 세 갈래 있다.
모두 자기 실행 전용 Docker 자원과 합성 입력만 쓰며, `preflight → allocate → execute → verify →
summarize → cleanup` 순서로 돈다. 실패해도 필요한 검증을 건너뛰지 않고 자기가 만든 자원의 정리
결과와 함께 0이 아닌 코드로 끝난다.

| Lane | 진입점 | 범위와 결과 |
| --- | --- | --- |
| Compose readiness | `scripts/operations/check-compose-core-readiness.sh`(`--preflight`, `--scenario startup-readiness`, `--scenario negative-timeout`, `--cleanup-only --project-name <name>`) | 정확히 `keycloak`, `oauth2-proxy`, `traefik`만 `hyhome-crr-20260719-<숫자>-<소문자·숫자 8자>` 전용 project로 띄워 기본 180초 안의 health를 본다. 종료 코드: 0 통과, 2 사용법, 10 preflight/범위, 20 기동, 30 readiness, 50 정리 모호 |
| Supply chain | `scripts/security/verify-sample-service-supply-chain.sh`, `scripts/validation/check-supply-chain-policy.py` | `examples/sample-web-service/` image digest에 SBOM·policy·provenance·서명과 음성 fixture를 묶어 판정한다. digest 불일치는 fail-closed |
| Local delivery | `scripts/operations/rehearse-sample-service-delivery.sh` | 검증된 digest로 canary, promotion, 주입 실패와 이전 digest rollback을 확인한다 |

자동 정리와 promotion은 그 lane이 할당하고 Compose project label로 확인한 자원에만 작용한다. 운영
HOME project(`hy-home-infra`)와 공유 데이터, registry 게시, 원격 배포, 실제 credential, GitHub 설정 변경은
범위가 아니다. 이 결과는 합성 입력의 정적·격리 증거일 뿐 운영 데이터나 공유 runtime의 상태를 증명하지
않으며, 설정 rollback과 데이터 복구는 별개다. 원본 artifact와 로그는 실행이 끝나면 지우고, secret을 뺀
요약만 현재 Task에 남긴다. 이미 수용된 rehearsal을 매 commit마다 다시 돌리지 않는다.

##### Authority

이 가이드는 실행 권한을 부여하지 않는다. OpenBao unseal·인증, 파괴적 복구 승인은 각 Runbook이 소유한다.

#### Procedure

##### Steps

###### Actions
<!-- core-payload-level:4 -->

요청·데이터 경로와 티어 책임은 아래에 정리한다.

###### Request and authentication paths
<!-- core-payload-level:4 -->

브라우저의 서비스 도메인 요청은 호스트에 게시된 [Traefik](../../../../infra/01-gateway/traefik/docker-compose.yml)
진입점으로 들어간다. [정적 설정](../../../../infra/01-gateway/traefik/config/traefik.yml)의
웹 진입점은 TLS 진입점으로 전환하며, 명시적으로 활성화한 router가 `edge_net`의
앱으로 보낸다. 실제 hostname·port·인증 middleware는 대상 서비스의 labels와
[동적 middleware](../../../../infra/01-gateway/traefik/dynamic/middleware.yml)가 결정한다.
모든 host 게시 포트가 이 경로를 통과하는 것은 아니다. 예를 들어 관리 PostgreSQL은
loopback, 관리 Valkey는 설정된 LAN 주소에 게시된다. 직접 접속도 서비스 Policy의
접근 경계를 확인한다.

- **Proxy 인증 경로**: Flower처럼 SSO middleware를 붙인 요청은
  Traefik → OAuth2 Proxy의 인증 확인 → 앱으로 흐른다. 로그인은 Keycloak으로
  이동하고 OAuth2 Proxy callback으로 돌아온다. [OAuth2 Proxy 선언](../../../../infra/02-auth/oauth2-proxy/docker-compose.yml)은
  기본 session 저장소를 관리 Valkey로 지정한다. 공통 middleware는 사용자 식별
  헤더만 전달하므로 이것만으로 앱 고유 권한이나 API token 인증을 대신하지 않는다.
- **앱 자체 로그인 경로**: Grafana는 Compose에 선언된 Keycloak
  OIDC/OAuth 설정을 사용한다. gateway 통과와 앱 내부 로그인·role 승인을 따로
  확인한다. 적용 차이는 [앱 인증 통합](../03.identity-and-access/0079-application-auth-integration.md),
  [Grafana](../07.observability/0041-grafana.md)가 소유한다. Open WebUI는 2026-11-10 이후
  gateway route 없는 [독립 LAB](../15.labs/0057-open-webui.md)이다.
- **인증의 데이터 의존성**: [Keycloak 선언](../../../../infra/02-auth/keycloak/docker-compose.yml)은
  관리 PostgreSQL을 사용한다. 여러 앱의 로그인이 함께 실패하면 gateway만
  재시작하지 말고 Keycloak과 관리 DB, proxy 경로라면 Valkey까지 영향 범위를 좁힌다.

[OpenBao 선언](../../../../infra/03-security/openbao/docker-compose.yml)의 healthcheck는
`bao status` 종료 코드 0(unsealed)만 허용한다. 공식 [status 설명](https://openbao.org/docs/2.6.x/commands/status/)에서
2는 sealed 상태이며 Agent의 시작은 서버 health를 기다린다. Agent 검사
[health-agent.sh](../../../../infra/03-security/openbao/scripts/health-agent.sh)는 token 파일·`bao token lookup`과
`agent.hcl`의 각 template 출력 byte·권한·KV version을 대조하지만 앱의 소비는 확인하지 않는다.
따라서 두 컨테이너가 healthy여도 소비자 갱신은 별도로 검증해야 한다.
[Agent 설정](../../../../infra/03-security/openbao/config/agent.hcl)의 출력 mount와
root Docker Secret 파일 소비 경로도 별개다. 자동 전달이나 모든 credential의
자동 회전을 추론하지 않는다. bootstrap·사람 로그인·SecretID 전달은
[OpenBao Runbook](../../03.runbooks/04.security-and-secrets/0085-openbao.md), 재기동 연결은 RUN-0098이 소유한다.

###### Data paths and shared resources
<!-- core-payload-level:4 -->

[관리 PostgreSQL·Valkey](../../../../infra/04-data/mng-db/docker-compose.yml)는 인증과
workflow가 공유하는 상태·queue 기반이다. [Airflow](../../../../infra/07-workflow/airflow/docker-compose.yml)는
PostgreSQL metadata, Valkey broker, DAG·plugin·log mount를 사용하고,
[n8n](../../../../infra/07-workflow/n8n/docker-compose.yml)은 PostgreSQL과 queue broker,
worker·외부 runner를 함께 사용한다. UI가 열리는 것과 작업 완료는 다르다.
Airflow, n8n, OAuth2 Proxy는 공유 `mng-valkey`를 쓰며 앱별 전용 Valkey는 없다.
이 공유 상태를 중단하면 여러 소비자에게 영향이 간다.

Open WebUI는 HOME network에 합류하지 않는 독립 LAB이며 승인된 Ollama endpoint만 LAB 입력으로 받는다.
Qdrant는 별도 vector 저장소이며 `ai` 선택에 포함된다는 사실만으로 모든 앱의
검색 요청이 Qdrant를 거친다고 해석하지 않는다. [Ollama](../../../../infra/08-ai/ollama/docker-compose.yml) 엔진은 서버 B에서 실행되고
ComfyUI는 HOME에서 퇴역했다(PROD-ADR-0023). HOME에는 GPU 워크로드가 없고 Ollama의 병렬·적재·queue
설정은 서버 B의 동시 처리 안전성을 증명하지 않는다. model·cache와 재생성 불가능한 입력·출력도 구분한다.

[SeaweedFS](../../../../infra/04-data/seaweedfs/docker-compose.yml)의 master → volume·filer →
S3와 bucket 준비는 [Loki·Tempo](../../../../infra/06-observability/docker-compose.yml)의
object 저장 경로와 [lakehouse LAB](../15.labs/0094-lakehouse.md)의 기반이다. Loki·Tempo는 bucket
작업 성공을 기다리지만 이것만으로 과거 데이터 조회·보존·복구가 검증되지는 않는다.
메트릭·로그·가용성 신호는 같은 호스트와 저장소에 의존하므로 관측 장애와 앱
장애를 구분한다. Grafana 화면 하나의 실패를 전체 앱 장애로 확대하지 않는다.

호스트 전원·Docker daemon·디스크·GPU는 공통 실패 영역이다. mount와 engine별
보존 범위는 [백업 Policy](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md), network별 peer는
[0077](../02.gateway-and-networking/0077-ip-address-management.md)이 소유한다. 컨테이너 자원 상한은
[공통 template](../../../../infra/common-optimizations.yml)과 서비스 override에서 읽는다.
같은 디스크의 복사본, 여러 컨테이너 또는 별도 profile은 물리적 장애 격리가 아니다. profile은 같은 Docker daemon 장애를 공유하고 공유 Compose network는 완전한 격리가 증명된 경계가 아니라 기존 구현의 신뢰 경계다. Git 설정 rollback은 database migration을 되돌리지 못하며, 단일 노드 object storage는 단일 호스트 HA를 주장하지 않는다.

###### Tier responsibilities and impact
<!-- core-payload-level:4 -->

아래는 책임과 의존성 탐색표다. 서비스 명단이나 기동 순서를 다시 정의하지 않는다.
각 링크의 subject에서 구현·Policy·Runbook을 확인한다. 티어 안에서도 HOME과
선택 기능이 섞이므로 선택은 POL-0078에서 확인한다.

| 티어 | 운영 책임과 대표 subject | 주요 의존성과 장애 영향 |
| --- | --- | --- |
| 01 Gateway | [Traefik](../02.gateway-and-networking/0013-traefik.md): 도메인 요청 진입 | 인증 경로와 대상 앱의 network·readiness; ingress 실패는 여러 웹 앱에 영향 |
| 02 Auth | [Keycloak](../03.identity-and-access/0014-keycloak.md), [OAuth2 Proxy](../03.identity-and-access/0015-oauth2-proxy.md): 로그인과 세션 | 관리 PostgreSQL·Valkey, gateway·CA; 여러 앱 로그인에 공통 영향 |
| 03 Security | [OpenBao](../04.security-and-secrets/0085-openbao.md): secret authority와 renderer | owner unseal·인증, 보존된 Raft·Agent 상태; healthy만으로 소비자 갱신 불명 |
| 04 Data | [관리 DB](../05.databases-and-storage/0028-management-database.md), [개발 DB](../05.databases-and-storage/0100-development-database.md), [객체 저장소](../05.databases-and-storage/0024-seaweedfs.md), [Neo4j](../05.databases-and-storage/0033-neo4j.md), [Qdrant](../09.ai-and-search/0034-qdrant.md), [RedisInsight](../05.databases-and-storage/0076-redisinsight.md) | 공유 상태와 선택적 DB 관리; 대상 데이터와 관리 UI 상태를 구분 |
| 05 Messaging | [Kafka](../06.messaging-and-cdc/0036-kafka.md): 메시지·schema·connector | broker와 초기화; CDC 선택은 관리 DB 준비도 필요, 재처리 여부는 서비스 판단 |
| 06 Observability | [LGTM](../07.observability/0042-lgtm-stack.md), [Dozzle](../07.observability/0072-dozzle.md) | 공유 객체 저장소·host/GPU 가시성; Dozzle leaf는 기존 admin 선택 유지 |
| 07 Workflow | [Airflow](../08.workflows-and-automation/0050-airflow.md), [n8n](../08.workflows-and-automation/0053-n8n.md): 스케줄·작업 실행 | 관리 DB·broker·초기화·worker·runner; 화면 성공은 작업 성공이 아님 |
| 08 AI | [Ollama](../09.ai-and-search/0056-ollama.md), [ComfyUI 퇴역 기록](../09.ai-and-search/0081-comfyui.md), [Crawl4AI](../09.ai-and-search/0091-crawl4ai.md), [MLflow](../13.analytics-and-data-quality/0088-mlflow.md) | 추론·실험 상태; 관리 DB·객체 저장소·GPU 경계 |
| 09 Platform Operations | [Terrakube LAB](../15.labs/0069-terrakube.md), [OpenTofu](../10.platform-and-backup/0082-opentofu.md), [Registry](../10.platform-and-backup/0065-registry.md), [Renovate](../10.platform-and-backup/0083-renovate.md), [백업](../10.platform-and-backup/0021-backup-and-restore.md) | IaC·아티팩트·의존성·공통 복구 작업; 공유 데이터 의존성 |
| 10 Communication | `infra/10-communication`에는 Compose 서비스가 없다. [Stalwart LAB](../15.labs/0070-mail.md)은 `labs/stalwart` | 독립 LAB 메일 서버와 설정 helper; HOME network 밖이며 외부 배달은 별도 범위 |
| 11 Quality | [k6](../12.testing-and-quality/0061-k6.md), [성능 검사](../12.testing-and-quality/0064-performance-testing.md), [SonarQube LAB](../15.labs/0066-sonarqube.md), [WireMock](../12.testing-and-quality/0092-wiremock.md), [Pact](../12.testing-and-quality/0093-pact-broker.md), [Conftest](../12.testing-and-quality/0095-conftest.md), [Mailpit](../11.mail-and-notifications/0084-mailpit.md) | 승인된 대상·합성 데이터·계약·정책 검사; 개발 캡처와 운영 메일 구분 |
| 12 Analytics | `infra/12-analytics`에는 Compose 서비스가 없다. [Lakehouse](../15.labs/0094-lakehouse.md), [Superset](../15.labs/0097-superset.md), [dbt](../15.labs/0090-dbt.md), [JupyterLab](../15.labs/0089-jupyterlab.md)(모두 `labs/`의 독립 LAB) | 공유 객체·catalog·관리 DB와 명시적 분석 작업; 선택이 전체 파이프라인 기동을 뜻하지 않음 |
| 13 Experience | HOME 서비스 없음; [Storybook](../15.labs/0101-storybook.md)은 2026-12-10부터 LAB | 해당 없음 |

###### Exceptions
<!-- core-payload-level:4 -->

이 가이드는 별도 예외 절을 두지 않으며, 한계와 경계는 Environment와 Actions의 해당 본문과 Troubleshooting에 함께 적혀 있다.

##### Expected Results

| 운영 필요 | 공통 소유자와 점검 범위 | 확인되지 않았을 때의 경계 |
| --- | --- | --- |
| 기동·재부팅 | [RUN-0098](../../03.runbooks/01.common/0098-cold-start-and-reboot.md), [선택 Policy](../../02.policies/01.common/0078-compose-profile-vocabulary.md) | owner unseal·인증·각 앱 확인 없이 무인 복귀를 주장하지 않는다 |
| 인증·secret | [앱 인증 Policy](../../02.policies/03.identity-and-access/0079-application-auth-integration.md), [OpenBao Policy](../../02.policies/04.security-and-secrets/0085-openbao.md) | route 통과, 사용자 권한, renderer 전달을 각각 확인; 미구현 통합은 @buenhyden이 구현 변경을 별도 결정 |
| 백업·복구 | [0021 Guide](../10.platform-and-backup/0021-backup-and-restore.md), [Policy](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md), [Runbook](../../03.runbooks/10.platform-and-backup/0021-backup-and-restore.md) | snapshot 존재·원격 copy·정적 검사만으로 전체 export·앱 복원 성공을 주장하지 않는다. 호환되는 격리 복원 증거가 없으면 @buenhyden과 해당 상태 소유자가 별도 리허설을 준비 |
| 버전·구성 변경 | [0086 Guide](../10.platform-and-backup/0086-dependency-version-management.md), [Policy](../../02.policies/10.platform-and-backup/0086-dependency-version-management.md), [Runbook](../../03.runbooks/10.platform-and-backup/0086-dependency-version-management.md), [공통 적용 통제](../../02.policies/01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary) | 선언 pin과 실제 실행 버전은 별도; Git rollback은 DB migration rollback이 아님 |
| 용량·경합 | [공통 자원 통제](../../02.policies/01.common/0006-infrastructure-optimization-governance.md), [저장소 진단](../../03.runbooks/05.databases-and-storage/0035-storage-exhaustion.md), [GPU 진단](../../03.runbooks/09.ai-and-search/0055-gpu-recovery.md) | 자동 전체 부하 조정이나 용량 보장은 미검증; @buenhyden이 측정·대상별 제한 조정을 결정 |
| 여러 서비스 동시 장애 | [시스템 진단](../../03.runbooks/01.common/0099-system-operations.md), [network Policy](../../02.policies/02.gateway-and-networking/0077-ip-address-management.md) | 공통 원인 후보를 구분한 뒤 기존 서비스 절차로 전달; 근거 없는 전체 restart·복원 금지 |

이 표가 공통 통제의 진입점이므로 별도 시스템 Policy는 두지 않는다. 실제 통제는
연결된 기존 Policy가 소유한다. 출력에는 secret 값, 인증 헤더·cookie, raw payload,
비공개 resolved path를 넣지 않는다. 읽지 않았거나 실행하지 않은 항목은 `NOT_RUN`으로
남긴다. source와 공식 문서 비교는 정적 근거이며 현재 운영·복구 결과가 아니다.

#### Troubleshooting

##### Symptoms

여러 서비스가 함께 실패하면 위 Expected Results 표에서 공통 소유자를 찾고, 관찰과 분기는
[RUN-0099](../../03.runbooks/01.common/0099-system-operations.md)로 넘긴다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

장애 원인이 여러 티어에 걸치면 [RUN-0099](../../03.runbooks/01.common/0099-system-operations.md)의
관찰 → 분기 → 서비스 절차 흐름을 사용한다. 예정된 재부팅은 RUN-0098,
백업과 복원은 RUN-0021, 업데이트는 RUN-0086에서 시작한다. 인증·data·network
변경이나 파괴적 복구는 대상, 승인, 중단 조건을 해당 절차에서 다시 확인한다.

##### Next Action

여러 서비스가 함께 실패하거나 원인이 여러 티어에 걸치면 [RUN-0099](../../03.runbooks/01.common/0099-system-operations.md)의 관찰, 분기, 서비스 절차 흐름으로 넘긴다. 예정된 재부팅은 RUN-0098, 백업과 복원은 RUN-0021, 업데이트는 RUN-0086에서 시작한다.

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
