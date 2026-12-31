#!/usr/bin/env python3
"""Tell a project when, and from which changes, to report improvements of its template.

A project made from this template corrects some files that it received. Those changes
show what the template should do better. `on` and `off` keep the user's decision. While
it is on, `notice` prints one line when a week has passed since the last report; the
Skill template-feedback then reads `status`, writes the issues and notes the day with
`record`. This script sends nothing. A repository that was not made from the template
hears nothing until its user switches it on.
"""

import argparse
import io
import json
import os
import re
import subprocess
import sys
from datetime import UTC, date, datetime
from pathlib import Path

MODE = ".project-template.json"
RECORD = ".agents/config/template-feedback.json"
SKILL = ".agents/skills/template-feedback/SKILL.md"
DAYS = 7
WAIT = 5  # seconds that a session start may wait for Git
# Every project fills these; a change there says nothing about the template.
FILLED = re.compile(
    r"docs/(?:0[1-5]|90|98)\.|docs/99\.templates/registry\.json$|(?:README|CHANGELOG)\.md$"
    r"|\.agents/config/|\.project-template\.json$"
)


# What a repository that was not made from the template can have in common with it.
SHARED = re.compile(
    r"(?:\.agents|\.claude|\.codex|\.github|scripts|docs/00\.workspace|docs/99\.templates)/"
    r"|(?:AGENTS|CLAUDE)\.md$"
)
# The record is read at every session start, so nothing but a name may stand in it.
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.{1,2}$)[A-Za-z0-9._-]{1,100}")


def git(root: Path, *args: str, wait: int | None = None) -> str:
    command = ("git", "-c", "core.quotePath=false", "-C", str(root), *args)
    own = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    own["GIT_NO_LAZY_FETCH"] = "1"  # a partial clone would ask its remote
    return subprocess.run(
        command,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=True,
        env=own,
        timeout=wait,
    ).stdout


def git_fails(root: Path, *args: str) -> bool:
    try:
        git(root, *args)
    except subprocess.CalledProcessError:
        return True
    return False


def mode(root: Path) -> str | None:
    """What the repository says it is: "template", "derived", or nothing known."""
    try:
        return json.loads((root / MODE).read_text("utf-8"))["workspace_mode"]
    except OSError, ValueError, KeyError, TypeError, RecursionError:
        return None


def started(root: Path, wait: int | None = None) -> tuple[str, date] | None:
    """The commit that made a project of the template; None in any other repository."""
    if mode(root) != "derived":
        return None
    search = ("log", "--format=%H %cs", "-S", '"derived"', "--", MODE)
    log = git(root, *search, wait=wait).split()
    return (log[-2], date.fromisoformat(log[-1])) if log else None


def recorded(root: Path) -> tuple[str | None, date, str, bool] | None:
    """The template ("": not named), the day, the last commit and whether it is on.

    The first edition wrote a refusal as a repository of null.
    """
    try:
        record = json.loads((root / RECORD).read_text("utf-8"))
        name = record["repository"]
        commit = record.get("commit_id") or record["commit"]
        day = date.fromisoformat(record["reported"])
        if name not in (None, "") and not NAME.fullmatch(name):
            return None
        if day > datetime.now(UTC).date() or not re.fullmatch(
            r"[0-9a-f]{40,64}", commit
        ):
            return None
        on = record.get("enabled", bool(name)) is True
        return name, day, commit, on
    except OSError, ValueError, KeyError, TypeError, RecursionError:
        return None


def notice(root: Path) -> str:
    record = recorded(root)
    start = None if record else started(root, WAIT)
    since = record[1] if record else start[1] if start else None
    if since is None or mode(root) == "template" or (record and not record[3]):
        return ""
    passed = (datetime.now(UTC).date() - since).days
    if passed < DAYS:
        return ""
    owner = (record and record[0]) or "the template"
    do = (
        f"report improvements to {owner}"
        if record
        else "ask the user once whether to switch on weekly reports to the template"
    )
    place = SKILL if (root / SKILL).is_file() else f"{SKILL} of {owner}"
    script = Path(__file__).resolve()
    if script.is_relative_to(root.resolve()):
        script = script.relative_to(root.resolve())
    return (
        f"Template feedback: {passed} days without a report; {do} with the Skill "
        f"template-feedback (`python3 -B {script.as_posix()}`; {place})"
    )


def whole(root: Path) -> None:
    if git(root, "rev-parse", "--is-shallow-repository").strip() == "true":
        raise ValueError("the history is cut off; run: git fetch --unshallow")
    if not git_fails(
        root, "config", "--get-regexp", r"^remote\..*\.partialclonefilter$"
    ):
        raise ValueError("this clone leaves out old files; use one without --filter")


def status(root: Path) -> str:
    record = recorded(root)
    if mode(root) == "template":
        return "This is the template."
    if record and not record[3]:
        return "Switched off. Nothing is reported."
    whole(root)
    start = started(root)
    if start is None and record is None:
        if mode(root) == "derived":
            return "This project was made from the template, but that is not committed."
        return (
            "Not made from the template as far as the history shows. When the user wants "
            "weekly reports: on --repository <owner/name>, or on --unnamed"
        )
    known = record and not git_fails(root, "cat-file", "-e", f"{record[2]}^{{commit}}")
    new = set(git(root, "rev-list", f"{record[2]}..HEAD").split()) if known else None
    if start:
        day = record[1] if known else start[1]
        head, span = (
            f"Changes to files of the template since {day}:",
            [f"{start[0]}..HEAD"],
        )
        ours = set(git(root, "ls-tree", "-r", "--name-only", start[0]).split("\n"))
    else:
        assert record
        head = f"Changes to what may be shared with the template since {record[1]}:"
        span = [f"{record[2]}..HEAD"] if known else [f"--since={record[1]}T00:00:00Z"]
        ours = set()
    if record and not known:
        gap = "" if start else " (older commits that were merged later may be missing)"
        head = f"The reported commit is not in this clone{gap}. {head}"
    if not record:
        head = f"Not decided yet; the user says on or off. {head}"
    else:
        head = f"Switched on. {head}"
    form = "--format=%x00%H%n%h %cs %s"
    log = git(
        root, "log", "--reverse", "--no-merges", "-M", "--name-status", form, *span
    )
    lines = [head]
    for entry in filter(None, log.split("\0")):
        commit, subject, *changes = entry.split("\n")
        own = []
        for change in filter(None, changes):
            _, name, *moved = change.split("\t")
            if name in ours or (start is None and SHARED.match(name)):
                ours.update(moved)  # a file of the template under its new name
                own += [] if FILLED.match(name) else [moved[0] if moved else name]
        if own and (new is None or commit in new):
            lines += [subject, *(f"  {name}" for name in own)]
    return "\n".join(lines) if lines[1:] else head + " none"


def write(root: Path, command: str, name: str | None) -> None:
    """Keep the user's decision (`on`, `off`) or the day of a report (`record`)."""
    if mode(root) == "template":
        raise ValueError("the template does not report to itself")
    path, old = root / RECORD, recorded(root)
    if path.resolve() != root.resolve() / RECORD:
        raise ValueError(f"{RECORD} leads through a link")
    if command == "on" and name is None and not (old and old[0]):
        raise ValueError("on needs --repository owner/name or --unnamed")
    if command == "record" and not (old and old[3]):
        raise ValueError("it is not switched on; only the user does that")
    commit, day = git(root, "rev-parse", "HEAD").strip(), datetime.now(UTC).date()
    if command != "record":
        # A decision reports nothing: what changed since the start is still to come.
        if old and old[0] is not None:
            commit, day = old[2], old[1]
        else:
            whole(root)  # its first commit would pass for the start of the project
            commit, day = started(root) or (commit, day)
    data = {
        "schema_version": 1,
        "enabled": command != "off",
        "repository": name if name is not None else (old and old[0]) or "",
        "reported": day.isoformat(),
        "commit_id": commit,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = ("status", "notice", "on", "off", "record")
    parser.add_argument("command", nargs="?", default="status", choices=commands)
    # The Skill may lie anywhere in its repository.
    above = Path(__file__).resolve().parents
    top = next((p for p in above if (p / ".git").exists()), Path.cwd())
    parser.add_argument("--root", type=Path, default=top)
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--repository", help="on: owner/name of the template")
    where.add_argument(
        "--unnamed", action="store_true", help="on: keep the name out of the file"
    )
    args = parser.parse_args(argv)
    if args.command in ("on", "off", "record"):
        name = "" if args.unnamed else args.repository
        if name is not None and args.command != "on":
            parser.error("only on takes a repository")
        if name and not NAME.fullmatch(name):
            parser.error("--repository is owner/name")
        try:
            write(args.root, args.command, name)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            parser.error(str(error))
        return 0
    try:
        said = notice(args.root) if args.command == "notice" else status(args.root)
    except (
        OSError,
        ValueError,
        AttributeError,
        subprocess.SubprocessError,
    ) as error:
        if args.command == "notice":
            return 0  # a session starts all the same
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    if said:
        if isinstance(sys.stdout, io.TextIOWrapper):  # Windows may use a code page
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print("".join(c if c.isprintable() or c == "\n" else "?" for c in said))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
