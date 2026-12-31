---
title: "LAB Promotion Policy"
version: "1.4.9"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: "operations"
artifact_id: "POL-0107"
parent_ids:
- "REQ-0014"
created: "2026-11-05"
next_review_at: "2027-05-13"
---

# LAB Promotion Policy

## Purpose and Scope

### Objective

이 정책은 `labs/` 아래 LAB을 `infra/`로 승격할 때 지켜야 하는 구조, 승격 manifest, secret,
목적지와 readiness 통제를 정한다. 승격 계약의 현재 운영 통제는 이 정책이 소유한다. 실행 절차는
[RUN-0107](../../03.runbooks/15.labs/0107-lab-promotion.md)이 소유한다.

#### Authority

- Contract: 이 정책(POL-0107).
- Implementation: `scripts/operations/lab.py`의 `check`, `readiness`, `budget`,
  `PROMOTION_RESERVE`, `PROMOTION_EXTERNAL_ALLOWANCE`; `infra/common-optimizations.yml`의
  resource template.
- Artifact: `POL-0107`; parent: `REQ-0014`.

### Applies To

HOME과 LAB의 구분, tier의 구성(`POL-0107-R74`~`R77`)은 root Compose와 `labs/` 전체에, 승격 규칙은
추적된 `labs/*/promotion.yaml`이 등록하는 각 LAB에 적용한다. 실제 승격은 별도 Task가 소유하며 해당 대상에 대한 owner 승인과 운영 window가 필요하다.

#### Exclusions

컨테이너 기동·정지·재생성, live data 이동과 OpenBao KV 변경은 이 정책의 승인 범위가 아니다.

## Rules

### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0107-R1 | LAB 구성 시 | 필수: 모든 LAB은 `infra/<tier>/<service>/`와 같은 모양의 폴더 하나 `labs/<name>/`이다 | `python3 scripts/operations/lab.py check <name>` / `tests/validation/test_lab_layout.py` | none |
| POL-0107-R2 | LAB 구성 시 | 필수: 폴더에 `docker-compose.yml`, infra 서비스 문서 기준을 따르는 `README.md`, `promotion.yaml`과 LAB이 쓰는 build source/mount 설정/helper/Grafana 대시보드를 둔다 | `python3 scripts/operations/lab.py check <name>` / `tests/validation/test_lab_layout.py` | none |
| POL-0107-R3 | LAB 구성 시 | 필수: `labs/` root에는 `labs/README.md`와 공유 `labs/.env.example`만 둔다 | `python3 scripts/operations/lab.py check <name>` / `tests/validation/test_lab_layout.py` | none |
| POL-0107-R4 | LAB 구성 시 | 필수: `hy-home-lab-`로 시작하는 자신의 Compose project, LAB network, `LAB_*` endpoint 입력, `LAB_DATA_DIR` 아래 데이터와 `lab.py check`의 격리를 유지한다 | `python3 scripts/operations/lab.py check <name>` / `tests/validation/test_lab_isolation.py` | none |
| POL-0107-R5 | 승격 선언 시 | 필수: `labs/<name>/promotion.yaml`로 LAB이 어디로 어떻게 승격될지 선언한다 | `python3 scripts/operations/lab.py check <name>` | none |
| POL-0107-R6 | manifest 작성 시 | 필수: `kind`는 `add`/`replace-same`/`replace-substitute`/`undecided` 중 하나다 | `python3 scripts/operations/lab.py check <name>` | none |
| POL-0107-R7 | `kind`가 `undecided`일 때 | 필수: `target`을 두지 않는다(readiness 검사가 거부) | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R8 | manifest 작성 시 | 필수: `target`에 목적지 폴더 `infra/<tier>/<service>/`와 합류할 `POL-0078` profile을 선언한다 | `python3 scripts/operations/lab.py check <name>`(`infra/<tier>/` 밖의 `target` 보고) | none |
| POL-0107-R9 | 두 대체 kind일 때 | 필수: `replaces`에 은퇴하는 HOME 서비스, 그 Compose 경로와 소비자를 선언한다 | none | none |
| POL-0107-R10 | manifest 작성 시 | 필수: `integrations`에 필요한 infra 연동(gateway route, OIDC client, DB role과 provisioning, observability scrape/log, OpenBao secret 전달, 공유 network)과 그 infra 소유자를 선언한다 | none | none |
| POL-0107-R11 | manifest 작성 시 | 필수: `secrets`에 LAB secret 사본마다 catalog 행과 infra 목적지 경로를 선언한다 | `python3 scripts/operations/lab.py check <name>`(catalog 행이 없는 secret 보고) | none |
| POL-0107-R12 | manifest 작성 시 | 필수: `documents`에 Guide와 Runbook의 현재 `15.labs` 경로와 목적지 `docs/05.operations` 역할 폴더를 선언한다 | none | none |
| POL-0107-R13 | manifest 작성 시 | 필수: `resources`에 서비스별 선언 limit(`cpus`, `memory_mib`)과 reservation(`reservations.cpus`, `reservations.memory_mib`), 데이터/image에 필요한 disk를 선언한다 | `python3 scripts/operations/lab.py check <name>`(렌더링된 limit 또는 reservation과 다른 `resources` 보고) | none |
| POL-0107-R14 | Compose가 표현하지 못하는 요구가 있을 때 | 허용: 선택 `host`에 최소 Docker/Compose 버전과 kernel 기능을 선언 | none | none |
| POL-0107-R15 | LAB 단계 | 필수: 모든 secret 파일은 `secrets/labs/<name>/` 아래 LAB 사본이다 | `python3 scripts/operations/lab.py check <name>` | none |
| POL-0107-R16 | LAB secret 사본마다 | 필수: catalog 행(`LAB-*`, scope `lab`)과 공개 registry placeholder 행을 따로 갖는다 | `python3 scripts/operations/lab.py check <name>`(catalog 행이 없는 secret 보고) | none |
| POL-0107-R17 | 항상 | 금지: LAB의 HOME secret 경로 읽기 | none | none |
| POL-0107-R18 | HOME도 쓰는 값(예 SMTP)일 때 | 필수: HOME 값을 LAB 위치로 복사한다 | none | none |
| POL-0107-R19 | LAB만 쓰는 값일 때 | 필수: LAB 위치로 옮긴다 | none | none |
| POL-0107-R20 | secret 파일 복사/이동 시 | 필수: owner가 한다 | 수동 | none |
| POL-0107-R21 | 승격 시 | 금지: LAB secret 값 승격 | none | none |
| POL-0107-R22 | 승격 시 | 필수: 승격된 서비스는 manifest의 목적지 경로에서 infra secret을 받는다(새 값, 또는 대체 승격이면 secret 정책에 따라 rotate한 기존 HOME secret) | none | none |
| POL-0107-R23 | 승격 시 | 필수: 각 LAB 사본과 그 catalog 행을 은퇴시키고 registry도 따라간다 | none | none |
| POL-0107-R24 | 승격 시 | 필수: 목적지마다 새 `root` catalog 행을 만들거나 기존 행에 새 소비자를 더한다 | none | none |
| POL-0107-R25 | 공개 registry 편집 시 | 필수: `secrets/SENSITIVE_ENV_VARS.md.example`은 catalog와 일치하도록 owner가 손으로 편집한다(생성 파일 아님) | 수동 | none |
| POL-0107-R26 | 공개 registry 편집 시 | 필수: agent는 placeholder 편집안만 준비한다 | 수동 | none |
| POL-0107-R27 | 항상 | 금지: 어떤 LAB도 Docker socket을 bind | `python3 scripts/operations/lab.py check <name>`(`/var/run/docker.sock`과 다른 이름의 `.sock` source를 읽기 전용 여부와 무관하게 거부) | none |
| POL-0107-R28 | 승격 시 | 필수: `labs/<name>/docker-compose.yml`은 root가 include하는 `infra/<tier>/<service>/docker-compose.yml`로 가고 LAB 전용 입력은 infra 연동으로 바꾼다 | none | none |
| POL-0107-R29 | 승격 시 | 필수: `labs/<name>/README.md`는 목적지 폴더의 서비스 README로 간다 | none | none |
| POL-0107-R30 | 승격 시 | 필수: `labs/<name>/` 자산은 같은 상대 경로로 목적지 폴더에 간다 | none | none |
| POL-0107-R31 | 승격 시 | 필수: `15.labs`의 Guide와 Runbook은 목적지 역할 폴더로 가며 artifact 식별자와 생성일을 유지한다 | none | none |
| POL-0107-R32 | 승격 시 | 필수: `secrets/labs/<name>/*`는 은퇴하고 서비스는 manifest가 지정한 infra secret을 쓴다 | none | none |
| POL-0107-R33 | 승격 시 | 필수: `promotion.yaml`은 삭제하고 그 사실을 승격 Task에 기록한다 | none | 승격 Task 기록 |
| POL-0107-R34 | 목적지 tier 선택 시 | 필수: tier는 서비스 기능을 따른다 | none | none |
| POL-0107-R35 | 운영 문서 배치 시 | 허용: 운영 문서는 서비스 domain을 따르며 tier 번호와 같을 필요가 없다 | none | none |
| POL-0107-R36 | 승격 후 | 금지: 파일, 문서, secret, catalog 행의 LAB 사본 잔존 | none | none |
| POL-0107-R37 | 승격 전 | 필수: `lab.py readiness <name>`으로 fail-closed 보고서를 만들고 측정하지 못한 값은 `NOT_RUN`(통과 아님)으로 둔다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R38 | 승격 시 | 필수: 다섯 기준이 모두 `PASS`일 때만 승격한다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R39 | manifest 경로 작성 시 | 필수: `documents.*`, `integrations[].owner`, `replaces[].compose_path`, `target.folder`는 repository 안의 상대 경로다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R40 | manifest 경로 작성 시 | 금지: 절대 경로와 `..` 탈출 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R41 | 서비스 은퇴 시 | 필수: `replace-same`과 `replace-substitute`만 서비스를 은퇴시킨다 | none | none |
| POL-0107-R42 | 서비스 은퇴 시 | 필수: 은퇴 서비스는 root `docker-compose.yml`이 include하는 `compose_path`에 선언되어 root render에 나타나야 하며 아니면 composition이 실패하고 아무것도 은퇴하지 않는다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R43 | 이미 있는 목적지 폴더일 때 | 필수: 은퇴 서비스가 독점할 때만 대체로 인정한다(은퇴 서비스가 폴더를 점유, 유지되는 서비스의 build/bind source가 폴더 안에 없음, 그 아래 `*compose*.y*ml`이 선언한 모든 서비스가 은퇴) | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R44 | 목적지 폴더 아래 Compose 파일을 읽을 수 없거나 symlink 디렉터리가 있거나 폴더가 repository 밖으로 풀릴 때 | 필수: 실패로 판정한다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R45 | composition 시 | 필수: port와 container 이름은 유지되는 서비스가 선언하지 않을 때만 뺀다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R46 | composition 시 | 금지: network와 데이터 경로 제외 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R47 | resources 판정 시 | 필수: limit이 아니라 선언 reservation으로 판정한다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R48 | resources 판정 시 | 필수: 실행 중 container의 `com.docker.compose.project`/`com.docker.compose.service` label로 root 또는 실행 중 LAB render의 서비스를 찾아 reservation을 더하고, 후보 render의 reservation과 외부 workload allowance를 한 번 더하며, 실행 중인 은퇴 서비스를 뺀다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R49 | resources 판정 시 | 필수: 그 합이 측정된 host 용량에서 reserve를 뺀 예산 안에 있어야 한다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R50 | 알려진 project 밖의 container(k3d 등)일 때 | 필수: 개수와 관계없이 allowance로만 센다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R51 | render가 없는 실행 중 LAB project, render에 없는 서비스, reservation 또는 limit이 없는 서비스(후보 서비스 포함)일 때 | 필수: 합할 수 없어 `NOT_RUN`으로 판정한다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R52 | reservation이 limit보다 클 때 | 필수: `FAIL`로 판정한다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R53 | 알려진 합이 이미 예산을 넘을 때 | 필수: `NOT_RUN`이 있어도 `FAIL`로 판정한다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R54 | manifest 검증 시 | 필수: 0이거나 빠진 limit과 render와 다른 reservation을 거부한다 | `python3 scripts/operations/lab.py check <name>`(렌더링된 limit 또는 reservation과 다른 `resources` 보고) / `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R55 | disk 판정 시 | 필수: 데이터 root와 Docker data root의 여유에서 전체의 reserve 비율을 뺀 값이 `disk_gib`를 덮어야 한다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R56 | Owner 확인 항목 보고 시 | 필수: 세 하위 검사를 `OWNER_JUDGMENT`로 보이고 `owner_checks`에 나열한다(측정값도 차단도 아님) | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R57 | 기준/전체 결과 보고 시 | 필수: 기준과 전체 결과는 `PASS`/`FAIL`/`NOT_RUN`만 갖고 측정된 기준이 모두 `PASS`여야 `PASS`다 | `python3 scripts/operations/lab.py readiness <name>` | none |
| POL-0107-R58 | 항상 | 필수: 공유 resource template과 limit을 직접 쓰는 모든 HOME/LAB 서비스는 `deploy.resources.reservations.cpus`와 `.memory`를 선언한다 | none | none |
| POL-0107-R59 | 항상 | 필수: limit은 기존 short form(`cpus`, `mem_limit`)을 유지한다 | none | none |
| POL-0107-R60 | 자체 `deploy` 블록(GPU device 등)이 있는 서비스일 때 | 필수: 기존 key를 지우지 않고 reservation을 합친다 | none | none |
| POL-0107-R61 | reservation 크기 산정 시 | 필수: 실행 중 구성원의 `docker stats --no-stream` 표본 세 개 이상에서 구성원별 최대값을 잡는다 | none | none |
| POL-0107-R62 | reservation 크기 산정 시 | 필수: anchor 안에서 가장 큰 값에 1.5를 곱해 CPU는 0.05, memory는 32 MiB 단위로 올린다 | none | none |
| POL-0107-R63 | reservation 크기 산정 시 | 필수: 결과는 limit을 넘지 않는다 | `test_shared_templates_declare_reservations`(공유 template의 reservation이 limit 이하인지 검증) | none |
| POL-0107-R64 | reservation 크기 산정 시 | 필수: 측정값의 하한은 0.05 CPU와 32 MiB다 | none | none |
| POL-0107-R65 | 측정하지 않은 reservation일 때 | 필수: limit과 같게 둔다 | none | none |
| POL-0107-R66 | 재측정 시 | 필수: reservation을 낮춘다 | none | none |
| POL-0107-R67 | LAB reservation 측정 시 | 필수: 승인된 LAB lease 실행(`lab.py run`)에서 측정할 때까지 limit과 같게 둔다 | none | none |
| POL-0107-R68 | 승격 Task 시 | 필수: 각 승격 Task가 owner의 판단(Tier/Linux/Composition)을 checklist로 기록한다 | 수동 | none |
| POL-0107-R69 | 항상 | 필수: host reserve 표(CPUs 2, Memory MiB 4096, Disk percent 10)와 `lab.py`의 `PROMOTION_RESERVE`를 같게 둔다 | `tests/validation/test_lab_controller.py`의 `test_reserve_matches_policy` | none |
| POL-0107-R70 | 항상 | 필수: external-workload allowance 표(Allowance CPUs 2, Allowance MiB 6144)와 `lab.py`의 `PROMOTION_EXTERNAL_ALLOWANCE`를 같게 둔다 | `tests/validation/test_lab_controller.py`의 `test_allowance_matches_policy` | none |
| POL-0107-R71 | 항상 | 필수: LAB은 상시 구동 대상이 아니며 필요할 때 lease로만 띄우고 끝나면 내린다 | `python3 scripts/operations/lab.py reap` | none |
| POL-0107-R72 | LAB 테스트·QA 시 | 필수: LAB의 테스트와 QA는 그 LAB의 목적(실험·검증 대상) 범위로 한정하며 HOME 수준의 완비를 요구하지 않는다 | none | none |
| POL-0107-R73 | 승격 시 | 필수: HOME 수준의 테스트·QA 완비는 `infra/`로 옮겨 HOME이 될 때 승격 Task가 갖춘다; 상시 구동 준비는 `infra/`의 HOME에만 요구한다 | none | 승격 Task 기록 |
| POL-0107-R74 | 항상 | 필수: HOME은 루트 `docker-compose.yml`의 `include`가 가리키는 서비스뿐이며 tier는 서비스를 기능에 따라 소유한다. tier 번호는 시작 순서나 격리 보장이 아니다 | none | none |
| POL-0107-R75 | LAB profile 이름을 정할 때 | 허용: LAB 전용 profile이면 `lab-` 접두사를 붙이지 않아도 된다 | none | none |
| POL-0107-R76 | HOME 서비스 추가 또는 HOME·LAB 이동 시 | 필수: 새 HOME 서비스의 hardening 검사를 그 tier에 추가하고, LAB 검사는 `labs/` source를 대상으로 하며, 서비스를 옮기면 검사를 같은 변경에서 옮긴다 | none | none |
| POL-0107-R77 | package의 tier 이동 시 | 금지: tier 이동을 새 runtime, profile, 인증 예외, 배포 권한의 근거로 삼는다 | none | none |

#### Standard layout

- 모든 LAB은 폴더 하나 `labs/<name>/`이며 `infra/<tier>/<service>/`와 같은 모양을 갖는다.
- 폴더에는 진입점 `docker-compose.yml`, [infra 서비스 문서 기준](../../../../infra/README.md)을
  따르는 `README.md`, 승격 manifest `promotion.yaml`과 LAB이 쓰는 build source, mount 설정,
  helper, Grafana 대시보드가 함께 있다.
- `labs/` root에는 [labs/README.md](../../../../labs/README.md)와 공유 `labs/.env.example`만 둔다.
- LAB은 `hy-home-lab-`로 시작하는 자신의 Compose project(예: `hy-home-lab-kafka`,
  `hy-home-lab-opensearch`), LAB network, `LAB_*` endpoint 입력,
  `LAB_DATA_DIR` 아래 데이터와 `lab.py check`의 격리를 유지한다.

#### Operating scope and QA

- LAB은 상시 구동하지 않는다. 필요할 때 lease로 띄우고, 만료된 lease는 `lab.py reap`이 내린다.
- LAB의 테스트와 QA는 그 LAB의 목적에 맞춘다. 격리·layout·manifest 검사는 유지하되, HOME과
  같은 수준의 테스트·QA 완비나 상시 구동 준비를 LAB에 요구하지 않는다. 실제 LAB 기동이 없는
  것은 결함이 아니다.
- HOME 수준의 테스트·QA는 LAB을 `infra/`로 옮겨 HOME이 될 때 승격 Task가 완비한다. 상시
  구동할 수 있도록 준비되어야 하는 것은 `infra/`의 HOME뿐이다.

#### HOME and LAB membership

- HOME은 루트 `docker-compose.yml`의 `include`가 가리키는 서비스뿐이다. tier 번호는 이름 공간이며
  시작 순서나 격리 보장이 아니다. LAB은 루트에 include하지 않고 LAB 전용 profile과
  `${LAB_DATA_DIR}`를 쓴다.
- 현재 LAB은 `labs/` 아래 cassandra, couchdb, dbt, jupyterlab, kafka-cluster(Kafka Connect와
  Schema Registry 포함), lakehouse, locust, mongodb, neo4j, open-notebook, open-webui, opensearch-cluster, pact-broker,
  postgresql-ha, sonarqube, stalwart, superset, terrakube, valkey-cluster, wiremock이다.
- HOME의 Kafka는 단일 broker KRaft(`kafka-1`, `kafka-init`, `kafka-exporter`, `kafbat-ui`)뿐이며 multi-broker와
  Connect는 LAB 경계다. 메일은 HOME Mailpit이 SMTP trap이고 Stalwart는 LAB이며 production mail
  서비스는 선정되지 않았다. 부하 도구는 HOME k6가 기본이고 Locust는 LAB이다. analytics 엔진은
  HOME 구성원이 없고 모두 LAB이다.
- HOME 공용 메시징 broker는 Kafka뿐이며 RabbitMQ는 공용 broker로 도입되지 않았다(Firecrawl
  내부 의존성은 별개다). HOME `kafbat-ui`는 고정된 image digest와 자체 Keycloak OAuth2 로그인을
  쓴다. `labs/kafka-cluster`의 `kind`는 `replace-same`(목적지 `infra/05-messaging/kafka/`)이지만
  multi-broker 승격은 별도 승격 Task와 owner 승인이 필요하며, DLQ나 HA처럼 승인되지 않은
  추가 기능은 현재 완료 의무가 아니다. Kafka CDC(Connect, Schema Registry)는 이 LAB에만 있다.
- analytics LAB(`lakehouse`, `superset`, `dbt`, `jupyterlab`)은 모두 `kind: undecided`이며 승격되지
  않았다. 각 LAB의 자체 Compose project는 project와 network 이름을 분리할 뿐 같은 호스트의
  장애를 격리하지 않는다. Great Expectations의 데이터 품질 검사는 `11-quality`의 소프트웨어 QA를
  대신하지 않는다. LAB에 이미 구축된 제품 기능은 승격 여부와 무관하게 유지하며, LAB에 추가
  full-stack 실행을 요구하지 않는다.
- Airflow `flower`는 HOME `infra/07-workflow/airflow/`에 남되 opt-in profile `airflow-flower`로만
  선택된다. ComfyUI는 HOME에서 퇴역했고 LAB 이동 대상이 아니다. HOME `08-ai/ollama`는
  `ollama-exporter`만 선언한다.
- open-notebook(전용 SurrealDB 포함)은 2026-12-05 LAB으로 옮겼고 HOME 단일 opensearch는 같은 날
  퇴역했다. neo4j, wiremock, pact-broker는 2026-12-26 각각 독립 LAB(`labs/neo4j`, `labs/wiremock`, `labs/pact-broker`)으로 모두 이전 완료했다. 구현은 이 상태를 기준으로 한다. 이 정책은
  예정된 이동을 실행하라는 지시가 아니며, 각 이동은 별도 변경과 승인으로 한다.
- LAB으로 옮긴 서비스의 HOME 잔존 컨테이너, volume, 데이터, 계정, DNS 항목은 소유자가 처분을
  결정할 때까지 남겨 두며(hold), 그 조회와 삭제는 정확한 대상을 지정한 별도 승인 runtime
  작업이다. open-notebook과 퇴역한 HOME opensearch의 HOME 데이터, open-webui와 terrakube의 HOME
  잔존 자원이 여기에 해당하며 처분 절차는 각 서비스 runbook
  ([RUN-0073](../../03.runbooks/15.labs/0073-open-notebook.md),
  [RUN-0057](../../03.runbooks/15.labs/0057-open-webui.md),
  [RUN-0069](../../03.runbooks/15.labs/0069-terrakube.md),
  [RUN-0033](../../03.runbooks/15.labs/0033-neo4j.md))이 소유한다.
- 서비스를 HOME과 LAB 사이에서 옮기면 그 hardening 검사도 같은 변경에서 함께 옮긴다.

#### HOME과 LAB을 root include로 나눈 이유

HOME에는 매일 도는 서비스만 두어 보안과 운영의 면을 작게 유지한다. 실험적이거나 cluster이거나
무거운 서비스는 HOME을 우연히 바꾸지 못하는 자리가 필요하다. root include에 남은 정지·미생성
서비스는 쓰이지 않으면서 공격면, hardening 검사, secret catalog, update ledger를 넓힌다. 소유자
`@buenhyden`이 2026-11-09부터 적용한 결정이다.

| 선택 | 결과 | 이유 |
| --- | --- | --- |
| HOME은 root include, LAB은 `labs/<name>/`, 승격은 이 정책 | 채택 | HOME의 면이 root include 목록 하나이고 실험이 HOME data와 profile에 우연히 닿지 않는다. 대신 analytics·cluster workload는 LAB 기동이나 승격이 먼저 필요하고, 이동 하나가 여러 표면을 고친다 |
| 무겁거나 대안인 서비스를 HOME tier 안의 opt-in profile로 유지 | 거절 | profile은 root project, data root, network를 공유해 실험이 HOME을 바꿀 수 있다 |
| 쓰지 않는 standalone 서비스를 바로 삭제 | 거절 | 소유자는 LAB으로 남겨 두기를 원했다 |
| job 도구를 포함해 정지한 서비스를 모두 이동 | 거절 | `opentofu`, `renovate`, `conftest`, `k6`, `restic`은 유휴 서비스가 아니라 job이고, provisioner는 HOME 서비스의 sidecar다 |

다시 볼 때: profile만으로 project, data root, network까지 분리할 수 있게 될 때.

#### tier를 기능 기준으로 둔 이유

이전 구성은 Tooling에 플랫폼 운영과 소프트웨어 검증을, Communication에 실제 메일과 시험용 캡처를
섞었고, Laboratory는 서로 무관한 관리·연구 기능을 켜는 방식으로 묶었다. 소유자 `@buenhyden`이
2026-10-01에 승인한 결정이다. 지금의 tier 구성원은 루트 include가 정한다(`POL-0107-R74`).
tier 이름을 바꾸거나 없애면 `tests/validation/test_infra_tier_layout.py`가 실패한다.

| 선택 | 결과 | 이유 |
| --- | --- | --- |
| Quality tier를 두고 package를 기능 tier로 이동 | 채택 | 소유자가 승인했다. 다른 안과 비교한 이유는 기록에 없다 |
| 디렉터리를 유지하고 navigation만 정리 | 거절 | 섞인 소유가 그대로 남는다 |
| 일부 package만 기존 tier로 이동 | 거절 | 이유는 기록에 없다 |

다시 볼 때: 한 tier의 기능에 맞지 않는 package가 생길 때.

#### Promotion manifest

`labs/<name>/promotion.yaml`은 LAB이 어디로, 어떻게 승격될지 선언한다.
`python3 scripts/operations/lab.py check`가 이를 검증한다.

| Field | 내용 |
| --- | --- |
| `kind` | `add`, `replace-same`, `replace-substitute`, 또는 목적지가 아직 없는 `undecided`. `undecided`는 `target`이 없고 readiness 검사가 거부한다 |
| `target` | 목적지 폴더 `infra/<tier>/<service>/`와 합류할 POL-0078 profile |
| `replaces` | 두 대체 kind에서 은퇴하는 HOME 서비스, 그 Compose 경로와 소비자 |
| `integrations` | 필요한 `infra` 연동(gateway route, OIDC client, DB role과 provisioning, observability scrape·log, OpenBao secret 전달, 공유 network)과 그 `infra` 소유자 |
| `secrets` | LAB secret 사본마다 catalog 행과 `infra` 목적지 경로 |
| `documents` | Guide와 Runbook의 현재 `15.labs` 경로와 목적지 `docs/05.operations` 역할 폴더 |
| `resources` | 서비스별 선언 CPU·memory limit(`cpus`, `memory_mib`)과 reservation(`reservations.cpus`, `reservations.memory_mib`), 데이터·image에 필요한 disk |
| `host` (선택) | Compose가 표현하지 못하는 최소 Docker·Compose 버전과 kernel 기능 |

`lab.py check`는 알 수 없는 `kind`, `infra/<tier>/` 밖의 `target`, catalog 행이 없는 secret,
렌더링된 limit 또는 reservation과 다른 `resources`를 문제로 보고한다.

#### Secrets

- LAB 단계의 모든 secret 파일은 `secrets/labs/<name>/` 아래 LAB 사본이다. 사본마다 catalog 행
  (`LAB-*`, scope `lab`)과 공개 registry placeholder 행을 따로 갖는다.
- LAB은 HOME secret 경로를 읽지 않는다. HOME도 쓰는 값(예: SMTP)은 HOME 값을 LAB 위치로
  복사하고, LAB만 쓰는 값은 LAB 위치로 옮긴다. 파일 복사와 이동은 owner가 한다.
- 승격 때 LAB secret 값은 승격하지 않는다. 승격된 서비스는 manifest의 목적지 경로에서 `infra`
  secret을 받는다. 새 값이거나, 대체 승격이면 secret 정책에 따라 rotate한 기존 HOME secret이다.
- 승격 때 각 LAB 사본과 그 catalog 행을 은퇴시키고 registry도 따라간다. 목적지마다 새 `root`
  catalog 행을 만들거나 기존 행에 새 소비자를 더한다.
- 공개 registry `secrets/SENSITIVE_ENV_VARS.md.example`은 생성 파일이 아니다. catalog와
  일치해야 하므로 owner가 손으로 편집한다. agent는 placeholder 편집안만 준비한다.

#### Docker socket

어떤 LAB도 Docker socket을 bind하지 않는다. `lab.py check`는 `/var/run/docker.sock`과 다른 이름의
`.sock` source를 읽기 전용 여부와 무관하게 모두 거부한다. 유일한 예외였던 supabase `vector`는
2026-11-06 owner 결정으로 supabase LAB과 함께 제거되었다.

#### Destination rules

| LAB source | 승격 목적지 |
| --- | --- |
| `labs/<name>/docker-compose.yml` | root가 include하는 `infra/<tier>/<service>/docker-compose.yml`; LAB 전용 입력은 `infra` 연동으로 바꾼다 |
| `labs/<name>/README.md` | 목적지 폴더의 서비스 README |
| `labs/<name>/` 자산 | 같은 상대 경로로 목적지 폴더 |
| `15.labs`의 Guide와 Runbook | 목적지 역할 폴더; artifact 식별자와 생성일을 유지한다 |
| `secrets/labs/<name>/*` | 은퇴; 서비스는 manifest가 지정한 `infra` secret을 쓴다 |
| `promotion.yaml` | 삭제; 그 사실은 승격 Task에 기록한다 |

tier는 서비스 기능을 따른다. 운영 문서는 서비스 domain을 따르며 tier 번호와 같을 필요가 없다.
파일, 문서, secret, catalog 행의 LAB 사본은 하나도 남기지 않는다.

#### Readiness rules

승격 전 `lab.py readiness <name>`은 fail-closed 보고서를 만든다. 측정하지 못한 값은
`NOT_RUN`이며 통과가 아니다. 다섯 기준이 모두 `PASS`일 때만 승격할 수 있다.

- **Manifest 경로.** `documents.*`, `integrations[].owner`, `replaces[].compose_path`,
  `target.folder`는 repository 안의 상대 경로여야 한다. 절대 경로와 `..` 탈출은 거부한다.
- **은퇴 서비스.** `replace-same`과 `replace-substitute`만 서비스를 은퇴시킨다. 은퇴 서비스는
  root `docker-compose.yml`이 include하는 `compose_path`에 선언되어 있고 root render에 나타나야
  한다. 아니면 composition이 실패하고 아무것도 은퇴하지 않는다.
- **Tier.** 이미 있는 목적지 폴더는 은퇴 서비스가 독점할 때만 대체로 인정한다. 은퇴 서비스가
  그 폴더를 점유하고, 유지되는 서비스의 build·bind source가 그 안에 없으며, 그 아래
  `*compose*.y*ml` 파일이 선언한 모든 서비스가 은퇴해야 한다. 그 아래 Compose 파일을 읽을 수
  없거나, symlink 디렉터리가 있거나, 폴더가 repository 밖으로 풀리면 실패한다.
- **Composition.** port와 container 이름은 유지되는 서비스가 선언하지 않을 때만 뺀다. network와
  데이터 경로는 빼지 않는다.
- **Resources.** 판정 대상은 limit이 아니라 선언 reservation이다. 실행 중 container마다
  `com.docker.compose.project`와 `com.docker.compose.service` label로 root 또는 실행 중 LAB
  render의 서비스를 찾아 그 reservation을 더한다. 여기에 후보 render의 reservation과 아래
  외부 workload allowance를 한 번 더하고, 실행 중인 은퇴 서비스를 뺀다. 그 합이 측정된 host
  용량에서 아래 reserve를 뺀 예산 안에 있어야 한다. 알려진 project 밖의 container(k3d 등)는
  개수와 관계없이 allowance로만 센다. render가 없는 실행 중 LAB project, render에 없는 서비스,
  reservation이 없는 서비스, limit이 없는 서비스는 합할 수 없어 `NOT_RUN`이다. 후보 서비스도
  같다. reservation이 limit보다 크면 `FAIL`이고, 알려진 합이 이미 예산을 넘으면 `NOT_RUN`이
  있어도 `FAIL`이다. manifest는 0이거나 빠진 limit과 render와 다른 reservation을 거부한다.
  disk는 데이터 root와 Docker data root의 여유에서 전체의 reserve 비율을 뺀 값이
  `disk_gib`를 덮어야 한다.
- **Owner 확인 항목.** 아래 Owner check items의 세 하위 검사는 측정값도 차단도 아니다.
  보고서는 이를 `OWNER_JUDGMENT`로 보이고 `owner_checks`에 나열한다. 기준과 전체 결과는
  `PASS`, `FAIL`, `NOT_RUN`만 갖고, 측정된 기준이 모두 `PASS`여야 `PASS`다.

#### Reservation rule

- 공유 resource template(`infra/common-optimizations.yml`의 `x-resource-*` anchor와 limit을
  직접 쓰는 template)과, limit을 직접 쓰는 모든 HOME·LAB 서비스는
  `deploy.resources.reservations.cpus`와 `.memory`를 선언한다. limit은 기존 short form
  (`cpus`, `mem_limit`)을 유지한다. 자체 `deploy` 블록(GPU device 등)이 있는 서비스는 기존
  key를 지우지 않고 reservation을 합친다.
- 크기는 실행 중 구성원의 `docker stats --no-stream` 표본 세 개 이상에서 구성원별 최대값을
  잡고, anchor 안에서 가장 큰 값에 1.5를 곱해 CPU는 0.05, memory는 32 MiB 단위로 올린다.
  결과는 limit을 넘지 않고, 측정값의 하한은 0.05 CPU와 32 MiB다.
- 측정하지 않은 reservation은 limit과 같다. 재측정하면 낮아진다. LAB은 상시 실행하지
  않으므로 승인된 LAB lease 실행(`lab.py run`)에서 측정할 때까지 limit과 같다.
- Docker는 CPU reservation을 강제하지 않는다. 선언된 예산일 뿐이다. memory reservation은 soft
  limit이다. HOME 서비스는 owner window에서 재생성될 때 새 reservation을 받는다.
- 표본과 결과는 P17 전환 전에 퇴역한 Spec Task가
  Measurements로 기록했다.

#### Owner check items

`lab.py readiness`가 측정하지 않는 이 정책의 승격 readiness 하위 검사다. 보고서 값은 `OWNER_JUDGMENT`이고
기준 결과를 바꾸지 않는다. 각 승격 Task가 owner의 판단을 checklist로 기록한다.

| 하위 검사 | 보고서 값 |
| --- | --- |
| Tier: 목적지 tier가 서비스 기능에 맞는가 | `tier.values.function_fit` |
| Linux: 서비스에 필요한 group과 file mode | `linux.values.groups_and_file_modes` |
| Composition: profile과 consumer 충돌 | `composition.values.profile_and_consumer_clashes` |

#### Host reserve

OS와 Docker를 위해 남기는 reserve다. 2026-11-05 owner가 승인했고 `lab.py`의
`PROMOTION_RESERVE`가 이 표와 같아야 한다.

| Resource | Reserve |
| --- | --- |
| CPUs | 2 |
| Memory MiB | 4096 |
| Disk percent | 10 |

#### External-workload allowance

HOME과 LAB Compose project 밖의 workload(k3d 등)를 위한 고정 allowance다. 실행 중인 외부
container 수와 관계없이 resource 합에 한 번 더한다. 2026-11-06 k3d container 다섯 개가 약
1.0 CPU와 4.1 GiB를 썼다. `lab.py`의 `PROMOTION_EXTERNAL_ALLOWANCE`가 이 표와 같아야 한다.

| Resource | Allowance |
| --- | --- |
| Allowance CPUs | 2 |
| Allowance MiB | 6144 |

### Exceptions

#### Current HOME resource state

2026-11-06 owner가 limit 대신 reservation으로 판정하기로 결정했다. 같은 날
read-only HOME readiness에서 `valkey-cluster`와 `postgresql-ha`는 tier, composition, linux,
docker가 `PASS`이고 resources가 `FAIL`이었다. 12 CPU host의 예산은 10 CPU와 27924 MiB다.
anchor 하나의 reservation이 가장 높은 구성원 peak를 모두에게 적용하므로, owner 결정으로 peak가
두드러진 서비스가 자체 reservation을 갖는다: `airflow-dag-processor`(2026-12-08부터 1.00 CPU, 512M), `openbao`,
`blog-ingestion`, `dozzle`, `alloy`, `seaweedfs-filer`, `dev-valkey`, `mng-valkey`. anchor는 나머지
구성원의 peak로 낮췄다(`x-resource-db` 0.15 CPU, `x-resource-med` 0.05 CPU와 192M,
`x-resource-low` 0.05 CPU). 2026-11-06 실행 중 HOME reservation 합은 6.8 CPU와 19072 MiB였다.
`valkey-cluster`는 2026-11-06 lease run 측정값(1.15 CPU, 480 MiB)으로 resources `PASS`다(필요
9.8 CPU와 25536 MiB). `postgresql-ha`는 2026-11-06 lease run 측정값을 쓴다(`pg-cluster-init`만 limit). readiness는
다시 실행해야 하며 결과는 `NOT_RUN`이다.
측정은 유휴 표본이므로 승격 전 부하 측정이 필요하다. 이 값은 render에서 오므로 HOME
container를 재생성하지 않아도 같다. resource `FAIL`은 승격 거부다. 예외 owner는 @buenhyden이다.

render가 없는 Compose project(따로 띄운 HOME stack, 외부 Compose stack)의 container는
allowance로 세지 않고 `NOT_RUN`이다. Compose label이 없는 container(k3d 등)만 allowance로
센다(2026-11-06 owner 결정).

#### Approval and Review

reserve, allowance, reservation 값, host 사양, readiness 규칙 또는 LAB 목록이 바뀔 때와 승격
Task를 열기 전마다 검토한다.

## Enforcement

### Mechanisms

- `python3 scripts/operations/lab.py check <name>`가 layout, manifest, secret 경로를 검증한다.
- `tests/validation/test_lab_controller.py`의 `test_reserve_matches_policy`와
  `test_allowance_matches_policy`가 위 reserve·allowance 표와 `PROMOTION_RESERVE`,
  `PROMOTION_EXTERNAL_ALLOWANCE`의 일치를 검증한다. `test_shared_templates_declare_reservations`가
  모든 공유 template의 reservation이 limit 이하인지 검증한다.
- `tests/validation/test_lab_isolation.py`와 `tests/validation/test_lab_layout.py`가 격리와
  layout을 검증한다.

### Limits

아래 규칙은 이름 붙은 검사가 규칙에 연결되어 있지 않거나 owner의 수동 작업에 의존한다.

- promotion manifest: 강제 수단 없음 `POL-0107-R9`~`R10`, `POL-0107-R12`, `POL-0107-R14`
- secret: 수동 검토 `POL-0107-R20`, `POL-0107-R25`~`R26`; 강제 수단 없음 `POL-0107-R17`~`R19`, `POL-0107-R21`~`R24`
- 승격 목적지: 강제 수단 없음 `POL-0107-R28`~`R36`
- readiness: 강제 수단 없음 `POL-0107-R41`
- reservation: 강제 수단 없음 `POL-0107-R58`~`R62`, `POL-0107-R64`~`R67`
- owner 확인 항목: 수동 검토 `POL-0107-R68`
- HOME 구성원과 tier: 강제 수단 없음 `POL-0107-R74`~`R77`
- 운영 범위와 QA: 강제 수단 없음 `POL-0107-R72`; 승격 Task 기록 `POL-0107-R73`
- Owner check items(Tier/Linux/Composition)는 `OWNER_JUDGMENT`로 보고되며 측정값도 차단도 아니고 승격 Task의 owner checklist에 의존한다.
- 측정하지 못한 readiness 값은 `NOT_RUN`이며 통과가 아니다.
- `postgresql-ha`의 resources 판정은 다시 실행하기 전까지 `NOT_RUN`이며 승격 전 부하 측정이 필요하다.
- Docker는 CPU reservation을 강제하지 않고 memory reservation은 soft limit이다.
- secret 파일 복사/이동과 `SENSITIVE_ENV_VARS.md.example` 편집은 owner의 수동 작업이다.

## Ownership

### Owner

이 정책의 소유자는 frontmatter의 `owner`인 `@buenhyden`이다.

### Review Triggers

- [LAB promotion runbook](../../03.runbooks/15.labs/0107-lab-promotion.md)
- [LAB README](../../../../labs/README.md)
- [Domain catalog](../../README.md)
