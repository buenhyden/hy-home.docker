---
title: "Documentation Protocol"
version: "10.0.0"
type: "governance/workspace-process-policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
artifact_id: "WS-PRC-0003"
---

# Documentation Protocol

## Purpose and Scope

### Objective

Keep one document authority per role and preserve truthful provenance throughout authoring and retirement.

### Authority

This policy is the canonical owner of document authority, authoring, and retirement under [bootstrap precedence](../../../.agents/governance/bootstrap.md#authority-and-precedence).

### Applies To

Current authored documents, registered machine inputs, and retained historical units.

### Exclusions

A provider-owned runtime projection is exempt from the metadata envelope. Operator-created files under `secrets/` and the body of a terminal Task at a registered Task path are outside the fenced-path check of `check-document-links.py`.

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
| DOCUMENTATION-PROTOCOL-R87 | Authoring prose | Required: write prose in the Registry profile language (README Korean; folder `AGENTS.md` English; other `docs/05.operations/` Korean; other `docs/` declaring a language English; non-README `.agents/` documents and authored provider documents English) | `language` mode of `check-document-links.py`; the metadata body contract for each changed document | none |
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
| DOCUMENTATION-PROTOCOL-R269 | An image file under `docs/` | Required: it is a diagram shown by a managed block: `DIAGRAM:START` comment with a unique `id`, the `type` and the Mermaid source, the image link, then `DIAGRAM:END`; the image is `docs/00.workspace/02.architecture/03.diagrams/<id>.svg` or, for a document of `docs/02.architecture/`, `docs/02.architecture/03.diagrams/<id>.svg`, and carries the SHA-256 of that source; the `type` fixes the section of a Description, an ADR holds no figure, and the `README.md` of the area lists it under `#### Diagrams` | `check-document-links.py --mode all` | none |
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
| DOCUMENTATION-PROTOCOL-R213 | Stage 98 (`docs/98.archive/`) | Allowed: only a formally deprecated durable document that needs an audit or security basis, read-only, with the deprecated lifecycle value, `archived_at`, `archive_reason` and `superseded_by` (an artifact ID or `none`); temporary Stage 02 and Stage 03 artifacts and `.workspace/` material are never archived and are deleted only as their owners allow (a Stage 03 package after its removal is approved); Stage 98 holds its README alone | the document metadata check rejects an archive document missing the archive fields | none |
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
| DOCUMENTATION-PROTOCOL-R243 | Retiring a package or standalone document | Required: its profile/status pair is eligible in `archive_retention.disposition_entry_statuses`, or it is an ADR or Description whose replacement carrying its summary lands in the same change, or a product ADR or Description whose promotion or abandonment is confirmed under R277 | none | none |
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
| DOCUMENTATION-PROTOCOL-R278 | Stage 02 documents already implemented when R273 took effect (2026-12-31) | Required: promote them in small batches by tier; each stays valid until its own batch is merged or, in a staged promotion, until its new owner is current; forbidden: one bulk move | none | none |
| DOCUMENTATION-PROTOCOL-R279 | Every Spec of a current package | Required: answer under `#### Design` below Goal with a link to `design.md` of the package and the `DEC` numbers it uses, with the identifier of another package's design as text, or with `None:` and the reason | `check-document-corpus-lifecycle.py` | none |
| DOCUMENTATION-PROTOCOL-R280 | The change decides a component boundary or interface owner, a dependency direction between components, a technology or external dependency at a boundary, a trade-off of approved quality, or a new instruction surface, document kind or stage | Required: a design | none | none |
| DOCUMENTATION-PROTOCOL-R281 | The `design.md` of a Spec Package | Required: one per package, `SPEC-####-DESIGN-0001`, with the lifecycle the Registry gives the Plan; its decisions are numbered from `DEC-0001`, and it draws only fenced `mermaid` blocks | `check-document-corpus-lifecycle.py` and `check-document-metadata.py`, except the decision numbers and the figures | none |
| DOCUMENTATION-PROTOCOL-R282 | Parent of a decision | Required: a `DEC-####` decision has none of its own, because its Spec carries the requirement; a workspace ADR has no `parent_ids` and links the Architecture Description or the Requirement Package under Related Documents | none | none |
| DOCUMENTATION-PROTOCOL-R283 | Taking the next number of any counter with a Registry identity space | Required: the `next_number` of that space, raised in the same change; a retired number is not reused | `check-document-metadata.py` (allocation) | none |
| DOCUMENTATION-PROTOCOL-R264 | Durable document | Forbidden: adding a new historical quotation or historical evidence table, or treating the `source: Git history` label as a recovery pointer; the commit and tag history of managed heads and tags was reset on 2026-12-16 (P17) | none | none |
| DOCUMENTATION-PROTOCOL-R265 | A document under a numbered subfolder of `docs/00.workspace/` (`01.project` to `06.maintenance`, including `02.architecture/01.descriptions` and `02.architecture/02.decisions`) | Required: name it `NNNN-kebab-case.md` (four-digit number, lowercase kebab-case); `README.md`, `AGENTS.md` and `CLAUDE.md` keep their reserved names; number without gaps, and apply a rename together with every reference to the file | none | none |
| DOCUMENTATION-PROTOCOL-R266 | Temporary request work | Required: keep it in the ignored `.workspace/<request-id>/` and remove it after its last use; the legacy `_workspace/` moves out per request; `.workspace-memory/` and `.worktrees/` keep their separate roles | none | none |

### Machine Authority

The Stage 99 registry is the only machine authority for paths, profiles,
required sections, lifecycle values, and identifier relations. agent governance owns
authoring behavior and `scripts/` owns executable validation.

### Document Boundaries

Each stage's purpose, owner and completion evidence are mapped once in the
[stage authoring matrix](../01.project/0002-stage-authoring-matrix.md); this policy does not restate that map. Stage 98 holds only a record R213 admits, and
retired numbers live in the Registry.

Do not create parallel PRD, SRS, interface-requirement, tests, release,
progress, or handoff authorities when the canonical package already owns the
content, or a design outside the `design.md` of its Spec Package. Root `DESIGN.md` remains UI and design-system authority only.

### Document relations and versions

Reference direction, link types, the entry route for documents outside `docs/`
and the seven document relations are owned by
[Document Relations](0001-document-relations.md). The version grammar, increment
classification and the relation of contract versions to document body versions
are owned by [Document Versioning](0002-document-versioning.md). Status and
lifecycle procedure, including readiness and cancellation, is owned by the
[SDLC](0006-sdlc.md#sequence), and the stage map by the [stage authoring matrix](../01.project/0002-stage-authoring-matrix.md).

### Authoring Rules

- Add a subheading only for content of its own. Leave out one that repeats or
  translates its parent heading, only points to the next heading or only says that nothing
  applies. A section the profile requires states its reason in one sentence.

1. Select the registry profile before creating or moving a document.
2. Use four-digit numbered slugs where the profile requires an identity.
3. Keep dates in frontmatter; the incident year directory is the only path exception.
4. Store incident packets only at `docs/05.operations/04.incidents/<year>/inc-####-<slug>/incident.md` and `docs/05.operations/04.incidents/<year>/inc-####-<slug>/postmortem.md`.
5. Link canonical IDs in full and never reuse an issued ID. The next number
   of any counter with a Registry identity space is the `next_number` of that
   space (R283), not the first free number of a folder.
6. Give a member document its container identity plus that container's own
   internal sequence, so the same member number may recur under two containers.
   The registry's `artifact_id_pattern` states the exact shape per profile.
7. Name a Stage 90 package member `m####-<slug>.md`; a Stage 03 Task keeps its
   `tsk-####-<slug>.md` name and an incident packet keeps `inc-####-<slug>/`.
8. Record a retired document's number in its identity space's Registry
   `reserved_history`, as [Document Retention and Retirement](#document-retention-and-retirement)
   sets out.
9. Declare the frontmatter its registry profile requires, in the registry's
   `common.frontmatter_order`. The registry owns which keys a profile requires
   and permits; `01.contracts/document-frontmatter.schema.json` owns their value shapes.
   Every authored Markdown profile begins with `title`, `version`, `type`,
   `status`, `owner`, and `updated` in that exact order. String, date,
   version, and identifier scalars are double-quoted. Profile-specific fields
   follow the common six in Registry order.
   The reasons behind that envelope are the part this policy owns. `type`
   carries the `family/kind` document role, so a reader learns a document's
   family without resolving its path. `title` never repeats the artifact
   identity, because the identity is already a field. Document version rules, including the `0.1.0` start, the merge-base comparison and the lifecycle-key exception, are owned by [Document Versioning](0002-document-versioning.md#document-content-version). `layer` names the
   owning stage without its numeric prefix and is omitted wherever the canonical
   path already states the authority. A profile
   without an identity declares no `artifact_id` and never invents one. A
   provider-owned runtime projection is exempt from this envelope entirely,
   because its shape belongs to the runtime that reads it. A canonical native
   skill uses top-level `name` and `description` plus `metadata` containing its
   common and governance fields. Its skill-local invocation control permits only
   explicit invocation. Stage 99 defines both shapes; native discovery does not
   change policy ownership or role permissions.
   Stage 01 to 03 profiles carry no `supersedes` or `superseded_by`, and their
   statuses follow the [SDLC](0006-sdlc.md#sequence): a successor records the
   replaced substance in its lineage section and the predecessor is deleted with
   its number reserved. Other profiles keep the lineage graph of
   multiple predecessors in `supersedes` and one reciprocal successor in
   `superseded_by`; changing that singular successor to an array requires a
   coordinated graph and lineage contract change. A Registry-required root `parent_ids: []` records
   root identity and is not optional placeholder metadata.
10. Title a Stage 03 Spec as `<Subject> Specification`. The subject names what
    the change contracts, not the document class, so `Technical`, `Capability`,
    and other class words do not appear in it.
11. Keep a Stage 03 package to a bounded change. A package that describes a
    steady state belongs to the durable Stage 00, Stage 01, or Stage 05
    subjects (and agent governance where applicable) that own that state, and
    is retired to them.
12. Keep Stage 01 solution-independent. A requirement that names a specific
    middleware chain, container flag, volume path, or script is an
    implementation contract; it belongs to the Stage 03 Spec or Stage 05 policy
    that owns the implementation.
13. Update cross-links in the same logical change.
14. Record execution evidence in the co-located Stage 03 Task.
    [SDLC](0006-sdlc.md#sequence) owns the meaning of execution state, Evidence,
    Criterion Acceptance and removal readiness; the Registry owns their shapes
    and vocabulary. Record an optional lifecycle event only for an observed
    direct registered edge and same-Task evidence. A Plan has one Spec parent
    and a Task has one Plan parent where their Registry profiles require it.
    Structural records do not authenticate approval, review, or execution.

15. Keep a fenced command block runnable: every repository path it names must be
    a path a reader can open. Where a block's paths illustrate a rule or a shape
    rather than naming a file — an anti-pattern example, a `git check-ignore`
    probe, a deliberately absent search pattern — say so inside the block with
    `# doc-paths: illustrative`, so the exemption is visible to the reader
    instead of hidden in a predicate. `leaf.docs-traceability` enforces this
    through the `commands` mode of `check-document-links.py`. Operator-created
    files under `secrets/` are outside the check because they are untracked by
    design. So is the body of a terminal Task: it is immutable execution
    evidence that may name a script a later change retired. The exemption keys
    on the Registry path profile, so only a file at a registered Task path with
    a terminal Task status qualifies; a `type: sdlc/task` frontmatter elsewhere
    does not.
16. Name every document under a numbered subfolder of `docs/00.workspace/`
    (`01.project` to `06.maintenance`, including
    `02.architecture/01.descriptions` and `02.architecture/02.decisions`)
    `NNNN-kebab-case.md`: a four-digit number and a lowercase kebab-case
    slug. `README.md`, `AGENTS.md` and `CLAUDE.md` keep their reserved names.
    Numbers have no gaps, and a rename is applied together with every
    reference to the renamed file (owner decision of 2026-12-13, R265).

### Document language

The Registry `language` field of a document's profile decides the language of
its prose. The profiles follow one priority order:

1. Every tracked `README.md` is Korean, whatever its path or profile. This
   includes the READMEs under `.agents/`, the provider directories, Stage 90
   packages, Stage 99, and the Stage 98 README. The generated provider READMEs
   are written in Korean through their renderer template, although they
   declare no `language` and are not judged.
2. Every folder `AGENTS.md` is English, wherever it sits, including under
   `docs/05.operations/`.
3. Every other document under `docs/05.operations/` is Korean.
4. Every other document under `docs/` that declares a language is English.
5. Every non-README governance, hook, role, skill, knowledge, and prompt
   document under `.agents/`, and the authored `.claude/provider.md`,
   `.codex/provider.md`, and `.agents/providers/antigravity/provider.md`, is English.

A template's author prompt names its profile's language. Native keys,
required headings, commands, code, quotations, and external originals keep
their original syntax. The current authoring language is not applied back
to template sources or generated runtime adapters.

Structure tokens keep their original form in every language: required headings,
identifiers, paths, command text, metadata keys, environment variables, profile
and status values, tool names, and code samples. Korean first does not mean
Hangul only. Byte-preserved historical text, quotations, and external originals
are not translated.

The check judges the ratio of Hangul to Latin letters after it removes
frontmatter, fenced blocks, HTML comments, headings, inline code, link targets,
URLs, and path or `ID-####` tokens. A structure token it cannot recognize, such
as an unquoted metadata key, still counts as Latin letters; that is one of the
heuristic's limits. The thresholds live in
`scripts/lib/document_governance/language.py`. This is a script heuristic: it
cannot judge meaning, and a text too short to measure is not judged. Correct a
false result by recalibrating the thresholds with evidence, never with a
per-path exception. The `language` mode of `check-document-links.py` judges
every document whose profile declares a language, and the metadata body
contract applies the same judgment to each changed document. Conversational responses are not artifacts and
follow [output style](../../../.agents/governance/output-style.md).

### README navigation

A README whose directory holds at least one subdirectory and no direct files,
apart from itself and placeholders such as `.gitkeep`, is a folder router. Within its own directory,
a folder router links only a direct child directory or that child's
`README.md`. It does not list documents inside a child, in a table, list, HTML,
collapsed block, generated block, or a fenced tree that names files. A README
whose directory holds direct files is a collection README: it indexes those
files, and a deeper link it carries is a citation that this rule does not limit.
In any README, a link whose label ends in `/` resolves to that folder or to its
`README.md`. A link outside the README's own directory is a citation, and the
citation rules in this protocol apply to it. The `navigation` mode of
`check-document-links.py` enforces this rule. A folder `AGENTS.md` does not
count as a direct file, so it leaves a folder router a router.

### README and AGENTS.md

A `README.md` is written for people: what the folder is for, what it holds,
and how to find or use it. A folder `AGENTS.md` is written for AI agents: the
working rules an agent follows when it changes a file in that folder, routed to
the canonical owners that decide them. Neither repeats the other.

A folder carries `README.md` and `AGENTS.md` together only when an agent
changing files there needs folder-specific working rules that no single
canonical owner already routes: a stage with its own templates, identities and
lifecycle, a surface with protected or generated files, or registered checks
that the folder owns. Every other folder carries `README.md` only. The Registry
`folder-agent-guide` profile's `path_pattern` and `additional_paths` are the
only list of folders that carry a guide; adding one means adding its path
there, and a test keeps the tracked guides equal to that list. Root `AGENTS.md` and
`CLAUDE.md` stay the entry shims that [bootstrap](../../../.agents/governance/bootstrap.md) defines and are
not folder guides. A folder whose only agent rule is "never handle a secret
value", such as `secrets/`, keeps `README.md` only, because
[approval boundaries](../04.quality/0001-approval-boundaries.md) already owns that rule.

A folder `AGENTS.md` follows the Stage 99 `common/agent-guide` template, the
core `agent-instructions` form: Scope, Workflow, Boundaries and Verification,
each with the H3 sections the Registry declares. Intake names the `.agents/`
policies, roles, skills, prompts and hook rules, and the supported provider
adapters and hooks (`.claude/`, `.codex/`, and `.agents/providers/antigravity/provider.md`
/ `.agents/hooks.json`) that apply to the folder. Checks name only
registered commands that exist. The guide routes and summarizes; it never
copies a policy body, and when a summary and its owner disagree, the owner
wins and the guide is corrected. Its rank and when an agent reads it are set by
[bootstrap](../../../.agents/governance/bootstrap.md#authority-and-precedence); it grants no tool, path,
permission or approval.
A folder that carries `AGENTS.md` also carries a generated `CLAUDE.md` whose
only content is the renderer marker, a heading and the import `@AGENTS.md`.
Claude Code
reads a folder `CLAUDE.md` but not a folder `AGENTS.md` below root `CLAUDE.md`,
so the import is how the guide reaches it.
`scripts/operations/provider_surface_renderer.py` writes, checks and retires
each shim with its guide. The shim adds no rule and is never edited by hand.
A README does not carry an
`AI Agent Guidance` section or other agent-directed instructions; it points to
its folder `AGENTS.md` instead.

No durable document adds a new historical quotation or historical evidence
table (R264): it states the current content instead, because Git history is
never a recovery source after the P17 cutover
([Document Retention and Retirement](#document-retention-and-retirement)). To retire one, move
the still-current fact into its owner as plain current text (a dated observation
may stay as a dated sentence), then delete the quotation or table and its
marker; no durable document outside Stage 90 carries one. The P17 cutover
summarized and deleted every Stage 90 package; a historical quotation a
Stage 90 package retains must be a contiguous explicit
blockquote beginning `> Historical evidence (not current authority; source: Git history):`.
Keep source context with the quotation. It records an earlier observation or
decision, never a current instruction. Current obligations remain outside the
quote and must use current owners; a historical heading alone grants no exception.
For machine-consumed historical tables, place
`<!-- Historical evidence table (not current authority; source: Git history). -->`
immediately before the table header and separator. Only that contiguous table is
evidence; surrounding instructions remain current and validated normally.

### Role-Specific Authoring

Cross-link semantics are explicit link titles: `requires`, `designs`,
`implements`, `verifies`, `operates`, `defines`, or `cites`; a semantic title
may also name the existing trust category (for example `"verifies evidence"`).
The trust category and content pin remain separate from the relation meaning.
External sources use `cites` and grant no authority. Untitled historical links
retain their existing trust classification without guessing semantic intent.
Local targets use the document directory, renderer anchors and NFC collision
checks; examples/placeholders are not fabricated file dependencies. Daily
selection follows changed paths and affected inbound links, without reciprocal
links or external HTTP checks at commit.

- A Markdown template and a governed Markdown document write their role
  sections at H2 and H3, right after the H1. They do not write the common
  sections of `WORKSPACE-DOCUMENT-CORE` as headings: frontmatter carries title,
  owner and scope, the role sections carry the rest, and a workspace
  or product architecture form adds an optional section its profile registers
  when it has something to say.
  The shared contract keeps owning the common meanings, and the local payload
  adapter owns this form.
- Do not write a sentence whose only content is that another section or the
  frontmatter holds the information, and do not nest a heading that repeats its
  parent.
- The common reader still accepts the recorded form, with role sections below
  the common ones, for Git history and for a document not yet rewritten.
- The pinned role-design core and `COMMON-DOC-FORM-1` own payload semantics.
  Native SKILL and agent Markdown and typed interface assets keep their native
  syntax through separate definitions and payload producers. A definition's
  authoring comments never enter actual docs. Current normative sources migrate
  together with their readers. Empty required sections remain invalid;
  inapplicable content says why.
- A Requirement Package combines PRD, SRS, and implementation-independent
  interface perspectives. An interface need is written as a functional
  requirement and a quality need under Quality Requirements; no separate
  interface section or `IF` child identity is issued. Optional `interface_refs`
  attach scoped interface needs to an existing full FR/NFR identity; references
  do not issue a third identity or prove an implementation. Its requirements table
  lists every declared FR and NFR once, with the declaration as its Statement.
  A declaration in an approved Requirement Package that has no modal verb binds
  as `must`; one written with `should` or `could` takes that priority. A
  workspace Description owns current structure, and the
  [design of a Spec Package](#design-of-a-spec-package) the structure that is
  not built yet; an ADR owns one consequential choice. Preserve accepted decisions and use explicit
  supersession when the choice changes.
- Place architecture views in the sections the Description profile registers:
  context and scope in the boundary section, building blocks, interfaces and
  runtime interaction in the component section, topology in the deployment or
  runtime section, and quality attributes, risks and trade-offs in the quality
  section. Add registered optional
  content only when it helps the reader; do not impose an empty full
  architecture framework.
- Consider system context and container diagrams for system-level Descriptions.
  Use component detail only when useful, dynamic diagrams for interactions, and
  deployment diagrams for environment topology. A diagram identifies its title,
  scope, audience, legend, element responsibilities, and labeled relationships.
  Keep editable diagram source; a generated image alone is not the authority.
- Write no figure where prose or a table is enough. Under `docs/00.workspace/`
  and `docs/02.architecture/` every figure is a managed block (R269); elsewhere a
  fenced `mermaid` block is used:

  ```markdown
  <!-- DIAGRAM:START id="<id>" type="<type>" sources="<Compose file> <Dockerfile>"
  mermaid:
  flowchart LR
    a["Service"] ==>|"network"| b["Store"]
  -->
  ![<what the figure shows>](<relative path>/03.diagrams/<id>.svg)
  <!-- DIAGRAM:END -->
  ```

  What the figure shows is its `type`, and the `type` fixes the section. Prose
  comes first and the figure after it, without a heading of its own:

  | `type` | Shows | Section in a workspace Description | Section in a product Description |
  | --- | --- | --- | --- |
  | `context` | The boundary, its users and the systems outside | 제어 평면 및 시스템 경계 | 설계 대상과 제품 경계 |
  | `architecture` | Parts, stores, networks and their dependencies | 구성 요소와 인터페이스 | 컴포넌트 및 데이터 흐름 |
  | `process` | Steps, requests or states in order | 실행·수명주기 관점 | 컴포넌트 및 데이터 흐름 |
  | `recovery` | What fails and how it comes back | 실행·수명주기 관점 | 배포·운영 토폴로지 |

  A policy shows a figure in the section that states the same rule. An ADR holds
  none; the Description of that structure does. When prose and figure disagree the
  prose holds, and the figure is redrawn or removed. The figure of a design goes
  with the design when it is promoted, and the current owner gets a new one.
  Redraw the image from the corrected source and set `data-mermaid-sha256` on its
  root element to the SHA-256 of the source, stripped of surrounding blank lines.
  The check compares that value and the names, not the connections: the author
  confirms that the figure shows the source.
  The image loads no font or other resource from the network.
- A Stage 05 Operations Guide states its primary reader need: tutorial, how-to,
  technical reference, or explanation. Include prerequisites, intended outcome,
  checks and relevant troubleshooting within its registered sections. Hand off repeatable operator
  procedures to an actual Runbook. Diataxis technical reference is a reader
  purpose, not the Stage 90 evidence family.
- A workspace Guide owns local setup or harness maintenance procedures in the
  numbered `ws-environment-spec` or `ws-maintenance-guide` Registry profile.
  Each has its own English template and the CORE `guide` kind with workspace
  scope. Only the active maintenance profile with
  that declared type, workspace scope and an actual use of the script can be
  its runtime documentation owner. An onboarding guide or generic knowledge
  document cannot take that ownership. Draft guidance is not active authority;
  active adoption, a document link and a passing check grant neither command
  permission nor owner acceptance. Approval remains with the applicable direct
  authorization and [approval boundaries](../04.quality/0001-approval-boundaries.md).
  Product backup and restore procedures stay with their Operations Runbook,
  and agent execution policy stays with its canonical governance owner.
- An Operations Policy owns obligations, prohibitions, exceptions, accountable
  owners, enforcement, and review cadence, and the product decision behind them
  with its reason and rejected choices. It does not own command sequences or
  redefine agent governance rules governing agents.
- A Runbook states its trigger, prerequisites, approval and safety boundaries,
  blast radius, ordered actions, expected signals, verification, recovery,
  escalation, and evidence handoff. Place these in its registered sections;
  do not copy a past execution result into a reusable instruction.
- A Guide, Operations Policy or Runbook stays current by event: a change to
  the service, pin, command or procedure it describes updates it in the same
  change. It also carries `next_review_at`, the date its next review is due,
  at most 180 days after `updated`, the owner's decision of 2026-11-14. A
  `next_review_at` that has passed makes it stale until a `reviewed_at` on or
  after it, and a missing date or one beyond the interval is rejected. A README
  is navigation, kept current by the link and navigation checks, and carries no
  review date. An Architecture Description records authority only (`draft`,
  `in-review`, `approved`) and is kept current by event with its parent
  Requirement and Spec, so it carries no review date either.
- An Incident records observed impact, severity, affected service, coordination,
  timeline, hypotheses, mitigation, and the next responsible action. Put
  severity and service details in the body unless the Registry declares a
  metadata field. Distinguish observation from unconfirmed cause. Use ISO 8601
  timestamps with explicit UTC offset consistently throughout the packet.
- A Postmortem follows stabilization and, in the core postmortem role's
  Facts, Causes and Actions sections, separates the confirmed causes and the
  conditions that allowed them, what stays uncertain, detection/response, and
  learning from the incident's factual record. Use blameless language. Each
  corrective action in the Owners and Checks table names an owner, a completion
  condition, and evidence that carries its tracking ID or link and its check,
  with no imposed completion deadline and no untracked checkbox. A Postmortem
  is permanent and a Spec Package is not, so the row links no Spec Package: it
  writes the identifier of the execution Task as text, and names the durable
  target document as the current owner, by identifier or by path in backticks
  (R157). A completed Task is terminal, so its identifier alone is no current
  owner. A published postmortem keeps its recorded facts
  and rows; only the change that binds its role to the core moves them to the
  core columns.
- Research records source-backed claims and limitations; Audit records criteria
  and dated observations; Data records schema, provenance, consumers, and
  refresh ownership. State evidence limitations and freshness triggers where
  applicable. Registered generators own generated outputs, whose freshness is
  verified without turning evidence into current policy.

### Release Evidence Boundary

The repository uses `external-release-evidence`: release readiness,
execution and evidence are not a document responsibility of this policy. The
[Release Runbook](../../05.operations/03.runbooks/10.platform-and-backup/0009-release-management.md)
owns the repeatable procedure, the current Task owns a particular execution's
record, and remote release and deployment actions wait for their exact target
under [Approval boundaries](../04.quality/0001-approval-boundaries.md).

Release is not a document role. Do not register a Release Record profile,
template or generator under any name; release facts stay with the owners
above. The Registry validator rejects a profile whose ID, type, template ID
or path patterns, or a template role whose ID or source, has a `release` or
`releases` name token. It also rejects a profile whose section or subsection
names or frontmatter values carry that token or at least three of the retired
Release shape's groups (artifacts, rollout or rollback, approvals, outcome),
and a template role whose purpose, responsibility or applicability does, so a
role for release records is rejected under any ID, type or template. A generator is checked
by review.

### Reference Framework Adoption

These sources inform the rules above; they do not replace stage taxonomy or
machine contracts. Templates use concise repository-specific forms, not copies
of external templates.

| Framework | Adoption | Location and limit |
| --- | --- | --- |
| [Spec Kit](https://github.com/github/spec-kit) | partial | Stage 03 clarify, Spec, Plan, Tasks, analyze, implement, verify flow in [SDLC](0006-sdlc.md); retain individual Task records |
| [Diataxis](https://diataxis.fr/) | partial | Guide reader purpose; do not create parallel stage categories |
| [C4](https://c4model.com/) | partial | Description diagram choice and communication checks; code-level diagrams are not a default requirement |
| [ADR](https://adr.github.io/) | adopted | one significant decision, alternatives, consequences, and explicit supersession |
| [arc42](https://arc42.org/) | partial | proportionate context, structure, flow, deployment, quality, and risk views in registered Description sections |
| [Google SRE incident management](https://sre.google/resources/practices-and-processes/incident-management-guide/) | partial | factual Incident coordination and blameless Postmortem follow-through; no implied live-response authority |

### Gap-to-Stage Routing

| Gap Type | Owner | Rule |
| --- | --- | --- |
| Governance behavior | `.agents/` | Change canonical policy, role, skill, or provider facts first. |
| Reusable routing knowledge | `.agents/knowledge/` | Record verified surface-to-owner routing with its provenance and refresh trigger. |
| Reusable prompt contract | `.agents/prompts/` | Record required inputs, output contract, prohibitions, and failure handling. |
| Long-lived need | `docs/01.requirements/` | Record solution-independent requirements and acceptance. |
| Structure or design decision that is not built yet | `docs/03.specs/####-<slug>/design.md` | Record it in the [design](#design-of-a-spec-package) of the package that builds it; promote what is built before the package completes. |
| Change contract | `docs/03.specs/` | Update the bounded Spec Package. |
| Implementation sequencing | `docs/03.specs/####-<slug>/plan.md` | Record the approved implementation order. |
| Implementation evidence | `docs/03.specs/####-<slug>/01.tasks/tsk-####-<slug>.md` | Record result, deviation, and validation evidence. |
| Operator knowledge | `docs/05.operations/` | Update the applicable guide, policy, runbook, or incident. |
| External evidence | `docs/90.references/` | Preserve non-normative research, audit, or data. |
| Missing current meaning | The current owner and its lineage section | Write the still-current meaning into its current owner; Git history is not a recovery source. |
| Shape or lifecycle | `docs/99.templates/` | Change the registry, schema, or copyable template. |
| Protected or ambiguous change | `docs/03.specs/####-<slug>/01.tasks/tsk-####-<slug>.md` Task/audit gap first | Stop mutation and bind approval, scope, and recovery first. |

### Document Retention and Retirement

Retirement is a disposition inside the current approved Task, or inside the
approved change when no Spec applies, never a new Spec
project of its own, and a closed Spec gets no new standing verification
pipeline. Retention follows lifecycle and ownership. Age and document count are
never retention criteria. A document is retained while it owns current
behavior, structure, decision, or procedure. It is retired when its status is
terminal, or it is replaced, promoted or abandoned as the retirement
preconditions allow, and its
still-current meaning has moved to a canonical owner.
These rules govern development documents only. Operational data and backups
keep the retention their Stage 05 owners set, and shared agent memory keeps
the retention rules of the
[environment constraints](../../../.agents/governance/environment-constraints.md); neither is deleted
under this section. Temporary request work lives in the ignored
`.workspace/<request-id>/` and is removed after its last use; the legacy
`_workspace/` moves out per request, and `.workspace-memory/` and `.worktrees/`
keep their separate roles (R266).

A retired document is summarized and deleted, not preserved. Its still-current
meaning goes to its durable canonical owner (agent governance, Stage 00, Stage
01, or Stage 05; the design of a new Spec Package only for a part that is not
built), as the [retirement preconditions](#retirement-preconditions)
require, and the original file is removed. The current owner holds what is kept.
The P17 cutover of 2026-12-16 renumbered documents gaplessly and reset the Git
commit and tag history of managed heads and tags to a new lineage, so Git
history is never a current knowledge or recovery source; GitHub pull request
refs, server caches, and other clones are not guaranteed to be erased
([WS-ADR-0007](../02.architecture/02.decisions/0007-summarize-and-delete-retirement.md)).
Stage 98 (`docs/98.archive/`) keeps only a formally deprecated durable document that an
audit or security reason requires, read-only and carrying `archived_at`,
`archive_reason` and `superseded_by` (R213); temporary Stage 02 and Stage 03
artifacts and `.workspace/` material are never archived. The P17 cutover reset
Stage 98 to its README alone, and Stage 90 to its README and the three
category READMEs; new packages may enter there (R267). Its
checks are listed in the
[quality standards](../04.quality/0002-quality-standards.md#3-reliability-baseline).

Retired artifact numbers live in the Registry. Each top-level identity space
keeps `reserved_history`, the sorted list of numbers that no current document
carries; a reserved number is never issued again, and the allocation check
rejects dropping one. Stage 01 numbering is dense,
so a Requirement gap is legitimate exactly when its number is reserved, and a
Stage 03 package removal is recorded exactly when its Spec number is reserved.
At a numbering cutover the Registry names the closed namespace's last commit in
`identity_namespaces.predecessor_commit` (R262). Allocation and the history
check then read only the history after it and the current files, so the new
namespace issues SPEC-0001 again without knowing the earlier numbers, and a
package of the closed namespace leaves only when none of its members is still
open (R263); an unfinished obligation is never hidden behind the cutover.

Current documents do not link into `docs/98.archive/` and do not name a retired
identity in `parent_ids`, `supersedes`, or `superseded_by`. A retired identity
may still appear in prose where it explains lineage.

### Retention by status

The Registry owns each profile's entry state, transition edges, and terminal
states. Apply that lifecycle before disposition; do not infer permission from
age or a folder count. Do not record completion or supersession as a
withdrawal. Before a package becomes ready for removal, apply the
[completion checklist](../04.quality/0003-task-checklists.md#before-completion) and record final
evidence while the package is still editable.

A Stage 03 package is deleted when it is
[ready for removal review](0006-sdlc.md#sequence) and its removal is approved, once
the meaning a current document still depends on sits in its owner; the
[SDLC](0006-sdlc.md#sequence) owns readiness and batch approval. Its Spec number joins the Registry `reserved_history`, current links to it become
plain text, and the current owner holds the kept meaning. A package with any
non-terminal Task stays, with its completed Tasks. A terminal Task body stays
immutable while its package exists, so a link it holds into a package deleted
later is not repaired; link alignment excuses exactly that link, from a
terminal Task at a registered Task path into a numbered Spec, data, research
or audit package whose number the checked root's Registry reserves in that
package's identity space. A non-terminal document turns such a link into
plain text that names the retired identity. Every current package is generation 8, so the loader reads no earlier
generation and needs no migration proof from history.

Stage 03 occupancy is a package judgment using the Registry's Spec, design,
Plan, and Task terminal sets. Which Tasks an unfinished package keeps and what a
cancelled Task records follow the Task cancellation rule of the
[SDLC](0006-sdlc.md#sequence). A cancelled Spec keeps no package members in active Stage 03.
Standalone documents keep their per-document disposition rule. Incident and
Postmortem records never retire: they are permanent operational history and
stay in place after closure, whatever their age, and no disposition status
admits them to retirement. A Registry disposition entry that lists a status
its profile's lifecycle cannot reach is a defect, not a retirement path. An
empty entry admits no status. The Registry validator rejects an unreachable
status, and any status on a profile with an Incident or Postmortem lifecycle.
No rule here renames lifecycle statuses or applies a union of terminal sets to
other stages.
Stage 03 may be empty when no package remains.

### Retirement preconditions

Retire a package or a standalone document only when all of these hold.

1. Its profile/status pair is eligible in the Registry's
   `archive_retention.disposition_entry_statuses` map, or it is an ADR or
   Architecture Description whose replacing ADR or Description, carrying its
   summary, lands in the same change, or it is a product ADR or Architecture
   Description whose promotion or abandonment is confirmed
   ([R277](#promotion-of-a-temporary-architecture-document)). Lifecycle terminality and
   disposition eligibility are separate: neither one grants an automatic
   removal.
2. Every still-current obligation, decision, structure, or procedure it owns is
   written to its durable canonical owner (agent governance, Stage 00, Stage 01,
   or Stage 05; the design of a new Spec Package only for a part that is not
   built), and its lineage is summarized in that owner's lineage section:
   Traceability in a Requirement Package, Related Documents / Currentness and
   Lineage in a workspace Architecture Description, and Authority and Effect in
   an ADR. A
   Stage 05 owner needs no lineage section: the record below holds the map.
3. Every inbound consumer is updated in the same logical change, or, in a
   [staged promotion](#promotion-of-a-temporary-architecture-document), before
   its last change. A package whose design another package uses waits for it
   ([DOCUMENT-RELATIONS-R50](0001-document-relations.md#link-types-and-document-relations)).
4. Its artifact number is added to the Registry `reserved_history` of its
   identity space in the same change.
5. Everything a reader will still need is already in its current owner; the
   removal never relies on Git history to recover the body
   ([Document Retention and Retirement](#document-retention-and-retirement)).

A package is never retired because it is old, because a count was exceeded, or
because nothing currently links to it. Missing inbound links are a defect to
investigate, not permission to delete. Record the summary map and consumer
cutover in the current Task, or in the change description when no Spec
applies. Age may trigger a disposition review. It never
triggers a deletion.

### Design of a Spec Package

A design that is not built yet lives in `design.md` of the Spec Package that
builds it (R273), so one approval and one removal cover the change and its
design. A separate temporary stage and a structure section inside `spec.md`
were rejected. Look at this choice again when a design has no package that
builds it. `docs/02.architecture/` takes no new document.

Every Spec answers under `#### Design` below Goal (R279), so a skipped design
is visible. A design for every Spec was rejected; look again when the answers
stop informing review. The answer is one of these:

- a link to `design.md` and the decision numbers the Spec uses, when the
  package holds a design;
- the identifier of another package's design as text, because
  [document relations](0001-document-relations.md#link-types-and-document-relations)
  refuse a link into another package;
- `None:` and the reason.

A design is needed when the change decides any of these (R280):

- a component boundary or the owner of an interface;
- a dependency direction between components;
- a technology or an external dependency at a boundary;
- a trade-off of approved quality;
- a new instruction surface, document kind or stage.

`design.md` holds Context and Boundaries, Structure, Runtime Behavior, Quality
Scenarios, and Decisions and Adoption. Its first section says which part of the
current Description it will change. It is a member of its package, so it takes
the Plan's lifecycle and has no Registry counter; an identity space and a
status set of its own were rejected. Look again when a package needs two
designs. It draws only fenced `mermaid` blocks: its figures leave with it.
It stays until its package leaves: when it is no longer needed, the Design
answer keeps the link and says why, and the Spec is approved again.

A `DEC-####` decision has no parent of its own, because its Spec carries the
requirement. A workspace ADR has no `parent_ids` either: it links the
Architecture Description or the Requirement Package under Related Documents
(R282).

The [SDLC](0006-sdlc.md#sequence) owns who approves a design, when, and what
happens when it changes during the work.

### Promotion of a temporary architecture document

The `design.md` of a Spec Package is the temporary architecture document.
`docs/00.workspace/02.architecture/` holds only structure that exists now, of
the workspace and of the product, in separate documents. The code and the
configuration show what is implemented, not the status of a document. The
design is promoted before its package completes and then leaves with the
package. It is not rewritten to match what was built; the Task records where
the result differs.

The [implemented platform map](../02.architecture/01.descriptions/0007-implemented-docker-platform-architecture.md)
is the baseline Description of the Docker platform. It stays a map: a tier
whose structure needs more room has its own workspace Description, and the map
links it.

Promotion moves meaning, not files: write the sentence for its new owner, so
that it reads without the original.

| Content of the design | Owner after promotion |
| --- | --- |
| Component, boundary, dependency or main flow | The baseline Description, or the Description of the tier |
| Invariant, trust boundary, source of truth, behavior when an outside system fails or refuses, accepted risk | The same Description, in its boundary, `Failure and Recovery`, `Constraints` or `Risks` section |
| Quality target | The target in the Stage 01 Requirement Package; how the structure meets it in the `Quality Attributes` of the Description |
| Rule, limit, membership list or decision that operators or many files use as the current rule | The policy that owns the control, in Stage 05 or `docs/00.workspace/`, with the reason and the rejected choices in a subsection below its rule table |
| Any other decision still in force, or a rejected choice that is kept | See the decision order below |
| Function that is switched off on purpose | With its decision, wherever the order below puts it, and the condition to switch it on |
| Procedure, check or recovery step | The Stage 05 Runbook |
| Use of a service | The Stage 05 Guide |
| Exact value, version, port or image | The configuration file; the policy owns the rule and names the file |
| Interface, data or message format promised to others | The Requirement Package or the contract file, which may be outside `docs/` |
| Rule for people and agents | The Stage 00 policy or agent governance |
| Requirement Mapping, review history and replaced text | None; it ends with the document, and the change record names the original |

A decision goes to the first owner that fits:

1. the policy that owns the control the decision sets;
2. a workspace ADR (`WS-ADR-####`), when the decision is hard to reverse, binds
   several components, guards a trust boundary or has parts that depend on each
   other;
3. one row under `Related Documents` / `Decisions` of the Description: the choice, the
   reason, the rejected choices and when to look again. Without a workspace ADR
   that row is the record of the reason, not a copy of one.

Work through one batch in this order.

1. List the content of the design with its owner from the table. Start from
   the adoption owner of each decision and the Plan's Promotion Map; the table
   decides each part. Then find every consumer: the open Specs that name the
   design, code and comments, configuration, tests, LABs, `CODEOWNERS` and path
   lists. Search for the file name and for the `SPEC-####-DESIGN-0001`
   identity.
2. Compare each sentence with the implementation, not with another document.
   When they differ, settle which one is right first.
3. Write the owners in the form of the receiving document.
4. Switch every consumer that relies on the document to the new owner, first
   the checks that read it as the authority. A record of a past event keeps its
   text ([document relations](0001-document-relations.md)).
5. Have the original compared with the new owners (R277).
6. Record in the Promotion Receipt of the Task the design with its commit, each
   new owner, and what was not promoted with the reason.
7. The design is deleted with its package under the
   [retirement preconditions](#retirement-preconditions). When only a part was
   implemented, the rest is in the design of a new package first.

One change does steps 3 to 6 when it stays reviewable. When a design has too
many consumers, or its owner is a new document, promote it in stages.

1. A new owner merges first in its initial status, with steps 1 to 3 done. The
   design is unchanged and stays in force.
2. The next change does step 5 and makes the owner current. From then on it is
   the only authority, and the Task says so. An owner that already exists starts
   here, with steps 1 to 3 and 5.
3. Step 4 follows, in as many changes as needed.
4. The last change does step 6; step 7 follows with the package.

Promote first a structure that says something else than the baseline, then a
decision that the implementation has left behind, and last a decision that many
documents and tests cite as the current rule.

### Implementation coverage

Every capability implemented in this workspace keeps durable ownership in Stage
01 (Requirement obligation) and Stage 05 (Operations) or Stage 00 / agent
governance as applicable; the design of a Spec Package holds a structure and its
decisions until they are built and promoted. Retiring a Spec Package never
removes that coverage: the implemented durable outcome moves to those durable owners
before retirement.

### Enforcement

- `python scripts/validation/check-document-metadata.py --mode check-active`
- `python scripts/validation/check-document-links.py --mode all` (links, entry
  points, fenced command paths, navigation, language)
- Stage checks selected by the
  [change-type verification matrix](../04.quality/0004-validation-routing.md#change-type-verification-matrix).

#### Limits

Named checks cover the rules whose Enforcement names one; the other rules name no check, and the manual rules rest on the review or manual record the policy names for them.

- Authority: no named check (R1-R6).
- Authoring: no named check (R46-R59, R65-R83, R85-R86, R265-R266).
- Language: no named check (R88-R94).
- Folder guides: no named check (R100-R102, R104-R111, R113-R122, R264).
- Roles: no named check (R124-R156, R158-R162, R258-R260, R271); the document link
  check covers R269, R270 and R272. R261 is consumed by the Registry,
  TemplateDefinition and Script Manifest checks; these checks establish document
  eligibility, not runtime execution or acceptance.
- Release: no named check (R187).
- Frameworks: no named check (R196-R203).
- Routing: no named check (R204-R206).
- Retention: no named check (R207-R212, R215-R230, R236-R237, R240-R242, R267); R213's archive fields are checked by the document metadata check.
- Corrective actions (R157): the operations catalog check reads only that a
  current owner is named; it judges neither the condition nor a missing Task
  identifier.
- Design: no named check for R280 and R282. The package reader checks the form
  of the Design answer (R279), not its reason, whether a missing design is
  needed, or the state of a design in another package.
- Retirement: no named check (R243-R248, R252-R257, R273-R278); the cutover rules R262 and R263 name their regression tests.
- Rest on review or a manual record, as the policy states: R193.
- The policy states that a missing or over-interval `next_review_at` is rejected, and that a moved role's old form or placeholder-only section is rejected, but names no check for either.
- The language check is a heuristic: it cannot judge meaning, does not judge text too short to measure, and counts an unrecognized structure token as Latin letters.
- Rules stated under Enforcement and Mechanisms, and the Exceptions section, are outside the table.

## 상태 전이 및 승인 절차

### Owner

`@buenhyden` approves changes; `rules-engineer` reviews them ([approval boundaries](../04.quality/0001-approval-boundaries.md#authorization-source-and-records)).

### Review Triggers

Changes land in place with Task evidence; related documents:

- [SDLC](0006-sdlc.md)
- [Document relations](0001-document-relations.md)
- [Document versioning](0002-document-versioning.md)
- [Task checklists](../04.quality/0003-task-checklists.md)
- [Documentation index](../../README.md)
- [Stage authoring matrix](../01.project/0002-stage-authoring-matrix.md)
- [Stage 99 registry](../../99.templates/registry.json)

## 예외 처리 및 만료 규칙

No exception is granted here; a separately authorized operation follows [Approval boundaries](../04.quality/0001-approval-boundaries.md).
