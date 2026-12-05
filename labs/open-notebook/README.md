---
title: "Open Notebook"
version: "3.0.0"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-05"
created: "2026-05-09"
---

# Open Notebook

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

> 로컬 지식 노트북이자 SurrealDB 기반 laboratory 서비스입니다.

#### Service

##### Purpose

Open Notebook은 로컬 지식 워크플로우를 위한 admin/laboratory 노트북 인터페이스를 제공합니다. 이 스택은 `open_notebook` 애플리케이션과 영속화 전용 `surrealdb` 데이터베이스 백엔드를 함께 실행하며 둘은 `ai_net`으로 상호 연결됩니다.

Lifecycle: **LAB**. 2026-12-05 HOME 루트 Compose에서 빠져 독립 LAB이 되었습니다(SPEC-0276 TSK-0039). 루트는 이 정의를 include하지 않으며 `lab.py`와 `lab-open-notebook` 프로필로만 켭니다. HOME의 예전 데이터 디렉터리는 소유자가 정할 때까지 그대로 둡니다.

###### Audience
<!-- core-payload-level:4 -->

- **Operators**: 로컬 laboratory 서비스, 데이터 영속화, 자격 증명 관리.
- **Developers**: 노트북 기반 AI 또는 지식 워크플로우 테스트.

###### In Scope
<!-- core-payload-level:4 -->

- `open_notebook`과 `surrealdb`의 Docker Compose 정의.
- `${LAB_DATA_DIR}/open-notebook/` 하위의 LAB 영속 볼륨(`open-notebook-data`, `surrealdb-data`).
- gateway route 없이 `LAB_HOST_BIND_IP`에만 게시하는 UI·API와 애플리케이션 비밀번호.
- 노트북 비밀번호, 암호화 키, 데이터베이스 자격 증명용 Docker Secret 사용.
- 커스텀 SurrealDB 런타임용 다단계 빌드 컨텍스트(`surrealdb/Dockerfile`).

###### Out of Scope
<!-- core-payload-level:4 -->

- 프로덕션 노트북 승격 정책.
- 노트북 데이터 내부의 사용자 콘텐츠 거버넌스.
- 외부 모델 provider 자격 증명이나 비공개 노트북 내보내기.

###### Structure
<!-- core-payload-level:4 -->

```text
open-notebook/
├── docker-compose.yml        # Open Notebook and SurrealDB service definitions
├── surrealdb/                # SurrealDB custom build context
│   ├── Dockerfile            # Multi-stage build definition
│   ├── docker-entrypoint.sh  # Secret-aware entrypoint script
│   └── README.md             # SurrealDB package documentation
└── README.md                 # This file
```

- [docker-compose.yml](docker-compose.yml)
- [surrealdb/Dockerfile](surrealdb/Dockerfile)
- [surrealdb/docker-entrypoint.sh](surrealdb/docker-entrypoint.sh)
- [surrealdb/README.md](surrealdb/README.md)

##### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| API `${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_OPEN_NOTEBOOK_API_HOST_PORT:-18099}:5055` | `open_notebook` | 이 README는 소비자를 기록하지 않는다. | LAB bind 주소에서만 응답하는 API 게시이며 내부 listener를 변경하지 않는다. | 헬스체크가 `127.0.0.1:5055/health`의 HTTP 200을 검사한다. |
| UI `${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_OPEN_NOTEBOOK_HOST_PORT:-18098}:8502` | `open_notebook`(web `8502`) | LAB 운영자 | gateway route 없이 Open Notebook 비밀번호로 로그인한다. | 이 README는 실패 처리를 기록하지 않는다. |
| `ws://surrealdb:8000/rpc` | `surrealdb`(`lab_open_notebook_net` 내부 `expose: 8000`) | `open_notebook` | `surreal_db_password`로 데이터베이스 연결을 수립하며 승인된 호환 경계는 SurrealDB v2이다. | Open Notebook은 HTTP `is-ready` 통과까지 대기하며 시작 실패 시 SurrealDB 로그를 확인한다. |

###### Inputs and Outputs
<!-- core-payload-level:4 -->

`open_notebook`은 UI·API를 `LAB_HOST_BIND_IP`에만 게시하고 `surrealdb`는 `lab_open_notebook_net` 내부 `8000`을 `expose`만 합니다. 서비스·환경 변수·DB 호환 경계는 아래와 같습니다.

###### Services
<!-- core-payload-level:4 -->

| Service | Profiles | Networks | Host ports | Volumes | Secrets |
| --- | --- | --- | --- | --- | --- |
| `open_notebook` | `lab-open-notebook` | `lab_open_notebook_net` | `${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_OPEN_NOTEBOOK_HOST_PORT:-18098}:8502`, `${LAB_HOST_BIND_IP:-127.0.0.1}:${LAB_OPEN_NOTEBOOK_API_HOST_PORT:-18099}:5055` | `open-notebook-data:/app/data` | `surreal_db_password`, `open_notebook_password`, `open_notebook_encryption_key` (LAB 사본) |
| `surrealdb` | `lab-open-notebook` | `lab_open_notebook_net` | 없음 (`expose: 8000`) | `surrealdb-data:/mydata` | `surreal_db_password` (LAB 사본) |

###### Environment Variables
<!-- core-payload-level:4 -->

| Variable | Required | Service | Description |
| --- | :---: | --- | --- |
| `LAB_OPEN_NOTEBOOK_SURREALDB_USERNAME` | No | `open_notebook`, `surrealdb` | SurrealDB 사용자명(기본 `surrealdb_admin`) |
| `LAB_OPEN_NOTEBOOK_SURREALDB_NAMESPACE` | No | `open_notebook` | Open Notebook이 사용하는 네임스페이스(기본 `open_notebook`) |
| `LAB_OPEN_NOTEBOOK_SURREALDB_DATABASE` | No | `open_notebook` | 네임스페이스 내 데이터베이스명(기본 `open_notebook`) |
| `LAB_OPEN_NOTEBOOK_OLLAMA_BASE_URL` | Yes | `open_notebook` | 승인된 Ollama endpoint |
| `LAB_DATA_DIR` | Yes | Global | LAB 영속 바인드 마운트 루트 |
| `LAB_OPEN_NOTEBOOK_HOST_PORT`, `LAB_OPEN_NOTEBOOK_API_HOST_PORT` | No | `open_notebook` | UI·API의 LAB 게시 포트(기본 18098, 18099); 내부 listener를 변경하지 않음 |
| `LAB_HOST_BIND_IP` | No | Global | LAB 게시 주소(기본 `127.0.0.1`) |

###### Database Compatibility
<!-- core-payload-level:4 -->

이 저장소의 승인된 호환성 경계는 SurrealDB v2입니다. [Dockerfile](surrealdb/Dockerfile)은
정확한 v2 patch 태그와 digest로 고정한 artifact에서 바이너리를 복사합니다. 선택된 Open Notebook 이미지와의 호환성·데이터 이전을 검증하고
별도 변경 승인을 받기 전에는 v3 이상으로 업그레이드하지 않습니다.

###### Security Boundary
<!-- core-payload-level:4 -->

UI·API는 LAB bind 주소에만 게시되고 비밀은 `secrets/labs/open-notebook/`의 LAB 사본(`surreal_db_password`·`open_notebook_password`·`open_notebook_encryption_key`, LAB-042~044)으로 주입합니다. 세부는 아래와 같습니다.

###### LAB 게시
<!-- core-payload-level:4 -->

Open Notebook LAB은 gateway route가 없습니다(`traefik.enable: 'false'`). 공유 SSO도 없으며 접근은 LAB bind 주소와 Open Notebook 비밀번호로 제어합니다.
내부 API `5055`와 web `8502`는 Open Notebook v1.15.0의 제품 계약이라 override하지 않습니다. Ollama endpoint 정합성은 저장된 모델 등록 완료로 집계하지 않습니다.

###### Secret Management
<!-- core-payload-level:4 -->

- `surreal_db_password`: SurrealDB의 root 인증과 Open Notebook의 데이터베이스 연결 수립에 사용됩니다.
- `open_notebook_password`: 애플리케이션 수준 접근 제어에 사용되는 비밀번호입니다.
- `open_notebook_encryption_key`: Open Notebook이 모델 API 키를 암호화·복호화하는 데 사용합니다. 이 키를 잃으면 저장된 자격 증명을 복구할 수 없습니다.

#### Usage

##### Prerequisites

런타임 이미지 고정 값은 [Compose](docker-compose.yml)와 참조된 Dockerfile에 선언되어 있습니다. [버전 레지스트리](../../infra/tech-stack.versions.json)는 파생된 Compose 이미지 프로젝션입니다.

| Component | Image / Source | Purpose |
| --- | --- | --- |
| `open_notebook` | [declared runtime image](../../infra/tech-stack.versions.json) | 노트북 UI 및 API 런타임 |
| `surrealdb` | [Dockerfile](surrealdb/Dockerfile) | 로컬 메타데이터 및 노트북 영속화(Open Notebook 호환을 위해 SurrealDB v2에 고정) |

###### Image Tag Review
<!-- core-payload-level:4 -->

- `labs/open-notebook/docker-compose.yml`은 현재 [declared runtime image](../../infra/tech-stack.versions.json)를 사용합니다. latest에 가까운 태그입니다.
- 이 태그는 `infra/image-tag-policy.exceptions.json`에 등록되어 매월 Laboratory Operator가 검토합니다. 이후 승인된 작업이 안정 태그를 고정하거나 예외를 제거하지 않는 한 그대로 유지합니다.

##### Selected Start

1. `python3 scripts/operations/lab.py check open-notebook`으로 LAB 구성과 격리를 검증합니다.
2. `lab.py`로 `lab-open-notebook` 프로필을 의도적으로 켤 때만 시작합니다. HOME 프로필(`admin` 등)로는 켜지지 않습니다.
3. 허용된 CIDR 범위에서 `https://open-notebook.${DEFAULT_URL}`로 Open Notebook UI에 접속해 Open Notebook 비밀번호로 로그인합니다. 이 라우트는 의도적으로 공유 SSO 미들웨어를 사용하지 않습니다. API 호스트 포트는 loopback에서만 응답합니다.
4. floating 이미지 사용은 `infra/image-tag-policy.exceptions.json`을 통해 계속 검토합니다.
5. 자격 증명의 원본은 Docker Secret으로 관리하며 평문 값을 커밋하지 않습니다. 현재 시작 스크립트는 일부 값을 런타임 프로세스 환경으로 내보내므로 환경 덤프를 증거로 수집하지 않습니다.

#### Checks

##### Readiness

- Compose 또는 설정 참조를 변경한 후에는 `bash scripts/hardening/check-all-hardening.sh 08-ai`를 실행합니다.
- LAB 구성과 격리를 검증하려면 `python3 scripts/operations/lab.py check open-notebook`을 실행합니다.
- 서비스 문서와 운영 링크를 동기화하려면 `python3 scripts/validation/run-ci-gate.py --profile changed`를 실행합니다.
- 승인된 실행 환경에서 `docker compose -f labs/open-notebook/docker-compose.yml --env-file labs/.env --profile lab-open-notebook logs --tail=200 open_notebook`으로 상태를 점검합니다. 로그나 `/app/data` 디렉터리 존재만으로 영속화·복구 성공을 입증하지는 못합니다.
- `http://127.0.0.1:8000`은 SurrealDB 컨테이너 내부 헬스체크 대상입니다. 호스트 포트는 게시하지 않으며 이 응답이 애플리케이션 인증·쿼리 성공을 대신하지 않습니다.

##### Failure Handling

###### Runbook Links
<!-- core-payload-level:4 -->

- **Guide**: Open Notebook usage guide (`docs/05.operations/01.guides/15.labs/0073-open-notebook.md`)
- **Policy**: Open Notebook operations policy (`docs/05.operations/02.policies/15.labs/0073-open-notebook.md`)
- **Runbook**: Open Notebook recovery runbook (`docs/05.operations/03.runbooks/15.labs/0073-open-notebook.md`)
- **SurrealDB Guide**: SurrealDB usage guide (`docs/05.operations/01.guides/15.labs/0080-surrealdb.md`)
- **SurrealDB Policy**: SurrealDB operations policy (`docs/05.operations/02.policies/15.labs/0080-surrealdb.md`)
- **SurrealDB Runbook**: SurrealDB recovery runbook (`docs/05.operations/03.runbooks/15.labs/0080-surrealdb.md`)
- [Image tag exceptions](../../infra/image-tag-policy.exceptions.json)
- [Documentation index](../../docs/README.md)
- [Infrastructure index](../../infra/README.md)

런타임 고정 값은 Compose/Dockerfile 선언이 소유하고 [파생된 Compose 이미지 프로젝션](../../infra/tech-stack.versions.json)으로 드리프트를 검증합니다.

###### Observability and Recovery
<!-- core-payload-level:4 -->

- Open Notebook, SurrealDB, 네트워크, 시크릿 참조를 확인하려면 하드닝 점검부터 시작합니다.
- API URL, 암호화, 데이터베이스 설정을 변경하기 전에 Open Notebook과 SurrealDB 로그를 확인합니다.
- **SurrealDB Version Compatibility**: 현재 승인된 경계는 v2이며, 선택된 이미지의 v3 호환성과 데이터 이전은 검증되지 않았습니다. 별도 검증과 승인 전에는 업그레이드하지 않습니다.
- **Encryption Key Loss**: `OPEN_NOTEBOOK_ENCRYPTION_KEY`를 변경하거나 잃으면 기존에 암호화된 provider API 키를 읽을 수 없게 됩니다. 키는 데이터베이스 백업과 별도로 보관합니다.
- **Database Dependency**: Open Notebook은 SurrealDB의 HTTP `is-ready` 헬스체크가 통과할 때까지 대기합니다. 애플리케이션 연결 주소는 별도의 `ws://surrealdb:8000/rpc`입니다. Open Notebook이 시작에 실패하면 SurrealDB 컨테이너 로그를 확인합니다.

###### Service Readiness
<!-- core-payload-level:4 -->

| Field | Evidence |
| --- | --- |
| Purpose | 독립 LAB Open Notebook; 서비스: `open_notebook`, `surrealdb`; 루트가 include하지 않음 |
| Config files | `docker-compose.yml`, `surrealdb/Dockerfile`, `surrealdb/docker-entrypoint.sh` |
| Config values | 환경 변수 키: `LAB_OPEN_NOTEBOOK_SURREALDB_USERNAME`, `LAB_OPEN_NOTEBOOK_SURREALDB_NAMESPACE`, `LAB_OPEN_NOTEBOOK_SURREALDB_DATABASE`, `OPEN_NOTEBOOK_PASSWORD_FILE`, `OPEN_NOTEBOOK_ENCRYPTION_KEY_FILE`, `API_URL`, `SURREAL_URL`, `SURREAL_USER`, `OLLAMA_API_BASE`; 프로필: `lab-open-notebook` |
| Compose linkage | Compose project `hy-home-lab-open-notebook`; `lab.py`가 `labs/open-notebook/docker-compose.yml`을 단독으로 렌더링함 |
| Networks | `lab_open_notebook_net` |
| Volumes | `open-notebook-data:/app/data`, `surrealdb-data:/mydata` |
| Ports | UI `8502`와 API `5055`는 `LAB_HOST_BIND_IP`의 `LAB_OPEN_NOTEBOOK_HOST_PORT`·`LAB_OPEN_NOTEBOOK_API_HOST_PORT`에만 게시; SurrealDB 내부 포트 `8000`은 `expose`로 노출 |
| Labels | `hy-home.tier: lab`, `traefik.enable: 'false'` |
| Secret refs | 이름: `surreal_db_password`, `open_notebook_password`, `open_notebook_encryption_key`; 마운트: `/run/secrets/surreal_db_password`, `/run/secrets/open_notebook_password`, `/run/secrets/open_notebook_encryption_key` |
| Healthcheck | `open_notebook`은 제한된 Python 요청으로 `127.0.0.1:5055/health`의 HTTP 200을 검사함. 이는 API/startup readiness이며 DB·모델 등록·사용자 기능 완료 증거가 아님 |
| Operations | Guide (`docs/05.operations/01.guides/15.labs/0073-open-notebook.md`), Policy (`docs/05.operations/02.policies/15.labs/0073-open-notebook.md`), Runbook (`docs/05.operations/03.runbooks/15.labs/0073-open-notebook.md`) |
| Validation | [check-all-hardening.sh](../../scripts/hardening/check-all-hardening.sh) `08-ai` tier의 LAB 검사; `python3 scripts/operations/lab.py check open-notebook`; [run-ci-gate.py](../../scripts/validation/run-ci-gate.py) (`python3 scripts/validation/run-ci-gate.py --profile changed`) |
| Troubleshooting | 하드닝 점검부터 시작한 뒤 서비스 로그와 연결된 운영/런북 근거를 확인합니다. |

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
