---
title: "Host Storage Placement Policy"
version: "1.1.2"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-08"
layer: "operations"
artifact_id: "POL-0102"
created: "2026-10-27"
next_review_at: "2027-05-13"
---

# Host Storage Placement Policy

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the policy payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Purpose and Scope

##### Objective

이 정책은 개인 PC 호스트에서 Docker·containerd 저장소와 서비스 데이터를 SSD와 HDD 중 어디에 둘지, 그리고 저장소를 SSD로 옮기는 조건을 정한다. SPEC-0246에서 측정·이전·수용한 배치를 현재 운영 기준으로 정한 문서다.

###### Authority
<!-- core-payload-level:4 -->

- 근거와 수용 기록: SPEC-0246(삭제됨, 번호는 Registry `reserved_history`, 본문은 Git history)의
  C1–C6은 모두 소유자가 수용했다.
  - C1(2026-10-19): containerd 이전 뒤 이미지 목록, health, k3d node가 이전 전 snapshot과 같았다.
  - C2: Ollama가 SSD 경로에서 같은 model 목록을 제공하고, 첫 load가 318.4초에서 55.9초로 줄었다.
  - C3: build-cache 하한을 정하고, 보관한 이미지는 digest로 검증했으며, inventory상 소유자 없는 volume·container만 지웠다.
  - C4: 실행 중인 registry image digest가 Compose pin과 같았다.
  - C5(2026-10-27): 소유자가 수용했고, 독립 rules review 뒤 이 정책이 active가 되었다. SMART 기반 이전 조건이 Spec의 측정되지 않은 정격 수명 문구를 대신한다.
  - C6(2026-10-27): 읽기 전용 확인 뒤 소유자가 수용했다. Prometheus·Tempo volume은 SSD `fast-volumes/obs/*`에 bind되고 둘 다 healthy이며 이전 HDD 사본은 없다. Loki·Alloy·Pyroscope는 HDD에 남는다.
- `POL-0102-R7`, `R19`, `R20` 개정(2026-12-06): 소유자 결정 Q11과 SPEC-0276 AC-0045(TSK-0041)를 따른다.

##### Applies To

- 호스트의 containerd `root`, Docker `data-root`, BuildKit build cache, 서비스 named volume과 bind 경로
- 로컬 registry blob, 쓰기가 많은 관측 저장소(Prometheus, Loki, Tempo, Pyroscope, Alloy)
- 루트 파일시스템 여유 공간과 SSD 내구성 예산

###### Exclusions
<!-- core-payload-level:4 -->

- k3s·k3d와 다른 저장소의 데이터는 범위 밖이다.

#### Rules

##### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0102-R1 | 항상 | 필수: 표의 계층별 배치(containerd·Docker root·named volume·Registry·Loki·Pyroscope·Alloy는 HDD, Prometheus·Tempo·루트 FS 여유는 SSD; Ollama 모델은 서버 B가 소유한다(ADR-0064))를 따른다 | `docker info` Docker Root Dir/containerd `root` / `docker volume inspect` device / `df -h /`와 `HostSystemDiskLow` | none |
| POL-0102-R2 | 항상 | 필수: 저장소별 증가 통제(이미지는 registry 보관 후 로컬 삭제, 로그 `max-size` 10m × `max-file` 3, 서비스·저장소별 보존 설정, push 이미지별 ledger 행)를 적용한다 | none | none |
| POL-0102-R3 | 서비스를 SSD로 옮길 때 | 필수: 측정된 지연 문제가 그 서비스를 지목하고 이전 후에도 SSD 여유가 기존 경보 임계값보다 클 때만 옮긴다 | 수동 | Task 기록(측정값과 소유자 결정) |
| POL-0102-R4 | 쓰기가 많은 저장소를 SSD로 옮길 때 | 필수: 24시간 쓰기율과 SMART 사용률 추이로 예측한 SSD 잔여 수명이 5년 이상일 때만 옮긴다 | `scripts/operations/storage-write-rate.py` collect/compare | Task 기록(측정값과 소유자 결정) |
| POL-0102-R5 | 쓰기가 많은 저장소를 SSD로 옮길 때 | 필수: 이미 SSD에 있는 저장소의 쓰기율을 더해 판단한다 | none | none |
| POL-0102-R6 | 쓰기가 많은 저장소를 SSD로 옮길 때 | 금지: 저장소별 적격성을 단순 합산해 모두 SSD로 이전 | none | none |
| POL-0102-R7 | 데이터베이스·WAL·지연에 민감한 queue를 SSD로 옮길 때 | 필수: 측정된 p95/p99 지연, 증가·재작성·이전 복사·백업 staging·여유를 더한 용량, 추가 일일 쓰기량, SSD 마모 기준을 모두 통과하고, 독립 백업이 다른 물리 장치에 남을 때(POL-0021)만 옮긴다 | 수동(`scripts/operations/storage-inventory.py`, `scripts/operations/storage-write-rate.py`) | Task 기록(측정값과 소유자 결정) |
| POL-0102-R8 | 저장소 이전 시 | 필수: 대상 저장소를 멈춘 뒤 복사·권한·mount·health·데이터 조회를 확인한다 | 수동 | none |
| POL-0102-R9 | 이전 위치를 지울 때 | 필수: 검증된 복구 원본을 남긴 상태에서만 이전 위치를 지운다 | 수동 | none |
| POL-0102-R10 | 이전 위치를 지울 때 | 필수: 이전 위치 삭제는 호스트 소유자가 실행한다 | 수동 | none |
| POL-0102-R11 | `containerd`/`docker` unit 기동 | 필수: unit에 `RequiresMountsFor=/home/hyunyoun/storage`를 선언한다 | none | none |
| POL-0102-R12 | 이미지 보관 처리 시 | 필수: registry에 저장된 manifest digest가 push한 digest와 같을 때만 보관 처리한다 | none | none |
| POL-0102-R13 | root 권한이 필요한 호스트 변경 시 | 필수: 호스트 변경은 소유자가 실행하고 소스 변경과 검증은 에이전트가 실행한다 | 수동 | none |
| POL-0102-R14 | 호스트 변경 시 | 필수: 누가 어떤 단계를 실행했는지 Task에 기록한다 | 수동 | none |
| POL-0102-R15 | 항상 | 금지: 무차별 `docker system prune` | 수동 | none |
| POL-0102-R16 | 항상 | 금지: volume 일괄 삭제 | 수동 | none |
| POL-0102-R17 | 항상 | 금지: 검증 없는 `rsync --delete` | 수동 | none |
| POL-0102-R18 | 항상 | 금지: 소유가 확인되지 않은 항목의 삭제 | 수동 | none |
| POL-0102-R19 | 항상 | 필수: 대용량·보관·백업 데이터는 HDD에 둔다. Kafka는 측정값이 달리 보이지 않는 한 HDD에 둔다 | none | none |
| POL-0102-R20 | dataset 배치를 정할 때 | 필수: 24시간 이상 떨어진 두 snapshot의 비교가 나오기 전에는 모든 dataset 결정을 `DEFERRED`로 둔다 | `scripts/operations/storage-write-rate.py` compare | Task 기록 |

###### 배치
<!-- core-payload-level:4 -->

| 저장소 | 계층 | 위치 | 증가 통제 |
| --- | --- | --- | --- |
| 이미지 layer와 snapshot | HDD | containerd `root` = `/home/hyunyoun/storage/containerd` | 쓰지 않는 이미지는 registry에 보관한 뒤 로컬에서 지운다 |
| Build cache | HDD(containerd root 안) | BuildKit | `builder.gc`의 `defaultKeepStorage` 10 GB는 상한이 아니라 10 GiB 예약 하한으로 동작한다 |
| 컨테이너 metadata와 json-file 로그 | HDD | Docker `data-root` = `/home/hyunyoun/storage/docker-root/docker` | 공통 logging 기본값 `max-size` 10m × `max-file` 3 |
| 서비스 named volume | HDD | `${DEFAULT_MOUNT_VOLUME_PATH}` 하위 경로 | 각 서비스 소유 |
| Ollama 모델 | 서버 B | 서버 B 로컬 저장소 | HOME 배치 대상이 아니며 서버 B가 모델 집합을 소유(ADR-0064) |
| Registry blob | HDD | `${DEFAULT_REGISTRY_DIR}` | push한 이미지마다 보관 ledger 행 |
| Prometheus, Tempo | SSD | `${PROMETHEUS_DATA_DIR}`, `${TEMPO_DATA_DIR}`(로컬 `.env`) | 각 저장소 보존 설정 |
| Loki, Pyroscope, Alloy | HDD | `${DEFAULT_OBSERVABILITY_DIR}` 하위 경로 | 각 저장소 보존 설정 |
| 루트 파일시스템 여유 공간 | SSD | `/` | 기존 `HostSystemDiskLow` 경보(여유 25 GiB) |

변수가 비어 있으면 Compose fallback이 HDD 경로를 쓴다. 따라서 SSD 배치는 로컬 `.env`의 저장소별 변수로만 켜지며, 공개 기본값은 바뀌지 않는다.

###### SSD로 옮기는 조건
<!-- core-payload-level:4 -->

- 서비스는 측정된 지연 문제가 그 서비스를 지목하고, 옮긴 뒤에도 SSD 여유 공간이 기존 경보 임계값보다 클 때만 SSD로 옮긴다.
- 쓰기가 많은 저장소는 24시간 쓰기율과 SMART 사용률(percent used) 추이로 예측한 SSD 잔여 수명이 5년 이상일 때만 옮긴다. 이 예측은 제조사 정격 TBW와 다른 값이다. 저장소별 적격성을 단순히 합산해 모두 옮기지 않고, 이미 SSD에 있는 저장소의 쓰기율을 더해 판단한다.
- 데이터베이스·WAL·지연에 민감한 queue는 기본적으로 HDD에 둔다. SSD로는 측정된 p95/p99 지연, 용량(증가·재작성·이전 복사·백업 staging·여유 포함), 추가 일일 쓰기량, SSD 마모 기준을 모두 통과하고 독립 백업이 다른 물리 장치에 남을 때(POL-0021)만 옮긴다.
- 대용량·보관·백업 데이터는 HDD에 둔다. Kafka도 측정값이 달리 보이지 않는 한 HDD에 둔다.
- 24시간 이상 떨어진 두 snapshot을 비교하기 전에는 모든 dataset 결정이 `DEFERRED`다.
- 이전은 대상 저장소를 멈춘 뒤 복사·권한·mount·health·데이터 조회를 확인하고, 검증된 복구 원본을 남긴 상태에서만 이전 위치를 지운다. 이전 위치 삭제는 호스트 소유자가 실행한다.

###### 실행 경계
<!-- core-payload-level:4 -->

- `containerd`와 `docker` unit은 `RequiresMountsFor=/home/hyunyoun/storage`를 선언해 HDD 경로가 mount되지 않은 상태로 시작하지 않는다.
- 이미지는 registry에 저장된 manifest digest가 push한 digest와 같을 때만 보관 처리한다.
- root 권한이 필요한 호스트 변경은 소유자가 실행하고, 소스 변경과 검증은 에이전트가 실행한다. 누가 어떤 단계를 실행했는지 Task에 기록한다.
- 무차별 `docker system prune`, volume 일괄 삭제, 검증 없는 `rsync --delete`는 쓰지 않는다. 소유가 확인되지 않은 항목은 지우지 않는다.

##### Exceptions

###### Exception Conditions
<!-- core-payload-level:4 -->

없음. 새 저장소를 SSD로 옮기려면 위 조건의 측정값과 소유자 결정을 해당 Task에 기록한다.

###### Approval and Review
<!-- core-payload-level:4 -->

- SSD 쓰기율이나 SMART 마모가 바뀌었다고 판단될 때, 또는 새 쓰기 집중 저장소가 추가될 때 다시 측정한다.
- 저장소 이전, 디스크 교체, Docker·containerd root 변경 때 검토한다.

#### Enforcement

##### Mechanisms

- `docker info`의 Docker Root Dir와 containerd 설정의 `root`가 위 경로와 같은지 확인한다.
- `docker volume inspect hy-home-infra_prometheus-data hy-home-infra_tempo-data`의 device가 SSD 경로인지 확인한다.
- `df -h /`와 `HostSystemDiskLow` 경보 상태로 루트 여유 공간을 확인한다.
- 쓰기율 측정은 `scripts/operations/storage-write-rate.py`의 collect/compare를 쓴다. collect는 실행 중인 모든 컨테이너를 기록하고 receipt(boot ID·컨테이너·image ID·장치·원본 sha256)를 남긴다. compare는 재부팅·교체 컨테이너·쓰기 0·24시간 미만 창을 `DEFER`로 둔다. 수집기 3판(2026-12-08)은 장치별 기록 파일(`<label>.cgroup-devices.json`)을 더 남긴다. sysfs로 dm·파티션을 상위 디스크에 연결해 같은 쓰기를 두 번 세지 않고, 저장소마다 SSD·HDD 쓰기를 나누며, 컨테이너 밖 호스트 쓰기(`user.slice`, `system.slice`의 서비스, 나머지 미귀속)를 보고한다. compare의 `--rated-tbw-bytes`를 주면 정격 TBW 기준 잔여 연수가 배치 판정 기준(`binding_basis: rated_tbw`)이 되고, 마모 지표 기준은 `ssd_years_wear_indicator`로 함께 남는다. 2판 snapshot은 2판 회계(상한)로 비교한다.
- dataset과 물리 장치 대조는 `python3 scripts/operations/storage-inventory.py`(읽기 전용, `--sizes`는 경로별 사용량)를 쓴다.

###### Stage 2 re-examination
<!-- core-payload-level:4 -->

`HostSystemDiskLow`의 여유 25 GiB와 SSD 잔여 수명 5년 기준은 유지하되 D-STORAGE stage 2에서 다시 검토한다. 2026-12-06 소유자가 실행한 SMART(TSK-0041)는 두 관점이 다르다. 마모 지표(26% 사용, 약 4.7년)로는 누적 평균에서 약 13년이 남는다. 정격 TBW 80 TB(제조사 자료로 확인 전)로는 쓴 양 약 44.8 TB, 일 평균 약 26 GB로 약 3.7년이 남아 이미 5년보다 짧다. 따라서 SSD로 옮기는 dataset은 일일 쓰기를 거의 더하지 않아야 한다. 두 디스크 모두 약 4.7년 사용했으므로 dataset 백업을 다른 물리 장치에 두는 조건(POL-0021)을 stage 2 기준으로 둔다.

2026-12-06 확인: 운영 SSD(Crucial MX300 275 GB)의 제조사 정격은 80 TBW다(공식 제품 flyer). 누적 쓰기 44.78 TB를 빼면 약 35.2 TB가 남고, 하루 약 26 GB면 약 3.7년이다. 지금 쓰기율로도 5년 기준보다 짧으므로 SSD로 옮기는 데이터셋의 추가 쓰기는 stage 2에서 엄격히 본다(SPEC-0276 TSK-0041 E10).

###### Current reconciliation boundary
<!-- core-payload-level:4 -->

2026-11-03 P09는 이 정책과 위 Authority에 요약한 SPEC-0246 C1–C6 수용 기록을 읽기 전용으로 대조한다.
그 작업의 Docker root metadata와 짧은 사용량 표본은 현재 배치·실행 상태를 바꾸거나
용량, RPO/RTO, 피크 또는 에너지 예산을 수용하는 근거가 아니다. 관측 환경의 read-only
mount 표시는 호스트 mount 실패로 해석하지 않는다. Prometheus·Tempo SSD 및
Loki·Alloy·Pyroscope와 containerd/Docker/BuildKit HDD의 수용된 배치는 새로운 측정된
drift와 명시적 소유자 승인이 없는 한 유지한다.

##### Limits

다음 규칙은 정책이 이름 있는 자동 검사를 연결하지 않았다.

- 이름 있는 검사 없음(배치): `POL-0102-R2`, `POL-0102-R19`
- 이름 있는 검사 없음(SSD 이전): `POL-0102-R5`, `POL-0102-R6`
- 수동 검토·승인에 의존(DB·queue SSD 이전): `POL-0102-R7`
- 사람이 실행하는 비교에 의존(dataset 결정 보류): `POL-0102-R20`
- 이름 있는 검사 없음(실행 경계): `POL-0102-R11`, `POL-0102-R12`
- 수동 검토·승인에 의존(SSD 이전): `POL-0102-R3`
- 수동 검토·승인에 의존(이전 절차): `POL-0102-R8`, `POL-0102-R9`, `POL-0102-R10`
- 수동 검토·승인에 의존(호스트 변경 분담): `POL-0102-R13`, `POL-0102-R14`
- 수동 검토·승인에 의존(삭제 금지): `POL-0102-R15`, `POL-0102-R16`, `POL-0102-R17`, `POL-0102-R18`
- 정책이 스스로 밝힌 한계: 배치 확인(`docker info`, `docker volume inspect`, `df -h /`)과 쓰기율 측정은 사람이 실행하는 확인이며 지속 검사 게이트가 아니다.
- SMART 기반 잔여 수명 예측은 제조사 정격 TBW와 다른 값이다.
- 2026-11-03 읽기 전용 대조의 짧은 사용량 표본은 용량, RPO/RTO, 피크, 에너지 예산을 수용하는 근거가 아니다.

#### Ownership

##### Owner

책임 소유자는 frontmatter `owner`인 **@buenhyden**이다.

##### Review Triggers

- 같은 번호 `0102`의 Guide/Runbook은 없다.
- [Prometheus Guide](../../01.guides/07.observability/0045-prometheus.md)
- [Backup and Restore Policy](0021-backup-and-restore.md)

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
