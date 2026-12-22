---
title: "Firecrawl Recovery Runbook"
version: "1.3.2"
type: "operation/runbook"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "RUN-0113"
parent_ids:
- "GDE-0113"
created: "2026-12-04"
next_review_at: "2027-06-01"
---

# Firecrawl Recovery Runbook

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

Firecrawl 이미지를 빌드하거나 서비스를 기동·진단·복구할 때, 또는 수집·검색이 실패할 때.

##### Targets

`infra/08-ai/firecrawl/docker-compose.yml`의 여덟 서비스와 그 volume(`firecrawl-nuq-postgres-data`,
`firecrawl-redis-data`, `firecrawl-rabbitmq-data`).

#### Preflight

##### Authority

기동·재생성·빌드는 `@buenhyden`의 승인을 받는다.

###### Execution Boundary
<!-- core-payload-level:4 -->
대상은 Firecrawl 서비스로 한정한다. 다른 서비스의 재생성이 필요하면 별도로 승인받는다.
비밀 값은 화면·인자·로그에 내지 않는다.

##### Environment

비밀 파일 여섯 개가 `secrets/tools/firecrawl/`에 있어야 한다. `firecrawl_nuq_db_password`,
`firecrawl_rabbitmq_password`, `firecrawl_redis_password`, `firecrawl_redis_inspector_password`는 각각
16자 이상 영숫자이고, gate가 쓰는 `firecrawl_gate_db_password`(`firecrawl-nuq-postgres`도 mount)와
`firecrawl_gate_consumers`가 더해진다. owner가 만든다.

###### Service lifecycle prerequisites
<!-- core-payload-level:4 -->
기동 순서는 egress·저장소 → Playwright → API다(`depends_on`이 healthy를 기다린다).

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 빌드: SSD 빌더로 하나씩 빌드하고 I/O 압력을 감시한다 | 세 이미지 생성, 60초 평균 I/O 압력 50% 이하 | 빌드를 중단하고 원인을 기록한다 |
| 2 | 기동: dry-run으로 대상을 확인한 뒤 `--no-build`로 기동한다 | 여섯 서비스 healthy(gate와 `firecrawl-metrics-proxy`는 그 뒤) | 이전 상태로 되돌린다 |
| 3 | 진단: health, 내부 scrape·search, egress 로그 | liveness 200, 수집 성공 | 중단 조건을 따른다 |
| 4 | 설정 확인: PostgreSQL SHOW | 명령줄 값이 적용됨 | 재생성 전 원인을 확인한다 |

###### 진단과 복구 단계
<!-- core-payload-level:4 -->
1. 빌드한다. Docker 데이터 디스크가 HDD라 `pnpm install`의 작은 파일 쓰기가 디스크를 포화시킨다
   (2026-12-04, I/O 압력 60~70%, 다른 DB의 COMMIT이 멈춤). BuildKit 상태를 SSD에 둔 임시 빌더를 쓴다.

   ```bash
   d=$HOME/.cache/hy-home-buildkit-ssd; mkdir -p "$d"
   docker volume create --driver local --opt type=none --opt o=bind --opt device="$d" buildx_buildkit_fcssd0_state
   docker buildx create --name fcssd --driver docker-container --bootstrap
   docker compose --profile firecrawl build --builder fcssd firecrawl-api
   docker compose --profile firecrawl build --builder fcssd firecrawl-playwright
   docker compose --profile firecrawl build --builder fcssd firecrawl-nuq-postgres
   ```

   이미지 이름과 고정 commit은 [Compose](../../../../infra/08-ai/firecrawl/docker-compose.yml), [api.Dockerfile](../../../../infra/08-ai/firecrawl/api.Dockerfile), [playwright.Dockerfile](../../../../infra/08-ai/firecrawl/playwright.Dockerfile), [nuq-postgres.Dockerfile](../../../../infra/08-ai/firecrawl/nuq-postgres.Dockerfile)가 소유한다.

   빌드하는 동안 `/proc/pressure/io`의 `avg60`이 50%를 3분 넘게 넘으면 중단한다. 끝나면
   `docker buildx rm fcssd`와 volume·디렉터리를 지운다.
2. 기동한다. 먼저 여섯 서비스를 올리고, gate(6단계)와 `firecrawl-metrics-proxy`
   (`docker compose --profile firecrawl up -d --no-deps firecrawl-metrics-proxy`)는 그 뒤에 올린다.

   ```bash
   docker compose --profile firecrawl up -d --no-deps --dry-run firecrawl-egress firecrawl-nuq-postgres firecrawl-redis firecrawl-rabbitmq firecrawl-playwright firecrawl-api
   docker compose --profile firecrawl up -d --no-deps --no-build firecrawl-egress firecrawl-nuq-postgres firecrawl-redis firecrawl-rabbitmq firecrawl-playwright firecrawl-api
   ```

3. 진단한다. `docker exec firecrawl-api curl -fsS http://127.0.0.1:3002/v0/health/liveness`,
   NuQ worker는 `:3006/health`. 수집 실패는 `docker logs firecrawl-egress`의 거부 사유를 본다.
4. PostgreSQL 설정을 확인한다. nuq.sql의 `ALTER SYSTEM`보다 명령줄 값이 우선이어야 한다.

   ```bash
   docker exec firecrawl-nuq-postgres psql -U postgres -Atc 'show max_wal_size; show shared_buffers; show max_connections'
   ```

5. 상태 보존을 확인한다. 작은 crawl을 접수하고 저장소와 API를 재시작한 뒤 같은 job ID로 상태를 조회한다.
6. gate를 적용한다. gate는 기본 builder로 빌드한다. 1단계의 SSD 상태 builder(`fcssd`)는 그 단계 끝에 지우므로 여기서는 없다. 쓰고 싶으면 1단계처럼 먼저 만든 뒤 `--builder fcssd`를 붙인다. 소유자가 gate 비밀(소비자 token·해시 목록·원장 비밀번호)을 값 출력 없이 만든 뒤,
   기존 데이터 volume에는 원장 role·schema를 만든다(새 volume은 initdb가 같은 SQL을 실행한다). role
   비밀번호는 어느 경우든 소유자가 `gate-ledger-password.psql`로 설정한다. 그 전에는 gate가 503으로 닫힌다.

   ```bash
   docker compose --profile firecrawl up -d --no-deps --no-build --dry-run firecrawl-nuq-postgres
   docker compose --profile firecrawl up -d --no-deps --no-build firecrawl-nuq-postgres
   docker exec -i firecrawl-nuq-postgres psql -U postgres -d postgres < infra/08-ai/firecrawl/gate-ledger.sql
   # 소유자가 실행한다: psql이 secret 파일을 직접 읽어 값은 argv·출력에 남지 않는다.
   docker exec -i firecrawl-nuq-postgres psql -q -U postgres -d postgres < infra/08-ai/firecrawl/gate-ledger-password.psql
   docker compose --profile firecrawl build firecrawl-gate
   docker compose --profile firecrawl up -d --no-deps --no-build firecrawl-gate
   docker compose up -d --no-deps --dry-run traefik
   docker compose up -d --no-deps traefik
   ```

7. gate를 확인한다. 잘못된 Bearer는 401, `/v1/scrape`는 404, 정상 Bearer의 scrape는 200이어야 한다.
   소비자 token 회전은 해시 목록 파일을 제자리에서 고친다(bind mount가 inode를 고정한다).
8. 소비자의 응답 대기 시간을 확인한다. 클라이언트의 응답 헤더 대기 시간은 gate의 작업별 처리 시한보다 길어야 한다.
   짧으면 upstream 작업은 끝나고 사용량도 차감되지만 응답은 전달되지 않는다(2026-12-06 04:19 UTC, 20초에 끊긴 scrape).

   | 작업 | gate 처리 시한(`DEADLINES`) | 클라이언트 최소 대기 |
   | --- | --- | --- |
   | `search` | 12초 | 15초 |
   | `scrape` | 75초 | 80초 |
   | `map` | 35초 | 40초 |
   | `crawl`(접수) | 15초 | 20초 |
   | `status`·`cancel` | 10초 | 15초 |

   클라이언트가 먼저 끊으면 gate는 응답을 다시 보내지 않고
   `<진단ID> consumer=<id> op=<작업> status=499 class=CLIENT_CLOSED ready_status=<준비된 상태> elapsed_ms=<경과>`
   한 줄만 남긴다. 이 줄로 상대가 받지 못한 결과를 대조하고, 같은 요청을 자동으로 다시 보내지 않는다.
9. NuQ 상태를 백업·복원한다. 매일 03:30 KST `hyhome-backup.sh`가 `firecrawl-nuq-postgres`의
   `postgres` DB에서 `nuq`·`firecrawl_gate` schema만 custom 형식으로 떠 staging에 두고(`firecrawl-nuq.dump`,
   300초 제한, 실패하면 버리고 run 실패), state Restic 저장소에 담는다. `cron` schema는 이미지 초기화가 다시 만들므로
   담지 않는다. 원본 volume은 HDD(`sdb`), staging과 state 저장소는 SSD(`sda`)라 물리 디스크가 다르다(POL-0021).
   Redis·RabbitMQ는 일시 상태라 담지 않는다. RPO는 하루(마지막 03:30 run), RTO는 격리 복원 실측 5초(38 MB)에
   container 준비 시간을 더한 값이다.

   복원은 먼저 격리 대상에서 확인한다. 원하는 snapshot의 dump를 꺼낸 뒤(RUN-0021 Restic 복원), 네트워크 없는 일회용
   PostgreSQL(같은 이미지)의 초기화가 끝난 다음에 넣고 행 수를 비교한다.

   ```bash
   docker run -d --name fcnuq-restore --network none -e POSTGRES_PASSWORD=restore-only \
     "$(docker inspect -f '{{.Config.Image}}' firecrawl-nuq-postgres)"
   # 이미지 초기화(nuq.sql)가 끝날 때까지 기다린다. 겹치면 복원이 실패한다(P17 전환 전의 첫 시도).
   until docker exec fcnuq-restore pg_isready -U postgres -q && \
     docker exec fcnuq-restore psql -U postgres -At -c "select 1 from pg_namespace where nspname='nuq'" | grep -q 1; do sleep 2; done
   # 격리 대상에는 gate role이 없으므로 권한(GRANT)은 빼고 복원한다.
   docker exec -i fcnuq-restore pg_restore -U postgres -d postgres --no-owner --no-acl --clean --if-exists < firecrawl-nuq.dump
   docker exec fcnuq-restore psql -U postgres -At -c "select count(*) from nuq.queue_scrape"
   docker rm -f fcnuq-restore
   ```

   운영 복원은 gate와 firecrawl-api를 멈춰 새 접수를 막은 뒤, 같은 `pg_restore`를 `--clean --if-exists`로
   `firecrawl-nuq-postgres`에 적용하고 API·gate 순서로 다시 띄운다. 복원 지점 뒤에 접수한 작업은 사라지므로
   소비자에게 그 구간의 job ID를 다시 조회하게 한다.

##### Stop Conditions

host 포트 게시, internal 망 밖의 연결, 공유 저장소 사용, 비밀 노출, I/O 압력 지속, 예상 밖 출력이면 중단한다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->
여덟 서비스가 healthy이고, `docker port`가 비어 있으며, 내부 scrape·search가 성공하고, metadata·사설
주소·만료 TLS 대상은 실패한다.

###### Evidence
<!-- core-payload-level:4 -->
명령, 시각, health 상태, 결과 건수와 오류 코드만 기록한다. 검색어와 수집 본문은 기록하지 않는다.

##### Unverified Conditions

- 소비자 연결: Hermes·OpenClaw(D-CLIENT), n8n worker(D-N8N).
- metrics 수집: harness가 포트를 `NUQ_WORKER_START_PORT`부터 차례로 배정해 NuQ worker는 3006, prefetch는 3007, reconciler는 3008에서 `/health`·`/metrics`에 응답한다(코드 기본값 3011·3012는 단독 실행용). 수집은 `firecrawl-metrics-proxy`를 거쳐 Prometheus가 한다.
- 백업·복원: 9단계의 일일 export는 소스에 있으나 HOME 첫 run의 snapshot과 이 절차의 격리 복원은 아직 기록되지 않았다.
  운영 복원은 실행하지 않았다.

#### Escalation

##### Next Owner

공개 노출, 공유 저장소 접근, 복구 실패이면 중단하고 @buenhyden에게 정제된 증거로 넘긴다.

##### Recovery or Forward Repair

이전 이미지와 Compose로 되돌린 뒤 재생성한다. volume은 지우지 않는다. 불확실한 작업은 자동으로 다시
접수하지 않는다.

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
