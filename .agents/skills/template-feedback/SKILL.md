---
name: "template-feedback"
description: "Register what this repository had to improve in the files of its template as issues of the template's repository, once a week and only while the user has it switched on. Use this Skill when the session start says that a week passed without a report, when the user asks to report, send or collect improvements for the template, or when they want these reports on, off or explained."
metadata:
  title: "Template Feedback"
  version: "1.0.5"
  type: "governance/skill"
  status: "active"
  owner: "@buenhyden"
  updated: "2026-12-31"
  function_id: "template-feedback"
  scope: "agentic"
  owner_agent: "skill-creator"
---

# Template Feedback

## Trigger

### When to Use

What a project corrects in what it took from its template is lost to the next project
unless it goes back. Each week, while the reports are on, this Skill finds such
corrections, compares them with the newest template, and registers each cause as an issue
there. Also use it when the user wants the reports switched on or off, or one now.

The text of this file, the scripts, the form and the example are the same in every
repository; only the keys at the top follow the form of each repository. What
is special about this one stands in [this project](./references/project.md) alone, so
that a newer edition of the Skill can replace the rest.

### When Not to Use

- The template's own repository does not report to itself; there the script says so.
- To judge and resolve the issues that arrived is work of the template, not of this
  Skill.
- A defect of this project's own code belongs to this project.

## Procedure

### Steps

`feedback` below means `python3 -B` and the path of this Skill's
[script](./scripts/template-feedback.py). It sends nothing.

1. Run `feedback`. Its first line says whether the reports are on, off or not decided.
   Off: stop, and say so if the user asked. Otherwise read
   [this project](./references/project.md), which also links the policies of this
   repository on approvals and data, and fill in what is still open, with the user where
   only they know it. Not decided: ask the user once, and name the repository the reports would go to;
   `gh api repos/{owner}/{repo} -q .template_repository.full_name` tells it for a project
   made with GitHub's template button, otherwise the user does.
2. Only the user switches: `feedback on --repository <owner/name>` or `feedback off`. On
   means that they agree to a report every week. In a public repository the file would
   show the name of a private template; ask about that, and use `on --unnamed` to leave
   it out. The user then names the template when a report is due. Commit and merge the
   note of `off` too, and stop; otherwise every other clone asks again.
   The first report covers the time since the project was made from the template. A
   repository that was not made from it starts with the day of the decision, so its first
   list is empty: look once through its history for what it corrected before.
3. Work on a new branch from the newest default branch and stay on its commit until step
   7, because the note names it and a commit that a squash replaces cannot be found again.
   Run `feedback` again there, so that the list reaches the commit that the note will
   name; a merge commit itself is not listed. When this second answer is off, stop; the
   first may have come from an old branch.
4. Read the changes that the command lists, and add what the sessions and Tasks since
   the last report show, in the places that the project's reference names. Leave out what
   only this project needs.
5. Compare each candidate with the newest release of the template, and search its open
   and closed issues. Keep what still holds and is not there. Where an issue has it
   already, add only new evidence to it.
6. Write one issue for each cause in the [form](./assets/issue.md); the
   [example](./examples/issue.md) shows how much is enough; the first line is the title
   and the rest the body. Look first whether the template is public. Read the text again before
   `gh issue create`, because GitHub keeps the history of an edited issue. Where this
   repository asks for the user's approval of each issue, show the text first and
   register only what is approved; switched on then means only that the week is watched.
7. Run `feedback record`, also when nothing was found; only this moves the day. Commit the
   note, merge it as this repository merges every change, and tell the
   user the numbers of the issues or that there were none.

#### Inputs

- The record `template-feedback.json` in `.agents/config/`: whether it is on, the template, the
  day and the commit of the last report. The file is only a note of the user's answer:
  compare its name with the template before each report, and ask again when it changed.
- The right to register: a person whom the template's owner admitted, or a key that the
  owner issued. Such a key can write the issues of the template's repository and nothing
  else, lies outside every repository, and is never shown.

#### Related Documents

- [This project](./references/project.md)

### Failure Handling

- STOP without the right to register: give the text to the user, and use no other
  account or way.
- STOP before a text that holds a secret, personal data, an internal address or the code
  of the project; from a private project also its name, its commit subjects, branch names
  and links. Describe the case in general words instead.
- When the history is cut off, the template cannot be read, or a search or registration
  fails, say what is missing and do not run `feedback record`; the next session reminds
  again.
- Ask the user when it is not clear whether a text may leave the project.

## Outputs

### Artifacts

Issues in the template's repository, one for each cause, and the noted day.

### Handoff

Tell the user the numbers of the issues, what was left out and why, and what was not
checked. The template decides about each issue.

## Verification

### Checks

- `feedback` lists nothing that was reported, and its record names
  today.
- Every new issue can be read without this repository.
- After a change of the script, its [test](./scripts/test_template_feedback.py) passes.

### Limits

The list shows changes of files, not why they were made, and nothing that was committed
together with the note. It cannot tell a taste from a defect; the comparison with the
newest release does.
