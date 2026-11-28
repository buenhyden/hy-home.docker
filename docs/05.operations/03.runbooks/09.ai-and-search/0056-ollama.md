---
title: "Ollama Runbook"
version: "2.3.1"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-11-29"
layer: "operations"
artifact_id: "RUN-0056"
parent_ids:
- "GDE-0056"
created: "2026-05-17"
next_review_at: "2027-05-13"
---

# Ollama Runbook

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

이 런북은 Ollama 추론 계층 장애에 대한 즉시 실행 절차를 제공한다. GPU 미인식, VRAM OOM, API 장애를 신속히 진단·복구하고 상위 HOME 소비자 영향도를 최소화한다.

> 범위: Ollama 추론 서비스

- Ollama 추론 가용성을 빠르게 복구한다.
- GPU 경로 이상과 리소스 고갈 문제를 표준 절차로 처리한다.
- 복구 후 HOME 소비자 연동 상태를 검증한다.

- Ollama API(`/api/tags`, `/api/generate`) 호출 실패.
- 컨테이너 내부 GPU 미인식 또는 CPU fallback 발생.
- 모델 로드 시 VRAM OOM으로 추론 실패.
- 소비자에서 모델 목록 미표시.

##### Targets

- Declared parent: [Ollama Usage Guide](../../01.guides/09.ai-and-search/0056-ollama.md) (`GDE-0056`)
- Governing authority: [AI Infrastructure Architecture Description](../../../02.architecture/01.descriptions/0008-ai-architecture.md) (`AD-0008`)
- Subject peers: [Guide](../../01.guides/09.ai-and-search/0056-ollama.md) (`GDE-0056`), [Policy](../../02.policies/09.ai-and-search/0056-ollama.md) (`POL-0056`)

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.

- [Operations index](../../README.md)
- [Usage guide](../../01.guides/09.ai-and-search/0056-ollama.md)
- [Operations policy](../../02.policies/09.ai-and-search/0056-ollama.md)
- [Ollama release notes](https://github.com/ollama/ollama/releases)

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

`ollama`는 모델 저장소 권한과 GPU runtime을 먼저 확인한다. `ollama-exporter`는 Ollama health 뒤 시작하며 자체 영속 상태·사용자 인증·모델 복원은 없다. Exporter 재생성 후 수집 결과를 확인하되 목록 조회를 추론 성공으로 처리하지 않는다. Ollama 중지·upgrade는 pull·추론을 완료하거나 중단 영향을 승인하고 모델 출처·checksum을 보존한 뒤 수행한다.

###### 사전 점검
<!-- core-payload-level:4 -->

- [ ] 호스트 `nvidia-smi` 정상 여부 확인
- [ ] `ollama` 컨테이너 healthcheck 확인
- [ ] 최근 모델 변경/배포 이력 확인
- [ ] HOME 소비자 영향 범위 확인

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Initial Health & API Check: 컨테이너, 로그, `/api/tags`를 확인한다 | `curl -f http://localhost:${OLLAMA_HOST_PORT:-11434}/api/tags` 성공 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | GPU Recognition Recovery: GPU 미인식이면 GPU Recovery runbook의 절차를 따른다 | `docker compose exec ollama nvidia-smi` 성공 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 3 | VRAM OOM Mitigation: `keep_alive: 0` 요청으로 상주 모델을 언로드하고 필요하면 승인 후 경량 모델로 전환한다 | 문서에 기록 없음 | OOM 반복이나 예상 밖 download면 중단하고 @buenhyden에게 escalation |
| 4 | Model Integrity Check: `ollama list`로 운영 기준 모델 태그 존재를 확인한다 | 운영 기준 모델 태그가 존재한다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | Consumer Dependency Recheck: HOME 소비자 컨테이너에서 Ollama `/api/tags` 접근을 확인한다 | HOME 소비자에서 모델 조회 성공 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 6 | Scoped Upgrade Check and Rollback: 승인된 변경에서 `ollama` 하나만 pull하고 재생성한다 | 재생성 뒤 version, health, 기존 digest, loopback 포트, GPU 요청, 네트워크, exporter, HOME 소비자 `/api/tags`를 확인한다 | 승인된 rollback 계획에 따라 변경 전 image tag/digest로 복원하고 볼륨과 모델은 삭제하지 않는다 |
| 7 | Scoped Upgrade Check and Rollback: 새 image의 `cuda_v12` 경로와 GPU 선택 로그를 확인한다 | 로그에 `library=CUDA`, `name=CUDA0`, `cuda_v12`를 포함한 `libdirs`가 있다 | CPU fallback으로 보고 rollback한다 |
| 8 | Model and exporter capacity boundary: 가이드의 용량 경계와 GPU 복구 경계를 따른다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 9 | Agent Operations: 프롬프트 복원, 승인 후 경량 모델 전환, 문제 호출 경로 차단, smoke test 재실행, 로그 보존을 수행한다 | 기본 추론 요청(`/api/generate`) 성공 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |

절차는 아래 항목에 따른다.

###### Initial Health & API Check
<!-- core-payload-level:4 -->

```bash
docker ps --filter name=ollama
docker logs --tail 200 ollama
curl -f http://localhost:${OLLAMA_HOST_PORT:-11434}/api/tags
```

###### GPU Recognition Recovery
<!-- core-payload-level:4 -->

GPU 미인식 진단과 Docker daemon/컨테이너 재시작 절차는 [GPU Recovery runbook](0055-gpu-recovery.md)을 따른다.

###### VRAM OOM Mitigation
<!-- core-payload-level:4 -->

```bash
# keep_alive=0으로 상주 모델 언로드(예시)
curl -X POST http://localhost:${OLLAMA_HOST_PORT:-11434}/api/generate -d '{
  "model": "llama3",
  "prompt": "",
  "keep_alive": 0
}'
```

- 고부하 모델 사용 중이면 operator approval을 받은 뒤에만 경량 모델로 전환한다.

위 unload 요청은 빈 prompt와 `keep_alive: 0`을 사용한다. 메모리가 부족할 때 새 모델을 불러오지 말고 이미 load된 승인 모델을 선택한다. 빈 문자열이 아닌 일반 prompt는 추론을 시작하므로 unload 검사가 아니다. `ollama list`/`api/tags`는 목록을, `nvidia-smi`는 장치 가시성을 보여준다. 복구 판정 전 제한된 승인 추론과 GPU 사용을 따로 확인하고 OOM 반복·예상 밖 download이면 중단한다.

###### Model Integrity Check
<!-- core-payload-level:4 -->

```bash
docker compose exec ollama ollama list
```

- 운영 기준 모델 태그가 존재하는지 확인한다.

###### Consumer Dependency Recheck
<!-- core-payload-level:4 -->

```bash
# HOME 소비자(Open Notebook) 컨테이너에서 Ollama 접근 확인
docker compose exec open_notebook curl -f http://ollama:${OLLAMA_PORT:-11434}/api/tags
```

Open WebUI는 2026-11-10부터 HOME network 밖의 독립 LAB이며 승인된 endpoint로만 Ollama에 닿는다.

###### Server B Ollama
<!-- core-payload-level:4 -->

ADR-0064에 따라 Ollama는 서버 B(192.168.0.22, Windows, RTX 4060 8 GB)의 native 설치로 운영한다.
이 저장소는 서버 B의 Ollama를 배포·관리하지 않고 이 절차만 기록한다. HOME 서비스와 서버 A의
host 프로그램은 `http://192.168.0.22:11434`, 서버 B의 프로그램은 `http://127.0.0.1:11434`를 쓴다.
SPEC-0271 W6까지 HOME `ollama` container는 rollback 경로로만 남는다.

1. 설치와 설정(서버 B, owner). [Ollama for Windows](https://ollama.com/download/windows)를 설치하고
   사용자 환경 변수 `OLLAMA_HOST=0.0.0.0:11434`, `OLLAMA_NO_CLOUD=1`을 둔다. 8 GB GPU에서는
   `OLLAMA_MAX_LOADED_MODELS=2`(chat과 embedding을 함께 싣는다), `OLLAMA_NUM_PARALLEL=2`를 쓴다.
   기본 context는 4,096 token이라 긴 prompt(Hermes 약 23k)는 거부된다. `OLLAMA_CONTEXT_LENGTH=32768`,
   `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0`을 둔다. 2026-11-29 측정에서
   `bonsai-2:9b-q2_0`은 32k context로 3.15 GiB를 모두 GPU에 실었다. OpenClaw의 `ollama` adapter처럼
   요청마다 `num_ctx`를 보내는 client는 이 값과 관계없이 자기 값을 쓴다.
   트레이 앱 `ollama app.exe`가 로그인 때 server를 시작한다. 바꾼 뒤 트레이에서 Quit하고 다시 연다.
2. 방화벽(서버 B, 관리자 PowerShell). 서버 A의 두 주소만 허용하고, 11434를 여는 다른 허용 규칙이
   없는지 확인한다. 2026-11-29에 `WSL Mirrored Mode Allow`가 Any로 11434를 열고 있어 11434를 뺐다.

   ```powershell
   New-NetFirewallRule -DisplayName "Ollama from server A" -Direction Inbound -Protocol TCP -LocalPort 11434 -RemoteAddress 192.168.0.13,192.168.0.14 -Action Allow
   Get-NetFirewallPortFilter | Where-Object LocalPort -eq 11434 | Get-NetFirewallRule | ForEach-Object { $a = $_ | Get-NetFirewallAddressFilter; [pscustomobject]@{Rule=$_.DisplayName; Enabled=$_.Enabled; Remote=($a.RemoteAddress -join ',')} } | Format-Table -AutoSize
   ```

   결과는 `Ollama from server A`와 두 주소 한 줄이어야 한다. 서버 B 자신이 `192.168.0.22`로 부르면 이
   규칙에 막히므로 서버 B의 프로그램은 `127.0.0.1`을 쓴다. 다른 기기를 허용할 때는 `-RemoteAddress`에
   주소를 더한다.
3. 모델(서버 B). 사용하는 모델은 `embeddinggemma-2:740m-q8_0`(embedding, 768차원), `gemma4:e2b`(chat),
   `tev1:0.8b-q8_0`(결정 API `/v1/systemone`), 서버 A Hermes의 `lfm` alias가 쓰는 `bonsai-2:9b-q2_0`이다. `ollama pull <name>`으로 받는다.
   `embeddinggemma-2:740m-q8_0`의 digest `f4981a15b998`은 HOME이 쓰던 것과 같아 Qdrant에 저장된 vector를
   다시 만들 필요가 없다. digest가 바뀌는 모델 교체는 blog-data와 docs eval collection의 재색인을 뜻하므로
   먼저 알린다.
4. 서버 A에서 확인한다. 응답이 없으면 서버 B의 트레이 앱, 환경 변수, 방화벽 순으로 본다.

   ```bash
   B=http://192.168.0.22:11434
   curl -fsS $B/api/version
   curl -fsS $B/api/tags | python3 -c 'import json,sys; [print(m["name"], m["digest"][:12]) for m in json.load(sys.stdin)["models"]]'
   curl -fsS $B/api/embed -d '{"model":"embeddinggemma-2:740m-q8_0","input":"probe"}' | head -c 80; echo
   curl -fsS $B/api/chat -d '{"model":"gemma4:e2b","stream":false,"messages":[{"role":"user","content":"Reply with one word: ok"}],"options":{"num_predict":8}}' | head -c 200; echo
   curl -fsS $B/api/ps
   ```

   `/api/ps`의 `size_vram`이 `size`와 같으면 모델이 GPU에 다 실린 것이다.
5. 소비자. `n8n-worker`는 `n8n_net`으로 LAN에 닿으며, n8n UI의 Ollama Credential Base URL을
   `http://192.168.0.22:11434`로 바꾼다. Open Notebook은 Compose의 `OLLAMA_API_BASE`와 모델 정책 파일을,
   docs retrieval eval은 기본 `--ollama`를 서버 B로 쓴다. 서버 A의 Hermes와 OpenClaw, 서버 B의
   OpenClaw와 blog-data 전환은 SPEC-0271 W4·W5가 기록한다. 서버 A의 Hermes는 `~/.hermes/config.yaml`의
   `lfm` alias(`bonsai-2:9b-q2_0`, `http://192.168.0.22:11434/v1`)를, OpenClaw는 `models.providers.ollama`
   (`api: ollama`, `http://192.168.0.22:11434`, `gemma4:e2b`·`bonsai-2:9b-q2_0`, contextWindow 32768)를 쓴다.
6. 되돌리기. W6 전에는 각 소비자를 `http://ollama:11434`로 되돌리고 HOME `ollama`를 쓴다. W6 뒤에는
   Git에서 `infra/08-ai/ollama/`를 복원해야 하므로 서버 B를 먼저 복구한다.

###### Remote Program Access

다른 host의 프로그램(예: 서버 B의 OpenClaw)은 `ollama-api` router(POL-0056-R24)로만 들어온다.

1. 자격(`AI-013`)과 Traefik hash(`INFRA-009`)는 owner가 만든다. 사용자 이름은 `.env`의
   `OLLAMA_API_USERNAME`(`AI-012`)이다. `gen-secrets.sh`는 hash를 계산할 뿐 비밀번호를 만들지 않는다.
   값은 화면·인자·로그에 내지 않는다. 처음 만들 때와 회전할 때 같다(Traefik 재생성으로 모든 route가 몇 초 끊긴다).

   ```bash
   umask 077
   mkdir -p secrets/tools/ollama
   f=secrets/tools/ollama/ollama_api_password.txt
   h=secrets/auth/traefik/traefik_ollama_api_htpasswd.txt
   u=$(sed -n 's/^OLLAMA_API_USERNAME="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' .env)
   [ -n "$u" ] && openssl rand -hex 24 | tr -d '\n' > "$f" &&
     htpasswd -iBn "$u" < "$f" | head -1 > "$h.new" && chmod 640 "$h.new" && mv "$h.new" "$h" &&
     docker compose --profile core up -d --no-deps --force-recreate traefik &&
     docker compose --profile ai up -d --no-deps ollama
   ```

2. 서버 A에서 확인한다. 자격 없이 `/api/tags`는 302, 틀린 자격은 401, 0600 netrc의 올바른 자격은 200과
   JSON `models`, 올바른 자격의 `/api/pull`은 302(SSO)다.
3. 다른 host 연결은 [SearXNG runbook](0110-searxng.md) 7단계의 이름 해석·TLS 신뢰·자격 전달 방법을 그대로 쓴다.
   base URL만 받는 client(OpenClaw `api: ollama` provider 등)는 그 host의 `127.0.0.1`에만 listen하는 프록시가
   비밀번호 파일에서 Basic header를 붙여 허용 경로만 `https://ollama.${DEFAULT_URL}`로 전달하고, 다른 경로는
   404로 거부한다. 요청 body와 streaming 응답을 그대로 흘려야 한다. client base URL은 `/v1` 없이
   `http://127.0.0.1:<port>`이다. Windows 배경 운영은 [SearXNG runbook](0110-searxng.md) 7단계의 8번
   `Set-LoopbackProxyTask`를 같은 방식으로 쓴다(예: `Set-LoopbackProxyTask "Ollama loopback proxy"
   "$env:USERPROFILE\.ollama-api" "ollama-basic-proxy.cjs"`, port 11435). 서버 A 확인 경로는 `ollama-api`다.
4. 그 host·그 계정에서 프록시를 거쳐 `/api/tags` 200과 짧은 `/api/chat` 응답을 받고, 서버 A Ollama log에 같은
   시각의 200이 있으면 연결된 것이다. 302 HTML이나 Ollama log에 없는 응답은 성공이 아니다.

###### Scoped Upgrade Check and Rollback
<!-- core-payload-level:4 -->

이미지 버전의 단일 기준은 `infra/08-ai/ollama/docker-compose.yml`의 `ollama` image pin이다. 저장소 root에서 변경 전 `hy-home-infra_ollama-data` 볼륨과 기존 모델 목록·digest를 기록하고, 승인된 변경에서만 `ollama` 하나를 재생성한다.

```bash
docker compose --project-name hy-home-infra --profile ollama config --quiet
docker compose --project-name hy-home-infra --profile ollama pull ollama
docker compose --project-name hy-home-infra --profile ollama up -d --no-deps --force-recreate ollama
docker compose --project-name hy-home-infra --profile ollama ps ollama
curl -f http://127.0.0.1:${OLLAMA_HOST_PORT:-11434}/api/tags
```

재생성 뒤 version, health, 기존 digest, loopback 포트, GPU 요청, `ai_net`/`edge_net`, exporter와 HOME 소비자 `/api/tags`를 확인한다. decision 확인은 Guide의 synthetic `tev1:0.8b` 요청과 `keep_alive: 0`을 사용한다.

GPU warm-up entrypoint(`cat /usr/lib/ollama/cuda_v12/* > /dev/null; exec /bin/ollama serve`)는 경로가 없어도 조용히 넘어가므로, 재생성 전에 새 image pin에 `cuda_v12` 경로가 있는지, 재생성 뒤 GPU가 실제로 선택됐는지 확인한다. GTX 1060(compute 6.1)은 CUDA 12 runtime을 쓴다. `OLLAMA_LLM_LIBRARY=cuda_v12`는 discovery를 미리 읽은 `cuda_v12`로 한정한다. 0.40.12는 이 설정 없이 읽지 않은 `cuda_v13`·`vulkan`을 먼저 시험해 30초 watchdog을 넘기고 CPU로 fallback했다. 새 image에서 `cuda_v12` 이름이 바뀌면 entrypoint와 이 변수를 함께 고친다. entrypoint 변경은 별도 승인 대상이다.

```bash
docker run --rm --network none --entrypoint /bin/ls "<새 image pin>" /usr/lib/ollama/cuda_v12
docker logs ollama 2>&1 | grep 'msg="inference compute"'
```

로그에 `library=CUDA`, `name=CUDA0`, `cuda_v12`를 포함한 `libdirs`가 없으면 CPU fallback으로 보고 rollback한다.

실패 시 승인된 rollback 계획에 따라 Compose pin을 변경 전에 기록한 image tag/digest로 복원하고 derived version projection을 재생성한 뒤 같은 단일-service 명령을 실행한다. `hy-home-infra_ollama-data`와 기존 모델은 삭제·교체하지 않는다. rollback rehearsal과 인증된 브라우저 UI 검증은 아직 실행되지 않았다.

###### Model and exporter capacity boundary
<!-- core-payload-level:4 -->

용량·exporter 경계는 [가이드의 Model and exporter capacity boundary](../../01.guides/09.ai-and-search/0056-ollama.md#model-and-exporter-capacity-boundary)를 따른다. 모델 삭제·download·driver 변경은 [GPU 복구](0055-gpu-recovery.md) 경계를 따른다.

###### Agent Operations
<!-- core-payload-level:4 -->

- **Prompt Rollback**: 모델별 기본 프롬프트를 직전 안정값으로 복원
- **Model Fallback**: operator approval을 받은 뒤에만 경량 모델로 전환
- **Tool Disable / Revoke**: 문제 모델 호출 경로 일시 차단
- **Eval Re-run**: 추론 smoke test + HOME 소비자 연동 테스트 재실행
- **Trace Capture**: 장애 시간대 API/리소스 로그 보존

##### Stop Conditions

예상 밖 출력, backup 누락, dependency 실패나 승인되지 않은 부작용이면 중단한다. 검증 실패, secret 노출 위험, 파괴적 변경 필요, 예상 절차와 다른 상태도 중단 사유다.

검증 실패, secret 노출 위험, 파괴적 변경 필요, 예상 절차와 다른 상태는 Escalation에 기록한 중단 조건이다. Authority의 `Execution Boundary`도 예상 밖 출력, backup 누락, dependency 실패, 승인되지 않은 부작용이면 중단하도록 한다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

- [ ] `curl -f http://localhost:${OLLAMA_HOST_PORT:-11434}/api/tags` 성공
- [ ] `docker compose exec ollama nvidia-smi` 성공
- [ ] 기본 추론 요청(`/api/generate`) 성공
- [ ] HOME 소비자에서 모델 조회 성공

###### Evidence
<!-- core-payload-level:4 -->

증거 기록은 아래 항목에 따른다.

###### Observability and Evidence Sources
<!-- core-payload-level:4 -->

- **Signals**:
  - GPU 사용률 급락(미인식), VRAM 과점유, API 에러율 증가
- **Evidence to Capture**:
  - `ollama`와 소비자 로그
  - 수행 명령과 결과
  - 복구 전후 지표 스냅샷
  - 실패 검사, 관찰 증상과 최종 복구·에스컬레이션 상태는 관련 Task/Incident에 남긴다

##### Unverified Conditions

이 런북이 아직 관찰하지 못한 항목은 다음과 같다. 문서는 rollback rehearsal과 인증된 브라우저 UI 검증이 아직 실행되지 않았다고 기록한다.

- Scoped Upgrade의 rollback rehearsal: 승인된 계획으로 변경 전 image tag/digest 복원과 기존 모델 digest 유지를 관찰해야 한다.
- 인증된 브라우저 UI 검증: 실행 결과가 기록되어 있지 않으며 별도 검증이 필요하다.
- 업그레이드 후 GPU 선택(`library=CUDA`, `cuda_v12`): 새 image pin 적용 뒤 `inference compute` 로그 확인이 필요하다.
- VRAM OOM 완화(`keep_alive: 0` 언로드)와 경량 모델 전환(승인 필요): 이 문서에는 실행 결과가 기록되어 있지 않다.

#### Escalation

##### Next Owner

검증 실패, secret 노출 위험, 파괴적 변경 필요 또는 예상 절차와 다른 상태이면 중단하고 @buenhyden에게 넘긴다. 정제된 증거, 시도한 단계와 현재 rollback/recovery 상태를 함께 전달한다.

##### Recovery or Forward Repair

- 이 Runbook에 기록된 복구·rollback 절차와 아래의 `Safe Rollback or Recovery Procedure` 하위 절차만 사용한다.
- 아래 격리 복구 계획은 미실행 상태다. rehearsal 완료로 표시하기 전에 날짜가 있는 증거를 첨부한다.
- 관찰한 장애가 문서화된 절차와 다르면 변경을 중지하고 증거를 보존한 뒤 위 Next Owner에 따라 보고한다.

###### Safe Rollback or Recovery Procedure
<!-- core-payload-level:4 -->

- [ ] 직전 안정 모델 세트로 복원
- [ ] 임시 변경(대형 모델 상주, 디버그 설정) 제거
- [ ] 운영 정책 기준으로 자원 제한/모델 목록 재정렬

###### Planned isolated restore rehearsal
<!-- core-payload-level:4 -->

**Project 이름만 바꿔서는 실행할 수 없다.** Rehearsal 전에 고정 container name, host port, bind path, external network와 route 충돌을 제거하고 production 통지·workflow egress를 차단한 별도 Compose/storage 정의를 승인한다. 격리와 대상 backup 계약을 검토하기 전에는 NOT_RUN으로 유지한다. 임의 project에 production volume이나 credential을 연결하지 않는다.

상태: **계획됨·미실행**. 이 문서에는 Ollama 모델 저장소의 복원 성공 증거가 없다.

1. 이미지 digest, 드라이버·runtime 버전, 모델 목록, manifest·blob checksum, 모델 출처·라이선스, Compose profile, 대표 추론 요청과 기대 불변 조건을 기록한다. 모델 받기와 활성 추론을 중지한 뒤 `ollama-data`의 일관된 중지 상태 복사본이나 승인된 스토리지 snapshot을 만든다.
2. 공개 경로가 없는 별도 프로젝트와 격리 모델 경로에 복원한다. 모델 catalog(`models/manifests`, `manifests-v2`)는 restic state snapshot의 `/src/state/ollama-models/` 아래에서 복원한다. SPEC-0246 이전 snapshot에는 `/src/state/volumes/ai/ollama/models/` 아래에 있다. 재구축을 선택하면 모델을 이름으로 다시 받고, 받은 digest가 복원한 manifest와 같은지 확인한다. 다르면 upstream tag가 바뀐 것이므로 받지 않은 것으로 보고 승인을 받는다. 라이선스·checksum도 확인한다.
3. 호환되는 GPU·runtime 설정으로 Ollama를 기동하고 `/api/tags`, 모델 digest, GPU 인식, 대표 추론 한 건, exporter 수집을 확인한다. 소비자는 격리 endpoint에 대해서만 시험한다.
4. 불일치하면 격리 서비스를 중지하고 로그·checksum을 보존한 뒤 변경하지 않은 백업·원본 manifest로 돌아간다. 운영 volume이나 경로 교체에는 별도 변경 승인이 필요하다.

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
