---
title: "n8n 독립 워크로드"
version: "1.6.7"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-25"
---

# n8n 독립 워크로드

## Service

### Purpose

기존 n8n의 독립 DEV 통지 소비자 소스와 합성 시험을 보관합니다.

#### Scope

공개 소스·비활성 workflow·합성 fixture에 한정합니다. SQL과 게시 배치는
Airflow의 P04가 소유하며, 실제 import·예약·자격 증명 작업은 Task의 선행 조건을 따릅니다.

#### Structure

- [매니페스트 outbox 통지](manifest-outbox-notifier/README.md): 결정적 생성기,
  제한된 SMTP node와 합성 시험입니다.
- [Blog-data Gateway 설정](blog-gateway/README.md): 메일을 받는 수집 Gateway의 생산자 지도, 지표 주소, 이미지
  빌드 스크립트입니다.
- [일반 이메일](general-mail/README.md): 연구 보고서가 아닌 일반 이메일의 제출·인가·중복 방지·계정 한도·템플릿 일치를 PostgreSQL 함수로 강제하는 계약과 발송 workflow(추적 JSON은 비활성, 운영에는 2026-12-12부터 적용).
- [일일 인프라 상태 메일](infra-status-mail/README.md): GitHub·Docker·Kubernetes 상태를 읽기 전용으로 모아
  일반 이메일 원장에 하루 한 건 제출하는 비활성 흐름과 템플릿 등록 SQL입니다.
- [Vault 보고서 중계](vault-export-relay/README.md): 회차마다 분석 보고서를 Blog-data Gateway로 넘기는 비활성 흐름입니다.
- [n8n 오류 알림](error-alert/README.md): 실패한 흐름을 운영 Telegram으로 알리는 비활성 흐름입니다.
- [Drive 회차 브리핑](drive-briefing/README.md): Google 스프레드시트 트래커의 새 회차를 메일과 Telegram으로 알리고
  빠진 정시 회차를 경고하는 비활성 흐름 두 개와 원장 DDL입니다.
- [Task Runner 예열](task-runner-warmup/README.md): 아침 회차 전에 JS runner를
  미리 띄우는 비활성 흐름입니다.
- [LLM Wiki 작업 dispatch](wiki-dispatch/README.md): Wiki 원천 갱신 작업을 Wiki 작업 API에
  맡기는 비활성 흐름, binding, 응답별 판정 정책입니다.
- [연구 메일](research-mail/README.md): 소유자가 라벨 붙인 Gmail을 Gateway에 생산자 `gmail`로
  제출하는 흐름, ACK가 끝난 연구 보고서를 SMTP와 job별 Telegram으로 보내는 흐름, 두 흐름의 원장 DDL입니다(모두 비활성).
- [검색·수집 도구](search-tools/README.md): 검색 정책 1.1.0을 따라 SearXNG·Firecrawl·Crawl4AI gate를
  부르는 재사용 비활성 흐름 네 개, generator, binding, Firecrawl cloud 예산 원장 DDL입니다.

### Interfaces

없음: 이 디렉터리 자체는 포트나 API를 노출하지 않으며, 워크로드별 입출력은 `blog-gateway/`, `drive-briefing/`, `error-alert/`, `general-mail/`, `infra-status-mail/`, `manifest-outbox-notifier/`, `research-mail/`, `search-tools/`, `task-runner-warmup/`, `vault-export-relay/`, `wiki-dispatch/` 각 README를 따른다.

#### Security Boundary

없음: 이 디렉터리에는 secret 정의와 자격 증명 값이 없다. 실제 import·예약·자격 증명 작업은 Purpose의 Scope가 정한 대로 Task의 선행 조건을 따른다.

## Usage

### Prerequisites

없음: 이 디렉터리는 소스, 비활성 workflow, 합성 fixture만 보관하며 `infra/07-workflow/n8n/docker-compose.yml`은 이 폴더를 참조하지 않는다.

### Selected Start

각 워크로드 README에서 소스 검증 명령과 운영 대기 조건을 확인합니다.
공통 이미지·Compose·네트워크·CI 등록은 총괄 통합 제안으로 전달합니다.

## Checks

### Readiness

없음: 이 디렉터리 자체의 검사는 없으며, 소스 검증 명령은 각 워크로드 README의 Selected Start를 따른다.

### Failure Handling

#### Runbook Links

이 서비스의 런북은 다음과 같다.

- RUN-0053: `docs/05.operations/03.runbooks/08.workflows-and-automation/0053-n8n.md`

#### Related Documents

- [기존 n8n](../README.md)
- [Spec Package 탐색](../../../../docs/03.specs/README.md): 진행 중인 작업은 현재 Task가 기록합니다.

#### Observability and Recovery

없음: 이 디렉터리의 workflow는 비활성이며 자체 헬스체크가 없다. 기존 n8n 서비스의 상태와 복구는 RUN-0053이 소유한다.
