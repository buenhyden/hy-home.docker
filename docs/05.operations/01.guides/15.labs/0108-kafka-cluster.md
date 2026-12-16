---
title: "Kafka Cluster LAB Usage Guide"
version: "1.1.0"
type: "operation/guide"
status: "draft"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-13"
layer: "operations"
artifact_id: "GDE-0108"
parent_ids:
- "POL-0108"
implementation_services:
  labs/kafka-cluster/docker-compose.yml:
  - lab-kafka-1
  - lab-kafka-2
  - lab-kafka-3
  - lab-kafka-exporter
  - lab-kafka-init
  - lab-schema-registry
  - lab-kafka-connect
created: "2026-11-05"
next_review_at: "2027-05-13"
---

# Kafka Cluster LAB Usage Guide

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

세 broker KRaft cluster LAB의 구성, 격리 경계와 정적 검증을 이해하려는 운영자, 개발자, AI Agent가 읽는다.

##### Outcome

[`labs/kafka-cluster/docker-compose.yml`](../../../../labs/kafka-cluster/docker-compose.yml)은
독립 Compose project `hy-home-lab-kafka`의 세 broker KRaft cluster LAB이다. 정상 root는 이 파일을
include하지 않는다. 세 broker가 한 host를 공유하므로 host 장애 가용성 실험이 아니다.

대상 독자: 운영자, 개발자, AI Agent.

목적: Kafka LAB의 구성, 격리 경계와 정적 검증을 현재 Compose와 맞춰 이해한다. HOME의
단일 broker는 [GDE-0036](../06.messaging-and-cdc/0036-kafka.md)이 다룬다.

###### Traceability
<!-- core-payload-level:4 -->

- Artifact: `GDE-0108`; governing policy: `POL-0108`.
- Version projection: [tech-stack versions](../../../../infra/tech-stack.versions.json)는 Compose에서 파생된 drift 증거이며 정확한 pin은 Compose가 소유한다.
- Runtime authority: `labs/kafka-cluster/docker-compose.yml`.

###### Related Documents
<!-- core-payload-level:4 -->

- [Operations policy](../../02.policies/15.labs/0108-kafka-cluster.md)
- [Kafka LAB README](../../../../labs/kafka-cluster/README.md)
- [Kafka LAB runbook](../../03.runbooks/15.labs/0108-kafka-cluster.md)
- [LAB promotion policy](../../02.policies/15.labs/0107-lab-promotion.md)
- [HOME Kafka guide](../06.messaging-and-cdc/0036-kafka.md)
- [Apache Kafka KRaft](https://kafka.apache.org/documentation/#kraft)

#### Prerequisites

##### Environment

`lab-kafka` profile이 전체 closure를 선택한다.

| 서비스 | 역할 | 준비 상태 판단 |
| --- | --- | --- |
| `lab-kafka-1`, `lab-kafka-2`, `lab-kafka-3` | KRaft broker와 controller를 겸하는 node | `kafka-broker-api-versions` healthcheck; topic·ISR 상태는 별도 확인 |
| `lab-kafka-exporter` | `lab-kafka-1`을 target으로 하는 metrics exporter | `/metrics` 응답; scrape 연결은 없음 |
| `lab-kafka-init` | `lab-events`(3 partition)와 `lab-logs`(6 partition)를 replication factor 3으로 만드는 one-shot job | 종료 코드; 실제 topic 상태는 별도 확인 |
| `lab-schema-registry` | Avro 등 schema 저장소; 세 broker의 `_schemas` topic(replication factor 3)을 쓴다 | `sr-ready` healthcheck; subject 상태는 별도 확인 |
| `lab-kafka-connect` | Debezium PostgreSQL plugin을 담은 Connect worker(`lab-schema-registry`를 converter로 사용) | `/connectors` REST 200 healthcheck; connector는 선언하지 않음 |

- 정확한 image pin, limit과 template은 Compose와
  [공통 template](../../../../infra/common-optimizations.yml)이 소유한다. broker는
  `template-stateful-high`를 extend하고 CPU 0.75, memory 1536m로 제한한다.
- `KAFKA_MIN_INSYNC_REPLICAS`가 2이므로 `acks=all` 쓰기는 broker 하나의 손실을 견딘다.
  topic 자동 생성은 꺼져 있다.
- broker 상태는 `${LAB_DATA_DIR}/kafka/{1,2,3}`의 bind volume이며 HOME
  `${DEFAULT_MESSAGE_BROKER_DIR}`와 분리된다.
- `lab_kafka_net`은 internal network다. host port, HOME `kafka_net`, secret은 연결하지 않는다.
  Schema Registry와 Connect는 이 LAB network 안에서만 도달한다. PLAINTEXT 접근은 LAB network 안에 한정한다.
- Schema Registry와 Connect는 2026-11-10 owner 결정(PROD-ADR-0022 개정)으로 HOME `05-messaging`에서 옮겼다.
  HOME에서는 connector 0개, subject 0개였고 CDC 원천 DB `platform_dev`도 없었다. 이 LAB에는 connector,
  원천 DB, credential, gateway route가 없어 connector 등록은 운영자 승인 단계다. 현재 소스에는
  Debezium PostgreSQL plugin을 담은 Connect image build(`labs/kafka-cluster/connect/Dockerfile`)만
  있다. connector 정의나 예시, CDC용 복제 role provisioning SQL, Connect secret renderer는 어디에도
  선언되어 있지 않으므로 connector를 쓰려면 그 정의, 원천 DB 권한, credential을 새로 검토하고
  승인받아야 한다.
  Connect 상태(`_connect-*` topic)는 broker에 있고 별도 data volume이 없다.

##### Authority

이 LAB은 host port, HOME `kafka_net`, secret을 연결하지 않으며 connector 등록은 운영자 승인 단계다.

#### Procedure

##### Steps

###### Operator input
<!-- core-payload-level:4 -->

`LAB_KAFKA_CLUSTER_ID`는 필수이며 HOME `KAFKA_CLUSTER_ID`와 달라야 하고 KRaft 형식이어야 한다.
HOME 입력의 render는 `NOT_RUN`이다. 2026-11-05 controller 보고에 따르면 `labs/.env`에 이 값이
없다(agent는 그 파일을 읽지 않는다). owner가 `labs/.env`에 값을 넣어야 HOME render, `lab.py check`와 readiness 검사를 실행할 수 있다.

###### Static check
<!-- core-payload-level:4 -->

repository root에서 합성 LAB 경로와 HOME과 다른 LAB ID로 render한다. 이 명령은 서비스를 시작하지
않는다.

```bash
LAB_DATA_DIR=/tmp/hyhome-lab-kafka-synthetic LAB_KAFKA_CLUSTER_ID=MkU3OEVBNTcwNTJENDM2Qk docker compose --env-file labs/.env.example -f labs/kafka-cluster/docker-compose.yml --profile lab-kafka config --quiet
```

기동과 정지는 [RUN-0108](../../03.runbooks/15.labs/0108-kafka-cluster.md)의 `lab.py` 절차만 쓴다.
이 LAB은 HOME에서 기동된 기록이 없으므로 runtime 동작, topic 생성과 복구는 미검증이다.

###### Promotion
<!-- core-payload-level:4 -->

[LAB Promotion Policy](../../02.policies/15.labs/0107-lab-promotion.md)은
HOME 단일 broker와 초기화·exporter·UI를 유지하고 Schema Registry와 Connect를 이 LAB으로 옮긴
결정이다. [promotion manifest](../../../../labs/kafka-cluster/promotion.yaml)는 HOME broker 교체를
검토하기 위한 `replace-same` 후보이며 실행 승인을 담지 않는다. HOME 교체를 다시 검토하려면
현행 구조 결정의 변경을 승인받고 [POL-0107](../../02.policies/15.labs/0107-lab-promotion.md)의
별도 Task 절차를 따른다.

###### Exceptions
<!-- core-payload-level:4 -->

이 가이드는 Troubleshooting에 적은 내용 외의 예외를 따로 기록하지 않는다.

##### Expected Results

정확한 profile, 세 data 경로의 분리, internal network, 서로 다른 cluster ID와 limit을 render로
확인한다. 정적 통과는 configuration 증거일 뿐이다.

#### Troubleshooting

##### Symptoms

- render가 `set a unique LAB KRaft cluster ID`로 실패하면 `LAB_KAFKA_CLUSTER_ID`가 없다.
- render가 `set isolated LAB data root`로 실패하면 `LAB_DATA_DIR`이 없다.
- broker가 healthy가 되지 않으면 [RUN-0108](../../03.runbooks/15.labs/0108-kafka-cluster.md)의 진단으로 넘긴다.

###### Runbook Handoff
<!-- core-payload-level:4 -->

정적 점검, 기동·정지와 복구 계획은 [RUN-0108](../../03.runbooks/15.labs/0108-kafka-cluster.md)을 따른다.

##### Next Action

증상이 계속되면 [RUN-0108](../../03.runbooks/15.labs/0108-kafka-cluster.md)를 따른다. broker가 healthy가 되지 않으면 이 runbook의 진단으로 넘긴다.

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
