---
title: "Superset Runbook"
version: "2.0.0"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-11-20"
layer: "operations"
artifact_id: "RUN-0097"
parent_ids:
- "GDE-0097"
created: "2026-09-23"
next_review_at: "2027-05-13"
---

# Superset Runbook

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

Superset의 최초 설정, 로그인 실패, 웹 서버 비정상, 업그레이드를 다루는 런북이다.

최초 설정, 로그인 실패, 웹 서버가 healthy 상태가 되지 않을 때, 또는 업그레이드할 때 사용한다.

##### Targets

- [Guide](../../01.guides/15.labs/0097-superset.md) (`GDE-0097`)
- [Policy](../../02.policies/15.labs/0097-superset.md) (`POL-0097`)
- [Keycloak runbook](../03.identity-and-access/0014-keycloak.md)
- Analytics labs migration (a Spec retired before the P17 cutover; this document holds its outcome)

- [Superset package README](../../../../labs/superset/README.md)
- [Superset Compose source](../../../../labs/superset/docker-compose.yml) and [derived version projection](../../../../infra/tech-stack.versions.json)
- [Backup and restore runbook](../10.platform-and-backup/0021-backup-and-restore.md)

#### Preflight

##### Authority

기동/정지는 [GDE-0099](../../01.guides/01.common/0099-system-operations.md#selection-and-readiness)와 [POL-0006](../../02.policies/01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary)의 consumer 영향·graceful shutdown 계약을 적용한다. 아래 재기동 예시는 정확한 daemon과 의존성 정상 상태를 owner가 승인했을 때만 사용한다. init/key-generator/provisioning job은 DDL·cluster identity·bucket policy를 변경하므로 routine restart 대상에서 제외한다. `--no-deps`는 이미 준비된 dependency를 유지할 때만 쓰며 최초 provisioning을 대신하지 않는다.

Upgrade/config 변경은 declared image/build/entrypoint와 mount를 비교하고 release 호환성·보존된 recovery point를 승인받은 뒤 대상만 적용한다. Git/image rollback은 schema/data/credential rollback이 아니다. 예상 health와 실제 사용자 기능이 다르거나 data/backup/ownership/credential이 불명확하면 중단하고 @buenhyden에게 scope·실패 신호·다음 검토를 전달한다. 실패한 복원 target과 증거는 보존하며 cleanup은 원래 기록한 identity를 확인한 소유 artifact만 별도 승인한다. 새로운 restore executor·client·network를 즉석에서 만들지 않는다.

##### Environment

대상: `superset-db-provision`, `superset-init`, `superset`. 운영 checkout의 repository root와 승인된 Docker context를 확인한다. static source 점검만 승인된 경우 모든 runtime command는 NOT_RUN이다. raw log, rendered Compose, SQL/문서/벡터 payload, credential URI는 evidence에 붙이지 않고 결과·시간·target·source revision·종료 코드만 요약한다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 최초 설정(각 단계 승인): Keycloak client `home-superset` 생성, client secret과 LAB secret 사본 준비, `gen-secrets.sh --sync-metadata`, `LAB build superset`/`LAB up -d superset`, 최초 Admin 생성 | 문서에 기록 없음 | 승인된 `LAB_SUPERSET_DB_HOST`가 없으면 렌더링까지만 하며 폼 로그인 활성화/Admin 자동 부여/credential 환경 변수 요청이면 중단 |
| 2 | `superset-db-provision`, `superset-init`, `superset` 로그 점검 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 전달 |
| 3 | `superset: secret ... must be one non-empty line` 오류 시 secret 파일이 비어 있거나 여러 줄인지 확인 | 문서에 기록 없음 | 문서에 기록 없음 |
| 4 | 로그인 오류 시 Keycloak redirect URI, client secret, `keycloak.${LAB_SUPERSET_DEFAULT_URL}` 도달성, `LAB_SUPERSET_CA_FILE` 마운트 확인 | Keycloak 로그인이 오류 없이 성공 | 문서에 기록 없음 |
| 5 | 로그인 사용자에게 데이터가 보이지 않으면 Admin이 `Gamma` 외 역할을 부여 | 로그인한 사용자에게 데이터가 보임 | 등록 시 `Admin` 자동 부여 요청이면 중단 |
| 6 | 업그레이드: metadata backup, signing key custody, image/schema 호환성과 rollback 승인 후 재빌드, `LAB run --rm superset-init`, `superset` 재생성 | `superset` 웹 서버가 healthy | data/backup/ownership/credential이 불명확하면 중단하고 @buenhyden에게 전달 |

1. 최초 설정(각 단계는 승인을 받으며, 값은 로그나 문서에 절대 남기지 않는다). Superset은
   독립 LAB `labs/superset/docker-compose.yml`이며 아래 `LAB`은
   `docker compose --env-file labs/.env -f labs/superset/docker-compose.yml --profile lab-superset`다. `LAB config` 외 명령은
   `python3 scripts/operations/lab.py up superset`의 활성 lease 안에서만 쓰고, 승인된
   `LAB_SUPERSET_DB_HOST` endpoint가 없으면 렌더링까지만 한다(미결정 항목):
   1. Keycloak realm `hy-home.realm`: standard flow만 사용하고 PKCE `S256`으로 confidential
      client `home-superset`를 생성한다. 현재 등록 redirect URI
      `https://superset.${DEFAULT_URL}/oauth-authorized/keycloak`은 이전 gateway host이므로 LAB
      loopback origin(`LAB_SUPERSET_HOST_PORT`)의 redirect는 소유자가 승인한 client 변경으로만
      추가한다(미결정 항목).
   2. 해당 client secret을 HOME `secrets/auth/superset/superset_oidc_client_secret.txt`로
      저장한다(IAM-013, 한 줄, 모드 `0640`). LAB은 LAB 전용 secret만 읽으므로 이 값과 mng-pg
      관리자·Superset DB 비밀번호, signing key의 LAB 사본을 `${LAB_SECRET_DIR:-../../secrets/labs}/superset/`
      아래(정확한 파일명은 `labs/superset/docker-compose.yml`의 `secrets:`가 소유) 별도 승인으로 준비한다(미결정 항목).
   3. LAB 사본은 LAB-030(mng-pg 관리자), LAB-031(Superset DB), LAB-032(signing key),
      LAB-033(OIDC client secret) 행이 소유한다. PG-028과 AUTO-020은 LAB-031과 LAB-032의
      퇴역 alias다. `gen-secrets.sh`는 LAB 값을 생성하지 않으므로 소유자가 사본을 준비하고,
      `bash scripts/operations/gen-secrets.sh --sync-metadata`로 공개 메타데이터만 맞춘다.
   4. `LAB build superset`를 실행한 다음 `LAB up -d superset`를 실행한다.
   5. 최초 Admin은 named OIDC identity와 FAB username mapping을 먼저 확인한다. 비공개 TTY에서 `LAB exec superset superset fab create-admin`의 interactive identity/password/confirmation prompt를 사용한다. 승인된 password manager의 강한 값을 masked prompt에만 입력하고 custody한다. `--password`, shell substitution, 환경 변수, 터미널 출력/녹화·trace, stdin pipe와 `exec -T`는 금지한다. TTY/custody/정확한 identity가 없거나 prompt가 masking되지 않으면 중단한다. 폼 로그인 비활성화는 password hash를 비민감 정보로 만들지 않는다. 생성 후 named 사용자의 OIDC login과 Admin 권한만 별도 승인 검증하고 등록 Gamma 정책을 바꾸지 않는다.

2. 점검: `LAB logs --tail=100 superset-db-provision superset-init superset`.
3. `superset: secret … must be one non-empty line`: 지정된 secret 파일이
   비어 있거나 여러 줄로 되어 있다는 뜻이다.
4. 로그인이 오류와 함께 Superset으로 돌아오는 경우: Keycloak의 redirect URI가 실제 LAB
   origin을 포함하는지와 client secret을 확인한 다음, 컨테이너에서
   `keycloak.${LAB_SUPERSET_DEFAULT_URL}`이 HOME gateway로 해석·도달되는지,
   `LAB_SUPERSET_CA_FILE`이 `/etc/ssl/certs/hy-home-rootCA.pem`으로 마운트되어 있는지 확인한다.
5. 로그인한 사용자에게 데이터가 보이지 않는 경우: 해당 사용자는 `Gamma`
   역할이므로 Admin이 역할을 부여한다.
6. 업그레이드: 정확한 metadata backup, signing key custody, image/schema 호환성과 rollback을 승인받은 다음 재빌드한다. `LAB run --rm superset-init`을
   실행하고 `superset`을 재생성한다.

##### Stop Conditions

승인된 `LAB_SUPERSET_DB_HOST` endpoint가 없으면 렌더링까지만 한다. 폼 로그인 활성화, 등록 시 `Admin` 부여, loopback 밖 host port bind, 환경 변수에 credential을 넣으라는 요청이 있으면 중단한다. data/backup/ownership/credential이 불명확하면 중단하고 @buenhyden에게 scope·실패 신호·다음 검토를 전달한다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

`superset` 웹 서버가 healthy 상태가 되고 Keycloak 로그인이 오류 없이 성공하며, 로그인한 사용자에게 데이터가 보여야 한다.

###### Evidence
<!-- core-payload-level:4 -->

client ID, 역할 이름, Admin이 부여된 사용자 이름, exit code, 소스 커밋을
기록한다. secret, token, session cookie는 절대 기록하지 않는다.

##### Unverified Conditions

이 runbook이 아직 관찰하지 못한 항목은 다음과 같다.

- 최초 설정: 각 단계에 승인이 필요하며 이 문서에는 실행 결과가 기록되어 있지 않다. 승인된 `LAB_SUPERSET_DB_HOST` endpoint, LAB redirect URI 등록, LAB secret 사본 준비는 문서가 미결정 항목으로 표시한다. Keycloak 로그인 성공이 관찰되면 검증된다.
- 최초 Admin 생성: 비공개 TTY와 승인된 custody가 필요하며 실행 결과가 기록되어 있지 않다.
- 업그레이드: backup, 호환성, rollback 승인이 필요하며 실행 결과가 기록되어 있지 않다. `superset` 웹 서버 healthy가 관찰되면 검증된다.
- 로그인 오류 대응과 역할 부여: 실행 결과가 기록되어 있지 않다. 사용자에게 데이터가 보이는 것이 관찰되면 검증된다.

#### Escalation

##### Next Owner

폼 로그인 활성화, 등록 시 `Admin` 부여, loopback 밖 호스트 포트 bind, 또는 환경 변수에
credential을 넣으라는 요청이 있으면 중단하고 @buenhyden에게 전달한다.

##### Recovery or Forward Repair

메타데이터는 공유 mng-pg의 physical pgBackRest set에 포함된다. 전체 set을 live로 복원하면 다른 모든 DB도 되돌리므로 Superset만의 rollback으로 실행하지 않는다. RUN-0021의 새 격리 target에서 호환 image로 복원·검증한 뒤 필요한 metadata DB의 logical extraction/cutover를 별도 승인한다. 암호화 connection을 읽는 원래 signing key를 별도 custody한다. 이전 image를 migrated DB에 즉시 연결하지 않는다. dashboard/dataset/role/연결과 OIDC 검증 전 승격하지 않으며 실패 target은 보존한다.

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
