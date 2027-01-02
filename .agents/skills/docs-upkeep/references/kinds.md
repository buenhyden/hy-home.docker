# Kinds of Problems in Documents

## Purpose

Go through these while a document is open. The sign says how it is noticed, the question
decides whether it is a problem. The names in brackets are those of the survey.

## Reference

### What it says

| Kind | Sign | Question |
| --- | --- | --- |
| Behind the implementation | Files it names changed later [behind], or are gone [gone] | Does each path, command, option, default, number and version match the code today? |
| Missing the newest work | Folders with new code that no document names; the last merged changes | Which of them would a reader have to know, and which document should say it? |
| Missing setting | A setting that a program reads and no document names (its own list in the survey) | Can a reader start and run it with what is written? |
| Copied state | The state, number or date of another text, as of an incident or a work item | What does its owner say today? A link needs no upkeep |
| Against another document | The same subject in two places with other words | Which one owns the fact? Does the other link to it? |
| More than one source | The same paragraph or table twice [repeated]; a list copied from code | Can the copy become a link or a generated table? |
| Against a source outside | Versions, prices, support dates and links to the web | Does the maker still say so, and on what date was that seen? |
| Wrong grounds | A requirement, issue or decision is cited | Does the cited text really ask for this? A number that exists is not enough |
| Wrong picture | Diagrams, screenshots, sample output | Does each arrow, box and label exist in the code? |

### Whether it works

| Kind | Sign | Question |
| --- | --- | --- |
| Thin | Empty sections, open marks [open]; a purpose without content | What did the reader come for, and is it there? |
| Cannot be followed | A procedure, runbook, guide or policy | Follow it as somebody who knows nothing else: who does it, where, what must be true first, who approves, what remains after? Do two steps wait for each other? |
| Rule without effect | "Always", "never", "is checked" | What enforces it, and has that ever run? |
| Command that fails | Code blocks, options, inputs of a workflow | Does it run as written, with these names? Try it |
| Command that ends well and does not do it | A search, scan, check or backup | Does it report a made-up bad case, and restore a made-up loss? |
| Right command, wrong place | A step for a release, a new project, a server or another system | Is it there, and has the reader the right to run it? |

### How it is kept

| Kind | Sign | Question |
| --- | --- | --- |
| Bloated | Long [long]; loaded by every session; history, reasons and exceptions between the rules | What does the reader do differently because of this paragraph? |
| History in a current text | "Previously", "since", dates, numbers of finished work | Is it needed to act today? Otherwise the version history holds it |
| Rests on a record | A current text sends the reader to a finished work item for a rule or a step | Move what still holds into a current text |
| Words of the template | "This template", "reserved", folders and teams that are not here | Does it say something true about this repository? |
| Folder without its purpose | Requirements, designs and specs: one is missing where it was due, one holds everything, or finished work stays | Does each hold what it is for: what must be true, how something not yet built will be built, what one change does and proves? An empty one is right only when nothing was due there |
| Wrong state or owner | A draft that is in use, a design that is built, an owner that does not exist | What is its real state, and who answers for it? |
| Not found | No link [alone], a broken link [broken], an unusual place or name | How would the reader who needs it get here? |
| Many names for one thing | Glossary, headings, translated terms | Which name does the code or the glossary use? |
| Generated, then edited | A note of the generator, or a twin of a file | Is the source changed, not the result? |
| Not for this place | Secrets, personal data [address], internal addresses, names of private projects | May everybody who can read this repository read it? |
| Hard to read | Long sentences, unexplained terms, no order | Can the intended reader say after one reading what to do? |

## Related Documents

- [The Skill](../SKILL.md)
