---
title: "Grafana Provisioning and Access Recovery Runbook"
version: "2.0.3"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
layer: "operations"
artifact_id: "RUN-0041"
parent_ids:
- "GDE-0041"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Grafana Provisioning and Access Recovery Runbook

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

이 런북은 Grafana readiness 실패, OAuth 로그인 반복, role mapping 불일치, datasource 쿼리 오류, dashboard provisioning 실패, trace-to-log 링크 회귀, 설정 회귀를 다룬다. Guide와 policy의 설명은 반복하지 않고, 실행 가능한 진단, 안전한 restart, evidence 수집, escalation 기준만 둔다.

운영자가 `grafana` 상태를 확인하고 Keycloak OAuth 환경변수, Docker Secret 참조, datasource provisioning, dashboard provider lock, dashboard JSON 경로, 보호된 route를 검증한다. Secret 노출이나 SSO/route/provisioning 정책 변경 같은 위험 조치는 별도 승인으로 분리한다.

다음 경우에 사용한다.

- Grafana UI `https://grafana.${DEFAULT_URL}` 또는 `/api/health`가 실패할 때.
- OAuth login loop, `OAuth Login Failed` 또는 unexpected Viewer/Editor/Admin role이 발생할 때.
- Dashboard 패널에 `Datasource not found`, `Query error`가 표시되거나 trace/log/profile link가 비어 있을 때.
- Provisioned dashboard JSON 또는 datasource YAML 변경 후 reload/restart와 검증이 필요할 때.
- `GF_AUTH_GENERIC_OAUTH_ROLE_ATTRIBUTE_PATH`, secret reference, datasource UID, dashboard provider 또는 route 변경 후 rollback 가능성을 확인해야 할 때.

##### Targets

> Scope: Grafana 준비 상태, OAuth 역할 매핑 진단, datasource·provisioning 증거, dashboard 다시 읽기, 재시작과 설정 rollback.

- Declared parent: [Grafana Usage Guide](../../01.guides/07.observability/0041-grafana.md) (`GDE-0041`)
- Governing authority: [Observability optimization hardening policy](../../02.policies/07.observability/0044-observability-optimization-hardening.md)
- Subject peers: [Guide](../../01.guides/07.observability/0041-grafana.md) (`GDE-0041`), [Policy](../../02.policies/07.observability/0041-grafana.md) (`POL-0041`)

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.
- [Operations index](../../README.md)
- [Usage guide](../../01.guides/07.observability/0041-grafana.md)
- [Operations policy](../../02.policies/07.observability/0041-grafana.md)

#### Preflight

##### Authority

`grafana`의 선택 backend가 없으면 해당 datasource만 실패할 수 있다. `grafana-db-provision`은 DB grant를 변경하는 별도 일회성 작업이며 Grafana 기동 의존성이 아니다. 기존 dashboard 조회를 위해 이 작업을 실행하지 않는다. 승인된 최초 provision·schema 변경 때만 DB 소유자가 표·역할 준비와 secret 참조를 확인하며, 종료 코드와 실제 필요한 표의 읽기 권한을 함께 검증한다. Helper는 자체 영속 데이터·HTTP health·독립 복원 대상이 없고 권한 회수는 DB 소유자 절차로 넘긴다.

###### Execution Boundary
<!-- core-payload-level:4 -->

저장소 root에서 아래의 정확한 service/profile과 기존 container를 선택한다. 변경 전에 승인 대상, source/image, 선행 readiness, 필요한 운영 권한과 부작용 범위를 확인한다. `up`은 dependency/provisioning job을 만들 수 있고 profile은 격리가 아니다. 진단은 기존 container의 `exec`를 사용하고 단순 조회를 위해 client/provisioner를 띄우지 않는다. 재시작은 요청 중단·memory/queue 손실·부작용 반복을 일으킬 수 있으므로 대상 drain/backup 조건을 먼저 충족한다. `restart`는 바뀐 Compose 설정이나 교체된 secret bind를 불러오지 않는다.

Log를 보존하기 전에 payload·credential·header/cookie·private path를 제거하고 명령·시각·상태·제한된 시험 증거만 남긴다. Config rollback은 data/schema 복구가 아니다. 전체 기동·중지는 [cold-start Runbook](../01.common/0098-cold-start-and-reboot.md)의 대상 선택·의존성 확인 절차를 사용한다. 공통 절차는 [백업](../10.platform-and-backup/0021-backup-and-restore.md), [image 변경](../10.platform-and-backup/0086-dependency-version-management.md), [시크릿](../04.security-and-secrets/0085-openbao.md), [계정](../03.identity-and-access/0014-keycloak.md), [gateway·인증서](../02.gateway-and-networking/0013-traefik.md)가 소유한다. 대상이 실제 사용하는 자격 증명·상태에만 적용하며 secret 값은 증거로 요구하지 않는다.

##### Environment

시작 전 점검:

- [ ] `grafana` service, `grafana` container, `grafana-data` volume, provisioning mounts, dashboard mounts, Docker Secret IDs 상태를 확인한다.
- [ ] 문제 유형을 readiness, OAuth/role mapping, datasource, dashboard provisioning, trace-to-log link, secret reference, config regression 중 하나로 분류한다.
- [ ] `grafana_admin_password`, `grafana_client_secret`, OAuth client secret, rendered secret values는 기록하지 않는다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Diagnosis and restart: service 상태, 로그, healthcheck 캡처 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | Diagnosis and restart: Compose service boundary가 policy와 일치하는지 확인 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 3 | Diagnosis and restart: OAuth / role mapping 실패 시 mapping과 endpoint 참조 확인 | 문서에 기록 없음 (secret이 든 줄은 redaction summary로 기록) | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 4 | Diagnosis and restart: datasource UID와 backend endpoint 확인 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | Diagnosis and restart: dashboard provider lock과 dashboard inventory 확인 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 6 | Diagnosis and restart: dependent backend readiness 확인 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 7 | Diagnosis and restart: config가 정책과 일치하는데 회복되지 않으면 Grafana 재시작 | `/api/health` 성공 | 중단하고 @buenhyden에게 escalation |
| 8 | Diagnosis and restart: provisioning·dashboard bind 파일만 바뀐 경우 승인된 revision 복원 후 restart | 같은 bind에서 복원 내용을 기존 컨테이너가 읽음 / `/api/health` 성공 | Compose·image·secret bind 변경이면 중단하고 RUN-0086/RUN-0085 경계로 넘김 |
| 9 | Diagnosis and restart: `data source not found` 재시작 반복 시 UID 충돌 확인 후 승인된 변경 뒤 재시작 | 문서에 기록 없음 | 승인 없이 항목을 추가/삭제하지 않고 중단하여 승인을 받음 |
| 10 | Diagnosis and restart: dashboard `deprecatedInternalID` 충돌 시 `uid` 복원 또는 새 파일 경로로 이동 | provider가 옛 dashboard를 지우고 새 것을 만듦 | 문서에 기록 없음 |
| 11 | Diagnosis and restart: SQL dashboard 인증 오류 시 승인 확보 후 `grafana-db-provision` 실행 | exit 0이 모든 dashboard 권한을 증명하지는 않음 | DB 소유자와 role/grant 변경 승인 없이는 실행하지 않고 중단 |
| 12 | Diagnosis and restart: Datasource health API 이상 시 backend 상태와 plugin error를 분리해 proxy API로 확인 | 문서에 기록 없음 | 문서에 기록 없음 |
| 13 | Planned isolated restore rehearsal: image/plugin/schema와 object count 기록, Grafana 중지, `grafana-data` snapshot | 문서에 기록 없음 | 격리와 backup 계약 검토 전에는 NOT_RUN으로 유지 |
| 14 | Planned isolated restore rehearsal: 별도 project/network에 test route와 test Keycloak client로 복원 | 문서에 기록 없음 | 격리와 backup 계약 검토 전에는 NOT_RUN으로 유지 |
| 15 | Planned isolated restore rehearsal: 시작 후 SQLite migration, users, dashboards, alerts, plugins, datasource health, OAuth 검증 | anonymous request가 거부됨 | 격리와 backup 계약 검토 전에는 NOT_RUN으로 유지 |
| 16 | Planned isolated restore rehearsal: 불일치 시 isolated project 중지, log/checksum 보존, untouched backup으로 복귀 | 문서에 기록 없음 | production 교체는 별도 승인을 받음 |

실행 절차는 아래 항목을 따른다.

###### Diagnosis and restart
<!-- core-payload-level:4 -->

1. 현재 service 상태, 최근 로그, healthcheck를 캡처한다.

   ```bash
   docker compose --profile obs ps grafana
   docker logs --tail=200 grafana
   docker exec grafana wget -q --spider http://localhost:3000/api/health
   ```

2. Compose service boundary가 policy와 일치하는지 확인한다.

   ```bash
   rg -n 'service: template-stateful-med|image: grafana/grafana:|container_name: grafana|GF_SERVER_ROOT_URL|GF_AUTH_GENERIC_OAUTH_ENABLED|GF_AUTH_GENERIC_OAUTH_ROLE_ATTRIBUTE_PATH|GF_AUTH_GENERIC_OAUTH_CLIENT_SECRET__FILE|GF_SECURITY_ADMIN_PASSWORD__FILE|grafana_admin_password|grafana_client_secret|grafana-data|/api/health|traefik.http.routers.grafana.middlewares: gateway-standard-chain@file' infra/06-observability/docker-compose.yml
   ```

3. OAuth 또는 role mapping failure이면 role mapping과 OAuth endpoint references만 확인한다.

   ```bash
   rg -n 'GF_AUTH_GENERIC_OAUTH_ENABLED|GF_AUTH_GENERIC_OAUTH_AUTH_URL|GF_AUTH_GENERIC_OAUTH_TOKEN_URL|GF_AUTH_GENERIC_OAUTH_API_URL|GF_AUTH_GENERIC_OAUTH_ROLE_ATTRIBUTE_PATH|GF_AUTH_GENERIC_OAUTH_ROLE_ATTRIBUTE_STRICT|GF_AUTH_GENERIC_OAUTH_USE_PKCE|GF_AUTH_GENERIC_OAUTH_CODE_CHALLENGE_METHOD' infra/06-observability/docker-compose.yml
   docker logs --tail=300 grafana | grep -Ei 'oauth|role|login|token|keycloak|auth'
   ```

   Secret value나 token payload가 포함된 줄은 그대로 복사하지 말고 redaction summary로 기록한다.

4. Datasource 또는 dashboard query failure이면 datasource UID와 backend endpoints를 확인한다.

   ```bash
   rg -n 'uid: Prometheus|url: http://prometheus:9090|uid: Loki|url: http://loki:3100|uid: Tempo|url: http://tempo:3200|uid: alertmanager|url: http://alertmanager:9093|type: grafana-pyroscope-datasource|url: http://pyroscope:4040|tracesToLogsV2|datasourceUid: Loki' infra/06-observability/grafana/provisioning/datasources/datasource.yml
   ```

5. Dashboard provisioning failure이면 provider locks 및 dashboard inventory를 확인한다.

   ```bash
   rg -n 'folder:|editable: false|path: /etc/grafana/dashboards' infra/06-observability/grafana/provisioning/dashboards/dashboards.yml
   find infra/06-observability/grafana/dashboards -type f -name '*.json' | wc -l
   ```

6. Backend dependency issue가 의심되면 dependent services의 readiness를 확인한다.

   ```bash
   docker exec prometheus wget -qO- http://localhost:9090/-/healthy
   docker exec loki wget -qO- http://127.0.0.1:3100/ready
   docker exec tempo wget --no-verbose --tries=1 --spider http://localhost:3200/ready
   docker compose --profile profiling exec -T pyroscope /usr/bin/profilecli ready --url=http://127.0.0.1:${PYROSCOPE_PORT:-4040}
   ```

7. Config와 Secret ID 경계가 정책과 일치하지만 runtime state가 회복되지 않으면 Grafana를 재시작한다.

   ```bash
   docker compose --profile obs restart grafana
   docker logs --tail=100 grafana
   docker exec grafana wget -q --spider http://localhost:3000/api/health
   ```

8. Provisioning·dashboard의 bind-mounted 파일만 바뀌었으면 아래 `git diff`로 후보를 확인하고 승인된 정상 revision의 해당 파일만 복원한다. `git diff`는 복원 명령이 아니다. 같은 파일 bind가 기존 컨테이너에서도 복원 내용을 읽는지 확인한 뒤에만 아래 restart를 사용한다. 파일 교체로 inode가 달라졌거나 Compose 환경변수·secret 참조·mount·image가 바뀌었으면 이 restart 분기를 사용하지 말고 중단한다. [RUN-0086](../10.platform-and-backup/0086-dependency-version-management.md)에서 이전 image/build와 선언을 복원하고 대상·backup·의존성 영향을 검토한 승인된 recreate 계획으로 넘긴다. Secret 내용·참조 복구는 [RUN-0085](../04.security-and-secrets/0085-openbao.md)가 소유한다.

   ```bash
   git diff -- infra/06-observability/grafana/provisioning infra/06-observability/grafana/dashboards
   docker compose --profile obs restart grafana
   docker exec grafana wget -q --spider http://localhost:3000/api/health
   ```

   이 런북은 role mapping change, secret rotation, datasource UID migration, dashboard provider lock change, protected middleware change 또는 Grafana image change를 검증된 복구 절차로 제공하지 않는다. 해당 변경에는 별도 approval과 rollback evidence가 필요하다.

9. Grafana가 시작 직후 재시작을 반복하고 로그에 `Failed to provision data
   sources ... data source not found`가 있으면, 이미 있는 datasource의 UID를
   provisioning이 바꾸려는 경우다. `datasource.yml` 맨 위에 해당 이름의
   `deleteDatasources`를 사용한 퇴역한 Spec Pyroscope 이력이 있다. 먼저 해당 UID 충돌을 확인하고 데이터/참조 영향, backup, migration 승인을 확보한다. 승인 없이 항목을 추가하거나 삭제하지 않는다; 승인된 변경 뒤 재시작한다.

   ```bash
   docker logs --since 5m grafana 2>&1 | grep 'Failed to provision data sources'
   docker restart grafana
   ```

10. 로그에 `failed to save dashboard ... deprecatedInternalID=... is already in
    use`가 있으면, 기존 dashboard의 `uid`를 바꿨거나 지운 파일과 같은 경로에
    다른 `uid`를 둔 경우다. 유지하는 dashboard는 이전 `uid`로 되돌리고,
    교체하는 dashboard는 새 파일 경로로 옮긴다. provider가 옛 dashboard를 지우고
    새 것을 만든다.

11. SQL dashboard(`n8n-db`, `airflow-db`)가 인증 오류를 내면 reader role을 다시
    provision하기 전에 DB 소유자와 대상 schema/table 존재 및 secret/role 이름을 확인하고 role/grant 변경 승인을 확보한다. 이 job은 DB role/password/grants를 변경하며 없는 table을 건너뛰므로 exit 0만으로 모든 dashboard 권한을 증명하지 않는다.

    ```bash
    docker compose up --no-deps --no-build grafana-db-provision
    docker inspect grafana-db-provision -f '{{.State.ExitCode}}'
    ```

12. 퇴역한 Spec 당시 Datasource health API에서 Tempo 400, Alertmanager 500이
    관찰되었다. 그 시점 plugin 동작의 기록이며 현재 모든 4xx/5xx를 정상으로
    무시하는 규칙은 아니다. Backend 상태와 plugin error를 분리하고 대신
    `/api/datasources/proxy/uid/Tempo/api/echo`와
    `/api/datasources/proxy/uid/alertmanager/api/v2/status`로 확인한다.

###### Authentication and provisioning limits
<!-- core-payload-level:4 -->

이 항목은 [POL-0041](../../02.policies/07.observability/0041-grafana.md#authentication-and-provisioning-limits)이 소유한다. 요약: `GF_AUTH_DISABLE_LOGIN_FORM`은 로그인 폼만 숨기며 Basic API 인증을 끄지 않는다. `/admins`의 Server Admin은 role path의 `GrafanaAdmin`과 `ALLOW_ASSIGN_GRAFANA_ADMIN=true`로만 부여되며 별도 attribute path 설정은 없다. `grafana-db-provision`은 일회성 PostgreSQL 클라이언트이고 재실행하면 DB role과 grant가 바뀌므로 단순 조회 진단으로 쓰지 않는다.

###### Planned isolated restore rehearsal
<!-- core-payload-level:4 -->

**Project 이름만 바꿔서는 실행할 수 없다.** Rehearsal 전에 고정 container name, host port, bind path, external network와 route 충돌을 제거하고 production 통지·workflow egress를 차단한 별도 Compose/storage 정의를 승인한다. 격리와 대상 backup 계약을 검토하기 전에는 NOT_RUN으로 유지한다. 임의 project에 production volume이나 credential을 연결하지 않는다.

상태: **계획됨, 미실행**. Grafana SQLite restore 성공 사례를 주장하지 않는다.

1. image/plugin/schema identity와 object count를 기록하고, user/alert를 quiesce한 뒤 Grafana를 중지하고, provisioning과 secret reference에 맞춰 `grafana-data` 전체를 snapshot한다.
2. test route와 test Keycloak client를 사용하는 별도 project/network로 복원한다. production datasource는 read-only로 유지하거나 test endpoint로 대체한다.
3. Grafana를 시작하고 SQLite migration, users/teams, dashboards, alerts, plugins, datasource health, native OAuth를 검증하며 anonymous request가 거부되는지 확인한다.
4. 불일치가 발견되면 isolated project를 중지하고 log/checksum을 보존한다. untouched backup으로 돌아가며, production state/client/route 교체는 별도로 승인받는다.

##### Stop Conditions

- [ ] Route, role mapping, secret reference, provider lock, datasource UID 또는 image version 변경이 필요해 보이면 중단하고 repository owner @buenhyden approval을 받는다.

예상 밖 출력, backup 누락, dependency 실패나 승인되지 않은 부작용이면 중단하고 @buenhyden에게 넘긴다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

- [ ] `docker compose --profile obs ps grafana`에서 `grafana` service가 running이다.
- [ ] `docker exec grafana wget -q --spider http://localhost:3000/api/health`가 성공한다.
- [ ] Provisioned datasource identity가 변경되지 않았다: UID `Prometheus`, `Loki`, `Tempo`, `alertmanager`, Pyroscope datasource type `grafana-pyroscope-datasource`.
- [ ] Dashboard provider가 여전히 `editable: false`이고, tracked dashboard JSON 개수가 예상값과 일치한다.
- [ ] OAuth role mapping이 여전히 `/admins`를 `GrafanaAdmin`(Server Admin과 organization Admin)으로, `/editors`를 `Editor`로, `/viewers`를 `Viewer`로 매핑하고 이 그룹들에 속하지 않은 사용자는 strict mapping으로 거부한다.
- [ ] 문서 또는 config만 바꾼 경우 관련 repository validation을 실행하고 evidence에 기록한다.

###### Evidence
<!-- core-payload-level:4 -->

수집할 evidence는 다음과 같다.

- **Logs**: `docker logs --tail=200 grafana`
- **Health**: Grafana `/api/health`, UI `https://grafana.${DEFAULT_URL}`
- **Config**: Compose 환경변수·secret 참조, datasource provisioning, dashboard provider YAML과 dashboard JSON 경로
- **Backends**: Prometheus·Loki·Tempo·Pyroscope의 준비 상태
- **Evidence to Capture**: 실패한 panel·로그인 증상, datasource UID, dashboard provider 경로, 정제된 인증 로그, 재시작 시각, 최종 복구 또는 보고 상태

기록 원칙은 다음과 같다.

- 실행한 명령, timestamp, 운영자나 agent의 조치를 기록한다.
- Secret 값, token, OAuth payload, rendered secret values는 기록하지 않는다.
- Datasource/dashboard 장애는 affected dashboard/panel, datasource UID, backend endpoint, redacted log excerpt, provisioning diff를 함께 기록한다.
- Role mapping/secret/datasource UID/provider/route 변경 필요성이 보이면 approval state를 기록한다.

##### Unverified Conditions

이 런북에서 아직 관찰되었다고 기록되지 않은 항목과, 이를 확인할 관찰은 다음과 같다.

- Grafana 재시작과 provisioning·dashboard 파일 복원 후 restart(7, 8단계): 이 문서에는 실행 결과가 기록되어 있지 않다. `/api/health` 성공과 `grafana` service running으로 확인한다.
- datasource UID 충돌 처리와 `grafana-db-provision` 실행(9, 11단계): 승인이 필요한 변경이며 실행 결과가 기록되어 있지 않다. 승인 상태와 job exit code, 대상 dashboard의 실제 조회 성공으로 확인한다.
- Planned isolated restore rehearsal: 상태가 "계획됨, 미실행"이며 NOT_RUN이다. Grafana SQLite restore 성공 사례는 주장하지 않는다. 격리 환경에서 migration, users, dashboards, alerts, OAuth가 검증되어야 한다.
- OAuth role mapping 동작: `/admins`, `/editors`, `/viewers` 매핑과 strict mapping 거부는 로그인 시 수동으로 관찰해야 한다.
- Datasource health: Tempo와 Alertmanager는 proxy API(`/api/echo`, `/api/v2/status`) 응답으로 별도 확인해야 한다.

#### Escalation

##### Next Owner

verification이 실패하거나, secret exposure risk가 보이거나, role mapping/secret/datasource/provider/route 정책 변경이 필요하거나, 관찰된 상태가 예상 절차와 다르면 repository owner @buenhyden에게 escalation한다. 캡처한 evidence, 시도한 step, 현재 rollback/recovery 상태를 함께 제공한다.

##### Recovery or Forward Repair

- Git-managed provisioning YAML, dashboard JSON, Compose env/secret reference 또는 datasource endpoint change가 원인이면 직전 Git diff 단위로 되돌리고 Grafana를 재시작한다.
- Runtime restart는 `obs` profile compose 명령만 사용한다.
- Role mapping, secret rotation, datasource UID migration, dashboard provider lock, protected middleware 또는 image version change는 이 런북의 안전 롤백 범위를 벗어난다.

이 Runbook의 검증과 동일 bind-mounted provisioning·dashboard 파일 복원 후 재시작만 해당 분기에서 사용한다. Compose·image·secret bind 복원은 restart로 반영되지 않으므로 위의 RUN-0086/RUN-0085 승인된 재생성 경계로 넘긴다. Role mapping, secret rotation, datasource identity migration, dashboard provider lock, protected middleware 또는 image version 변경은 검증된 안전 복구 절차가 아니므로 Escalation으로 이동한다.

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
