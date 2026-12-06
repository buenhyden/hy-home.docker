---
title: "SearXNG Recovery Runbook"
version: "2.7.0"
type: "operation/runbook"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-06"
layer: "operations"
artifact_id: "RUN-0110"
parent_ids:
- "GDE-0110"
created: "2026-11-18"
next_review_at: "2027-05-17"
---

# SearXNG Recovery Runbook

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

이 런북은 공유 `searxng`(profile `searxng`)의 기동 실패, 소비자의 연결 거부, 빈
검색 결과, 소비자 연결·해제와 제거를 다룬다.

기동 실패, 호스트 소비자의 `connection refused`, JSON API 오류, 소비자 연결·해제 시 사용한다.

##### Targets

- [Guide](../../01.guides/09.ai-and-search/0110-searxng.md) (`GDE-0110`)
- [Policy](../../02.policies/09.ai-and-search/0110-searxng.md) (`POL-0110`)
- [SearXNG Compose](../../../../infra/08-ai/searxng/docker-compose.yml)

- [SearXNG documentation](https://docs.searxng.org/)

#### Preflight

##### Authority

승인과 실행 경계는 아래 항목에 따른다.

###### Execution Boundary
<!-- core-payload-level:4 -->

저장소 root에서 `searxng` service와 profile만 선택한다. 기동·재생성은 별도 승인을
받는다. `restart`는 바뀐 Compose 설정이나 `settings.yml` bind를 다시 읽지 않으므로
설정 변경은 재생성으로 적용한다. 재생성 중에는 소비자 검색이 실패하므로 정기 작업
시간(Hermes 매일 07:00 KST)을 피한다. Log를 보존할 때 검색어와 결과 본문은 남기지 않는다.
전체 기동·중지는 [cold-start Runbook](../01.common/0098-cold-start-and-reboot.md)을 따른다.

##### Environment

작업 전 점검은 아래 항목에 따른다.

###### Service lifecycle prerequisites
<!-- core-payload-level:4 -->

durable volume은 없고 cache는 tmpfs다. secret key는 시작마다 새로 만들므로 재생성으로
잃는 상태가 없다. n8n main이 `search_net`에 합류해 있으므로 네트워크를 지우거나 바꾸면
n8n 재생성이 함께 필요하다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 진단: config, ps, logs, health를 확인한다 | `searxng`가 healthy이고 `127.0.0.1:8890->8080` 게시가 보인다 | Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | 진단: 호스트에서 JSON API를 호출한다 | JSON 응답과 `results` 필드 | 403이면 `search.formats`, 빈 결과면 출구를 확인한다 |
| 3 | 승인된 기동·재생성: `searxng`만 대상으로 한다 | healthy와 JSON 응답 | 이전 선언으로 되돌린다 |
| 4 | 소비자 연결·해제: 정책 소비자 표와 테스트 목록을 같은 변경에서 갱신한다 | 계약 테스트 통과 | 변경을 되돌린다 |
| 5 | 제거 승인 시: 소비자를 먼저 해제하고 include와 문서를 정리한다 | 소비자가 남지 않음 | 중단하고 escalation |
| 6 | 승인된 gate 적용: `searxng`, `searxng-gate`, `traefik`을 같은 단계에서 다룬다 | 틀린 자격 401, 자격 없음 302, Traefik 로그에 `router defined multiple times` 없음 | 이전 Compose로 셋을 되돌린다 |
| 7 | 엔진 차단 복구: 기록하고 기다리며, 계속되면 수동 CAPTCHA 절차 | 제한 probe 1회가 결과를 낸다 | suspension을 0으로 바꾸거나 재시작으로 초기화하지 않고 에스컬레이션한다 |
| 8 | 설정 조정: 같은 질의 집합으로 전후를 측정한다 | 결과·관련성 유지, 제한 증가 없음, 지연 개선 | 이전 `settings.yml`로 되돌린다 |

###### 진단과 복구 단계
<!-- core-payload-level:4 -->

1. 점검한다.

   ```bash
   docker compose --profile searxng config --quiet
   docker compose --profile searxng ps -a searxng
   docker compose --profile searxng logs --tail=100 searxng
   docker port searxng
   ```

2. `64` 종료는 `searxng_metrics_password`가 없거나 비었거나 따옴표·`|`·`&`·역슬래시를 포함함을 뜻한다. secret 소유자 절차로 값을 고친 뒤 재생성한다. Prometheus에서 `up{job="searxng"}`가 0이면 `obs_net` 합류와 비밀번호 일치를 확인한다.

   Traefik route는 `SEARXNG_API_USERNAME`과 `AI-011` 파일 값을 담은 권한 0600의 netrc 파일로 확인한다. 비밀번호를 명령 인자에 넣지 않는다: `curl -fsS --netrc-file <netrc> 'https://searxng.${DEFAULT_URL}/search?q=test&format=json'`. 자격 증명 없는 `/search`는 SSO로 넘어가고, 틀린 자격 증명은 401이다.

   호스트에서 JSON API를 확인한다. 검색어는 무해한 고정 값만 쓴다.

   ```bash
   curl -fsS 'http://127.0.0.1:8890/search?q=test&format=json' | python3 -c 'import json,sys; print(len(json.load(sys.stdin)["results"]))'
   ```

3. 승인을 받은 뒤 기동하거나 재생성한다.

   ```bash
   docker compose --profile searxng up -d searxng
   ```

   `settings.yml`만 바뀐 경우 Compose는 변경을 감지하지 못해 `up -d`가 컨테이너를
   그대로 둔다. 이때는 `--force-recreate`를 붙여 재생성한다.

   ```bash
   docker compose --profile searxng up -d --force-recreate searxng
   ```

4. 소비자를 연결하거나 해제할 때는 정책의 소비자 표와
   `tests.validation.test_p02_service_contracts.SharedSearchContractTests.ADMITTED`를 함께 고친다.
5. 제거 승인을 받으면 호스트 소비자 설정(Hermes `web.search_backend`)과 컨테이너
   소비자(`search_net` 합류)를 먼저 해제한 뒤 include와 문서를 정리한다.
6. `/search` API 자격(`AI-011`)과 Traefik hash(`INFRA-008`)는 owner가 직접 만든 값이다.
   catalog에서 `AI-011`은 `VERIFY_RUNTIME`, `INFRA-008`은 `derived_runtime`이라
   `gen-secrets.sh`는 둘 다 만들거나 다시 계산하지 않는다. 노출 등으로 회전할 때는 새 값을 파일에
   쓰고 bcrypt hash를 표준입력으로 다시 만든 뒤 Traefik만 재생성한다(모든 route가 몇 초 끊긴다).
   값은 화면·인자·로그에 내지 않는다.

   ```bash
   umask 077
   f=secrets/tools/searxng/searxng_api_password.txt
   h=secrets/auth/traefik/traefik_searxng_api_htpasswd.txt
   u=$(sed -n 's/^SEARXNG_API_USERNAME="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' .env)
   [ -n "$u" ] && openssl rand -hex 24 | tr -d '\n' > "$f" &&
     htpasswd -iBn "$u" < "$f" | head -1 > "$h.new" && chmod 640 "$h.new" && mv "$h.new" "$h" &&
     docker compose --profile core up -d --no-deps --force-recreate traefik
   ```

   새 값은 0600 netrc로 200, 옛 값은 401임을 확인한다. 옛 값 확인이 끝나기 전에 그 사본을 지우지
   않는다. 원격 소비자(서버 B의 netrc 등)는 새 값으로 바꾼 뒤 다시 확인한다.

   소비자별 사용자(소유자 결정 2026-12-06): `hermes`와 `openclaw`는 각자의 비밀번호 파일과
   htpasswd 줄을 갖고, gate는 사용자 이름으로 예산을 나눈다(`hermes` 분당 9회, `openclaw` 6회, 합계
   15회). 기존 `SEARXNG_API_USERNAME` 줄은 서버 B가 두 사용자로 바꿀 때까지 그대로 두며 gate는 그
   사용자에게 `openclaw` 몫을 준다. owner가 파일을 만들고 값은 화면·인자·로그에 내지 않는다.
   두 비밀번호 파일의 catalog 행은 공개 registry 행과 함께 후속 PR에서 추가한다.

   ```bash
   umask 077
   h=secrets/auth/traefik/traefik_searxng_api_htpasswd.txt
   for u in hermes openclaw; do
     f=secrets/tools/searxng/searxng_api_${u}_password.txt
     [ -s "$f" ] || openssl rand -hex 24 | tr -d '\n' > "$f"
   done
   { grep -v -E '^(hermes|openclaw):' "$h"
     for u in hermes openclaw; do
       htpasswd -iBn "$u" < "secrets/tools/searxng/searxng_api_${u}_password.txt" | head -1
     done; } > "$h.new" && chmod 640 "$h.new" && mv "$h.new" "$h"
   cut -d: -f1 "$h"   # 사용자 이름만: 기존 사용자, hermes, openclaw
   docker compose --profile core up -d --no-deps --force-recreate traefik
   ```

   각 사용자로 0600 netrc 요청이 200이고 gate 로그의 `consumer=`가 그 이름인지 확인한다. 서버 B는
   Hermes 프록시(`127.0.0.1:8889`)의 Basic 사용자를 `hermes`로, OpenClaw를 `openclaw`로 바꾼다.
   B가 전환을 확인하고 7일 동안 gate 로그에 옛 사용자 요청이 없으면 그 htpasswd 줄을 지운다.
7. 다른 host의 프로그램(예: 서버 B)을 `/search` API에 연결한다. 그 host에서 프로그램을 실행하는
   계정과 런타임(Windows native, WSL, Node, Python 등) 기준으로 한다.
   1. 이름 해석: `searxng.${DEFAULT_URL}`이 서버 A의 LAN 주소로 풀리는지 확인한다. LAN DNS가 없으면
      그 정확한 이름 한 줄을 hosts에 넣는다(wildcard는 hosts에서 동작하지 않는다).
   2. TLS 신뢰: HOME의 공개 `rootCA.pem`만 옮기고 CA private key는 옮기지 않는다. 런타임마다
      신뢰 저장소가 다르다. Windows native는 현재 사용자 신뢰 루트, WSL·Linux는
      `/usr/local/share/ca-certificates/`와 `update-ca-certificates`, Node는 `NODE_EXTRA_CA_CERTS`,
      Python `requests`는 `REQUESTS_CA_BUNDLE`을 쓴다. TLS 검증을 끄지 않는다.
   3. 자격 전달: 사용자 이름은 `.env`의 `SEARXNG_API_USERNAME`, 비밀번호는 `AI-011` 파일 값이다.
      화면·채팅·명령 인자를 거치지 않게 그 host에서 SSH로 받아 바로 권한 0600 파일에 쓴다.
      Windows에서는 사용자 전용 폴더에 두고 `icacls`로 그 사용자만 읽게 한다.
   4. 프로그램 설정: base URL은 `https://searxng.${DEFAULT_URL}`, 요청은
      `/search?q=<검색어>&format=json`이다. Basic 인증 header를 첫 요청부터 보내야 한다.
      `searxng-api` router는 `Authorization: Basic` header가 있는 요청만 받고, header 없는 요청은
      SSO router로 가서 302 로그인 HTML을 받는다. 401 challenge를 기다린 뒤에야 자격을 보내는
      client는 실패하므로 preemptive Basic으로 설정한다.
   5. 확인: 그 host·그 계정에서 자격 없이 302, 틀린 자격 401, 올바른 자격 200과 JSON `results`를
      받는다. 302 HTML이나 잘린 JSON은 성공이 아니다.
   6. 회전 뒤: 6단계로 값을 바꾸면 이 host의 파일도 3번 방법으로 다시 받고 5번으로 확인한다.
   7. Basic header를 설정할 수 없는 client(예: OpenClaw SearXNG plugin은 `baseUrl`만 받는다):
      그 host의 `127.0.0.1`에만 listen하는 작은 프록시가 비밀번호 파일에서 header를 붙여
      `GET /search`만 HOME으로 전달하고, 다른 경로는 404로 거부한다. 프록시는 요청마다 파일을
      읽어 회전 뒤 재시작이 필요 없고, 응답 코드만 기록한다. client의 base URL은
      `http://127.0.0.1:<port>`이다. HOME·Traefik route는 바꾸지 않는다.
      서버 B의 프록시 port는 `8889`다(`%USERPROFILE%\.searxng\searxng-basic-proxy.cjs`, log의
      `searxng proxy on 127.0.0.1:8889`). OpenClaw SearXNG plugin의 `baseUrl`은
      `http://127.0.0.1:8889`이다. `8890`은 HOME이 자기 loopback에 게시한 SearXNG port라 서버 B에서는
      아무것도 듣지 않는다(2026-11-29 OpenClaw `provider_error`의 원인). 확인은 서버 B에서
      `curl.exe -s -o NUL -w "%{http_code}" "http://127.0.0.1:8889/search?q=test&format=json"`이
      200이고, 같은 시각 HOME Traefik log에 `192.168.0.22`의 `searxng-api` 200이 남는 것이다.
   8. Windows에서 loopback 프록시를 배경으로 운영한다. 작업 스케줄러 작업은 부팅 시 시작(`BootTrigger`),
      로그인 없이 창 없이 실행(`S4U`), `cmd` 반복문으로 node가 끝나면 5초 뒤 다시 띄우고, 출력은 프록시 폴더의
      `proxy.log`에 남긴다. 작업 스케줄러의 실패 재시작은 0이 아닌 종료 코드에서 동작하지 않을 수 있어 반복문에
      맡긴다. 관리자 PowerShell에서 실행한다.

      ```powershell
      function Set-LoopbackProxyTask($Name, $Dir, $Script) {
        $node = (Get-Command node).Source
        $ca   = [Environment]::GetEnvironmentVariable('NODE_EXTRA_CA_CERTS','User')
        if (!$ca) { throw "NODE_EXTRA_CA_CERTS (User) is empty" }
        $run  = "`"$node`" `"$Dir\$Script`" >> `"$Dir\proxy.log`" 2>&1"
        $cmd  = "set NODE_EXTRA_CA_CERTS=$ca&& for /l %i in (0,0,1) do (echo %date% %time% start>> `"$Dir\proxy.log`" & $run & timeout /t 5 /nobreak >nul)"
        Unregister-ScheduledTask -TaskName $Name -Confirm:$false -ErrorAction SilentlyContinue
        $a = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c $cmd"
        $t = New-ScheduledTaskTrigger -AtStartup
        $p = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType S4U -RunLevel Limited
        $s = New-ScheduledTaskSettingsSet -ExecutionTimeLimit 0 -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
        Register-ScheduledTask -TaskName $Name -Action $a -Trigger $t -Principal $p -Settings $s -Force | Out-Null
        Start-ScheduledTask $Name
      }
      Set-LoopbackProxyTask "SearXNG loopback proxy" "$env:USERPROFILE\.searxng" "searxng-basic-proxy.cjs"
      ```

      작업을 지워도 이미 실행 중인 node는 남는다. 등록 전에 그 port를 잡은 기존 프로세스를 PID로 확인해 끝내지
      않으면 새 작업은 `EADDRINUSE`로 끝난다. 확인은 작업이 `BootTrigger`·`S4U`·`Running`(267009)이고, port의
      소유 프로세스 부모가 `cmd.exe`이며, loopback 요청이 200이고 서버 A Traefik log에 같은 시각의 `searxng-api`
      200이 있는 것이다. node를 끝내 5초 뒤 새 PID로 다시 듣는지와, 재부팅 뒤 로그인 전 요청도 확인한다.

8. gate를 적용하거나 `searxng-api` router를 옮길 때는 `searxng`, `searxng-gate`, `traefik`을 같은
   단계에서 다룬다. 2026-12-03에 gate만 먼저 띄우자 옛 라벨의 `searxng`와 router 정의가 겹쳐 Traefik이
   `searxng-api`를 버렸고, 틀린 자격도 SSO 302로 빠졌다(약 6분, 다른 host 요청 없음).

   ```bash
   docker compose --profile searxng up -d --no-deps --force-recreate --dry-run searxng searxng-gate
   docker compose --profile searxng up -d --no-deps --force-recreate searxng searxng-gate
   docker compose --profile core up -d --no-deps traefik   # 새 network에 합류할 때만
   docker logs --since 2m traefik 2>&1 | grep 'defined multiple times'   # 출력 없음
   ```

   틀린 값을 담은 권한 0600 netrc 파일로 `/search`를 부르면 401, 자격 없이 부르면 302다(2단계의 netrc 방법).
   `--force-recreate`가 필요하다: 바뀐 것이 bind mount 파일(`searxng_gate.py`, `settings.yml`)뿐이면 Compose는 설정이 같다고 보고 컨테이너를 그대로 두며, 단일 파일 bind mount는 처음 연 파일(inode)을 계속 보므로 `docker restart`로도 새 파일을 읽지 않는다(2026-12-06 10:39 KST 관측: gate 파일 sha256 `24524d43…`가 main `41231a81…`과 달랐다).
9. 엔진 차단을 복구한다.
   1. 기록: 검색어 없이 엔진과 오류 종류만 센다.
      `docker logs --since 1h searxng 2>&1 | grep -oE 'Searx[A-Za-z]+Exception' | sort | uniq -c`와
      `searxng_engines_reliability_total`을 본다. `search.suspended_times`를 0으로 바꾸거나 재시작으로
      suspension을 지우지 않는다. 엔진은 suspension이 끝나면 다음 실제 검색 한 번으로 다시 시도된다.
   2. 대기: gate의 503은 `Retry-After`와 `retry_not_before`를 준다. 그 전에 같은 검색을 반복하지 않는다.
   3. 수동 CAPTCHA: 같은 엔진이 계속 `CHALLENGE_REQUIRED`이면 SearXNG와 같은 공인 출구로 운영자가
      브라우저에서 한 번 푼다([SearXNG 공식 절차](https://docs.searxng.org/admin/answer-captcha.html)).
      서버 B(Windows)의 운영자가 서버 A의 승인된 SSH 계정으로 loopback에만 SOCKS 터널을 연다.

      ```bash
      ssh -N -D 127.0.0.1:18080 <승인된 계정>@192.168.0.13
      ```

      `<승인된 계정>`은 실행할 때 고르는 실제 계정으로 바꾼다. 빈 port인지 먼저 확인한다. 이 터널을
      Traefik이나 LAN에 게시하지 않는다. 전용 임시 브라우저 프로필에서 SOCKS5 `127.0.0.1:18080`과
      원격 DNS를 쓰고, 공인 IP 확인 페이지가 서버 A의 출구와 같은지 본 뒤 그 엔진의 challenge를 푼다.
      끝나면 터널과 임시 프로필을 닫고 지운다. 개인 브라우저의 쿠키를 컨테이너로 옮기지 않는다.
      엔진이 계정·세션 단위로도 제한하면 IP 복구만으로 성공한다고 보장하지 않으며, 해결되지 않은
      CAPTCHA는 `CHALLENGE_REQUIRED`로 남는다.
   4. 확인: 제한 probe 한 번(무해한 고정 질의)으로 그 엔진의 결과가 돌아오는지 본다. 반복 호출로
      확인하지 않는다.
   5. 승인된 proxy 자격이 없으므로 회전 proxy나 `source_ips`는 설정하지 않는다(NOT_CONFIGURED).
      자격이 생기면 엔진별 고정 프로필, 세션 일관성, 총 시도 수를 정하는 별도 변경으로 다룬다.
10. 설정(엔진, timeout, 연결 수, suspension)을 바꿀 때는 같은 공개 질의 집합(한국어·영어, 일반·기술,
    코드 식별자, 정상 0건, 엔진 장애)으로 전후를 같은 시간대에 측정한다. 동시성 1·2(필요하면 4)로
    시작하고, 분당 약 20회를 넘기면 Google CSE가 429를 내므로 그보다 낮게 유지한다. 성공·결과 수·
    상위 5개 관련성·중복·p50/p95·`unresponsive_engines`·CPU/메모리를 비교한다. 07:00 KST Hermes
    실행 시간은 피한다. 측정 스크립트와 결과 파일은 Task에 숫자를 옮긴 뒤 지운다. 현재 pin에서
    `outgoing.pool_connections`는 엔진별 curl 세션의 `max_clients`이며 전체
    상한은 없다. 검색 한 번이 엔진마다 요청 하나를 보내므로 동시성 4 이하에서는 값을 바꿔도
    차이가 없다.

##### Stop Conditions

`0.0.0.0`이나 LAN 주소 게시, 인증 없는 Traefik route, `search_net`에 승인되지 않은 서비스
합류, 예상 밖 출력, 복구 실패이면 중단한다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

`searxng`가 healthy이고, `docker port searxng`가 `127.0.0.1:8890`만 보이며, 호스트
JSON 호출이 결과를 반환한다. n8n Assistant 검색은 n8n 쪽에서 별도로 확인한다.

###### Evidence
<!-- core-payload-level:4 -->

명령, 시각, health 상태, 결과 건수만 기록한다. 검색어 외 결과 본문은 기록하지 않는다.

##### Unverified Conditions

이 런북이 아직 관찰하지 못한 항목은 다음과 같다.

- 호스트 Hermes가 `searxng-api`로 옮긴 뒤의 검색 성공과 `127.0.0.1:8890` 제거: D-CLIENT(`D-SEARX-H01`).
- 소비자별 htpasswd 사용자 `hermes`·`openclaw`: owner의 파일 생성과 서버 B 전환 전까지는 `SEARXNG_API_USERNAME` 하나가 `openclaw` 몫(분당 6회)을 쓴다.
- 실제 엔진의 CAPTCHA를 SSH SOCKS로 푼 기록은 아직 없다.
- 이름을 바꾼 `search_net`에 n8n main이 합류한 상태의 Assistant 검색: n8n 재생성 뒤 확인이 필요하다.

#### Escalation

##### Next Owner

공개 노출, 승인되지 않은 합류, 복구 실패이면 중단하고 @buenhyden에게 정제된 증거로 넘긴다.

##### Recovery or Forward Repair

자체 영속 데이터가 없으므로 이전 승인 Compose 선언과 image로 되돌린 뒤 재생성한다.
[RUN-0086](../10.platform-and-backup/0086-dependency-version-management.md)의 image 변경 절차를
따른다. 재생성 뒤 health와 JSON 호출을 다시 확인하고, 실패하면 호스트 소비자는 각자의
대체 검색 경로(Hermes는 Firecrawl)로 계속 동작하게 둔 채 에스컬레이션한다.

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
