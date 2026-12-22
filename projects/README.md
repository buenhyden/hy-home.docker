---
title: "Projects Surface"
version: "2.1.1"
type: "common/readme"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-22"
created: "2026-01-12"
---

# projects

> 보조 애플리케이션과 실험용 프로젝트를 parent repo의 인프라 문서 체계와 연결하는 작업 공간

## Purpose

### Audience

이 README의 주요 독자:

- Developers
- Documentation Writers

### Outcome

#### Project Role

`projects/`는 `hy-home.docker` 인프라 위에서 함께 관리되는 보조 프로젝트를 둡니다. 현재 parent repo가 직접 관리하는 하위 프로젝트는 [`crawl4ai/`](crawl4ai/README.md)입니다. Storybook 디자인 시스템 작업공간은 2026-12-10 [Storybook LAB](../labs/storybook/README.md)으로 옮겼습니다.

이 경로는 인프라 계층(`infra/`)이나 공식 stage 문서(`docs/`)가 아니라, 로컬 개발과 검증을 위한 프로젝트 작업면입니다. 하위 프로젝트가 별도 gitlink 또는 외부 소스인 경우 parent repo README 최신화 범위와 분리해서 다룹니다.

#### In Scope

- parent repo가 직접 추적하는 보조 프로젝트 README와 진입점
- 하위 프로젝트와 루트 인프라/문서 체계 사이의 연결 설명

#### Out of Scope

- `infra/` 서비스 정의와 운영 절차
- `docs/01`부터 `docs/05`, `docs/90`, `docs/98`, `docs/99`까지의 공식 stage 산출물 본문
- gitlink/submodule 내부 파일의 직접 수정
- package manager 캐시, 빌드 산출물, `node_modules/`

## Getting Started

### Prerequisites

없음: 이 디렉터리 자체에는 설치할 도구가 없으며, 각 하위 프로젝트의 도구는 해당 `README.md`와 package manifest가 정합니다.

### First Use

1. 하위 프로젝트를 수정하기 전에 해당 프로젝트의 `README.md`와 package manifest를 먼저 확인합니다.
2. parent repo가 직접 추적하지 않는 gitlink/submodule 내부 파일은 별도 저장소 작업으로 분리합니다.
3. README를 갱신할 때는 `docs/99.templates/02.templates/93.common/readme-repository.template.md`의 공통 구조를 따릅니다.
4. 인프라 노출, gateway, secret, 운영 절차가 바뀌면 관련 `infra/`, `docs/03.specs/`, `docs/05.operations/` 문서도 함께 점검합니다.

## Repository Map

### Current Paths

| Path | Purpose |
| --- | --- |
| [crawl4ai/](crawl4ai/README.md) | Crawl4AI 수집 adapter와 source 예시 |

#### Directories

```text
projects/
├── crawl4ai/   # Crawl4AI 수집 adapter와 source 예시
└── README.md   # This file
```

#### Canonical Entry Points

하위 프로젝트의 진입점은 [`crawl4ai/README.md`](crawl4ai/README.md)입니다.

### Owners

이 문서의 유지 책임은 frontmatter의 `owner`인 `@buenhyden`에게 있습니다.

## Support

### Help

이 문서는 별도의 문의·이슈 보고 경로를 기록하지 않습니다.

### Related Documentation

- [Root README](../README.md)
- [Docs hub](../docs/README.md)
- README template (`docs/99.templates/02.templates/93.common/readme-repository.template.md`)
- [Storybook LAB](../labs/storybook/README.md)
