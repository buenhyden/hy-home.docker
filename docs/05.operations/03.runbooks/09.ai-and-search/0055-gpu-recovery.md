---
title: "AI GPU Recovery Runbook"
version: "2.2.0"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-11-29"
layer: "operations"
artifact_id: "RUN-0055"
created: "2026-03-25"
next_review_at: "2027-05-13"
---

# AI GPU Recovery Runbook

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

> Scope: 서버 A HOME의 NVIDIA GPU 컨테이너 가속 복구. ComfyUI(ADR-0064)와 Ollama가 HOME에서 빠져 GPU 워크로드 컨테이너는 없고, 선언된 GPU 요청은 `dcgm-exporter`(06-observability)뿐이다. Ollama는 서버 B에서 실행되므로 서버 B GPU는 [Ollama 런북](0056-ollama.md)이 다룬다.

이 런북은 HOME의 GPU 컨테이너(현재 `dcgm-exporter`, 또는 나중에 재도입한 GPU 워크로드)가 NVIDIA GPU를 인식하지 못하거나 CPU fallback으로 동작할 때 실행한다. 호스트 드라이버, NVIDIA Container Toolkit, compose device reservation을 순서대로 확인하고 복구한다.

- GPU 가속 경로를 빠르게 복구한다.
- Docker daemon 또는 GPU-dependent container 재시작 전에 증적과 승인 기준을 남긴다.
- 복구 후 GPU 컨테이너와 HOME 소비자 연동 상태를 확인한다.

- GPU 컨테이너 로그에 GPU driver load failure 또는 CPU-only fallback이 나타난다.

- `dcgm-exporter` 로그에 GPU 장치 초기화 실패가 나타나거나 `/metrics`에 GPU 지표가 없다.
- 모델 로딩이 GPU 미할당 또는 VRAM 접근 오류로 실패한다.
- 소비자에서 모델 응답이 급격히 느려지고 GPU 사용률이 0에 머문다.

##### Targets

- Governing authority: [AI Infrastructure Architecture Description](../../../02.architecture/01.descriptions/0008-ai-architecture.md) (`AD-0008`)
- Subject peers: `0055` 번호를 공유하는 Guide·Policy는 없다.

- 런타임 고정값은 Compose/Dockerfile 선언이 소유하며 [파생 이미지 목록](../../../../infra/tech-stack.versions.json)은 드리프트 검증에 사용한다.

- [Operations index](../../README.md)
- [Ollama usage guide](../../01.guides/09.ai-and-search/0056-ollama.md)
- [Ollama operations policy](../../02.policies/09.ai-and-search/0056-ollama.md)
- [Ollama runbook](0056-ollama.md)

#### Preflight

##### Authority

승인과 실행 경계는 아래 항목에 따른다.

###### Execution Boundary
<!-- core-payload-level:4 -->

저장소 root에서 아래의 정확한 service/profile과 기존 container를 선택한다. 변경 전에 승인 대상, source/image, 선행 readiness, 필요한 운영 권한과 부작용 범위를 확인한다. `up`은 dependency/provisioning job을 만들 수 있고 profile은 격리가 아니다. 진단은 기존 container의 `exec`를 사용하고 단순 조회를 위해 client/provisioner를 띄우지 않는다. 재시작은 요청 중단·memory/queue 손실·부작용 반복을 일으킬 수 있으므로 대상 drain/backup 조건을 먼저 충족한다. `restart`는 바뀐 Compose 설정이나 교체된 secret bind를 불러오지 않는다.

Log를 보존하기 전에 payload·credential·header/cookie·private path를 제거하고 명령·시각·상태·제한된 시험 증거만 남긴다. 예상 밖 출력, backup 누락, dependency 실패나 승인되지 않은 부작용이면 중단하고 @buenhyden에게 넘긴다. Config rollback은 data/schema 복구가 아니다. 전체 기동·중지는 [cold-start Runbook](../01.common/0098-cold-start-and-reboot.md)의 대상 선택·의존성 확인 절차를 사용한다. 공통 절차는 [백업](../10.platform-and-backup/0021-backup-and-restore.md), [image 변경](../10.platform-and-backup/0086-dependency-version-management.md), [시크릿](../04.security-and-secrets/0085-openbao.md), [계정](../03.identity-and-access/0014-keycloak.md), [gateway·인증서](../02.gateway-and-networking/0013-traefik.md)가 소유한다. 대상이 실제 사용하는 자격 증명·상태에만 적용하며 secret 값은 증거로 요구하지 않는다.

##### Environment

작업 전 점검은 아래 항목에 따른다.

###### 사전 점검
<!-- core-payload-level:4 -->

- [ ] 최근 GPU driver, Docker, NVIDIA Container Toolkit 변경 이력을 확인한다.
- [ ] Docker daemon 재시작이 다른 서비스에 미치는 영향을 확인하고 운영 승인을 받는다.
- [ ] GPU 컨테이너(`dcgm-exporter`) 상태와 로그를 캡처한다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 복구 단계: 호스트 GPU 상태를 `nvidia-smi`로 확인한다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 2 | 복구 단계: 승인된 `GPU_DIAGNOSTIC_IMAGE`로 NVIDIA Container Toolkit 경로를 검증한다 | 문서에 기록 없음 | toolkit 검사 실패면 중단하고 @buenhyden에게 escalation |
| 3 | 복구 단계: GPU 컨테이너 내부 GPU 인식을 확인한다 | `docker logs --tail 50 dcgm-exporter`에 장치 초기화 오류가 없다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 4 | 복구 단계: compose device reservation 유지 여부를 `docker inspect`로 확인한다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 5 | 복구 단계: toolkit은 정상이고 컨테이너만 드리프트되면 GPU 컨테이너를 재시작한다 | 문서에 기록 없음 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 6 | 복구 단계: Docker runtime이 GPU를 전달하지 못하면 승인 후 Docker daemon을 재시작한다 | 문서에 기록 없음 | daemon 재시작 승인이 없으면 중단하고 @buenhyden에게 escalation |
| 7 | 복구 단계: daemon 재시작 후 GPU 컨테이너를 다시 기동하고 GPU를 재검증한다 | `docker logs --tail 50 dcgm-exporter`에 장치 초기화 오류가 없다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |
| 8 | Agent Operations: 승인 후 낮은 VRAM 모델로 전환하고 자동 고동시성 추론을 중단하며 복구 후 목록/API와 승인된 추론 검증을 수행한다 | GPU 컨테이너의 승인된 검증이 성공한다 | 중단하고 Stop Conditions에 따라 @buenhyden에게 escalation |

절차는 아래 항목에 따른다.

###### 복구 단계
<!-- core-payload-level:4 -->

1. 호스트 GPU 상태를 확인한다.

   ```bash
   nvidia-smi
   ```

2. 호스트 driver와 호환되는 승인된 CUDA 진단 image를 `GPU_DIAGNOSTIC_IMAGE`로 지정한 뒤 NVIDIA Container Toolkit 경로를 검증한다. Image tag 또는 digest는 운영자가 사용하는 driver 호환성 기준에서 선택한다.

   ```bash
   : "${GPU_DIAGNOSTIC_IMAGE:?Set an approved CUDA diagnostic image compatible with the host driver}"
   docker run --rm --runtime=nvidia --gpus all "$GPU_DIAGNOSTIC_IMAGE" nvidia-smi
   ```

3. GPU 컨테이너 내부 GPU 인식을 확인한다.

   ```bash
   docker logs --tail 50 dcgm-exporter
   ```

4. compose device reservation이 유지되는지 확인한다.

   ```bash
   docker inspect dcgm-exporter --format '{{json .HostConfig.DeviceRequests}}'
   ```

5. toolkit은 정상이고 컨테이너만 드리프트된 경우 GPU 컨테이너를 재시작한다.

   ```bash
   docker compose restart dcgm-exporter
   ```

6. Docker runtime 자체가 GPU를 전달하지 못하면 승인 후 Docker daemon을 재시작한다.

   ```bash
   sudo systemctl restart docker
   ```

7. daemon 재시작 후 root compose project에서 GPU 컨테이너를 다시 기동하고 GPU를 재검증한다.

   ```bash
   docker compose up -d dcgm-exporter
   docker logs --tail 50 dcgm-exporter
   ```

###### Agent Operations
<!-- core-payload-level:4 -->

- **Model Fallback**: 운영자 승인 후에만 승인된 낮은 VRAM 모델로 전환한다.
- **Tool Disable / Revoke**: 복구 중 자동 고동시성 추론을 중단한다.
- **Eval Re-run**: 복구 후 목록/API와 별도 승인된 추론 검증을 수행한다.

##### Stop Conditions

예상 밖 출력, backup 누락, dependency 실패나 승인되지 않은 부작용이면 중단한다. 또한 host `nvidia-smi`·NVIDIA Container Toolkit 검사 실패, daemon 재시작 승인 부재, `08-ai` 밖 영향이 있으면 중단한다.

중단 조건은 Escalation에 기록한다. host `nvidia-smi`·NVIDIA Container Toolkit 검사 실패, daemon 재시작 승인 부재, `08-ai` 밖 영향이 있으면 중단한다.

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

- `docker logs --tail 50 dcgm-exporter`에 장치 초기화 오류가 없고 GPU 지표가 나온다.

###### Evidence
<!-- core-payload-level:4 -->

증거 기록은 아래 항목에 따른다.

###### Observability and Evidence Sources
<!-- core-payload-level:4 -->

- **Logs**: `docker logs --tail 200 dcgm-exporter`
- **Metrics**: `nvidia-smi`의 GPU 사용률·VRAM과 제공되는 GPU exporter 지표
- **Host Evidence**: Docker daemon 재시작 시각, NVIDIA driver·toolkit 버전, `docker inspect`의 device 요청

###### 증거 기록
<!-- core-payload-level:4 -->

- 명령·시각, daemon 재시작 승인과 GPU 전후 상태를 기록한다.
- 실패 검사·증상과 최종 복구 또는 에스컬레이션 상태를 Task/Incident에 남긴다.

##### Unverified Conditions

이 런북이 아직 관찰하지 못한 항목은 다음과 같다. 문서에는 아래 단계의 실행 결과가 기록되어 있지 않다.

- GPU 컨테이너 재시작과 Docker daemon 재시작(승인 필요): 재시작 시각, 승인 기록, GPU 전후 상태를 Task/Incident에 남겨야 한다.
- 복구 후 `dcgm-exporter` 로그 확인: 명령 실행 결과가 필요하다.
- 낮은 VRAM 모델 전환과 승인된 추론 검증(승인 필요): 승인 기록과 검증 결과가 필요하다.

#### Escalation

##### Next Owner

Host `nvidia-smi`, NVIDIA Container Toolkit 검사 실패, daemon 재시작 승인 부재 또는 `08-ai` 밖 영향이면 중단하고 @buenhyden에게 넘긴다. 정제된 로그, 시도한 단계와 현재 복구 상태를 전달한다.

##### Recovery or Forward Repair

위 Steps 절에 기록된 복구만 사용한다. 승인된 daemon 재시작 뒤에도 host GPU runtime이 실패하면 추가 변경을 멈추고 에스컬레이션한다.

###### Safe Rollback or Recovery Procedure
<!-- core-payload-level:4 -->

1. Docker daemon 재시작이 더 넓은 서비스에 영향을 주면 추가 변경을 멈추고 정제된 로그로 에스컬레이션한다.
2. 최근 모델 변경이 VRAM 고갈을 일으켰다면 GPU 컨테이너의 모델을 승인 경계에서 unload 또는 제거한다. 서버 B의 Ollama VRAM은 [Ollama Runbook](0056-ollama.md)이 다룬다.
3. 승인된 daemon 재시작 뒤에도 GPU를 사용할 수 없으면 명시적 owner 승인 아래에서만 degraded 상태를 유지하고 사용자를 Incident 소유자에게 안내한다.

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
