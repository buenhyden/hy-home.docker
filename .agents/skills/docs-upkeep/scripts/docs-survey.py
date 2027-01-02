#!/usr/bin/env python3
"""Show where the documents of a repository may be wrong; it reads and never writes.

    python3 -B docs-survey.py docs --skip docs/98.archive      # signs, the worst first
    python3 -B docs-survey.py . --skip docs/98.archive         # the whole repository
    python3 -B docs-survey.py --file docs/guide.md             # everything about one

A sign is a question for a reader, not a finding: a long document can be right, and a
young one wrong. Only Git-tracked Markdown is read, and only names and dates of the rest.
"""

import argparse
import io
import os
import posixpath
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote

# scripts/ and tests/ trees whose contents its scans read (scripts/lib/test_impact.py).
SOURCE_TREES = ()

LONG, HEAVY, DENSE = 400, 30, 1200  # lines, KB, characters in one line of prose
DAY = 86_400
SAME = 200  # characters of a paragraph that stands in two documents
FENCE = re.compile(
    r"^[ \t>]*(`{3,}|~{3,}).*?^[ \t>]*\1[^\n]*$", re.MULTILINE | re.DOTALL
)
# Inline, by reference, and in HTML.
LINK = re.compile(
    r"(?<!\\)\]\(\s*<?([^)\s>]+)>?[^)\n]*\)"
    r"|^ {0,3}\[[^\]^\n][^\]\n]*\]:[ \t]*<?([^\s>]+)"
    r"|<(?:a|img)\s[^>\n]*?(?:href|src)=[\"']([^\"'\n]+)[\"']",
    re.MULTILINE,
)
WIKI = re.compile(r"\[\[([^\]|#]+)")
CODE = re.compile(r"`([^`\n]+)`")
PATH = re.compile(r"(?:[\w.@+-]+/)+[\w.@+-]*|[\w@+-][\w.@+-]*\.[a-z][a-z0-9]{0,5}")
OPEN = re.compile(r"\b(?:TODO|TBD|FIXME|XXX)\b|\{\{[^}\n]+\}\}|작성 예정|추후 작성")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*$", re.MULTILINE)
SHELL = re.compile(
    r"^(?:`{3,}|~{3,})(?:ba|z|power)?sh(?:ell|ession)?\b[^\n]*\n(.*?)^(?:`{3,}|~{3,})",
    re.MULTILINE | re.DOTALL,
)
# What tells who or where somebody is. No line that is printed holds the value.
ADDRESS = re.compile(
    r"\b(?:10\.\d+|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+\b"
    r"|\b[\w.+-]+@(?!example\.|users\.noreply\.)[\w-]+(?:\.[\w-]+)+\b"
    r"|(?:/home|/Users|C:\\Users)[/\\](?!user\b|you\b|runner\b)\w+"
)
# A setting that a program reads: `os.environ["X"]`, `process.env.X`, `${X:?}`, `$env:X`.
READS = re.compile(
    r"""(?:environ(?:\.get)?[\[(]\s*|getenv\(\s*|ENV[\[]\s*)["']([A-Z][A-Z0-9_]{3,})["']"""
    r"|(?:process\.env\.|import\.meta\.env\.|\$env:)([A-Z][A-Z0-9_]{3,})"
    r"|\$\{([A-Z][A-Z0-9_]{3,}):?\?"
)
CODE_FILE = re.compile(r"\.(?:py|[cm]?[jt]sx?|go|rs|rb|java|kt|sh|ps1|ya?ml|toml)$")
OUTSIDE = re.compile(
    r"(?:GITHUB|RUNNER|CI|GIT|XDG|NPM|PRE_COMMIT)(?:_|$)|(?:HOME|PATH|SHELL|USER|TMPDIR)$"
)
INDEX = ("readme", "index", "agents", "claude", "_index")


def git(root: Path, *args: str) -> str:
    own = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    own["GIT_NO_LAZY_FETCH"] = "1"
    command = ["git", "-c", "core.quotePath=false", "-C", str(root), *args]
    return subprocess.run(
        command,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=True,
        env=own,
    ).stdout


def uncommented(text: str) -> str:
    """The text without its comments; one that never ends hides nothing."""
    kept, at = [], 0
    while (start := text.find("<!--", at)) >= 0 and (
        end := text.find("-->", start)
    ) >= 0:
        kept.append(text[at:start])
        at = end + 3
    return "".join(kept) + text[at:]


def changes(root: Path) -> dict[str, list[int]]:
    """Per file, the seconds of the commits that changed it, the newest first."""
    times: dict[str, list[int]] = defaultdict(list)
    log = git(
        root,
        "log",
        "--no-merges",
        "--no-renames",
        "--name-only",
        "-z",
        "--format=%x01%ct",
    )
    for entry in log.split("\x01")[1:]:
        second, _, names = entry.partition("\0")
        for name in filter(None, (n.strip("\n") for n in names.split("\0"))):
            times[name].append(int(second))
    return times


def empty_sections(text: str) -> list[str]:
    """Headings with nothing below them, not even a deeper heading."""
    found = list(HEADING.finditer(text))
    empty = []
    for at, one in enumerate(found):
        later = found[at + 1] if at + 1 < len(found) else None
        body = text[one.end() : later.start() if later else len(text)]
        deeper = later and len(later[1]) > len(one[1])
        if not body.strip() and not deeper:
            empty.append(one[2])
    return empty


def _is_link(path: Path) -> bool:
    return os.path.islink(path) or path.is_junction()


def _safe_within_root(root: Path, name: str) -> Path | None:
    if not name or name.startswith("/") or "\x00" in name:
        return None
    norm = posixpath.normpath(name.replace("\\", "/"))
    if norm == ".." or norm.startswith("../"):
        return None
    resolved_root = root.resolve()
    cur = resolved_root
    if norm != ".":
        for part in norm.split("/"):
            cur = cur / part
            if _is_link(cur):
                return None
    try:
        resolved = cur.resolve()
    except OSError:
        return None
    if not resolved.is_relative_to(resolved_root):
        return None
    return resolved


class Survey:
    def __init__(self, root: Path, folders: list[str], skip: list[str]) -> None:
        self.root = root
        self.files = set(filter(None, git(root, "ls-files", "-z").split("\0")))
        self.folders = {str(p) for f in self.files for p in Path(f).parents}
        self.names = defaultdict(list)
        for name in self.files:
            self.names[posixpath.basename(name)].append(name)
        self.times = changes(root)
        inside = tuple("" if f in (".", "./") else f"{f.strip('/')}/" for f in folders)
        out = tuple(f"{s.strip('/')}/" for s in skip)
        every = sorted(f for f in self.files if f.lower().endswith((".md", ".mdx")))
        self.read = {n: self.text(n) for n in every if not (root / n).is_symlink()}
        self.docs = [n for n in self.read if (n + "/").startswith(inside)]
        self.docs = [n for n in self.docs if not (n + "/").startswith(out)]
        self.inbound: dict[str, set[str]] = defaultdict(set)
        self.broken: dict[str, list[str]] = defaultdict(list)
        for name in self.read:
            self.follow(name)
        self.shared = self.repeated()

    def text(self, name: str) -> str:
        path = _safe_within_root(self.root, name)
        return (
            path.read_text(encoding="utf-8", errors="replace")
            if path is not None and path.is_file()
            else ""
        )

    def plain(self, name: str) -> str:
        return uncommented(FENCE.sub("", self.read[name]))

    def exists(self, name: str) -> bool:
        if name in self.files or name in self.folders:
            return True
        path = _safe_within_root(self.root, name)
        return path is not None and path.exists()

    def follow(self, name: str) -> None:
        """Note what a document links to, and the links that lead nowhere."""
        for forms in LINK.findall(re.sub(r"`[^`\n]*`", "", self.plain(name))):
            link = "".join(forms)
            target = unquote(link.split("#")[0].split("?")[0])
            if not target or re.match(
                r"[a-z][a-z0-9+.-]*:|//|\{", target, re.IGNORECASE
            ):
                continue
            base = "" if target.startswith("/") else posixpath.dirname(name)
            found = posixpath.normpath(posixpath.join(base, target.lstrip("/")))
            if not self.exists(found):
                # A site may leave out the ending, or start at a folder of its own.
                if not target.startswith("/") and not self.exists(found + ".md"):
                    self.broken[name].append(target)
                continue
            for end in ("", "/README.md", "/index.md", "/_index.md"):
                self.inbound[posixpath.normpath(found + end)].add(name)
        for wiki in WIKI.findall(self.plain(name)):
            for found in self.names.get(posixpath.basename(wiki.strip()) + ".md", ()):
                self.inbound[found].add(name)

    def named(self, name: str) -> tuple[set[str], set[str]]:
        """The files a document names in code marks: those that exist and those that do not."""
        here, gone = set(), set()
        shell = [x for block in SHELL.findall(self.read[name]) for x in block.split()]
        for span in CODE.findall(self.plain(name)) + shell:
            for word in PATH.findall(span):
                word = word.rstrip(".")
                if re.search(r"[*<>{}$…]", span) or word.startswith(("http", "www.")):
                    continue
                options = (
                    word,
                    posixpath.normpath(posixpath.join(posixpath.dirname(name), word)),
                )
                hit = next(
                    (
                        o
                        for o in options
                        if o.rstrip("/") and self.exists(o.rstrip("/"))
                    ),
                    None,
                )
                if hit:
                    here.add(hit.rstrip("/"))
                elif "/" in word and word.split("/")[0] in {
                    f.split("/")[0] for f in self.files
                }:
                    gone.add(
                        word
                    )  # its first folder is here, so it means this repository
        return here, {word for word in gone if not self.ignored(word)}

    def ignored(self, name: str) -> bool:
        """A file that Git leaves out, as a local setting, is not missing."""
        own = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        own["GIT_NO_LAZY_FETCH"] = "1"
        command = [
            "git",
            "-c",
            "core.quotePath=false",
            "-C",
            str(self.root),
            "check-ignore",
            "-q",
            "--",
            name,
        ]
        return (
            subprocess.run(
                command, capture_output=True, env=own, check=False
            ).returncode
            == 0
        )

    def newer(self, name: str) -> list[tuple[int, str]]:
        """Named files that are no documents and changed after the document did."""
        last = max(self.times.get(name, [0]))
        commits = len({second for times in self.times.values() for second in times})
        found = []
        for other in self.named(name)[0]:
            times = self.times.get(other, [])
            # What changes with every tenth commit says nothing about this document.
            if (
                other in self.files
                and other not in self.read
                and len(times) * 10 < max(commits, 100)
            ):
                count = sum(second > last for second in times)
                found += [(count, other)] if count else []
        return sorted(found, reverse=True)

    def unsaid(self) -> list[str]:
        """Settings that a program reads and that no document or sample file names."""
        said = "\n".join(self.read.values())
        said += "\n".join(
            self.text(f)
            for f in self.files
            if posixpath.basename(f).startswith(".env.")
        )
        found: dict[str, str] = {}
        for name in sorted(self.files):
            inside = re.search(
                r"(?:^|/)(?:(?:tests?|vendor|node_modules|\.github)/|test_[^/]*$)", name
            )
            if not CODE_FILE.search(name) or inside or (self.root / name).is_symlink():
                continue
            for groups in READS.findall(self.text(name)):
                setting = next(filter(None, groups))
                if not OUTSIDE.match(setting) and not re.search(
                    rf"\b{setting}\b", said
                ):
                    found.setdefault(setting, name)
        return [f"{setting}, read in {name}" for setting, name in found.items()]

    def repeated(self) -> dict[str, dict[str, int]]:
        """Per document, how many long paragraphs another one holds word for word."""
        where: dict[str, set[str]] = defaultdict(set)
        for name in self.docs:
            for part in re.split(
                r"\n\s*\n", self.plain(name).partition("\n---\n")[2] or self.plain(name)
            ):
                key = " ".join(part.split())
                if len(key) >= SAME:
                    where[key].add(name)
        shared: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for names in where.values():
            for one in names:
                for other in names - {one}:
                    shared[one][other] += 1
        return shared

    def unnamed(self) -> list[tuple[int, str]]:
        """Folders with code that changed a lot lately and that no document names."""
        said = "\n".join(self.read.values())
        since = max((max(times) for times in self.times.values()), default=0) - 90 * DAY
        busy: dict[str, int] = defaultdict(int)
        for name, times in self.times.items():
            folder = posixpath.dirname(name)
            if name in self.files and name not in self.read and folder:
                busy[folder] += sum(second >= since for second in times)
        return sorted(
            ((c, f) for f, c in busy.items() if c > 2 and f not in said), reverse=True
        )

    def signs(self, name: str) -> dict[str, list[str]]:
        text, plain = self.read[name], self.plain(name)
        lines, size = len(text.splitlines()), len(text.encode()) // 1000
        prose = [x for x in plain.splitlines() if not x.lstrip().startswith("|")]
        dense = max(map(len, prose), default=0)
        newer, gone = self.newer(name), sorted(self.named(name)[1])
        lone = posixpath.basename(name).rsplit(".", 1)[0].lower() not in INDEX
        return {
            "long": ([f"{lines} lines"] if lines > LONG else [])
            + ([f"{size} KB"] if size > HEAVY else [])
            + ([f"one line of {dense} characters"] if dense > DENSE else []),
            "behind": [f"{path} changed {count} times since" for count, path in newer],
            "gone": [f"names {path}" for path in gone],
            "broken": [f"links to {link}" for link in self.broken.get(name, ())],
            "open": [f"holds {mark}" for mark in dict.fromkeys(OPEN.findall(plain))]
            + [f"empty section: {title}" for title in empty_sections(text)],
            "repeated": [
                f"{count} paragraphs also in {other}"
                for other, count in sorted(
                    self.shared.get(name, {}).items(), key=lambda x: -x[1]
                )
            ],
            "address": [f"{len(found)} addresses of a person, a computer or a network"]
            if (found := ADDRESS.findall(text))
            else [],
            "alone": ["no document links to it"]
            if lone and not self.inbound.get(name)
            else [],
        }


MEANING = {
    "long": f"More than {LONG} lines, {HEAVY} KB or {DENSE} characters in a line",
    "behind": "Files they name changed after them",
    "gone": "They name files that are not here",
    "broken": "Links that lead nowhere",
    "open": "Marks of unfinished text, or empty sections",
    "repeated": "Paragraphs that another document holds word for word",
    "address": "Addresses that may not belong here",
    "alone": "Documents that no other links to",
}


def weight(notes: list[str]) -> int:
    numbers = re.findall(
        r"\d+(?= (?:lines|times|paragraphs|addresses|characters))", " ".join(notes)
    )
    return sum(map(int, numbers)) or len(notes)


def report(survey: Survey, limit: int) -> str:
    signs = {name: survey.signs(name) for name in survey.docs}
    size = sum(len(survey.read[name].encode()) for name in signs) // 1000
    lines = [f"{len(signs)} documents, {size} KB"]
    for sign, meaning in MEANING.items():
        hits = {n: s[sign] for n, s in signs.items() if s[sign]}
        lines += ["", f"## {meaning} [{sign}]: {len(hits)}"]
        for name in sorted(hits, key=lambda n: -weight(hits[n]))[:limit]:
            more = f" (+{len(hits[name]) - 3})" if hits[name][3:] else ""
            lines.append(f"- {name}: {'; '.join(hits[name][:3])}{more}")
        lines += [f"- and {len(hits) - limit} more"] if len(hits) > limit else []
    busy = survey.unnamed()
    lines += ["", f"## Folders with new code that no document names: {len(busy)}"]
    lines += [
        f"- {folder}: {count} changes in 90 days" for count, folder in busy[:limit]
    ]
    unsaid = survey.unsaid()
    lines += [
        "",
        f"## Settings that a program reads and no document names: {len(unsaid)}",
    ]
    lines += [f"- {setting}" for setting in unsaid[:limit]]
    # A role or a record often has no link; that alone sends nobody to it first.
    kinds = {
        n: [k for k, v in s.items() if v and k != "alone"] for n, s in signs.items()
    }
    lines += ["", "## Read first: the most kinds of signs"]
    for name in sorted(kinds, key=lambda n: -len(kinds[n]))[:limit]:
        lines += [f"- {name}: {', '.join(kinds[name])}"] if len(kinds[name]) > 1 else []
    return "\n".join(lines)


def within(root: Path, start: Path, name: str) -> str:
    """A folder or file as Git names it, confined inside `root` without following links."""
    if not name or "\x00" in name:
        raise ValueError(f"invalid path: {name!r}")
    resolved_root = root.resolve()
    resolved_start = start.resolve()
    lexical = Path(os.path.abspath(resolved_start / name))
    if not lexical.is_relative_to(resolved_root):
        raise ValueError(f"path escapes repository root: {name}")
    rel_parts = lexical.relative_to(resolved_root).parts
    cur = resolved_root
    for part in rel_parts:
        cur = cur / part
        if _is_link(cur):
            raise ValueError(f"refusing symlink path: {name}")
    here = lexical.resolve()
    if not here.is_relative_to(resolved_root):
        raise ValueError(f"path escapes repository root: {name}")
    return here.relative_to(resolved_root).as_posix()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("folders", nargs="*", default=["."], help="folders or files")
    parser.add_argument(
        "--skip", action="append", default=[], help="a folder of records"
    )
    parser.add_argument("--file", help="only this document, with every sign")
    parser.add_argument("--limit", type=int, default=15, help="lines for each sign")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    if args.limit < 1:
        print("ERROR: --limit must be at least 1", file=sys.stderr)
        return 1
    try:
        root = Path(git(args.root, "rev-parse", "--show-toplevel").strip()).resolve()
        if not git(root, "rev-list", "--all", "--max-count=1").strip():
            print("ERROR: this repository has no commit yet", file=sys.stderr)
            return 1
        folders = [within(root, args.root, f) for f in args.folders]
        skips = [within(root, args.root, s) for s in args.skip]
        target_file = (
            within(root, args.root, args.file) if args.file is not None else None
        )
        survey = Survey(root, folders, skips)
        args.file = target_file
    except ValueError as error:
        print(
            ADDRESS.sub("(address)", f"ERROR: invalid path: {error}"), file=sys.stderr
        )
        return 1
    except (OSError, subprocess.SubprocessError) as error:
        print(
            ADDRESS.sub("(address)", f"ERROR: no Git repository to read: {error}"),
            file=sys.stderr,
        )
        return 1
    if git(root, "rev-parse", "--is-shallow-repository").strip() == "true":
        print("NOTE: the history is cut off, so the ages are wrong", file=sys.stderr)
    if args.file:
        if args.file not in survey.read:
            survey.read[args.file] = survey.text(args.file)  # not added to Git yet
            survey.follow(args.file)
        if not survey.read[args.file]:
            print(f"ERROR: {args.file} is no Markdown file with text", file=sys.stderr)
            return 1
        said = "\n".join(
            f"{k}: {x}" for k, v in survey.signs(args.file).items() for x in v
        )
        said = said or "no sign"
    elif not survey.docs:
        print(f"ERROR: no document in {', '.join(args.folders)}", file=sys.stderr)
        return 1
    else:
        said = report(survey, args.limit)
    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows may use a code page
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(ADDRESS.sub("(address)", said))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
