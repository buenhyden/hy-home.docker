---
name: "docs-upkeep"
description: "Survey the documents of a repository against its code and against each other, then correct, complete, split, merge or retire them. Use this Skill whenever the user asks to review, clean up, update, shorten or reorganise documents or a docs, wiki or vault folder; when documents may be bloated, outdated, thin, duplicated, contradictory or behind the implementation; after a larger change, release or migration; or when somebody followed a document and got stuck, even if they name only one file."
metadata:
  title: "Docs Upkeep"
  version: "1.0.1"
  type: "governance/skill"
  status: "draft"
  owner: "@buenhyden"
  updated: "2027-01-02"
  function_id: "docs-upkeep"
  scope: "docs"
  owner_agent: "doc-writer"
---

# Docs Upkeep

## Trigger

### When to Use

A document is worth keeping while somebody can act on it and be right. This Skill finds
the ones that fail that, decides what each needs, and does it, so that every fact stands
in one place and matches what the repository does today.

This file, the script, the kinds, the form and the example are the same in every
repository (also referred to as `doc-hygiene-auditor` in multi-repository harness
specifications). What is special about this one stands in
[this project](./references/project.md) alone.

### When Not to Use

- One known sentence is wrong: correct it as an ordinary change.
- The code is wrong and the document right: that is a defect of the code. Say so.
- Which rules, roles or permissions should hold is a decision; this Skill only shows that
  two texts disagree.

## Procedure

### Steps

1. Read [this project](./references/project.md): where the documents are, which are
   records or forms, where each text ships to, who owns what, and the checks. Where a
   row is empty, fill it in from the repository now, and ask the user only for what it
   does not show; the next use starts from it.
2. Run the survey that the reference names, or [`scripts/docs-survey.py`](./scripts/docs-survey.py) `.` on the first use; it
   reads and never writes. A sign tells where to look, not what is wrong, and the worst
   errors have none. Look at open branches and pull requests too: one may hold the
   correction.
3. Choose what to read, and say what you leave out. Start with the entry points, then
   the procedures that somebody follows under pressure, then what has signs, then what
   the last large change touched. In a large repository take one area at a time; a full
   reading of a part is worth more than a glance at everything.
4. Read each chosen document whole, beside the code, settings and commands that it
   describes, and go through the [kinds of problems](./references/kinds.md). Take each
   statement as a claim: find the line that makes it true, and note `file:line` on both
   sides. **Try what a procedure tells**, because reading finds only half of what fails:
   run what reads only this repository, and run what changes files on a made-up case in a
   scratch copy, when it touches nothing outside that copy; see that it reports the bad
   case, not only that it ends well. A copy protects only its own files. So read the
   source first, and without the user's word do not run what reaches containers,
   services, scheduled jobs, the home folder, global settings, another path, a network,
   a server or real data, what needs more rights, or what may print a secret, such as
   the environment or the settings of a container. Say what was not tried. Check that the command, input or file exists in the place
   where the reader runs it: the released copy, a new project or a server may not have
   it. Where two texts disagree, the repository decides about what is, and the owner of
   the rule about what should be.
5. Give every document one decision, and every fact one home. Prefer the smallest that
   solves it, and removing over adding.

   | Decision | When | How |
   | --- | --- | --- |
   | Keep | It is right and used | Nothing. A sign alone is no reason to touch it |
   | Correct | A statement is wrong or old | Write what is true now, without telling what was |
   | Complete | A reader cannot finish the task | Add the missing step, condition, owner or result, taken from the code |
   | Shorten | The reader pays for text that decides nothing | Cut repetition, history and what the code says better |
   | Split | Two readers or two purposes share it | One document for each, and a link |
   | Merge | Two documents own one fact | The owner keeps it, the other links to it |
   | Move | It stands where nobody looks | Its place by the rules of this repository |
   | Retire | Nobody acts on it, or its subject is gone | Move what still holds first, then remove it and its links |

6. Settle where each one is solved. **Here**: everything that belongs to this
   repository, and also a text of the template that misleads somebody here today. **In
   the template**: the cause lies in a file, form, rule or check that came from it, so
   the next project meets it too. Many are both: correct it here and hand the cause
   over. Compare with the newest template first; it may be corrected there already.
7. Show the user the [report](./assets/report.md) in their language; the
   [example](./examples/report.md) shows how much is enough. When they asked for a
   review only, stop here. When they asked for the corrections too, go on with Correct
   and Complete where the text only comes to match the repository, and with Shorten where
   no rule, duty or reason is cut. Ask, once for all and with the list, about the rest:
   Split, Merge, Move and Retire, any change of what a rule or a duty means, and the
   choice between two rules.
8. Do it the way this repository delivers such a change; where a changed command or duty
   asks for a plan or a record first, open that before the edit. Work on a new branch
   from the newest default branch, in small changes that a reader can check in one
   sitting, one subject each, the owner of a fact first, then the texts that link to it.
   Follow the forms and the versioning of this repository, and change a generated text
   at its source. After a move or removal, correct every link, index and check that
   named it. When nothing may be committed, leave the edits in the tree and say so.
9. Let somebody who did not write it compare the changed statements with the code, and
   follow a changed procedure from its first step to the last. A check of names and
   links does not see a wrong sentence or a wrong arrow.
10. For each kind that came up more than twice, name the one thing that would have
    stopped it: a check, a generated table, a link instead of a copy, a line in the
    review list. Propose it; add it when the user agrees.
11. Hand over what the template should solve, with the Skill that this project's
    reference names: one issue for each cause, in general words, with the evidence that
    a reader without this repository can follow. Do it now rather than at the next
    weekly report, because the evidence is at hand, and show the user the text first,
    unless their answer about the reports covers this one. Where the reports are off or not
    decided, or no such Skill is here, give the user the finished text instead.

#### Inputs

- Python 3.12 or newer and Git with its whole history, for the survey. Without them use
  `git log` and a search for the same signs.
- The policies of this repository on approval, review and the life of documents.

#### Related Documents

- [This project](./references/project.md)
- [Kinds of problems](./references/kinds.md)

### Failure Handling

- STOP before changing a record: a finished work item, an incident, a changelog or an
  archived text says what was true then; the reference names those of this repository,
  and whether decisions are among them. Correct the current text instead.
- STOP before removing a text whose meaning you have not placed; compare the old one
  with its new home a last time just before.
- When neither the code nor an owner settles which of two texts is right, change none
  and ask.
- A secret or a private address in a text: do not repeat it anywhere. Tell the user, who
  decides about the history too.

## Outputs

### Artifacts

The table of decisions, and the changes that were agreed, in the way this repository
delivers changes.

### Handoff

Say what was read and what was not, how many documents got each decision, what is merged
and what waits, which questions are open, what went to the template and under which
number, and what would keep the problems away.

## Verification

### Checks

- After the commit, the survey of the changed documents shows no new sign, and each one
  that remains has a reason.
- Every command that a changed text names was tried, or the report says that it was not.
- No link, index or check names a document that is gone.
- The checks of this repository pass.
- After a change of the survey script, `tests/lib/harness/test_harness_standards.py` passes.

### Limits

The survey sees names, dates and repeated text. It does not see a wrong sentence, a wrong
number or a missing subject; reading does. It knows what changed, not whether the change
mattered to the document.
