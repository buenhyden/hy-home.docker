---
title: "Crawl4AI Recovery Runbook"
version: "2.2.0"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-16"
layer: "operations"
artifact_id: "RUN-0091"
parent_ids:
- "GDE-0091"
created: "2026-09-21"
next_review_at: "2027-05-13"
---

# Crawl4AI Recovery Runbook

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

이 런북은 OPTIONAL `crawl4ai`(`crawl4ai`, `crawl4ai-egress`, `crawl4ai-gate`, profile `crawl4ai`)의 시작 실패, 토큰 노출, 메모리 압박 대응과 consumer 연결·해제, 제거 절차를 다룬다.

시작 실패, 토큰 노출, 메모리 압박, 컨슈머 연결/해제 시 사용한다.

##### Targets

- [Guide](../../01.guides/09.ai-and-search/0091-crawl4ai.md) (`GDE-0091`)
- [Policy](../../02.policies/09.ai-and-search/0091-crawl4ai.md) (`POL-0091`)
- [Crawl4AI Compose](../../../../infra/08-ai/crawl4ai/docker-compose.yml)

- [Crawl4AI self-hosting](https://docs.crawl4ai.com/core/self-hosting/)

#### Preflight

##### Authority

승인과 실행 경계는 아래 항목에 따른다.

###### Execution Boundary
<!-- core-payload-level:4 -->

저장소 root에서 아래의 정확한 service/profile과 기존 container를 선택한다. 변경 전에 승인 대상, source/image, 선행 readiness, 필요한 운영 권한과 부작용 범위를 확인한다. `up`은 dependency/provisioning job을 만들 수 있고 profile은 격리가 아니다. 진단은 기존 container의 `exec`를 사용하고 단순 조회를 위해 client/provisioner를 띄우지 않는다. 재시작은 요청 중단·memory/queue 손실·부작용 반복을 일으킬 수 있으므로 대상 drain/backup 조건을 먼저 충족한다. `restart`는 바뀐 Compose 설정이나 교체된 secret bind를 불러오지 않는다.

Log를 보존하기 전에 payload·credential·header/cookie·private path를 제거하고 명령·시각·상태·제한된 시험 증거만 남긴다. 예상 밖 출력, backup 누락, dependency 실패나 승인되지 않은 부작용이면 중단하고 @buenhyden에게 넘긴다. Config rollback은 data/schema 복구가 아니다. 전체 기동·중지는 [cold-start Runbook](../01.common/0098-cold-start-and-reboot.md)의 대상 선택·의존성 확인 절차를 사용한다. 공통 절차는 [백업](../10.platform-and-backup/0021-backup-and-restore.md), [image 변경](../10.platform-and-backup/0086-dependency-version-management.md), [시크릿](../04.security-and-secrets/0085-openbao.md), [계정](../03.identity-and-access/0014-keycloak.md), [gateway·인증서](../02.gateway-and-networking/0013-traefik.md)가 소유한다. 대상이 실제 사용하는 자격 증명·상태에만 적용하며 secret 값은 증거로 요구하지 않는다.

##### Environment

작업 전 점검은 아래 항목에 따른다.

###### Service lifecycle prerequisites
<!-- core-payload-level:4 -->

`crawl4ai`는 자체 profile만으로 선택하며 token 준비 실패 시 wrapper가 종료한다. 재생성하면 tmpfs cache가 사라지므로 필요한 산출물은 먼저 승인된 위치에 보존한다. 작업을 drain한 뒤 중지하며 token 파일 교체는 기존 컨테이너 restart만으로 새 bind가 반영된다고 가정하지 않는다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 진단과 복구 단계: compose config, ps, logs로 점검한다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | 진단과 복구 단계: `64` 종료와 egress 거절 사유를 확인하되 gateway나 internal 네트워크를 완화하지 않는다 | 문서에 기록 없음 | guard를 완화하지 않고 중단하여 @buenhyden에게 escalation |
| 3 | 진단과 복구 단계: 토큰 노출 시 서비스를 정지하고 승인된 secret 소유자 절차로 token을 교체하고 컨슈머를 갱신한다 | 새 token의 허용과 기존 token의 거부를 값 비노출로 확인한다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 4 | 진단과 복구 단계: 반복적인 메모리 부족 재시작 시 `mem_limit`을 올리기 전에 호출자 측 crawl 동시성을 낮춘다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | 진단과 복구 단계: image나 gateway 변경 뒤 시작 전에 로컬 fixture만 쓰는 격리 리허설을 실행한다 | 문서에 기록 없음 | 예상 밖 LAN/private 접근이나 자원 압박이면 중단한다 |
| 6 | 진단과 복구 단계: 제거 승인을 받으면 호출자와 작업을 중지하고 산출물을 넘기며 include/package와 secret metadata를 정리한다 | 문서에 기록 없음 | private secret 폐기는 별도 disposition/revocation 결정에 따른다 |

절차는 아래 항목에 따른다.

###### 진단과 복구 단계
<!-- core-payload-level:4 -->

1. 점검한다.

   ```bash
   docker compose --profile crawl4ai config --quiet
   docker compose --profile crawl4ai ps -a crawl4ai crawl4ai-egress crawl4ai-gate
   docker compose --profile crawl4ai logs --tail=100 crawl4ai crawl4ai-egress crawl4ai-gate
   ```

2. `64` 종료는 토큰 시크릿이 없거나 16자 미만임을 의미한다. 크롤러가 시작되지 않고 기다리면 `crawl4ai-egress`의 healthcheck를 먼저 본다. 크롤링이 모두 실패하면 gateway log의 `egress refused` 줄에서 거절 사유(port, address, resolve)를 확인하고, 거절된 목적지를 허용하려고 gateway나 internal 네트워크를 완화하지 않는다.
3. 토큰 노출 시: 서비스를 정지하고, `secrets/tools/crawl4ai/crawl4ai_api_token.txt`를
   승인된 secret 소유자 절차로 교체하고 컨슈머의 토큰을 함께 갱신한다. 단일 파일 secret inode가 바뀌면 소비자 컨테이너 재생성이 필요하다. 새 token의 허용과 기존 token의 거부를 값 비노출로 확인한다.
   `crawl4ai_api_token`을 교체하면 `crawl4ai-gate`는 요청마다 파일을 다시 읽지만 inode가 바뀌면 gate도 재생성한다.
   gate 소비자 토큰 노출·폐기 시: `secrets/tools/crawl4ai/crawl4ai_allowed_consumers.json`에서 그 소비자의 `status`를 `revoked`로 바꾸거나 새 SHA-256으로 교체한다. gate는 파일 변경 시각이 바뀌면 재시작 없이 다시 읽는다. 새 토큰 값은 `secrets/tools/crawl4ai/consumers/<id>.token`(0600)에만 두고 소비자 설정으로 전달하며 출력·로그에 남기지 않는다. 같은 inode를 유지하려면 내용을 덮어쓰고, 바꿨다면 gate를 재생성한다. 폐기된 토큰의 401과 새 토큰의 200을 값 비노출로 확인한다.
   gate의 503 `SERVICE_UNAVAILABLE`은 소비자 목록이나 upstream 토큰을 읽지 못한 닫힌 실패다. 파일·권한(`SECRETS_GID` 그룹 읽기)을 고친다.
4. 반복적인 메모리 부족 재시작 시, `mem_limit`을 올리기 전에 호출자 측에서
   crawl 동시성을 낮춘다.
5. 이미지나 gateway를 바꾼 뒤에는 시작 전에 격리 리허설을 실행한다. 모든 네트워크가 internal이고 대상은 로컬 fixture뿐이며, 끝나면 컨테이너와 네트워크를 지운다.

   ```bash
   docker compose --profile crawl4ai pull crawl4ai
   HYHOME_CRAWL4AI_REHEARSAL=1 python3 -m unittest -v tests.validation.test_crawl4ai_egress.Crawl4AIEgressRehearsalTests
   ```

6. 제거 승인을 받으면 호출자와 작업을 중지하고 필요한 산출물을 소비자 소유자에게 넘긴다. 승인 범위에서 include/package와 secret metadata를 정리하되 private secret 폐기는 별도 disposition/revocation 결정에 따른다. Tmpfs cache/output은 재시작으로 사라지며 durable service volume은 없다.

###### 보안 패치 뒤 요청 거부와 인수
<!-- core-payload-level:4 -->

Untrusted 요청에 model 선택·caller regex·JavaScript `wait_for`가 있으면 새
후보는 HTTP 400으로 거부한다. 호출자와 요청 필드만 확인하고 본문·토큰을
로그에 복사하지 않는다. 인증·TLS·internal 망이나 gateway를 약화해 재시도하지
않으며, 승인된 consumer 소유자가 허용된 요청 형태로 수정한다.

이미지 pin과 리허설의 `IMAGE`는 동일 digest여야 한다. 이전 이미지의 격리
성공을 새 후보에 재사용하지 않는다. 새 후보의 실제 TLS·cache freshness
proxy 경유·SSRF·허용 요청/거부·응답 schema와 정리는 NOT_RUN이며, 실행 전
정확한 fixture·대상·자원·정리 경계를 검토한다. 자체 durable volume은 없지만
재생성 전에 미완료 요청과 필요한 tmpfs 산출물을 consumer와 조정한다.

##### Stop Conditions

예상 밖 출력, backup 누락, dependency 실패나 승인되지 않은 부작용이면 중단한다. 전용 `crawl4ai_net` 밖 연결, 공개 노출, 예상치 못한 protected API 인증 성공, SSRF 의심 또는 복구 실패이면 중단한다.

전용 `crawl4ai_net` 밖 연결, 공개 노출, 예상치 못한 protected API 인증 성공, SSRF 의심 또는 복구 실패는 Escalation에 기록한 중단 조건이다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

격리 network의 기존 승인 client에서 health와 protected API의 무자격 거부·승인 credential 성공을 구분해 확인한다. Token을 CLI 인자에 넣거나 crawl 내용을 캡처하지 않는다. UI/static 예외는 API 우회 증거가 아니다. 누락·짧은 secret으로 종료했다면 guard를 완화하지 않는다. 승인된 시작은 root Compose의 해당 service만 대상으로 하고 health·consumer 인증·허용 URL 시험 뒤 트래픽을 허용한다. 예상 밖 LAN/private 접근이나 자원 압박이면 중단한다. Tmpfs output/cache는 재시작으로 사라질 수 있으므로 미완료 요청을 consumer와 조정한다. 자체 영속 복원은 없고 provider credential은 [시크릿 소유자](../04.security-and-secrets/0085-openbao.md)를 따른다.

###### Evidence
<!-- core-payload-level:4 -->

종료 코드, 이미지, 소스 커밋을 기록한다. 토큰이나 크롤링된 내용은 기록하지 않는다.

##### Unverified Conditions

이 런북이 아직 관찰하지 못한 항목은 다음과 같다. 문서는 새 후보의 실제 TLS, cache freshness proxy 경유, SSRF, 허용 요청/거부, 응답 schema와 정리가 `NOT_RUN`이라고 기록한다.

- 새 image 후보의 격리 리허설(`HYHOME_CRAWL4AI_REHEARSAL=1`): 후보와 동일 digest로 실행한 결과가 필요하며 이전 이미지의 성공은 재사용되지 않는다.
- 토큰 교체(승인된 secret 소유자 절차 필요): 새 token 허용과 기존 token 거부를 값 비노출로 확인한 결과가 필요하다.
- 제거 승인 범위의 정리: 이 문서에는 실행 결과가 기록되어 있지 않다.
- 격리 network 안의 health와 protected API 무자격 거부/승인 credential 성공: 승인 client에서의 관찰이 필요하다.
- agent helper 경유 `crawl4ai crawl`의 504(2026-12-16 이관): Linux .13의 `agent-service-call.py`(consumer `claude-b`, HOME root CA)로 보낸 `crawl4ai crawl`이 2026-12-11에 두 번, 2026-12-15 HDD IO 부하(loadavg 10.5, IO some avg10 32 %)에서 다시 30초 deadline에 `504 UNKNOWN_OUTCOME`(cold browser)으로 끝났다. 같은 실행의 `searxng search`와 `firecrawl scrape`는 200이었다. 남은 확인: IO 부하가 없는 때와 browser가 데워진 뒤 같은 호출(`searxng search`, `firecrawl scrape`, `crawl4ai crawl` 두 번)을 다시 실행해 각 diagnostic ID가 gate 로그와 맞고 crawl이 deadline 안에 끝나는지 관찰한다. 계속 실패하면 gate deadline, browser 예열, IO 경합 중 원인을 나눠 본다. 실측은 소유자 승인으로 실행한다. 소유자: @buenhyden.

#### Escalation

##### Next Owner

전용 `crawl4ai_net` 밖 연결, 공개 노출, 예상치 못한 protected API 인증 성공,
SSRF 의심 또는 복구 실패이면 중단하고 @buenhyden에게 정제된 증거로 넘긴다.

##### Recovery or Forward Repair

자체 영속 서비스 데이터는 없지만 필요한 output과 미완료 요청은 소비자와 조정한다. Compose·image·secret bind를 되돌릴 때는 restart로 적용되지 않는다. 이전 승인 image와 선언을 복원하고 [RUN-0086](../10.platform-and-backup/0086-dependency-version-management.md)·[RUN-0085](../04.security-and-secrets/0085-openbao.md)의 대상·token·중단 영향 검토를 거친 재생성 계획으로 넘긴다. 재생성 뒤 health, protected API 인증 거부·성공, 소비자 연결을 검증하고 실패하면 트래픽을 차단한 채 에스컬레이션한다.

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
