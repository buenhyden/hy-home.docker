---
title: "Alloy Readiness and Pipeline Recovery Runbook"
version: "2.3.11"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-30"
layer: "operations"
artifact_id: "RUN-0040"
parent_ids:
- "GDE-0040"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Alloy Readiness and Pipeline Recovery Runbook

## Trigger and Scope

### Trigger

이 런북은 Grafana Alloy의 준비 상태 점검, Docker discovery 증거, OTLP 입력 진단, downstream exporter 검증, 재시작과 설정 rollback을 다룬다. 설명은 [GDE-0040](../../01.guides/07.observability/0040-alloy.md)과 [POL-0040](../../02.policies/07.observability/0040-alloy.md)에 두고, 여기서는 실행 가능한 진단, 안전한 restart, evidence 수집, escalation 기준만 둔다.

다음 경우에 사용한다.

- Alloy UI 또는 `/-/healthy` endpoint가 실패할 때.
- Docker 로그, metric, trace가 backend에 도착하지 않을 때.
- OTLP trace client가 `alloy:4317` 또는 `alloy:4318`로 보내지 못할 때. 이 두 port는 trace만 전달하며 여기에 보낸 metric은 오류 없이 버려진다.
- k6 품질 metric(`k6_*`)이 Prometheus에 없을 때. 품질 metric은 `config.home.alloy`의 인증 수신기 `alloy:4319`로만 들어온다.
- 특정 backend exporter에서 connection refused나 timeout이 보일 때.
- 설정 변경 후 component graph, label, exporter 상태 검증이 필요할 때.

### Targets

- Declared parent: [Alloy Usage Guide](../../01.guides/07.observability/0040-alloy.md) (`GDE-0040`)
- Governing authority: [Observability optimization hardening policy](../../02.policies/07.observability/0044-observability-optimization-hardening.md)
- Subject peers: [Guide](../../01.guides/07.observability/0040-alloy.md) (`GDE-0040`), [Policy](../../02.policies/07.observability/0040-alloy.md) (`POL-0040`)

- [Runtime image declarations](../../../../infra/06-observability/docker-compose.yml)
- [Operations index](../../README.md)
- [Usage guide](../../01.guides/07.observability/0040-alloy.md)
- [Operations policy](../../02.policies/07.observability/0040-alloy.md)

## Preflight

### Authority

저장소 root에서 아래의 정확한 service/profile과 기존 container를 선택한다. 변경 전에 승인 대상, source/image, 선행 readiness, 필요한 운영 권한과 부작용 범위를 확인한다. `up`은 dependency/provisioning job을 만들 수 있고 profile은 격리가 아니다. 진단은 기존 container의 `exec`를 쓰고 단순 조회를 위해 client/provisioner를 띄우지 않는다. 재시작은 요청 중단, memory/queue 손실, 부작용 반복을 일으킬 수 있으므로 대상 drain/backup 조건을 먼저 충족한다. `restart`는 바뀐 Compose 설정이나 교체된 secret bind를 불러오지 않는다.

log를 보존하기 전에 payload, credential, header/cookie, private path를 제거하고 명령, 시각, 상태, 제한된 시험 증거만 남긴다.  설정 rollback은 data/schema 복구가 아니다. 전체 기동과 중지는 [cold-start Runbook](../01.common/0098-cold-start-and-reboot.md)의 절차를 쓴다. 공통 절차는 [백업](../10.platform-and-backup/0021-backup-and-restore.md), [image 변경](../10.platform-and-backup/0086-dependency-version-management.md), [시크릿](../04.security-and-secrets/0085-openbao.md), [계정](../03.identity-and-access/0014-keycloak.md), [gateway·인증서](../02.gateway-and-networking/0013-traefik.md)가 소유한다. 대상이 실제 쓰는 자격 증명과 상태에만 적용하며 secret 값은 증거로 요구하지 않는다.

비공개 환경을 출력하지 않고 `ALLOY_CONFIG_FILE`의 선택 이름을 확인한 뒤 해당 tracked 파일과 지원 대안을 읽는다. 아래 예시는 `config.alloy`이며 실제로 `config.home.alloy`를 선택했다면 파일 이름을 바꾼다. reload로 mount/port를 바꿀 수 없고 inode가 바뀐 파일에는 재시작이나 재생성 결정이 필요하다. 상태 경로를 바꾸기 전에 [GDE-0040](../../01.guides/07.observability/0040-alloy.md)의 상태·보안 항목(`--storage.path`, `alloy-data`)을 확인한다.

### Environment

사전 조건은 다음과 같다.

- `alloy` service, `alloy` container, `alloy-data` volume, 읽기 전용 Docker mount 상태를 확인한다.
- 문제를 readiness, Docker discovery/logs, OTLP ingress, downstream exporter, relabel/label drift, config regression 중 하나로 분류한다.
- secret이 담긴 label이나 high-cardinality label을 발견해도 원문 값을 기록하지 않는다.
- `alloy`의 `required: false` backend는 없어도 기동된다. 선택한 설정과 필요한 Loki, Tempo, Pyroscope endpoint를 확인한 뒤 신호별 수신을 검증한다.
- 중지나 재생성 전에 position/state와 로그 유실, 중복 허용 범위를 기록한다. 설정 선택 변경에는 재생성이 필요하며 reload 지원 여부를 임의로 가정하지 않는다.

## Procedure

### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Diagnosis and restart: service 상태, 최근 로그, health signal 캡처 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | Diagnosis and restart: Compose service boundary가 policy와 일치하는지 확인 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 3 | Diagnosis and restart: pipeline config boundary 확인 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 4 | Diagnosis and restart: 의심되는 downstream backend readiness 확인 | 문서에 기록 없음 (health는 delivery 증거가 아님) | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | Diagnosis and restart: OTLP ingress / k6 품질 metric / Hermes 경로의 port binding과 config 읽기 전용 확인 | token 파일은 비어 있지 않고 relay와 Alloy가 `quality_otlp_net`에 있음 | Alloy 재생성은 별도 승인이 필요하므로 중단하고 @buenhyden에게 escalation |
| 6 | Diagnosis and restart: relabel rule과 Compose project filter 확인 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 7 | Diagnosis and restart: config가 정책과 일치하는데 회복되지 않으면 `docker compose --profile obs restart alloy` | Expected Results의 `alloy` running | 중단하고 @buenhyden에게 escalation |
| 8 | Diagnosis and restart: `config.alloy` bind 내용만 바뀐 경우 승인된 정상 revision 파일 복원 후 restart와 로그 확인 | 복원 내용을 기존 컨테이너가 읽음 | Compose 설정·mount·image·secret bind 변경이면 분기를 중단하고 RUN-0086으로 넘김 |
| 9 | Planned isolated recovery rehearsal: image/config digest, component, endpoint, queue/WAL metric 기록 | 문서에 기록 없음 | 격리 구성과 backup 계약 검토 전에는 NOT_RUN으로 유지 |
| 10 | Planned isolated recovery rehearsal: 별도 project/network에 추적 중인 config와 검증된 component state만 복구 | 문서에 기록 없음 | 격리 구성과 backup 계약 검토 전에는 NOT_RUN으로 유지 |
| 11 | Planned isolated recovery rehearsal: config 검증, Alloy 시작, test log/trace/metric 주입과 downstream 검증 | 구성된 각 downstream과 retry/WAL 동작이 검증됨 | 격리 구성과 backup 계약 검토 전에는 NOT_RUN으로 유지 |
| 12 | Planned isolated recovery rehearsal: 불일치 시 격리 collector 중지, log 보존, config/image rollback | 허용한 전송 중 data 손실을 기록함 | 운영 환경 변경 전에 중지하고 손실을 기록 |

#### Diagnosis and restart

1. 현재 service 상태, 최근 로그, route/health signal을 캡처한다.

   ```bash
   docker compose --profile obs ps alloy
   docker logs --tail=200 alloy
   docker exec alloy bash -lc 'exec 3<>/dev/tcp/localhost/12345; printf "HEAD /-/healthy HTTP/1.1\r\nHost: localhost\r\n\r\n" >&3; timeout 2 head -1 <&3'
   ```

2. Compose service boundary가 policy와 일치하는지 확인한다.

   ```bash
   rg -n 'service: template-infra-med|image: grafana/alloy:|container_name: alloy|ALLOY_OTLP_GRPC|ALLOY_OTLP_HTTP|/-/healthy|gateway-standard-chain@file,sso-errors@file,sso-auth@file' infra/06-observability/docker-compose.yml
   rg -n '/var/lib/docker/containers:/var/lib/docker/containers:ro|/var/run/docker.sock:/var/run/docker.sock:ro|alloy-data:/var/lib/alloy:rw' infra/06-observability/docker-compose.yml
   ```

3. Pipeline config boundary를 확인한다.

   ```bash
   rg -n 'discovery.docker|hy-home-infra|loki.source.docker|loki.write|pyroscope.scrape|otelcol.receiver.otlp|otelcol.processor.batch|otelcol.exporter.otlp|pyroscope.write' infra/06-observability/alloy/config/config.alloy infra/06-observability/alloy/config/config.home.alloy
   ```

4. Downstream exporter failure가 의심되면 현재 선택한 backend만 확인한다. Optional dependency가 없어도 collector는 시작할 수 있으며 health는 delivery 증거가 아니다.

   ```bash
   docker exec prometheus wget -qO- http://localhost:9090/-/healthy
   docker exec loki wget -qO- http://127.0.0.1:3100/ready
   docker exec tempo wget --no-verbose --tries=1 --spider http://localhost:3200/ready
   docker exec pyroscope profilecli ready --url=http://localhost:4040
   ```

5. OTLP ingress 장애가 의심되면 Compose port binding과 Alloy config를 확인한다.

   ```bash
   rg -n 'ALLOY_OTLP_GRPC_HOST_PORT|ALLOY_OTLP_HTTP_HOST_PORT|4317|4318' infra/06-observability/docker-compose.yml infra/06-observability/alloy/config/config.alloy
   ```

   k6 품질 metric이 없으면 `config.home.alloy`가 선택되었는지, `alloy`에 secret
   `quality_otlp_token`이 부여되었는지, run별 `metrics-ingress` relay가 같은 token으로
   `alloy:4319`에 보내는지 확인한다. relay와 Alloy는 둘 다 internal network
   `quality_otlp_net`에 있어야 한다. Alloy가 이 network에 없으면 Alloy를 다시 만든다. token 파일이 비어 있으면 Alloy는 요청을 받지 않고
   연결을 끊으므로, HOME Alloy를 다시 만들기 전에 파일이 비어 있지 않은지 확인한다. 값은
   출력하지 않는다.

   ```bash
   rg -n 'quality_otlp_token|4319|otelcol.auth.bearer' infra/06-observability/docker-compose.yml infra/06-observability/alloy/config/config.home.alloy
   test -s secrets/observability/alloy/quality_otlp_token.txt && echo non-empty
   docker network inspect quality_otlp_net --format '{{range .Containers}}{{.Name}} {{end}}'
   ```

   서버 B(native Windows)의 Hermes는 Traefik `hermes-otlp`를 거쳐 보낸다.
   trace·log·metric이 없으면 다음을 확인한다:
   - `config.home.alloy`가 선택되었는지
   - `alloy`에 secret `hermes_otlp_token`이 부여되었는지
   - Traefik 접근 기록에서 `hermes-otlp@file` 요청이 200인지. 401이면 bearer가 틀렸고, 403이면 출발지가
     `HERMES_OTLP_SOURCE_IP`가 아니다.

   Hermes 설정 `monitoring.export.otlp`와 `monitoring.gateway_health_export`는
   `https://hermes-otlp.hy.home.arpa`와 B의 token 파일에서 읽은 bearer header를 쓴다.
   token 파일은 비어 있지 않은지만 확인하고 값은 출력하지 않는다.
   metric은 누적 temporality여야 한다. `service.name`이 `hermes-(agent|gateway|research)`가 아니면 버려진다.
   이 확인은 읽기 전용이며 Alloy 재생성은 별도 승인이 필요하다.

   `config.home.alloy`는 파일 하나를 bind mount한다. 그래서 `git pull`로 파일이 교체되면
   `/-/reload`는 예전 inode의 내용을 다시 읽는다. 바뀐 설정은 승인을 받아 `alloy`를 재생성해야
   적용된다. host 파일과 `/etc/alloy/config.alloy`의 SHA-256이 같은지 확인한다.

   ```bash
   rg -n 'hermes_otlp_token|4320|otelcol.auth.bearer "hermes"' infra/06-observability/docker-compose.yml infra/06-observability/alloy/config/config.home.alloy
   test -s secrets/observability/alloy/hermes_otlp_token.txt && echo non-empty
   ```

   서버 B의 blog-data 수신기 실행 신호는 Traefik `blog-receiver-otlp`
   (`POST /v1/metrics`만, 출발지 `HERMES_OTLP_SOURCE_IP`)를 거쳐 Alloy 수신기 `blog_receiver`
   (4323, host 비공개, secret `blog_receiver_signal_token`)로 간다. 2026-12-10부터 적용되어 신호가
   들어온다. 처음부터 다시 적용할 때의 순서는 다음과 같으며 각 단계는 승인이 필요하다.

   1. 소유자가 `secrets/observability/alloy/blog_receiver_signal_token.txt`를 무작위 token으로 만든다.
   2. `alloy`를 재생성한다(secret 마운트와 새 수신기 적용).
   3. Traefik이 동적 파일 `blog-receiver-otlp.yml`을 읽는다(hot-reload, 재시작 없음).
   4. Windows 계정 분리 뒤 소유자가 소유자 채널로 token을 blog-data에 건넨다.
   5. blog-data가 B에서 `signal_url=https://blog-receiver-otlp.<DEFAULT_URL>/v1/metrics`와
      `signal_token_file`을 설정한다.

   되돌리려면 route 파일 `blog-receiver-otlp.yml`과 `config.home.alloy`의 `blog_receiver` 블록을 지우고
   `alloy`를 재생성한다. 401이면 bearer가 틀렸고, 403이면 출발지가 `HERMES_OTLP_SOURCE_IP`가 아니다.
   첫 완료 신호 전에는 `BlogReceiverRunStale`이 5분 뒤 울릴 수 있으므로 계획된 첫 활성화는 silence로 처리한다. 운영 중에는 마지막 완료 신호 후 약 65분에 울린다. Gateway가 Drive 대기열 지표를 내면 1시간 넘게 기다리는 보고서가 있을 때만 울린다. `BlogReceiverRunIncomplete`은 마지막 결과가 1시간 넘게 0일 때 울리며, 수신기의 실행 기록에서 남은 회차와 코드를 확인한다. `BlogDriveExportNotTaken`은 수신기가 지난 1시간 안에 성공(1)을 보냈는데도 보고서가 1시간 넘게 기다리고 그 상태가 30분 더 이어질 때 울린다. 수신기의 실행 기록에 그 회차가 있는지와 문서 형식을 확인한다. 실행 신호는 수신기 하나만 보낸다. 둘이 보내면 같은 시계열에 섞인다. token 파일은 비어 있지 않은지만 확인하고
   값은 출력하지 않는다.

   ```bash
   rg -n 'blog_receiver_signal_token|4323|otelcol.auth.bearer "blog_receiver"' infra/06-observability/docker-compose.yml infra/06-observability/alloy/config/config.home.alloy
   ```

   서버 B(`192.168.0.22`)의 OpenClaw gateway는 Traefik route `openclaw-otlp`
   (`https://otlp.${DEFAULT_URL}`, `POST /v1/traces|metrics|logs`만, 출발지
   `OPENCLAW_OTLP_SOURCE_IP`/32)를 거쳐 Alloy 수신기 `openclaw`(4321, host 비공개,
   secret `openclaw_otlp_token`)로 trace·metric·log를 보낸다. 서버 B에서 설정할 항목은
   다음과 같다. 값이 없는 수신이 보이면 아래 순서로 확인한다.

   1. 이름 해석: `otlp.<DEFAULT_URL>`이 `192.168.0.13`으로 해석되어야 한다. 서버 B DNS는
      `blog-export`로 CNAME 처리한다.
   2. 실행 계정: gateway는 OpenClaw Gateway 앱(MSIX, `OPENCLAW_SUPERVISOR_MODE=external`)이
      Windows 계정 `M6-C9`로 실행한다. 아래 변수와 파일은 모두 그 계정 기준이다. 작업 셸
      계정(`hy`)의 사용자 변수나 `C:\Users\hy\.openclaw\.env`는 gateway에 닿지 않는다.
      `openclaw gateway install/stop`은 외부 supervisor 때문에 거부되므로 재시작은 앱 종료·재실행
      또는 `M6-C9` 로그아웃·로그인으로 한다.
   3. CA 신뢰: hy-home root CA(`DEFAULT_CERT_DIR`의 `rootCA.pem`)를 모든 계정이 읽는
      `C:\ProgramData\hy-home\rootCA.pem`에 두고 `M6-C9`의 사용자 변수 `NODE_EXTRA_CA_CERTS`로
      지정한다(관리자 셸에서 `reg add "HKU\<SID>\Environment" /v NODE_EXTRA_CA_CERTS …`). Node는
      Windows 인증서 저장소를 쓰지 않으며, 변수는 로그인 때 읽히므로 설정 뒤 `M6-C9`을 로그아웃·
      로그인한다. 다른 사용자 profile 아래 경로는 `M6-C9`이 읽지 못한다.
   4. plugin: `openclaw plugins install @openclaw/diagnostics-otel` 뒤
      `openclaw plugins enable diagnostics-otel`. `plugins.allow` 목록이 이미 있으면 기존 항목에
      `diagnostics-otel`을 더한다(목록을 새로 만들면 다른 plugin이 꺼진다).
   5. token: 앱이 띄운 gateway는 `.env`의 `${...}` 치환을 `headers`에 적용하지 않았다
      (`OPENCLAW_OTLP_TOKEN`, `HYHOME_OTLP_TOKEN`, 값 전체 치환 모두 401). 그래서 `openclaw.json`의
      header에 token을 직접 둔다. 파일은 `M6-C9`만 읽게 두고 값은 채팅·로그에 쓰지 않는다.
      HOME token 파일은 mode 0640이어야 Alloy(uid 473, group 1000)가 읽는다.
   6. `openclaw.json`의 `diagnostics`(`enabled: true`는 `diagnostics` 바로 아래):

      ```json5
      diagnostics: {
        enabled: true,
        otel: {
          enabled: true,
          endpoint: "https://otlp.hy.home.arpa",
          protocol: "http/protobuf",
          serviceName: "openclaw-gateway",
          headers: { Authorization: "Bearer <token>" },
          traces: true,
          metrics: true,
          logs: true,
          logsExporter: "otlp",
          sampleRate: 0.2,
          flushIntervalMs: 60000,
          captureContent: false,
        },
      },
      ```

      `tracesEndpoint`·`metricsEndpoint`·`logsEndpoint`는 정확한 URL로 쓰이므로 넣지 않는다
      (base만 주면 `/`로 보내 404). `serviceName`은 정확히 `openclaw-gateway`여야 Alloy가 metric을
      남긴다. `captureContent: false`이면 prompt·메시지 본문은 나가지 않는다.
   7. 확인: 서버 B `openclaw status --all`의 Telemetry exporters가 세 신호 모두 `started`(오류는
      `failed · export failed`, 이유는 gateway log의 `diagnostics-otel` 경고), HOME에서 Traefik
      `traefik_router_requests_total{router=~"openclaw-otlp.*"}`의 code, Prometheus
      `{service_name="openclaw-gateway"}`, Loki `{service_name="openclaw-gateway"}`, Tempo
      `service.name=openclaw-gateway`. Grafana dashboard는 `OpenClaw Gateway`
      (`hyhome-openclaw-gateway`)다. token 없는 요청은 401, 다른 출발지는 403, 다른 path·method는
      404다. gateway가 유휴면 metric export를 건너뛰므로 agent 메시지 하나로 확인한다.

   ```bash
   rg -n 'openclaw_otlp_token|4321|otelcol.auth.bearer "openclaw"' infra/06-observability/docker-compose.yml infra/06-observability/alloy/config/config.home.alloy
   test -s secrets/observability/alloy/openclaw_otlp_token.txt && echo non-empty
   ```

   hy-home.k8s의 in-cluster Alloy는 LAN `${HOST_LAN_BIND_IP}:4322`의 수신기 `k8s`(secret
   `k8s_otlp_token`)로 trace와 log를 보낸다. token 없는 요청이 401인지, 전환 뒤 Loki의
   `cluster="hy-k8s"`와 Tempo의 k8s 서비스가 보이는지 확인한다. metric은 Prometheus remote_write로
   오며 `cluster="k3d-hyhome"`이다([RUN-0096](../10.platform-and-backup/0096-k8s-integration.md)).

   ```bash
   curl -s -o /dev/null -w '%{http_code}\n' -X POST "http://${HOST_LAN_BIND_IP:-192.168.0.13}:4322/v1/traces"
   test -s secrets/observability/alloy/k8s_otlp_token.txt && echo non-empty
   ```

6. Label drift or discovery gap이 의심되면 relabel rules와 Compose project filter를 확인한다.

   ```bash
   rg -n 'target_label  = "service_name"|target_label  = "container_name"|target_label = "scope"|regex         = "hy-home-infra"|replacement   = "infra"' infra/06-observability/alloy/config/config.alloy infra/06-observability/alloy/config/config.home.alloy
   ```

7. Config가 현재 정책과 일치하지만 runtime state가 회복되지 않으면 Alloy를 재시작한다.

   ```bash
   docker compose --profile obs restart alloy
   ```

8. `config.alloy`의 bind-mounted 내용만 바뀌었으면 아래 `git diff`로 후보를 확인하고 승인된 정상 revision의 해당 파일만 복원한다. `git diff`는 복원 명령이 아니다. 기존 컨테이너가 같은 bind의 복원 내용을 읽는지 확인한 경우에만 아래 restart를 사용한다. Compose의 config 선택·환경변수·mount·image나 secret bind 또는 파일 inode가 바뀌면 이 분기를 중단하고 [RUN-0086](../10.platform-and-backup/0086-dependency-version-management.md)의 이전 image/선언 복원과 승인된 recreate 계획으로 넘긴다. Secret 유지보수는 [RUN-0085](../04.security-and-secrets/0085-openbao.md)를 따른다. `ALLOY_CONFIG_FILE`로 실제 선택된 파일에만 적용하며 `config.home.alloy`를 선택했다면 아래 diff 대상도 그 파일로 바꾼다.

   ```bash
   git diff -- infra/06-observability/alloy/config/config.alloy
   docker compose --profile obs restart alloy
   docker logs --tail=100 alloy
   ```

   이 런북은 mount permission relaxation, Docker socket read-write access, exporter endpoint change, OTLP port change, or high-cardinality relabel expansion을 검증된 복구 절차로 제공하지 않는다. 해당 변경은 별도 approval과 rollback evidence가 필요하다.

#### Position file of the Docker logs

Alloy는 로그를 어디까지 읽었는지 적은 파일을 10초마다 통째로 다시 쓰고, 없어진 컨테이너의 기록을 지우지 않는다. 2026-12-29에는
2.4 MB, 745개 기록으로 HDD에 분당 약 14 MB, 하루로 치면 약 20 GB를 썼다. 1 MB를 넘으면 정리한다.
같은 날 16:52에 정리해 745개가 207개, 분당 쓰기가 3.8 MB가 되었고, 로그는 이어서 읽었다. 크기를 본다:

```bash
docker exec alloy stat -c '%s %U %a' /var/lib/alloy/data/loki.source.docker.default/positions.yml
```

정리는 Alloy를 멈추므로 승인을 받고 한다. 멈춘 동안의 로그는 Docker의 로그 파일(10 MB 3개)에 남아 다시 시작한 뒤 이어서 읽지만, 지표와
trace, 서버 B 수신기의 신호는 그동안 받지 못한다. 기록이 없는 컨테이너는 로그를 처음부터 다시 읽으므로, 파일을 통째로 지우지 않는다.

```bash
cd ~/data/hy-home.docker
D=/var/lib/alloy/data/loki.source.docker.default
B=~/backups/alloy-positions-$(date +%Y%m%d-%H%M).tar
N=$(mktemp)
docker stop -t 60 alloy \
  && (umask 077; docker cp alloy:$D/positions.yml - > "$B") \
  && python3 infra/06-observability/alloy/scripts/prune_positions.py $(docker ps -aq --no-trunc) < "$B" > "$N" \
  && { docker cp - alloy:$D < "$N" || docker cp - alloy:$D < "$B"; }
docker cp alloy:$D/positions.yml - | tar -tv --numeric-owner
```

예상 결과: `kept`와 `dropped` 수가 나오고, 마지막 줄은 더 작은 크기와 `-rw-------`, `473/473`을 보인다. `STOP:`이 나오면 파일은
바뀌지 않은 것이다. `docker cp`가 오류를 냈거나 마지막 줄이 다르면 아래의 되돌리기를 먼저 한다. 맞으면 `docker start alloy`로
시작한다. 시작한 뒤 `docker logs --since 5m alloy`에 positions 오류가 없고 Loki에 새 로그가 들어오는지 본다.

되돌리기: 저장한 파일 이름을 넣는다. 정리한 뒤에 읽은 로그는 한 번 더 들어간다.

```bash
B=~/backups/alloy-positions-YYYYMMDD-HHMM.tar
docker stop -t 60 alloy \
  && docker cp - alloy:/var/lib/alloy/data/loki.source.docker.default < "$B" \
  && docker start alloy
```

#### Planned isolated recovery rehearsal

**project 이름만 바꾸어서는 실행할 수 없다.** rehearsal 전에 고정된 container-name,
host port, bind-path, external-network와 route의 충돌을 제거하고 운영 환경으로의
알림 전송과 workflow egress를 차단하는 별도 Compose 정의와 storage 구성을 승인받는다.
이 격리 구성과 해당 subject의 backup 계약을 검토하기 전까지 계획은 NOT_RUN으로
유지한다. 임시 project에 운영 volume을 연결하거나 credential을 복사하지 않는다.

상태: **계획됨, 미실행**. 전송 중이던 telemetry를 정확히 복구할 수 있다고 주장하지 않는다.

1. image/config digest, 활성 component, downstream endpoint, queue/WAL metric과 `/var/lib/alloy`를 실제로 사용하는 component가 있는지 기록한다. 가능한 경우 test producer의 전송을 일시 중단한다.
2. test Loki/Tempo/Prometheus/Pyroscope endpoint에 연결된 별도 project/network에 추적 중인 config와 검증된 component state만 복구한다. host/Docker 접근은 필요한 최소한의 읽기 전용으로 유지한다.
3. config를 검증하고 Alloy를 시작한 뒤, label을 붙인 test log/trace/metric 입력을 주입한다. 구성된 각 downstream과 retry/WAL 동작을 검증한다. profile은 source component를 확인한 후에만 test한다.
4. 불일치가 있으면 격리된 collector를 중지하고 log를 보존한다. config/image를 rollback하고, 운영 환경을 변경하기 전에 허용한 전송 중 data 손실을 기록한다.

### Stop Conditions

- Docker socket/container mount를 read-write로 바꾸거나 exporter endpoint, port를 바꿔야 해 보이면 중단하고 @buenhyden의 승인을 받는다.

예상 밖 출력, backup 누락, dependency 실패, 승인되지 않은 부작용이면 중단하고 @buenhyden에게 넘긴다.

## Verification

### Expected Results

- [ ] `docker compose --profile obs ps alloy`에서 `alloy` service가 running이다.
- [ ] Alloy UI `https://alloy.${DEFAULT_URL}`의 pipeline graph에 failed component가 없다.
- [ ] 영향받은 경로에서 로그는 Loki에, Alloy 자체 metric은 Prometheus에, OTLP trace는 Tempo에 나타난다.
- [ ] k6 품질 metric이 영향 범위라면 Prometheus에 해당 `instance=<run_id>-a<attempt>`의 `k6_*` series가 있고, token 없는 요청은 4319에서 401을 받는다.
- [ ] Pyroscope writer endpoint는 설정된 상태이며, profile 수집은 source가 명시적으로 연결된 경우에만 주장한다.
- [ ] 문서나 config만 바꿨다면 관련 repository validation을 실행하고 evidence에 기록한다.

#### Evidence

수집할 evidence는 다음과 같다.

- 실행한 명령, timestamp, 운영자나 agent의 조치.
- 실패한 component 이름, backend endpoint, log excerpt, 영향받은 telemetry 신호, 재시작 시각, 최종 복구 또는 보고 상태.
- Alloy `/-/healthy`, Alloy UI graph, `docker logs --tail=200 alloy`.
- mount나 endpoint 변경이 필요해 보이면 승인 상태.
- secret이 담긴 label이나 payload가 의심되면 원문 값은 기록하지 않는다.

### Unverified Conditions

이 런북에서 아직 관찰되었다고 기록되지 않은 항목과, 이를 확인할 관찰은 다음과 같다.

- Alloy 재시작과 `config.alloy` 복원 후 restart(7, 8단계): 이 문서에는 실행 결과가 기록되어 있지 않다. `docker logs --tail=100 alloy`와 Expected Results의 `alloy` running, pipeline graph에 failed component 없음으로 확인한다.
- Planned isolated recovery rehearsal: 상태가 "계획됨, 미실행"이며 NOT_RUN이다. 격리 구성 승인 후 test downstream에서 retry/WAL 동작이 검증되어야 한다.
- 전송 중이던 telemetry의 정확한 복구: 문서가 주장하지 않는다. 격리 rehearsal에서 손실 범위를 기록해야 확인된다.
- k6 품질 metric과 Hermes OTLP 경로의 실제 수신: Prometheus의 `k6_*` series와 token 없는 요청의 401 응답을 수동으로 관찰해야 한다.
- Pyroscope profile 수집: writer endpoint 설정만 확인 대상이며, source가 명시적으로 연결된 경우에만 profile 수신을 관찰해야 한다.

## Escalation

### Next Owner

verification이 실패하거나, secret 노출 위험이 보이거나, Docker mount/endpoint/port 정책 변경이 필요하거나, 관찰된 상태가 예상 절차와 다르면 repository owner @buenhyden에게 escalation한다. 캡처한 evidence, 시도한 step, 현재 rollback/recovery 상태를 함께 제공한다.

### Recovery or Forward Repair

- Git으로 관리하는 설정, Compose, downstream endpoint 변경이 원인이면 직전 Git diff 단위로 되돌리고, 파일 inode나 Compose 선언이 바뀌었으면 승인받아 Alloy를 재생성한다.
- Runtime restart는 `obs` profile compose 명령만 쓴다.
- Docker mount 권한 완화, exporter endpoint 변경, OTLP port 변경, relabel cardinality 확대는 이 런북의 안전 롤백 범위를 벗어나므로 Escalation으로 넘긴다.
