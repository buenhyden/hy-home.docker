---
title: '{{TITLE}}'
version: 0.1.0
type: governance/workspace-environment-spec
status: draft
owner: '{{OWNER}}'
document_scope:
  subject: '{{DOCUMENT_SUBJECT}}'
  layer: workspace
updated: '{{UPDATED}}'
artifact_id: '{{ARTIFACT_ID}}'
created: '{{CREATED}}'
---

# {{TITLE}}

<!-- Author prompt: Replace every {{UPPER_SNAKE_CASE}} value and remove this comment before publishing. -->
<!-- Author prompt: Write body prose in English; keep headings, paths, identifiers, and commands unchanged. -->
<!-- Author prompt: List only observed support; mark anything unverified as unobserved rather than supported. -->

## Purpose and Scope

<!-- 작성 가이드: 개발자와 AI Agent가 지원 OS, 샌드박스, 러너 경계를 확인할 때 읽는다. 워크스페이스 실행 환경의 정본이며, 제품 운영 인프라 설정과 분리한다. 호스트 OS, Git 워크트리, AI Agent 실행 전제를 확인한 사실과 가정으로 나누어 적는다. -->
<!-- Author prompt: Optional. Remove this section when the title and the first role section already say it. -->

{{PURPOSE_READERS_AND_SCOPE}}

## 지원 OS 및 툴체인 매트릭스

<!-- 작성 가이드: OS별 지원 여부와 필요한 툴체인 버전을 적는다. -->

{{OS_AND_TOOLCHAIN_MATRIX}}

## AI Agent 샌드박스 및 권한 경계

<!-- 작성 가이드: Agent별 허용 범위와 차단 범위, 승인이 필요한 작업을 적는다. -->

{{AGENT_SANDBOX_AND_PERMISSION_BOUNDARY}}

## 러너(Runner) 및 시크릿 경계

<!-- 작성 가이드: 호스팅 러너와 자체 러너의 분리, 시크릿 보호 규칙을 적는다. 시크릿 값은 적지 않는다. -->

{{RUNNER_AND_SECRET_BOUNDARY}}

## 미지원·미관측 경계

<!-- 작성 가이드: 아직 검증되지 않은 OS와 기능을 적는다. 미관측을 성공으로 기재하지 않는다. -->

{{UNSUPPORTED_AND_UNOBSERVED_BOUNDARY}}

## Related Documents

<!-- 작성 가이드: 연관 WS-QUA, WS-MNT 등 지속 문서 링크만 둔다. 지속 문서에서 docs/02.architecture, docs/03.specs, docs/98.archive 문서로 링크하지 않는다. 공식 OS, 러너, 공급자 샌드박스 문서와 적용 이유를 적는다. -->
<!-- Author prompt: Optional. Remove this section when the role sections already carry every link. -->

{{RELATED_DOCUMENTS_AND_SOURCES}}
