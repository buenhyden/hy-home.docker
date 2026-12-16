---
title: "Ollama Runbook"
version: "2.7.0"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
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

이 런북은 서버 B의 Ollama 추론 계층 장애에 대한 실행 절차를 제공한다. API 무응답, GPU 미적재(CPU fallback), VRAM 부족, 모델 누락을 진단하고 소비자 영향을 최소화한다.

> 범위: 서버 B(192.168.0.22)의 native Ollama와 HOME의 `ollama-exporter`·Gatus 점검. HOME에는 Ollama engine이 없다.

- 서버 B Ollama API(`/api/version`, `/api/tags`, `/api/embed`, `/api/chat`) 호출 실패.
- 모델이 GPU에 다 실리지 않음(`/api/ps`의 `size_vram`이 `size`보다 작음).
- 소비자(n8n, Open Notebook, Hermes, OpenClaw, blog-data)에서 모델 목록 미표시.
- Gatus `Ollama (server B)` 또는 Prometheus `ollama-exporter` 경고.

##### Targets

- Declared parent: [Ollama Usage Guide](../../01.guides/09.ai-and-search/0056-ollama.md) (`GDE-0056`)
- Governing authority: [Ollama Operations Policy](../../02.policies/09.ai-and-search/0056-ollama.md)
- Subject peers: [Guide](../../01.guides/09.ai-and-search/0056-ollama.md) (`GDE-0056`), [Policy](../../02.policies/09.ai-and-search/0056-ollama.md) (`POL-0056`)

- [ollama-exporter Compose](../../../../infra/08-ai/ollama/docker-compose.yml)
- 서버 B 배치는 [Ollama 정책](../../02.policies/09.ai-and-search/0056-ollama.md)이, 계획은 P17 전환 전에 퇴역한 Spec이 기록했고 그 결과는 PROD-ADR-0023이 담는다. HOME Compose는 `ollama-exporter`만 선언한다.

- [Operations index](../../README.md)
- [Usage guide](../../01.guides/09.ai-and-search/0056-ollama.md)
- [Operations policy](../../02.policies/09.ai-and-search/0056-ollama.md)
- [Ollama release notes](https://github.com/ollama/ollama/releases)

#### Preflight

##### Authority

승인과 실행 경계는 아래 항목에 따른다.

###### Execution Boundary
<!-- core-payload-level:4 -->

서버 A에서 하는 확인은 읽기 전용 `curl`이다. 서버 B의 설치·환경 변수·방화벽·모델 변경은 owner가 서버 B에서 직접 수행하며 이 문서가 승인을 대신하지 않는다. HOME에서 다루는 것은 `ollama-exporter`뿐이며 저장소 root에서 `docker compose --profile ollama` 아래 그 service만 선택한다. 재시작은 요청 중단·모델 재적재를 일으키므로 진행 중인 추론과 소비자 영향을 먼저 확인한다.

로그를 보존하기 전에 payload·credential·header/cookie·private path를 제거하고 명령·시각·상태·제한된 시험 증거만 남긴다. 예상 밖 출력이나 승인되지 않은 부작용이면 중단하고 @buenhyden에게 넘긴다. 전체 기동·중지는 [cold-start Runbook](../01.common/0098-cold-start-and-reboot.md)을 따른다. 시크릿 값은 증거로 요구하지 않으며 Ollama 자체에는 인증이 없다.

##### Environment

작업 전 점검은 아래 항목에 따른다.

###### Service lifecycle prerequisites
<!-- core-payload-level:4 -->

서버 B의 트레이 앱 `ollama app.exe`가 로그인 때 server를 시작하므로 서버 B가 로그인 상태여야 한다. `ollama-exporter`는 서버 B API를 읽기만 하며 자체 영속 상태·모델 복원이 없다. 목록 조회를 추론 성공으로 처리하지 않는다.

###### 사전 점검
<!-- core-payload-level:4 -->

- [ ] 서버 A에서 `curl -fsS http://192.168.0.22:11434/api/version` 응답 확인
- [ ] 최근 모델 변경·Ollama 업데이트 이력 확인
- [ ] 소비자 영향 범위 확인

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | Initial Health & API Check: 서버 A에서 `/api/version`과 `/api/tags`를 확인한다 | `curl -fsS http://192.168.0.22:11434/api/tags` 성공 | 서버 B 트레이 앱, 환경 변수, 방화벽 순으로 점검하고 해결되지 않으면 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | GPU and VRAM Check: `/api/ps`의 `size_vram`을 `size`와 비교한다 | `size_vram`이 `size`와 같다 | CPU fallback으로 보고 서버 B에서 owner가 드라이버·context 설정을 점검한다 |
| 3 | VRAM Pressure Mitigation: `keep_alive: 0` 요청으로 상주 모델을 언로드하고 필요하면 승인 후 경량 모델로 전환한다 | 언로드 뒤 `/api/ps`에서 해당 모델이 사라진다 | 부족이 반복되면 중단하고 @buenhyden에게 escalation |
| 4 | Model Integrity Check: `/api/tags`의 이름과 digest 앞 12자를 확인한다 | 사용 모델 4종이 있고 embedding digest가 `f4981a15b998`이다 | 중단하고 @buenhyden에게 escalation |
| 5 | Consumer Dependency Recheck: HOME 소비자 컨테이너에서 서버 B `/api/tags` 접근을 확인한다 | HOME 소비자에서 모델 조회 성공 | 중단하고 @buenhyden에게 escalation |
| 6 | Server B Update Check: owner가 서버 B에서 Ollama for Windows를 갱신한 뒤 1-5단계를 다시 실행한다 | version, 모델 digest, 환경 변수, 방화벽 규칙, GPU 적재가 갱신 전과 같다 | 서버 B 복구를 먼저 진행하고 owner에게 넘긴다 |
| 7 | Exporter and Gatus Check: `ollama-exporter` 지표와 Gatus `Ollama (server B)` 상태를 확인한다 | exporter가 수집되고 Gatus가 정상이다 | exporter 재생성은 HOME에서, engine 문제는 서버 B에서 처리한다 |
| 8 | Agent Operations: 프롬프트 복원, 승인 후 경량 모델 전환, 문제 호출 경로 차단, smoke test 재실행, 로그 보존을 수행한다 | 기본 추론 요청(`/api/chat`) 성공 | 중단하고 @buenhyden에게 escalation |

절차는 아래 항목에 따른다.

###### Initial Health & API Check
<!-- core-payload-level:4 -->

```bash
B=http://192.168.0.22:11434
curl -fsS $B/api/version
curl -fsS $B/api/tags
```

Ollama에는 Traefik 경로도 Basic 자격도 없다. 응답이 없으면 서버 B의 트레이 앱, 환경 변수, 방화벽(`Ollama from server A`) 순으로 본다.

###### GPU and VRAM Check
<!-- core-payload-level:4 -->

```bash
curl -fsS $B/api/ps
```

`size_vram`이 `size`와 같으면 모델이 GPU에 다 실린 것이다. 작으면 일부가 CPU에 있다. 8 GB 카드에서는 `OLLAMA_MAX_LOADED_MODELS=2`, `OLLAMA_NUM_PARALLEL=2`, 32k context, `OLLAMA_KV_CACHE_TYPE=q8_0` 설정이 한도 안인지 확인한다. 서버 B 안의 `nvidia-smi`는 owner가 서버 B에서 본다.

###### VRAM Pressure Mitigation
<!-- core-payload-level:4 -->

```bash
# keep_alive=0으로 상주 모델 언로드(예시)
curl -fsS $B/api/generate -d '{"model":"gemma4:e2b","prompt":"","keep_alive":0}'
```

- 고부하 모델 사용 중이면 operator approval을 받은 뒤에만 경량 모델로 전환한다.

빈 prompt와 `keep_alive: 0`만 unload 검사다. 메모리가 부족할 때 새 모델을 불러오지 말고 이미 load된 승인 모델을 선택한다. `/api/tags`는 목록을, `/api/ps`는 적재 상태를 보여준다. 복구 판정 전 제한된 승인 추론과 GPU 적재를 따로 확인한다.

###### Model Integrity Check
<!-- core-payload-level:4 -->

```bash
curl -fsS $B/api/tags | python3 -c 'import json,sys; [print(m["name"], m["digest"][:12]) for m in json.load(sys.stdin)["models"]]'
```

- 사용 모델 `embeddinggemma-2:740m-q8_0`, `gemma4:e2b`, `tev1:0.8b-q8_0`, `bonsai-2:9b-q2_0`이 있는지 확인한다. 그 밖의 설치 모델은 3단계 표를 따른다.
- 소비자 설정에 모델 이름이 있어도 다운로드·적재·동작이 확인된 것은 아니다. `/api/tags`(존재), `/api/ps`(적재), `/api/chat`·`/api/embed`(동작)의 결과를 각각 기록하고, 관측하지 않은 항목은 미확인으로 남긴다.

###### Consumer Dependency Recheck
<!-- core-payload-level:4 -->

```bash
# LAB 소비자(Open Notebook) 컨테이너에서 서버 B 접근 확인
docker compose -f labs/open-notebook/docker-compose.yml --env-file labs/.env exec open_notebook curl -f http://192.168.0.22:11434/api/tags
```

Open WebUI는 HOME network 밖의 독립 LAB이며 승인된 endpoint(이제 서버 B)로만 Ollama에 닿는다.

###### Server B Ollama
<!-- core-payload-level:4 -->

Ollama 정책에 따라 Ollama는 서버 B(192.168.0.22, Windows, RTX 4060 8 GB)의 native 설치로 운영한다.
이 저장소는 서버 B의 Ollama를 배포·관리하지 않고 이 절차만 기록한다. HOME 서비스와 서버 A의
host 프로그램은 `http://192.168.0.22:11434`, 서버 B의 프로그램은 `http://127.0.0.1:11434`를 쓴다.
HOME에는 fallback engine이 없으므로 서버 B가 내려가면 모든 소비자가 실패한다.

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
   `tev1:0.8b-q8_0`(결정 API `/v1/systemone`), Hermes(서버 A, 서버 B로 이전 중)의 `lfm` alias가 쓰는 `bonsai-2:9b-q2_0`이다. `ollama pull <name>`으로 받는다.
   `embeddinggemma-2:740m-q8_0`의 digest `f4981a15b998`은 HOME이 쓰던 것과 같아 Qdrant에 저장된 vector를
   다시 만들 필요가 없다. digest가 바뀌는 모델 교체는 blog-data와 docs eval collection의 재색인을 뜻하므로
   먼저 알린다.

   서버 B에는 owner가 받아 둔 추가 모델도 있다(2026-11-29 `/api/tags`). 서비스 계약에는 들지 않지만
   OpenClaw 같은 서버 B 프로그램이 고를 수 있다(같은 날 OpenClaw가 `mimo-v2.6:9b`를 호출).

   | 모델 | 크기 | family·parameter·quantization | 비고 |
   | --- | --- | --- | --- |
   | `gemma4:e4b` | 6.13 GiB | gemma4·7.5B·Q4_K_M | `gemma4:e2b`보다 큰 chat 모델 |
   | `mimo-v2.6:9b` | 6.10 GiB | qwen35·9.0B·Q4_K_M | OpenClaw가 사용 |
   | `tev1:4b-q4_K_M` | 2.59 GiB | qwen35·4.3B·Q4_K_M | `tev1:0.8b-q8_0`보다 큰 결정 모델 |
   | `huihui_ai/qwen3.5-abliterated:4B-q4_K` | 3.09 GiB | qwen35·4.5B·Q4_K_M | 안전 정렬을 뺀 변형 |

   `bonsai-2:9b`와 `embeddinggemma-2:740m`은 각각 `bonsai-2:9b-q2_0`(digest `c8b5462f8688`),
   `embeddinggemma-2:740m-q8_0`(digest `f4981a15b998`)과 같은 모델의 다른 tag라 디스크를 더 쓰지 않는다.
   6 GiB대 모델은 embedding과 함께 실으면 8 GB VRAM을 넘어 일부가 CPU에서 돌 수 있다. 추가·삭제는
   owner가 `ollama pull`·`ollama rm`으로 하고 이 표를 고친다.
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
5. 소비자. `n8n-worker`는 `n8n_net`으로 LAN에 닿으며 n8n UI의 Ollama Credential Base URL은
   `http://192.168.0.22:11434`다. Open Notebook은 Compose의 `OLLAMA_API_BASE`와 모델 정책 파일을,
   docs retrieval eval은 기본 `--ollama`를 서버 B로 쓴다. 서버 A의 Hermes는 `~/.hermes/config.yaml`의
   `lfm` alias(`bonsai-2:9b-q2_0`, `http://192.168.0.22:11434/v1`)를, 서버 A와 서버 B의 OpenClaw는
   `models.providers.ollama`(`api: ollama`, `gemma4:e2b`·`bonsai-2:9b-q2_0`, contextWindow 32768)를 쓴다.
   서버 B의 blog-data는 `http://127.0.0.1:11434`를 Basic 인증 없이 부른다.
6. 되돌리기. HOME에는 Ollama engine이 없어 rollback 경로가 없다. 서버 B를 먼저 복구한다.

###### Server B Update Check
<!-- core-payload-level:4 -->

Ollama 버전의 기준은 서버 B에 설치된 Ollama for Windows(현재 0.40.19)다. <!-- runtime-version-exception: advisory — 서버 B에 설치된 버전의 기록이며 이 저장소가 pin하지 않는다 --> 갱신은 owner가 서버 B에서 수행하고, 그 뒤 위 4번 확인을 다시 실행한다. version, 모델 digest(특히 embedding `f4981a15b998`), 환경 변수 7종, 방화벽 규칙 한 줄, `/api/ps` GPU 적재, exporter 수집을 갱신 전과 비교한다. 이 저장소는 서버 B 설치를 pin하지 않는다.

###### Model and exporter capacity boundary
<!-- core-payload-level:4 -->

용량·exporter 경계는 [가이드의 Model and exporter capacity boundary](../../01.guides/09.ai-and-search/0056-ollama.md#model-and-exporter-capacity-boundary)를 따른다. 모델 삭제·download·driver 변경은 서버 B에서 owner가 수행한다.

###### Agent Operations
<!-- core-payload-level:4 -->

- **Prompt Rollback**: 모델별 기본 프롬프트를 직전 안정값으로 복원
- **Model Fallback**: operator approval을 받은 뒤에만 경량 모델로 전환
- **Tool Disable / Revoke**: 문제 모델 호출 경로 일시 차단
- **Eval Re-run**: 추론 smoke test + 소비자 연동 테스트 재실행
- **Trace Capture**: 장애 시간대 API/리소스 로그 보존

##### Stop Conditions

예상 밖 출력이나 승인되지 않은 부작용이면 중단한다. 검증 실패, secret 노출 위험, 파괴적 변경 필요, 예상 절차와 다른 상태도 중단 사유다. 서버 B가 응답하지 않으면 HOME에서 대체할 수단이 없으므로 서버 B 복구를 owner에게 넘기고, HOME에서 engine을 다시 만들지 않는다.

검증 실패, secret 노출 위험, 파괴적 변경 필요, 예상 절차와 다른 상태는 Escalation에 기록한 중단 조건이다. Authority의 `Execution Boundary`도 예상 밖 출력이나 승인되지 않은 부작용이면 중단하도록 한다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

- [ ] `curl -fsS http://192.168.0.22:11434/api/tags` 성공
- [ ] `/api/ps`에서 `size_vram`이 `size`와 같음
- [ ] 기본 추론 요청(`/api/chat`)과 embedding(`/api/embed`) 성공
- [ ] HOME 소비자에서 모델 조회 성공
- [ ] Gatus `Ollama (server B)` 정상, Prometheus `ollama-exporter` 수집

###### Evidence
<!-- core-payload-level:4 -->

증거 기록은 아래 항목에 따른다.

###### Observability and Evidence Sources
<!-- core-payload-level:4 -->

- **Signals**:
  - Gatus `Ollama (server B)`(`/api/version`), Prometheus job `ollama-exporter`, Grafana 대시보드 Applications/ollama
  - `/api/ps`의 `size_vram` 부족, API 에러율 증가
- **Evidence to Capture**:
  - 소비자 로그와 서버 B Ollama log(owner 제공)
  - 수행 명령과 결과
  - 복구 전후 지표 스냅샷
  - 실패 검사, 관찰 증상과 최종 복구·에스컬레이션 상태는 관련 Task/Incident에 남긴다

##### Unverified Conditions

이 런북이 아직 관찰하지 못한 항목은 다음과 같다.

- 서버 B 갱신 뒤 재확인 절차의 실제 실행 결과.
- VRAM 부족 완화(`keep_alive: 0` 언로드)와 경량 모델 전환(승인 필요): 실행 결과가 기록되어 있지 않다.
- 서버 B 재부팅 뒤 트레이 앱 자동 시작과 소비자 복귀: 별도 관찰이 필요하다.

#### Escalation

##### Next Owner

검증 실패, secret 노출 위험, 파괴적 변경 필요 또는 예상 절차와 다른 상태이면 중단하고 @buenhyden에게 넘긴다. 정제된 증거, 시도한 단계와 현재 상태를 함께 전달한다.

##### Recovery or Forward Repair

- 서버 B가 내려가면 모든 소비자가 실패한다. 서버 B를 복구(트레이 앱 시작, 환경 변수, 방화벽 규칙 확인)한 뒤 Service Checks를 다시 실행한다.
- 관찰한 장애가 문서화된 절차와 다르면 변경을 중지하고 증거를 보존한 뒤 위 Next Owner에 따라 보고한다.

###### Safe Rollback or Recovery Procedure
<!-- core-payload-level:4 -->

- [ ] 직전 안정 모델 세트로 복원(서버 B에서 `ollama pull`, digest 확인)
- [ ] 임시 변경(대형 모델 상주, 디버그 설정) 제거
- [ ] 환경 변수와 방화벽 규칙을 이 문서의 기준값으로 재정렬

HOME 쪽 되돌리기는 없다. 모델은 서버 B에만 있고 HOME restic은 Ollama 모델 catalog를 백업하지 않는다. 모델은 이름으로 다시 받고 digest를 비교한다. digest가 다르면 upstream tag가 바뀐 것이므로 승인을 받는다.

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
