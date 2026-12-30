---
title: "Qdrant Health and Recovery Triage Runbook"
version: "2.2.2"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-30"
layer: "operations"
artifact_id: "RUN-0034"
parent_ids:
- "GDE-0034"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Qdrant Health and Recovery Triage Runbook

## Trigger and Scope

### Trigger

범위: root에 포함된 Qdrant 서비스의 상태, SSO 뒤의 REST route 전제, 영속 경로, 증거 수집을 파괴적 데이터 작업 없이 점검한다.

이 런북은 health triage와 별도 승인 후 수행할 Qdrant snapshot의 격리 복원 rehearsal 계약을 제공한다. 이번 변경에서 snapshot create/recover API나 storage mutation은 운영 서비스에 실행하지 않았다. 소유자가 실행하는 SSD 이전 절차도 제공한다.

Qdrant single unprivileged service의 상태, `/readyz` healthcheck, SSO 뒤의 REST Traefik route, snapshot path evidence를 수집하고 compose가 보장하는 범위 안에서만 비파괴 조치를 수행한다.

- `qdrant`가 unhealthy, stopped 또는 missing 상태일 때
- `/readyz`가 200을 반환하지 않을 때
- REST route `qdrant.${DEFAULT_URL}`(SSO 뒤) 경계를 확인해야 할 때
- Qdrant operations 문서와 현재 compose evidence를 함께 갱신해야 할 때

### Targets

- Declared parent: [Qdrant Usage Guide](../../01.guides/09.ai-and-search/0034-qdrant.md) (`GDE-0034`)
- Governing authority: [Qdrant Operations Policy](../../02.policies/09.ai-and-search/0034-qdrant.md)
- Subject peers: [Guide](../../01.guides/09.ai-and-search/0034-qdrant.md) (`GDE-0034`), [Policy](../../02.policies/09.ai-and-search/0034-qdrant.md) (`POL-0034`)

- [Compose implementation: infra/04-data/qdrant/docker-compose.yml](../../../../infra/04-data/qdrant/docker-compose.yml)

- [Qdrant snapshots](https://qdrant.tech/documentation/operations/snapshots/)
- [Qdrant migration and recovery](https://qdrant.tech/documentation/migration-recovery-options/)

- [Operations index](../../README.md)
- [Usage guide](../../01.guides/09.ai-and-search/0034-qdrant.md)
- [Operations policy](../../02.policies/09.ai-and-search/0034-qdrant.md)
- [Infra README](../../../../infra/04-data/qdrant/README.md)

## Preflight

### Authority

대상 service는 `qdrant`이며 운영 checkout의 repository root와 승인된 Docker context를 확인한다. API key 파일은 `secrets/data/qdrant/qdrant_api_key.txt`와 `secrets/data/qdrant/qdrant_read_only_api_key.txt`이며 값은 읽지 않고 존재만 확인한다. 책임자는 저장소 소유자 @buenhyden이다.

대상 service는 `qdrant`이며 승인된 Docker context 확인과 기동·정지·upgrade 승인은 Stop Conditions의 `Execution and stop boundary`에 있다. API key 파일은 `secrets/data/qdrant/qdrant_api_key.txt`와 `secrets/data/qdrant/qdrant_read_only_api_key.txt`이며 값은 읽지 않고 존재만 확인한다(Environment). 에스컬레이션 대상은 저장소 소유자 @buenhyden이다(Escalation).

### Environment

먼저 다음을 확인한다.

- [ ] 루트 compose에서 `infra/04-data/qdrant/docker-compose.yml`가 active include인지 확인한다.
- [ ] `secrets/data/qdrant/qdrant_api_key.txt`와 `secrets/data/qdrant/qdrant_read_only_api_key.txt`가 있고 비어 있지 않은지 값을 읽지 않고 확인한다(`test -s`).
- [ ] collection delete, snapshot recovery, volume replacement, cluster repair가 필요한 경우 이 런북을 중단하고 에스컬레이션한다. 소유자가 직접 실행하는 [SSD 이전](#ssd-이전-pol-0102-r21)만 예외다.
- [ ] 모든 명령 출력은 요약으로 기록하고 application data payload는 기록하지 않는다.

## Procedure

### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | compose 렌더링을 확인한다 | `docker compose --profile qdrant config --quiet`가 통과한다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | 서비스 상태를 확인한다 | `qdrant`가 running 또는 healthy 상태다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 3 | 최근 로그를 확인한다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 4 | REST readiness를 확인한다 | `/readyz`가 200 response evidence를 제공한다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | read-only collection inventory를 확인한다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 6 | 컨테이너가 stopped이고 데이터 작업이 불필요하면 compose로 재기동한다 | 문서에 기록 없음 | 데이터/소유권/credential이 불명확하면 중단하고 @buenhyden에게 escalation |
| 7 | Planned Isolated Restore Rehearsal: 사전 승인 후 source version, collection, alias, point count, snapshot 범위, free disk를 기록한다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 8 | Planned Isolated Restore Rehearsal: snapshot을 생성하고 manifest/checksum과 함께 보호한다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 9 | Planned Isolated Restore Rehearsal: production과 분리된 fresh target을 준비하고 free disk와 target collection 부재를 확인한다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 10 | Planned Isolated Restore Rehearsal: snapshot type에 맞는 upstream recovery 절차 하나만 사용한다 | 문서에 기록 없음 | `force`는 별도 승인 없이 쓰지 않고 중단하여 @buenhyden에게 escalation |
| 11 | Planned Isolated Restore Rehearsal: `/readyz`, collection status/config, alias, point count, search invariant를 검증한다 | 문서에 기록 없음 | version/checksum/count mismatch면 승격하지 않는다 |
| 12 | Planned Isolated Restore Rehearsal: 실패 시 target을 보존하고 정확한 소유 target 삭제는 별도 승인 후 수행한다 | 문서에 기록 없음 | 실패한 target과 증거를 보존하고 @buenhyden에게 escalation |

1. compose 렌더링을 확인한다.

   ```bash
   docker compose --profile qdrant config --quiet
   ```

2. 서비스 상태를 확인한다.

   ```bash
   docker compose ps qdrant
   ```

3. 최근 로그를 확인한다.

   ```bash
   docker compose logs --tail=120 qdrant
   ```

4. REST readiness를 확인한다.

   ```bash
   # 6333 is the default QDRANT_PORT; substitute it if changed.
   docker compose exec qdrant bash -c 'exec 3<>/dev/tcp/127.0.0.1/6333; printf "GET /readyz HTTP/1.0\r\n\r\n" >&3; cat <&3'
   ```

5. read-only collection inventory를 확인한다.

   ```bash
   docker compose exec qdrant bash -c 'exec 3<>/dev/tcp/127.0.0.1/6333; printf "GET /collections HTTP/1.0\r\napi-key: %s\r\n\r\n" "$(tr -d "\r\n" </run/secrets/qdrant_api_key)" >&3; cat <&3'
   ```

6. 컨테이너가 stopped 상태이고 데이터 작업이 필요하지 않은 경우 compose로 재기동한다.

   ```bash
   docker compose --profile qdrant up -d --no-deps qdrant
   ```

#### Remote Program Access (blog-data `vault-notes`)

서버 B의 blog-data는 `qdrant-api` router로만 들어온다. blog-data의 Ollama는 서버 B 로컬 `http://127.0.0.1:11434`이며 Basic 계정이 없다([RUN-0056](0056-ollama.md)).
모든 명령은 서버 A의 저장소 root(`~/data/hy-home.docker`)에서 owner가 실행한다. 값은 화면·인자·로그에 내지 않는다.
아래 code block은 들여쓰기 없이 그대로 붙여 넣는다. heredoc 끝 표시(`PY`)와 Python 줄 앞에 공백이 붙으면 shell이
`heredoc>`에서 멈추므로 Ctrl+C로 취소하고 다시 붙여 넣는다. 아무 파일도 쓰이지 않는다.

**1. 사용자 이름.** `.env`에 `QDRANT_API_USERNAME`(`AI-014`)을 한 번만 추가한다.

```bash
grep -q '^QDRANT_API_USERNAME=' .env || echo 'QDRANT_API_USERNAME="qdrant-api"' >> .env
```

**2. 자격과 hash, 재생성.** 자격(`AI-015`)과 Traefik hash(`INFRA-010`)를 만들고 Traefik과 Qdrant를 다시 만든다. 이미 있는 자격은
덮어쓰지 않는다(회전은 파일을 먼저 지운 뒤 다시 실행한다). Traefik 재생성으로 모든 route가 몇 초 끊기고, Qdrant 재생성은 JWT RBAC를 켠다.

```bash
umask 077
mkdir -p secrets/tools/qdrant
f=secrets/tools/qdrant/qdrant_api_password.txt
h=secrets/auth/traefik/traefik_qdrant_api_htpasswd.txt
u=$(sed -n 's/^QDRANT_API_USERNAME="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' .env)
if [ -z "$u" ]; then echo "QDRANT_API_USERNAME missing in .env"; else
[ -s "$f" ] || openssl rand -hex 24 | tr -d '\n' > "$f"
htpasswd -iBn "$u" < "$f" | head -1 > "$h.new" && chmod 640 "$h.new" && mv "$h.new" "$h" &&
docker compose --profile core up -d --no-deps --force-recreate traefik &&
docker compose --profile qdrant up -d --no-deps --force-recreate qdrant
fi
docker ps --filter name=^traefik$ --filter name=^qdrant$ --format '{{.Names}} {{.Status}}'
```

기대: 마지막 줄에 `traefik`과 `qdrant`가 잠시 뒤 `healthy`로 보인다. `docker inspect qdrant --format '{{range .Config.Env}}{{println .}}{{end}}' | grep -c JWT_RBAC=true`는 1이다.

**3. collection 전용 JWT 두 개.** `vault-notes`만 다루는 token 두 개를 만든다. 플러그인 패널은 읽기 전용(`r`) token을,
색인 CLI는 읽기·쓰기(`rw`) token을 쓴다. 서버 B에는 `qdrant_api_key`(`AI-008`)를 주지 않는다. 이 key는 모든 collection과
snapshot·cluster API를 다루는 관리 key이고, 두 token의 서명 key이기도 하다. `rw` token은 collection을 만들거나 지우지 못하므로
`vault-notes`와 payload index(`path`, `root`)는 미리 있어야 한다(2026-11-28 blog-data가 만들었다). token은 출력하지 않고
0700 임시 디렉터리의 0600 파일로만 쓴다. 출력된 디렉터리 경로는 4·5단계에 쓴다. `exp`가 없으므로 `qdrant_api_key`를 회전할 때만
무효가 된다. 회전하면 두 token을 다시 만들어 전달하고, LLM Wiki의 토큰은 Qdrant 재생성 뒤 `sudo systemctl start hyhome-wiki-tokens.service`로 바로 갱신한다(설치한 경우, RUN-0112). Qdrant가 2단계로 JWT RBAC를 켠 뒤부터 token이 받아들여진다.

```bash
t=$(mktemp -d)
python3 - secrets/data/qdrant/qdrant_api_key.txt "$t" <<'PY'
import base64, hashlib, hmac, json, os, sys
b = lambda x: base64.urlsafe_b64encode(x).rstrip(b"=")
key = open(sys.argv[1], "rb").read().strip()
head = b(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
for name, access in (("vault-notes-read.jwt", "r"), ("vault-notes-write.jwt", "rw")):
    body = b(json.dumps({"access": [{"collection": "vault-notes", "access": access}]}, separators=(",", ":")).encode())
    sig = b(hmac.new(key, head + b"." + body, hashlib.sha256).digest())
    fd = os.open(os.path.join(sys.argv[2], name), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.write(fd, head + b"." + body + b"." + sig)
    os.close(fd)
PY
echo "$t"; ls -l "$t"
```

기대: `vault-notes-read.jwt`와 `vault-notes-write.jwt`가 둘 다 `-rw-------`, 153·155 byte다.

서버 B가 이미 `qdrant_api_key`를 받았다면 먼저 그 key를 회전한다(새 key는 32자 이상, Qdrant 재생성). 그다음 이 단계로 두 token을 새로 만들어
4단계로 전달하고, 서버 B 쪽에서 관리 key를 지우게 한다. 회전으로 이전 key와 이전 token은 모두 무효가 되므로 LLM Wiki의 토큰도 위와 같이 갱신한다.

**4. 전달.** HOME OpenBao에는 서버 B로 보내는 경로가 아직 없으므로([SearXNG runbook](0110-searxng.md) 7단계 3번과 같이)
서버 B가 SSH로 받아 바로 그 사용자만 읽는 파일에 쓴다. 화면·채팅·명령 인자를 거치지 않는다.

| blog-data 변수 | 값 |
| --- | --- |
| `VAULT_SEARCH_QDRANT_BASIC_AUTH` | `qdrant-api:` + `secrets/tools/qdrant/qdrant_api_password.txt`(`AI-014`:`AI-015`) |
| `VAULT_SEARCH_QDRANT_API_KEY` | 3단계 디렉터리의 `vault-notes-write.jwt`(`vault-notes` 읽기·쓰기) |
| `VAULT_RELATED_QDRANT_API_KEY` | 3단계 디렉터리의 `vault-notes-read.jwt`(`vault-notes` 읽기 전용) |

Windows PowerShell 7 예(파일마다 경로와 이름만 바꾼다):

```powershell
$d = "$env:USERPROFILE\.vault-search"; New-Item -ItemType Directory -Force $d | Out-Null
icacls $d /inheritance:r /grant:r "$($env:USERNAME):(OI)(CI)F" | Out-Null
ssh hyunyoun@192.168.0.13 "cat ~/data/hy-home.docker/secrets/tools/qdrant/qdrant_api_password.txt" |
  Set-Content -NoNewline -Encoding utf8NoBOM "$d\qdrant_basic_password"
```

**5. 정리.** 4단계가 끝나면 서버 A에서 3단계 디렉터리만 지운다: `rm -rf "$t"`.

**6. 확인.** 서버 B에서: 맞는 Basic과 `api-key`로 `GET /collections/vault-notes`는 404(처음) 또는 200, 틀린 Basic은 401,
읽기 전용 JWT로 `PUT /collections/vault-notes/points`는 403, `GET /collections`(목록)는 SSO로 302, 서버 B가 아닌 출발지는 403이다.
서버 A에서는 Prometheus의 Qdrant target이 계속 `up`이고 기존 `api-key` 호출이 그대로 되는지도 본다.

Rollback: `qdrant-api` label, `qdrant-api-auth` middleware, `traefik_qdrant_api_htpasswd` secret과 `QDRANT__SERVICE__JWT_RBAC`를 되돌리고
Traefik과 Qdrant를 다시 만든다. `vault-notes` collection은 blog-data가 다시 만들 수 있다.

#### SSD 이전 (POL-0102-R21)

`qdrant-data`를 HDD에서 SSD로 옮긴다. [POL-0102](../../02.policies/10.platform-and-backup/0102-host-storage-placement.md)의 `R7`, `R20`, `R21` 조건이
기록된 뒤 소유자가 서버 A의 저장소 root에서 bash나 zsh로 실행한다. 모든 단계를 같은 shell에서 순서대로 실행한다.
**기대한 `ok` 줄이 나오지 않으면 다음 단계로 가지 않는다.** 3단계나 4단계가 실패하면 5단계로 되돌린다.
blog-data 색인은 2단계 전에 멈추고 `move ok`나 `rollback ok` 뒤에 다시 시작한다. 3단계부터 Qdrant가 멈추며, 2분이 넘으면 `QdrantDown` 경보가 온다.
SSH가 끊겨도 shell이 남도록 `tmux` 안에서 실행하는 것이 좋다.

**1. 준비.** 경로와 함수를 정한다. 아무것도 바꾸지 않는다.

```bash
vol=hy-home-infra_qdrant-data
hdd="$(docker compose config --environment | sed -n 's/^DEFAULT_DATA_DIR=//p')/qdrant"
bak="$hdd/backup"
new="$HOME/fast-volumes/data/qdrant"
dev() { docker volume inspect -f '{{.Options.device}}' "$vol"; }
q() { docker compose exec -T qdrant bash -c 'exec 3<>/dev/tcp/127.0.0.1/6333; printf "%s %s HTTP/1.0\r\napi-key: %s\r\nContent-Type: application/json\r\nContent-Length: %s\r\n\r\n%s" "$1" "$2" "$(tr -d "\r\n" </run/secrets/qdrant_api_key)" "${#3}" "$3" >&3; cat <&3' _ "$1" "$2" "${3:-}" </dev/null; echo; }
state() {
  q GET /aliases | grep -oE '\{"alias_name[^}]*\}' | sort
  q GET /collections | grep -oE '"name":"[^"]+"' | cut -d'"' -f4 | sort | while read -r c; do
    echo "$c $(q POST "/collections/$c/points/count" '{"exact":true}' | grep -oE '"count":[0-9]+')"
  done
}
backup() {
  before=$(state)
  snap=$(q POST /snapshots | grep -oE 'full-snapshot-[0-9-]+\.snapshot' | head -1)
  [ -n "$snap" ] && echo "$before" | grep -q '"count":' &&
    mkdir -p "$bak" && chmod 700 "$bak" &&
    mv "$(dev)/snapshots/$snap" "$(dev)/snapshots/$snap.checksum" "$bak/" &&
    [ -s "$bak/$snap.checksum" ] &&
    echo "$(cat "$bak/$snap.checksum")  $bak/$snap" | sha256sum -c - && echo "backup ok"
}
switch_to() {
  [ -d "$1" ] && docker compose rm -sf qdrant &&
    { ! docker volume inspect "$vol" >/dev/null 2>&1 || docker volume rm "$vol"; } &&
    sed -i -e '/^QDRANT_DATA_DIR=/d' -e '$a\' .env && echo "QDRANT_DATA_DIR=\"$1\"" >> .env &&
    docker compose --profile qdrant up -d --no-deps --wait qdrant && [ "$(dev)" = "$1" ] && echo "switch ok: $1"
}
src=$(dev)
[ -d "$src" ] && [ -d "$hdd" ] && echo "from: $src" && df -h --output=source,avail "$hdd" "$HOME" && docker stats --no-stream qdrant
```

`from:` 뒤의 경로를 따로 적어 둔다. 기대: 그 경로가 HDD이고, `df`의 두 줄이 서로 다른 장치이며, SSD 여유가 25 GiB보다 크다.
snapshot 임시 파일은 컨테이너 메모리 한도(512 MiB)에 드는 `/tmp`를 쓰므로 메모리 여유도 확인한다.

**2. 백업.** 전체 snapshot을 만들어 HDD의 `backup` 폴더로 옮기고 checksum을 확인한다.

```bash
backup; echo "$before"
```

기대: `backup ok`와 collection별 point 수가 나온다.

**3. 중지와 복사.** 멈춘 것을 확인한 뒤에만 비어 있는 새 폴더로 복사하고, 내용과 권한을 비교한다.

```bash
docker compose stop qdrant && [ -z "$(docker compose ps -q --status running qdrant)" ] &&
  [ -n "$src" ] && [ "$src" != "$new" ] && mkdir -p "$new" && [ -z "$(ls -A "$new")" ] &&
  cp -a "$src/." "$new/" && diff -r "$src" "$new" &&
  [ "$(stat -c '%u:%g %a' "$src")" = "$(stat -c '%u:%g %a' "$new")" ] && echo "copy ok"
```

복사가 중간에 끊겼으면 5단계로 서비스를 되살리고, `new`를 비어 있는 다른 폴더로 바꿔 다시 한다.

**4. 전환과 확인.** `.env`만 바꾸면 Compose가 경고를 내고도 **기존 volume을 계속 쓸 수 있다**(Compose 5.7.1에서 확인). 그래서 `switch_to`가
컨테이너와 이 volume 정의 하나를 지우고 새 경로로 만든다. bind volume이므로 정의를 지워도 원래 폴더의 파일은 남는다.

```bash
switch_to "$new" && [ -n "$before" ] && [ "$(state)" = "$before" ] && echo "move ok"
```

기대: `move ok`. 이어서 Obsidian의 "연결 확인"이나 blog-data CLI의 `query`로 실제 검색을 확인하고,
하루 뒤 REST p95·p99(`rest_responses_duration_seconds`)와 쓰기율을 다시 재서 기록한다.

**5. 바로 되돌리기.** 이전 직후에만 쓴다. 이전 뒤에 쓴 내용은 원래 폴더에 없다.

```bash
switch_to "$src" && [ -n "$before" ] && [ "$(state)" = "$before" ] && echo "rollback ok"
```

- `rollback ok`가 나오지 않으면 `dev`, `docker compose ps -a qdrant`, `docker ps -a --filter volume="$vol"`을 본다. `dev`가 원래 경로이면
  `docker compose --profile qdrant up -d --no-deps qdrant`로 시작하고 `healthy`를 기다린다. 다른 컨테이너가 volume을 잡고 있으면 그것이 무엇인지 확인해 멈춘 뒤 5단계를 다시 한다.
- shell을 잃었으면 1단계를 다시 실행하고 `src`를 적어 둔 경로로 고친다. `before`가 없으므로 `switch_to "$src"`만 실행하고, `switch ok:`의 경로와
  `state`의 출력을 적어 둔 경로와 2단계에서 나온 point 수에 맞춰 본다.

**이전 뒤의 운영.**

- 색인을 크게 바꾼 뒤에는 1단계와 2단계를 다시 실행한다. `backup`은 어느 디스크에서 실행해도 snapshot을 HDD에 둔다.
- 나중에 HDD로 돌아갈 때는 1단계 뒤 `new="$hdd/data-return"`으로 바꾸고 2~4단계를 실행한다. 오래된 원래 폴더로 바로 전환하지 않는다.
- 되돌린 뒤 `.env`의 `QDRANT_DATA_DIR`에는 HDD 경로가 그대로 적힌다. `DEFAULT_DATA_DIR`을 바꿔도 이 값은 따라가지 않는다.
- 원래 HDD 폴더는 `backup` snapshot의 [격리 복원](#planned-isolated-restore-rehearsal)이 통과한 뒤 소유자가 따로 결정해 지운다(`POL-0102-R9`, `R10`).

#### Planned Isolated Restore Rehearsal

1. 사전 승인 후 source engine minor version, collection list/config/status, aliases, point-count invariants, snapshot scope/identifier와 free disk를 기록한다. API key가 켜져 있는지도 기록한다.
2. approved collection or full-storage snapshot을 생성하고 `/qdrant/storage/snapshots`에서 manifest/checksum과 함께 보호한다. snapshot API response나 vector payload를 evidence에 복사하지 않는다.
3. production network/route/volume을 공유하지 않는 fresh target을 same minor 또는 upstream이 허용하는 next minor로 준비한다. snapshot 크기의 약 2배 free disk와 absent target collection을 확인한다.
4. collection snapshot recovery API 또는 full-storage startup recovery 중 snapshot type에 맞는 upstream procedure 하나만 사용한다. `force`는 target collision이 명시적으로 검토된 경우에만 별도 승인한다.
5. `/readyz`, collection status/config, aliases, point counts와 representative search invariants를 검증한다. version, checksum 또는 count mismatch면 승격하지 않는다.
6. 실패하면 target을 보존하고, 정확한 소유 target의 삭제는 별도 승인 후 수행한다. production route switch, API key 교체, collection deletion과 [SSD 이전](#ssd-이전-pol-0102-r21) 밖의 volume replacement는 별도 승인 사항이다.

### Stop Conditions

중단 조건은 아래 항목에 기록한다.

#### Execution and stop boundary

대상: `qdrant`. 운영 checkout의 repository root와 승인된 Docker context를 확인한다. static source 점검만 승인된 경우 모든 runtime command는 NOT_RUN이다. raw log, rendered Compose, SQL/문서/벡터 payload, credential URI는 evidence에 붙이지 않고 결과·시간·target·source revision·종료 코드만 요약한다.

기동/정지는 [GDE-0099](../../01.guides/01.common/0099-system-operations.md#selection-and-readiness)와 [POL-0006](../../02.policies/01.common/0006-infrastructure-optimization-governance.md#source-and-lifecycle-boundary)의 consumer 영향·graceful shutdown 계약을 적용한다. 아래 재기동 예시는 정확한 daemon과 의존성 정상 상태를 owner가 승인했을 때만 사용한다. init/key-generator/provisioning job은 DDL·cluster identity·bucket policy를 변경하므로 routine restart 대상에서 제외한다. `--no-deps`는 이미 준비된 dependency를 유지할 때만 쓰며 최초 provisioning을 대신하지 않는다.

Upgrade/config 변경은 declared image/build/entrypoint와 mount를 비교하고 release 호환성·보존된 recovery point를 승인받은 뒤 대상만 적용한다. Git/image rollback은 schema/data/credential rollback이 아니다. 예상 health와 실제 사용자 기능이 다르거나 data/backup/ownership/credential이 불명확하면 중단하고 @buenhyden에게 scope·실패 신호·다음 검토를 전달한다. 실패한 복원 target과 증거는 보존하며 cleanup은 원래 기록한 identity를 확인한 소유 artifact만 별도 승인한다. 새로운 restore executor·client·network를 즉석에서 만들지 않는다.

## Verification

### Expected Results

#### Verification Steps

- `docker compose ps qdrant`에서 `qdrant`가 running 또는 healthy 상태인지 확인한다.
- `/readyz`가 200 response evidence를 제공하는지 확인한다.
- `docker compose --profile qdrant config --quiet`가 통과하는지 확인하고, source Compose에서 `qdrant-data:/qdrant/storage:rw`와 `/qdrant/storage/snapshots`가 유지되는지 비교한다.

#### Evidence

- 명령 이름, pass/fail 상태, service 상태, image tag, 민감 정보를 제거한 log, route label과 readiness 요약을 기록한다.
- vector payload, collection data, credential 또는 mutation API body는 기록하지 않는다.
- 문제가 container health, REST route, network 내부 gRPC, 영속성 또는 snapshot-path 증상 중 어디와 관련되는지 기록한다.

#### Observability and Evidence Sources

- **Logs**: `docker compose logs --tail=120 qdrant`
- **Health**: `/readyz` and compose healthcheck
- **Route**: Traefik HTTP labels on `qdrant` with SSO; no gRPC route
- **Config**: `docker compose --profile qdrant config --quiet`

### Unverified Conditions

이 런북이 아직 관찰하지 못한 항목은 다음과 같다. 문서는 이번 변경에서 snapshot create/recover API나 storage mutation을 실행하지 않았다고 기록하며, static source 점검만 승인된 경우 모든 runtime command는 `NOT_RUN`이다.

- Planned Isolated Restore Rehearsal 전체(snapshot 생성, fresh target 복원): 별도 승인 후 격리 target에서 `/readyz`, collection status/config, alias, point count가 source와 일치하는 증거가 필요하다.
- SSD 이전: 2026-12-25 합성 데이터 검증에 이어 2026-12-26 운영 `qdrant-data`를 SSD(`/home/hyunyoun/data/docker-ssd/qdrant/data`)로 전환하고 `vault-notes` 1/1(10,631 points) 복구 및 `up{job="qdrant"}=1`을 확인했다. HDD 전체 snapshot(`full-snapshot-2026-12-26-09-59-11-1.snapshot`, 250 MiB, SHA-256 일치)을 `/home/hyunyoun/storage/volumes/data/qdrant/backup`에 생성했다. 옮긴 snapshot의 격리 복원은 아직 실행하지 않았다(`NOT_RUN`).
- compose 재기동(6단계): owner 승인 후 `docker compose ps qdrant`에서 running 또는 healthy를 관찰해야 한다.
- 1~5단계 runtime 점검: 이 문서에는 실행 결과가 기록되어 있지 않다. `docker compose --profile qdrant config --quiet` 통과와 `/readyz` 200 기록이 필요하다.

## Escalation

### Next Owner

restart 후에도 `/readyz`가 실패하거나, log에 storage 손상이 나타나거나, route label이 예상한 compose와 다르거나, API key가 없어 client가 401을 받거나, data 작업이 필요하면 저장소 소유자 @buenhyden에게 에스컬레이션한다. 민감 정보를 제거한 log, 렌더링된 compose evidence, service 상태와 시도한 단계를 포함한다.

### Recovery or Forward Repair

데이터 복구는 위 planned isolated rehearsal로만 검증한다. 이번 변경에서는 운영 서비스에 snapshot mutation, collection restore/delete, volume replacement와 route change를 실행하지 않았다.

1. 이 Runbook의 runtime 복구는 evidence 수집 후 `docker compose --profile qdrant up -d --no-deps qdrant`를 실행하는 범위로 제한한다. 소유자가 실행하는 [SSD 이전](#ssd-이전-pol-0102-r21)은 그 절차를 따른다.
2. 실패한 isolated target과 전용 volume을 보존하고, 정확한 소유 target의 삭제는 별도 승인 후 수행한다. source service, snapshot과 tracked volume은 변경하지 않는다.
