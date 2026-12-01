---
title: "ComfyUI Guide (retired service record)"
version: "2.0.1"
type: "operation/guide"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-01"
layer: "operations"
artifact_id: "GDE-0081"
parent_ids:
- "POL-0081"
created: "2026-09-19"
next_review_at: "2027-05-13"
---

# ComfyUI Guide

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the guide payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose

##### Audience

ComfyUI를 나중에 다시 도입할지 검토하는 `@buenhyden`과 운영자.

##### Outcome

> **ComfyUI는 HOME에서 퇴역했다** (ADR-0064, SPEC-0271 W7). 이 Guide는 실행 중인
> 서비스를 운영하는 문서가 아니라, 나중에 다시 설치할 때 쓸 설정 기록이다.

SPEC-0271 W7이 `infra/08-ai/comfyui/`(Dockerfile, `docker-compose.yml`,
`docker-compose.egress.yml`, README)와 root Compose include, 네트워크
`comfyui_ingress_net`(`10.250.27.0/24`)·`comfyui_egress_net`(`10.250.42.0/24`),
Traefik의 `comfyui_ingress_net` 연결(따라서 `comfyui` SSO 라우트도 없다), `.env.example`
키 `COMFYUI_PORT`·`COMFYUI_ARGS`, `infra/compose-overlays.json`의 overlay 항목,
restic 백업 트리 `ai/comfyui/*`, hardening 예외, tech-stack 행과 SEC01 ledger 행을
제거했다. 프로필 `ai-image`에는 서비스가 없다. 정지된 컨테이너와 Docker volume 7개
(`hy-home-infra_comfyui-{models,custom-nodes,input,output,user,hf-cache,torch-cache}`)는
이후 live에서 제거하고, 호스트 데이터 `~/storage/volumes/ai/comfyui`는 소유자가 삭제한다.

이 문서는 ComfyUI의 내용과 설정을 남기는 유일한 현재 위치이다. 다시 도입하려면 새 ADR과
Spec이 먼저 필요하며 순서는 [Runbook](../../03.runbooks/09.ai-and-search/0081-comfyui.md)이 소유한다.

###### Boundaries
<!-- core-payload-level:4 -->

- Governing architecture: [ComfyUI Policy (retired service)](../../02.policies/09.ai-and-search/0081-comfyui.md)
- [Policy](../../02.policies/09.ai-and-search/0081-comfyui.md), [Runbook](../../03.runbooks/09.ai-and-search/0081-comfyui.md)
- [ComfyUI 저장소](https://github.com/Comfy-Org/ComfyUI), [Manager 가이드](https://docs.comfy.org/manager/overview)
- [버전 레지스트리](../../../../infra/tech-stack.versions.json)는 현재 Compose의 파생 프로젝션이며 제거된 이 서비스를 담지 않는다.
- 아래 코드 블록은 기록이며 현재 Compose 권한이 아니다. 이 Guide는 `implementation_services`를 선언하지 않는다.

#### Prerequisites

##### Environment

###### 제거된 소스 (2026-11-29)
<!-- core-payload-level:4 -->

`FROM`과 `# image:` 줄 끝의 `runtime-version-exception` 주석만 이 문서가 덧붙인 것이고 나머지는 원본 그대로다. 경로 `infra/08-ai/comfyui/`, Git 리비전 `origin/main`(PR 이전)에서 2026-11-29에 제거한
원본이다. 같은 내용은 `git show origin/main:<path>` 또는 PR 이전 커밋 이력에서 다시 읽을 수 있다.

`infra/08-ai/comfyui/Dockerfile`:

```dockerfile
# syntax=docker/dockerfile:1.29@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183

FROM nvidia/cuda:12.9.2-cudnn-runtime-ubuntu24.04@sha256:070f8f2672df1b05b84c0409a5fd1d54ddfd646e5b9d8dee7878131271b563fc <!-- runtime-version-exception: advisory — 제거된 소스의 기록이며 이 저장소가 pin하지 않는다 -->

ARG DEBIAN_FRONTEND=noninteractive
ARG COMFYUI_REF=v0.36.0
ARG PUID=1000
ARG PGID=1000

LABEL org.opencontainers.image.title="hy-home ComfyUI"
LABEL org.opencontainers.image.description="ComfyUI for NVIDIA Pascal / GTX 10-series"
LABEL org.opencontainers.image.source="https://github.com/Comfy-Org/ComfyUI"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    HOME=/home/comfyui \
    HF_HOME=/home/comfyui/.cache/huggingface \
    TORCH_HOME=/home/comfyui/.cache/torch \
    TORCH_CUDA_ARCH_LIST=6.1 \
    NVIDIA_DRIVER_CAPABILITIES=compute,utility \
    COMFYUI_PORT=8188 \
    COMFYUI_PREVIEW_METHOD=none \
    COMFYUI_RESERVE_VRAM=0.5 \
    COMFYUI_ARGS=""

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    ffmpeg \
    git \
    git-lfs \
    libgl1 \
    libglib2.0-0t64 \
    libgomp1 \
    python3 \
    python3-venv \
    build-essential \
    tini \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --gid "${PGID}" comfyui \
    && useradd \
    --uid "${PUID}" \
    --gid "${PGID}" \
    --create-home \
    --home-dir /home/comfyui \
    --shell /bin/bash \
    comfyui

RUN python3 -m venv "${VIRTUAL_ENV}" \
    && python -m pip install --upgrade pip setuptools wheel

# GTX 1060(Pascal)은 CUDA 13 계열 대신 cu126 사용.
RUN python -m pip install \
    torch==2.10.0 \
    torchvision==0.25.0 \
    torchaudio==2.10.0 \
    --index-url https://download.pytorch.org/whl/cu126

WORKDIR /opt

RUN git clone \
    --depth 1 \
    --branch "${COMFYUI_REF}" \
    https://github.com/Comfy-Org/ComfyUI.git \
    /opt/comfyui

WORKDIR /opt/comfyui

# requirements.txt의 torch/torchvision/torchaudio는 위에서 설치한
# cu126 버전으로 이미 충족된다.
RUN python -m pip install -r requirements.txt

# 빌드 시 버전 고정 여부 확인.
# GPU 자체는 build 단계에서 보이지 않을 수 있으므로 런타임 검증은 Compose 기동 후 수행한다.
RUN python - <<'PY'
import torch

assert torch.__version__.startswith("2.10.0"), torch.__version__
assert torch.version.cuda == "12.6", torch.version.cuda

print("PyTorch:", torch.__version__)
print("CUDA runtime:", torch.version.cuda)
PY

RUN mkdir -p \
    /opt/comfyui/models \
    /opt/comfyui/custom_nodes \
    /opt/comfyui/input \
    /opt/comfyui/output \
    /opt/comfyui/user \
    /home/comfyui/.cache/huggingface \
    /home/comfyui/.cache/torch \
    && chown -R comfyui:comfyui \
    /opt/comfyui \
    /opt/venv \
    /home/comfyui

USER comfyui:comfyui

EXPOSE 8188

ENTRYPOINT ["/usr/bin/tini", "--"]

CMD ["/bin/bash", "-lc", "exec python main.py --listen 0.0.0.0 --port \"${COMFYUI_PORT}\" --preview-method \"${COMFYUI_PREVIEW_METHOD}\" --reserve-vram \"${COMFYUI_RESERVE_VRAM}\" ${COMFYUI_ARGS}"]
```

`infra/08-ai/comfyui/docker-compose.yml`:

```yaml
x-tier-label: &tier-label
  hy-home.tier: ai

volumes:
  comfyui-models:
    driver: local
    driver_opts:
      o: bind
      type: none
      device: ${DEFAULT_AI_MODEL_DIR}/comfyui/models
  comfyui-custom-nodes:
    driver: local
    driver_opts:
      o: bind
      type: none
      device: ${DEFAULT_AI_MODEL_DIR}/comfyui/custom_nodes
  comfyui-output:
    driver: local
    driver_opts:
      o: bind
      type: none
      device: ${DEFAULT_AI_MODEL_DIR}/comfyui/output
  comfyui-input:
    driver: local
    driver_opts:
      o: bind
      type: none
      device: ${DEFAULT_AI_MODEL_DIR}/comfyui/input
  comfyui-user:
    driver: local
    driver_opts:
      o: bind
      type: none
      device: ${DEFAULT_AI_MODEL_DIR}/comfyui/user
  comfyui-hf-cache:
    driver: local
    driver_opts:
      o: bind
      type: none
      device: ${DEFAULT_AI_MODEL_DIR}/comfyui/cache/huggingface

  comfyui-torch-cache:
    driver: local
    driver_opts:
      o: bind
      type: none
      device: ${DEFAULT_AI_MODEL_DIR}/comfyui/cache/torch

services:
  comfyui:
    profiles:
      - ai-image
    extends:
      file: ../../common-optimizations.yml
      service: template-stateful-med
    # build:
    #   context: .
    #   dockerfile: Dockerfile
    #   args:
    #     COMFYUI_REF: ${COMFYUI_REF:-v0.36.0}
    #     PUID: ${COMFYUI_UID:-1000}
    #     PGID: ${COMFYUI_GID:-1000}
    # image: hy-home/comfyui:${COMFYUI_IMAGE_TAG:-v0.36.0-cu126} <!-- runtime-version-exception: advisory — 제거된 소스의 기록이며 이 저장소가 pin하지 않는다 -->
    image: yanwk/comfyui-boot:cu126-slim@sha256:f64b9ed83e84820748f442a2701b871e80504e3251abfdb72eda2b493e392669
    container_name: comfyui
    hostname: comfyui
    restart: unless-stopped
    mem_limit: 4g
    # Reservation (measured; SPEC-0263-TSK-0002 Measurements).
    deploy:
      resources:
        reservations:
          cpus: "0.05"
          memory: 64M
    cpus: "2.00"
    gpus: all
    environment:
      TZ: ${DEFAULT_TIMEZONE}
      CLI_ARGS: ${COMFYUI_ARGS:---listen 0.0.0.0 --port ${COMFYUI_PORT:-8188}}
      HF_HOME: /home/comfyui/.cache/huggingface
      TORCH_HOME: /home/comfyui/.cache/torch
      NVIDIA_DRIVER_CAPABILITIES: compute,utility

    networks:
      comfyui_ingress_net: {}
      # openclaw_default:
    volumes:
      - comfyui-models:/root/ComfyUI/models:rw
      - comfyui-custom-nodes:/root/ComfyUI/custom_nodes:rw
      - comfyui-output:/root/ComfyUI/output:rw
      - comfyui-input:/root/ComfyUI/input:rw
      - comfyui-user:/root/ComfyUI/user:rw
      - comfyui-hf-cache:/home/comfyui/.cache/huggingface:rw
      - comfyui-torch-cache:/home/comfyui/.cache/torch:rw
    labels:
      <<: *tier-label
      traefik.docker.network: comfyui_ingress_net
      traefik.enable: 'true'
      traefik.http.routers.comfyui.rule: Host(`comfyui.${DEFAULT_URL}`)
      traefik.http.routers.comfyui.entrypoints: websecure
      traefik.http.routers.comfyui.tls: 'true'
      traefik.http.services.comfyui.loadbalancer.server.port: ${COMFYUI_PORT:-8188}
      traefik.http.routers.comfyui.middlewares: gateway-standard-chain@file,sso-errors@file,sso-auth@file
    shm_size: "2gb"
    healthcheck:
      test:
        - CMD-SHELL
        - wget -qO- http://127.0.0.1:${COMFYUI_PORT:-8188}/system_stats >/dev/null 2>&1
      interval: 30s
      timeout: 10s
      retries: 5
      start_period: 120s
```

`infra/08-ai/comfyui/docker-compose.egress.yml`:

```yaml
# 이 오버레이는 선언된 base의 common-optimizations.yml 설정을 상속합니다.
x-hyhome-overlay:
  version: 1
  base: infra/08-ai/comfyui/docker-compose.yml

# SPEC-0268: maintenance only. Attaches ComfyUI's outbound network and its
# loopback port for model and custom-node installs; recreate ComfyUI without
# this file when the window ends.
services:
  comfyui:
    networks:
      comfyui_egress_net: {}
    ports:
      - "127.0.0.1:8188:${COMFYUI_PORT:-8188}"
```

###### 이전 README의 운영 사실
<!-- core-payload-level:4 -->

- **이미지**: <!-- runtime-version-exception: advisory — 제거된 소스의 기록이며 이 저장소가 pin하지 않는다 --> Compose는 `yanwk/comfyui-boot:cu126-slim`(digest 고정)을 실행했다. 로컬 Dockerfile(`nvidia/cuda` 12.9 cudnn-runtime 기반, ComfyUI `v0.36.0`, PyTorch cu126, GTX 10-series Pascal용 `TORCH_CUDA_ARCH_LIST=6.1`)은 선택되지 않은 빌드 입력이었고 Compose의 `build:` 블록은 주석이었다.
- **GPU**: `gpus: all`, `NVIDIA_DRIVER_CAPABILITIES=compute,utility`, `shm_size: 2gb`, `mem_limit: 4g`, `cpus: 2.00`. Ollama와 GPU를 나누는 동시성은 검증된 적이 없다.
- **Volume과 mount**: 이름 있는 bind volume 7개가 `${DEFAULT_AI_MODEL_DIR}/comfyui/{models,custom_nodes,output,input,user,cache/huggingface,cache/torch}`를 가리켰다. `models`, `custom_nodes`, `input`, `output`, `user`는 `/root/ComfyUI/<dir>`에, 두 캐시는 `/home/comfyui/.cache/{huggingface,torch}`에 mount했다. 보존 대상은 `custom_nodes`, `input`, `output`, `user`였고 `models`와 캐시는 백업에서 제외된 재다운로드 대상이었다.
- **네트워크와 라우트**: 기본은 호스트 포트 없이 Traefik만 함께 붙는 내부 `comfyui_ingress_net`. 라우터 `comfyui.${DEFAULT_URL}`는 `websecure`/TLS에서 `gateway-standard-chain@file,sso-errors@file,sso-auth@file`을 거쳐 포트 `${COMFYUI_PORT:-8188}`로 갔다. ComfyUI 자체 OIDC는 없었다.
- **Egress overlay**: `docker-compose.egress.yml`은 모델·custom node 설치 같은 유지보수 때만 붙였다. 비내부 `comfyui_egress_net`과 `127.0.0.1:8188` 게시를 더하며, 끝나면 overlay 없이 컨테이너를 다시 만들었다(SPEC-0268).
- **환경 키**: `.env.example`의 `COMFYUI_PORT=8188`, `COMFYUI_ARGS`(CLI 인자; 기본은 `--listen 0.0.0.0 --port <포트>`).
- **Manager**: ComfyUI-Manager는 `user` volume의 `__manager/config.ini`에서 `security_level = normal`을 유지해야 했다(이미지 기본은 `weak`).
- **Healthcheck**: `/system_stats` 응답만 확인하며 모델 로드나 워크플로 안전은 증명하지 않는다.
- **라이선스**: ComfyUI는 GPL-3.0이며 custom node와 모델은 별도 라이선스를 갖는다.

##### Authority

재도입과 남은 자원 삭제는 새 ADR·Spec과 @buenhyden의 승인을 따른다([Policy](../../02.policies/09.ai-and-search/0081-comfyui.md)).

#### Procedure

##### Steps

###### 재도입 시 참고
<!-- core-payload-level:4 -->

운영 중인 HOME ComfyUI를 다루는 절차는 없다. 다시 도입하려면 [Policy](../../02.policies/09.ai-and-search/0081-comfyui.md)에 따라 새 ADR과 Spec을 먼저 만들고, [Runbook](../../03.runbooks/09.ai-and-search/0081-comfyui.md)의 복원 순서를 따른다. 위 기록의 이미지 digest, 버전, IP 대역은 2026-11-29 시점 값이므로 재도입 때 다시 확인한다.

##### Expected Results

- 이 기록만으로 제거된 Compose와 Dockerfile을 그대로 다시 만들 수 있다.
- 호스트 데이터는 삭제되었으므로 모델과 산출물은 복원되지 않고 다시 받아야 한다.

#### Troubleshooting

##### Symptoms

현재 HOME에는 ComfyUI 컨테이너, 라우트, 백업 트리가 없다. 이것들이 보이면 퇴역이 되돌려졌거나 잔존 자원이므로 [Runbook](../../03.runbooks/09.ai-and-search/0081-comfyui.md)과 [Policy](../../02.policies/09.ai-and-search/0081-comfyui.md)를 따른다.

##### Next Action

[Runbook](../../03.runbooks/09.ai-and-search/0081-comfyui.md)의 재도입·복원 순서를 확인한다.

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
