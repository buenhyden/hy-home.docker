---
title: "Prometheus Readiness and Recovery Runbook"
version: "2.0.11"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-29"
layer: "operations"
artifact_id: "RUN-0045"
parent_ids:
- "GDE-0045"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Prometheus Readiness and Recovery Runbook

## Trigger and Scope

### Trigger

이 런북은 Prometheus 준비 상태, 설정·rule 검증, lifecycle reload, scrape target 진단, 재시작, TSDB 증상 보고를 다룬다. 장애, scrape target 실패, alert rule 평가 실패, reload, TSDB 손상 증상에 대응한다.

운영자가 `prometheus` 상태를 안전하게 확인하고, config/rule 변경을 검증한 뒤 reload나 restart를 수행하게 한다. 데이터 손실 가능성이 있는 TSDB 조치는 별도 승인으로 격리한다. 정책과 가이드의 설명은 반복하지 않고 실행 가능한 확인 절차와 증거 기준만 둔다.

다음 중 하나일 때 사용한다.

- Prometheus UI나 `/-/healthy` endpoint가 실패한다.
- Grafana dashboard에서 metrics가 비어 있거나 오래된 값으로 보인다.
- 특정 scrape target이 `DOWN`이거나 `PrometheusAllTargetsMissing` 계열 alert가 발생한다.
- `PrometheusRuleEvaluationFailures`나 rule loading error가 발생한다.
- 선택 config(`prometheus.dev.yml` 또는 `prometheus.yml`)나 `alert_rules/`를 바꾼 뒤 reload가 필요하다.
- TSDB 손상, compaction 실패, WAL 관련 로그가 보인다.

### Targets

- Declared parent: [Prometheus Usage Guide](../../01.guides/07.observability/0045-prometheus.md) (`GDE-0045`)
- Governing authority: [Observability optimization hardening policy](../../02.policies/07.observability/0044-observability-optimization-hardening.md)
- Subject peers: [Guide](../../01.guides/07.observability/0045-prometheus.md) (`GDE-0045`), [Policy](../../02.policies/07.observability/0045-prometheus.md) (`POL-0045`)

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.

- [Operations index](../../README.md)
- [Usage guide](../../01.guides/07.observability/0045-prometheus.md)
- [Operations policy](../../02.policies/07.observability/0045-prometheus.md)

## Preflight

### Authority

저장소 root에서 아래의 정확한 service/profile과 기존 container를 선택한다. 변경 전에 승인 대상, source/image, 선행 readiness, 필요한 운영 권한과 부작용 범위를 확인한다. `up`은 dependency/provisioning job을 만들 수 있고 profile은 격리가 아니다. 진단은 기존 container의 `exec`를 사용하고 단순 조회를 위해 client/provisioner를 띄우지 않는다. 재시작은 요청 중단·memory/queue 손실·부작용 반복을 일으킬 수 있으므로 대상 drain/backup 조건을 먼저 충족한다. `restart`는 바뀐 Compose 설정이나 교체된 secret bind를 불러오지 않는다.

Log를 보존하기 전에 payload·credential·header/cookie·private path를 제거하고 명령·시각·상태·제한된 시험 증거만 남긴다.  Config rollback은 data/schema 복구가 아니다. 전체 기동·중지는 [cold-start Runbook](../01.common/0098-cold-start-and-reboot.md)의 대상 선택·의존성 확인 절차를 사용한다. 공통 절차는 [백업](../10.platform-and-backup/0021-backup-and-restore.md), [image 변경](../10.platform-and-backup/0086-dependency-version-management.md), [시크릿](../04.security-and-secrets/0085-openbao.md), [계정](../03.identity-and-access/0014-keycloak.md), [gateway·인증서](../02.gateway-and-networking/0013-traefik.md)가 소유한다. 대상이 실제 사용하는 자격 증명·상태에만 적용하며 secret 값은 증거로 요구하지 않는다.

### Environment

시작 전에 다음을 확인한다.

- [ ] 변경 전 선택 config(`PROMETHEUS_CONFIG_FILE`, 기본 `prometheus.dev.yml`), alert rule files, compose service boundary를 확인한다.
- [ ] Secret values를 열람하지 않는다. Secret ID and file reference만 evidence에 기록한다.
- [ ] 문제 유형을 readiness, config/rule, scrape target, route, storage/TSDB 중 하나로 분류한다.

#### Service lifecycle prerequisites

`prometheus`의 선택 config, rule 파일과 네 secret mount가 준비되어야 한다. `node-exporter`의 textfile host 경로는 자동 생성되지 않으며 `dcgm-exporter`는 호환되는 GPU runtime이 필요하다. DCGM의 Compose healthcheck는 `/metrics` HTTP 200만 확인하므로 수집 target과 지원 metric을 확인한다. 두 exporter는 자체 데이터 백업이나 별도 사용자 자격 증명 회전 대상이 아니다. exporter 교체·중지는 관측 공백과 label 연속성을 검토하고 Prometheus TSDB 복구와 구분한다.

## Procedure

### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Diagnosis and reload: service 상태, 최근 로그, healthcheck 캡처 | `/-/healthy`가 healthy response를 반환 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | Diagnosis and reload: `promtool`로 config와 rule syntax 검증 | `promtool check config`와 `promtool check rules`가 성공 | `openbao_token` 미준비로 멈추면 그 전제를 별도 실패로 기록 |
| 3 | Diagnosis and reload: Targets page와 target endpoint 직접 확인 | affected critical target이 `UP` | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 4 | Diagnosis and reload: 검증 통과 및 healthy 상태에서 lifecycle reload | Grafana dashboard에서 새 metrics timestamp가 갱신됨 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | Diagnosis and reload: reload 후에도 unhealthy하면 `docker compose --profile obs restart prometheus` | `/-/healthy`가 healthy response를 반환 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 6 | Diagnosis and reload: TSDB/WAL 관련 로그가 보이면 삭제 없이 evidence 수집 | 문서에 기록 없음 | 데이터 삭제, WAL 제거, volume mutation이 필요해 보이면 즉시 중단하고 @buenhyden approval을 받음 |

#### 선택 계획의 운영 경계

`scripts/operations/compose-start.py plan`으로 선택과 companion을 먼저 검토한다.
운영 진입점은 `scripts/operations/compose-start.py`다.
`scripts/lib/ops/compose_start.py`는 그 진입점의 선택 계획과 실행 검증을,
`scripts/lib/ops/compose_observation.py`는 계획에 결속된 기대 관측 설정 생성을
담당한다. 운영자는 라이브러리를 직접 호출하지 않고 CLI를 통해 진입한다.
명령 도움말은 `python3 scripts/operations/compose-start.py plan --help`로 확인한다.
생성된 계획은 운영 승인이나 실제 기동 결과가 아니다. 운영자가 별도 승인과 복구
준비를 확인한 뒤에만 `up --plan`을 사용할 수 있으며, 명령은 대상 서비스를 재생성할
수 있다. 변경된 입력이나 DEV 기대 상태 충돌은 실행하지 말고 계획부터 다시 만든다.
단일 대상 시작은 전체 기대 목록의 대체 수단이 아니다.

이미지만 바꾸는 재생성에도 컨테이너가 쓰던 덧붙임 설정이 필요하다. 먼저 어떤 파일로 떴는지 보고 같은 `-f`를 모두 준다:

```bash
docker inspect prometheus --format '{{index .Config.Labels "com.docker.compose.project.config_files"}}'
```

`overlay.yml`을 빼면 Prometheus는 `healthy`이지만 `selection.yml`의 규칙이 빠진다. 재생성 전후에 규칙 수
(`/api/v1/rules`)를 비교한다. 2026-12-29 14:02 KST의 이미지 교체에서 이 때문에 274개가 152개로 줄었고, 14:06에 같은
덧붙임 설정으로 다시 만들어 회복했다.

`prometheus.yml`에 수집 작업을 더하거나 바꾸면 reload로는 반영되지 않는다. Prometheus는 덧붙임 폴더의 `prometheus.yml` 사본을
읽기 때문이다. 새 계획으로 새 사본을 만들어 Prometheus를 다시 만든다. 규칙 파일은 저장소에서 바로 읽으므로 reload로 충분하다.

 대상이 사라진 경우 기대
목록 자체, scrape, backend 및 표본의 나이를 별개로 진단한다.

설정 변경의 복구는 이전 계획과 이전 설정을 함께 보존하고 이 런북의 기존 검증·
rollback 절차를 따른다. 정적 파일의 성공은 live reload나 알림 수신을 보장하지 않는다.
계획에 결속된 공개 기대 설정은 실행 사용자의 `~/.local/share/hy-home/p07/<plan fingerprint>`에
생성되어 재부팅 뒤에도 남는다. 이전 위치 `/tmp/hyhome-p07-<uid>`는 재부팅 때 비워졌고,
Docker가 사라진 파일 자리에 root 소유의 빈 디렉터리를 만들어 Prometheus가
`is a directory`로 재시작을 반복했다. 그 상태라면 Prometheus를 먼저 멈춘 뒤 남은
디렉터리를 정리한다. 경로가 사라지면 원래 계획과 공개 입력의 일치를 다시 검증하여
재생성하고, 컨테이너 재시작 전에 참조 경로가 존재하는지 확인한다. 계획이 바뀌어
fingerprint가 달라졌다면 같은 경로에 재생성할 수 없으므로 새 계획의 dry run을 거쳐
selector로 Prometheus를 다시 만든다. 소유자·권한 오류나 변경된 계획을 무시하지 않는다. Compose 원본 경로의
그룹 쓰기 권한과 Docker가 경로를 여는 시점의 신뢰 경계는 별도 검토가 필요하다.

#### Host and GPU exporter boundary

`node-exporter`는 `obs`/`obs-host`/`dev`로 선택하는 HOME host 관측기다. 통제는 [POL-0045](../../02.policies/07.observability/0045-prometheus.md#host-and-gpu-exporter-boundary)가 소유하고, 이 절은 운영 전제만 둔다.

- 제한된 collector를 유지하고 기본 collector에 `tcpstat`을 추가한다(`processes`는 2026-12-10 소유자 결정으로 뺐다). Network·socket collector가 host를 보도록 host network namespace에서 실행하며, listener는 `obs_net`의 host 쪽 주소(기본 gateway `10.250.5.1:9100`)에만 묶는다. 기본적으로 LAN에서 route되지 않지만, LAN host가 직접 route를 추가하면 닿을 수 있고 internal이 아닌 bridge network의 container도 닿는다.
- Host network 서비스에는 Compose가 network를 만들지 않는다. `obs_net`이 없으면 bind가 실패해 재시작을 반복한다. `obs`/`obs-host`/`dev` profile에서는 Prometheus나 cAdvisor가 `obs_net`을 먼저 만든다.
- Prometheus와 Alloy는 `extra_hosts`로 이 주소를 `node-exporter` 이름에 연결하므로 scrape target과 `instance` label은 바뀌지 않는다. `obs_net`을 다른 subnet으로 다시 만들면 listen 주소와 두 서비스의 `extra_hosts`를 함께 바꾼다.
- Backup textfile 경로는 `create_host_path: false`여서 소유자가 미리 준비해야 한다. HTTP probe와 Prometheus target은 따로 확인한다.
- `dcgm-exporter`는 `obs-gpu` 전용이며 Compose healthcheck는 `/metrics` HTTP 200만 확인한다. GPU, DCGM metric, scrape 상태를 구분하고, GPU 유지보수는 [RUN-0055](../09.ai-and-search/0055-gpu-recovery.md)가 맡는다.

#### Host memory, disk health and journal

경보 `HostMemoryLow`, `HostSwapThrashing`, `HostOomKill`, `HostDiskFailing`, `HostDiskSilent`, `HostSsdLifeLow`, `HostSmartStale`의 대응 절차다.
화면은 Grafana `Infrastructure/host-health`이다. 디스크 부하가 높으면 이 화면의 Top readers·Top writers에서 컨테이너를 찾는다.

- **메모리**: `docker stats --no-stream`으로 많이 쓰는 컨테이너를 찾고, 재시작은 owner 승인을 받는다. 스왑이 찬 것만으로는
  경보가 아니다. 강제 종료된 프로세스는 Loki `{job="journal", service_name="kernel"}`에서 본다.
- **디스크 고장 예고**: 마지막 백업과 `restic check`의 성공을 먼저 확인한다. 이어 `sudo smartctl -a /dev/<device>`로 원본 값을 보고
  교체를 준비한다. 값이 나빠진 디스크에서 큰 읽기 작업을 새로 시작하지 않는다.
- **측정 없음**: `systemctl list-timers hyhome-smart.timer`와 `journalctl -u hyhome-smart`를 본다.

SMART를 읽으려면 root가 필요하므로 owner가 한 번 설치한다. root는 checkout을 직접 실행하지 않고 root 소유 사본만
실행한다. 스크립트를 바꾸면 첫 두 줄을 다시 실행한다.

```bash
sudo install -d -m 0755 /usr/local/libexec/hyhome
sudo install -o root -g root -m 0755 infra/06-observability/host-metrics/smart_metrics.py /usr/local/libexec/hyhome/
sudo install -o root -g root -m 0644 infra/06-observability/host-metrics/hyhome-smart.service infra/06-observability/host-metrics/hyhome-smart.timer /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now hyhome-smart.timer && sudo systemctl start hyhome-smart.service
cat ~/backups/metrics/hyhome_smart.prom
```

되돌릴 때는 `sudo systemctl disable --now hyhome-smart.timer` 뒤에 설치한 세 파일과 `hyhome_smart.prom`을 지운다.

호스트의 시스템 journal은 Alloy가 읽어 Loki `job="journal"`로 보낸다. 경고 이상의 줄, `hyhome-*`와 logrotate의 줄,
`level=warning` 이상인 Docker·containerd의 줄만 보낸다. dockerd의 crash 출력에는 level이 없어 Loki에 없으므로 `journalctl -u docker`로 본다.
입력한 명령을 담을 수 있는 인증 로그(`sudo`·`su`·`pkexec`·PAM·sshd), `systemd-run`의 임시 unit, 사용자 세션의 journal은 보내지 않는다.

#### Windows PC

Windows PC(192.168.0.22)의 부하, 메모리, 디스크, GPU를 `windows_exporter`로 읽는다. 화면은 Grafana
`Infrastructure/windows-host`이다. PC는 꺼져 있을 때가 있으므로 꺼진 것은 경보가 아니다.

- `WindowsDiskSpaceLow`: 표시된 드라이브에서 지울 것을 찾는다. Ollama 모델이 큰 편이다.
- `WindowsMemoryLow`: 작업 관리자에서 메모리를 많이 쓰는 프로그램을 확인한다.
- `WindowsGpuHot`: 팬과 GPU 부하를 확인한다. GPU 메모리가 가득 찬 것은 모델을 올리면 정상이라 경보가 없다.
  드라이버가 한계 온도(`windows_gpu_temperature_warning_celsius`)를 주지 않으면 이 경보는 울리지 않는다.

설치는 owner가 PC의 관리자 PowerShell에서 한다. 인증이 없는 HTTP이므로 방화벽은 192.168.0.13만 허용하고, 서비스는
관리자 권한이 없는 전용 계정으로 돈다.

```powershell
$v = '0.32.2'
$f = "$env:TEMP\windows_exporter-$v-amd64.msi"
Invoke-WebRequest "https://github.com/prometheus-community/windows_exporter/releases/download/v$v/windows_exporter-$v-amd64.msi" -OutFile $f
(Get-FileHash $f -Algorithm SHA256).Hash -eq '03978be4ba62fcc3577e8c30e7dedc6f97fdae0dc2d65cd09aba5b1db8b26719'
```

`True`일 때만 이어서 실행한다.

```powershell
Start-Process msiexec -Wait -ArgumentList "/i `"$f`" /qn ENABLED_COLLECTORS=cpu,memory,logical_disk,physical_disk,gpu ADDLOCAL=FirewallException REMOTE_ADDR=192.168.0.13 SERVICE_ACCOUNT=`"NT SERVICE\windows_exporter`""
Add-LocalGroupMember -SID 'S-1-5-32-558' -Member 'NT SERVICE\windows_exporter' -ErrorAction SilentlyContinue
Restart-Service windows_exporter
Get-CimInstance Win32_Service -Filter "Name='windows_exporter'" | Select-Object State, StartName
Get-LocalGroupMember -SID 'S-1-5-32-558'
Get-NetFirewallRule -DisplayName '*windows_exporter*' | Get-NetFirewallAddressFilter | Select-Object RemoteAddress
Get-NetFirewallRule -DisplayName 'WSL Mirrored Mode Allow' -ErrorAction SilentlyContinue | Get-NetFirewallPortFilter | Select-Object Protocol, LocalPort
((Invoke-WebRequest http://localhost:9182/metrics -UseBasicParsing).Content -split "`n") -match '^windows_(gpu_temperature(_warning)?_celsius|memory_available_bytes|logical_disk_free_bytes)'
```

예상 결과: `State`는 `Running`, `StartName`은 `NT SERVICE\windows_exporter`이고 그 계정이 그룹에 있다. `RemoteAddress`는
`192.168.0.13`뿐이다. `WSL Mirrored Mode Allow` 규칙이 있으면 그 `LocalPort`에 9182, 이를 포함하는 범위나 `Any`가 없어야 한다.
이 중 하나라도 다르면 `Stop-Service windows_exporter`로 멈추고 고친다.

방화벽은 Linux 호스트에서 실제 요청으로 확인한다. 첫 명령은 값이 나오고, 둘째는 시간이 초과되어야 한다.

```bash
curl -s -m 5 --interface 192.168.0.13 http://192.168.0.22:9182/metrics | grep -c '^windows_'
curl -s -m 5 --interface 192.168.0.14 http://192.168.0.22:9182/metrics | grep -c '^windows_'
```

GPU 값만 없으면 드라이버나 계정 권한 때문일 수 있으므로 결과를 기록하고, 권한을 임의로 올리지 않는다. 판올림은 새 버전과 그
SHA-256으로 위 설치 전체를 다시 실행한다. 속성을 빼면 서비스가 `LocalSystem`으로 돌아갈 수 있다.

2026-12-29에 설치했다. 192.168.0.13에서는 값이 나오고 192.168.0.14에서는 시간이 초과되었으며, 전용 계정으로도 GPU 값이 나왔다.

되돌리기: 설치 파일이 없으면 위의 받기와 해시 확인부터 다시 한다. 마지막 두 명령은 아무것도 출력하지 않아야 한다.

```powershell
$f = "$env:TEMP\windows_exporter-0.32.2-amd64.msi"
Test-Path $f
Remove-LocalGroupMember -SID 'S-1-5-32-558' -Member 'NT SERVICE\windows_exporter'
Start-Process msiexec -Wait -ArgumentList "/x `"$f`" /qn"
Get-Service windows_exporter -ErrorAction SilentlyContinue
Get-NetFirewallRule -DisplayName '*windows_exporter*' -ErrorAction SilentlyContinue
```

수집 설정은 그대로 두어도 `up`이 0일 뿐 경보가 없다. 완전히 없애려면 Git에서 되돌린다.

#### Kubernetes delivery alerts

`K3sWorkloadUnavailable`, `ArgocdAppUnhealthy`, `ArgocdAppStuckProgressing`, `ArgocdAppOutOfSync`, `K3sCertificateExpiring`, `K3sCertificateNotReady`,
`K3sNodePressure`는 클러스터가 보내는 지표만 본다. 클러스터를 다시 만들거나 재시작하는 동안에는 여러 개가 함께 울릴 수
있으므로 `K3dControlPlaneRestarting`과 호스트의 디스크 부하를 먼저 본다. 고치는 절차와 권한은 `hy-home.k8s` 저장소의 런북이
소유한다. External Secrets는 지표를 보내지 않지만, Git으로 관리하는 ExternalSecret의 실패는 그 앱의 `ArgocdAppUnhealthy`로 나타난다.
클러스터의 지표가 모두 끊기면 이 경보들도 조용해지고 `K3sMetricsAbsent`만 울린다.

#### Diagnosis and reload

1. 현재 service 상태와 최근 로그를 캡처한다.

   ```bash
   docker compose --profile obs ps prometheus
   docker logs --tail=200 prometheus
   docker exec prometheus wget -qO- http://localhost:9090/-/healthy
   ```

2. Config와 rule syntax를 검증한다.

   ```bash
   docker exec prometheus promtool check config /etc/prometheus/prometheus.yml
   docker exec prometheus /bin/sh -c 'promtool check rules /etc/prometheus/alert_rules/*.yml'
   ```

   두 번째 명령은 container 내부 `/bin/sh`가 rule glob을 확장하도록 shell program을 따옴표로 감싼다. `/run/secrets/openbao_token` 미준비로 config 검사가 멈추면 그 전제를 별도 실패로 기록한다. Rule 검사는 문법 증거일 뿐 credential이나 scrape readiness를 증명하지 않는다.

3. Scrape target 장애는 Prometheus `Targets` page에서 failing job을 확인하고, Prometheus container에서 target endpoint를 직접 확인한다.

   ```bash
   docker exec prometheus wget -qO- http://<target-service-name>:<metrics-port>/metrics
   ```

   Target이 `/metrics`가 아닌 custom path를 사용하면 선택 config의 `metrics_path`를 기준으로 endpoint를 바꾼다.

4. Config or rule 변경이 검증을 통과했고 service가 healthy하면 lifecycle reload를 수행한다. 선택 config 파일이 Git으로 교체되었으면 reload 대신 승인된 재생성을 쓴다(`alert_rules/`는 디렉터리 bind라 reload로 반영된다).

   ```bash
   docker exec prometheus wget -qO- --post-data='' http://localhost:9090/-/reload
   ```

5. Reload 후에도 service가 unhealthy하거나 runtime state가 회복되지 않으면 profile 포함 compose 명령으로 restart한다.

   ```bash
   docker compose --profile obs restart prometheus
   ```

6. TSDB corruption, compaction failure, WAL 관련 로그가 보이면 삭제 조치를 하지 말고 evidence를 수집한다.

   ```bash
   docker logs --tail=500 prometheus | grep -Ei 'tsdb|wal|compact|corrupt|block'
   rg -n 'prometheus-data|/prometheus|web.enable-(lifecycle|admin-api)' infra/06-observability/docker-compose.yml
   ```

   이 런북은 WAL 삭제나 TSDB file mutation을 검증된 복구 절차로 제공하지 않는다. 데이터 손실 가능성이 있는 조치는 별도 incident/task approval과 backup evidence가 필요하다.

#### Datastore observation alerts

`up`은 scrape 연결만 뜻한다. DB 접속은 `pg_up`·`redis_up`, 수집 권한은
`pg_scrape_collector_success`·`redis_exporter_last_scrape_error`로 따로 본다.
MNG·DEV 고유 경보는 각 DB runbook이 다룬다.

| 경보 | 먼저 볼 것 |
| --- | --- |
| `DatastoreScrapeTargetMissing` | 네 datastore job 중 대상이 사라짐. DEV 대상이면 `/etc/prometheus/targets/`가 렌더링됐는지, `PROMETHEUS_DEV_DATA_EXPECTED`가 `on`/`off`인지(그 밖의 값이면 Prometheus가 시작하지 않는다) |
| `DatastoreCollectorFailed` | PostgreSQL에는 접속했지만 collector 일부가 실패함. monitor role에서 `pg_read_all_stats`, `pg_read_all_settings`, `pg_ls_waldir()` 실행 권한이 빠졌으면 provision job을 다시 실행한다. Valkey exporter에는 collector별 신호가 없고 접속 실패는 `redis_up`이 알린다 |
| `DatastoreScrapeSlow` | 수집이 5초 넘게 걸림(기본 제한 10초). DB 부하와 monitor role의 `statement_timeout`(10초) 근접 여부 |

### Stop Conditions

- [ ] 데이터 삭제, WAL 제거, volume mutation이 필요해 보이면 즉시 중단하고 repository owner @buenhyden approval을 받는다.

예상 밖 출력, backup 누락, dependency 실패나 승인되지 않은 부작용이면 중단하고 @buenhyden에게 넘긴다.

## Verification

### Expected Results

- [ ] `docker exec prometheus wget -qO- http://localhost:9090/-/healthy`가 healthy response를 반환한다.
- [ ] Prometheus `Targets` page에서 affected critical target이 `UP`이다.
- [ ] `promtool check config` and `promtool check rules`가 성공한다.
- [ ] Grafana dashboard에서 새 metrics timestamp가 갱신된다.
- [ ] 문서 또는 config만 바꾼 경우 관련 repository validation을 실행하고 evidence에 기록한다.

#### Evidence

- 실행한 명령, timestamp, operator or agent action을 기록한다.
- Secret values는 기록하지 않는다.
- Target 장애는 job name, endpoint, observed error, final `UP/DOWN` state를 기록한다.
- TSDB symptom은 로그 발췌, volume 경계, approval state를 기록한다.

#### Evidence sources

- **Logs**: `docker logs --tail=200 prometheus`
- **Health**: `/-/healthy`, Prometheus UI `Targets`, Grafana dashboards
- **Validation**: `promtool check config`, `promtool check rules`
- **Metrics**: `prometheus_rule_evaluation_failures_total`, `prometheus_tsdb_compactions_failed_total`, target `up`
- **Evidence to Capture**: 실패한 job 이름과 target, 명령 출력 요약, reload·재시작 시각, 최종 복구 또는 보고 상태

### Unverified Conditions

이 런북에서 아직 관찰되었다고 기록되지 않은 항목과, 이를 확인할 관찰은 다음과 같다.

- `up --plan` 실행: 대상 서비스를 재생성할 수 있어 별도 승인과 복구 준비가 필요하며, 이 문서에는 실행 결과가 기록되어 있지 않다. 승인 후 계획에 결속된 기대 설정 경로의 존재와 Prometheus 시작을 확인한다.
- lifecycle reload와 restart(4, 5단계): 실행 결과가 기록되어 있지 않다. `/-/healthy` 응답과 Targets page의 `UP` 상태로 확인한다.
- 정적 파일 성공의 live reload 및 알림 수신: 문서가 보장하지 않는다고 명시한다. 실제 reload 결과와 알림 수신을 별도로 관찰해야 한다.
- TSDB corruption 복구: 검증된 복구 절차를 제공하지 않으며 별도 incident/task approval과 backup evidence가 필요하다.
- `dcgm-exporter` GPU 상태: Compose healthcheck는 `/metrics` HTTP 200만 확인한다. GPU, DCGM metric, scrape 상태를 따로 관찰해야 한다.

## Escalation

### Next Owner

verification이 실패하거나, secret exposure risk가 보이거나, destructive data change가 필요하거나, TSDB/WAL 조치가 필요하거나, 관찰된 상태가 예상 절차와 다르면 repository owner @buenhyden에게 escalation한다. 캡처한 evidence, 시도한 step, 현재 rollback/recovery 상태를 함께 제공한다.

### Recovery or Forward Repair

이 런북에 명시된 validation, reload, restart, Git으로 관리하는 config rollback만 사용한다. 데이터 손실 가능성이 있는 TSDB/WAL 조치는 검증된 안전 복구 절차가 아니므로 Escalation으로 넘긴다.

#### Safe rollback

- Git으로 관리하는 alert rule 변경이 원인이면 직전 Git diff 단위로 되돌리고 `promtool` 검증 후 lifecycle reload를 다시 수행한다. 선택 config는 단일 파일 bind라 되돌리면 inode가 바뀌어 container 안의 `promtool`과 reload가 이전 내용을 읽으므로, 승인받아 `prometheus`를 재생성한다([POL-0006](../../02.policies/01.common/0006-infrastructure-optimization-governance.md)).
- Runtime restart는 `obs` profile compose 명령만 사용한다.
- TSDB/WAL 삭제, volume file mutation, retention flag change는 이 런북의 안전 롤백 범위를 벗어난다. 별도 approval, backup evidence, incident/task 기록 없이 수행하지 않는다.

#### Planned isolated restore rehearsal

**project 이름만 바꾸어서는 실행할 수 없다.** rehearsal 전에 고정된 container-name,
host port, bind-path, external-network와 route의 충돌을 제거하고 운영 환경으로의
알림 전송과 workflow egress를 차단하는 별도 Compose 정의와 storage 구성을 승인받는다.
이 격리 구성과 해당 subject의 backup 계약을 검토하기 전까지 계획은 NOT_RUN으로
유지한다. 임시 project에 운영 volume을 연결하거나 credential을 복사하지 않는다.

상태: **계획됨, 미실행**. Prometheus TSDB 복구에 성공했다고 주장하지 않는다.

1. image/config/rule digest, TSDB 시간 범위, target/rule 기준값, retention flag와 backup checksum을 기록한다. Prometheus를 정지시키고, 승인된 방식으로 정지 상태의 일관된 `prometheus-data` 복사본 또는 storage snapshot을 생성한다. 현재 source에서는 admin snapshot API를 사용할 수 없다.
2. 알림 전송과 remote-write client를 비활성화하거나 test endpoint로 돌린 별도 project/network의 새 path에 복구한다.
3. Prometheus를 시작하고 WAL replay/readiness, 범위를 제한한 과거·현재 조회, target label, rule health, 통제된 Alertmanager 전송과, 사용 중인 경우 remote-write receiver 동작을 검증한다.
4. 불일치가 있으면 격리된 service를 중지하고 log/checksum을 보존한다. 수정하지 않은 backup으로 돌아간다. 운영 TSDB 교체는 별도로 승인받는다.

정지 상태 tar 사본의 2–3단계는 저장소 root에서 다음 명령으로 수행한다. 이 명령은 SHA-256을
대조한 뒤 새 0700 작업 디렉터리에 실행 사용자로 풀고, Compose와 같은 image를 network 없이,
capability 없이, scrape 대상 없이 띄운다. 빈 공간이 archive의 두 배보다 적으면 거부한다.
receipt에는 압축 해제 시간(`extract_seconds`)과 `/-/ready`까지의 시간(`ready_seconds`)을 RTO의
일부로, head의 최신 시각과 WAL 손상 수, head 끝·가장 새 block 1시간 전·그 7일 전 `count(up)`을
남긴다. WAL 손상이 0이 아니거나 조회가 비면 FAIL이다. 컨테이너가 먼저 끝나면 OOM 여부와 log
끝부분을 남긴다. 컨테이너는 항상 지우고, 작업 디렉터리는 `--keep`이 없고 컨테이너 삭제가
성공했을 때만 지운다. 운영 container와 volume에는 닿지 않는다. 작업
디렉터리는 Restic이나 R2가 수집하지 않는 경로에 둔다.

```bash
python3 scripts/operations/prometheus-isolated-restore.py \
  --archive /home/hyunyoun/storage/backups/obs-images-20261020/prometheus-data.tar \
  --sha256 "$(awk '$2=="prometheus-data.tar"{print $1}' /home/hyunyoun/storage/backups/obs-images-20261020/SHA256SUMS)" \
  --workdir /home/hyunyoun/storage/backups/prom-restore-$(date +%Y%m%d-%H%M%S) \
  --keep
```

종료 코드 0은 PASS, 1은 FAIL, 2는 입력 거부다. 이 명령은 Alertmanager 전송과 rule health를
확인하지 않으므로 3단계의 그 부분은 별도로 남는다.
