---
title: '{{TITLE}}'
version: 0.1.0
type: governance/workspace-project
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
<!-- Author prompt: Explain what the workspace is and who owns which surface; do not restate policy rules owned elsewhere. -->

## Purpose and Scope

<!-- 작성 가이드: 워크스페이스 정체성과 책임 경계를 처음 확인하는 유지관리자와 AI Agent를 명시한다. docs/00.workspace/01.project의 지속 정본 범위만 소유하며, 정책 규칙·품질 게이트·제품 설계는 각 정본으로 넘긴다. 근거가 되는 저장소 구조, 승인된 요구, 공통 용어집 정의를 사실과 가정으로 나누어 적는다. -->
<!-- Author prompt: Optional. Remove this section when the title and the first role section already say it. -->

{{PURPOSE_READERS_AND_SCOPE}}

## 프로젝트 정체성과 목적

<!-- 작성 가이드: 저장소가 무엇이며 왜 존재하는지, 주요 사용자와 기대 결과를 적는다. -->

{{PROJECT_IDENTITY_AND_PURPOSE}}

## 지원 범위와 비대상

<!-- 작성 가이드: 지원하는 사용 범위와 명시적으로 지원하지 않는 비대상을 구분해 적는다. -->

{{SUPPORTED_SCOPE_AND_NON_GOALS}}

## 디렉터리 및 책임 경계

<!-- 작성 가이드: 최상위 디렉터리별 소유 정본과 책임자를 적는다. 다른 정본의 규칙을 복제하지 않는다. -->

{{DIRECTORY_AND_RESPONSIBILITY_BOUNDARIES}}

## Related Documents

<!-- 작성 가이드: 연관 WS-PRC, WS-QUA, WS-ENV 등 지속 문서 링크만 둔다. 지속 문서에서 docs/02.architecture, docs/03.specs, docs/98.archive 문서로 링크하지 않는다. Diátaxis Explanation·Reference 구분 등 참조한 외부 자료와 적용 이유를 적는다. -->
<!-- Author prompt: Optional. Remove this section when the role sections already carry every link. -->

{{RELATED_DOCUMENTS_AND_SOURCES}}
