# Template Feedback of This Project

## Purpose

Step 1 of [Template Feedback](../SKILL.md) sends the reader here for what is special about
this repository; the Skill itself is the same everywhere. Where this file and the Skill
differ on how this repository keeps the note, on approval or on what may be written
where, this file applies.

## Reference

| Question | Answer |
| --- | --- |
| Relation to the template | Not made with it (no `.project-template.json`). It shares document and agent structure with it: `.agents/`, `.claude/`, `.codex/`, `.github/`, `scripts/`, `docs/00.workspace/` and `docs/99.templates/` |
| Where to look | The files that `feedback` lists: those below the folders named in the row above and the root `AGENTS.md` and `CLAUDE.md`. It leaves out `.agents/config/` and `docs/99.templates/registry.json`; read their changes with `git log`. Files that the renderer writes under `.claude/`, `.codex/` and `.agents/agents/` only repeat their source |
| Where the evidence lies | The Stage 03 Tasks, the pull requests and the [harness maintenance guide](../../../../docs/00.workspace/06.maintenance/0001-harness-maintenance.md) |
| What this project meets first | Long-running servers and their operation, bash and Python checks on Linux, large document corpora, several agent sessions on one host, and public content |
| What to leave out | Its services, its networks and its Korean headings, and every other choice of this project alone |
| Public or private | Public. No issue may hold the name or address of a private repository, a document or sheet ID, an account or the text of an issue |
| Delivery of the note and the test | The note is not committed; see below. A change of the Skill is delivered by a pull request. Test: `python3 -B .agents/skills/template-feedback/scripts/test_template_feedback.py` |

### Approval

Switching on permits the reminder and the comparison only. Before each `gh issue create`
or comment, show the user the repository and the finished texts, and register only what
they approve in that session
([remote issues](../../../../docs/00.workspace/03.process/0005-github-governance.md)).

### Nothing crosses from the template

What was read in the template, such as files, release notes, issue texts and issue numbers,
goes into no commit, pull request, Task or issue of this repository. Tell the user the
numbers in the session.

The approval boundaries ask for evidence in the current Task. Record there, without a
number or text: the day, the user's approval, "the template's repository" as the target, how
many issues were registered, and that closing the issue undoes it. When no Task is open, ask
the user where to keep it before the first issue is sent.

### The note stays on one computer

- `.agents/config/template-feedback.json` is a local note that `.gitignore` excludes. This
  replaces every "commit" and "merge" of the note in the Skill, and its step 3: run
  `feedback` in the main checkout on an up-to-date `main`, with no branch for the note.
  `record` notes the commit that is checked out at that moment, so do not pull or switch
  that checkout between `feedback` and `record`; if it moved, run `feedback` again first.
- One computer, server A, reports. A linked worktree or another computer has no note, so
  its session start says nothing, and nothing there switches the reports on.
- The user switches them on with `on --unnamed`, which keeps the name out of the note and
  of every session start. The user names the template when a report is due.

## Related Documents

- [Template Feedback](../SKILL.md)
- [Approval Boundaries](../../../../docs/00.workspace/04.quality/0001-approval-boundaries.md)
- [GitHub Governance](../../../../docs/00.workspace/03.process/0005-github-governance.md)
- [Harness Maintenance](../../../../docs/00.workspace/06.maintenance/0001-harness-maintenance.md)
