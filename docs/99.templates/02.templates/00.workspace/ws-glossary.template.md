---
title: '{{TITLE}}'
version: 0.1.0
type: governance/workspace-glossary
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
<!-- Author prompt: Define local terms only; link the shared glossary for every shared term instead of copying its definition. -->

## Purpose and Scope

<!-- 작성 가이드: 워크스페이스 문서를 읽거나 쓰는 사람과 AI Agent가 로컬 용어의 뜻을 확인할 때 읽는다. 이 워크스페이스에만 쓰이는 로컬 용어만 소유한다. .agents/knowledge/glossary.md의 공통 정의는 복제하지 않는다. 용어를 실제로 사용하는 문서와 공통 용어집의 현재 정의를 확인한 뒤 적는다. -->
<!-- Author prompt: Optional. Remove this section when the title and the first role section already say it. -->

{{PURPOSE_READERS_AND_SCOPE}}

## 용어 정의 규칙

<!-- 작성 가이드: 용어를 추가·변경·폐기하는 규칙과 한 용어에 한 정의만 두는 원칙을 적는다. -->

{{TERM_DEFINITION_RULES}}

## 로컬 용어 표 (용어 · 정의 · 사용 맥락 · 정본 소유자)

<!-- 작성 가이드: 로컬 용어마다 한 행을 둔다. 공통 용어집에 있는 용어는 행을 만들지 않고 링크한다. -->

| Term | Definition | Context | Current Owner |
| --- | --- | --- | --- |
| {{TERM}} | {{DEFINITION}} | {{USAGE_CONTEXT}} | {{CANONICAL_OWNER}} |

{{LOCAL_TERM_NOTES}}

## 공통 용어집과의 경계

<!-- 작성 가이드: 공통 용어집과 이 문서가 나누는 책임과, 충돌 시 공통 정의가 우선함을 적는다. -->

{{SHARED_GLOSSARY_BOUNDARY}}

## Related Documents

<!-- 작성 가이드: 공통 용어집과 용어를 사용하는 지속 문서 링크만 둔다. 지속 문서에서 docs/02.architecture, docs/03.specs, docs/98.archive 문서로 링크하지 않는다. Diátaxis Reference 원칙 등 참조한 외부 자료와 적용 이유를 적는다. -->
<!-- Author prompt: Optional. Remove this section when the role sections already carry every link. -->

{{RELATED_DOCUMENTS_AND_SOURCES}}
