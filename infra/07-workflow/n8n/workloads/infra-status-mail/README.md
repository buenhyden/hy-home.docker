---
title: "일일 인프라 상태 메일"
version: "1.1.5"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-25"
---

# 일일 인프라 상태 메일

## Service

### Purpose

Hermes가 2026-12-04까지 직접 보내던 `[일일 보고] GitHub · Docker · Kubernetes` 메일을 n8n으로 되살립니다. 2026-12-04에 Hermes 직접 발송을 끄고 2026-12-09에 n8n을 유일한 발송 경로로 정한 뒤, 뉴스·DevOps·사업 아이디어 연구 보고서는 `research-mail`로 이어졌지만 이 운영 상태 보고서는 대체 경로가 없었습니다. 소유자가 2026-12-14 이 채팅에서 "n8n 상태 메일 신설"을 선택했습니다.

#### Scope

매일 07:10 KST에 읽기 전용으로 상태를 모아 일반 이메일 원장(`general-mail`)에 템플릿 요청 한 건을 제출합니다. SMTP 발송·계정 한도·결과 기록은 `general-mail`의 발송 workflow가 맡으므로 이 흐름은 SMTP credential과 주소를 갖지 않습니다. 소스와 격리 시험만 있고, 운영 DB 적용·credential 연결·import·활성화는 하지 않았습니다.

#### Structure

- [generate_flow.py](generate_flow.py): workflow 생성기입니다. JSON은 직접 고치지 않고 이 파일을 고친 뒤 다시 생성합니다.
- [infra-status-mail.json](infra-status-mail.json): 생성된 workflow(17 node, `active:false`, credential 없음, 실행 제한 120초, 실행 데이터 저장 안 함)입니다.
- [register.sql](register.sql): `general_mail`에 템플릿 `infra-status` 1판과 등록 조합(`n8n-ops`, 목적 `infra-status`, 수신처 `owner`, 발신 `main`)을 넣는 소유자용 SQL입니다. 주소는 없고 다시 실행해도 바뀌지 않습니다.

### Interfaces

| Interface | Producer | Consumer | Contract | Failure |
| --- | --- | --- | --- | --- |
| GitHub REST `GET /user/repos`, `GET /search/issues` | GitHub | `GitHub Repos`, `GitHub Open PRs` | header credential `github-status-read`(fine-grained PAT, Metadata·Issues·Pull requests 읽기) | 응답 없음이나 2xx 아님은 수집 실패 1건 |
| Prometheus `GET /api/v1/query` | `prometheus:9090` (obs_net) | Docker·K8s 질의 6개, Gatus 질의 1개(`gatus_results_endpoint_success`, 결과가 1이 아닌 엔드포인트) | 인증 없음, 즉시 질의 | 실패 응답이나 필수 질의의 빈 결과는 수집 실패 1건 |
| Alertmanager `GET /api/v2/alerts` | `alertmanager:9093` | `Alertmanager Alerts` | 활성·비침묵·비억제 경보 | 수집 실패 1건 |
| `general_mail.submit(...)` | 이 흐름(생산자 `n8n-ops`) | 일반 이메일 원장 | 키 `infra-status:<KST 날짜>`, 변수 `date`·`issues`·`body`, 그날 23:59:59 KST 만료 | `accepted`·`duplicate`·`idempotency_conflict` 밖의 답은 `Check Submit`이 실행을 실패시킴 |

#### Inputs and Outputs

메일 제목은 `[일일 상태] GitHub·Docker·Kubernetes | <날짜> KST · 이상 <N>건`, 본문은 요약·먼저 볼 것·GitHub·Docker·Kubernetes·경보와 상태 점검·수집 실패 순의 일반 텍스트입니다. 이상 건수는 24시간 안 재시작 컨테이너, down 수집 대상(`expected_state="off"`로 꺼 두기로 한 대상은 제외), Ready가 아닌 노드, Pending·Failed·Unknown 파드 수, 재시작한 파드 컨테이너, 활성 경보, 실패 엔드포인트, 수집 실패 출처를 더한 값입니다. 이상이 없어도 "이상 없음"으로 매일 보내므로, 메일이 오지 않은 날은 장애 신호입니다. 목록은 항목마다 20건까지 싣고 나머지는 건수만 적습니다.

메일이 접수되면 HyOptBot 채팅(`drive-missing`)으로 요약 한 통을 보냅니다. 이상 건수, 영역별 숫자, 이상 항목 8건과 접힌 나머지를 싣습니다. 같은 날 다시 실행하면 보내지 않습니다. 실행이 실패하면 [오류 알림](../error-alert/README.md)이 알립니다.

#### Security Boundary

모든 수집은 GET이며 리다이렉트를 따르지 않습니다. GitHub 토큰은 n8n credential에만 있고 읽기 권한만 줍니다. Docker socket은 쓰지 않습니다. 주소·SMTP 자격은 `general-mail`의 `recipient`·`sender_profile` 표와 발송 workflow에만 있습니다. 데이터에 든 `{{`는 `{ {`로 바꿔 템플릿 렌더러가 거부하지 않게 하고, 줄바꿈은 한 줄로 접습니다.

## Usage

### Prerequisites

`general-mail` 원장과 발송 workflow가 운영 중이어야 합니다(2026-12-12 활성). 생산자 `n8n-ops`로 매핑된 DB role의 n8n Postgres credential이 필요합니다. Prometheus의 `cluster="k3d-hyhome"` kube-state-metrics 시계열은 경보 규칙이 쓰는 것과 같으며, 비어 있으면 그 질의는 수집 실패로 보고됩니다.

### Selected Start

소스 검증: `python3 -m unittest tests.validation.test_n8n_infra_status_mail`.

소유자 적용 순서(이 PR 병합 뒤):

1. 운영 DB에서 `register.sql`을 실행합니다. 기존 수신처 참조가 `owner`가 아니면 이 파일과 `generate_flow.py`의 `'owner'`를 같은 값으로 바꾸고 재생성합니다.
2. GitHub fine-grained PAT(Metadata·Issues·Pull requests 읽기)를 만들어 n8n header credential `github-status-read`(`Authorization: Bearer ...`)로 등록합니다.
3. `infra-status-mail.json`을 비활성으로 import하고 `GitHub Repos`·`GitHub Open PRs`에 그 credential을, `Submit Mail`과 `Chat`에 생산자 role의 Postgres credential을, `Send Telegram`에 HyOptBot 자격을 연결합니다.
4. 편집기에서 한 번 실행해 `Submit Mail`이 `accepted`인지, 다음 `General Mail: Send` 실행 뒤 메일 한 통이 왔는지 확인합니다. 편집기 실행 기록은 수집 데이터를 담으므로 확인 뒤 지웁니다.
5. 활성화하고 다음 날 07:10 실행의 자연 발송을 확인합니다.

2026-12-25 기준 1~5단계를 마쳤고, 07:10 예약 메일은 2026-12-23과 24일에 나갔습니다. 2026-12-25에는 task runner가 멈춰 나가지 않았습니다. 남은 확인은 새 형식의 메일과 Telegram 요약이 다음 07:10 실행에서 한 통씩 오는지입니다. 생성기 일치·비활성·SMTP node 없음·허용 host, 격리 원장의 `accepted` 뒤 `duplicate`, PR 호스팅 검사는 통과했습니다. 남은 두 관찰은 소유자 @buenhyden이 맡고 n8n Runbook(`docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`, Unverified Conditions)이 추적합니다.

## Checks

### Readiness

`tests/validation/test_n8n_infra_status_mail.py`: 생성기 출력과 커밋 JSON 일치, 비활성·실행 제한·저장 안 함, SMTP node 없음, 모든 HTTP node의 GET·허용 host·리다이렉트 끔·GitHub만 인증, 주소 없음, 제출 질의의 등록 조합, 보고서 생성(정상 0건, 이상·수집 실패 계산, 빈 K8s 결과, `{{` 차단), 제출 거부 시 실패를 검사합니다. `HYHOME_INTEGRATION=1`이면 격리 PostgreSQL에 두 원장과 `register.sql`을 적용하고 흐름의 질의로 `accepted` 뒤 `duplicate`를 확인합니다.

### Failure Handling

#### Runbook Links

- [n8n 독립 워크로드](../README.md)
- [일반 이메일](../general-mail/README.md)

#### Observability and Recovery

실행 데이터를 저장하지 않으므로 결과는 `general_mail.request`의 `infra-status:<날짜>` 행 상태로 확인합니다. 행이 없으면 이 흐름이 실패한 것이고, 행이 `sent`가 아니면 `general-mail` 쪽 문제입니다. 같은 날 다시 실행해도 원장이 중복이나 충돌로 막아 두 번 보내지 않습니다.
