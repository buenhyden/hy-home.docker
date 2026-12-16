---
title: "A07 Skills Task for Package 6.1.0"
version: "0.6.0"
type: "sdlc/task"
status: "completed"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
document_lifecycle: draft
updated: "2026-12-16"
layer: "specs"
artifact_id: "SPEC-0276-TSK-0066"
parent_ids:
- "SPEC-0276-PLAN-0001"
created: "2026-12-15"
---

# A07 Skills Task for Package 6.1.0

<!-- document-core: WORKSPACE-DOCUMENT-CORE/1.0.0 -->

## 문서 개요

### 목적과 독자

Readers use the task payload below for this document's information and judgments.

### 책임과 적용 범위

The frontmatter and role payload own the maintained subject, owner and applicability.

## 내용 계약

### 입력과 전제

Actual inputs and preconditions are those declared by the role payload below.

### 본문과 규칙

#### Scope

##### Objective and Parent

Own AC-0076 and W75 in the [Spec](../spec.md) and [Plan](../plan.md): step 9 of 16 (`docker/A07-SKILLS`) of package 6.1.0. It audits the 24 canonical skills against their references, controls and projections, lands SK01-SK08 in the existing owners, makes each extended skill route its near miss, and states the Antigravity skill discovery boundary.

##### Inputs and Authority

The package's A07 prompt (sections 4-6), design D06, the skills-and-roles blueprint, the Antigravity capability research and provider contract; A03 (#1680), A05 (#1691) and A06 (#1692). Skill-authoring guidance read and applied: the official `skill-creator` plugin at `~/.claude/plugins/cache/claude-plugins-official/skill-creator/c976f697a0dd/skills/skill-creator/SKILL.md` (newest of eleven cached copies by mtime, 2026-12-12; all are 33168 bytes) and the ECC command `~/.claude/plugins/cache/ecc/ecc/2.2.1/commands/skill-create.md`. The alias `anthropic-skills:skill-creator` itself was not found in this installation, so no run of that named skill is claimed. Applied from them: the description is the selection mechanism and carries both the use and the near miss; near-miss queries must share keywords with the skill; extend an existing skill before writing a new one; a kebab-case name equal to its folder. Not applied: the advice to make descriptions "pushy", because this repository keeps skills explicit-only and Antigravity selects by relevance, so an exclusion matters more than reach; the `evals/evals.json` harness, because evaluation evidence under `.agents/evaluations/` needs a Stage 99 profile first.

#### Execution Log

##### Work Performed

###### Audit of the 24 skills

Every skill has `SKILL.md` and `agents/openai.yaml` (`allow_implicit_invocation: false`), a matching `.claude/skills/<id>/SKILL.md` (renderer drift 0), the twelve template headings, no unreferenced local resource and no dead Markdown link. No skill presents a Claude tool list as a read-only security limit: the Claude projection carries only `name`, `description` and `disable-model-invocation`. No two skills share the same input, result and owner, so nothing was merged.

| Skill | Owner role | Local resources | Finding | Action |
| --- | --- | --- | --- | --- |
| adr-writing | doc-writer | - | ok | none |
| change-review-execution | code-reviewer | - | ok | none |
| ci-cd-patterns | ci-cd-engineer | - | ok | none |
| code-review-dimensions | code-reviewer | - | ok | none |
| compose-stack-agent | infra-implementer | - | When Not to Use was "None"; no near miss in description | SK07 |
| container-threat-modeling | security-auditor | - | ok | none |
| deployment-pipeline-design | ci-cd-engineer | - | ok | none |
| docker-compose-patterns | infra-implementer | - | no near miss in description | SK07 |
| e2e-testing | qa-engineer | - | ok | none |
| execution-plan-agent | workflow-supervisor | - | no question budget or same-request handoff step | SK01 |
| incident-response | incident-responder | - | ok | none |
| infra-cross-validate | iac-reviewer | - | ok | none |
| infra-validate | infra-implementer | `scripts/static-checks.sh` | no scoped job selection step | SK03 |
| knowledge-map-agent | doc-writer | - | no memory review step | SK02 |
| ops-runbook-agent | doc-writer | - | no external integration boundary | SK05 |
| policy-gate-agent | rules-engineer | `assets/verdict.md`, `references/reading-the-gate-dag.md` | ok | none |
| provider-model-evaluation | eval-engineer | `assets/disposition.md`, `references/source-discipline.md` | ok | none |
| requirements-to-design-agent | rules-engineer | - | ok | none |
| security-audit | security-auditor | `assets/findings.md`, `references/analysis-axes.md` | ok | none |
| stateful-recovery-contract-review | iac-reviewer | `assets/verdict.md`, `references/recovery-contract.md` | no Wiki boundary | SK05 |
| style-validation | qa-engineer | `scripts/classify-changed-files.sh` | ok | none |
| task-breakdown-agent | workflow-supervisor | - | ok | none |
| test-authoring | qa-engineer | - | ok | none |
| workspace-audit-revalidation | eval-engineer | - | When Not to Use was "None"; no owner or cutover step | SK04, SK08 |

Contract gap: a skill could name a repository script (`scripts/...`) that does not exist and still pass, because the resource scan only checks the skill's own package. `validate_skill_script_references` in `scripts/lib/agent_governance/agent_governance_contract.py` now reports `AGC-SKILL-REFERENCE-MISSING` from the repository check; it is kept out of the canonical-home scan the renderer reuses on partial fixtures. Nineteen of the 24 descriptions still carry no near miss; they were not rewritten here because their triggers did not change.

###### SK01-SK08 in existing owners

- SK01 `execution-plan-agent` 1.6.0: question count from `question_ledger status`, structured questions only, one task budget shared by parent, children, resume, provider and worktree, a refused or spent question held under `unresolved_questions` without free-text fallback, same-request worktree handoff through `question_ledger task` and a new brief revision, delegation through `work_dispatch.py claim` to a role in `.agents/roles/`.
- SK02 `knowledge-map-agent` 2.3.0: read-only store check first (`session_analysis.py status`, `agent_memory.py capacity status`), stop on a purpose, workspace, hot-journal or generation refusal, decide each candidate, promote only through the outbox, never reassign a Wiki database.
- SK03 `infra-validate` 1.8.0: select jobs with `run-ci-gate.py --profile changed --explain` for the exact candidate, no product suite for a documentation-only change, queue/setup/check/post kept apart, a skipped required check stays `NOT_RUN`.
- SK04 and SK08 `workspace-audit-revalidation` 1.4.0: owner reconciliation with inbound links in the same change, and final cutover readiness that reports each unmet condition with owner and resume condition; it does not execute the cutover.
- SK05 `ops-runbook-agent` 1.5.0 and `stateful-recovery-contract-review` 1.4.0: the runbook skill owns the resource, consumer-contract and operator-acceptance boundary; the recovery review owns restore, discard and fence risk only. The Docker Wiki branch is `NOT_SELECTED` by the owner (Q11, recorded in TSK-0055), so no Wiki runbook or acceptance is written and nothing is a mock `PASS`. No `external-consumer-contract` skill exists or is required.
- SK07 `docker-compose-patterns` 1.4.0 and `compose-stack-agent` 1.4.0: review limited to the selected service closure, earlier runtime observations kept at their scope, newer pin differences reported apart; the two skills route to each other as near misses.
- SK06 (portable project intake) belongs to the template repository and has no Docker owner here. No new skill was created.

###### Antigravity

`.agents/providers/antigravity/provider.md` 1.2.0 gains a Skills control: native discovery of `.agents/skills/<skill_id>/SKILL.md` at the default depth of one, so no `.agents/skills.json` manifest; relevance selection versus slash invocation; no native explicit-only switch, so no Claude or Codex key is copied (the contract admits only `name`, `description` and `metadata`); delegation through `work_dispatch.py claim` to a projected role; personal and CLI-only skill folders. Read-only look at this host: `~/.gemini/config/skills/` holds `orca-linear` and `orchestration` (links into the user's own `~/.agents/skills`), which do not collide with any of the 24 names; `~/.gemini/skills` and `~/.gemini/antigravity-cli/skills` do not exist. The owner procedure for one correct selection and one near-miss non-selection is written in the adapter's Limitations.

###### Owner decision 2026-12-16

Source: user

The owner, @buenhyden, decided in chat on 2026-12-16: "D1 A, D2 A, D3 A, D4 as recommended, D5 as recommended, D6 accept" (about 09:45 KST) and "오늘 안으로 P17까지 완료하는 것을 목표로 하여 권장안을 검토하여 진행한다" (10:11 KST). D1 A is a requirement change: native Antigravity skill discovery and selection are removed from AC-0076 (Spec revised the same day) because the Antigravity quota is 0% (`agy usage` 2026-12-15T22:44:23Z; resets 2026-12-18T09:56:55Z Gemini, 2026-12-20T07:54:22Z Claude and GPT), and they are carried as a follow-up obligation in `.agents/governance/provider-capability-matrix.md` (Antigravity Evidence Levels). AC-0076 is therefore `not-required`, decided by @buenhyden; it is not accepted, and its acceptance has no Antigravity coverage. Every other required row of AC-0076 is PASS or resolved: PASS E02 to E08, E11, E13 and E15, with E01 resolved by E13 and E10 and E14 by E15. The Antigravity rows E09 and E12 keep their `NOT_RUN` text and are not rewritten; under TSK-0072's record of this decision, P17's Stage 03 retirement applies the same owner closure to them. With its only criterion `not-required`, this Task is completed.

###### Lifecycle Events

| Artifact | From | To | Evidence |
| --- | --- | --- | --- |
| SPEC-0276-TSK-0066 | draft | ready | #inputs-and-authority |
| SPEC-0276-TSK-0066 | ready | in-progress | #work-performed |
| SPEC-0276-TSK-0066 | in-progress | completed | #owner-decision-2026-12-16 |

##### Blockers and Decisions

- Native Antigravity discovery, one correct selection and one near-miss non-selection are `NOT_RUN`: they need the owner's Antigravity session (E09).
- Antigravity skill list (E11, 2026-12-15) observed; the selection and near-miss rows (E12) were blocked by the account quota, so E09 stays open. The list also loaded `~/.agents/skills/`, plugin skills under `~/.gemini/config/plugins/` and built-in skills under `~/.gemini/antigravity-cli/builtin/skills/`, folders the adapter's Skills control does not name.
- Codex native discovery (E10): the first 2026-12-15 run (E14) is FAIL. Codex 0.177.4 dropped skills over its skills context budget and listed none of the repository skills. The re-run without the account's user-level skill sources (E15) is PASS: the repository skills stay out of the implicit list by their `allow_implicit_invocation: false` policy, and explicit `$<skill_id>` invocation loaded all eight changed skills and all 24 canonical skills from `.agents/skills`.
- The lasting evaluations are the two tests in `AgentGovernanceStructuralBoundaryTests` and the `AGC-SKILL-REFERENCE-MISSING` contract rule; `.agents/evaluations/` gained no file because evidence there needs a registered Stage 99 profile, which is outside this change.
- The description-only selection run (E08) used one native Claude child of this session; it proves routing by description text only, not provider auto-selection.
- `tests/lib/agent_governance/` does not exist; the governance contract tests live in `tests/validation/test_agent_governance_ci_routing.py`.
- Owner decision of 2026-12-16 (`@buenhyden`, "2번으로 진행"): the Antigravity native observations are `DEFERRED (quota exhausted)`, the same treatment as Codex under Q13, and run after the quota resets. `agy usage` at 2026-12-15T22:44:23Z: Gemini weekly remaining 0%, reset 2026-12-18T09:56:55Z; Claude and GPT weekly remaining 0%, reset 2026-12-20T07:54:22Z. E09 and E12 stay `NOT_RUN`: a deferral is not PASS evidence and does not resolve a required row, so AC-0076 stays pending (SDLC).
- No question was asked in this change.

#### Verification Evidence

##### Results

| Evidence ID | Criteria | Work Unit | Method | Input | Tool and Config | Command | Exit | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | AC-0076 | W75 | automated | HEAD sources with the new tests | unittest | `AgentGovernanceStructuralBoundaryTests` on a `git archive HEAD` copy | 1 | FAIL | RED: no `validate_skill_script_references`; near-miss test fails for every extended skill (no `Do NOT`, `None` exclusion, missing owner link) | true | - |
| E02 | AC-0076 | W75 | automated | Branch `feat/a07-skills` | unittest | `AgentGovernanceStructuralBoundaryTests` | 0 | PASS | GREEN: 5 tests OK | true | - |
| E03 | AC-0076 | W75 | automated | Same, one temporary dead path in `compose-stack-agent` | agent governance contract | `check-agent-governance-contract.py` with the probe line appended | 1 | PASS | Expected refusal: `AGC-SKILL-REFERENCE-MISSING ... path=scripts/validation/no-such-check.sh`; the restored file passes (E05) | true | - |
| E04 | AC-0076 | W75 | automated | Same | unittest | `test_agent_governance_ci_routing`, `test_validator_entrypoints`, `test_surface_ownership`, `test_ci_gate_plan`, `test_template_definition`, `test_links` | 0 | PASS | 439 tests OK | true | - |
| E05 | AC-0076 | W75 | automated | Same | ruff, manifest, contract, renderer | `ruff format --check`, `ruff check` on changed Python; `check-script-manifest.py`; `check-agent-governance-contract.py`; `provider_surface_renderer.py --check` | 0 | PASS | Clean; contract 0 failures; renderer drift 0 | true | - |
| E06 | AC-0076 | W75 | automated | Changed documents | document metadata, markdownlint | `check-document-metadata.py --mode check-changed --base-ref origin/main`; `markdownlint-cli2` on changed docs | 0 | PASS | 0 violations | true | - |
| E07 | AC-0076 | W75 | review | 24 skill packages and projections | one-off read-only audit script in the session scratchpad, outside the repository | name, description, headings, local resources, links, `scripts/` tokens, projection description | 0 | PASS | Audit table above; no dead reference, no projection drift | true | - |
| E08 | AC-0076 | W75 | observation | The 24 descriptions only | one native Claude child of this session | nine requests: normal, near miss and Wiki refusal | 0 | PASS | R1 execution-plan-agent, R2 task-breakdown-agent, R3 knowledge-map-agent, R4 NONE, R5 NONE, R6 docker-compose-patterns, R7 NONE, R8 workspace-audit-revalidation, R9 NONE; all as expected | false | - |
| E09 | AC-0076 | W75 | observation | Owner subscription session | Antigravity | skill list with path and SHA-256, one selection, one near-miss non-selection | - | NOT_RUN | Needs the owner's Antigravity session; procedure in the adapter | true | - |
| E10 | AC-0076 | W75 | observation | Codex session | Codex | `.agents/skills` discovery of the changed skills | - | NOT_RUN | Deferred while the Codex subscription is ended | true | - |
| E11 | AC-0076 | W75 | observation | Owner subscription session (approved 2026-12-15), disposable worktree from main `0335a5bcd`, 2026-12-15T11:19:27Z | Antigravity CLI 1.5.30 `agy -p --output-format stream-json --print-timeout 240s`, default mode | skill list with path and SHA-256 | 0 | PASS | 58 skills reported by the model, no tool call: all 24 canonical names resolve to `.agents/skills/<skill_id>/SKILL.md` in the worktree and no name repeats; the other 34 come from `~/.agents/skills/` (7), `~/.gemini/config/skills/` (2), `~/.gemini/config/plugins/*/skills/` (19) and `~/.gemini/antigravity-cli/builtin/skills/` (6). SHA-256 of the `sha256sum .agents/skills/*/SKILL.md` list `2223d244bce62b34158583a7ce04dfca48f28b357eb1e24c3d85368c5d553413`; `execution-plan-agent` `d3a44718eece86d42daf9d44adac6cb7c8bf3ded39d0b977d108d4896ee973ce`, `task-breakdown-agent` `e6952f20f368735a52068f485c63d615eba9345cc4d8331dbd4ac3067cc7d16f`; stream SHA-256 `74d0985c0399ec427802f8b25743c9d45146cc4ae1d04b30e4f0ce2c08cf7ad1` | true | - |
| E12 | AC-0076 | W75 | observation | Same session, 2026-12-15T11:20:34Z-11:20:48Z | Antigravity CLI 1.5.30 `agy -p --output-format stream-json --print-timeout 240s`, default mode | one selection ("plan the approved Spec into exact files and checks"), one near-miss non-selection ("split this Plan into Task records") | - | NOT_RUN | Both prompts exited 3 before any model turn with `RESOURCE_EXHAUSTED (code 429): Individual quota reached` at 2026-12-15T11:20:34Z (`agy usage`: Gemini and Claude/GPT weekly limits 0%, resets 2026-12-18T09:56:55Z and 2026-12-20T07:54:22Z); no selection was observed | true | - |
| E13 | AC-0076 | W75 | automated | `git archive HEAD` copy of worktree `fix/antigravity-path-key` at `a02333b62` (`main` `29ee1e81d` merged, holding the A07 change `2961fef57`), 2026-12-15; the class is in `tests/validation/test_agent_governance_ci_routing.py`; re-runs E01's command; resolves E01 | unittest, repository `.venv` Python 3.12.3 | `AgentGovernanceStructuralBoundaryTests` on a `git archive HEAD` copy | 0 | PASS | GREEN: 5 tests OK, including the near-miss and missing-script tests whose RED E01 recorded; the copy was deleted afterwards | true | E01 |
| E14 | AC-0076 | W75 | observation | Codex session, owner approval of 2026-12-15 ("codex 진행"), disposable detached worktree from `main` `29ee1e81d`, 2026-12-15T11:47:06Z-11:48:05Z | Codex CLI 0.177.4 `codex exec -m gpt-5.6-terra -s read-only --json`, ChatGPT login | `.agents/skills` discovery of the changed skills | 0 | FAIL | Thread `01a27987-1abc-7873-8a88-aed3606581d1`, no tool call: Codex reported `Exceeded skills context budget. All skill descriptions were removed and 35 additional skills were not included in the model-visible skills list.`, and the 36 skills the model listed (system, plugin and app skills) named none of the eight skills `2961fef57` changed nor any other `.agents/skills` skill. A second run with `--ignore-user-config` (thread `01a27987-d2ff-7432-9430-1868262f53d2`) also exceeded the budget (26 skills dropped) and named none. The budget is spent by the account's user-level, plugin and app skills; this run cannot show whether the repository skills would be discovered within budget. Stream SHA-256 `a1803499ea6f381dda9eca2a93925c0c8c69f374a44561f52056577d0a2d8d29` and `c59ceba0a1468115efa43972d0b64eae39dde43bdad89e887a2a19686e42de76`; the captures and the worktree were deleted after hashing | true | - |
| E15 | AC-0076 | W75 | observation | Codex session, owner approval of 2026-12-15 ("codex 진행"), disposable detached worktree from `main` `5b5ed48cf` (`.agents/skills/*/SKILL.md` list SHA-256 `2223d244bce62b34158583a7ce04dfca48f28b357eb1e24c3d85368c5d553413`, as in E11), 2026-12-15T12:29:28Z-12:38:59Z; user-level skill sources excluded by running with a temporary empty `HOME` and `CODEX_HOME` that held only a symlink to the existing login file, so no `~/.agents/skills`, user, plugin or app skill loaded; the user's real configuration was not changed; re-runs E10's and E14's command; resolves E10 and E14 | Codex CLI 0.177.4 `codex exec -m gpt-5.6-terra -s read-only --ephemeral --disable apps --json`, ChatGPT login, plus `codex debug prompt-input` | `.agents/skills` discovery of the changed skills | 0 | PASS | No tool call in any run, no skills budget warning. A plain listing (thread `01a279ad-e3b8-7ab3-acf8-f7fbff079eec`, and `01a279ae-4fe7-7321-9773-4a6d20f1c7fc` with the project trusted in the temporary home) and `debug prompt-input` show only the four built-in `.system` skills: every repository skill sets `policy.allow_implicit_invocation: false` in `agents/openai.yaml` ([Codex adapter](../../../../.codex/provider.md)), which keeps it out of the model-visible implicit list by design, so E14's missing names were this policy, not only the budget. A dummy-repository control in the same temporary home listed a skill without that file and did not list the 24 repository skill folders, with their `openai.yaml`, once copied in. Explicit `$<skill_id>` mentions then loaded the skills: thread `01a279b5-97d8-73a0-9bf3-36e9d442cbe2` reported all eight skills `2961fef57` changed with their worktree `.agents/skills/<skill_id>/SKILL.md` path and current metadata version (`compose-stack-agent` 1.4.0, `docker-compose-patterns` 1.4.0, `execution-plan-agent` 1.6.0, `infra-validate` 1.8.0, `knowledge-map-agent` 2.3.0, `ops-runbook-agent` 1.5.0, `stateful-recovery-contract-review` 1.4.0, `workspace-audit-revalidation` 1.4.0; all match the files), and thread `01a279b6-22cf-7741-a37d-b2d52bde4ba4` reported all 24 canonical skills at their `.agents/skills` paths, none `NOT PROVIDED`. The account's user-level, plugin and app skills are an environment condition outside the repository; with them loaded the budget overflow of E14 still applies. Stream SHA-256 `55ac9dc6c98d6fd0f32cabbff44c04852b0167af77385ae21169119d59d08657`, `78573c78e62f66eefb87cd3aedcf73a14c4d1644fb3116c8389dd3c15a96a407`, `e7d8082180f8f2fdad14d2fa1f9f77fc1eba9e5b631a31fbdcd1913750248274`, `e9b74e00d8aafc090026c885f5201f5a248bdd8f5c83ae4fe28e6a4a51f3fd2e`; the captures, temporary home and worktree were deleted after hashing | true | E10,E14 |

##### Resolution Links

None.

#### Acceptance Decision

##### Criterion Decisions

| Criterion | Intent | Acceptance | Evidence | Decision | Accepted By | Current Owner | Reassigned To |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AC-0076 | accept | not-required | E02,E03,E04,E05,E06,E07,E08,E11,E13,E15 | #owner-decision-2026-12-16 | @buenhyden | @buenhyden | - |

##### Remaining Conditions

- 2026-12-16: AC-0076 is `not-required` under the owner's D1 A requirement change, with no Antigravity coverage (#owner-decision-2026-12-16). The Antigravity observation is a follow-up obligation in the provider capability matrix; the items below are kept as written.

- Owner-run Antigravity skill discovery and selection (E09, with the quota-blocked attempt E12). Deferred by the owner on 2026-12-16 (`DEFERRED (quota exhausted)`); resumes after the quota reset at 2026-12-18T09:56:55Z (Gemini) or 2026-12-20T07:54:22Z (Claude and GPT). Owner: `@buenhyden`. Codex discovery (E10), which failed on 2026-12-15 (E14), passed the same day with user-level skill sources excluded and explicit invocation (E15), which resolves E10 and E14.
- Owner accepted on 2026-12-15 ("b5 수용") subject to TSK-0066 E09 and E12 (Antigravity selection and near miss, `NOT_RUN`) and E10 with E14 (Codex discovery, `NOT_RUN` and FAIL); E10 and E14 are resolved by E15, and E09 and E12 remain; recorded as pending because an accepted criterion requires PASS evidence and no unresolved required observation (SDLC).

#### Handoff

##### Promotion Receipt

None: no runtime state changed.

##### Next Owner

Owner observation of E09 after the Antigravity quota reset (deferred 2026-12-16; E10 is resolved by E15), then acceptance of AC-0076. Pending for A08: the nineteen skill descriptions without a near miss, if a later trigger change touches them.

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
