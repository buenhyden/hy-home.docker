---
title: "Storybook LAB Runbook"
version: "3.0.0"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-10"
layer: "operations"
artifact_id: "RUN-0101"
parent_ids:
- "GDE-0101"
created: "2026-10-03"
next_review_at: "2027-05-13"
---

# Storybook LAB Runbook

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the runbook payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Trigger and Scope

##### Trigger

공유 Storybook 정적 origin과 문서 MCP의 빌드, 기동, 검증, 복구를 다루는 런북이다.

`storybook` 정적 origin의 소스, route 또는 image 변경을 검토할 때 사용한다.

##### Targets

- Artifact: `RUN-0101`; parent guide: `GDE-0101`.
- 역사적 source/static 완료 근거: `SPEC-0206`. 런타임 선언:
  [Storybook Compose](../../../../labs/storybook/docker-compose.yml).
- [Shared Storybook guide](../../01.guides/15.labs/0101-storybook.md)
- [Shared Storybook policy](../../02.policies/15.labs/0101-storybook.md)
- [Traefik runbook](../02.gateway-and-networking/0013-traefik.md)

#### Preflight

##### Authority

LAB 기동·정지, HOME 승격, DNS/TLS 수정, 검토자 권한 변경과 원격 MCP 공개는 별도
구체적 승인이 필요하다. SPEC-0206은 source/static completion의 역사적 근거이며,
이 runbook은 이후 운영 trigger와 evidence handoff를 소유한다.

##### Environment

정적 origin은 업무 데이터를 소유하지 않으므로 backup은 요구하지 않고, 읽기 전용 사전 점검은 Steps의 1~2단계(작업 revision 일치 확인과 정적 Compose 검증)에서 수행한다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 현재 Git SHA와 승인된 Storybook package/lock, Dockerfile, Compose, profile, 운영 문서가 같은 작업 revision에 속하는지 확인한다 (실제 `.env`/secret 값은 출력하지 않음) | 문서에 기록 없음 | 배포를 중단하고 @buenhyden에게 SHA와 대상/증거/복구 경계를 전달 |
| 2 | LAB 선언과 HOME 제외를 `test_lab_layout`, `test_lab_isolation`, `check-all-hardening.sh 13-experience`, `check-operations-catalog.py`로 검증한다 | 네 검사가 성공한다 | 기동을 중단하고 @buenhyden에게 SHA와 대상/증거/복구 경계를 전달 |
| 3 | LAB render에서 두 서비스가 `lab_storybook_net`에만 연결되고 `traefik.enable: 'false'`, gateway router 없음, port가 `LAB_HOST_BIND_IP`에만 게시됨을 확인한다 | render 결과가 기술된 구성과 일치한다(정적 검사만으로 MCP 인증을 주장하지 않음) | 기동을 중단하고 @buenhyden에게 SHA와 대상/증거/복구 경계를 전달 |
| 4 | `storybook_image.py build`(필요 시 `--push`)로 Storybook 소스를 마지막으로 바꾼 커밋의 image를 만들고 `verify --registry`로 검증한다 | `storybook_image.py verify`가 통과한다 | Dockerfile은 40자리 커밋 SHA가 없으면 빌드를 거부하고 image가 없으면 기동이 실패하며 secret은 build argument로 전달하지 않음 |
| 5 | LAB 입력(`LAB_STORYBOOK_MCP_HOST`, `LAB_STORYBOOK_MCP_ISSUER`, `LAB_STORYBOOK_CA_FILE`)을 채우고 `lab.py`로 `labs/storybook/docker-compose.yml`을 기동해 정적 origin과 MCP metadata health를 확인한 뒤 정지한다 | 두 health가 통과하고 검토 뒤 LAB이 정지 상태로 돌아간다 | 승인 범위 밖에서는 기동하지 않으며 `down -v`나 volume prune은 쓰지 않음 |
| 6 | HOME 승격 승인이 별도로 주어지면 POL-0107 절차와 `promotion.yaml`로 `13-experience` 경로를 되살리고 POL-0101 R7~R12의 브라우저 경로 계약을 승격 Task에서 다시 검사한다 | 문서에 기록 없음 | 승인 범위 밖에서는 수행하지 않음 |
| 7 | 검토/병합된 커밋에서 `storybook_design_export.py <빈 디렉터리>`로 bundle을 만들고 그 안에서만 `/design-sync`를 실행한다 | bundle은 allowlist 파일과 `export-manifest.json`만 담는다 | 문서에 기록 없음 |

1. 현재 Git SHA와 승인된 Storybook package/lock, Dockerfile, Compose, profile,
   운영 문서가 같은 작업 revision에 속하는지 확인한다. 실제 `.env`나 secret의 값을
   출력하지 않는다.
2. 저장소 root에서 LAB 선언과 HOME 제외를 정적으로 검증한다.

   ```bash
   python3 -m unittest tests.validation.test_lab_layout tests.validation.test_lab_isolation
   bash scripts/hardening/check-all-hardening.sh 13-experience
   python3 scripts/validation/check-operations-catalog.py
   ```

3. LAB render에서 두 서비스가 자체 `lab_storybook_net`에만 연결되고
   `traefik.enable: 'false'`이며 gateway router label이 없고 host port가
   `LAB_HOST_BIND_IP`에만 게시되는지 확인한다. HOME render에는 Storybook 서비스,
   route, `experience_ingress_net`이 없다(`test_storybook_is_not_in_home`). 정적 검사
   성공만으로 MCP 인증을 주장하지 않는다.
4. image는 Storybook 소스를 마지막으로 바꾼 커밋으로만 빌드한다. 무관한 문서
   커밋에 맞춰 재태깅하지 않는다.

   ```bash
   python3 scripts/operations/storybook_image.py build          # 로컬 preload
   python3 scripts/operations/storybook_image.py build --push   # 로컬 registry 배포
   python3 scripts/operations/storybook_image.py verify --registry
   ```

   `build`는 `git archive`로 커밋된 `labs/storybook/nextjs`만 context로
   내보내고, lockfile 기준 `npm ci`로 `hy-home/storybook:<commit>`을 SBOM·max
   provenance attestation과 함께 만든다. `--push`는 같은 image를
   `127.0.0.1:${REGISTRY_PORT}/hy-home/storybook:<commit>`에도 올린다.
   `verify`는 OCI revision label, 정적 `revision.json`의 `sourceRevision`,
   lockfile SHA-256, UI 패키지 이름·버전, 두 manifest SHA-256이 그 커밋과
   같은지, 정적 출력에 `.env`·key·source map·`node_modules`가 없는지 확인한다.
   `--registry`는 registry index digest가 로컬 image와 같고 SBOM과 소스
   revision을 기록한 provenance가 있는지도 확인한다. Dockerfile은 40자리
   커밋 SHA가 없으면 빌드를 거부한다. Compose는 `hy-home/storybook:<commit>`을
   `pull_policy: never`로 고정하므로 image가 없으면 기동이 실패한다.
   provenance `mode=max`는 build argument를 기록하므로 secret은 build
   argument로 전달하지 않는다. 이 빌드에는 secret 입력이 없다.
5. LAB 입력 `LAB_STORYBOOK_MCP_HOST`(MCP https resource host),
   `LAB_STORYBOOK_MCP_ISSUER`(Keycloak realm issuer), `LAB_STORYBOOK_CA_FILE`을 채운 뒤
   `scripts/operations/lab.py`로 `labs/storybook/docker-compose.yml`을 기동하고 두
   서비스의 health를 확인한다. 검토가 끝나면 LAB을 정지한다. 원격 MCP 클라이언트는
   운영자가 그 host에 둔 HTTPS 앞단을 통해서만 연결하며 이 LAB은 앞단을 만들지
   않는다. HOME 경로의 격리 rehearsal(`StorybookIngressRehearsalTests`)은
   2026-12-10 HOME route와 함께 퇴역했다.
6. HOME 승격 승인이 별도로 주어지면 [POL-0107](../../02.policies/15.labs/0107-lab-promotion.md)
   절차와 [promotion manifest](../../../../labs/storybook/promotion.yaml)로
   `13-experience` 경로를 되살리고, GDE-0101의 Keycloak client·scope와 POL-0101
   R7~R12의 브라우저 경로 계약을 승격 Task에서 다시 검사한다.
7. Claude Design 전달은 검토·병합된 커밋에서 bundle을 만든 뒤 그 안에서만
   `/design-sync`를 실행한다.

   ```bash
   python3 scripts/operations/storybook_design_export.py <빈 디렉터리>
   ```

   bundle은 `labs/storybook/nextjs/design-export.allowlist.json`의 파일과
   `export-manifest.json`만 담는다. 계정 로그인과 업로드는 담당자가 수행한다.

##### Stop Conditions

다음이 확인되면 배포를 중단한다: 잘못된 관리자 허용 범위, 비인증 asset 노출, 로그인 HTML의 asset/MCP 응답 혼입, image/context에 비밀값 유입, port 충돌, read-only runtime 실패, manifest revision 불일치.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

정적 구성 검증 명령 세 개가 성공하고 `storybook_image.py verify`가 통과해야 하며, 격리 rehearsal에서 비인증 요청이 200을 받지 않고 관리자만 각 경로를 받아야 한다.

###### Evidence
<!-- core-payload-level:4 -->

운영 Task에 기준/작업 SHA, 변경 파일, 명령·exit code, 정적·LAB·승격 결과를 구분해
기록한다. Trigger는 LAB 기동, HOME 승격, `/admins` 이외 reviewer 승인, remote MCP
issuer/audience/client 승인, DNS/TLS 관찰 요청 또는 external design account 승인이다. host secret, 세션 cookie, 인증 HTML 원문, private Compose 전체 출력,
실사용자 데이터와 원시 로그는 기록하지 않는다.

##### Unverified Conditions

이 runbook이 아직 관찰된 적 없는 항목은 다음과 같다.

- LAB 기동과 MCP 클라이언트 연결: 별도 승인이 필요하며 이 문서에는 실행 결과가 기록되어 있지 않다. HOME `experience` 인스턴스는 2026-12-10 15:25 KST에 정지했다(SPEC-0276 TSK-0054).
- 실제 MCP 인증/TLS 동작: 정적 검사 성공만으로 주장하지 않는다. LAB 기동 관찰이 검증 근거가 된다.
- image `verify`: 이 문서에는 실행 결과가 기록되어 있지 않다. 명령 종료 코드가 검증 근거가 된다.
- Claude Design 전달: 계정 로그인과 업로드는 담당자가 수행하며 이 문서에는 기록이 없다. bundle과 `export-manifest.json` 확인이 검증 근거가 된다.

#### Escalation

##### Next Owner

잘못된 관리자 허용 범위, 비인증 asset 노출, 로그인 HTML의 asset/MCP 응답 혼입,
image/context에 비밀값 유입, port 충돌, read-only runtime 실패 또는 manifest
revision 불일치가 확인되면 배포를 중단하고 @buenhyden에게 SHA와 대상·증거·복구
경계를 전달한다.

##### Recovery or Forward Repair

정적 구성 오류는 LAB Compose와 관련 문서 변경만 되돌린 뒤 같은 검사를 재실행한다.
LAB 실행 문제는 LAB을 정지하고 이전 image tag로 되돌린다. HOME 복원은 승격 절차로만 한다. 정적 origin은 업무 데이터를
소유하지 않으므로 DB·volume 삭제나 migration은 복구 절차가 아니다.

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
