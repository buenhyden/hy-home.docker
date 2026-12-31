"""Shared Markdown document graph and deterministic link validators."""

from __future__ import annotations

import bisect
import collections
import dataclasses
import functools
import hashlib
import html
import json
import pathlib
import posixpath
import re
import subprocess
import unicodedata
import urllib.parse
from collections.abc import Callable, Iterable, Mapping
from html.parser import HTMLParser
from types import MappingProxyType

from markdown_it import MarkdownIt

from scripts.lib.document_governance.frontmatter import (
    FrontmatterError,
    frontmatter_record_from_text,
)
from scripts.lib.document_governance.language import language_mismatch
from scripts.lib.document_governance.numbered_folders import numbered_path
from scripts.lib.document_governance.operations_catalog import (
    OperationsAuthorityError,
    read_bounded_regular,
)
from scripts.lib.document_governance.registry import (
    FALLBACK_PROFILE_IDS,
    DocumentRegistry,
    classify_path,
    load_registry,
)

_URL = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_LINK_OPEN = re.compile(r"(?<!!)\[(?P<label>[^\[\]\n]*)\]\(")
_HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
_CATALOG_PAIR = re.compile(r"\[OPER\]\(([^)]+)\),\s*\[RUN\]\(([^)]+)\)")
_DOC_ROOT = "docs"
# Stage directories are numbered by construction, so the pattern keeps matching
# a stage that is added or removed without a second list to keep in step.
_STAGE_DIRECTORY = re.compile(rf"^{_DOC_ROOT}/[0-9]{{2}}\.[^/]+(?:/|$)")
_ROOT_PREFIXES = (
    ".agents/",
    "docs/",
    "infra/",
    "scripts/",
    ".github/",
    ".claude/",
    ".codex/",
    "secrets/",
    "projects/",
    "tests/",
)
_ROOT_FILES = frozenset(
    {
        "README.md",
        "AGENTS.md",
        "CLAUDE.md",
        "docker-compose.yml",
        "llms.txt",
        ".env.example",
    }
)
_MAX_ANCHOR_BYTES = 4 * 1024 * 1024
# The human and agent common policies moved from .agents/governance/ to the
# workspace policy stage; a completed Task keeps its link to the old path.
_LEGACY_WORKSPACE_POLICY = re.compile(
    r"^\.agents/governance/(?P<name>[a-z][a-z0-9-]*\.md)$"
)
_WORKSPACE_POLICY_ROOT = pathlib.PurePosixPath("docs/00.workspace")
_LEGACY_FLAT_OPERATION_ROLE = re.compile(
    r"^docs/05\.operations/(?:0[1-3]\.)?(?P<family>guides|policies|runbooks)/"
    # A former numbered family resolves too, after a move between families,
    # in the flat or the numbered folder layout.
    r"(?:[0-9]{2}[.-][a-z0-9][a-z0-9-]*/)?"
    r"(?P<name>[0-9]{4}-[a-z0-9][a-z0-9-]*\.md)$"
)


@dataclasses.dataclass(frozen=True)
class DocumentNode:
    """One Markdown document in the current graph."""

    path: pathlib.PurePosixPath
    text: str
    metadata: Mapping[str, object]
    headings: tuple[str, ...]


@dataclasses.dataclass(frozen=True)
class DocumentLink:
    """One parsed repository-local Markdown link."""

    source: pathlib.PurePosixPath
    target: pathlib.PurePosixPath
    raw_target: str
    fragment: str | None
    line: int
    absolute: bool = False
    outside_repository: bool = False
    label: str = ""
    title: str | None = None

    @property
    def decoded_target(self) -> str:
        """Return the full percent-decoded destination, including query and fragment."""

        return urllib.parse.unquote(self.raw_target)

    @property
    def is_directory_route(self) -> bool:
        """Report whether the destination's path component denotes a directory."""

        path_component = re.split(r"[?#]", self.decoded_target, maxsplit=1)[0]
        return bool(path_component) and path_component.endswith("/")

    @property
    def has_unsafe_target(self) -> bool:
        """Reject unsafe location flags and decoded controls across the full target."""

        return (
            self.absolute
            or self.outside_repository
            or "\\" in self.decoded_target
            or any(
                ord(character) < 32 or ord(character) == 127
                for character in self.decoded_target
            )
        )


@dataclasses.dataclass(frozen=True)
class DocumentGraph:
    """A deterministic immutable view of documents and their local links."""

    repo_root: pathlib.Path
    nodes: tuple[DocumentNode, ...]
    links: tuple[DocumentLink, ...]
    input_findings: tuple[LinkFinding, ...] = ()
    registry: DocumentRegistry | None = None
    selected_paths: frozenset[pathlib.PurePosixPath] | None = None
    commonmark_links: tuple[DocumentLink, ...] | None = None


@dataclasses.dataclass(frozen=True, order=True)
class LinkFinding:
    """One stable link/traceability validation result."""

    path: str
    code: str
    message: str
    severity: str = "error"


def _missing_names(text: str, facts: str) -> set[str]:
    """Return the compound names of a text, such as `mng_data_net`, not in facts."""

    names = set(re.findall(r"\b[a-z0-9]+(?:[-_][a-z0-9]+)+\b", text))
    return {
        name
        for name in names
        if not re.search(rf"(?:(?<![\w-])|(?<=:-)){re.escape(name)}(?![\w-])", facts)
    }


def _diagram_nodes(source: str) -> set[str]:
    """Return the node ids of a flowchart whose labels are all quoted."""

    bare = re.sub(r'"[^"]*"', "", source)
    lines = re.sub(r"[\[({][\[\](){}/\\]*[\])}]|\|\|", " ", bare).splitlines()[1:]
    skipped = re.compile(r"\s*(?:%%|subgraph\b|end\b|direction\b)")
    return {
        word
        for line in lines
        if not skipped.match(line)
        for word in re.findall(r"\w+(?:-\w+)*", line)
    }


# What a figure shows decides its section; the headings are those of the two
# Description templates (documentation protocol R269).
_DIAGRAM_SECTIONS = {
    "context": {"제어 평면 및 시스템 경계", "설계 대상과 제품 경계"},
    "architecture": {"구성 요소와 인터페이스", "컴포넌트 및 데이터 흐름"},
    "process": {"실행·수명주기 관점", "컴포넌트 및 데이터 흐름"},
    "recovery": {"실행·수명주기 관점", "배포·운영 토폴로지"},
}
_DIAGRAM_FOLDERS = {
    "docs/00.workspace": "docs/00.workspace/02.architecture/03.diagrams",
    "docs/02.architecture": "docs/02.architecture/03.diagrams",
}


_FENCE = re.compile(
    r"^[ >]*(?:[-*+] +|\d+[.)] +)?(`{3,}|~{3,})([^\n]*)\n.*?(?:^[ >]*\1[`~]* *$|\Z)",
    re.MULTILINE | re.DOTALL,
)


def _listed_diagrams(readme: str) -> dict[str, str]:
    """Return id and section of each row below the `#### Diagrams` heading."""

    part = re.search(r"^#### Diagrams\n(.*?)(?=^#|\Z)", readme, re.M | re.S)
    rows = re.findall(
        r"^\| `([a-z0-9-]+)` \|.*\| ([^|\n]+) \|$", part[1] if part else "", re.M
    )
    return dict(rows)


def managed_diagram_findings(
    documents: Mapping[str, str],
    images: Mapping[str, str],
    read: Callable[[str], str | None] = lambda path: None,
) -> list[LinkFinding]:
    """Report what breaks R269, R270 and R272 of the documentation protocol.

    ponytail: names are looked up as words, so a service that a source gains is not
    noticed; compare parsed Compose graphs if that is ever missed.
    """

    findings: list[LinkFinding] = []
    seen: set[str] = set()
    shown: set[str] = set()
    placed: dict[str, dict[str, str]] = {stage: {} for stage in _DIAGRAM_FOLDERS}

    def report(path: str, message: str) -> None:
        findings.append(LinkFinding(path, "managed-diagram", message))

    for path, text in documents.items():
        stage = "/".join(path.split("/")[:2])
        if stage in placed and any(
            fence[2].strip().lower().startswith("mermaid")
            for fence in _FENCE.finditer(text)
        ):
            report(path, "a Mermaid figure without a managed block")
        if "DIAGRAM:START" not in text and (stage not in placed or "![" not in text):
            continue
        text = _FENCE.sub("", text)
        blocks = re.finditer(
            r'^<!-- DIAGRAM:START id="([a-z0-9-]+)" type="([a-z-]+)"'
            r'(?: sources="([^"\n]+)")?\nmermaid:\n(.*?)\n-->\n'
            r"!\[[^\]\n]+\]\(([^)\n]+)\)\n<!-- DIAGRAM:END -->$",
            text,
            re.MULTILINE | re.DOTALL,
        )
        blocks = list(blocks)
        if len(blocks) != len(re.findall(r"^<!-- DIAGRAM:START", text, re.MULTILINE)):
            report(path, "malformed block")
        rest = text
        for block in blocks:
            rest = rest.replace(block[0], "")
        rest = re.sub(r"<!--.*?-->|`[^`\n]+`", "", rest, flags=re.DOTALL)
        if stage in placed and re.search(r"!\[[^\]]*\][(\[]", rest):
            report(path, "an image without a managed block")
        for block in blocks:
            name, kind, origins, source, link = block.groups(default="")
            image = f"{_DIAGRAM_FOLDERS.get(stage, stage)}/{name}.svg"
            headings = re.findall(r"^## (.+)$", text[: block.start()], re.MULTILINE)
            section = headings[-1].strip() if headings else ""
            if stage not in placed:
                report(path, f"{name} is outside the stages that publish diagrams")
            else:
                placed[stage][name] = section
            if "/02.decisions/" in path:
                report(path, f"{name} is in a decision; its Description shows it")
            if kind not in _DIAGRAM_SECTIONS:
                report(path, f"{name} has the unknown type {kind}")
            elif "/01.descriptions/" in path and section not in _DIAGRAM_SECTIONS[kind]:
                report(path, f"{name} of type {kind} is in the section {section!r}")
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), link))
            digest = hashlib.sha256(source.strip().encode()).hexdigest()
            if "-->" in source:
                report(path, f"{name} ends its comment with an arrow")
            if name in seen:
                report(path, f"repeated id {name}")
            seen.add(name)
            shown.add(image)
            if target != image or image not in images:
                report(path, f"{name} does not show {image}")
            elif f'data-mermaid-sha256="{digest}"' not in images[image]:
                report(path, f"{name} was not redrawn from its source")
            elif re.search(
                r"""@import|<script|(?:href|src)\s*=\s*["'](?!#)|url\((?!["']?#|&quot;#)""",
                images[image],
                re.IGNORECASE,
            ):
                report(path, f"{name} loads another resource")
            bare = re.sub(r'"[^"]*"', "", source).replace("||", "")
            if re.search(r"[\[({|][ \t]*\w|(?:==|--|-\.)[ \t]+\w", bare):
                report(path, f"{name} has a label without quotes")
            if len(_diagram_nodes(source)) > 9:
                report(path, f"{name} has more than nine nodes")
            facts = ""
            for origin in origins.split():
                content = read(origin)
                if content is None:
                    report(path, f"{name} names a missing source {origin}")
                facts += re.sub(r"^[ \t]*#.*$", "", content or "", flags=re.MULTILINE)
            quoted = " ".join(re.findall(r'"([^"]*)"', source))
            unknown = _missing_names(quoted, facts) | {
                port
                for port in re.findall(r":(\d{2,5})\b", quoted)
                if not re.search(rf"(?<!\w){port}(?!\w)", facts)
            }
            if unknown:
                report(
                    path, f"{name}: not in its sources: {', '.join(sorted(unknown))}"
                )
            nodes = " ".join(re.findall(r'[\[({]"([^"]*)"', source))
            absent = _missing_names(nodes, images.get(image, ""))
            if absent:
                report(path, f"{name}: not in its figure: {', '.join(sorted(absent))}")
    for stage, figures in placed.items():
        readme = f"{stage}/README.md"
        listed = _listed_diagrams(documents.get(readme, ""))
        for name in sorted({*figures, *listed}):
            if listed.get(name) != figures.get(name):
                report(readme, f"the row of {name} does not match the figure")
    for image in sorted(set(images) - shown):
        report(image, "no document shows it as a managed block")
    return findings


def _without_html_comments(line: str, active: bool) -> tuple[str, bool]:
    """Blank HTML comments without shifting link offsets or line numbers."""

    rendered = list(line)
    opening_source = _without_inline_code(line)
    cursor = 0
    while cursor < len(line):
        if active:
            closing = line.find("-->", cursor)
            end = len(line) if closing < 0 else closing + 3
            for offset in range(cursor, end):
                rendered[offset] = " "
            if closing < 0:
                return "".join(rendered), True
            active = False
            cursor = end
            continue
        opening = opening_source.find("<!--", cursor)
        if opening < 0:
            break
        active = True
        cursor = opening
    return "".join(rendered), active


_REFERENCE_DEFINITION = re.compile(r"^\s{0,3}\[(?!\^)([^\]]+)\]:\s*<?([^\s>]+)")
_REFERENCE_USE = re.compile(r"(?<!!)(?<!\[)\[([^\[\]]+)\]\[([^\[\]]*)\]")
_WIKI_LINK = re.compile(r"(?<!!)\[\[([^\[\]\n]+)\]\]")


class _HrefAttributeParser(HTMLParser):
    """Collect values from exact ``href`` attributes in one bounded tag."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.values: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.values.extend(
            value for name, value in attrs if name == "href" and value is not None
        )


def _html_href_values(tag: str) -> tuple[str, ...]:
    parser = _HrefAttributeParser()
    parser.feed(tag)
    parser.close()
    return tuple(parser.values)


def _is_escaped(text: str, offset: int) -> bool:
    backslashes = 0
    while offset > 0 and text[offset - 1] == "\\":
        backslashes += 1
        offset -= 1
    return backslashes % 2 == 1


def _html_tag_end(
    text: str, index: int, quote: str | None = None
) -> tuple[int, str | None, bool]:
    """Advance once through a tag, retaining only its unfinished quote state."""

    while index < len(text):
        character = text[index]
        if quote is not None:
            if character == quote:
                quote = None
        elif character in "\"'":
            quote = character
        elif character == ">":
            return index + 1, None, True
        index += 1
    return index, quote, False


def _html_tag_spans(line: str) -> Iterable[tuple[int, int]]:
    """Yield raw HTML tag spans, respecting quotes and bounding malformed input."""

    cursor = 0
    while (start := line.find("<", cursor)) >= 0:
        index = start + 1
        if index < len(line) and line[index] == "/":
            index += 1
        if index >= len(line) or not line[index].isascii() or not line[index].isalpha():
            cursor = start + 1
            continue
        index += 1
        while index < len(line) and (
            line[index] == "-" or (line[index].isascii() and line[index].isalnum())
        ):
            index += 1
        if index < len(line) and not (line[index].isspace() or line[index] in "/>"):
            cursor = start + 1
            continue
        end, _, complete = _html_tag_end(line, index)
        yield start, end
        if not complete:
            return
        cursor = end


# Every mode and anchor lookup scans the same documents again.
@functools.lru_cache(maxsize=4096)
def _unfenced_lines(
    text: str, *, include_fenced: bool = False
) -> tuple[tuple[int, str], ...]:
    return tuple(_scan_unfenced_lines(text, include_fenced=include_fenced))


def _scan_unfenced_lines(
    text: str, *, include_fenced: bool
) -> Iterable[tuple[int, str]]:
    fence: str | None = None
    html_comment = False
    for line_no, line in enumerate(text.splitlines(), start=1):
        raw_stripped = line.lstrip()
        raw_marker = (
            "```"
            if raw_stripped.startswith("```")
            else "~~~"
            if raw_stripped.startswith("~~~")
            else None
        )
        # A visible fence opener owns its entire info string. In particular,
        # an example such as `````text <!--`` must not leak HTML-comment state
        # beyond the fence. A marker already inside an active HTML comment is
        # still masked by the comment scanner below.
        if fence is None and not html_comment and raw_marker is not None:
            fence = raw_marker
            continue
        if fence is None:
            line, html_comment = _without_html_comments(line, html_comment)
        stripped = line.lstrip()
        marker = (
            "```"
            if stripped.startswith("```")
            else "~~~"
            if stripped.startswith("~~~")
            else None
        )
        if marker is not None:
            if fence is None:
                fence = marker
            elif fence == marker:
                fence = None
            continue
        if fence is None or include_fenced:
            yield line_no, line


def _without_inline_code(line: str) -> str:
    """Blank inline code spans without shifting link offsets."""

    if "`" not in line:
        return line
    rendered = list(line)
    index = 0
    while index < len(line):
        if line[index] != "`":
            index += 1
            continue
        width = 1
        while index + width < len(line) and line[index + width] == "`":
            width += 1
        closing = line.find("`" * width, index + width)
        if closing < 0:
            index += width
            continue
        for offset in range(index, closing + width):
            rendered[offset] = " "
        index = closing + width
    return "".join(rendered)


def _markdown_destinations(
    line: str,
) -> Iterable[tuple[str, str, int, int, str | None]]:
    """Yield labeled destinations with angle and nested-parenthesis support."""

    def consume_tail(text: str, cursor: int) -> tuple[int, str | None] | None:
        while cursor < len(text) and text[cursor].isspace():
            cursor += 1
        if cursor < len(text) and text[cursor] == ")":
            return cursor + 1, None
        if cursor >= len(text) or text[cursor] not in "\"'(":
            return None
        delimiter = ")" if text[cursor] == "(" else text[cursor]
        title_start = cursor + 1
        cursor += 1
        while cursor < len(text):
            if text[cursor] == "\\":
                cursor += 2
                continue
            if text[cursor] == delimiter:
                title = text[title_start:cursor]
                cursor += 1
                break
            cursor += 1
        else:
            return None
        while cursor < len(text) and text[cursor].isspace():
            cursor += 1
        if cursor < len(text) and text[cursor] == ")":
            return cursor + 1, title
        return None

    text = _without_inline_code(line)
    position = 0
    while (opening := _LINK_OPEN.search(text, position)) is not None:
        if _is_escaped(text, opening.start()):
            position = opening.end()
            continue
        cursor = opening.end()
        while cursor < len(text) and text[cursor].isspace():
            cursor += 1
        if cursor >= len(text):
            return
        if text[cursor] == "<":
            closing = text.find(">", cursor + 1)
            if closing < 0:
                return
            tail = consume_tail(text, closing + 1)
            if tail is None:
                return
            end, title = tail
            yield (
                opening.group("label"),
                text[cursor + 1 : closing],
                opening.start(),
                end,
                title,
            )
            position = end
            continue
        start = cursor
        depth = 0
        while cursor < len(text):
            character = text[cursor]
            if character == "(":
                depth += 1
            elif character == ")":
                if depth == 0:
                    destination = text[start:cursor].strip()
                    if destination:
                        yield (
                            opening.group("label"),
                            destination.split(maxsplit=1)[0],
                            opening.start(),
                            cursor + 1,
                            None,
                        )
                    position = cursor + 1
                    break
                depth -= 1
            elif character.isspace() and depth == 0:
                destination = text[start:cursor]
                tail = consume_tail(text, cursor)
                if tail is None:
                    return
                end, title = tail
                if destination:
                    yield (
                        opening.group("label"),
                        destination,
                        opening.start(),
                        end,
                        title,
                    )
                position = end
                break
            cursor += 1
        else:
            return


def _slug(value: str) -> str:
    text = re.sub(r"<[^>]+>", "", unicodedata.normalize("NFC", value)).strip().lower()
    text = re.sub(r"[`*_~]", "", text)
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return re.sub(r"[ -]+", "-", text).strip("-")


def _headings(text: str) -> tuple[str, ...]:
    values: list[str] = []
    counts: dict[str, int] = {}
    used: set[str] = set()
    for _, line in _unfenced_lines(text):
        match = _HEADING.match(line)
        if match is None:
            continue
        base = _slug(match.group(1))
        if not base:
            continue
        count = counts.get(base, 0)
        anchor = base if count == 0 else f"{base}-{count}"
        while anchor in used:
            count += 1
            anchor = f"{base}-{count}"
        counts[base] = count + 1
        used.add(anchor)
        values.append(anchor)
    return tuple(values)


def _nfc_path(path: pathlib.PurePosixPath) -> pathlib.PurePosixPath:
    return pathlib.PurePosixPath(unicodedata.normalize("NFC", path.as_posix()))


def _normalized_target(
    source: pathlib.PurePosixPath,
    raw: str,
) -> tuple[pathlib.PurePosixPath, str | None, bool, bool] | None:
    if not raw or _URL.match(raw):
        return None
    before_fragment, separator, raw_fragment = raw.partition("#")
    path_text = unicodedata.normalize(
        "NFC", urllib.parse.unquote(before_fragment.split("?", 1)[0])
    )
    fragment = unicodedata.normalize("NFC", urllib.parse.unquote(raw_fragment))
    if not path_text:
        return source, (fragment if separator and fragment else None), False, False
    absolute = path_text.startswith("/")
    clean = path_text.lstrip("/") if absolute else path_text
    if absolute or clean in _ROOT_FILES or clean.startswith(_ROOT_PREFIXES):
        combined = clean
    else:
        combined = posixpath.join(source.parent.as_posix(), clean)
    normalized = unicodedata.normalize("NFC", posixpath.normpath(combined))
    outside = normalized == ".." or normalized.startswith("../")
    target = pathlib.PurePosixPath(normalized.lstrip("/"))
    return target, (fragment if separator and fragment else None), absolute, outside


def _continued_html_lines(
    lines: Iterable[tuple[int, str]],
) -> Iterable[tuple[int, str]]:
    """Join only unfinished tags in linear time, bounded by supplied text.

    Gaps in selected physical lines break continuity. Markdown titles cannot
    start HTML state, and unfinished attributes remain masked at end of input.
    """

    chunks: list[str] = []
    first = previous = 0
    quote: str | None = None
    pending = False
    for number, line in lines:
        if chunks and number != previous + 1:
            yield first, "\n".join(chunks)
            chunks = []
            pending, quote = False, None
        if not chunks:
            first = number
        chunks.append(line)
        previous = number
        offset = 0
        if pending:
            offset, quote, complete = _html_tag_end(line, 0, quote)
            if not complete:
                continue
            pending = False
        for start, end in _html_tag_spans(line[offset:]):
            start += offset
            end += offset
            if end != len(line):
                continue
            if any(
                not _is_escaped(line, opening.start())
                and opening.end() <= start
                and not line[opening.end() : start].strip()
                for opening in _LINK_OPEN.finditer(line)
            ):
                # An unfinished angle destination belongs to Markdown; it must
                # not carry HTML state into the next physical line.
                continue
            if any(
                begin <= start < finish
                for _, _, begin, finish, _ in _markdown_destinations(line)
            ):
                continue
            _, quote, complete = _html_tag_end(line, start + 1)
            if not complete:
                pending = True
        if not pending:
            yield first, "\n".join(chunks)
            chunks = []
    if chunks:
        yield first, "\n".join(chunks)


def _link_destinations(
    lines: Iterable[tuple[int, str]],
) -> Iterable[tuple[int, str, str, str | None]]:
    """Share destination syntax without changing which lines each mode reads."""

    lines = tuple(
        _continued_html_lines(
            (number, _without_inline_code(line)) for number, line in lines
        )
    )
    references: dict[str, tuple[str, str | None]] = {}
    for _, line in lines:
        definition = _REFERENCE_DEFINITION.match(line)
        if definition is not None:
            key = " ".join(definition[1].casefold().split())
            typed = _TITLED_DEFINITION.fullmatch(line)
            references.setdefault(
                key, (definition[2], _markdown_title(typed) if typed else None)
            )
    for line_no, line in lines:
        if _REFERENCE_DEFINITION.match(line):
            continue
        tags = tuple(_html_tag_spans(line))
        destinations: list[tuple[int, str, str, str | None]] = []
        newlines = tuple(index for index, char in enumerate(line) if char == "\n")
        spans = list(tags)
        inline_spans: list[tuple[int, int]] = []
        tag_index = 0
        for label, raw, start, end, title in _markdown_destinations(line):
            while tag_index < len(tags) and tags[tag_index][1] <= start:
                tag_index += 1
            if (
                tag_index < len(tags)
                and tags[tag_index][0] <= start < tags[tag_index][1]
            ):
                continue
            destinations.append((start, label, raw, title))
            spans.append((start, end))
            inline_spans.append((start, end))
        inline_index = 0
        for tag_start, tag_end in tags:
            while (
                inline_index < len(inline_spans)
                and inline_spans[inline_index][1] <= tag_start
            ):
                inline_index += 1
            if (
                inline_index < len(inline_spans)
                and inline_spans[inline_index][0]
                <= tag_start
                < inline_spans[inline_index][1]
            ):
                continue
            if not line[tag_start:tag_end].endswith(">"):
                continue
            destinations.extend(
                (tag_start, "", value, None)
                for value in _html_href_values(line[tag_start:tag_end])
            )
        masked = list(line)
        for start, end in spans:
            masked[start:end] = " " * (end - start)
        remaining = "".join(masked)
        for use in _REFERENCE_USE.finditer(remaining):
            if _is_escaped(remaining, use.start()):
                continue
            key = " ".join((use[2] or use[1]).casefold().split())
            if key in references:
                raw, title = references[key]
                destinations.append((use.start(), use[1], raw, title))
        for match in _WIKI_LINK.finditer(remaining):
            if _is_escaped(remaining, match.start()):
                continue
            target, separator, label = match[1].partition("|")
            destinations.append(
                (match.start(), label if separator else target, target, None)
            )
        for offset, label, raw, title in destinations:
            yield line_no + bisect.bisect_left(newlines, offset), label, raw, title


def parse_local_markdown_links(
    source: pathlib.PurePosixPath,
    text: str,
) -> tuple[DocumentLink, ...]:
    """Parse normalized local links from supplied Markdown without filesystem I/O."""

    links: list[DocumentLink] = []
    for line_no, label, raw, title in _link_destinations(_unfenced_lines(text)):
        link = _local_link(source, line_no, raw, title, label=label)
        if link is not None:
            links.append(link)
    return tuple(links)


def _local_link(
    source: pathlib.PurePosixPath,
    line: int,
    raw: str,
    title: str | None,
    *,
    label: str = "",
) -> DocumentLink | None:
    resolved = _normalized_target(source, raw)
    if resolved is None:
        return None
    target, fragment, absolute, outside = resolved
    return DocumentLink(
        source=source,
        target=target,
        raw_target=raw,
        fragment=fragment,
        line=line,
        absolute=absolute,
        outside_repository=outside,
        label=label,
        title=title,
    )


def _links_with_commonmark(graph: DocumentGraph) -> Iterable[DocumentLink]:
    """Retain legacy edges and supplement them with wrapped links and shortcuts."""
    if graph.commonmark_links is not None:
        yield from graph.commonmark_links
        return
    yield from graph.links
    existing = {(link.source, link.decoded_target, link.title) for link in graph.links}
    parser = MarkdownIt("commonmark")
    for node in graph.nodes:
        if "[" not in node.text:
            continue
        for block in parser.parse(node.text):
            if block.map is None:
                continue
            for token in block.children or ():
                if token.type != "link_open" or (raw := token.attrGet("href")) is None:
                    continue
                link = _local_link(
                    node.path, block.map[0] + 1, raw, token.attrGet("title")
                )
                if (
                    link is not None
                    and (link.source, link.decoded_target, link.title) not in existing
                ):
                    yield link


def _strict_relative_path(
    root: pathlib.Path,
    path: pathlib.Path,
) -> pathlib.PurePosixPath | None:
    """Return a lexical repository-relative path without resolving symlinks."""

    try:
        relative = path.relative_to(root)
    except ValueError:
        return None
    if not relative.parts or any(part in {"", ".", ".."} for part in relative.parts):
        return None
    return pathlib.PurePosixPath(relative.as_posix())


def _has_symlink_ancestor(
    root: pathlib.Path,
    relative: pathlib.PurePosixPath,
) -> bool:
    """Report symlinks in the path below ``root`` but above its leaf."""

    current = root
    for part in relative.parts[:-1]:
        current /= part
        if current.is_symlink():
            return True
    return False


def build_document_graph(
    paths: Iterable[pathlib.Path],
    *,
    repo_root: pathlib.Path,
    excluded_statuses: frozenset[str] = frozenset(),
    registry: DocumentRegistry | None = None,
) -> DocumentGraph:
    """Read each path once, admitting documents by their parsed status."""

    root = repo_root.absolute()
    nodes: list[DocumentNode] = []
    links: list[DocumentLink] = []
    input_findings: list[LinkFinding] = []
    selected = sorted(
        {item.absolute() for item in paths}, key=lambda item: item.as_posix()
    )
    for path in selected:
        relative = _strict_relative_path(root, path)
        if relative is None:
            input_findings.append(
                LinkFinding(
                    path.as_posix(), "document-outside-repository", path.as_posix()
                )
            )
            continue
        if _has_symlink_ancestor(root, relative):
            input_findings.append(
                LinkFinding(
                    relative.as_posix(),
                    "document-symlink-ancestor",
                    relative.as_posix(),
                )
            )
            continue
        try:
            status = path.lstat()
        except OSError:
            input_findings.append(
                LinkFinding(
                    relative.as_posix(), "document-unreadable", relative.as_posix()
                )
            )
            continue
        if path.is_symlink():
            input_findings.append(
                LinkFinding(
                    relative.as_posix(), "document-symlink", relative.as_posix()
                )
            )
            continue
        if not path.is_file():
            input_findings.append(
                LinkFinding(
                    relative.as_posix(), "document-not-regular", relative.as_posix()
                )
            )
            continue
        if status.st_size > _MAX_ANCHOR_BYTES:
            input_findings.append(
                LinkFinding(
                    relative.as_posix(), "document-too-large", relative.as_posix()
                )
            )
            continue
        try:
            text = read_bounded_regular(
                root, relative, max_bytes=_MAX_ANCHOR_BYTES
            ).decode("utf-8")
        except UnicodeError:
            input_findings.append(
                LinkFinding(
                    relative.as_posix(), "document-invalid-utf8", relative.as_posix()
                )
            )
            continue
        except OSError, OperationsAuthorityError:
            input_findings.append(
                LinkFinding(
                    relative.as_posix(), "document-unreadable", relative.as_posix()
                )
            )
            continue
        try:
            metadata = frontmatter_record_from_text(path, text).metadata
        except FrontmatterError as error:
            metadata = MappingProxyType({})
            input_findings.append(
                LinkFinding(
                    relative.as_posix(),
                    "document-frontmatter-invalid",
                    error.code,
                )
            )
        routing_status = metadata.get("status")
        if isinstance(routing_status, str) and routing_status in excluded_statuses:
            continue
        nodes.append(DocumentNode(relative, text, metadata, _headings(text)))
        links.extend(parse_local_markdown_links(relative, text))
    canonical_paths: dict[pathlib.PurePosixPath, list[pathlib.PurePosixPath]] = (
        collections.defaultdict(list)
    )
    for node in nodes:
        canonical_paths[_nfc_path(node.path)].append(node.path)
    for equivalent in canonical_paths.values():
        if len(equivalent) > 1:
            input_findings.extend(
                LinkFinding(
                    str(path),
                    "document-path-normalization-collision",
                    ", ".join(map(str, equivalent)),
                )
                for path in equivalent
            )

    def actual_target(link: DocumentLink) -> DocumentLink:
        equivalent = canonical_paths.get(link.target, ())
        return (
            dataclasses.replace(link, target=equivalent[0])
            if len(equivalent) == 1
            else link
        )

    graph = DocumentGraph(
        root,
        tuple(sorted(nodes, key=lambda item: item.path.as_posix())),
        tuple(
            sorted(
                map(actual_target, links),
                key=lambda item: (
                    item.source.as_posix(),
                    item.line,
                    item.target.as_posix(),
                    item.raw_target,
                ),
            )
        ),
        tuple(sorted(set(input_findings))),
        registry,
    )
    return dataclasses.replace(
        graph, commonmark_links=tuple(map(actual_target, _links_with_commonmark(graph)))
    )


def _diagnostic_text(message: str) -> str:
    return json.dumps(message, ensure_ascii=True)[1:-1][:512]


def _finding(link: DocumentLink, code: str, message: str) -> LinkFinding:
    return LinkFinding(
        f"{link.source.as_posix()}:{link.line}", code, _diagnostic_text(message)
    )


def _node_map(graph: DocumentGraph) -> dict[pathlib.PurePosixPath, DocumentNode]:
    return {node.path: node for node in graph.nodes}


def _checked_nodes(graph: DocumentGraph) -> tuple[DocumentNode, ...]:
    return tuple(
        node
        for node in graph.nodes
        if graph.selected_paths is None or node.path in graph.selected_paths
    )


def _document_consumers(
    graph: DocumentGraph,
) -> tuple[
    Mapping[pathlib.PurePosixPath, set[pathlib.PurePosixPath]],
    Mapping[pathlib.PurePosixPath, set[pathlib.PurePosixPath]],
]:
    """Index all link types, typed relations and runnable command references."""

    nodes = _node_map(graph)
    consumers: dict[pathlib.PurePosixPath, set[pathlib.PurePosixPath]] = (
        collections.defaultdict(set)
    )
    structural: dict[pathlib.PurePosixPath, set[pathlib.PurePosixPath]] = (
        collections.defaultdict(set)
    )
    for link in _links_with_commonmark(graph):
        target = link.target
        if target not in nodes and target / "README.md" in nodes:
            target /= "README.md"
        consumers[target].add(link.source)
        consumers[_nfc_path(target)].add(link.source)
    by_id: dict[str, set[pathlib.PurePosixPath]] = collections.defaultdict(set)
    for node in graph.nodes:
        for identity in _ids(node.metadata.get("artifact_id")):
            by_id[identity].add(node.path)
    for node in graph.nodes:
        for field in ("parent_ids", "supersedes"):
            for identity in _ids(node.metadata.get(field)):
                for target in by_id[identity]:
                    structural[target].add(node.path)
        for _, lines in _command_blocks(node.text):
            if any(line.strip() == _ILLUSTRATIVE_COMMAND_MARKER for line in lines):
                continue
            for line in lines:
                for match in _COMMAND_PATH_TOKEN.finditer(line):
                    consumers[pathlib.PurePosixPath(match[1].rstrip(".,;:)"))].add(
                        node.path
                    )
    return consumers, structural


def document_controls_changed(paths: Iterable[str]) -> bool:
    """Shared parser, profile and schema changes invalidate document verdicts."""

    return any(
        path.startswith(("docs/99.templates/", "scripts/lib/document_governance/"))
        or path
        in {
            "scripts/validation/check-document-links.py",
            "scripts/validation/check-document-metadata.py",
            "scripts/validation/check-document-corpus-lifecycle.py",
        }
        for path in paths
    )


def select_changed_documents(
    graph: DocumentGraph, changed: Iterable[str]
) -> DocumentGraph:
    """Select changed and inbound consumers while retaining the complete index."""

    paths: set[pathlib.PurePosixPath] = set()
    for raw in changed:
        path = pathlib.PurePosixPath(raw)
        if (
            not path.parts
            or path.is_absolute()
            or path.as_posix() != raw
            or any(part in {".", ".."} for part in path.parts)
            or "\\" in raw
            or any(ord(character) < 32 or ord(character) == 127 for character in raw)
        ):
            raise ValueError("changed document path must stay inside the repository")
        paths.add(path)
    if document_controls_changed(path.as_posix() for path in paths):
        return dataclasses.replace(graph, selected_paths=None)
    nodes = _node_map(graph)
    consumers, structural = _document_consumers(graph)
    targets = paths | {path.parent for path in paths}
    # Deleting the last file of a tree also removes the folders above it.
    targets |= {
        folder
        for path in paths
        for folder in path.parents
        if not graph.repo_root.joinpath(folder).exists()
    }
    targets |= {_nfc_path(path) for path in targets}
    selected = set(paths)
    selected.update(
        parent / "README.md" for parent in targets if parent / "README.md" in nodes
    )
    selected.update(source for target in targets for source in consumers[target])
    # An unchanged router's inbound links did not change when its child did.
    queue = collections.deque(paths)
    visited = set(paths)
    while queue:
        target = queue.popleft()
        for source in structural[target]:
            if source not in visited:
                visited.add(source)
                selected.add(source)
                queue.append(source)
    return dataclasses.replace(graph, selected_paths=frozenset(selected & nodes.keys()))


def _regular_target(
    graph: DocumentGraph, target: pathlib.PurePosixPath
) -> tuple[pathlib.Path | None, str | None]:
    if target.is_absolute() or any(part in {"", ".", ".."} for part in target.parts):
        return None, "link-outside-repository"
    path = graph.repo_root.joinpath(*target.parts)
    relative = _strict_relative_path(graph.repo_root, path)
    if relative is None:
        return None, "link-outside-repository"
    if _has_symlink_ancestor(graph.repo_root, relative):
        return None, "link-target-symlink-ancestor"
    try:
        status = path.lstat()
    except FileNotFoundError:
        return None, "missing-link-target"
    except OSError:
        return None, "link-target-unreadable"
    if path.is_symlink():
        return None, "link-target-symlink"
    if path.is_dir():
        indexes = (
            path / "README.md",
            path / "spec.md",
            *sorted(path.glob("*.md"), key=lambda item: item.name),
        )
        for index in indexes:
            try:
                index_status = index.lstat()
            except OSError:
                continue
            if (
                not index.is_symlink()
                and index.is_file()
                and index_status.st_size <= _MAX_ANCHOR_BYTES
            ):
                return index, None
        # A folder with no Markdown index is still a route when it holds
        # content: a router links such a child as the folder itself.
        # It has no headings, so a fragment cannot match.
        try:
            has_content = any(path.iterdir())
        except OSError:
            has_content = False
        if has_content:
            return path, None
        return None, "link-target-not-regular"
    if not path.is_file():
        return None, "link-target-not-regular"
    if status.st_size > _MAX_ANCHOR_BYTES:
        return None, "link-target-too-large"
    return path, None


def _target_headings(
    graph: DocumentGraph,
    nodes: Mapping[pathlib.PurePosixPath, DocumentNode],
    target: pathlib.PurePosixPath,
) -> tuple[tuple[str, ...] | None, str | None]:
    node = nodes.get(target)
    if node is not None:
        return node.headings, None
    path, code = _regular_target(graph, target)
    if path is None:
        return None, code
    if path.is_dir():
        return (), None
    try:
        return _headings(path.read_text(encoding="utf-8")), None
    except UnicodeError:
        return None, "link-target-invalid-utf8"
    except OSError:
        return None, "link-target-unreadable"


_EVIDENCE_SECTIONS = frozenset({"## Verification Evidence", "## Acceptance Decision"})


def _is_evidence_row(text: str, line: int) -> bool:
    """A table row under a Task's Verification Evidence or Acceptance Decision."""

    lines = text.splitlines()
    if not 0 < line <= len(lines) or not lines[line - 1].lstrip().startswith("|"):
        return False
    # A heading inside fenced code is example text, not a section boundary.
    section = ""
    for line_no, candidate in _unfenced_lines(text):
        if line_no >= line:
            break
        if candidate.startswith("## "):
            section = candidate.rstrip()
    return section in _EVIDENCE_SECTIONS


def _historical_operations_target(
    graph: DocumentGraph,
    nodes: Mapping[pathlib.PurePosixPath, DocumentNode],
    link: DocumentLink,
    registry: DocumentRegistry,
) -> pathlib.PurePosixPath | None:
    """Resolve one moved role document for immutable historical sources only."""

    node = nodes.get(link.source)
    if node is None:
        return None
    numbered = numbered_path(link.target)
    if (
        numbered != link.target
        and classify_path(link.source, registry) == "task"
        and _is_evidence_row(node.text, link.line)
        and _regular_target(graph, numbered)[0] is not None
    ):
        # Task Evidence and Acceptance rows are immutable records, so a row
        # written before the numbered folders keeps its original route.
        return numbered
    source_profile = {
        ("operation/postmortem", "published"): "postmortem",
        ("sdlc/task", "completed"): "task",
        ("sdlc/task", "cancelled"): "task",
    }.get((node.metadata.get("type"), node.metadata.get("status")))
    if source_profile is None or classify_path(link.source, registry) != source_profile:
        return None
    numbered = numbered_path(link.target)
    if numbered != link.target and _regular_target(graph, numbered)[0] is not None:
        return numbered
    moved = _LEGACY_WORKSPACE_POLICY.fullmatch(link.target.as_posix())
    if moved is not None:
        if source_profile != "task":
            return None
        candidates = [
            path
            for path in nodes
            if path.parent.parent == _WORKSPACE_POLICY_ROOT
            # A workspace policy file name carries a NNNN- prefix.
            and re.sub(r"^[0-9]{4}-", "", path.name) == moved.group("name")
            and _regular_target(graph, path)[0] is not None
        ]
        return candidates[0] if len(candidates) == 1 else None
    matched = _LEGACY_FLAT_OPERATION_ROLE.fullmatch(link.target.as_posix())
    if matched is None:
        return None
    family = matched.group("family")
    profile = {"guides": "guide", "policies": "policy", "runbooks": "runbook"}[family]
    role_root = numbered_path(pathlib.PurePosixPath("docs/05.operations") / family)
    candidates = [
        path
        for path in nodes
        if path.parent.parent == role_root
        and path.name == matched.group("name")
        and classify_path(path, registry) == profile
        and _regular_target(graph, path)[0] is not None
    ]
    return candidates[0] if len(candidates) == 1 else None


def _declared_historical_rows(text: str) -> frozenset[int]:
    """Recognize only an exact marked, contiguous Markdown evidence table."""
    from scripts.lib.agent_governance.agent_governance_contract import (
        HISTORICAL_TABLE_MARKER,
    )

    lines = text.splitlines()
    selected: set[int] = set()
    fence = None
    comment = False
    sources = False
    for index, raw in enumerate(lines):
        line = raw.removeprefix("> ").removeprefix(">")
        stripped = line.strip()
        marker = re.match(r"^(`{3,}|~{3,})", stripped)
        if not comment and marker:
            delimiter = marker.group(1)[0]
            if fence is None:
                fence = delimiter
            elif fence == delimiter:
                fence = None
            continue
        if fence is not None:
            continue
        if not comment and re.match(r"^#{1,2}\s", stripped):
            sources = stripped == "## Sources"
        if sources and not comment and stripped == HISTORICAL_TABLE_MARKER:
            prefix = "> " if raw.startswith("> ") else ""
            if raw != prefix + HISTORICAL_TABLE_MARKER:
                continue

            def cells(position, prefix=prefix):
                if position >= len(lines):
                    return None
                candidate = lines[position]
                if prefix and not candidate.startswith(prefix):
                    return None
                candidate = candidate.removeprefix(prefix).strip()
                if not candidate.startswith("|") or not candidate.endswith("|"):
                    return None
                return tuple(cell.strip() for cell in candidate[1:-1].split("|"))

            header, separator = cells(index + 1), cells(index + 2)
            if (
                not header
                or not all(header)
                or separator is None
                or len(separator) != len(header)
                or not all(re.fullmatch(r":?-{3,}:?", cell) for cell in separator)
            ):
                continue
            rows = set()
            position = index + 3
            valid = True
            while (row := cells(position)) is not None:
                if len(row) != len(header) or all(
                    re.fullmatch(r":?-{3,}:?", cell) for cell in row
                ):
                    valid = False
                rows.add(position + 1)
                position += 1
            if valid:
                selected.update(rows)
            continue
        _, comment = _without_html_comments(line, comment)
    return frozenset(selected)


class _HistoricalEvidenceLinks:
    """Invocation-local immutable Git observations for missing marked links."""

    def __init__(self, graph: DocumentGraph, nodes, registry: DocumentRegistry):
        self.graph = graph
        self.nodes = nodes
        self.registry = registry
        self.rows = {}
        self.observations = {}
        self.origins = {}
        self.origin_links = {}
        self.targets = {}

    def _admitted_source(self, node):
        profile = classify_path(node.path, self.registry)
        source_type = {
            "research-member": "reference/research",
            "research": "reference/research-pack",
        }.get(profile)
        if source_type is None or node.metadata.get("type") != source_type:
            return False
        package = node.path.parts[-2].split("-", 1)[0]
        identity = f"RES-{package}"
        if profile == "research-member":
            identity += "-" + node.path.name.split("-", 1)[0]
        return (
            node.metadata.get("status") == "published"
            and node.metadata.get("artifact_id") == identity
        )

    def _git(self, *arguments):
        from scripts.lib.document_governance.git_provenance import _run_git

        if arguments not in self.observations:
            self.observations[arguments] = _run_git(
                self.graph.repo_root, list(arguments)
            )
        return self.observations[arguments]

    def _regular_blob(self, commit, path):
        from scripts.lib.document_governance.git_provenance import (
            verify_recovery_blob,
        )

        key = (commit, path)
        if key not in self.targets:
            self.targets[key] = verify_recovery_blob(
                path, commit, repo_root=self.graph.repo_root
            )
        return self.targets[key]

    def _origin(self, node, line):
        key = (node.path, line)
        if key in self.origins:
            return self.origins[key]
        self.origins[key] = None
        current = read_bounded_regular(
            self.graph.repo_root, node.path, max_bytes=_MAX_ANCHOR_BYTES
        )
        if current != node.text.encode("utf-8"):
            return None
        head = self._git("rev-parse", "--verify", "HEAD^{commit}")
        oid = head.stdout.strip().decode("ascii")
        if head.returncode or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid):
            return None
        blame = self._git(
            "blame",
            "--line-porcelain",
            "-L",
            f"{line},{line}",
            oid,
            "--",
            node.path.as_posix(),
        )
        records = blame.stdout.splitlines()
        if blame.returncode or not records:
            return None
        fields = records[0].split()
        if len(fields) != 4 or not fields[1].isdigit() or not fields[2].isdigit():
            return None
        commit = fields[0].decode("ascii")
        if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
            return None
        filenames = [row[9:] for row in records if row.startswith(b"filename ")]
        if filenames != [node.path.as_posix().encode("utf-8")]:
            return None
        if int(fields[2]) != line:
            return None
        main = None
        for ref in ("refs/remotes/origin/main", "refs/heads/main"):
            observed = self._git("rev-parse", "--verify", f"{ref}^{{commit}}")
            if observed.returncode == 0:
                candidate = observed.stdout.strip().decode("ascii")
                if re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", candidate):
                    main = candidate
                    break
        if main is None or any(
            self._git("merge-base", "--is-ancestor", commit, tip).returncode
            for tip in (main, oid)
        ):
            return None
        source = self._regular_blob(commit, node.path)
        if not source.is_regular_blob:
            return None
        blob = self._git("cat-file", "blob", source.object_id)
        if blob.returncode or len(blob.stdout) > _MAX_ANCHOR_BYTES:
            return None
        old_lines = blob.stdout.splitlines(keepends=True)
        original = int(fields[1])
        current_lines = current.splitlines(keepends=True)
        if not 1 <= original <= len(old_lines) or not 1 <= line <= len(current_lines):
            return None
        if old_lines[original - 1] != current_lines[line - 1]:
            return None
        historic_text = blob.stdout.decode("utf-8")
        historic = frontmatter_record_from_text(
            self.graph.repo_root / node.path, historic_text
        ).metadata
        if any(
            historic.get(field) != node.metadata.get(field)
            for field in ("artifact_id", "type", "status")
        ):
            return None
        if original not in _declared_historical_rows(historic_text):
            return None
        self.origin_links[key] = tuple(
            dataclasses.replace(link, line=line)
            for link in parse_local_markdown_links(node.path, historic_text)
            if link.line == original
        )
        self.origins[key] = commit
        return commit

    def missing_finding(self, link):
        node = self.nodes.get(link.source)
        if node is None or link.has_unsafe_target or not self._admitted_source(node):
            return False, None
        if node.path not in self.rows:
            self.rows[node.path] = _declared_historical_rows(node.text)
        if link.line not in self.rows[node.path]:
            return False, None
        message = link.raw_target
        try:
            commit = self._origin(node, link.line)
            if commit is None or link not in self.origin_links[(node.path, link.line)]:
                code = "historical-evidence-source-invalid"
            else:
                target = self._regular_blob(commit, link.target)
                if not target.is_regular_blob:
                    code = "historical-evidence-target-missing"
                    # A row that blames to a parentless root may predate a
                    # history reset: its target is unprovable, and still fails.
                    # A shallow boundary or a graft only looks parentless.
                    shallow = self._git("rev-parse", "--is-shallow-repository")
                    raw = self._git(
                        "--no-replace-objects", "cat-file", "commit", commit
                    )
                    if (
                        shallow.returncode == 0
                        and shallow.stdout.strip() == b"false"
                        and raw.returncode == 0
                        and not any(
                            line.startswith(b"parent ")
                            for line in raw.stdout.split(b"\n\n", 1)[0].splitlines()
                        )
                    ):
                        message = (
                            f"{link.raw_target} (row blames to parentless root "
                            f"{commit[:12]}; earlier history is unavailable)"
                        )
                else:
                    size = self._git("cat-file", "-s", target.object_id)
                    if size.returncode or int(size.stdout) > _MAX_ANCHOR_BYTES:
                        code = "historical-evidence-target-invalid"
                    elif (
                        link.fragment
                        and link.target.suffix == ".md"
                        and classify_path(link.target, self.registry)
                        in {None, *FALLBACK_PROFILE_IDS}
                    ):
                        code = "historical-evidence-target-unadmitted"
                    elif link.fragment:
                        headings = ()
                        if link.target.suffix == ".md":
                            shown = self._git("cat-file", "blob", target.object_id)
                            headings = (
                                _headings(shown.stdout.decode("utf-8"))
                                if shown.returncode == 0
                                and len(shown.stdout) <= _MAX_ANCHOR_BYTES
                                else None
                            )
                        code = (
                            None
                            if headings is not None and link.fragment in headings
                            else "historical-evidence-anchor-missing"
                        )
                    else:
                        code = None
        except (
            OSError,
            ValueError,
            TypeError,
            UnicodeError,
            FrontmatterError,
            OperationsAuthorityError,
        ):
            code = "historical-evidence-source-invalid"
        return True, _finding(link, code, message) if code else None


_RETIRED_PACKAGE_DIRECTORY = re.compile(r"(?P<number>[0-9]{4})-[a-z0-9-]+")


def _checked_root_registry(root: pathlib.Path):
    """The checked root's own Registry, or None when it is missing or invalid."""

    from scripts.lib.document_governance.registry import RegistryError

    try:
        return load_registry(pathlib.Path(root) / "docs/99.templates/registry.json")
    except RegistryError, OSError, ValueError:
        return None


def _reserved_spec_numbers(registry) -> frozenset[int]:
    """Retired Spec numbers of the checked root; nothing without its Registry."""

    space = registry.identity_spaces.get("spec") if registry is not None else None
    return frozenset(space.reserved_history) if space is not None else frozenset()


def _is_terminal_task(
    node: DocumentNode, registry, path_registry: DocumentRegistry | None = None
) -> bool:
    """A Task by its Registry path profile whose own or row-derived status is
    terminal under the checked root's Registry; never without that Registry."""

    if registry is None or classify_path(node.path, path_registry) != "task":
        return False
    terminal = frozenset(registry.lifecycle_terminal_statuses.get("task", ()))
    status = node.metadata.get("status")
    if status is None:
        from scripts.lib.document_governance.spec_packages import (
            SpecPackageError,
            _execution_item_rows,
            _item_status_summary,
        )

        try:
            body = frontmatter_record_from_text(
                pathlib.Path(node.path.as_posix()), node.text
            ).body
            items = _execution_item_rows(body, registry, node.path)
        except FrontmatterError, SpecPackageError, ValueError:
            return False
        if not items:
            return False
        status = _item_status_summary([row[4] for row in items], terminal)
    return status in terminal


# Package roots whose numbered directories carry a Registry identity space.
_PACKAGE_ROOTS = {
    ("docs", "03.specs"): "spec",
    ("docs", "90.references", "03.data"): "data",
    ("docs", "90.references", "01.research"): "research",
    ("docs", "90.references", "02.audits"): "audit",
}


def _reserved_package_numbers(registry) -> dict[str, frozenset[int]]:
    """Retired numbers per package identity space; nothing without a Registry."""

    if registry is None:
        return {}
    return {
        space: frozenset(registry.identity_spaces[space].reserved_history)
        for space in _PACKAGE_ROOTS.values()
        if space in registry.identity_spaces
    }


def _links_into_retired_package(
    link: DocumentLink, reserved: dict[str, frozenset[int]]
) -> bool:
    parts = numbered_path(link.target).parts
    for root, space in _PACKAGE_ROOTS.items():
        if len(parts) > len(root) and parts[: len(root)] == root:
            match = _RETIRED_PACKAGE_DIRECTORY.fullmatch(parts[len(root)])
            return match is not None and int(match.group("number")) in reserved.get(
                space, frozenset()
            )
    return False


# documentation-protocol.md Link types: the inline-link title carries the
# type; an untitled link is normative or navigation. Registry common.link_types
# owns the names (a test keeps them equal).
LINK_TYPES = frozenset({"normative", "evidence", "historical", "navigation"})
_LINK_TITLE = r"""(?:"(?P<dq>[^"]*)"|'(?P<sq>[^']*)'|\((?P<pq>[^()]*)\))"""
# A link may wrap inside a paragraph, and its text may hold one bracket pair.
_TITLED_LINK = re.compile(
    r"(?<!!)\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(\s*<?(?P<dest>[^\s<>]+?)>?\s+"
    + _LINK_TITLE
    + r"\s*\)"
)
_TITLED_DEFINITION = re.compile(
    r"^ {0,3}\[[^\]]+\]:\s*<?(?P<dest>[^\s<>]+?)>?\s+" + _LINK_TITLE + r"\s*$",
    re.MULTILINE,
)
_COMMIT_PINNED_URL = re.compile(r"^https://\S+/[0-9a-f]{40}(?:[/#?]|$)")


def _markdown_title(match: re.Match[str]) -> str:
    return next(match[name] for name in ("dq", "sq", "pq") if match[name] is not None)


def _semantic_relations() -> frozenset[str]:
    from scripts.lib.document_governance.common_document import load_contract

    return frozenset(load_contract()["relation_kinds"])


def _link_title_axes(
    title: str | None, relations: frozenset[str]
) -> tuple[str | None, str | None] | None:
    """Read a semantic relation and optional independent legacy category."""
    if title is None:
        return None, None
    if title in LINK_TYPES:
        return None, title
    if title in relations:
        return title, None
    parts = title.split()
    if len(parts) == 2 and parts[0] in relations and parts[1] in LINK_TYPES:
        return parts[0], parts[1]
    return None


def _paragraphs(text: str) -> Iterable[tuple[int, str]]:
    """Yield each unfenced paragraph with its first line number."""

    start, lines = 0, []
    for line_no, line in _unfenced_lines(text):
        if line.strip():
            if not lines:
                start = line_no
            lines.append(_without_inline_code(line))
            continue
        if lines:
            yield start, "\n".join(lines)
            start, lines = 0, []
    if lines:
        yield start, "\n".join(lines)


def _link_type_findings(
    block: str, relations: frozenset[str] | None = None
) -> Iterable[tuple[str, str]]:
    if relations is None:
        relations = _semantic_relations()
    matches = [*_TITLED_LINK.finditer(block), *_TITLED_DEFINITION.finditer(block)]
    for match in matches:
        if _is_escaped(match.string, match.start()):
            continue
        title = _markdown_title(match)
        axes = _link_title_axes(title, relations)
        if axes is None:
            yield "link-type-unknown", title
            continue
        relation, category = axes
        if relation == "cites" and category == "normative":
            yield "link-relation-authority", title
        if relation and relation != "cites" and _URL.match(match["dest"]):
            yield "link-relation-external", title
        if category == "evidence" and not _COMMIT_PINNED_URL.match(match["dest"]):
            yield "link-evidence-unpinned", match["dest"]


def _ids(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value,)
    if isinstance(value, (list, tuple)):
        return tuple(item for item in value if isinstance(item, str))
    return ()


def relation_lookup(
    graph: DocumentGraph, target: pathlib.PurePosixPath
) -> dict[str, tuple[str, ...]]:
    """Derive one document's reverse relations from the forward records.

    children: documents whose `parent_ids` name the target (Structural
    Ownership and Constraint); successors: documents whose `supersedes` names
    it; consumers: documents with an untitled, `normative` or named dependency link to it
    (Authority; an untitled link may also be navigation, which a reviewer
    tells apart), excluding citations and explicit nonnormative categories;
    impact: the transitive closure over children and consumers
    (Change Impact).
    """

    by_id: dict[str, pathlib.PurePosixPath] = {}
    for node in graph.nodes:
        for artifact in _ids(node.metadata.get("artifact_id")):
            by_id[artifact] = node.path
    children: dict[pathlib.PurePosixPath, set[pathlib.PurePosixPath]]
    children = collections.defaultdict(set)
    successors: dict[pathlib.PurePosixPath, set[pathlib.PurePosixPath]]
    successors = collections.defaultdict(set)
    for node in graph.nodes:
        for key, edges in (("parent_ids", children), ("supersedes", successors)):
            for artifact in _ids(node.metadata.get(key)):
                if artifact in by_id:
                    edges[by_id[artifact]].add(node.path)
    paths = {node.path for node in graph.nodes}

    def document(linked: pathlib.PurePosixPath) -> pathlib.PurePosixPath:
        # A folder link reaches the folder's README.
        readme = linked / "README.md"
        return readme if linked not in paths and readme in paths else linked

    relations = _semantic_relations()
    consumers: dict[pathlib.PurePosixPath, set[pathlib.PurePosixPath]]
    consumers = collections.defaultdict(set)
    for link in _links_with_commonmark(graph):
        linked = document(link.target)
        if link.source == linked:
            continue
        axes = _link_title_axes(link.title, relations)
        if axes is not None and (
            axes[0] == "cites" or axes[1] in LINK_TYPES - {"normative"}
        ):
            continue
        consumers[linked].add(link.source)

    def ordered(paths: Iterable[pathlib.PurePosixPath]) -> tuple[str, ...]:
        return tuple(sorted(path.as_posix() for path in paths))

    seen: set[pathlib.PurePosixPath] = set()
    queue = collections.deque([target])
    while queue:
        current = queue.popleft()
        for dependent in children[current] | consumers[current]:
            if dependent != target and dependent not in seen:
                seen.add(dependent)
                queue.append(dependent)
    return {
        "children": ordered(children[target]),
        "successors": ordered(successors[target]),
        "consumers": ordered(consumers[target]),
        "impact": ordered(seen),
    }


def inbound_link_lookup(
    graph: DocumentGraph,
    target: pathlib.PurePosixPath,
    registry: DocumentRegistry,
) -> dict[str, tuple[str, ...]]:
    """Group present local references, including links with no known title."""
    declared = registry.common["link_types"]
    if not isinstance(declared, Mapping):
        raise ValueError("Registry link_types must be a mapping")
    by_type: dict[str, set[str]] = {name: set() for name in declared}
    by_type["untitled"] = set()
    relations = _semantic_relations()
    document_paths = {node.path for node in graph.nodes}

    def record(
        source: pathlib.PurePosixPath, linked: pathlib.PurePosixPath, title: str | None
    ) -> None:
        if source != target and (
            linked == target
            or (linked not in document_paths and linked / "README.md" == target)
        ):
            axes = _link_title_axes(title, relations)
            relation, category = axes if axes is not None else (None, None)
            if relation is not None:
                by_type.setdefault(relation, set()).add(source.as_posix())
            if relation == "cites" and category == "normative":
                category = None
            if category is not None or relation is None:
                by_type.get(category or "untitled", by_type["untitled"]).add(
                    source.as_posix()
                )

    for link in _links_with_commonmark(graph):
        record(link.source, link.target, link.title)
    return {
        f"inbound_{name}": tuple(sorted(paths))
        for name, paths in sorted(by_type.items())
    }


def check_alignment(graph: DocumentGraph) -> list[LinkFinding]:
    """Validate current local links, anchors, and old templates.

    A terminal Task body is immutable execution evidence, so a link it holds
    into a Spec package deleted afterwards cannot be repaired. Such a link is
    excused only when the checked root's Registry reserves that package's
    number; any other missing target still fails.
    """

    findings: list[LinkFinding] = [
        finding
        for finding in graph.input_findings
        if finding.code != "document-path-normalization-collision"
        or graph.selected_paths is None
        or pathlib.PurePosixPath(finding.path) in graph.selected_paths
    ]
    nodes = _node_map(graph)
    canonical_paths = collections.Counter(_nfc_path(path) for path in nodes)
    path_registry = graph.registry or load_registry()
    relations = _semantic_relations()
    evidence_links = _HistoricalEvidenceLinks(graph, nodes, path_registry)
    root_registry = None
    registry_loaded = False
    reserved: dict[str, frozenset[int]] = {}
    terminal_tasks: dict[pathlib.PurePosixPath, bool] = {}
    for link in _links_with_commonmark(graph):
        if graph.selected_paths is not None and link.source not in graph.selected_paths:
            continue
        if link.absolute:
            findings.append(_finding(link, "absolute-local-link", link.raw_target))
            continue
        if link.outside_repository:
            findings.append(_finding(link, "link-outside-repository", link.raw_target))
            continue
        if link.has_unsafe_target:
            findings.append(_finding(link, "unsafe-local-link", link.raw_target))
        if canonical_paths[_nfc_path(link.target)] > 1:
            findings.append(_finding(link, "ambiguous-link-target", link.raw_target))
            continue
        resolved_target = link.target
        target_path, target_error = _regular_target(graph, resolved_target)
        if target_path is None and target_error == "missing-link-target":
            historical_target = _historical_operations_target(
                graph, nodes, link, path_registry
            )
            if historical_target is not None:
                resolved_target = historical_target
                target_path, target_error = _regular_target(graph, resolved_target)
        if target_path is None:
            if target_error == "missing-link-target":
                historical, finding = evidence_links.missing_finding(link)
                if historical:
                    if finding is not None:
                        findings.append(finding)
                    continue
                source = nodes.get(link.source)
                if source is not None:
                    if not registry_loaded:
                        registry_loaded = True
                        root_registry = graph.registry or _checked_root_registry(
                            graph.repo_root
                        )
                        reserved = _reserved_package_numbers(root_registry)
                    if link.source not in terminal_tasks:
                        terminal_tasks[link.source] = _is_terminal_task(
                            source, root_registry, path_registry
                        )
                    if terminal_tasks[link.source] and _links_into_retired_package(
                        link, reserved
                    ):
                        continue
            findings.append(
                _finding(link, target_error or "missing-link-target", link.raw_target)
            )
            continue
        if link.fragment:
            headings, heading_error = _target_headings(graph, nodes, resolved_target)
            if heading_error is not None:
                findings.append(_finding(link, heading_error, link.raw_target))
            elif headings is not None and link.fragment not in headings:
                findings.append(_finding(link, "missing-link-anchor", link.raw_target))
    for node in _checked_nodes(graph):
        for line_no, block in _paragraphs(node.text):
            findings.extend(
                LinkFinding(f"{node.path.as_posix()}:{line_no}", code, message)
                for code, message in _link_type_findings(block, relations)
            )
        for line_no, line in _unfenced_lines(node.text):
            if "operation.template.md" in line:
                findings.append(
                    LinkFinding(
                        f"{node.path.as_posix()}:{line_no}",
                        "removed-template-name",
                        "operation.template.md",
                    )
                )
    return sorted(set(findings))


def _link_targets(graph: DocumentGraph, source: pathlib.PurePosixPath) -> set[str]:
    return {
        link.target.as_posix()
        for link in graph.links
        if link.source == source and not link.outside_repository
    }


def traceability_pair_total(graph: DocumentGraph) -> int:
    catalog = pathlib.PurePosixPath(
        "docs/05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md"
    )
    node = _node_map(graph).get(catalog)
    return 0 if node is None else len(_CATALOG_PAIR.findall(node.text))


def removed_template_mention_total(graph: DocumentGraph) -> int:
    return sum(
        1
        for node in graph.nodes
        for _, line in _unfenced_lines(node.text)
        if "operation.template.md" in line
    )


def check_traceability(graph: DocumentGraph) -> list[LinkFinding]:
    """Validate reciprocal Stage 03/05 routing and every catalog OPER/RUN pair."""

    findings: list[LinkFinding] = list(graph.input_findings)
    nodes = _node_map(graph)
    specs = pathlib.PurePosixPath("docs/03.specs/README.md")
    operations = pathlib.PurePosixPath("docs/05.operations/README.md")
    catalog = pathlib.PurePosixPath(
        "docs/05.operations/02.policies/01.common/0006-infrastructure-optimization-governance.md"
    )
    for path in (specs, operations, catalog):
        if path not in nodes:
            findings.append(
                LinkFinding(
                    path.as_posix(), "traceability-file-missing", path.as_posix()
                )
            )
    if specs in nodes and operations.as_posix() not in _link_targets(graph, specs):
        findings.append(
            LinkFinding(
                specs.as_posix(), "operations-index-link-missing", operations.as_posix()
            )
        )
    if operations in nodes and specs.as_posix() not in _link_targets(graph, operations):
        findings.append(
            LinkFinding(
                operations.as_posix(), "spec-index-link-missing", specs.as_posix()
            )
        )
    catalog_node = nodes.get(catalog)
    if catalog_node is not None:
        for oper_raw, run_raw in _CATALOG_PAIR.findall(catalog_node.text):
            for role, raw in (("OPER", oper_raw), ("RUN", run_raw)):
                resolved = _normalized_target(catalog, raw)
                if resolved is None:
                    findings.append(
                        LinkFinding(
                            catalog.as_posix(),
                            "catalog-target-invalid",
                            f"{role}:{raw}",
                        )
                    )
                    continue
                target, _, _, outside = resolved
                target_path, _ = _regular_target(graph, target)
                if outside or target_path is None:
                    findings.append(
                        LinkFinding(
                            catalog.as_posix(),
                            "catalog-target-missing",
                            f"{role}:{raw}",
                        )
                    )
    return sorted(set(findings))


def _entrypoint_target(
    graph: DocumentGraph, source: pathlib.PurePosixPath, raw: str
) -> pathlib.PurePosixPath | None:
    """Normalize routing spellings only; never fetch a URL or resolve a path."""

    value = urllib.parse.unquote(html.unescape(raw)).replace("\\", "/").casefold()
    if _URL.match(value) or value.startswith("//"):
        try:
            url = urllib.parse.urlsplit(value)
        except ValueError:
            return None
        if url.scheme == "file" and url.hostname in {None, "localhost"}:
            value = url.path
        else:
            # Explicit identity keeps offline/source-only graphs deterministic.
            own = "/buenhyden/hy-home.docker/"
            if not url.path.startswith(own):
                return None
            tail = url.path[len(own) :]
            if url.hostname == "github.com" and tail.startswith(("blob/", "raw/")):
                tail = tail.split("/", 1)[1]
            elif url.hostname != "raw.githubusercontent.com":
                return None
            # Git refs may contain slashes; conservatively classify the docs
            # suffix without resolving the ref against a network or Git state.
            stage = re.search(r"/(docs/[0-9]{2}\.[^/]+(?:/.*)?)$", tail)
            if stage is None:
                return None
            value = stage[1]
    root = graph.repo_root.as_posix().casefold().rstrip("/") + "/"
    if value.startswith(root):
        value = value[len(root) :]
    resolved = _normalized_target(
        pathlib.PurePosixPath(source.as_posix().casefold()), value
    )
    if resolved is None:
        return None
    target = resolved[0]
    path = re.split(r"[?#]", value, maxsplit=1)[0]
    directory = len(target.parts) == 2 or (path.endswith("/") and not target.suffix)
    if target.name == "readme.md" or directory:
        return None
    return target


def check_entrypoint(graph: DocumentGraph) -> list[LinkFinding]:
    """Reject outside-docs individual stage links, retaining navigation routes.

    Fenced clickable forms are checked too; literal examples and provenance
    remain semantic review inputs, not mechanically inferred authority.
    """

    findings: list[LinkFinding] = list(graph.input_findings)
    for node in _checked_nodes(graph):
        if node.path.as_posix().casefold().startswith(f"{_DOC_ROOT}/"):
            continue
        lines = tuple(_unfenced_lines(node.text, include_fenced=True))
        destinations = list(_link_destinations(lines))
        destinations.extend(
            (number, "", match[1], None)
            for number, text in lines
            for match in re.finditer(
                r"<((?:https?|file)://[^<>\s]+)>", _without_inline_code(text), re.I
            )
        )
        for line, _, raw, _ in destinations:
            target = _entrypoint_target(graph, node.path, raw)
            if (
                target is not None
                and _STAGE_DIRECTORY.match(target.as_posix())
                and not target.is_relative_to(_WORKSPACE_POLICY_ROOT)
            ):
                findings.append(
                    LinkFinding(
                        f"{node.path.as_posix()}:{line}", "stage-link-outside-docs", raw
                    )
                )
    return sorted(set(findings))


_TREE_BRANCH = re.compile(r"(?:├──|└──|\|--|`--) ")
_NAVIGATION_IGNORED_CHILDREN = frozenset(
    {"README.md", "AGENTS.md", "CLAUDE.md", ".gitkeep"}
)


def _tracked_files(root: pathlib.Path) -> frozenset[str] | None:
    """Return the repository's tracked paths, or None when Git cannot list them."""

    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=False,
        capture_output=True,
    )
    if result.returncode:
        return None
    return frozenset(item for item in result.stdout.decode("utf-8").split("\0") if item)


def _direct_children(
    tracked: frozenset[str], directory: str
) -> tuple[set[str], set[str]]:
    """Split a directory's tracked children into (directories, files)."""

    prefix = f"{directory}/" if directory else ""
    directories: set[str] = set()
    files: set[str] = set()
    for path in tracked:
        if not path.startswith(prefix):
            continue
        rest = path[len(prefix) :]
        head, separator, _ = rest.partition("/")
        if separator:
            directories.add(head)
        elif head not in _NAVIGATION_IGNORED_CHILDREN:
            files.add(head)
    return directories, files


def _fenced_lines(text: str) -> Iterable[tuple[int, str]]:
    """Yield the lines inside fenced code blocks."""

    fence: str | None = None
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        marker = next((m for m in ("```", "~~~") if stripped.startswith(m)), None)
        if marker is not None and (fence is None or fence == marker):
            fence = None if fence else marker
            continue
        if fence is not None:
            yield line_no, line


def _navigation_destinations(node: DocumentNode) -> Iterable[tuple[int, str, str]]:
    """Include unused reference definitions in the router's destinations.

    The graph includes reference uses and HTML links; a router must also not
    hide descendant enumeration in an unused reference definition.
    """

    for line_no, line in _unfenced_lines(node.text):
        match = _REFERENCE_DEFINITION.match(line)
        if match:
            yield line_no, "", match.group(2)
        for start, end in _html_tag_spans(line):
            tag = line[start:end]
            if not tag.endswith(">"):
                continue
            for href in _html_href_values(tag):
                yield line_no, "", href


def _raw_label(lines: list[str], link: DocumentLink) -> str:
    """Recover a label whose inline code the link parser blanked."""

    if link.label.strip() or not 0 < link.line <= len(lines):
        return link.label
    match = re.search(
        r"\[([^\]]*)\]\(<?" + re.escape(link.raw_target), lines[link.line - 1]
    )
    return match.group(1) if match else link.label


def check_navigation(graph: DocumentGraph) -> list[LinkFinding]:
    """Keep a folder router's links to its direct children.

    A README whose directory holds only subdirectories (besides itself and a
    `.gitkeep`) routes readers one level down. Listing documents inside those
    children duplicates membership the children own and drifts as soon as a
    child changes, which is how the Stage 03 index came to carry Plan and Task
    rows. Links outside the router's own subtree are citations, not listings.
    """

    tracked = _tracked_files(graph.repo_root)
    if tracked is None:
        # Without the tracked tree no README can be classified; passing
        # silently would hide every router finding.
        return sorted(
            {
                *graph.input_findings,
                LinkFinding(
                    ".",
                    "navigation-tree-unavailable",
                    "git ls-files failed; folder routers cannot be classified",
                ),
            }
        )
    tracked_directories = {str(pathlib.PurePosixPath(path).parent) for path in tracked}
    tracked_directories |= {
        parent.as_posix()
        for path in tracked
        for parent in pathlib.PurePosixPath(path).parents
    }
    findings: list[LinkFinding] = list(graph.input_findings)
    for node in _checked_nodes(graph):
        if node.path.name != "README.md":
            continue
        directory = node.path.parent
        directory_text = "" if directory.as_posix() == "." else directory.as_posix()
        children, files = _direct_children(tracked, directory_text)
        router = bool(children) and not files
        source_lines = node.text.splitlines()
        destinations = [
            (link.line, _raw_label(source_lines, link), link.target)
            for link in graph.links
            if link.source == node.path
        ]
        for line_no, label, raw in _navigation_destinations(node):
            resolved = _normalized_target(node.path, raw)
            if resolved is not None:
                destinations.append((line_no, label, resolved[0]))
        where = f"{node.path.as_posix()}"
        for line_no, label, target in destinations:
            target_text = target.as_posix()
            folder_label = label.strip().strip("`*_ ")
            if folder_label.endswith("/"):
                folder = (
                    target.parent
                    if target.name == "README.md"
                    else target
                    if target_text in tracked_directories
                    else None
                )
                wanted = folder_label.rstrip("/")
                if folder is None or not (
                    wanted in {".", ".."}
                    or f"/{folder.as_posix()}".endswith(f"/{wanted}")
                ):
                    findings.append(
                        LinkFinding(
                            f"{where}:{line_no}",
                            "navigation-label-mismatch",
                            f"folder label {label.strip()} resolves to {target_text}",
                        )
                    )
            if (
                not router
                or target == directory
                # A workspace policy is a normative owner, not a child page.
                or target.is_relative_to(_WORKSPACE_POLICY_ROOT)
            ):
                continue
            try:
                parts = target.relative_to(directory).parts
            except ValueError:
                continue
            if len(parts) >= 2 and parts[1:] != ("README.md",):
                findings.append(
                    LinkFinding(
                        f"{where}:{line_no}",
                        "navigation-descendant-link",
                        f"folder router links inside a child: {target_text}",
                    )
                )
        if not router:
            continue
        branches = [
            (line_no, branch.start(), line[branch.end() :])
            for line_no, line in _fenced_lines(node.text)
            if (branch := _TREE_BRANCH.search(line)) is not None
        ]
        # Trees indent each level by a fixed width that varies between
        # diagrams (3 or 4 columns); the smallest nonzero indent is one level.
        unit = min((start for _, start, _ in branches if start), default=4)
        subtree_directories = {
            pathlib.PurePosixPath(path).name
            for path in tracked_directories
            if directory_text and path.startswith(f"{directory_text}/")
        }
        for line_no, start, rest in branches:
            depth = start // unit + 1
            name = rest.split("#", 1)[0].strip().split(" ")[0]
            if (
                depth >= 2
                and name
                and not name.endswith("/")
                and name != "README.md"
                and name not in subtree_directories
                and "<" not in name
            ):
                findings.append(
                    LinkFinding(
                        f"{where}:{line_no}",
                        "navigation-descendant-tree",
                        f"folder router tree names a file inside a child: {name}",
                    )
                )
    return sorted(set(findings))


def check_language(graph: DocumentGraph) -> list[LinkFinding]:
    """Hold every document to the language its Registry profile declares.

    Full and global-rule runs judge the corpus; a changed run judges its
    affected consumers. A profile with no declared language, such as a Stage
    98 record or a generated adapter, is not judged.
    """

    registry = graph.registry or load_registry()
    findings: list[LinkFinding] = list(graph.input_findings)
    for node in _checked_nodes(graph):
        profile_id = classify_path(node.path.as_posix(), registry)
        declared = registry.profiles.get(profile_id or "", {}).get("language")
        if not isinstance(declared, str):
            continue
        reason = language_mismatch(node.text, declared)
        if reason is not None:
            findings.append(
                LinkFinding(node.path.as_posix(), "document-language-mismatch", reason)
            )
    return sorted(set(findings))


_COMMAND_FENCE_LANGUAGES = frozenset({"", "bash", "sh", "shell", "console", "zsh"})
_ILLUSTRATIVE_COMMAND_MARKER = "# doc-paths: illustrative"
# Operator-created private inputs: secret files and the LAB env file
# (`labs/.env`, POL-0078; its tracked counterpart is `labs/.env.example`).
_COMMAND_PATHS_UNTRACKED_BY_DESIGN = ("secrets/", "labs/.env")
_COMMAND_PATH_PLACEHOLDERS = "<>${}*"
_COMMAND_PATH_TOKEN = re.compile(
    r"(?<![\w./-])\.?/?([A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)+)"
)


def _command_blocks(text: str) -> Iterable[tuple[int, tuple[str, ...]]]:
    """Yield the first content line number and body of each command fence."""

    fence: str | None = None
    language = ""
    start = 0
    buffer: list[str] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        marker = (
            "```"
            if stripped.startswith("```")
            else "~~~"
            if stripped.startswith("~~~")
            else None
        )
        if marker is None:
            if fence is not None:
                buffer.append(line)
            continue
        if fence is None:
            fence = marker
            language = stripped[len(marker) :].strip().lower()
            start = line_no + 1
            buffer = []
            continue
        if fence == marker:
            if language in _COMMAND_FENCE_LANGUAGES:
                yield start, tuple(buffer)
            fence = None
            language = ""
            buffer = []


def _task_status(node: DocumentNode, registry) -> object:
    """A Task's lifecycle status, derived from its items when it has them.

    A multi-item Task declares no frontmatter status; its status is the item
    summary Stage 03 validation derives. An unreadable item table yields no
    status, so the Task stays checked rather than exempt.
    """

    status = node.metadata.get("status")
    if status is not None:
        return status
    from scripts.lib.document_governance import spec_packages

    try:
        body = frontmatter_record_from_text(node.path.as_posix(), node.text).body
        rows = spec_packages._execution_item_rows(body, registry, node.path)
    except FrontmatterError, spec_packages.SpecPackageError:
        return None
    if not rows:
        return None
    return spec_packages._item_status_summary(
        [row[4] for row in rows],
        frozenset(registry.lifecycle_terminal_statuses.get("task", ())),
    )


def check_commands(graph: DocumentGraph) -> list[LinkFinding]:
    """Report a fenced command that names a repository path nothing resolves.

    A reader runs what a command block says. When the block names a script the
    tree no longer carries, the document sends them at a path that cannot be
    opened, and no link check sees it because a fenced line is not a link.

    Only the repository's own top-level surfaces are candidates, so a URL, a
    flag, or an unrelated word with a slash is not read as a path. `secrets/`
    is excluded because those files are created by the operator and are
    untracked by design. A terminal Task, as the Registry path profile classifies
    it, is excluded too: its body is immutable
    execution evidence, so it may name a script a later change retired and it
    cannot be edited to satisfy a check. A block whose paths are illustrative
    rather than runnable declares that on its own first line with the stated
    marker, which keeps the exemption visible in the document instead of in a
    predicate.
    """

    root = graph.repo_root
    surfaces = {entry.name for entry in root.iterdir()} if root.is_dir() else set()
    registry = graph.registry or load_registry()
    terminal_task_statuses = registry.lifecycle_terminal_statuses["task"]
    findings: list[LinkFinding] = []
    for node in _checked_nodes(graph):
        # The Registry path profile, not a self-declared `type`, makes a Task.
        if (
            classify_path(node.path.as_posix(), registry) == "task"
            and _task_status(node, registry) in terminal_task_statuses
        ):
            continue
        for start, lines in _command_blocks(node.text):
            if any(line.strip() == _ILLUSTRATIVE_COMMAND_MARKER for line in lines):
                continue
            for offset, line in enumerate(lines):
                if line.lstrip().startswith("#"):
                    continue
                for match in _COMMAND_PATH_TOKEN.finditer(line):
                    token = match.group(1).rstrip(".,;:)")
                    if any(char in token for char in _COMMAND_PATH_PLACEHOLDERS):
                        continue
                    if token.split("/", 1)[0] not in surfaces:
                        continue
                    if token.startswith(_COMMAND_PATHS_UNTRACKED_BY_DESIGN):
                        continue
                    if (root / token).exists():
                        continue
                    findings.append(
                        LinkFinding(
                            path=f"{node.path}:{start + offset}",
                            code="document-command-path-missing",
                            message=(
                                f"fenced command names {token}, which the tree "
                                "does not carry"
                            ),
                        )
                    )
    return sorted(set(findings))


def check_direction(graph: DocumentGraph) -> list[LinkFinding]:
    """Apply the adopted reference contract: durable sources never reach temporary artifacts.

    A pre-existing temporary-source reference listed exactly in the local
    adoption binding is reported with severity `pending`, never as a pass.
    """

    from scripts.lib.document_governance import reference_direction

    selected = (
        None
        if graph.selected_paths is None
        else frozenset(str(path) for path in graph.selected_paths)
    )
    try:
        # The CommonMark supplement carries shortcut references the regex misses.
        links = {
            (link.source, link.target, link.fragment, link.line): link
            for link in (*graph.links, *(graph.commonmark_links or ()))
        }
        errors, pending = reference_direction.evaluate(
            graph.repo_root, graph.nodes, tuple(links.values()), selected
        )
    except reference_direction.ReferenceContractError as error:
        return [
            LinkFinding(
                reference_direction.ADOPTION_PATH,
                "reference-contract-invalid",
                str(error),
            )
        ]
    return [LinkFinding(path, code, message) for path, code, message in errors] + [
        LinkFinding(path, code, message, severity="pending")
        for path, code, message in pending
    ]


MODE_HANDLERS = {
    "traceability": check_traceability,
    "direction": check_direction,
    "alignment": check_alignment,
    "entrypoint": check_entrypoint,
    "commands": check_commands,
    "navigation": check_navigation,
    "language": check_language,
}


def run_mode(mode: str, graph: DocumentGraph) -> list[LinkFinding]:
    """Run one registered link mode or reject the unknown mode."""

    try:
        handler = MODE_HANDLERS[mode]
    except KeyError as error:
        raise ValueError(f"unsupported link-check mode: {mode}") from error
    if graph.selected_paths == frozenset():
        return list(graph.input_findings)
    findings = handler(graph)
    if graph.selected_paths is None:
        return findings
    selected = {path.as_posix() for path in graph.selected_paths}
    checked: list[LinkFinding] = []
    for finding in findings:
        source, separator, line = finding.path.rpartition(":")
        if (
            finding in graph.input_findings
            or finding.path == "."
            or finding.path in selected
            or (separator and line.isdecimal() and source in selected)
        ):
            checked.append(finding)
    return checked
