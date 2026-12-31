---
title: 'LLM Wiki Operations Runbook'
version: 0.6.13
type: operation/runbook
status: draft
owner: '@buenhyden'
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: operations
artifact_id: RUN-0112
created: '2026-11-30'
next_review_at: '2027-05-28'
---

# LLM Wiki Operations Runbook

## Trigger and Scope

### Trigger

`alert_rules.local.wiki.yml`의 경보가 울리거나, 독립 LLM Wiki(project `hy-home-llm-wiki`)의 데이터를 복원해야 할 때 씁니다. 목표는 원인을 좁혀 회복시키고, 회복하지 못하면 공개 세대를 그대로 두고 다음 소유자에게 넘기는 것입니다.

### Targets

서버 B Ollama와 임베딩 모델, Wiki 앱이 보내는 지표, dev-pg의 Wiki DB, Qdrant의 Wiki 세대와 alias가 대상입니다. Wiki 앱 코드와 container는 Wiki workspace가 소유하므로 여기서는 상태 확인과 Docker 쪽 자원만 다룹니다. 계약은 `infra/09-platform-ops/project-registration/wiki-consumer/operations-contract.json`, 경보 규칙은 `infra/06-observability/prometheus/config/alert_rules/alert_rules.local.wiki.yml`, 서버 B 모델 자체의 복구는 [Ollama 런북](0056-ollama.md)이 소유합니다.

## Preflight

### Authority

읽기 확인은 운영자가 바로 할 수 있습니다. 서비스 재시작, alias 전환, DB 복원, dead letter 재처리는 각각 소유자 승인이 필요합니다. 필요한 비밀은 이름으로만 다룹니다: `qdrant_api_key`(관리 키, 서버 A 전용), `dev_pg_admin_password`, Wiki AppRole의 secret ID. 값은 출력하지 않습니다.

### Environment

경보 이름, 시작 시각, 마지막 검증 세대와 현재 alias가 가리키는 collection을 먼저 적습니다. 복원 전에는 원본을 덮지 않을 독립 대상을 준비합니다.

## Procedure

### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 경보별 첫 확인(아래 표) | 원인이 의존 서비스인지 Wiki 앱인지 나뉨 | 둘 다 아니면 Wiki 앱 소유자에게 넘김 |
| 2 | 서버 B가 꺼져 있으면 켤지 소유자에게 확인. 꺼져 있어도 단어 검색은 되며 경보는 없음 | `ollama_up`이 1로 돌아옴 | [Ollama 런북](0056-ollama.md)으로 넘김. A에 대체 모델을 띄우지 않음 |
| 3 | 모델 누락이면 같은 digest로 다시 받음 | `ollama_model_info{model_name="embeddinggemma-2:740m-q8_0"}` 복귀 | digest가 다르면 새 세대 재색인으로 전환 |
| 4 | 색인 지연·오류면 마지막 수집의 PARTIAL 사유 확인 | 원인 제거 뒤 새 세대가 검증되고 alias 전환 | 공개 세대를 유지하고 Wiki 앱 소유자에게 넘김 |
| 5 | dead letter는 사유를 확인하고 승인 뒤 같은 멱등키로 재처리 | 작업이 succeeded와 검증된 receipt로 끝남 | 재처리하지 않고 사유를 기록 |
| 6 | 데이터 복원이 필요하면 아래 복원 순서를 따름 | 독립 대상에서 digest와 조회가 맞음 | 원본을 건드리지 않고 중단 |

| 경보 | 먼저 확인할 것 |
| --- | --- |
| `WikiEmbeddingModelMissing` | `curl -s http://192.168.0.22:11434/api/tags`에 `embeddinggemma-2:740m-q8_0`과 기록된 digest가 있는지 |
| `WikiQdrantTokenEnding` | `systemctl list-timers hyhome-wiki-tokens.timer`, `journalctl -u hyhome-wiki-tokens`. 아래 "Qdrant 토큰 갱신" |
| `WikiTelemetryLost` | Wiki 앱 container 상태와 Alloy의 Wiki OTLP 수신기 |
| `WikiJobBacklogStale` | n8n dispatch 실행 기록, 앱 worker, 서버 B의 `ollama_up` |
| `WikiDeadLetterJobs` | dead letter 사유. 자동 재처리하지 않습니다. 사유가 `FOLDER_SHRANK`나 `FOLDER_WAS_MISSING`이면 수집이 자료를 잊지 않으려고 멈춘 것이니, 먼저 `/home/hyunyoun/storage/wiki-library`의 디스크와 연결을 봅니다. 아래 "자료 폴더와 앱의 토큰" |
| `WikiIndexStale` | 마지막 검증 세대와 수집 PARTIAL 사유 |
| `WikiRetrievalErrorRate` | Qdrant·dev-pg 경보와 앱 로그의 SEARCH_ERROR 원인 |
| `WikiAuthUnavailable` | dev-pg 상태. 호출자와 token hash는 Wiki DB에 있으며, 이전 허용 cache로 응답하지 않습니다 |

#### 자료 폴더와 앱의 토큰

- 원본은 `/home/hyunyoun/storage/wiki-library`에 있습니다. 앱이 보낸 파일은 `documents`에 `wiki-api`만 쓰고 `wiki-worker`는 읽기만 합니다. 앱에서 지우거나 바꾼 옛 파일은 `trash`에 30일 남습니다. 앱에는 아직 지우기 권한(`document:remove`)이 없습니다. 휴지통이 없는 판(`ad9758a`보다 앞)으로 되돌리려면 그 권한을 먼저 거둡니다. 백업과 복원은 [RUN-0021](../10.platform-and-backup/0021-backup-and-restore.md)이 소유하며 R2에는 두지 않습니다.
- 폴더에 `.hyhome-folder-was-missing`이 있으면 폴더가 사라졌다가 빈 채로 만들어진 것입니다. 수집은 멈춰 있습니다. 파일을 복원한 뒤 소유자가 이 표시를 지웁니다.
- 두 토큰이 2027-03-31에 끝납니다. 앱의 `receiver-library`는 Wiki에서 새로 발급하고, `llm-wiki`의 `firecrawl-gate` 토큰은 소유자가 gate의 소비자 목록과 `wiki-runtime/capture/key`를 함께 바꿉니다. gate 토큰이 끝나면 링크 읽기만 401로 실패하고 PDF와 검색은 계속됩니다.

#### Qdrant 토큰 갱신

Wiki API와 Worker의 Qdrant 토큰은 두 시간 뒤 만료됩니다. `hyhome-wiki-tokens.timer`가 30분마다 새 토큰을 만들어 바꿔 넣고, Wiki는 재시작 없이 새 파일을 읽습니다. 소유자가 한 번 설치하며 단계마다 승인합니다. 명령은 저장소 루트에서 실행하고, 유닛은 이 체크아웃의 스크립트를 부르므로 먼저 `main`이 병합된 상태여야 합니다. 폴더 `/home/hyunyoun/.local/share/hy-home/wiki-runtime`은 Wiki의 `WIKI_SECRETS`이고(Compose는 `~`를 풀지 않으므로 전체 경로로 적습니다), 그룹 번호 `WIKI_SECRETS_GID`는 이 폴더의 그룹(1000)입니다.

```bash
install -d -m 0750 ~/.local/share/hy-home/wiki-runtime/{,qdrant-reader,qdrant-collector}
sudo install -o root -g root -m 0644 infra/04-data/qdrant/provision/hyhome-wiki-tokens.service infra/04-data/qdrant/provision/hyhome-wiki-tokens.timer /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now hyhome-wiki-tokens.timer && sudo systemctl start hyhome-wiki-tokens.service
stat -c '%a %g %s' ~/.local/share/hy-home/wiki-runtime/qdrant-*/key   # 640 1000, 0보다 큰 크기
```

- 위 `stat`은 권한만 보여 줍니다. 토큰이 통하는지는 Wiki가 켜진 뒤와 키를 회전한 뒤에 각 컨테이너에서 확인합니다. 상태 번호만 출력하며 둘 다 200이어야 합니다. 경보는 토큰을 쓴 시각만 알고, 토큰이 거부되는 것은 모릅니다.

  ```bash
  for c in wiki-api:hy-home-llm-wiki wiki-worker:hy-home-llm-wiki-g0001; do
    docker compose -p hy-home-llm-wiki exec -T "${c%%:*}" python -c 'import sys, urllib.request as u; r = u.Request("http://qdrant:6333/collections/" + sys.argv[1] + "/points/count", b"{}", {"Content-Type": "application/json", "Authorization": "Bearer " + open("/run/qdrant/key").read()}); print(u.urlopen(r).status)' "${c##*:}"
  done
  ```

- 이 폴더는 백업하지 않습니다. 토큰은 다시 만들고, 같은 폴더의 DB 주소 파일 두 개는 `dev_pg_hy_home_llm_wiki_*` 비밀번호로 다시 씁니다(0640, 그룹 1000).
- 토큰의 내용은 출력하지 않습니다. 만료 시각은 지표 `hyhome_wiki_qdrant_token_expiry_timestamp_seconds`로 봅니다.
- 실패하면 옛 토큰이 남고 30분 뒤 다시 시도합니다. 고친 뒤 `sudo systemctl start hyhome-wiki-tokens.service`로 바로 갱신합니다.
- Worker의 토큰이 만료된 동안 세 번 실패한 수집은 되살아나지 않으므로 Wiki에서 다시 맡깁니다.
- `qdrant_api_key`를 회전했으면 Qdrant를 다시 만든 뒤 바로 갱신합니다.
- 되돌리려면 `sudo systemctl disable --now hyhome-wiki-tokens.timer` 뒤에 설치한 두 유닛과 `hyhome_wiki_qdrant_token.prom`을 지우고 `sudo systemctl daemon-reload`를 실행합니다. Wiki의 토큰은 두 시간 안에 끝나고, 경보는 하루 동안 울립니다.

#### DB 발급

발급 job에는 Compose 서비스가 없어 아래처럼 한 번 실행합니다. 다시 실행해도 비밀번호와 자료는 바뀌지 않습니다. 비밀번호 파일 세 개(0640)와 `WIKI_SECRETS`의 주소 파일 두 개는 소유자가 만들고, 내용은 출력하지 않습니다.

```bash
P=$PWD/secrets/db/dev-pg
docker run --rm --network dev_data_net --read-only --tmpfs /tmp --cap-drop ALL --user 1000:1000 --entrypoint python3 \
  -v "$PWD/infra/04-data/dev-db/pg/provision:/work:ro" \
  -v "$P/admin_password.txt:/run/secrets/dev_pg_admin_password:ro" \
  -v "$P/hy_home_llm_wiki_migrator_password.txt:/run/secrets/dev_pg_hy_home_llm_wiki_migrator_password:ro" \
  -v "$P/hy_home_llm_wiki_runtime_password.txt:/run/secrets/dev_pg_hy_home_llm_wiki_runtime_password:ro" \
  -v "$P/hy_home_llm_wiki_reader_password.txt:/run/secrets/dev_pg_hy_home_llm_wiki_reader_password:ro" \
  "$(docker inspect dev-pg --format '{{.Config.Image}}')" -B /work/project.py /work/hy-home-llm-wiki.json
```

#### 진단 신호 연결

Wiki의 추적, 로그, 지표는 Alloy의 전용 수신기가 받습니다. 처음 한 번만 하며, 단계마다 승인합니다. 토큰 값은 출력하지 않습니다.

**순서를 바꾸지 않습니다.** Alloy는 이 체크아웃의 설정 파일을 바로 읽습니다. 토큰 파일이 연결되지 않은 컨테이너가 새 설정으로 재시작되면 Alloy가 뜨지 못해 모든 수집이 멈춥니다. 2번과 3번 사이에는 Alloy와 호스트를 재시작하지 않습니다.

1. 소유자가 같은 토큰을 두 곳에 만듭니다.

   ```bash
   T=secrets/observability/alloy/wiki_otlp_token.txt
   (umask 027; set -C; openssl rand -hex 32 | tr -d '\n' > "$T") && test -s "$T" \
     && install -m 0640 -g 1000 "$T" /home/hyunyoun/.local/share/hy-home/wiki-runtime/otlp_token
   stat -c '%a %g %s %n' "$T" /home/hyunyoun/.local/share/hy-home/wiki-runtime/otlp_token
   ```

   두 줄 모두 `640 1000 64`여야 합니다. 0바이트 파일이 남았으면 지우고 다시 만듭니다.
2. 이 저장소의 체크아웃을 수신기가 있는 `main`으로 갱신합니다.
3. 바로 `alloy`를 다시 만듭니다. `wiki_otlp_net`이 함께 생기고, 그동안 로그와 추적 수집이 잠시 멈춥니다.
4. LLM Wiki 저장소에서 `compose.shared.telemetry.yaml`을 더해 켭니다. 환경 파일에 `WIKI_OTLP_URL=http://alloy:4324`와 `WIKI_OTLP_NETWORK=wiki_otlp_net`을 적습니다.
5. Prometheus에서 `wiki_build_info`가 `instance` `api`와 `worker`로 하나씩 보이는지 확인합니다.

지표가 들어온 뒤 이틀 넘게 새 수집이 없으면 `WikiIndexStale`이 울립니다. 매일 수집하기 전에는 이 경보가 장애를 뜻하지 않습니다. 되돌리려면 `compose.shared.telemetry.yaml`만 빼고 다시 켭니다. `compose.shared.revocations.yaml`을 빼면 철회가 파일에 적히지 않습니다. 그러면 `WikiTelemetryLost`가 하루 동안 울립니다.

#### 철회 기록

Wiki는 철회할 때마다 DB와 `/home/hyunyoun/.local/share/hy-home/wiki-revocations/revocations.jsonl`에 함께 적습니다. 파일이 없거나 둘이 다르면 `503 RECOVERY_UNCERTAIN`으로 닫힙니다. 폴더는 2770, 파일은 0660, 그룹 1000이며 매일 밤 백업의 host set에 들어갑니다(2026-12-31 백업의 로컬 snapshot에서 파일을 확인함, 그날 R2 복사는 용량 상한으로 거부됨, [RUN-0021](../10.platform-and-backup/0021-backup-and-restore.md)). 아래 명령은 배포한 커밋의 Compose 파일 네 개로 실행합니다. `callers`도 같은 네 파일로 실행해야 철회가 파일에 적힙니다. `compose.shared.private.yaml`은 비공개 저장소를 읽는 GitHub 토큰을 수집기에만 붙입니다. 이 파일을 빼고 켜면 수집기가 비공개 저장소를 읽지 못합니다.

```bash
W=/home/hyunyoun/data/hy-home.llm-wiki
wiki() { docker compose --env-file "$HOME/.local/share/hy-home/wiki-compose.conf" \
  -f "$W/compose.shared.yaml" -f "$W/compose.shared.telemetry.yaml" -f "$W/compose.shared.revocations.yaml" \
  -f "$W/compose.shared.private.yaml" "$@"; }
wiki run --rm --no-deps wiki-migrate python -m hy_home_llm_wiki.revocations status
```

| 명령 | 쓰는 때 |
| --- | --- |
| `status` | 양쪽, 파일에만, DB에만 있는 수를 봄. 다르면 종료 코드 1 |
| `apply` | DB를 복원한 뒤 항상. 파일에만 있는 철회를 다시 적용하고 모든 브라우저 로그인을 끝냄 |
| `record` | DB를 복원하지 않았고 파일만 잃었을 때. DB에만 있는 철회를 파일에 적음. 복원한 DB에 쓰면 되살아난 철회를 놓침 |

파일은 DB와 같은 날의 것이 아니라 남아 있는 가장 새 것을 씁니다. 서버의 원본이 살아 있으면 백업본으로 덮지 않습니다.

#### 복원 순서

복원 순서는 다음과 같습니다.

1. Wiki DB를 독립 대상에 복원합니다. 새 서버라면 먼저 발급 job으로 역할 네 개(`hy_home_llm_wiki_owner`, `_migrator`, `_runtime`, `_reader`)를 만듭니다. 하나라도 없으면 `pg_restore`가 그 역할의 권한을 주다가 실패합니다. pgBackRest는 cluster 전체를, 논리 백업은 관리자 `pg_dump --clean --if-exists -n llm_wiki`를 씁니다. `-n` 없이 뜨면 `timescaledb` 확장이 함께 들어가, 그 확장이 없는 서버에서는 복원 오류가 납니다. reader 역할은 표를 읽을 권한이 없어 dump에 쓰지 않습니다. 발급 job은 Wiki 표의 권한을 주지 않으므로, 역할을 다시 만든 뒤에는 Wiki의 마이그레이션을 다시 실행합니다.
2. 행 수와 digest를 원본 시점 기록과 비교합니다.
3. 스키마를 최신으로 올린 뒤(`python -m hy_home_llm_wiki.migrate`) tombstone을 먼저 적용합니다. 복원 시점 뒤에 철회한 원천, 끝낸 토큰과 권한이 되살아나므로, API를 열기 전에 위 "철회 기록"의 `apply`로 다시 철회합니다. `apply` 전에는 모든 요청이 `503 RECOVERY_UNCERTAIN`이며, 이것은 고장이 아니라 정상입니다. 철회 기록 파일도 백업본뿐이면 그 뒤의 철회는 알 수 없습니다. 이때는 `apply` 뒤에 모든 호출자의 토큰을 `callers end <호출자>`로 끝내고, 권한을 접근 정책대로 다시 준 뒤(`deny --all`, `allow`) 새 토큰을 발급하며, 그 사이에 철회한 원천이 있었는지 소유자가 확인합니다. 복원본에 남은 옛 권한이나 철회된 본문이 되살아나면 멈춥니다.
4. 살아 있는 chunk만 새 세대 collection으로 재생성합니다(`collection.py --generation-only`).
5. alias 원장(`~/.hy-home-qdrant-alias.fence.json`)은 백업하지 않으며 복원본으로 덮지 않습니다. 원장을 잃었다면 그 전에 발급된 게시자 lease가 모두 만료된 뒤에만 `--init-fence`로 다시 만듭니다. 새 원장은 토큰 0에서 시작하므로, 그 전에 만들면 이미 쓴 토큰보다 낮은 늦은 게시자를 막지 못합니다.
6. alias를 연결합니다. 독립 복원 대상처럼 alias가 없으면 spec의 `collection`을 복원한 세대로 두고 `collection.py <spec>`으로 alias를 만듭니다. alias가 이미 있으면 검증한 세대로 전환합니다(`collection.py --switch-from <이전> --switch-to <새> --fence <토큰>`). 게시자 lease의 fencing 토큰이 원장의 가장 큰 값 이하이면 늦은 게시자로 보고 쓰기 전에 거부합니다. 원장은 처음 한 번 `--init-fence`로 만들고, 원장이 없으면 전환하지 않습니다. 결과가 "sent but not confirmed"이면 alias를 읽어 실제 세대에서 새 토큰으로 이어 갑니다. 전환은 단일 게시자 잠금(`--lock-file`) 안에서 직전에 alias를 다시 읽고, 다른 세대로 바뀌었거나 index 자료형이 다르면 아무것도 바꾸지 않고 멈춥니다. 출력 receipt의 `observed`가 새 세대인지 기록합니다. 기존 collection이나 alias를 지우고 다시 만드는 복구는 하지 않습니다.
7. n8n DB(관리 PostgreSQL)를 복원했다면 dispatch 흐름을 다시 켜기 전에 열린 송신 의도(`wiki_dispatch_intent`, `state=open`)를 모두 `last_outcome=unknown`으로 바꿉니다. 복원본의 의도는 Wiki 작업 저장소보다 오래됐을 수 있으므로, 다시 보내기 전에 멱등키로 먼저 조회하게 합니다.
8. 허용 조회와 거부 조회를 함께 실행하고, 같은 멱등키 작업이 다시 적용되지 않는지 확인한 뒤 소비자를 전환합니다.

### Stop Conditions

digest가 다르거나, 삭제된 본문이 조회되거나, 독립 대상이 아닌 원본에 쓰기가 필요하면 멈춥니다. 서버 B가 회복되지 않은 상태에서 새 세대를 공개하지 않습니다.

## Verification

### Expected Results

경보 해제 시각, 공개 세대와 alias, 복원 digest와 조회 결과를 Task에 기록합니다. 비밀값과 렌더링된 설정 전체는 기록하지 않습니다.

### Unverified Conditions

Wiki는 2026-12-30 14:00 무렵에 켜졌고, 같은 날 두 번 바뀌었습니다. 17:54~17:56에 커밋 `a6ae9fc`의 이미지(DB 0014), 19:31~19:33에 `27fabad`의 이미지(DB 0015)입니다. 둘 다 DB를 바꾸는 배포라서 멈춘 뒤 `pg_dump -Fc -n llm_wiki`로 Wiki DB만 백업하고 표마다 행 수를 비교한 다음 진행했습니다. 되돌릴 때는 이미지와 DB를 함께 되돌리고 철회 기록 파일은 되돌리지 않습니다. `apply`와 이 dump의 복원은 운영에서 해 보지 않았습니다. 2026-12-31 00:32~00:33에는 DB를 바꾸지 않는 `b24245e`로 바꿨습니다. 이 판부터 `wiki_jobs_dead_letter_total`은 `NotEmbedded`로 끝난 작업을 세지 않습니다. 같은 날 10:25:05~10:26:39에는 `19a5bf2`(DB 0016)로 바꿨습니다. 멈춘 뒤 `wiki-db-1231-1025.dump`(sha256 `530895a9189b58a1ff9022776b6522c9f696e484e9d7315e7b0313ed47d409cd`)를 만들고 표 26개의 행 수 34,801개가 DB와 같은 것을 확인한 다음 진행했습니다. Qdrant의 벡터는 dump에 없습니다. 앱 지표 경보와 실제 장애에서 알림이 가는 경로는 관찰하지 않았고, 규칙은 promtool로만 확인했습니다. 복원은 같은 날 Wiki 담당이 DB 사본과 빈 임시 Qdrant로 한 번 연습했습니다. 내용이 해시까지 같았고, 세대 전환과 되돌리기가 됐으며, 이미 쓴 fence는 거부됐다고 보고했습니다. 2026-12-31에는 Wiki 담당이 `wiki-db-1230-1932.dump`(DB 0014)를 외부와 끊긴 임시 DB에 복원했습니다. 역할 만들기, `pg_restore`, `b24245e`의 이전(0015), `apply`, API 시작 순서였고, 백업 뒤에 끝낸 토큰은 `apply` 뒤에도 401이었다고 보고했습니다. Obsidian 플러그인은 2026-12-31부터 관련 노트를 Wiki에서만 받으므로, Wiki가 멈추면 관련 노트도 비게 된다고 합니다. 실제 경보 한 번이 관찰되면 확인됩니다. 같은 날 14:09~14:10에 `3c6899f`(DB 0017), 15:18~15:19에 `2c2998f`(DB 0019)로 바꿨습니다. 16:21에는 `ed757da`(DB 0020), 16:45~16:46에는 휴지통이 든 `ad9758a`(DB 0020)로 바꿨고, 지금 도는 배포는 이것입니다. 되돌릴 때는 `ed757da` 이미지와 `wiki-db-1231-1645.dump`(sha256 `b583c95b5a41b20b3b401ace7dc99efd246a6d2fab62f4a99f910fc7e6d71eed`)를 쓰며, 이 dump의 복원은 해 보지 않았습니다. `2c2998f`부터 hy-home.receiver 앱이 PDF와 링크를 보낼 수 있습니다. `3c6899f`와 `2c2998f` 때는 멈춘 뒤 DB를 백업했고 문서 1,602건이 그대로였습니다(Wiki 담당의 확인). PC에서 gateway를 거친 실제 전송은 아직 해 보지 않았습니다.

통합 준비 상태와 담당(2026-12-03 관측). 공개 checker(`check-wiki-consumer.py`) PASS는 비공개 준비나 실제 서비스 실행을 뜻하지 않습니다.

| 항목 | 현재 상태 | 담당과 재개 조건 |
| --- | --- | --- |
| blog-data 비공개 준비(`--private-readiness`) | `READY`(2026-12-02, blog-data가 비공개 경로로 준 현재 listing으로 digest를 다시 계산) | listing이나 제공 규칙이 바뀌면 Blog 제공자가 새 listing과 digest를 비공개 경로로 주고, Docker 담당이 비공개 설정을 다시 결속한 뒤 공개 digest를 바꿉니다. 수집기는 이전 수집 목록과 현재 전체 listing을 대조해 빠진 항목을 색인·캐시·인용에서 지운 다음에만 checkpoint를 진행합니다(빈 증분은 이 철회를 보여 주지 않음) |
| 승인 source registry(`source_registry.binding`) | `PLANNED_OUTPUT`; 네 기본 source만 허용 | Wiki 담당이 승인 set의 version과 sha256 digest를 생산한 뒤 Docker 담당이 binding |
| 공유 자원 할당(`wiki-db`, `wiki-vector`) | 2026-12-30에 소유자 승인으로 운영에 만듦. `dev-pg`의 `hy_home_llm_wiki_db`와 역할 네 개(다른 역할에 주는 기본 권한 0개), Qdrant의 `hy-home-llm-wiki-g0001`과 별칭. 켜진 컨테이너에서 API 토큰은 별칭만, Worker 토큰은 collection 이름만 열고 `vault-notes`는 둘 다 403. 첫 수집은 14:30에 끝남(`hy-home.docker` 문서 1,040개, `hy-home.k8s` 257개) | 자원 한도를 며칠 사용한 뒤 대조 |
| 토큰 자동 갱신 | 2026-12-30에 타이머를 설치함. 14:40에 바뀐 토큰을 두 컨테이너가 재시작 없이 읽음 | 첫 부팅 뒤 갱신과 `WikiQdrantTokenEnding`의 실제 경보는 관찰하지 않음 |
| Hermes 경로와 `wiki_ingress_net` | 2026-12-30 13:47에 운영에 생김. 허용하지 않은 출발지는 403, 열지 않은 경로는 404. Hermes 호출자는 `evidence:read` 하나만 가짐. 16:33에 소유자가 서버 B에서 그 토큰으로 `POST /v1/search`를 불러 `FOUND`를 받았고, `b-acceptance.ps1`의 Wiki 경로 네 개도 기대와 같음. 검색은 15.8초와 18.4초였고 그중 8초대가 PostgreSQL 조회 하나였음. `a6ae9fc`에서 고친 뒤 Wiki 담당이 잰 값은 첫 검색 13.3초(서버 B가 모델을 올리는 시간 포함), 이어서 0.2초. `hermes mcp test`는 17:32에 성공했고 읽기 도구 여섯 개만 보임 | Hermes 대화 안에서 MCP 도구로 검색하는 것을 확인 |
| 프로젝트와 비공개 원천 | 2026-12-30 21:47에 비공개 저장소를 새 프로젝트 `blog-data`로 등록하고 21:50에 문서 321개를 수집함. 권한은 프로젝트마다 나뉘며 Hermes는 `hy-home`만, 소유자는 둘 다 봄. Wiki 담당이 Hermes 토큰으로 시험해 새 원천이 검색에 나오지 않고, 직접 열면 404, 프로젝트를 지정하면 403이라고 보고함 | GitHub 토큰(`WIKI_SECRETS`의 `github/key`)은 백업에 없음. 잃으면 읽기 전용으로 새로 발급해 같은 파일에 넣음. 수집할 때마다 다시 읽음 |
| 진단 신호 수신기 | 2026-12-30 15:19에 Alloy를 다시 만들어 적용함. 토큰 없음과 틀린 토큰은 401, 맞는 토큰은 200 | 15:28에 두 컨테이너의 `wiki_build_info`와 추적, 로그가 들어온 것을 확인함. 대시보드는 없음 |
| OpenBao의 `wiki-*` 정책과 AppRole | 적용하지 않음. Wiki는 비밀값을 `WIKI_SECRETS`의 파일로 읽으므로 배포에 필요하지 않음 | 정책 파일을 지울지, Wiki가 OpenBao를 읽게 할지는 배포 뒤 소유자가 정함 |
| Qdrant alias 전환 | 단일 게시자 lock 안에서 게시자 lease의 fencing 토큰을 원장과 대조해 늦은 게시자를 쓰기 전에 거부. 관리 키는 서버 A에만 있음 | lease 발급·만료와 `--init-fence`의 하한은 Wiki lease 계약(P05-T03)과 `collection.py` 담당(P12-T02)이 맡음 |
| dispatch 송신 의도 | n8n Data Table `wiki_dispatch_intent`에 첫 전송 전 저장, 응답 유실·재시작·다음날에도 같은 키·본문, authoritative 404일 때만 재전송. 격리 n8n에서만 확인 | Data Table 생성·등록·활성화와 실제 API 호출은 Wiki API와 자격이 생긴 뒤 owner 승인으로 진행. not-found 응답 형식은 P05-T03·P06-T02가 구현 |
| Kafka 이벤트 전달 | 미채택(LLM Wiki v6.7 D09: PostgreSQL outbox와 기존 n8n dispatch). Wiki용 topic·group·principal·ACL은 0건이며 `check-wiki-consumer.py`가 Kafka 위 Wiki 자원을 거부. broker가 정상이어도 Wiki 준비가 아님 | 측정된 소비자·재생 필요가 생기면 Wiki 담당이 event·소비자·보존·용량을 정하고, broker·Kafbat 접근을 검증한 뒤 기존 messaging 담당이 발급(P12-T02). 미채택 경로의 NOT_RUN은 P17이나 다른 업무를 막지 않음 |

비공개 경로·commit·listing·자격 증명은 이 문서나 공개 issue에 적지 않습니다. 실제 Wiki 통합 인수와 Blog의 종단 간 인수는 이 준비와 별개이며 각 담당이 닫습니다. Docker 쪽 실제 Wiki 통합 의무는 소유자가 2026-12-13에 선택하지 않았으므로(`NOT_SELECTED`, 결정 Q11) Docker 기본 인수와 P17은 이를 기다리지 않습니다. 위 준비 상태와 재개 조건은 Wiki 앱이 다시 선택될 때 그대로 씁니다.

## Escalation

### Next Owner

Wiki 앱 문제는 Wiki workspace 소유자, 서버 B 모델은 [Ollama 런북](0056-ollama.md), 공유 dev-pg·Qdrant 장애는 각 서비스 런북으로 넘깁니다.

### Recovery or Forward Repair

복원은 독립 대상에서만 하며 원본을 덮지 않습니다. alias 전환은 `--rollback`과 새 fence 번호로 이전 세대로 되돌릴 수 있고, 이전 세대는 확인이 끝날 때까지 지우지 않습니다.
