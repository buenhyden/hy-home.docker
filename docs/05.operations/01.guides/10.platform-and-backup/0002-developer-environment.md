---
title: "Developer Environment Operations"
version: "2.1.0"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "GDE-0002"
created: "2026-06-04"
next_review_at: "2027-05-13"
---

# Developer Environment Operations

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

로컬 개발 환경의 도구, 환경 파일, 인증서를 준비하는 개발자, 운영자, AI Agent.

##### Outcome

이 가이드는 로컬 개발 환경의 도구, 환경 파일, 인증서 설정과 검증 범위를 설명한다.

대상 독자는 개발자, 운영자, AI Agent다. 이 가이드는 로컬 작업 환경과 검증 범위를 구분하도록
돕는다. 저장소 checkout이 있다고 HOME 서비스 운영이나 credential 접근 권한이
생기는 것은 아니다. [bootstrap](../../../../.agents/governance/bootstrap.md), 해당
provider adapter와 현재 Task에서 승인 범위를 먼저 확인한다.

###### Boundaries
<!-- core-payload-level:4 -->

- 이 주제에는 같은 번호의 Policy/Runbook이 없다.
- [환경·승인 경계](../../../../.agents/governance/environment-constraints.md)

- [Operations index](../../README.md)
- [공개 개발환경 입력](../../../../.env.example)
- [Secret 관리](../../../../secrets/README.md)

#### Prerequisites

##### Environment

###### Local tools and configuration
<!-- core-payload-level:4 -->

저장소 스크립트는 Bash를 사용한다. Windows에서는 WSL2처럼 Bash와 저장소 도구를
지원하는 환경을 사용한다. Docker Engine과 Compose plugin은 실제 선택한 선언의
기능을 지원해야 한다. 루트 `include`만으로도 Compose 2.20.0 이상이 필요하다. <!-- runtime-version-exception: compatibility — root include requires Compose 2.20.0 or later; selected features may require a newer release. -->
설치 버전이나 Docker 접근 가능 여부는 현재 호스트에서 별도로 확인하며, 도구
설치·업데이트는 문서 검토의 부수 작업으로 실행하지 않는다.
[공식 include 설명](https://docs.docker.com/reference/compose-file/include/)과
[루트 선언](../../../../docker-compose.yml)을 함께 확인한다.

공유 permission은 [Claude 설정](../../../../.claude/settings.json)과
[Codex adapter](../../../../.codex/provider.md)가 canonical governance를 소비한다.
`Bash(docker:*)`, `Bash(python3:*)` 같은 포괄적 local 허용이나 `allow: ["*"]`를
추가하지 않는다. 공유 설정에 개인 절대 경로를 넣지 않고 Claude hook 경로는
`$CLAUDE_PROJECT_DIR`를 사용한다. 개인 설정 파일 자체는 공유하지 않는다.

###### Host와 개발 작업의 경계
<!-- core-payload-level:4 -->

Linux server 한 대가 HOME 서비스와 개발 실험을 함께 돌린다. 운영 data를 가진 현재 host와 실험용 별도
Compose project를 구분한다. Compose profile은 활성화를 고르는 선택자일 뿐 보안 격리나 sandbox가 아니며,
같은 Docker daemon·전원·저장장치 장애를 공유하고 host HA도 주지 않는다. 공유 Compose network는 기존
신뢰 경계이며 완전한 격리를 증명하지 않는다. profile 어휘는
[POL-0078](../../02.policies/01.common/0078-compose-profile-vocabulary.md)이 소유한다.

`labs/` 아래 LAB은 root project 밖의 독립 project이며 root `--profile '*'`에도 들어가지 않는다. root에
아직 include된 선택형 package(예: Neo4j, Pact Broker, WireMock)의 LAB 이동 예정은 현재 구성이 아니다.
LLM 추론은 서버 B의 native Ollama가 맡고 HOME에는 그 지표를 읽는 `ollama-exporter`만 있다.

외부 `Project-Template` 파생 저장소는 각각 독립 저장소로 남으며 이 저장소 workspace에 합치지 않는다.
업무 API·UI, migration, adapter, workflow, fixture, E2E, 실행 Compose는 그 저장소가 소유하고, root
Compose는 외부 앱 source를 include하지 않는다. 외부 프로젝트가 쓸 DEV 자원은
[등록 계약](../../../../infra/09-platform-ops/project-registration/README.md)과
[개발 DB 정책](../../02.policies/05.databases-and-storage/0100-development-database.md)으로만 받는다.
이 권한은 `mng-db` 같은 HOME 운영 state에 미치지 않으며, metadata 승인은 배포나 secret 발급이 아니다.
무인 기동에는 cluster 변형과 update/IaC job을 넣지 않는다.

##### Authority

runtime·비밀 작업은 도구 허용과 별개로 정확한 대상과 승인이
필요하다. `mkcert -install`은 호스트 trust store를 바꾸고 인증서 재발급은 기존 소비자에
영향을 주므로 owner가 별도로 승인한다.

#### Procedure

##### Steps

###### Environment and certificates
<!-- core-payload-level:4 -->

공개 [.env.example](../../../../.env.example)은 키 계약이며, `.env`는 해당
checkout 운영자의 로컬 값이다. 처음 준비할 때만 공개 예제를 바탕으로 필요한
profile 입력을 채우고 기존 파일을 덮어쓰지 않는다. 키 비교는
[0003](0003-env-key-comparison.md), secret metadata는
[0010](../04.security-and-secrets/0010-sensitive-env-vars-comparison.md), 값 보관은
[secrets 안내](../../../../secrets/README.md)를 따른다. 개인 값을 commit하거나
전체 환경·rendered Compose를 출력하지 않는다. `.env`를 shell로 source하면
내용이 실행되므로 단순 문서·키 점검에 사용하지 않는다.

로컬 TLS는 `mkcert`와 public root CA를 사용하는 현재 gateway 계약을 따른다.
`cert.pem`, `key.pem`, `rootCA.pem`의
대상 경로, 도메인과 `CERT_GROUP_GID`를 [Traefik Guide](../02.gateway-and-networking/0013-traefik.md)에서
확인한다. key는 소비자가 읽을 수 있는 승인된 certificate group 권한을 유지하며
일률적인 `0600`으로 바꾸지 않는다. public `rootCA.pem`만 필요한 소비자에게
전달하고 CA private key는 복사하거나 출력하지 않는다. 기존 인증서를 보존한
상태에서 [Traefik Runbook](../../03.runbooks/02.gateway-and-networking/0013-traefik.md)으로 교체·검증을 넘긴다.

###### Exceptions
<!-- core-payload-level:4 -->

이 가이드는 Troubleshooting 외에 별도의 예외 사례를 기록하지 않는다.

##### Expected Results

저장소 README와 대상 package README에서 필요한 도구·입력을 확인한다.
[RUN-0086의 공개 구성 검증](../../03.runbooks/10.platform-and-backup/0086-dependency-version-management.md#static-configuration-validation)은
임시 `.env`와 dummy secret 파일의 생성·정리 및 기존 입력 읽기 경계를 설명한다.
이 검사 성공은 실제 credential, host trust, 서비스 health나 복구 성공이 아니다.
도구 또는 승인된 입력이 없으면 실패 원인과 `BLOCKED`/`NOT_RUN`을 기록한다.

#### Troubleshooting

##### Symptoms

위 Expected Results가 실패하면 실패한 명령과 출력 요약을 값 없이 기록하고, 아래 Runbook Handoff가 지정한 소유 Runbook으로 넘긴다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

이 비서비스 주제에는 별도 서비스 Runbook을 만들지 않는다. 반복 검증은
[하네스 Runbook](../../03.runbooks/01.common/0004-harness-agent-first-engineering.md), 설정 반영은
[RUN-0086](../../03.runbooks/10.platform-and-backup/0086-dependency-version-management.md), 인증서와 gateway는
[RUN-0013](../../03.runbooks/02.gateway-and-networking/0013-traefik.md)이 소유한다. 알 수 없는 대상·권한·기존 값의
변경이 필요하면 중단하고 @buenhyden에게 값 없는 증거로 전달한다.

##### Next Action

증상이 계속되면 [하네스 Runbook](../../03.runbooks/01.common/0004-harness-agent-first-engineering.md), [RUN-0086](../../03.runbooks/10.platform-and-backup/0086-dependency-version-management.md), [RUN-0013](../../03.runbooks/02.gateway-and-networking/0013-traefik.md) 중 소유 Runbook으로 넘긴다. 알 수 없는 대상·권한·기존 값의 변경이 필요하면 중단하고 `@buenhyden`에게 값 없는 증거로 전달한다.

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
