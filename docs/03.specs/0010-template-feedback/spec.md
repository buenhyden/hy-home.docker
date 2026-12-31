---
title: "Template Feedback"
version: 0.1.1
type: sdlc/spec
status: approved
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: specs
artifact_id: "SPEC-0010"
parent_ids:
- "REQ-0015"
created: "2026-12-31"
---

# Template Feedback

## Overview

### Goal

This repository shares its document and agent structure with a template. What it improves
there is lost to the next project unless it goes back. The new skill `template-feedback` finds
such changes once a week while the owner has it switched on, and registers each cause in the
template's repository.

The skill is one canonical skill under `.agents/`, in support of
[REQ-0015](../../01.requirements/0015-agent-governance-standardization.md) FR-0004, and its
permissions stay within NFR-0011. No requirement asks for the weekly report itself. The
owner's request of 2026-12-31 is its source.

#### Design

None: this was built before the Design answer existed; it adds one skill of an
existing kind.

### Consumers

- @buenhyden, who switches the reports and approves each text.
- The agent that runs the skill, and the session start that names a due report.
- The template's repository, which receives the issues.

## Scope

### In Scope

1. The skill `template-feedback` with its script, form, example, project reference and tests,
   in its own folder.
2. The smallest wiring outside that folder: the role, the Provider Registry and generated
   adapters, one session-start line, one CI leaf, one ignored local note, and the
   `examples/` folder as a skill resource.

| Property | Definition |
| --- | --- |
| Scope | `agentic` |
| Owner role | [`skill-creator`](../../../.agents/roles/skill-creator.md) |
| Permission profile | `workspace-write`, from the role. The skill grants no tool, path or approval |
| Work profile | `complex-implementation`, from the role |
| Invocation | Explicit |

### Out of Scope

- Sending without approval. The script sends nothing.
- A scheduler, a second computer or a linked worktree that reports.
- Judging or resolving issues in the template.
- Defects of this repository's own services and code.
- Any copy of the template's files, release notes, issue texts or issue numbers into this
  repository.

## Behavior Contract

### Inputs and Outputs

The switch and the day of the last report live in `.agents/config/template-feedback.json`. Git
ignores it, and only server A holds it. Only the owner's command switches it on or off.
Switching on permits the reminder and the comparison only.

At session start, a report that is 7 days old or more adds one line. The call waits at most
5 seconds.

A report lists the changes to shared files since the last one, compares each candidate with
the newest release of the template and its issues, and writes one issue for each cause. The
owner approves the repository and each finished text in the session before it is sent.
`record` then notes the day, also when nothing was found.

The [skill](../../../.agents/skills/template-feedback/SKILL.md) and its
[project reference](../../../.agents/skills/template-feedback/references/project.md) own the
procedure.

#### Handoff

The agent tells the owner the numbers of the issues, what was left out and why, and what was
not checked. The template decides about each issue.

#### Fixtures

The tests build temporary Git repositories with synthetic notes and history. They use no
network and no real template.

### Failure Behavior

- Switched off or not decided, the session start says nothing. Not decided in a repository
  that was made from a template, it may ask once; this repository was not.
- A missing script, a broken or hostile note or a Git call that hangs stays silent and never
  stops a session.
- Without the right to register, the agent gives the text to the owner and uses no other
  account or way.
- The agent stops before a text that holds a secret, personal data, an internal address or
  project code.
- When the history is cut off or the template cannot be read, it says what is missing and
  does not note the day.

## Acceptance Criteria

### Criteria

- **AC-0001**: While the reports are off or not decided, the session start says nothing; a
  due report adds one line; a broken state never stops a session.
- **AC-0002**: Only the commands `on` and `off` change the switch, and the note is never tracked. That
  only the owner has them run is a rule of the procedure; the script cannot tell who runs it.
- **AC-0003**: The first report was made with the owner's approval of each text, or found
  nothing.

### Verification Strategy

| Check ID | Guarantee | Input | Trust Boundary | Required When | Evidence |
| --- | --- | --- | --- | --- | --- |
| CHK-0001 | Switch, due day, list and failure cases of the script | The skill's tests on temporary repositories | No real template | The skill changes | Test result |
| CHK-0002 | One line at session start, silence on a broken note or a missing script | The session-start test | No native provider delivery | The hook changes | Test result |
| CHK-0003 | The note is ignored and allowed; the skill's folders are closed | Allow-list tests and the governance contract | Tracked files only | The contract or ignore rules change | Test result |
| CHK-0004 | A real report with approved texts | One run with the owner | One computer, one day | After the merge | Observation row |
