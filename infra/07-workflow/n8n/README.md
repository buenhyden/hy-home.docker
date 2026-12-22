---
title: "n8n 워크플로 자동화"
version: "2.4.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2025-11-12"
---

# n8n 워크플로 자동화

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

###### Overview
<!-- core-payload-level:4 -->

n8n은 시각적 인터페이스로 워크플로우 자동화를 구현하는 로우코드 도구이다. 복잡한 Airflow DAG와 달리 직관적인 노드 연결로 API 통합, 웹후크 처리, 이벤트 기반 자동화를 빠르게 배포할 수 있다.

2026-10-04 확인한 [선정 버전의 공식 LICENSE](https://github.com/n8n-io/n8n/blob/f5da43d99f6599a24574206f922625dcabfd4de0/LICENSE.md)는
일반 소스에 Sustainable Use License, Enterprise 부분에 별도 조건을 적용합니다.
무료 내부 자체 호스팅과 무제한 오픈소스·외부 제공 권한을 동일하게 취급하지 않습니다.

###### Audience
<!-- core-payload-level:4 -->

이 README의 주요 독자:

- Workflow Operators
- Integration Developers

###### Scope
<!-- core-payload-level:4 -->

###### In Scope
<!-- core-payload-level:5 -->

- n8n 메인 서비스, worker, task runner, 메타데이터 DB, queue 모드 compose 연결
- 비밀이 아닌 환경 변수와 런타임 토폴로지 노트
- 정식 가이드, 정책, 런북, 워크플로우 스펙으로의 연결

###### Out of Scope
<!-- core-payload-level:5 -->

- Airflow DAG 작성 및 스케줄러 운영
- n8n 자격 증명 값, 워크플로우 시크릿, 내보낸 비공개 워크플로우 데이터
- 서드파티 SaaS 계정 설정

###### Structure
<!-- core-payload-level:4 -->

```text
n8n/
├── Dockerfile
├── dev.Dockerfile
├── docker-compose.yml  # n8n, worker, task runner, and queue wiring
├── docker-entrypoint*.sh
├── custom/
├── n8n-task-runners.json
├── n8n-runner-vm-hardening.cjs
├── workloads/
└── README.md           # This file
```

###### Architecture
<!-- core-payload-level:4 -->

n8n 환경은 고성능과 확장성을 위해 분산 모드로 구성된다:

- **Main Service**: UI 제공 및 워크플로우 관리.
- **Worker**: 실제 태스크 실행 담당 (Valkey 큐 기반).
- **Task Runner**: 특정 복잡한 태스크를 격리된 환경에서 안전하게 처리.
- **Valkey**: 워커 간 작업 분배를 위한 메시지 브로커.

###### 선택형 공유 계정과 Ollama 실행 경로
<!-- core-payload-level:5 -->

기본 broker는 공유 `mng-valkey`의 `n8n` 이름 계정(`N8N_VALKEY_USERNAME=n8n`,
`N8N_VALKEY_SECRET=mng_valkey_n8n_password`, DB0)입니다. rollback은 빈 username과
`mng_valkey_password`(default 계정)이며 host·DB0는 같습니다.
두 entrypoint는 Host/User/Secret/DB와 실제 Queue 변수가 같은지 검사하고 혼합 입력을
거부합니다. 앱별 전용 Valkey pair는 PROD-ADR-0022 결정 10으로 제거되어 지원하지 않습니다. 설정이 준비됐다는
사실은 실제 Bull queue의 인증·Retry·복원 인수가 아닙니다.

Ollama는 서버 B(`http://192.168.0.22:11434`)에서 실행되며 `n8n-worker`는 `n8n_net`으로 LAN에 닿습니다. 전용 `n8n_ollama_net`은 없고 Main/Code Runner에는 추가 망을 주지 않습니다.
`n8n-worker`는 manifest-outbox notifier용으로 내부 `opsflow_notifier_db_net`(dev-pg와만 공유)과
`opsflow_capture_net`(Mailpit과만 공유, 둘 다 루트 Compose 선언)에도 붙습니다. `dev_data_net`에는 붙지 않습니다. 별도 overlay 없이 base 파일에 있습니다. 저장된 Ollama Credential·Node
실행과 거부·복구는 별도이며 Cloud 호출·fallback은 추가하지 않습니다.
정확한 선택과 인수 절차는
[워크플로와 자동화 런북 목록](../../../docs/05.operations/03.runbooks/08.workflows-and-automation/README.md)의
n8n Runbook 「선택형 공유 Valkey 계정과 Local Ollama」 절이 소유합니다.

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| Traefik router `n8n` -> `${N8N_PORT:-5678}` | `n8n` main | 브라우저 UI·API 사용자(Traefik `gateway-standard-chain@file` 경유) | gateway SSO 없이 UI·API 로그인은 n8n 자체 인증이 맡고 요청 본문 상한은 `N8N_PAYLOAD_SIZE_MAX`이다 | main healthcheck `/healthz/readiness`가 선언되어 있으며 복구는 RUN-0053을 따른다 |
| Task broker `${N8N_BROKER_PORT:-5679}` (`10.250.23.2`) | `n8n-worker` | `n8n-task-runner-worker` | 내부·격리 `n8n_worker_runner_net` 주소에만 bind하며 runner는 `n8n_runner_auth_token`을 launcher에 전달한다 | worker healthcheck가 같은 주소의 `/healthz`를 쓰지만 probe 통과가 runner 호환성을 입증하지 않는다 |
| Queue broker `${N8N_VALKEY_HOST:-mng-valkey}` | `n8n` main(Valkey 큐에 작업 분배) | `n8n-worker` | `N8N_VALKEY_HOST`와 `N8N_VALKEY_SECRET`의 지원 쌍만 허용하는 queue 모드 Bull queue이다 | 두 entrypoint가 Host/User/Secret/DB 혼합 입력을 거부한다 |
| OTLP 추적 `http://alloy:4318` | `n8n`, `n8n-worker` | Alloy | `N8N_OTEL_EXPORTER_OTLP_ENDPOINT`로 workflow·node span을 보내며 credential과 실행 payload는 넣지 않는다 | Alloy가 없으면 시작 연결 확인 오류를 로그에 남기고 추적만 건너뛴다 |
| 공유 웹 검색 `searxng` (`N8N_INSTANCE_AI_SEARXNG_URL`) | `searxng`(`infra/08-ai/searxng`, OPS-0110) | n8n Assistant(`n8n` main) | `n8n` main만 internal `search_net`에 합류한다. worker·task runner·sandbox는 합류하지 않는다(POL-0110) | SearXNG가 없으면 Assistant 웹 검색만 실패한다 |
| 검색 gate `searxng`·`firecrawl`·`crawl4ai`.`${DEFAULT_URL}` (Traefik 443) | 각 gate(`infra/08-ai/`) | `workloads/search-tools/` 흐름(`n8n` main·`n8n-worker`) | `extra_hosts`가 세 이름만 Traefik LAN 주소로 묶고 `NODE_EXTRA_CA_CERTS`가 HOME root CA를 더하며 인증서 검사는 켠다. 자격은 n8n credential 이름으로만 참조한다 | gate 거부·429·시간 초과·UNKNOWN은 다음 provider로 넘기지 않고 typed 결과로 끝낸다 |
| `blog-ingestion` `/v1/summary` | `blog-ingestion` | Traefik(내부·격리 `blog_export_net` 공유) | 인증 없는 `/v1/summary` 요청은 401을 반환한다 | Compose healthcheck가 인증 없는 `/v1/summary`의 401로 상태를 확인한다 |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

호스트로 게시하는 포트 선언이 없다. 연결 네트워크는 `blog_export_net`, `blog_ingestion_metrics_net`, `edge_net`, `mng_data_net`, `n8n_blog_ingest_net`, `n8n_net`, `n8n_sandbox_net`, `n8n_sandbox_outbound_net`, `n8n_sandbox_runner_net`, `n8n_worker_metrics_net`, `n8n_worker_runner_net`, `search_net`, `obs_net`, `opsflow_capture_net`, `opsflow_notifier_db_net`이다. (출처: `infra/07-workflow/n8n/docker-compose.yml`의 `n8n`, `n8n-worker`, `n8n-task-runner-worker`, `n8n-sandbox-certs`, `n8n-sandbox-api`, `n8n-sandbox-runner-1`, `blog-ingestion` 서비스)

###### Security Boundary
<!-- core-payload-level:4 -->

Compose가 참조하는 secret은 `${N8N_VALKEY_SECRET:-mng_valkey_n8n_password}`, `n8n_db_password`, `n8n_encryption_key`, `n8n_runner_auth_token`, `n8n_sandbox_api_key`, `n8n_sandbox_runner_api_key`, `n8n_sandbox_runner_registration_token`이며 값은 저장소에 두지 않는다. 호스트로 게시하는 포트 선언은 없다. (출처: `infra/07-workflow/n8n/docker-compose.yml`의 `n8n`, `n8n-worker`, `n8n-task-runner-worker`, `n8n-sandbox-certs`, `n8n-sandbox-api`, `n8n-sandbox-runner-1`, `blog-ingestion` 서비스)

#### Usage

##### Prerequisites

###### Tech Stack
<!-- core-payload-level:4 -->

| Component | Technology | Version | Note |
| :--- | :--- | :--- | :--- |
| Core Service | n8n | declared version | Node.js 기반 |
| Metadata DB | PostgreSQL | Management PostgreSQL | `infra/04-data/mng-db`를 통해 관리됨 |
| Queue Broker | Valkey (Redis 호환) | 선택은 `${N8N_VALKEY_HOST:-mng-valkey}`와 `${N8N_VALKEY_SECRET:-mng_valkey_n8n_password}`가 소유하며 공유 `mng-valkey`만 허용함 | Queue 오케스트레이션 |
| Task Runner | n8nio/runners | declared version | 격리된 실행 환경 |

##### Selected Start

###### Usage
<!-- core-payload-level:4 -->

공통 실행 및 문서 규칙은 [공통 Agent 거버넌스 agentic governance](../../../.agents/governance/agentic.md)와 [documentation protocol](../../../docs/00.workspace/03.process/0003-documentation-protocol.md)을 따른다.

1. n8n 설정을 변경하기 전에 연결된 운영 가이드, 정책, 런북을 검토합니다.
2. 외부 자격 증명은 n8n의 암호화된 Credentials 시스템이나 Docker Secrets에 보관합니다.
3. 통합을 추가하기 전에 간단한 로우코드 자동화와 Airflow가 소유하는 DAG 워크플로우를 구분합니다.
4. compose나 queue 모드를 변경한 뒤에는 Checks의 검증 명령을 실행합니다.
5. 병렬 워크로드를 변경할 때는 `EXECUTIONS_MODE: queue` 동작을 염두에 둡니다.

6. **Modularization**: 복잡한 로직은 `Sub-workflows`로 분리해 재사용성을 확보하십시오.
7. **Credential Safety**: 모든 외부 인증 정보는 n8n 내부의 `Credentials` 시스템에 암호화되어 저장되어야 하며 `docker-compose.yml`의 시크릿(`secrets`)으로 안전하게 공급됩니다.

#### Checks

##### Readiness

###### Validation
<!-- core-payload-level:4 -->

- README나 n8n에 영향을 주는 Compose 참조 변경 후에는 `HYHOME_COMPOSE_PROFILES='workflow-n8n' bash scripts/validation/validate-docker-compose.sh`를 실행합니다.
- n8n 문서를 준비 완료로 표시하기 전에 `bash scripts/hardening/check-all-hardening.sh`를 실행합니다.

###### SEC01 안정판 묶음
<!-- core-payload-level:5 -->

2026-10-16 KST [공식 릴리스](https://github.com/n8n-io/n8n/releases/tag/n8n%402.43.6), <!-- runtime-version-exception: compatibility — immutable source evidence reference; Compose/Dockerfile owns the deployment pin -->
[npm stable 배포](https://registry.npmjs.org/n8n/latest)와 Docker stable/latest channel의 OCI index를 대조했습니다.
요청에 인용된 이전 안정판 다음으로 발표된 패치는 webhook 요청마다 XML parser를 생성하도록 수정합니다.
공식 index·amd64 manifest·config descriptor의 digest를 각각 구분해 장부에 기록했습니다.
main·worker와 worker task runner(`n8n-task-runner-worker`; main runner는 2026-11-08 제거)를 같은 vendor stable로 맞추고 두 custom Dockerfile의 base·font builder
OCI index digest를 고정합니다. platform manifest·custom build image ID·실제 running digest는 별도 증거입니다.
fontconfig·Noto·DejaVu·Liberation·emoji 패키지는 조회한 Alpine 안정 채널의 명시 버전으로 설치합니다.
폐기된 `ttf` alias 대신 유지되는 font package를 사용하고, 최종 이미지의
`/usr/share/hy-home-font-builder-packages.txt`에 실제 설치 목록을 보존합니다.

2026-11-09 owner 결정으로 main·worker와 task runner를 최신 vendor stable로 올렸고(pin은 Compose·Dockerfile이 소유), `n8n` router는 `gateway-standard-chain@file`만 사용합니다. gateway SSO(`sso-errors`, `sso-auth`)는 두지 않으며 UI·API 로그인은 n8n 자체 인증이 맡습니다. 번들 Zod는 3 계열이라 [GHSA-mrhx-c7xc-m3w5](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5)의 영향 범위에 남으며, 요청 본문 상한 `N8N_PAYLOAD_SIZE_MAX`만 Compose의 보완 통제입니다. 새 custom image build, 서명, 전체 이미지 scan, native, HOME 적용은 `NOT_RUN`입니다.

n8n의 OpenTelemetry 모듈은 license 없이 켜지며 `N8N_OTEL_ENABLED=true`와 `N8N_OTEL_EXPORTER_OTLP_ENDPOINT=http://alloy:4318`, service별 `N8N_OTEL_EXPORTER_SERVICE_NAME`(`n8n`, `n8n-worker`)만 설정합니다. 나머지 `N8N_OTEL_*` 옵션은 기본값이라 production 실행만, 100% sampling, node span 포함, start marker span 없음입니다. 속성은 workflow·node ID와 이름, 실행 mode·상태·오류 형식, node item 수이고 credential과 실행 payload는 없지만, 실패 span에는 오류 메시지와 stack이 exception 이벤트로 실리고 외부 HTTP 요청에는 `traceparent` 헤더가 붙습니다. Alloy가 없으면 시작 연결 확인이 오류를 로그에 남기고 추적만 건너뜁니다.

n8n Assistant는 UI provider connection에서 고른 모델(`anthropic/claude-sonnet-5`)과 공유 웹 검색 `searxng`(`N8N_INSTANCE_AI_SEARXNG_URL`, `GDE-0110`)를 씁니다. 모델과 Anthropic key는 UI에서 관리하며, `N8N_INSTANCE_AI_MODEL`을 설정하면 UI 변경이 거부되므로 Compose에 두지 않습니다. SearXNG 설정·네트워크·게시는 `GDE-0110`이 다룹니다. 코드 sandbox는 HOME 선택에 포함된 별도 profile `n8n-sandbox`로 `n8n-sandbox-certs`·`n8n-sandbox-api`·privileged `n8n-sandbox-runner-1`(owner 결정 2026-11-09)을 쓰며, 세 service 모두 host port와 route가 없고 runner는 `n8n_sandbox_runner_net`과 `n8n_sandbox_outbound_net`만 사용합니다. secret 파일 3개(`n8n_sandbox_api_key`, `n8n_sandbox_runner_registration_token`, `n8n_sandbox_runner_api_key`)가 `secrets/automation/n8n/`에 있어야 `n8n`이 시작하며 자세한 보안 주의는 GDE-0053을 따릅니다. env로 설정한 sandbox 설정은 Assistant UI에서 잠기며, 이는 의도한 동작입니다.

UNIT의 네 role 정합 검사는 native workflow import·실행이나 HOME 배포를 입증하지 않습니다.
deprecated node import 거부·JSON typeVersion·webhook·Code runner·queue·PostgreSQL·SMTP·실패 경로는 NOT_RUN입니다.
Opsflow custom node의 peer/dev API와 lock도 upstream 본체가 사용하는 버전에 정렬했습니다.
퇴역한 Spec Task의 고정 입력으로 빌드한 production 이미지와 실제 PackageDirectoryLoader의 custom node
등록·동일 base peer 해석·font 검사는 ISOLATED PASS입니다. dev recipe는 별도로 빌드하지
않았습니다. 후속 전체 시험도 main readiness에서 ERROR였고 migration 완료와 cleanup
PASS까지만 확인했습니다. fixture의 mount·alias·user-folder를 맞췄으며 production
entrypoint·이미지는 바꾸지 않았습니다. SMTP·runner 업무는 미검증이고 서명·SBOM·
full-image scan·HOME 수용은 NOT_RUN입니다.
Wiki 예약이나 실제 Wiki 소비자는 이 업데이트에 추가하지 않습니다.

HOME 전환 전 MNG DB와 n8n data, 동일 encryption key의 독립 보관, queue/진행 중 실행의
중단·재개 경계를 확인합니다. 새 schema migration 후 rollback은 사전 DB·data 백업을
빈 이전 이미지 환경에 복원해야 하며 이미지 태그 변경만으로 DB 복구를 주장하지 않습니다.
실제 backup·15분 중단 한도·복원·HOME 전환은 NOT_RUN이며 총괄 통합 순서를 따릅니다.

2026-10-10 당시 후보는 공개 allowlist build context에서 두 Dockerfile을 각각 빌드했습니다.
`HYHOME_WORKFLOW_REHEARSAL=1 python3 -m unittest tests.validation.test_workflow_version_bundle`는
2026-10-10 UNIT 5건과 ISOLATED 3건 PASS(EXIT 0)였습니다. 두 variant의 실제 UID·n8n
버전·font package inventory를 network none/read-only 임시 container에서 확인했습니다.
정확한 시험 입력 SHA는 [Airflow 후보 검증 기록](../airflow/README.md#sec01-업데이트-검증-경계)에 연결합니다.
linux/amd64 custom manifest는 production
`sha256:4298977846ed580208c670a87b125ab86873958bc25057a6e9aca1fa8a5f329b`,
dev `sha256:c32096b2ded1c1c9d6a00c39f32eb3e9ecf3a82a3282910d5d77a9cef8b1c710`입니다.
이 결과는 production main/worker·runner 실행이 아니며 서명·SBOM·scan·HOME·DB 복원은 NOT_RUN입니다.

독립 검토 보완 후 native 시험은 두 후보의 immutable OCI index가 선택하는 정확한
linux/amd64 manifest를 대조한 뒤 같은 index로 실행합니다. digest/architecture/OS가 다르면
실행 전에 실패하며 mutable tag를 실제 실행 대상으로 사용하지 않습니다. 보완한 opt-in
명령은 8건 PASS(EXIT 0)였고 현재 입력 SHA는 연결된 Airflow 검증 기록이 소유합니다.

Airflow의 명시 shell lint 보완으로 해당 후보만 다시 빌드한 후, n8n 두 variant를 포함한
전체 immutable-candidate 시험 8건을 새로 수행해 PASS(EXIT 0)였습니다. n8n 이미지 내용은
그 보완에서 변경하지 않았으며, 최신 시험 입력과 새 Airflow artifact는 연결된 검증 기록에 있습니다.

위 후보 build·native 결과는 과거 고정 입력의 기록입니다. 퇴역한 Spec Task 고정 입력의 production build·
module loading 결과는 위 안정판 묶음에서 구분합니다. 위 후보 시험은 현재
bundle 버전과 맞지 않아 저장소 시험에서 제외했습니다. 현재 bundle 회귀는
`WorkflowVersionBundleTests`가 계속 검사합니다.

###### 독립 DEV 통지 워크로드
<!-- core-payload-level:5 -->

[매니페스트 outbox 통지](workloads/manifest-outbox-notifier/README.md)는
P04 SQL을 소비하는 비활성 workflow·제한된 SMTP node·합성 시험입니다.
실제 import·예약·credential·복구는 P05 Task 선행 계약 이후 검증합니다.
전체 native 시험의 자동 cleanup FAIL과 후속 정확한 소유 대상 reconciliation PASS는
별도 결과입니다. 기본 시험은 native 실행을 skip하며 명시 선택자와 고정 캐시 이미지가
필요합니다. 실행·중단·정리 절차는 Runbook Links의 탐색점의 RUN-0053이 소유합니다.
Airflow 게시 데이터의 실제 n8n 인계·combined E2E·HOME 복구는 미검증입니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

이 서비스의 런북은 다음과 같다.

- RUN-0053: `docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`

###### Traceability (Golden 5)
<!-- core-payload-level:4 -->

- **PRD**: 07-workflow PRD (`docs/01.requirements/0008-workflow.md`)
- **정책**: n8n 운영 정책 (`docs/05.operations/02.policies/08.workflows-and-automation/0053-n8n.md`)
- **Plan**: 이번 버전 소스 준비는 P17 전환 전에 퇴역한 Spec이 맡았고, 다음 버전 준비는 그 작업을 맡은 현재 Task가 기록합니다.

###### Related Documents
<!-- core-payload-level:4 -->

- [Guide 탐색](../../../docs/05.operations/01.guides/08.workflows-and-automation/README.md)
- [Policy 탐색](../../../docs/05.operations/02.policies/08.workflows-and-automation/README.md)
- [Runbook 탐색](../../../docs/05.operations/03.runbooks/08.workflows-and-automation/README.md)
- [Documentation index](../../../docs/README.md)

런타임 고정 값은 Compose/Dockerfile 선언이 소유하고 [파생된 Compose 이미지 프로젝션](../../tech-stack.versions.json)으로 드리프트를 검증합니다.

Build source authority: [Dockerfile](Dockerfile), [dev.Dockerfile](dev.Dockerfile).

###### Service Readiness
<!-- core-payload-level:4 -->

| Field | Evidence |
| --- | --- |
| Purpose | n8n Low-code Automation 서비스 leaf. [root docker-compose.yml](../../../docker-compose.yml) -> `infra/07-workflow/n8n/docker-compose.yml` 경로로 루트 include가 활성화됨. |
| Config files | `docker-compose.yml` |
| Config values | env 키: `GENERIC_TIMEZONE`, `TZ`, `DB_TYPE`, `DB_POSTGRESDB_HOST`, `DB_POSTGRESDB_PORT`, `DB_POSTGRESDB_DATABASE`, `DB_POSTGRESDB_USER`, `DB_POSTGRESDB_PASSWORD_FILE` 외 다수; 프로필: `workflow`, `workflow-n8n`, `n8n-sandbox`, Blog-data 수집 Gateway 전용 `blog-ingestion` |
| Compose linkage | [root docker-compose.yml](../../../docker-compose.yml) -> `infra/07-workflow/n8n/docker-compose.yml` 경로로 무조건 루트 include되며 프로필(`workflow`, `workflow-n8n`, `n8n-sandbox`)로 선택됨 |
| Networks | `edge_net`, `mng_data_net`, `n8n_net`, `obs_net`(main은 `search_net`, `n8n_sandbox_net`도); `n8n-worker`도 Alloy OTLP 전송을 위해 `obs_net`에 붙고, `n8n-worker`와 `blog-ingestion`만 내부·격리 `n8n_blog_ingest_net`을, Traefik과 `blog-ingestion`만 내부·격리 `blog_export_net`을 공유함. Prometheus와 `blog-ingestion`만 내부·격리 `blog_ingestion_metrics_net`(`10.250.58.0/24`)을 공유하고, Gateway 지표 listener는 소유자 전용 설정의 `metrics`로 그 망 주소 `10.250.58.2:9464`에만 bind함(`deploy/gateway-metrics.json`). runner는 `n8n_net`에 없고 `n8n-worker`와 `n8n-task-runner-worker`만 내부·격리 `n8n_worker_runner_net`을 공유함. worker의 task broker는 그 망 주소 `10.250.23.2`에만 bind하고 worker healthcheck도 그 주소를 씀. worker server(health, Prometheus metrics, 5678)는 Prometheus와만 공유하는 내부·격리 `n8n_worker_metrics_net`의 `10.250.53.2`에만 bind함. main은 queue mode에서 수동 실행을 worker로 넘기므로(n8n 3부터 항상 그렇고, 이전의 `OFFLOAD_MANUAL_EXECUTIONS_TO_WORKERS` 변수는 없어짐) task runner를 시작하지 않고 runner도 두지 않음 |
| Volumes | `n8n-data:/home/node/.n8n:rw`, `./custom:/home/node/.n8n/custom:ro`; worker 쪽 runner(`n8n-task-runner-worker`)는 `./n8n-task-runners.json:/etc/n8n-task-runners.json:ro`, JS runner가 `--require`로 읽는 `./n8n-runner-vm-hardening.cjs:/etc/n8n-runner-vm-hardening.cjs:ro`(Code node vm context에서 문자열 코드 생성 차단)와 `/tmp` tmpfs만 마운트함. 이전 runner 데이터 볼륨 `n8n-task-runner-data`, `n8n-task-runner-worker-data`는 2026-12-01에 은퇴함 |
| Ports | `${N8N_PORT:-5678}`, `${N8N_BROKER_PORT:-5679}`, `${N8N_TASK_RUNNER_PORT:-5680}`, `${VALKEY_PORT:-6379}`(공유 `mng-valkey`). `N8N_BROKER_PORT`는 main·worker의 `N8N_RUNNERS_BROKER_PORT`로, `N8N_TASK_RUNNER_PORT`는 `n8n-task-runner-worker`의 `N8N_RUNNERS_LAUNCHER_HEALTH_CHECK_PORT`로 전달됩니다. |
| Labels | `hy-home.tier`, `traefik.enable`, `traefik.http.routers.n8n.rule`, `traefik.http.routers.n8n.entrypoints`, `traefik.http.routers.n8n.middlewares`, `traefik.http.routers.n8n.tls`, `traefik.http.routers.n8n.service`, `traefik.http.services.n8n.loadbalancer.server.port` |
| Secret refs | main/worker는 선택된 `mng_valkey_n8n_password`(기본) 또는 rollback `mng_valkey_password` 하나와 `n8n_db_password`, `n8n_encryption_key`, `n8n_runner_auth_token`을 마운트함. main은 `n8n_sandbox_api_key`도, sandbox API·runner는 각자의 sandbox secret을 마운트함. runner는 `n8n_runner_auth_token`만 마운트함 |
| Healthcheck | `n8n`, `n8n-worker`, `n8n-task-runner-worker`, `blog-ingestion`(인증 없는 `/v1/summary`의 401), `n8n-sandbox-api`, `n8n-sandbox-runner-1`에 Compose 헬스체크가 선언되어 있음. main은 `/healthz/readiness`, worker·runner는 각 선언된 `/healthz`를 사용하며 같은 신호가 아님; probe 통과가 작업 실행 성공이나 runner 호환성을 입증하지 않음 |
| Operations | Runbook Links의 Related Documents의 Guide·Policy·Runbook 탐색점에서 `GDE-0053`·`POL-0053`·`RUN-0053`을 선택합니다. |
| Validation | [validate-docker-compose.sh](../../../scripts/validation/validate-docker-compose.sh); [run-ci-gate.py](../../../scripts/validation/run-ci-gate.py) (`python3 scripts/validation/run-ci-gate.py --profile changed`) |
| Troubleshooting | `HYHOME_COMPOSE_PROFILES='workflow-n8n' bash scripts/validation/validate-docker-compose.sh`로 시작한 뒤 서비스 로그와 연결된 런북 근거를 확인합니다. |

###### Troubleshooting
<!-- core-payload-level:4 -->

- 이 leaf는 루트 네트워크, Docker Secrets, 루트 include 컨텍스트에 의존하므로 루트 workflow 검증 명령으로 시작합니다.
- queue나 자격 증명 설정을 변경하기 전에 n8n 서비스 로그와 연결된 런북을 확인합니다.

###### Convergence contract
<!-- core-payload-level:5 -->

- n8n core/worker/task runner는 `workflow`/`workflow-n8n`에서 **HOME**입니다. 앱별 전용 Valkey는 PROD-ADR-0022 결정 10으로 제거되었습니다.
- Root preflight: `docker compose --profile workflow config --quiet`. Root start: `docker compose --profile workflow up -d n8n n8n-worker n8n-task-runner-worker`.
- Broker는 `N8N_VALKEY_HOST`와 `N8N_VALKEY_SECRET`의 지원 쌍(기본 이름 계정과 rollback 공유 default 계정)뿐입니다. 두 entrypoint는 선택된 파일의 존재를 확인하고, runner는 마운트된 `n8n_runner_auth_token`을 launcher에 전달합니다. 선언 버전은 모두 일치하지만 Code 노드와 DB upgrade의 격리 실행은 별도로 검증해야 합니다.
- 운영 문서는 Runbook Links의 탐색점의 `GDE-0053`, `POL-0053`, `RUN-0053`을 사용합니다. HOME 격리 복구는 미실행입니다.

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
