---
title: "Documentation Protocol"
version: "10.0.3"
type: "governance/workspace-process-policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2027-01-02"
artifact_id: "WS-PRC-0003"
---

# Documentation Protocol

## Purpose and Scope

### Objective

역할당 단일 문서 권위(single authority)를 유지하고, 작성부터 은퇴까지 모든 단계에서 사실에 기반한 출처(provenance)를 보존합니다.

### Authority

이 정책은 [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence) 하에서 문서 권위, 작성 규칙 및 은퇴 절차의 정본(canonical) 소유자입니다.

### Applies To

현행 작성 문서, 등록된 기계 입력(machine inputs), 그리고 보존된 이력 단위 전체에 적용됩니다.

### Exclusions

공급자 소유 런타임 투영물(runtime projection)은 메타데이터 봉투 검증에서 면제됩니다. `secrets/` 아래의 운영자 생성 파일과 등록된 Task 경로의 종료(terminal) Task 본문은 `check-document-links.py`의 fenced-path 검사 대상에서 제외됩니다.

## 규범 규칙 표 (Rule ID · 조건 · 요구사항 · 강제 수단 · 증거)

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| DOCUMENTATION-PROTOCOL-R1 | Always | Required: treat the Stage 99 registry as the only machine authority for paths, profiles, required sections, lifecycle values and identifier relations | none | none |
| DOCUMENTATION-PROTOCOL-R2 | Always | Required: agent governance owns authoring behavior and `scripts/` owns executable validation | none | none |
| DOCUMENTATION-PROTOCOL-R3 | Placing content in a stage | Required: keep each stage to the content the stage authoring matrix maps to it | none | none |
| DOCUMENTATION-PROTOCOL-R4 | Stage 98 | Forbidden: holding any record other than the one R213 allows; retired numbers live in the Registry | none | none |
| DOCUMENTATION-PROTOCOL-R5 | Canonical package already owns the content | Forbidden: creating parallel PRD, SRS, interface-requirement, tests, release, progress or handoff authorities, or a design outside the `design.md` of its Spec Package | none | none |
| DOCUMENTATION-PROTOCOL-R6 | Always | Required: root `DESIGN.md` remains UI and design-system authority only | none | none |
| DOCUMENTATION-PROTOCOL-R46 | Creating or moving a document | Required: select the registry profile first | none | none |
| DOCUMENTATION-PROTOCOL-R47 | Profile requires an identity | Required: use four-digit numbered slugs | none | none |
| DOCUMENTATION-PROTOCOL-R48 | Always | Required: keep dates in frontmatter, with the incident year directory the only path exception | none | none |
| DOCUMENTATION-PROTOCOL-R49 | Storing incident packets | Required: store only at `docs/05.operations/04.incidents/<year>/inc-####-<slug>/incident.md` and `postmortem.md` | none | none |
| DOCUMENTATION-PROTOCOL-R50 | Linking an artifact ID | Required: link canonical IDs in full | none | none |
| DOCUMENTATION-PROTOCOL-R51 | Issuing an artifact ID | Forbidden: reusing an issued ID | none | none |
| DOCUMENTATION-PROTOCOL-R52 | Member document | Required: give it its container identity plus that container's own internal sequence, in the registry `artifact_id_pattern` shape | none | none |
| DOCUMENTATION-PROTOCOL-R53 | Member numbers under two containers | Allowed: the same member number recurs under two containers | none | none |
| DOCUMENTATION-PROTOCOL-R54 | Naming a member | Required: name a Stage 90 member `m####-<slug>.md`; a Task keeps `tsk-####-<slug>.md` and an incident packet `inc-####-<slug>/` | none | none |
| DOCUMENTATION-PROTOCOL-R55 | A document is retired | Required: record its number in its identity space Registry `reserved_history` | none | none |
| DOCUMENTATION-PROTOCOL-R56 | Authored Markdown profile | Required: declare the frontmatter its profile requires in `common.frontmatter_order`, beginning `title`, `version`, `type`, `status`, `owner`, `updated`, string, date, version and identifier scalars double-quoted, profile fields after in Registry order | none | none |
| DOCUMENTATION-PROTOCOL-R57 | Frontmatter keys and values | Required: the registry decides which keys a profile requires and permits, and `01.contracts/document-frontmatter.schema.json` their value shapes | none | none |
| DOCUMENTATION-PROTOCOL-R58 | Frontmatter `type` | Required: carry the `family/kind` document role | none | none |
| DOCUMENTATION-PROTOCOL-R59 | Frontmatter `title` | Forbidden: repeating the artifact identity | none | none |
| DOCUMENTATION-PROTOCOL-R65 | Canonical path already states the authority | Required: omit `layer` | none | none |
| DOCUMENTATION-PROTOCOL-R66 | Profile without an identity | Forbidden: declaring or inventing an `artifact_id` | none | none |
| DOCUMENTATION-PROTOCOL-R67 | Provider-owned runtime projection | Allowed: exemption from the frontmatter envelope | none | none |
| DOCUMENTATION-PROTOCOL-R68 | Canonical native skill | Required: use top-level `name` and `description` plus `metadata` with common and governance fields, with invocation control permitting only explicit invocation | none | none |
| DOCUMENTATION-PROTOCOL-R69 | Native skill discovery | Forbidden: treating native discovery as changing policy ownership or role permissions | none | none |
| DOCUMENTATION-PROTOCOL-R70 | Stage 01 to 03 profile | Forbidden: carrying `supersedes` or `superseded_by` | none | none |
| DOCUMENTATION-PROTOCOL-R71 | Stage 01 to 03 profile | Required: statuses follow the SDLC | none | none |
| DOCUMENTATION-PROTOCOL-R72 | Stage 01 to 03 successor | Required: record the replaced substance in its lineage section and delete the predecessor with its number reserved | none | none |
| DOCUMENTATION-PROTOCOL-R73 | Other profiles | Required: keep multiple predecessors in `supersedes` and one reciprocal successor in `superseded_by` | none | none |
| DOCUMENTATION-PROTOCOL-R74 | Registry-required root | Required: record `parent_ids: []` as root identity, not optional placeholder metadata | none | none |
| DOCUMENTATION-PROTOCOL-R75 | Titling a Stage 03 Spec | Required: title it `<Subject> Specification` naming what the change contracts | none | none |
| DOCUMENTATION-PROTOCOL-R76 | Titling a Stage 03 Spec | Forbidden: class words such as `Technical` or `Capability` in the subject | none | none |
| DOCUMENTATION-PROTOCOL-R77 | Stage 03 package | Required: keep it to a bounded change; a package describing a steady state belongs to and is retired to the owning durable Stage 00, Stage 01, or Stage 05 subjects (and agent governance where applicable) | none | none |
| DOCUMENTATION-PROTOCOL-R78 | Stage 01 requirement | Required: keep it solution-independent; an implementation contract (specific middleware chain, container flag, volume path or script) belongs to the Stage 03 Spec or Stage 05 policy | none | none |
| DOCUMENTATION-PROTOCOL-R79 | Always | Required: update cross-links in the same logical change | none | none |
| DOCUMENTATION-PROTOCOL-R80 | Recording execution evidence | Required: record it in the co-located Stage 03 Task | none | Task record |
| DOCUMENTATION-PROTOCOL-R81 | Optional lifecycle event | Allowed: record it only for an observed direct registered edge with same-Task evidence | none | none |
| DOCUMENTATION-PROTOCOL-R82 | Plan or Task whose Registry profile requires a parent | Required: a Plan has one Spec parent and a Task one Plan parent | none | none |
| DOCUMENTATION-PROTOCOL-R83 | Structural records | Forbidden: treating them as authenticating approval, review or execution | none | none |
| DOCUMENTATION-PROTOCOL-R84 | Fenced command block | Required: every repository path it names is a path a reader can open | `leaf.docs-traceability` through the `commands` mode of `check-document-links.py` | none |
| DOCUMENTATION-PROTOCOL-R85 | Block paths illustrate a rule or shape | Allowed: mark the block `# doc-paths: illustrative` inside the block | none | none |
| DOCUMENTATION-PROTOCOL-R86 | Operator-created `secrets/` files or the body of a terminal Task at a registered Task path | Allowed: outside the fenced command path check; a `type: sdlc/task` frontmatter elsewhere does not qualify | none | none |
| DOCUMENTATION-PROTOCOL-R87 | Authoring prose | Required: D2-A 표준에 따라 Registry 프로필 언어로 본문을 작성한다(모든 `README.md`, `docs/00.workspace/` 사람 대상 정책·가이드, `docs/05.operations/` 한글 기본; 폴더 `AGENTS.md`, non-README `.agents/**`, `.claude/`, `.codex/` 순수 영어; Stage 01/03/90은 프로필 선언 언어 준수) | `language` mode of `check-document-links.py`; the metadata body contract for each changed document | none |
| DOCUMENTATION-PROTOCOL-R88 | Template author prompt | Required: name its profile's language | none | none |
| DOCUMENTATION-PROTOCOL-R89 | Any language | Required: keep structure tokens and native syntax (native keys, required headings, identifiers, paths, commands, metadata keys, environment variables, profile and status values, tool names, code) in original form | none | none |
| DOCUMENTATION-PROTOCOL-R90 | Template sources or generated runtime adapters | Forbidden: applying the current authoring language back to them | none | none |
| DOCUMENTATION-PROTOCOL-R91 | Byte-preserved historical text, quotations, external originals | Allowed: remain untranslated | none | none |
| DOCUMENTATION-PROTOCOL-R92 | False language-check result | Required: recalibrate the thresholds with evidence | none | none |
| DOCUMENTATION-PROTOCOL-R93 | False language-check result | Forbidden: a per-path exception | none | none |
| DOCUMENTATION-PROTOCOL-R94 | Conversational responses | Required: follow output style | none | none |
| DOCUMENTATION-PROTOCOL-R95 | README whose directory holds a subdirectory and no direct files (folder router) | Required: within its own directory, link only a direct child directory or that child's `README.md` | `navigation` mode of `check-document-links.py` | none |
| DOCUMENTATION-PROTOCOL-R96 | Folder router | Forbidden: listing documents inside a child in a table, list, HTML, collapsed block, generated block or fenced tree | `navigation` mode of `check-document-links.py` | none |
| DOCUMENTATION-PROTOCOL-R97 | README whose directory holds direct files (collection README) | Required: index those files | `navigation` mode of `check-document-links.py` | none |
| DOCUMENTATION-PROTOCOL-R98 | README link whose label ends in `/` | Required: resolve to that folder or its `README.md` | `navigation` mode of `check-document-links.py` | none |
| DOCUMENTATION-PROTOCOL-R99 | Deeper link in a collection README or a link outside the README directory | Allowed: treat it as a citation under the citation rules | `navigation` mode of `check-document-links.py` | none |
| DOCUMENTATION-PROTOCOL-R100 | Folder with README or `AGENTS.md` | Required: write README for people and `AGENTS.md` for agents | none | none |
| DOCUMENTATION-PROTOCOL-R101 | Folder with README and `AGENTS.md` | Forbidden: either repeating the other | none | none |
| DOCUMENTATION-PROTOCOL-R102 | Deciding a folder guide | Required: carry `README.md` and `AGENTS.md` together only where folder-specific working rules exist that no single canonical owner routes; other folders carry `README.md` only | none | none |
| DOCUMENTATION-PROTOCOL-R103 | Adding a folder guide | Required: add its path to Registry `folder-agent-guide` `path_pattern` or `additional_paths`, the only list | a test keeps the tracked guides equal to that list | none |
| DOCUMENTATION-PROTOCOL-R104 | Root `AGENTS.md` and `CLAUDE.md` | Required: stay the bootstrap entry shims, not folder guides | none | none |
| DOCUMENTATION-PROTOCOL-R105 | Folder whose only agent rule is never handling a secret value | Required: keep `README.md` only | none | none |
| DOCUMENTATION-PROTOCOL-R106 | Folder `AGENTS.md` | Required: follow the `common/agent-guide` template (Scope, Workflow, Boundaries and Verification) with the Registry H3 sections | none | none |
| DOCUMENTATION-PROTOCOL-R107 | Folder `AGENTS.md` Intake | Required: name the applicable `.agents/` policies, roles, skills, prompts and hook rules and the supported provider adapters and hooks (`.claude/`, `.codex/`, and `.agents/providers/antigravity/provider.md` / `.agents/hooks.json`) | none | none |
| DOCUMENTATION-PROTOCOL-R108 | Folder `AGENTS.md` Checks | Required: name only registered commands that exist | none | none |
| DOCUMENTATION-PROTOCOL-R109 | Folder `AGENTS.md` | Forbidden: copying a policy body | none | none |
| DOCUMENTATION-PROTOCOL-R110 | Folder guide summary disagrees with its owner | Required: the owner wins and the guide is corrected | none | none |
| DOCUMENTATION-PROTOCOL-R111 | Folder `AGENTS.md` | Forbidden: granting a tool, path, permission or approval | none | none |
| DOCUMENTATION-PROTOCOL-R112 | Folder carries `AGENTS.md` | Required: also carry a generated `CLAUDE.md` holding only the renderer marker, a heading and `@AGENTS.md` | `scripts/operations/provider_surface_renderer.py` writes, checks and retires each shim | none |
| DOCUMENTATION-PROTOCOL-R113 | Generated `CLAUDE.md` shim | Forbidden: adding a rule or editing it by hand | none | none |
| DOCUMENTATION-PROTOCOL-R114 | README | Forbidden: an `AI Agent Guidance` section or other agent-directed instructions | none | none |
| DOCUMENTATION-PROTOCOL-R115 | README in a folder with `AGENTS.md` | Required: point to the folder `AGENTS.md` | none | none |
| DOCUMENTATION-PROTOCOL-R116 | Existing historical quotation in a Stage 90 package (none remains: the P17 cutover summarized every package into its current owners and deleted it) | Required: a contiguous explicit blockquote beginning `> Historical evidence (not current authority; source: Git history):` | none | none |
| DOCUMENTATION-PROTOCOL-R117 | Historical quotation in current Markdown | Required: keep source context with the quotation | none | none |
| DOCUMENTATION-PROTOCOL-R118 | Historical quotation or evidence table | Forbidden: treating it as a current instruction | none | none |
| DOCUMENTATION-PROTOCOL-R119 | Current obligations near a historical quotation | Required: keep them outside the quote, using current owners | none | none |
| DOCUMENTATION-PROTOCOL-R120 | Historical heading | Forbidden: treating the heading alone as an exception | none | none |
| DOCUMENTATION-PROTOCOL-R121 | Existing machine-consumed historical table in a Stage 90 package (none remains: the P17 cutover summarized every package into its current owners and deleted it) | Required: place `<!-- Historical evidence table (not current authority; source: Git history). -->` immediately before the table header and separator | none | none |
| DOCUMENTATION-PROTOCOL-R122 | Instructions around a historical evidence table | Required: remain current and validated normally | none | none |
| DOCUMENTATION-PROTOCOL-R123 | Governed Markdown definition/output | Required: write the Registry role sections at H2/H3 right after the H1, without the common core sections as headings | the validator checks the order of required sections and subsections | none |
| DOCUMENTATION-PROTOCOL-R124 | Different role payloads | Forbidden: merging their distinct responsibilities | none | none |
| DOCUMENTATION-PROTOCOL-R125 | A role moves to the common form | Required: move in one change covering current normative sources while preserving past Task bodies and dated evidence | none | none |
| DOCUMENTATION-PROTOCOL-R126 | A role moves to the common form | Required: keep existing procedures, commands and evidence in the matching section | none | none |
| DOCUMENTATION-PROTOCOL-R127 | Role has moved (profile declares `required_subsections`) | Forbidden: the old form, or a section body that is only TODO, TBD, N/A or `-` | none | none |
| DOCUMENTATION-PROTOCOL-R128 | Inapplicable section in a moved role | Required: say why | none | none |
| DOCUMENTATION-PROTOCOL-R129 | Role not yet moved | Required: retain observed historical form until its disposition; the P05 and P17 dispositions are complete | none | none |
| DOCUMENTATION-PROTOCOL-R130 | Product difference from the common form | Required: record it as an Exception under quality standards with approved condition, scope, reason, end or review condition and verification | none | none |
| DOCUMENTATION-PROTOCOL-R131 | Requirement Package | Required: write an interface need as a functional requirement and a quality need under Quality Requirements | none | none |
| DOCUMENTATION-PROTOCOL-R132 | Requirement Package | Forbidden: issuing a separate interface section or `IF` child identity | none | none |
| DOCUMENTATION-PROTOCOL-R258 | Requirement Package | Required: list every declared FR and NFR once in the requirements table, with the declaration as its Statement | none | none |
| DOCUMENTATION-PROTOCOL-R259 | Declaration in an approved Requirement Package without a modal verb | Required: bind it as `must` | none | none |
| DOCUMENTATION-PROTOCOL-R260 | Declaration written with `should` or `could` | Required: give it that priority | none | none |
| DOCUMENTATION-PROTOCOL-R261 | Workspace setup or harness maintenance guidance | Required: use the registered workspace guide role; runtime documentation ownership requires the active maintenance profile, its declared type and workspace scope, and actual script use | Registry and TemplateDefinition contract checks; `check-script-manifest.py` (maintenance admission) | none |
| DOCUMENTATION-PROTOCOL-R133 | Architecture authority | Required: a workspace Description owns current structure, the `design.md` of a Spec Package the structure that is not built yet, and an ADR one consequential choice | none | none |
| DOCUMENTATION-PROTOCOL-R134 | Decision changes | Required: preserve accepted decisions and use explicit supersession | none | none |
| DOCUMENTATION-PROTOCOL-R135 | Architecture views | Required: place context, building blocks, runtime, deployment and quality content in the registered sections of the Description profile | none | none |
| DOCUMENTATION-PROTOCOL-R136 | Architecture views | Allowed: add registered optional content only when it helps the reader | none | none |
| DOCUMENTATION-PROTOCOL-R137 | Architecture views | Forbidden: imposing an empty full architecture framework | none | none |
| DOCUMENTATION-PROTOCOL-R138 | System-level Description | Required: consider system context and container diagrams; use dynamic diagrams for interactions and deployment diagrams for environment topology | none | none |
| DOCUMENTATION-PROTOCOL-R139 | Component detail | Allowed: only when useful | none | none |
| DOCUMENTATION-PROTOCOL-R140 | A diagram | Required: identify title, scope, audience, legend, element responsibilities and labeled relationships, and keep editable source | none | none |
| DOCUMENTATION-PROTOCOL-R141 | A diagram | Forbidden: treating a generated image alone as the authority | none | none |
| DOCUMENTATION-PROTOCOL-R269 | An image file under `docs/` | Required: it is a diagram shown by a managed block: `DIAGRAM:START` comment with a unique `id`, the `type` and the Mermaid source, the image link, then `DIAGRAM:END`; the image is `docs/00.workspace/02.architecture/03.diagrams/<id>.svg` and carries the SHA-256 of that source; the `type` fixes the section of a Description, an ADR holds no figure, and the `README.md` of the area lists it under `#### Diagrams` | `check-document-links.py --mode all` | none |
| DOCUMENTATION-PROTOCOL-R270 | The Mermaid source of a managed block | Required: at most nine nodes; every label in double quotes; `==>` or `-.->` for arrows, because `-->` ends the HTML comment | `check-document-links.py --mode all` | none |
| DOCUMENTATION-PROTOCOL-R271 | A change to a service, network, port, volume, build stage or process that a diagram shows | Required: correct the source and redraw the image in the same change, or remove the diagram | none | none |
| DOCUMENTATION-PROTOCOL-R272 | Service, network, volume or stage names and ports in a managed block | Required: list the files that declare them in `sources`, separated by spaces; every compound name of the labels (lower-case words joined by `-` or `_`, so ordinary words are written without them) and every port written `:<port>` occurs there, and every compound name of a node occurs in the image | `check-document-links.py --mode all` | none |
| DOCUMENTATION-PROTOCOL-R142 | Guide | Required: state its primary reader need and include prerequisites, intended outcome, checks and relevant troubleshooting within its registered sections | none | none |
| DOCUMENTATION-PROTOCOL-R143 | Stage 05 Operations Guide with repeatable operator procedures | Required: hand them off to an actual Runbook | none | none |
| DOCUMENTATION-PROTOCOL-R144 | Diataxis technical reference | Forbidden: treating it as the Stage 90 evidence family | none | none |
| DOCUMENTATION-PROTOCOL-R145 | Operations Policy | Required: own obligations, prohibitions, exceptions, accountable owners, enforcement and review cadence | none | none |
| DOCUMENTATION-PROTOCOL-R146 | Operations Policy | Forbidden: owning command sequences or redefining agent governance rules | none | none |
| DOCUMENTATION-PROTOCOL-R147 | Runbook | Required: state trigger, prerequisites, approval and safety boundaries, blast radius, ordered actions, expected signals, verification, recovery, escalation and evidence handoff in its registered sections | none | none |
| DOCUMENTATION-PROTOCOL-R148 | Runbook | Forbidden: copying a past execution result into a reusable instruction | none | none |
| DOCUMENTATION-PROTOCOL-R149 | Change to the service, pin, command or procedure a Guide, Operations Policy or Runbook describes | Required: update the document in the same change | none | none |
| DOCUMENTATION-PROTOCOL-R150 | Guide, Operations Policy or Runbook | Required: carry `next_review_at` at most 180 days after `updated`; a passed date makes it stale until a `reviewed_at` on or after it; a missing date or one beyond the interval is rejected | none | none |
| DOCUMENTATION-PROTOCOL-R151 | README or Architecture Description | Forbidden: carrying a review date | none | none |
| DOCUMENTATION-PROTOCOL-R152 | Architecture Description | Required: record authority only (`draft`, `in-review`, `approved`) and stay current by event with its parent Requirement and Spec | none | none |
| DOCUMENTATION-PROTOCOL-R153 | Incident | Required: record observed impact, severity, affected service, coordination, timeline, hypotheses, mitigation and the next responsible action | none | none |
| DOCUMENTATION-PROTOCOL-R154 | Incident | Required: put severity and service details in the body unless the Registry declares a metadata field | none | none |
| DOCUMENTATION-PROTOCOL-R155 | Incident | Required: distinguish observation from unconfirmed cause and use ISO 8601 timestamps with explicit UTC offset throughout the packet | none | none |
| DOCUMENTATION-PROTOCOL-R156 | Postmortem | Required: follow stabilization and, in the core role's Facts, Causes and Actions sections, separate confirmed causes, enabling conditions, uncertainty, detection/response and learning from the factual record, in blameless language | none | none |
| DOCUMENTATION-PROTOCOL-R157 | Postmortem corrective action | Required: name an owner, completion condition and evidence carrying its tracking ID or link and its check; write the identifier of its execution Task as text and the durable target document as its current owner, by identifier or by path in backticks; link no Spec Package | `check-operations-catalog.py` refuses a resolved Incident whose actions name no current owner; the rest is review | none |
| DOCUMENTATION-PROTOCOL-R158 | Postmortem corrective action | Forbidden: an imposed completion deadline or untracked checkboxes | none | none |
| DOCUMENTATION-PROTOCOL-R159 | Published postmortem | Required: keep its recorded facts and rows | none | none |
| DOCUMENTATION-PROTOCOL-R160 | Change that binds the postmortem role to the core | Allowed: move published rows to the core columns | none | none |
| DOCUMENTATION-PROTOCOL-R161 | Research, Audit, Data | Required: record source-backed claims and limitations; criteria and dated observations; schema, provenance, consumers and refresh ownership; with evidence limitations and freshness triggers where applicable | none | none |
| DOCUMENTATION-PROTOCOL-R162 | Generated outputs | Required: registered generators own them, and their freshness is verified without turning evidence into current policy | none | none |
| DOCUMENTATION-PROTOCOL-R187 | Release readiness, execution, evidence or remote release action | Required: follow the Release Runbook, the current Task and Approval boundaries; release is not a document lifecycle responsibility of this policy | none | none |
| DOCUMENTATION-PROTOCOL-R192 | Registry profile or template role | Forbidden: registering a Release Record profile or template under any name | the Registry validator rejects a `release` name token, section, frontmatter or purpose match or at least three retired Release shape groups | none |
| DOCUMENTATION-PROTOCOL-R193 | Generator | Forbidden: registering a Release Record generator | manual | none |
| DOCUMENTATION-PROTOCOL-R196 | Adopting an external framework | Allowed: use Spec Kit, Diataxis, C4, ADR, arc42 and Google SRE as informing sources at the stated adoption level | none | none |
| DOCUMENTATION-PROTOCOL-R197 | Adopting an external framework | Forbidden: replacing stage taxonomy or machine contracts with it | none | none |
| DOCUMENTATION-PROTOCOL-R198 | Templates | Required: use concise repository-specific forms | none | none |
| DOCUMENTATION-PROTOCOL-R199 | Templates | Forbidden: copying external templates | none | none |
| DOCUMENTATION-PROTOCOL-R268 | A subheading that the profile does not require | Forbidden: one that repeats or translates its parent heading, only points to the next heading or only says that nothing applies | `tests/lib/document_governance/test_repeated_headings.py` checks repeated headings and the translations it lists | none |
| DOCUMENTATION-PROTOCOL-R200 | Spec Kit flow | Required: retain individual Task records | none | none |
| DOCUMENTATION-PROTOCOL-R201 | Diataxis adoption | Forbidden: creating parallel stage categories | none | none |
| DOCUMENTATION-PROTOCOL-R202 | C4 adoption | Allowed: omit code-level diagrams, which are not a default requirement | none | none |
| DOCUMENTATION-PROTOCOL-R203 | Google SRE adoption | Forbidden: implying live-response authority | none | none |
| DOCUMENTATION-PROTOCOL-R204 | A documentation gap is found | Required: route it to its owner by gap type per the Gap-to-Stage Routing table | none | none |
| DOCUMENTATION-PROTOCOL-R205 | Meaning a current document still needs from a removed body | Required: restore it in its current owner from current knowledge; Git history is not a recovery source | none | none |
| DOCUMENTATION-PROTOCOL-R206 | Protected or ambiguous change | Required: stop mutation and bind approval, scope and recovery in a Task first | none | none |
| DOCUMENTATION-PROTOCOL-R207 | Retiring a document | Required: treat retirement as a disposition inside the current approved Task, or inside the approved change when no Spec applies | none | none |
| DOCUMENTATION-PROTOCOL-R208 | Retiring a document | Forbidden: a new Spec project for retirement or a new standing verification pipeline for a closed Spec | none | none |
| DOCUMENTATION-PROTOCOL-R209 | Deciding retention | Required: retain while it owns current behavior, structure, decision or procedure; retire when terminal, replaced, or promoted or abandoned under R277, as the preconditions allow, with still-current meaning moved to a canonical owner | none | none |
| DOCUMENTATION-PROTOCOL-R210 | Deciding retention | Forbidden: age or document count as a retention criterion | none | none |
| DOCUMENTATION-PROTOCOL-R211 | Operational data, backups, shared agent memory | Forbidden: deleting them under this section; they keep their owners' retention | none | none |
| DOCUMENTATION-PROTOCOL-R212 | Retired document | Required: summarize its still-current meaning into its canonical owner and remove the original file | none | none |
| DOCUMENTATION-PROTOCOL-R213 | Stage 98 (`docs/98.archive/`) & Dual Archive | Allowed: 이중 아카이브 파라미터(`git-history-only` 또는 `docs/98.archive/`) 중 감사·보안 근거가 필요한 공식 `deprecated` 영구 문서만 읽기 전용으로 `archived_at`, `archive_reason`, `superseded_by`(아티팩트 ID 또는 `none`) 4필드를 갖춰 보관하며(시크릿 스캔·4필드만 적용, 린트·링크 면제), Stage 03 완료 패키지와 `.workspace-tmp/` 산출물은 아카이브하지 않고 승격 후 삭제한다 | the document metadata check rejects an archive document missing the archive fields | none |
| DOCUMENTATION-PROTOCOL-R214 | Retired artifact number | Required: keep it in the identity space `reserved_history`, which no current document carries | the allocation check rejects dropping a reserved number | none |
| DOCUMENTATION-PROTOCOL-R215 | Retired artifact number | Forbidden: issuing a reserved number again | none | none |
| DOCUMENTATION-PROTOCOL-R216 | Stage 01 numbering gap | Allowed: only when its number is reserved | none | none |
| DOCUMENTATION-PROTOCOL-R217 | Current document | Forbidden: linking into `docs/98.archive/` or naming a retired identity in `parent_ids`, `supersedes` or `superseded_by` | none | none |
| DOCUMENTATION-PROTOCOL-R267 | Stage 90 (`docs/90.references/`) | Allowed: a new research, audit or data package. Beside its README and the `01.research`, `02.audits` and `03.data` category READMEs it held none after the P17 cutover, which moved every earlier package's still-current facts into Stage 00 or Stage 05 owners and deleted the package | none | none |
| DOCUMENTATION-PROTOCOL-R218 | Retired identity | Allowed: appear in prose to explain lineage | none | none |
| DOCUMENTATION-PROTOCOL-R219 | Applying disposition | Required: apply the Registry lifecycle first | none | none |
| DOCUMENTATION-PROTOCOL-R220 | Applying disposition | Forbidden: inferring permission from age or a folder count, or recording completion or supersession as a withdrawal | none | none |
| DOCUMENTATION-PROTOCOL-R221 | Before a package becomes ready for removal | Required: apply the completion checklist and record final evidence while the package is still editable | none | none |
| DOCUMENTATION-PROTOCOL-R222 | Stage 03 package ready for removal review with removal approved | Required: delete it once the meaning a current document depends on sits in its owner | none | none |
| DOCUMENTATION-PROTOCOL-R223 | Stage 03 package deleted | Required: its Spec number joins the Registry `reserved_history` and current links to it become plain text | none | none |
| DOCUMENTATION-PROTOCOL-R224 | Stage 03 package with a non-terminal Task | Required: keep the package with its completed Tasks | none | none |
| DOCUMENTATION-PROTOCOL-R225 | Terminal Task body while its package exists | Required: keep it immutable | none | none |
| DOCUMENTATION-PROTOCOL-R226 | Link from a terminal Task at a registered Task path into a later-deleted numbered package whose number is reserved | Allowed: leave it unrepaired; link alignment excuses exactly that link | none | none |
| DOCUMENTATION-PROTOCOL-R227 | Non-terminal document links a retired package | Required: turn the link into plain text naming the retired identity | none | none |
| DOCUMENTATION-PROTOCOL-R228 | Package that carried a generation 5 or 6 migration proof | Allowed: retire it like any other package | none | none |
| DOCUMENTATION-PROTOCOL-R229 | Judging Stage 03 occupancy | Required: judge per package using the Registry Spec, design, Plan and Task terminal sets | none | none |
| DOCUMENTATION-PROTOCOL-R230 | Unfinished Stage 03 package, its remaining and cancelled Tasks | Required: follow the Task cancellation rule the SDLC owns | none | none |
| DOCUMENTATION-PROTOCOL-R236 | Cancelled Spec | Forbidden: keeping package members in active Stage 03 | none | none |
| DOCUMENTATION-PROTOCOL-R237 | Standalone document | Required: keep its per-document disposition rule | none | none |
| DOCUMENTATION-PROTOCOL-R238 | Incident and Postmortem records | Forbidden: retiring them; they stay in place after closure whatever their age | the Registry validator rejects any status on a profile with an Incident or Postmortem lifecycle | none |
| DOCUMENTATION-PROTOCOL-R239 | Registry disposition entry | Forbidden: listing a status its profile's lifecycle cannot reach | the Registry validator rejects an unreachable status | none |
| DOCUMENTATION-PROTOCOL-R240 | Empty Registry disposition entry | Required: admit no status | none | none |
| DOCUMENTATION-PROTOCOL-R241 | Always | Forbidden: renaming lifecycle statuses or applying a union of terminal sets to other stages under this section | none | none |
| DOCUMENTATION-PROTOCOL-R242 | No Stage 03 package remains | Allowed: Stage 03 is empty | none | none |
| DOCUMENTATION-PROTOCOL-R243 | Retiring a package or standalone document | Required: its profile/status pair is eligible in `archive_retention.disposition_entry_statuses`, or it is an ADR or Description whose replacement carrying its summary lands in the same change | none | none |
| DOCUMENTATION-PROTOCOL-R244 | Lifecycle terminality or disposition eligibility | Forbidden: treating either as granting an automatic removal | none | none |
| DOCUMENTATION-PROTOCOL-R245 | Retiring a package or standalone document | Required: write every still-current obligation, decision, structure or procedure to its durable canonical owner (agent governance, Stage 00, Stage 01, or Stage 05; the design of a new Spec Package only for a part that is not built) and summarize lineage in that owner's lineage section (Traceability, Related Documents / Currentness and Lineage in a workspace Architecture Description, or Authority and Effect); a Stage 05 owner needs no lineage section, because the record of R254 holds the map | none | none |
| DOCUMENTATION-PROTOCOL-R246 | Retiring a package or standalone document | Required: update every inbound consumer in the same logical change, or, in a [staged promotion](#promotion-of-a-temporary-architecture-document), before its last change | none | none |
| DOCUMENTATION-PROTOCOL-R247 | Retiring a package or standalone document | Required: add its artifact number to the identity space `reserved_history` in the same change | none | none |
| DOCUMENTATION-PROTOCOL-R262 | Numbering cutover to the next identity namespace | Required: record the closed namespace's last commit as the Registry `identity_namespaces.predecessor_commit`; history up to that commit is no longer an input of allocation or of the history check, so each space of the new namespace starts at 1 without knowing the earlier numbers | `tests/lib/document_governance/test_identity_history.py` | none |
| DOCUMENTATION-PROTOCOL-R263 | A Stage 03 package of the closed namespace at the cutover | Required: it leaves only when that commit holds it and every member is in a disposition-entry status, and then needs no `reserved_history` entry in the new namespace; a package with an open member keeps blocking the cutover | `tests/lib/document_governance/test_spec_packages.py` | none |
| DOCUMENTATION-PROTOCOL-R248 | Retiring a package or standalone document | Required: everything a reader will still need is in its current owner before removal; forbidden: relying on Git history to recover the removed body | none | none |
| DOCUMENTATION-PROTOCOL-R252 | Retiring a package | Forbidden: retiring because it is old, a count was exceeded or nothing currently links to it | none | none |
| DOCUMENTATION-PROTOCOL-R253 | Missing inbound links | Required: investigate them as a defect, not as permission to delete | none | none |
| DOCUMENTATION-PROTOCOL-R254 | Retiring a package or standalone document | Required: record the summary map and consumer cutover in the current Task, or in the change description when no Spec applies | none | Task record or change description |
| DOCUMENTATION-PROTOCOL-R255 | Age | Allowed: trigger a disposition review, never a deletion | none | none |
| DOCUMENTATION-PROTOCOL-R256 | Capability implemented in this workspace | Required: keep durable ownership in Stage 01 (Requirement obligation) and Stage 05 (Operations) or Stage 00 / agent governance as applicable; the design of a Spec Package holds a structure and its decisions until they are built and promoted | none | none |
| DOCUMENTATION-PROTOCOL-R257 | Retiring a Spec Package | Required: move the implemented durable outcome to those durable owners before retirement, never removing that coverage | none | none |
| DOCUMENTATION-PROTOCOL-R273 | A design that is not implemented yet | Required: it lives in the `design.md` of the Spec Package that implements it, and in no other place; implemented structure and its reasons have one current owner outside the package, judged by the code and configuration and not by a document status; when only a part is implemented, the rest moves to the design of a new package. Forbidden: a new document in `docs/02.architecture/` | none | none |
| DOCUMENTATION-PROTOCOL-R274 | The Spec Package that implements a design completes | Required: promote the implemented part before the package is called complete; for a design the owner abandons, promote nothing except a choice that is likely to be proposed again, as a rejected choice, and a need that still stands | none | none |
| DOCUMENTATION-PROTOCOL-R275 | Promoting the content of a design | Required: choose the owner by content from the [destination table](#promotion-of-a-temporary-architecture-document) | none | none |
| DOCUMENTATION-PROTOCOL-R276 | A sentence considered for promotion | Required: a statement about the implementation matches it, with the exceptions the code makes; a reader needs it to operate or change the subject safely; and no other current owner states it; a sentence that fails one of the three is not promoted. A rejected choice and an unmet need are not statements about the implementation | none | none |
| DOCUMENTATION-PROTOCOL-R277 | Removing a promoted or abandoned design | Required: a reviewer who did not write the change compares the original with the new owners and finds no lost current meaning, and the removal of its package is approved as the [SDLC](0006-sdlc.md#sequence) says | none | change description or Task |
| DOCUMENTATION-PROTOCOL-R278 | Retired Stage 02 (`docs/02.architecture/`) | Forbidden: reintroducing `docs/02.architecture/`; unimplemented designs belong in `docs/03.specs/<package>/design.md` and implemented structure belongs in `docs/00.workspace/02.architecture/` | `check-document-metadata.py` | none |
| DOCUMENTATION-PROTOCOL-R279 | Every Spec of a current package | Required: answer under `#### Design` below Goal with a link to `design.md` of the package and the `DEC` numbers it uses, with the identifier of another package's design as text, or with `None:` and the reason | `check-document-corpus-lifecycle.py` | none |
| DOCUMENTATION-PROTOCOL-R280 | The change decides a component boundary or interface owner, a dependency direction between components, a technology or external dependency at a boundary, a trade-off of approved quality, or a new instruction surface, document kind or stage | Required: a design | none | none |
| DOCUMENTATION-PROTOCOL-R281 | The `design.md` of a Spec Package | Required: one per package, `SPEC-####-DESIGN-0001`, with the lifecycle the Registry gives the Plan; its decisions are numbered from `DEC-0001`, and it draws only fenced `mermaid` blocks | `check-document-corpus-lifecycle.py` and `check-document-metadata.py`, except the decision numbers and the figures | none |
| DOCUMENTATION-PROTOCOL-R282 | Parent of a decision | Required: a `DEC-####` decision has none of its own, because its Spec carries the requirement; a workspace ADR has no `parent_ids` and links the Architecture Description or the Requirement Package under Related Documents | none | none |
| DOCUMENTATION-PROTOCOL-R283 | Taking the next number of any counter with a Registry identity space | Required: the `next_number` of that space, raised in the same change; a retired number is not reused | `check-document-metadata.py` (allocation) | none |
| DOCUMENTATION-PROTOCOL-R264 | Durable document | Forbidden: adding a new historical quotation or historical evidence table, or treating the `source: Git history` label as a recovery pointer; the commit and tag history of managed heads and tags was reset on 2026-12-16 (P17) | none | none |
| DOCUMENTATION-PROTOCOL-R265 | A document under a numbered subfolder of `docs/00.workspace/` (`01.project` to `06.maintenance`, including `02.architecture/01.descriptions` and `02.architecture/02.decisions`) | Required: name it `NNNN-kebab-case.md` (four-digit number, lowercase kebab-case); `README.md`, `AGENTS.md` and `CLAUDE.md` keep their reserved names; number without gaps, and apply a rename together with every reference to the file | none | none |
| DOCUMENTATION-PROTOCOL-R266 | Temporary request work | Required: keep it in the ignored `.workspace-tmp/` and remove it (including the directory) on Stop; `.workspace-memory/`, `.workspace-sessions/`, and `.worktrees/` keep their separate roles; tracked `_workspace/` READMEs are retired | none | none |

### Machine Authority

Stage 99 레지스트리(`docs/99.templates/registry.json`)가 경로, 프로필, 필수 섹션, 수명주기 값, 식별자 관계의 유일한 기계 권위입니다. 작성 행동 규칙은 에이전트 거버넌스(`.agents/governance/`)가, 실행 가능한 검증은 `scripts/`가 소유합니다.

### Document Boundaries

각 스테이지의 목적, 소유자, 완료 증거는 [stage authoring matrix](../01.project/0002-stage-authoring-matrix.md)에 한 번만 매핑되며 이 정책은 해당 표를 중복 진술하지 않습니다. Stage 98은 R213이 허용하는 레코드만 보관하며 은퇴한 번호는 레지스트리에 기록합니다.

정본 패키지가 이미 소유한 내용에 대해 병렬 PRD, SRS, 인터페이스 요구사항, 테스트, 릴리스, 진행 현황 또는 인계 문서를 만들지 않으며, Spec Package의 `design.md` 외부에 미구현 설계 문서를 두지 않습니다. 루트 `DESIGN.md`는 UI 및 디자인 시스템 권위로만 유지됩니다.

### Document relations and versions

참조 방향, 링크 유형, `docs/` 외부 문서의 진입 경로 및 7가지 문서 관계는 [Document Relations](0001-document-relations.md)가 소유합니다. 버전 문법, 증가 분류 및 계약 버전과 문서 본문 버전의 관계는 [Document Versioning](0002-document-versioning.md)이 소유합니다. 준비성과 취소를 포함한 상태·수명주기 절차는 [SDLC](0006-sdlc.md#sequence)가, 스테이지 매핑은 [stage authoring matrix](../01.project/0002-stage-authoring-matrix.md)가 소유합니다.

### Authoring Rules

- 자체 내용이 있을 때만 하위 제목을 추가합니다. 상위 제목을 반복·번역하거나 다음 제목으로 안내만 하거나 해당 없음만 적는 하위 제목은 금지합니다. 프로필이 요구하는 섹션에 해당 사항이 없으면 한 문장으로 사유를 명시합니다.

1. 문서를 생성하거나 이동하기 전에 먼저 레지스트리 프로필을 선택합니다.
2. 프로필이 식별자를 요구하는 경우 4자리 번호 슬러그(`####-<slug>`)를 사용합니다.
3. 날짜는 프런트매터에 기록하며, 인시던트 연도 디렉터리만 경로 예외로 허용됩니다.
4. 인시던트 패킷은 `docs/05.operations/04.incidents/<year>/inc-####-<slug>/incident.md`와 `postmortem.md`에만 저장합니다.
5. 정본 아티팩트 ID는 전체 형식으로 링크하며 발급된 ID는 절대 재사용하지 않습니다. 레지스트리 ID 공간을 가진 카운터의 다음 번호는 폴더의 첫 빈 번호가 아니라 해당 공간의 `next_number`(R283)를 사용합니다.
6. 멤버 문서는 컨테이너 ID에 컨테이너 내부 순번을 결합해 부여하므로 서로 다른 컨테이너 아래에서 동일 멤버 번호가 반복될 수 있습니다. 프로필별 정확한 형식은 레지스트리의 `artifact_id_pattern`을 따릅니다.
7. Stage 90 패키지 멤버는 `m####-<slug>.md`, Stage 03 Task는 `tsk-####-<slug>.md`, 인시던트 패킷은 `inc-####-<slug>/` 형식을 유지합니다.
8. 은퇴한 문서의 번호는 [Document Retention and Retirement](#document-retention-and-retirement)에 따라 해당 ID 공간의 레지스트리 `reserved_history`에 기록합니다.
9. 레지스트리 프로필이 요구하는 프런트매터를 `common.frontmatter_order` 순서대로 선언합니다. 프로필별 필수·허용 키는 레지스트리가, 값 형태는 `01.contracts/document-frontmatter.schema.json`이 소유합니다. 모든 작성 Markdown 프로필은 `title`, `version`, `type`, `status`, `owner`, `updated` 6개 공통 키로 시작하며 문자열·날짜·버전·식별자 스칼라는 큰따옴표로 감쌉니다. 프로필 고유 필드는 공통 6개 뒤에 레지스트리 순서대로 배치합니다. `type`은 `family/kind` 역할을 명시하고, `title`은 `artifact_id`를 중복 기재하지 않습니다. 문서 버전 규칙은 [Document Versioning](0002-document-versioning.md#document-content-version)이 소유합니다. 정본 경로가 이미 권위를 나타내는 경우 `layer`는 생략하고, 식별자 없는 프로필은 `artifact_id`를 선언하거나 지어내지 않습니다. 공급자 소유 런타임 투영물은 메타데이터 봉투에서 면제됩니다. 정본 네이티브 스킬은 최상위 `name`·`description`과 공통·거버넌스 필드를 담은 `metadata`를 사용하며 명시적 호출만 허용합니다. Stage 01~03 프로필은 `supersedes`/`superseded_by`를 두지 않고 [SDLC](0006-sdlc.md#sequence) 상태를 따르며, 후속 문서는 계보 섹션에 대체 내용을 요약하고 선행 문서는 번호 예약 후 삭제합니다. 그 외 프로필은 다중 선행(`supersedes`)과 단일 후속(`superseded_by`) 계보 그래프를 유지합니다. 레지스트리가 요구하는 루트 `parent_ids: []`는 선택적 자리표시자가 아니라 루트 식별 선언입니다.
10. Stage 03 Spec 제목은 `<Subject> Specification` 형식으로 변경 계약을 명시하며 `Technical`, `Capability` 같은 분류어를 넣지 않습니다.
11. Stage 03 패키지는 경계가 정해진 변경 단위로 유지합니다. 정상 상태(steady state)를 기술하는 내용은 영구 소유자(Stage 00, Stage 01, Stage 05 또는 에이전트 거버넌스)로 승격·은퇴합니다.
12. Stage 01 요구사항은 구현 수단에 독립적으로 작성합니다. 특정 미들웨어 체인, 컨테이너 플래그, 볼륨 경로, 스크립트 같은 구현 계약은 Stage 03 Spec이나 Stage 05 정책에 둡니다.
13. 상호 참조 링크는 동일한 논리 변경 안에서 함께 갱신합니다.
14. 실행 증거는 같은 패키지의 Stage 03 Task에 기록합니다. 실행 상태, Evidence, Criterion Acceptance, 제거 준비성의 의미는 [SDLC](0006-sdlc.md#sequence)가, 형태와 어휘는 레지스트리가 소유합니다. 선택적 수명주기 이벤트는 관측된 직접 등록 엣지와 동일 Task 증거가 있을 때만 기록합니다. Plan은 단일 Spec 부모를, Task는 단일 Plan 부모를 가집니다. 구조 레코드 자체는 승인·리뷰·실행을 인증하지 않습니다.
15. 코드 펜스 명령 블록은 실행 가능하게 유지하며 언급된 모든 저장소 경로는 실제 열 수 있어야 합니다. 규칙·형식을 예시하는 블록은 블록 안에 `# doc-paths: illustrative`를 명시합니다(`leaf.docs-traceability`의 `commands` 모드로 검증). 운영자 생성 `secrets/` 파일과 등록 경로의 종료(terminal) Task 본문은 예외입니다.
16. `docs/00.workspace/`의 번호 하위 폴더(`01.project`~`06.maintenance`, `02.architecture/01.descriptions`, `02.architecture/02.decisions` 포함) 아래 모든 문서는 `NNNN-kebab-case.md`(4자리 번호 + 소문자 kebab-case)로 명명합니다. `README.md`, `AGENTS.md`, `CLAUDE.md`는 예약명을 유지하며 결번 없이 부여하고 이름 변경 시 모든 참조를 함께 갱신합니다(R265).

### Document language

문서 본문의 작성 언어는 레지스트리 프로필의 `language` 필드가 결정하며, D2-A 표준(사람 대상 문서 한글 기본, AI 소비 표면 순수 영어)에 따라 다음 우선순위를 따릅니다.

1. 모든 추적 `README.md`는 경로·프로필과 무관하게 한글(`ko`)로 작성합니다(`.agents/`, 공급자 디렉터리, Stage 90/98/99 README 포함; 생성된 공급자 README도 렌더러 템플릿으로 한글 생성).
2. `docs/00.workspace/` 아래의 사람 대상 정책·가이드 문서(`ws-process-policy`, `ws-quality-standard`, `ws-environment-spec`, `ws-maintenance-guide`, `ws-project-charter` 등)는 한글(`ko`)을 기본으로 작성합니다(기술 용어, 명령어, Rule ID, 경로, 식별자는 원문 영어 허용).
3. 모든 폴더 `AGENTS.md`는 위치와 무관하게 순수 영어(`en`)로 작성합니다(`docs/05.operations/` 하위 포함).
4. `docs/05.operations/` 아래의 기타 운영 문서는 한글(`ko`)로 작성합니다.
5. Stage 01/03/90 문서는 레지스트리 프로필이 선언한 언어를 따르며, 현행·신규 사람 대상 문서는 D2-A 한글 표준을 적용하되 과거 완료 Spec은 소급 번역하지 않고 승격 후 은퇴(R2)합니다.
6. `.agents/**`의 모든 non-README 거버넌스·훅·역할·스킬·지식·프롬프트 문서와 작성된 `.claude/provider.md`, `.codex/provider.md`, `.agents/providers/antigravity/provider.md`는 순수 영어(`en`)로 작성합니다.

템플릿 작성 프롬프트는 해당 프로필의 언어를 명시합니다. 네이티브 키, 필수 제목(required headings), 명령어, 코드, 인용문, 외부 원문은 원형 문법을 유지하며, 현행 작성 언어를 템플릿 소스나 생성 런타임 어댑터에 역적용하지 않습니다.

구조 토큰(필수 제목, 식별자, 경로, 명령 문자열, 메타데이터 키, 환경 변수, 프로필·상태 값, 도구 이름, 코드 샘플)은 모든 언어에서 원형을 유지합니다. 한글 기본 작성은 순한글 전용을 뜻하지 않으며 바이트 보존 이력 텍스트·인용문·외부 원문은 번역하지 않습니다.

언어 검사기(`scripts/lib/document_governance/language.py`)는 프런트매터, 코드 펜스, HTML 주석, 제목, 인라인 코드, 링크 대상, URL, 경로 및 `ID-####` 토큰을 제거한 뒤 한글 대 라틴 문자 비율을 판정합니다. 이 검사는 휴리스틱이므로 의미를 판정할 수 없고 측정하기에 너무 짧은 본문은 판정하지 않습니다. 오탐 시 경로별 예외를 두지 않고 근거를 바탕으로 임계값을 재보정합니다. `check-document-links.py --mode language`가 언어를 선언한 모든 문서를 검사하며 메타데이터 본문 계약이 변경 문서마다 동일 판정을 적용합니다. 대화 응답은 아티팩트가 아니며 [output style](../../../.agents/governance/output-style.md)을 따릅니다.

### README navigation

하위 디렉터리가 하나 이상이고 직접 파일(`.gitkeep` 등 자리표시자와 자기 자신 제외)이 없는 폴더의 README는 폴더 라우터(folder router)입니다. 폴더 라우터는 자기 디렉터리 안에서 직속 하위 디렉터리 또는 그 하위의 `README.md`만 링크하며, 표·목록·HTML·접힌 블록·생성 블록·파일 트리 코드 블록으로 손자 문서를 나열하지 않습니다. 직접 파일을 가진 폴더의 README는 컬렉션 README로서 해당 파일들을 색인하며, 더 깊은 링크나 외부 링크는 인용(citation)으로 취급합니다. 레이블이 `/`로 끝나는 링크는 해당 폴더 또는 `README.md`로 해석되어야 하며 `check-document-links.py --mode navigation`이 이를 강제합니다. 폴더 `AGENTS.md`는 직접 파일로 세지 않으므로 폴더 라우터 성격을 바꾸지 않습니다.

### README and AGENTS.md

`README.md`는 사람 독자를 위해 폴더의 목적·구성·사용법을 설명하고, 폴더 `AGENTS.md`는 AI 에이전트가 해당 폴더 파일을 변경할 때 따라야 할 작업 규칙과 정본 소유자 경로를 안내합니다. 두 문서는 서로 내용을 중복하지 않습니다.

폴더는 단일 정본 소유자가 이미 라우팅하지 않는 폴더 고유 작업 규칙(자체 템플릿·식별자·수명주기, 보호·생성 파일 표면, 폴더 고유 검증 등)이 있을 때만 `README.md`와 `AGENTS.md`를 함께 둡니다. 그 외 폴더는 `README.md`만 유지합니다. 레지스트리의 `folder-agent-guide` 프로필(`path_pattern`, `additional_paths`)이 유일한 폴더 가이드 목록이며 테스트가 추적 가이드와 이 목록의 일치를 검증합니다. 루트 `AGENTS.md`와 `CLAUDE.md`는 [bootstrap](../../../.agents/governance/bootstrap.md) 진입 심(shim)이며 폴더 가이드가 아닙니다. `secrets/`처럼 시크릿 값 열람 금지 규칙만 있는 폴더는 [approval boundaries](../04.quality/0001-approval-boundaries.md)가 이미 규칙을 소유하므로 `README.md`만 둡니다.

폴더 `AGENTS.md`는 Stage 99 `common/agent-guide` 템플릿(`Scope`, `Workflow`, `Boundaries`, `Verification` 및 레지스트리 H3 섹션)을 따릅니다. `Intake`에는 적용 대상 `.agents/` 정책·역할·스킬·프롬프트·훅 규칙과 지원 공급자 어댑터·훅(`.claude/`, `.codex/`, `.agents/providers/antigravity/provider.md`, `.agents/hooks.json`)을 명시하며 `Checks`에는 실제 등록된 명령만 기재합니다. 폴더 가이드는 요약·라우팅만 수행하고 정책 본문을 복사하지 않으며, 소유자와 충돌하면 소유자가 우선합니다. 폴더 `AGENTS.md`를 둔 폴더에는 `scripts/operations/provider_surface_renderer.py`가 생성·검증·은퇴하는 `CLAUDE.md` 심(`@AGENTS.md` 임포트 전용, 수동 편집 금지)을 함께 둡니다. `README.md`에는 `AI Agent Guidance` 섹션이나 에이전트 지침을 넣지 않고 폴더 `AGENTS.md`를 가리키기만 합니다.

영구 문서는 새로운 이력 인용문이나 이력 근거 표를 추가하지 않습니다(R264). P17 컷오버 이후 Git 히스토리는 복구 소스가 아니므로 현행 사실을 일반 현재 문장으로 직접 기록합니다. 기존 Stage 90 이력 인용문은 `> Historical evidence (not current authority; source: Git history):` 인용 블록으로, 기계 소비 이력 표는 `<!-- Historical evidence table (not current authority; source: Git history). -->` 주석 직후 표로 구분하며, 이력 블록 밖의 현행 의무는 정본 소유자를 참조합니다.

### Role-Specific Authoring

교차 링크 의미는 명시적 링크 제목(`requires`, `designs`, `implements`, `verifies`, `operates`, `defines`, `cites`)으로 표현하며 신뢰 범주(예: `"verifies evidence"`)를 함께 적을 수 있습니다. 외부 출처는 `cites`를 사용하며 권위를 부여하지 않습니다. 로컬 대상은 문서 디렉터리, 렌더러 앵커 및 NFC 충돌 검사를 따릅니다.

- 거버넌스 대상 Markdown 문서와 템플릿은 H1 바로 아래에 H2/H3 역할 섹션을 작성하며 `WORKSPACE-DOCUMENT-CORE` 공통 섹션명을 제목으로 중복 쓰지 않습니다. 필수 섹션을 비워 두거나 상위 제목을 반복하는 하위 제목을 두지 않습니다.
- Requirement Package는 PRD, SRS 및 구현 독립적 인터페이스 관점을 통합합니다. 인터페이스 요구는 기능 요구사항(FR)으로, 품질 요구는 Quality Requirements(NFR)에 작성하며 별도 `IF` ID를 발급하지 않습니다. 요구사항 표에는 선언된 모든 FR·NFR을 1회씩 등재하고 조동사가 없는 승인 요구는 `must`로, `should`/`could`는 해당 우선순위로 바인딩합니다.
- 현재 구조는 워크스페이스 Description(`docs/00.workspace/02.architecture/`)이, 미구현 구조는 [design of a Spec Package](#design-of-a-spec-package)가, 중대한 단일 선택은 ADR이 소유합니다. 아키텍처 뷰는 Description 프로필의 등록 섹션에 배치하며 빈 프레임워크를 강제하지 않습니다.
- 시스템 수준 Description에서는 컨텍스트·컨테이너 다이어그램을 고려하고, 필요할 때만 컴포넌트·동적·배포 다이어그램을 추가합니다. 다이어그램은 제목·범위·대상·범례·책임·라벨 관계를 명시하며 편집 가능한 소스를 유지합니다(생성 이미지만을 권위로 취급하지 않음).
- 산문이나 표로 충분하면 그림을 넣지 않습니다. `docs/00.workspace/02.architecture/` 아래 모든 그림은 관리 블록(R269)으로, 그 외 위치는 fenced `mermaid` 블록으로 작성합니다.

  ```markdown
  <!-- DIAGRAM:START id="<id>" type="<type>" sources="<Compose file> <Dockerfile>"
  mermaid:
  flowchart LR
    a["Service"] ==>|"network"| b["Store"]
  -->
  ![<what the figure shows>](<relative path>/03.diagrams/<id>.svg)
  <!-- DIAGRAM:END -->
  ```

  그림의 `type`이 배치 섹션을 결정하며 산문 뒤에 별도 제목 없이 배치합니다.

  | `type` | Shows | Section in a workspace Description | Section in a product Description |
  | --- | --- | --- | --- |
  | `context` | 경계, 사용자 및 외부 시스템 | 제어 평면 및 시스템 경계 | 설계 대상과 제품 경계 |
  | `architecture` | 구성 요소, 저장소, 네트워크 및 의존성 | 구성 요소와 인터페이스 | 컴포넌트 및 데이터 흐름 |
  | `process` | 순서가 있는 단계, 요청 또는 상태 전이 | 실행·수명주기 관점 | 컴포넌트 및 데이터 흐름 |
  | `recovery` | 장애 지점과 복구 흐름 | 실행·수명주기 관점 | 배포·운영 토폴로지 |

  산문과 그림이 충돌하면 산문이 우선하며 그림을 다시 그리거나 제거합니다. SVG 루트 요소의 `data-mermaid-sha256`은 앞뒤 빈 줄을 제거한 소스의 SHA-256과 일치해야 하며 외부 네트워크 폰트·리소스를 로드하지 않습니다.
- Stage 05 Operations Guide는 주 독자 목적(tutorial, how-to, technical reference, explanation)과 사전 조건·의도 결과·검증·트러블슈팅을 명시하며 반복 운영 절차는 실제 Runbook에 위임합니다.
- 워크스페이스 Guide(`ws-environment-spec`, `ws-maintenance-guide`)는 로컬 설정과 하네스 유지보수 절차를 소유합니다. 런타임 문서 소유권은 활성 유지보수 프로필·워크스페이스 스코프·실제 스크립트 사용이 모두 갖춰질 때만 성립하며, 실행 권한이나 승인을 부여하지 않습니다([approval boundaries](../04.quality/0001-approval-boundaries.md)).
- Operations Policy는 의무·금지·예외·책임 소유자·강제 수단·검토 주기와 의사결정 배경을 소유하며 명령어 나열이나 에이전트 거버넌스 재정의를 하지 않습니다.
- Runbook은 트리거, 사전 조건, 승인·안전 경계, 영향 반경(blast radius), 순서화된 조치, 기대 신호, 검증, 복구, 에스컬레이션, 증거 인계를 등록 섹션에 기술하며 과거 실행 결과를 재사용 지침에 복사하지 않습니다.
- Guide, Operations Policy, Runbook은 대상 변경 시 동일 변경에서 갱신하며 `updated`로부터 최대 180일 이내의 `next_review_at`을 유지합니다(기한 경과 시 `reviewed_at` 갱신 전까지 stale). README와 Architecture Description은 검토 날짜를 두지 않습니다.
- Incident는 관측된 영향, 심각도, 영향 서비스, 조율, 타임라인, 가설, 완화 조치 및 다음 책임 조치를 명시적 UTC 오프셋이 포함된 ISO 8601 타임스탬프로 기록합니다.
- Postmortem은 안정화 이후 작성하며 비난 없는(blameless) 언어로 사실 기록과 확정 원인·유발 조건·불확실성·탐지/대응·학습을 분리합니다. 모든 시정 조치는 소유자, 완료 조건, 추적 ID·검증 근거를 명시하며 Spec Package 링크 대신 실행 Task ID(텍스트)와 영구 대상 문서(ID 또는 백틱 경로)를 기재합니다(R157).
- Research는 출처 기반 주장과 한계를, Audit는 기준과 날짜별 관측을, Data는 스키마·출처·소비자·갱신 소유권을 기록합니다. 생성 산출물은 등록된 생성기가 소유하며 근거를 현행 정책으로 오인하지 않습니다.

### Release Evidence Boundary

이 저장소는 `external-release-evidence` 모델을 따릅니다: 릴리스 준비성·실행·증거는 이 정책의 문서 수명주기 책임이 아닙니다. 반복 절차는 [Release Runbook](../../05.operations/03.runbooks/10.platform-and-backup/0009-release-management.md)가, 개별 실행 기록은 현재 Task가 소유하며, 원격 릴리스·배포는 [Approval boundaries](../04.quality/0001-approval-boundaries.md)에 따라 명시된 정확 대상 승인을 기다립니다.

Release Record 프로필·템플릿·생성기는 어떤 이름으로도 등록할 수 없으며, 레지스트리 검증기는 `release`/`releases` 토큰이나 은퇴된 릴리스 형상 그룹 3개 이상을 포함한 프로필·역할을 거부합니다.

### Reference Framework Adoption

아래 외부 프레임워크는 참고 출처이며 스테이지 분류 체계나 기계 계약을 대체하지 않습니다. 템플릿은 외부 템플릿 복사가 아니라 저장소 전용 간결 형식을 사용합니다.

| Framework | Adoption | Location and limit |
| --- | --- | --- |
| [Spec Kit](https://github.com/github/spec-kit) | partial | [SDLC](0006-sdlc.md)의 Stage 03 clarify·Spec·Plan·Tasks·analyze·implement·verify 흐름; 개별 Task 레코드 보존 |
| [Diataxis](https://diataxis.fr/) | partial | Guide 독자 목적 분류; 병렬 스테이지 범주 생성 금지 |
| [C4](https://c4model.com/) | partial | Description 다이어그램 선택 및 소통 점검; 코드 수준 다이어그램은 기본 의무 아님 |
| [ADR](https://adr.github.io/) | adopted | 단일 중대 결정, 대안, 결과 및 명시적 대체(supersession) |
| [arc42](https://arc42.org/) | partial | Description 등록 섹션 내 비례적 컨텍스트·구조·흐름·배포·품질·위험 뷰 |
| [Google SRE incident management](https://sre.google/resources/practices-and-processes/incident-management-guide/) | partial | 사실 기반 Incident 조율과 비난 없는 Postmortem 후속 조치; 라이브 대응 권한 암시 금지 |

### Gap-to-Stage Routing

| Gap Type | Owner | Rule |
| --- | --- | --- |
| Governance behavior | `.agents/` | 정본 정책·역할·스킬·공급자 사실을 먼저 변경합니다. |
| Reusable routing knowledge | `.agents/knowledge/` | 검증된 표면-소유자 라우팅을 출처 및 갱신 트리거와 함께 기록합니다. |
| Reusable prompt contract | `.agents/prompts/` | 필수 입력, 출력 계약, 금지 사항 및 실패 처리를 기록합니다. |
| Long-lived need | `docs/01.requirements/` | 구현 독립적 요구사항과 인수 기준을 기록합니다. |
| Structure or design decision that is not built yet | `docs/03.specs/####-<slug>/design.md` | 구현 패키지의 [design](#design-of-a-spec-package)에 기록하고 완료 전 구현분을 승격합니다. |
| Change contract | `docs/03.specs/` | 경계가 정해진 Spec Package를 갱신합니다. |
| Implementation sequencing | `docs/03.specs/####-<slug>/plan.md` | 승인된 구현 순서를 기록합니다. |
| Implementation evidence | `docs/03.specs/####-<slug>/01.tasks/tsk-####-<slug>.md` | 실행 결과, 편차 및 검증 근거를 기록합니다. |
| Operator knowledge | `docs/05.operations/` | 해당 가이드, 정책, 런북 또는 인시던트 문서를 갱신합니다. |
| External evidence | `docs/90.references/` | 비규범 리서치, 감사 또는 데이터를 보존합니다. |
| Missing current meaning | The current owner and its lineage section | 여전히 유효한 의미는 현행 소유자에 직접 기록합니다(Git 히스토리는 복구 소스 아님). |
| Shape or lifecycle | `docs/99.templates/` | 레지스트리, 스키마 또는 복사 가능 템플릿을 변경합니다. |
| Protected or ambiguous change | `docs/03.specs/####-<slug>/01.tasks/tsk-####-<slug>.md` Task/audit gap first | 변경을 멈추고 승인·범위·복구를 먼저 바인딩합니다. |

### Document Retention and Retirement

문서 은퇴는 현재 승인된 Task(또는 Spec이 없는 승인 변경) 내부의 처분(disposition)으로 수행하며, 은퇴만을 위한 새 Spec이나 종료된 Spec용 상시 검증 파이프라인을 만들지 않습니다. 보존 여부는 연수나 문서 수가 아니라 수명주기와 소유권에 따릅니다. 현행 동작·구조·결정·절차를 소유하는 동안 보존하며, 종료(terminal)·대체·승격·폐기 조건이 충족되고 여전히 유효한 의미가 정본 소유자로 이전된 후 은퇴합니다. 이 규칙은 개발 문서에만 적용되며 운영 데이터·백업(Stage 05 소유)과 공유 에이전트 메모리([environment constraints](../../../.agents/governance/environment-constraints.md) 소유)는 삭제 대상이 아닙니다. 임시 요청 작업물은 무시되는 `.workspace-tmp/`에 두고 Stop 시 디렉터리째 삭제하며, `_workspace/` 추적 README는 은퇴되었고 `.workspace-memory/`, `.workspace-sessions/`, `.worktrees/`는 각자 고유 역할을 유지합니다(R266).

은퇴 문서는 원본을 보관하지 않고 요약 후 삭제(summarize-and-delete)합니다. 여전히 유효한 의미는 영구 정본 소유자(에이전트 거버넌스, Stage 00, Stage 01, Stage 05; 미구현분만 새 Spec Package의 `design.md`)로 옮긴 뒤 원본 파일을 제거합니다([WS-ADR-0007](../02.architecture/02.decisions/0007-summarize-and-delete-retirement.md)). 이중 아카이브 전략(`git-history-only` 또는 `docs/98.archive/`) 하에서 Stage 98(`docs/98.archive/`)은 감사·보안 근거가 필요한 공식 `deprecated` 영구 문서만 읽기 전용으로 4필드(`status: deprecated`, `archived_at`, `archive_reason`, `superseded_by`)와 시크릿 스캔을 충족해 보관(린트·링크 면제)하며(R213), 임시 Stage 03 아티팩트나 `.workspace-tmp/` 산출물은 절대 아카이브하지 않습니다. Stage 98과 Stage 90 관련 검사는 [quality standards](../04.quality/0002-quality-standards.md#3-reliability-baseline)에 나열됩니다.

은퇴한 아티팩트 번호는 레지스트리의 ID 공간별 `reserved_history`에 정렬 목록으로 보관되며 재발급할 수 없습니다. 네임스페이스 번호 컷오버 시에는 `identity_namespaces.predecessor_commit`에 닫힌 네임스페이스의 마지막 커밋을 기록하며(R262), 닫힌 네임스페이스의 미완료 멤버가 남아 있는 패키지는 컷오버를 차단합니다(R263). 현행 문서는 `docs/98.archive/`로 링크하거나 `parent_ids`/`supersedes`/`superseded_by`에 은퇴 ID를 적지 않으며 계보 설명 산문에만 평문으로 언급할 수 있습니다.

### Retention by status

레지스트리가 각 프로필의 진입 상태, 전이 엣지, 종료 상태를 소유합니다. 패키지가 제거 준비 상태가 되기 전에 편집 가능한 상태에서 [completion checklist](../04.quality/0003-task-checklists.md#before-completion)를 적용하고 최종 근거를 기록합니다.

Stage 03 패키지는 [ready for removal review](0006-sdlc.md#sequence) 상태가 되고 제거가 승인되며 유효한 의미가 소유자로 이전된 후 삭제합니다. Spec 번호는 레지스트리 `reserved_history`에 추가되고 현행 링크는 평문 ID로 전환됩니다. 미완료 Task가 남은 패키지는 유지되며, 종료된 Task 본문은 패키지가 존재하는 동안 불변이므로 추후 삭제·예약된 패키지로 향하는 기존 링크는 수리하지 않아도 됩니다. Incident와 Postmortem은 영구 운영 이력이므로 종료 후에도 절대 은퇴하지 않습니다. Stage 03에 활성 패키지가 없으면 비어 있을 수 있습니다.

### Retirement preconditions

패키지나 단독 문서는 아래 5가지 조건을 모두 만족할 때만 은퇴합니다.

1. 프로필/상태 쌍이 레지스트리 `archive_retention.disposition_entry_statuses`에 해당하거나, 대체 요약이 동일 변경에 반영되는 ADR/Description 또는 승격·폐기가 확정된 설계([R277](#promotion-of-a-temporary-architecture-document))일 것.
2. 여전히 유효한 모든 의무·결정·구조·절차가 영구 정본 소유자에 기록되고 해당 소유자의 계보 섹션에 요약될 것(Stage 05 소유자는 Task/변경 설명 기록으로 대체).
3. 모든 인바운드 소비자가 동일 논리 변경(또는 [staged promotion](#promotion-of-a-temporary-architecture-document) 최종 변경 전)에서 갱신될 것([DOCUMENT-RELATIONS-R50](0001-document-relations.md#link-types-and-document-relations)).
4. 아티팩트 번호가 동일 변경에서 해당 ID 공간의 레지스트리 `reserved_history`에 추가될 것.
5. 독자가 여전히 필요로 하는 모든 정보가 현행 소유자에 이미 반영되어 Git 히스토리 복구에 의존하지 않을 것([Document Retention and Retirement](#document-retention-and-retirement)).

오래되었거나 개수가 많거나 현재 링크하는 문서가 없다는 이유만으로 은퇴하지 않으며, 인바운드 링크 누락은 삭제 권한이 아니라 조사 대상 결함입니다. 요약 매핑과 소비자 전환 내역은 현재 Task 또는 변경 설명에 기록합니다.

### Design of a Spec Package

아직 구현되지 않은 설계는 이를 구현하는 Spec Package의 `design.md`에만 둡니다(R273). `docs/02.architecture/`는 폐지되었으므로 새 문서를 둘 수 없습니다(R278). 모든 Spec은 `Goal` 아래 `#### Design` 섹션에서 패키지 `design.md` 링크와 `DEC` 번호, 타 패키지 설계 ID(평문), 또는 `None:` 사유 중 하나로 응답합니다(R279). 컴포넌트 경계·인터페이스 소유자, 의존성 방향, 경계 기술·외부 의존성, 승인 품질 트레이드오프, 신규 지침 표면·문서 유형·스테이지 결정이 포함되면 설계가 필요합니다(R280). `design.md`는 `SPEC-####-DESIGN-0001` ID와 Plan 수명주기를 공유하고 `DEC-0001`부터 번호를 부여하며 fenced `mermaid` 블록만 사용합니다(R281). `DEC-####` 결정은 별도 부모를 두지 않으며, 워크스페이스 ADR은 `parent_ids` 없이 `Related Documents`에서 Description이나 Requirement Package를 링크합니다(R282). 설계 승인 시점과 변경 절차는 [SDLC](0006-sdlc.md#sequence)가 소유합니다.

### Promotion of a temporary architecture document

Spec Package의 `design.md`는 임시 아키텍처 문서이며, `docs/00.workspace/02.architecture/`는 현재 구현된 워크스페이스·제품 구조만 보관합니다. 구현 여부는 문서 상태가 아니라 실제 코드와 설정으로 판단하며, 설계는 패키지 완료 전 승격된 뒤 패키지와 함께 삭제됩니다. Docker 플랫폼의 기준 Description은 [implemented platform map](../02.architecture/01.descriptions/0007-implemented-docker-platform-architecture.md)입니다. 승격은 파일 복사가 아니라 의미 이전이므로 원본 없이도 읽히도록 수신 문서 형식에 맞게 작성합니다.

| Content of the design | Owner after promotion |
| --- | --- |
| 컴포넌트, 경계, 의존성 또는 주요 흐름 | 기준 Description 또는 해당 계층 Description |
| 불변식, 신뢰 경계, 단일 진실 공급원, 외부 장애 시 동작, 수용 위험 | 동일 Description의 경계·`Failure and Recovery`·`Constraints`·`Risks` 섹션 |
| 품질 목표 | Stage 01 Requirement Package의 목표 + Description `Quality Attributes`의 충족 방식 |
| 운영자나 다수 파일이 현행 규칙으로 참조하는 규칙·한도·목록·결정 | Stage 05 또는 `docs/00.workspace/` 소유 정책(근거·기각 대안은 규칙 표 아래 하위 섹션) |
| 그 외 유효 결정 또는 보존할 기각 대안 | 아래 결정 우선순위 순서 따름 |
| 의도적으로 비활성화된 기능 | 결정 배치 위치 + 활성화 조건 함께 기록 |
| 절차, 검증 또는 복구 단계 | Stage 05 Runbook |
| 서비스 사용법 | Stage 05 Guide |
| 정확한 값, 버전, 포트 또는 이미지 | 설정 파일(정책은 규칙을 소유하고 해당 파일을 명시) |
| 외부 약속 인터페이스, 데이터 또는 메시지 형식 | Requirement Package 또는 계약 파일(`docs/` 외부 가능) |
| 사람·에이전트 규칙 | Stage 00 정책 또는 에이전트 거버넌스 |
| 요구사항 매핑, 리뷰 이력 및 대체된 문구 | 없음(문서와 함께 종료, 변경 기록에 원본만 명시) |

결정은 다음 중 첫 번째로 부합하는 소유자에 배치합니다: (1) 해당 통제를 소유한 정책, (2) 되돌리기 어렵거나 여러 컴포넌트·신뢰 경계를 묶는 경우 워크스페이스 ADR(`WS-ADR-####`), (3) Description의 `Related Documents`/`Decisions` 행(선택·근거·기각 대안·재검토 조건). 승격은 목록화 -> 구현 대조 -> 수신 문서 작성 -> 소비자 전환([document relations](0001-document-relations.md)) -> 독립 비교 리뷰(R277) -> Task Promotion Receipt 기록 -> 패키지 은퇴([retirement preconditions](#retirement-preconditions)) 순으로 수행하며, 소비자가 많거나 새 소유 문서를 만들 때는 단계적 승격(신규 문서 초안 병합 -> 권위 전환 -> 소비자 전환 -> 영수증·삭제)을 적용합니다.

### Implementation coverage

이 워크스페이스에 구현된 모든 기능은 Stage 01(요구사항 의무)과 Stage 05(운영) 또는 Stage 00·에이전트 거버넌스에 영구 소유권을 유지합니다. Spec Package 은퇴 전에 구현된 영구 산출물을 소유자로 이전해 커버리지가 유실되지 않도록 합니다.

### Enforcement

- `python scripts/validation/check-document-metadata.py --mode check-active`
- `python scripts/validation/check-document-links.py --mode all` (링크, 진입점, fenced command 경로, 내비게이션, 언어)
- [change-type verification matrix](../04.quality/0004-validation-routing.md#change-type-verification-matrix)가 선택하는 스테이지별 검사

#### Limits

강제 수단(Enforcement) 열에 검사가 명시된 규칙만 자동 검증되며, 나머지 규칙은 정책이 지정한 리뷰나 수동 기록에 의존합니다.

- 권위·작성·언어·폴더 가이드·역할·릴리스·프레임워크·라우팅·보존·은퇴 규칙 중 `Enforcement`가 `none`인 항목은 별도 자동 검사기가 없으며, R157(`check-operations-catalog.py`), R213(아카이브 4필드 메타데이터), R261(레지스트리·매니페스트), R262-R263(컷오버 회귀 테스트), R269-R270·R272(다이어그램 관리 블록), R279·R281·R283(메타데이터·코퍼스 수명주기) 등이 자동 강제됩니다.
- 언어 검사기는 휴리스틱이므로 의미를 판정하지 못하며 너무 짧은 텍스트는 건너뛰고 미인식 구조 토큰을 라틴 문자로 집계합니다.
- `Enforcement`·`Limits` 및 예외 섹션에 기술된 서술은 규칙 표 외부 항목입니다.

## 상태 전이 및 승인 절차

### Owner

`@buenhyden`이 변경을 승인하고 `rules-engineer`가 리뷰합니다([approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records)).

### Review Triggers

변경은 Task 근거와 함께 제자리에 반영합니다; 관련 문서:

- [SDLC](0006-sdlc.md)
- [Document relations](0001-document-relations.md)
- [Document versioning](0002-document-versioning.md)
- [Task checklists](../04.quality/0003-task-checklists.md)
- [Documentation index](../../README.md)
- [Stage authoring matrix](../01.project/0002-stage-authoring-matrix.md)
- [Stage 99 registry](../../99.templates/registry.json)

## 예외 처리 및 만료 규칙

여기서는 예외를 부여하지 않으며, 별도 승인 작업은 [Approval boundaries](../04.quality/0001-approval-boundaries.md)를 따릅니다.
