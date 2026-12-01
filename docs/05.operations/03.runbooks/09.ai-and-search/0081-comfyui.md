---
title: "ComfyUI Runbook (reinstall and restore)"
version: "2.0.1"
type: "operation/runbook"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-01"
layer: "operations"
artifact_id: "RUN-0081"
parent_ids:
- "GDE-0081"
created: "2026-09-19"
next_review_at: "2027-05-13"
---

# ComfyUI Runbook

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

ComfyUI는 HOME에서 퇴역했다(ADR-0064, SPEC-0271 W7). 이 런북은 실행 중인 서비스의 복구가 아니라, 나중에 ComfyUI를 다시 도입하거나 퇴역 후 남은 자원을 확인할 때의 순서를 다룬다.

##### Targets

- 관장 architecture: [ComfyUI Policy (retired service)](../../02.policies/09.ai-and-search/0081-comfyui.md)
- 대상 peer 문서: [Guide](../../01.guides/09.ai-and-search/0081-comfyui.md), [Policy](../../02.policies/09.ai-and-search/0081-comfyui.md)
- [중앙 backup 정책](../../02.policies/10.platform-and-backup/0021-backup-and-restore.md)

#### Preflight

##### Authority

재도입은 새 ADR과 Spec이 승인된 뒤에만 시작한다. 이 런북은 승인을 대신하지 않는다.

###### Execution Boundary
<!-- core-payload-level:4 -->

Git 이력 읽기와 문서 검토는 승인 없이 할 수 있다. Compose 변경, 이미지 빌드·pull, volume 생성·삭제, 데이터 복원은 승인된 Spec의 Task 범위에서만 실행한다.

##### Environment

###### Service lifecycle prerequisites
<!-- core-payload-level:4 -->

- 호스트 데이터 `~/storage/volumes/ai/comfyui`는 퇴역 후 소유자가 삭제했다. 모델, custom node, 입력·출력, 사용자 설정은 복원할 수 없으며 모델은 다시 내려받는다.
- 제거된 원본(Dockerfile, `docker-compose.yml`, `docker-compose.egress.yml`)과 설정 요약은 [GDE-0081](../../01.guides/09.ai-and-search/0081-comfyui.md)에 있다.
- 호스트 GPU와 NVIDIA Container Toolkit이 필요하면 [GPU 복구 런북](0055-gpu-recovery.md)을 먼저 확인한다.

#### Procedure

##### Steps

| Step | Action | Expected Result | On Failure |
| --- | --- | --- | --- |
| 1 | 새 ADR과 Spec을 승인받는다 | 승인 기록이 있다 | 중단하고 @buenhyden에게 escalation |
| 2 | Git 이력에서 제거된 원본을 읽고 파일을 복원한다 | 복원한 파일이 GDE-0081 기록과 일치한다 | 중단하고 @buenhyden에게 escalation |
| 3 | include, 네트워크, Traefik 연결, `.env.example` 키, overlay 등록, 백업 트리를 되살린다 | `docker compose --profile ai-image config --quiet`가 성공한다 | 변경을 되돌리고 escalation |
| 4 | 호스트 디렉터리를 새로 만들고 모델을 다시 받는다 | 출처와 checksum이 기록된다 | 중단하고 escalation |

절차는 아래 항목에 따른다.

###### 재도입 복원 순서
<!-- core-payload-level:4 -->

1. 새 ADR과 Spec을 승인받는다(POL-0081-R24).
2. Git 이력에서 `infra/08-ai/comfyui/`를 읽는다. 예: `git show origin/main:infra/08-ai/comfyui/docker-compose.yml`(PR 병합 이후에는 병합 이전 커밋을 쓴다). 이미지 digest, 버전, IP 대역은 그대로 믿지 말고 다시 확인한다.
3. 파일을 복원한다: `infra/08-ai/comfyui/{Dockerfile,docker-compose.yml,docker-compose.egress.yml}`, README.
4. root `docker-compose.yml`의 include를 되살린다.
5. 네트워크를 되살린다: `comfyui_ingress_net`(`10.250.27.0/24`), 유지보수 overlay용 `comfyui_egress_net`(`10.250.42.0/24`). 대역은 이후 다른 네트워크가 쓰는지 [IP 관리 Guide](../../01.guides/02.gateway-and-networking/0077-ip-address-management.md)로 먼저 확인한다.
6. Traefik Compose에 `comfyui_ingress_net` 연결을 되돌린다. 그러면 `comfyui` SSO 라우트도 돌아오므로 [인증 통합 Guide](../../01.guides/03.identity-and-access/0079-application-auth-integration.md)의 `sso-auth` 라우터 목록과 개수를 함께 고친다.
7. `.env.example`에 `DEFAULT_AI_MODEL_DIR`(`${DEFAULT_MOUNT_VOLUME_PATH}/ai`), `COMFYUI_PORT`(기본 `8188`)와 `COMFYUI_ARGS`를 되살린다. 값은 비밀이 아니다.
8. `infra/compose-overlays.json`의 overlay 항목, 하드닝 예외, tech-stack 행, SEC01 ledger 행을 되살린다.
9. 백업 트리를 되살린다: restic `state-include`의 `ai/comfyui/{custom_nodes,input,output,user}`와 `state-exclude`의 `ai/comfyui/{models,cache}`.
10. 호스트 디렉터리 `${DEFAULT_AI_MODEL_DIR}/comfyui/{models,custom_nodes,input,output,user,cache/huggingface,cache/torch}`를 새로 만든다. 모델은 출처와 checksum/라이선스를 기록하고 내려받는다. 유지보수 overlay는 모델·custom node 설치 동안에만 붙이고 끝나면 overlay 없이 다시 만든다.
11. Policy [POL-0078](../../02.policies/01.common/0078-compose-profile-vocabulary.md)의 프로필 어휘에 `ai-image`와 overlay 행을 되살린다.

##### Stop Conditions

- 승인된 ADR·Spec이 없다.
- 복원한 네트워크 대역이 다른 네트워크와 겹친다.
- 남아 있다고 가정한 호스트 데이터나 volume이 실제로 없다(정상이다). 데이터가 있다고 가정하는 단계에서 멈추고 새로 만든다.
- 남은 컨테이너·volume·호스트 데이터를 승인 없이 삭제하려는 경우(POL-0081-R26).

#### Verification

##### Expected Results

###### Service Checks
<!-- core-payload-level:4 -->

재도입 뒤 저장소 루트에서 `docker compose --profile ai-image config --quiet`, `python3 scripts/validation/check-operations-catalog.py`, `python3 scripts/validation/check-document-metadata.py --mode check-changed --base-ref origin/main`을 실행한다. 승인된 런타임에서 `/system_stats`, GPU 가시성, 대표 워크플로를 확인한다.

###### Evidence
<!-- core-payload-level:4 -->

복원한 파일 목록, 확인한 IP 대역, 명령의 마지막 출력 줄, 모델 출처와 checksum을 Task에 마스킹해 남긴다.

##### Unverified Conditions

- 재도입 순서는 실행된 적이 없다(`NOT_RUN`).
- 이미지 digest와 CUDA/드라이버 호환성은 재도입 시점에 다시 확인해야 한다.

#### Escalation

##### Next Owner

`@buenhyden`이 재도입 여부와 남은 자원 삭제를 승인한다.

##### Recovery or Forward Repair

복원 중 실패하면 변경을 되돌려 퇴역 상태로 돌아간다. 퇴역 상태가 기준선이므로 별도의 데이터 복구는 없다.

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
