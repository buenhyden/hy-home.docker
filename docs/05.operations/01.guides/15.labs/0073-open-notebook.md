---
title: "Open Notebook LAB Usage Guide"
version: "3.0.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-05"
layer: "operations"
artifact_id: "GDE-0073"
parent_ids:
- "POL-0073"
implementation_services:
  labs/open-notebook/docker-compose.yml:
  - open_notebook
created: "2026-05-10"
next_review_at: "2027-05-13"
---

# Open Notebook LAB Usage Guide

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

독립 LAB `labs/open-notebook`을 `lab.py`로 켜고 쓰는 Laboratory Operator와 `@buenhyden`.

##### Outcome

Open Notebook은 노트북 지식 워크스페이스이다. 2026-12-05 소유자 결정(SPEC-0276 TSK-0039)으로
HOME 루트 Compose에서 빠져 독립 LAB이 되었다. Compose project는 `hy-home-lab-open-notebook`이고
`lab-open-notebook` profile에만 속하며, 전용 `surrealdb`가 같은
[Open Notebook LAB Compose](../../../../labs/open-notebook/docker-compose.yml)에
함께 들어 영속 데이터베이스를 제공한다. HOME에 남은 예전 데이터 디렉터리는 소유자가 정할 때까지
그대로 둔다.

Laboratory Operator와 `@buenhyden`이 Open Notebook LAB을 켜고 쓰는 경우를 다룬다. 목표는 승인된 비밀번호와 허용된 모델/provider만으로 노트북을 사용하고, 데이터·키·이미지 한계를 알고 운영하는 것이다.

###### Boundaries
<!-- core-payload-level:4 -->

- [Policy](../../02.policies/15.labs/0073-open-notebook.md) (`POL-0073`)
- [Runbook](../../03.runbooks/15.labs/0073-open-notebook.md) (`RUN-0073`)
- [Open Notebook LAB Operations Policy](../../02.policies/15.labs/0073-open-notebook.md)

- [Open Notebook security and encryption-key custody](https://github.com/lfnovo/open-notebook/blob/main/docs/5-CONFIGURATION/security.md)
- [Open Notebook deployment](https://github.com/lfnovo/open-notebook/blob/main/README.md)
- [SurrealDB backups and recovery](https://surrealdb.com/docs/manage/self-hosted/backups-and-recovery)

#### Prerequisites

##### Environment

###### 현재 구현과 데이터
<!-- core-payload-level:4 -->

- [Open Notebook Compose](../../../../labs/open-notebook/docker-compose.yml)가
  app 서비스, 라우트, app-data 볼륨, secret, healthcheck를 정의한다.
- `/app/data`는 애플리케이션 파일을 저장한다. SurrealDB `/mydata`는 노트북, 소스,
  모델/provider 설정, 암호화된 provider credential을 저장한다.
- 현재 운영 계약은 SurrealDB v2로 제한한다. 선택한 Open Notebook 이미지와의
  v3 호환성은 검증되지 않았으므로 v3 전환을 지원한다고 추정하지 않는다.
- `open_notebook_password`, `open_notebook_encryption_key`, `surreal_db_password`는
  Docker secret이다. 업스트림은 암호화 키를 잃어버리거나 변경하면 이전에 암호화된
  API 키를 읽을 수 없게 된다고 명시한다. 키는 데이터베이스 백업과 분리해서
  보관한다.
- gateway route가 없다. UI(8502)와 API(5055)는 `LAB_HOST_BIND_IP`(기본 `127.0.0.1`)의
  `LAB_OPEN_NOTEBOOK_HOST_PORT`(기본 18098)와 `LAB_OPEN_NOTEBOOK_API_HOST_PORT`(기본 18099)에만
  게시되고 Open Notebook 비밀번호로 보호된다. 게이트웨이 identity나 그룹 검사는 없다.
- API `5055`의 `/health`는 제한된 앱 API 생존·기동 상태만 확인한다. DB 마이그레이션,
  provider·모델 준비, 저장된 모델 등록과 노트북 기능은 별도 증거가 필요하다. 디렉터리
  health 역시 마운트 가용성만 증명한다.

##### Authority

필요한 Docker secret은 `open_notebook_password`, `open_notebook_encryption_key`, `surreal_db_password`이며 값은 기록하지 않는다. LAB에는 gateway route가 없고 UI는 Open Notebook 앱 비밀번호를 사용한다. LAB secret 사본은 `secrets/labs/open-notebook/` 아래에 있다(LAB-042~044). 자세한 내용은 Environment의 현재 구현과 데이터에 있다.

#### Procedure

##### Steps

###### 일반적인 사용, 백업, 업그레이드
<!-- core-payload-level:4 -->

실행 순서와 실패·복구 판단은 [런북](../../03.runbooks/15.labs/0073-open-notebook.md)의 `승인된 사용과 일관된 복구 세트` 절차를 따른다. 데이터와 권한 경계는 해당 정책을 유지한다.

###### 정상 사용과 이미지 한계
<!-- core-payload-level:4 -->

승인된 비밀번호로 노트북·소스를 선택하고 허용된 모델/provider만 사용한다.
`open_notebook`은 SurrealDB health를 기다리지만 선택적 Ollama URL에 readiness
의존성은 없다. 앱과 DB는 LAB 전용 `lab_open_notebook_net`에만 연결된다. source의
secret 파일 선언과 shell의 환경변수 전달은 실제 이미지의 모든 FILE 옵션 지원·암호화
동작을 증명하지 않는다. 앱 이미지는 Compose에서 tag와 digest로 고정하지만 `pull_policy: always`를 쓴다. DB는 고정된
SurrealDB v2 binary를 [로컬 Dockerfile](../../../../labs/open-notebook/surrealdb/Dockerfile)이 digest 없는 `debian:bookworm-slim` 위에 복사해 빌드한다.
선택한 이미지 식별자·호환성·자격 증명 복호화 결과를 별도 승인된 검증으로 확인한다.
자원·마운트 설정은 Compose가 소유하며 프로필 분리가 물리적 격리를 뜻하지 않는다.

###### P03 모델 등록 경계
<!-- core-payload-level:4 -->

P03의 현재 로컬 source 계약은 `gemma4:e2b` chat과
`embeddinggemma-2:740m-q8_0` 768차원 embedding 후보를 지정하며, 둘 다 서버 B의 Ollama(`http://192.168.0.22:11434`, ADR-0064)에서 제공한다. 이는 모델 다운로드,
Ollama 추론, provider credential, Notebook 저장 등록 또는 사용자 기능 수용 결과가
아니다. `OLLAMA_API_BASE` 같은 환경 fallback은 저장된 Provider/Credential/Model
등록 증거로 쓰지 않는다.

지원되는 UI/API로 등록할 때에는 기존 provider, credential과 동일한 모델 연결만
반복 실행할 수 있다. 다른 credential에 연결된 동명 모델, 중복 레코드 또는 변경된
사전 상태는 거부하고 전체 provider 동기화나 기존 등록 삭제 후 재생성을 하지 않는다.
embedding 작업은 terminal job 상태와 저장된 model association을 별도로 확인해야 하며,
취소 응답·`/health`·SurrealDB health는 그 증거가 아니다.

##### Expected Results

- `python3 scripts/operations/lab.py check open-notebook`
- `docker compose -f labs/open-notebook/docker-compose.yml --env-file labs/.env --profile lab-open-notebook config --services`
- `bash scripts/hardening/check-all-hardening.sh 08-ai`

#### Troubleshooting

##### Symptoms

- `open_notebook`이 기동하지 않으면 `surrealdb` health를 먼저 확인한다. 앱은 DB가 healthy가 된 뒤에만 시작한다.
- 저장된 provider key를 읽을 수 없으면 쓰기를 멈추고 [runbook](../../03.runbooks/15.labs/0073-open-notebook.md)의 진단 절차를 따른다. 암호화 키를 새 값으로 덮어쓰지 않는다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

데이터베이스/키/provider 복구와 업그레이드에는
[runbook](../../03.runbooks/15.labs/0073-open-notebook.md)을 사용한다.

복구 수용에는 동일한 SurrealDB 데이터, 앱 SQLite 상태와 대응하는
`open_notebook_encryption_key`가 함께 필요하다. API가 null 기본값 복원을 지원한다고
가정하지 않으며, 실제 복구는 별도 승인된 격리 절차의 증거가 있을 때만 기록한다.

##### Next Action

데이터베이스/키/provider 복구와 업그레이드는 [runbook](../../03.runbooks/15.labs/0073-open-notebook.md)의 진단 절차를 따른다. 복구 수용은 별도 승인된 격리 절차의 증거가 있을 때만 기록한다.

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
