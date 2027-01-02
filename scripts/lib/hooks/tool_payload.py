"""Normalize native edit payloads for both policy and post-edit checks."""

from __future__ import annotations

import json
import os
import re
import stat
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

EDIT_TOOLS = frozenset(
    {"Write", "Edit", "MultiEdit", "NotebookEdit", "apply_patch", "ApplyPatch"}
)
MAX_PAYLOAD_BYTES = 1024 * 1024
MAX_TARGETS = 256
MAX_EXEC_PATCH_CALLS = 64
MEMORY_STORE_DIRECTORY = ".workspace-memory"
FORBIDDEN_AGENT_DIRS = frozenset(
    {".agent", ".gemini", ".cursor", ".windsurf", ".workspace"}
)
FORBIDDEN_INSTRUCTION_FILES = frozenset(
    {"GEMINI.md", "AGENTS.override.md", "CLAUDE.local.md", "CODEX.md"}
)
MAX_MCP_STRINGS = 10_000
MAX_MCP_DEPTH = 32
# A key ending like this holds a path, so a bare name there counts as one.
_PATH_KEY = re.compile(
    r"(?i)(?:path|file|filename|dir|director(?:y|ies)|folder|uri)s?$"
)
_URL = re.compile(r"[A-Za-z][A-Za-z0-9+.-]+://")
_GLOB_KEYS = frozenset({"glob", "filePattern", "file_pattern", "include"})
# `includePaths`, `exclude_paths` and the like hold selection patterns.
_PATTERN_PATHS_KEY = re.compile(r"(?i)(?:include|exclude|select)_?paths$")
_SESSION_SCRATCHPAD = re.compile(r"/tmp/claude-\d+/[^/]+/[^/]+/scratchpad/[^/].*")
_ANTIGRAVITY_CONVERSATION_ID = re.compile(r"[A-Za-z0-9._-]{1,128}")


class PayloadError(ValueError):
    """An edit cannot safely be mapped to repository targets."""


def _is_antigravity_artifact(path: str) -> bool:
    """Allow Antigravity's own conversation artifact directory when both env vars are set."""
    app_data = os.environ.get("ANTIGRAVITY_APP_DATA_DIR", "")
    conv_id = os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "")
    if not app_data or not conv_id:
        return False
    if not _ANTIGRAVITY_CONVERSATION_ID.fullmatch(conv_id) or conv_id in {".", ".."}:
        return False
    app_pure = PurePosixPath(app_data)
    if (
        not app_pure.is_absolute()
        or app_pure.as_posix() != app_data
        or ".." in app_pure.parts
    ):
        return False
    brain_dir = app_pure / "brain" / conv_id
    pure = PurePosixPath(path)
    if not pure.is_relative_to(brain_dir) or pure == brain_dir:
        return False
    # Reject symlink components between brain_dir and the target so an artifact
    # path cannot redirect outside the conversation brain directory.
    current = Path(app_pure.as_posix())
    for part in pure.relative_to(app_pure).parts:
        current = current / part
        try:
            metadata = current.lstat()
        except FileNotFoundError:
            break
        if stat.S_ISLNK(metadata.st_mode):
            return False
    return True


def _repository_edit(root: Path, path: str) -> bool:
    """A session scratchpad or Antigravity conversation artifact directory is
    outside edit policy, unless the repository itself lives there: a path
    inside the project root is always guarded."""
    pure = PurePosixPath(path)
    if pure.as_posix() != path or ".." in pure.parts:
        return True
    if pure.is_relative_to(PurePosixPath(root.as_posix())):
        return True
    if _SESSION_SCRATCHPAD.fullmatch(path):
        return False
    return not _is_antigravity_artifact(path)


def decode_payload(raw: str) -> dict[str, object]:
    if len(raw.encode("utf-8")) > MAX_PAYLOAD_BYTES:
        raise PayloadError("hook payload exceeds byte limit")
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError) as error:
        raise PayloadError("hook payload is invalid JSON") from error
    if not isinstance(data, dict):
        raise PayloadError("hook payload must be an object")
    return data


def _relative_target(root: Path, value: str) -> str:
    if (
        not value
        or len(value.encode("utf-8")) > 4096
        or "\\" in value
        or any(ord(c) < 32 or ord(c) == 127 for c in value)
    ):
        raise PayloadError("unsafe changed path: invalid path bytes")
    candidate = PurePosixPath(value)
    if candidate.as_posix() != value or ".." in candidate.parts:
        raise PayloadError("unsafe changed path: noncanonical path")
    if candidate.is_absolute():
        try:
            candidate = candidate.relative_to(root)
        except ValueError as error:
            raise PayloadError("unsafe changed path: outside project root") from error
    if not candidate.parts:
        raise PayloadError("unsafe changed path: target is project root")
    if candidate.parts[0] == MEMORY_STORE_DIRECTORY:
        raise PayloadError("the shared memory store is written only by the memory CLI")
    effective_parts = (
        candidate.parts[2:]
        if len(candidate.parts) >= 3 and candidate.parts[0] == ".worktrees"
        else candidate.parts
    )
    if effective_parts:
        if effective_parts[0] in FORBIDDEN_AGENT_DIRS:
            raise PayloadError(
                f"forbidden surface '{effective_parts[0]}': strictly 3 agent dirs (.agents, .claude, .codex) are allowed; remove or move under .agents/"
            )
        if (
            len(effective_parts) >= 2
            and effective_parts[0] == "docs"
            and effective_parts[1] == "02.architecture"
        ):
            raise PayloadError(
                "forbidden retired path 'docs/02.architecture': place design specs in docs/03.specs/<pkg>/design.md or workspace architecture in docs/00.workspace/02.architecture/"
            )
        if effective_parts[-1] in FORBIDDEN_INSTRUCTION_FILES:
            raise PayloadError(
                f"forbidden instruction file '{effective_parts[-1]}': strictly 2 instruction files (AGENTS.md, CLAUDE.md) are allowed"
            )
    current = root
    for index, part in enumerate(candidate.parts):
        current = current / part
        try:
            metadata = current.lstat()
        except FileNotFoundError:
            break
        if stat.S_ISLNK(metadata.st_mode):
            raise PayloadError("unsafe changed path: symlink component")
        final = index == len(candidate.parts) - 1
        if not final and not stat.S_ISDIR(metadata.st_mode):
            raise PayloadError("unsafe changed path: non-directory parent")
        if final and (not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1):
            raise PayloadError("unsafe changed path: non-regular or hardlinked target")
    return candidate.as_posix()


def _patch_edits(command: object) -> list[tuple[str, str]]:
    if not isinstance(command, str):
        raise PayloadError("patch input must contain a command string")
    # Native patch records use LF; Unicode separators remain filename/content bytes.
    # Rust trim uses Unicode White_Space; Python also strips C0 U+001C–001F.
    native_whitespace = (
        "\t\n\v\f\r \x85\xa0\u1680"
        "\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a"
        "\u2028\u2029\u202f\u205f\u3000"
    )
    lines = command.replace("\r\n", "\n").strip(native_whitespace).split("\n")
    if not lines or lines[0] != "*** Begin Patch" or lines[-1] != "*** End Patch":
        raise PayloadError("patch envelope is invalid")
    edits: list[tuple[str, str]] = []
    targets: list[str] = []
    added: list[str] = []
    operation = ""
    body_started = False
    has_content = False
    end_of_file = False

    def finish() -> None:
        if operation == "*** Update File: " and not has_content:
            raise PayloadError("patch update has no body")
        if len(edits) + len(targets) > MAX_TARGETS:
            raise PayloadError("too many edit targets")
        replacement = "\n".join(added)
        edits.extend((path, replacement) for path in targets)

    for line in lines[1:-1]:
        header = next(
            (
                prefix
                for prefix in (
                    "*** Add File: ",
                    "*** Update File: ",
                    "*** Delete File: ",
                )
                if line.startswith(prefix)
            ),
            None,
        )
        if header:
            finish()
            targets = [line[len(header) :]]
            added = []
            operation = header
            body_started = False
            has_content = False
            end_of_file = False
        elif (
            line.startswith("*** Move to: ")
            and len(targets) == 1
            and operation == "*** Update File: "
            and not body_started
        ):
            targets.append(line[len("*** Move to: ") :])
        elif targets and operation != "*** Delete File: " and line.startswith("+"):
            if end_of_file:
                raise PayloadError("patch body follows end-of-file marker")
            added.append(line[1:])
            body_started = has_content = True
        elif operation == "*** Update File: " and (
            line == "@@" or line.startswith("@@ ")
        ):
            if body_started and not has_content:
                raise PayloadError("patch contains an empty hunk")
            body_started = True
            has_content = end_of_file = False
        elif operation == "*** Update File: " and line == "*** End of File":
            if not has_content or end_of_file:
                raise PayloadError("patch has a misplaced end-of-file marker")
            end_of_file = True
        elif operation == "*** Update File: " and (
            not line or line.startswith(("-", " "))
        ):
            if end_of_file:
                raise PayloadError("patch body follows end-of-file marker")
            body_started = has_content = True
        else:
            raise PayloadError("patch contains an unsupported or misplaced record")
    finish()
    return edits


_EXEC_PATCH_CALL = re.compile(
    r'tools\s*\.\s*apply_patch\s*\(\s*(?:"((?:[^"\\\n]|\\.)*)"|`([^`\\$]*)`)\s*\)'
)


_EXEC_TOOLS_MISUSE = re.compile(r"\btools\b(?!\s*\.\s*[A-Za-z_$][\w$]*\s*\()")
_EXEC_ESCAPE = re.compile(r"\\[ux]")
# Rare words only: common words (`this`, `call`, `apply`) would deny ordinary
# shell commands and commit messages, and no word list can stop deliberate
# obfuscation, which is the same residual as a shell write via exec_command.
_EXEC_DYNAMIC = re.compile(
    r"\b(?:eval|Function|constructor|globalThis|Reflect|Proxy|setTimeout"
    r"|setInterval|prototype|__proto__|__defineGetter__|__lookupGetter__)\b"
)


def _exec_patches(source: object) -> list[str]:
    """Patch envelopes inside a Codex code-mode `exec` call.

    Codex 0.167 sends every tool through one `exec` custom tool whose input is
    JavaScript calling `tools.apply_patch("*** Begin Patch\\n...")`. Every
    `apply_patch` reference must be such a call with one double-quoted
    JSON-compatible or plain template literal. Every other `apply_patch`
    reference, any non-call use of `tools`, a `\\u`/`\\x` escape and a few rare
    code-building words are denied. This covers the literal call form Codex
    emits; it is a best-effort lexical check, not a JavaScript parser or a
    sandbox. Deliberately obfuscated code (string-built property names, the
    global object) and shell writes through `tools.exec_command` or any other
    runtime file API stay unseen, as accepted residuals.
    """
    code = source if isinstance(source, str) else None
    if isinstance(source, dict):
        strings = [value for value in source.values() if isinstance(value, str)]
        code = next(
            (source[k] for k in ("input", "code") if isinstance(source.get(k), str)),
            strings[0] if len(strings) == 1 else None,
        )
    if code is None:
        # An unrecognized input shape could carry a patch this hook cannot see.
        raise PayloadError("exec input shape is not recognized")
    # Only direct member calls `tools.<name>(` name a tool statically. Any
    # other use of `tools`, an escape that could spell it, or a route that
    # rebuilds code or reaches the global object could call apply_patch
    # unseen. The checks run on the whole source, string contents included,
    # because a regex cannot tell a JavaScript string from a regex literal.
    outside = _EXEC_PATCH_CALL.sub("", code)
    if (
        _EXEC_TOOLS_MISUSE.search(code)
        or _EXEC_ESCAPE.search(outside)
        or _EXEC_DYNAMIC.search(code)
    ):
        raise PayloadError("exec uses dynamic tool access")
    references = len(re.findall(r"\bapply_patch\b", code))
    if references > MAX_EXEC_PATCH_CALLS:
        # Each reference rescans at most to its line end; the cap keeps it linear.
        raise PayloadError("exec references apply_patch too many times")
    calls = list(_EXEC_PATCH_CALL.finditer(code))
    if len(calls) != references:
        raise PayloadError("exec apply_patch must take one literal patch")
    patches: list[str] = []
    for call in calls:
        if call.group(1) is not None:
            try:
                patches.append(json.loads(f'"{call.group(1)}"'))
            except ValueError as error:
                raise PayloadError("exec patch literal could not be decoded") from error
        elif any(mark in call.group(2) for mark in ("\r", "\u2028", "\u2029")):
            # JavaScript turns a raw CR into LF inside a template literal, so
            # the runtime could see a header line this parser does not.
            raise PayloadError("exec template patch has a non-LF line break")
        else:
            patches.append(call.group(2))
    return patches


def edit_targets(root: Path, data: dict[str, object]) -> tuple[tuple[str, str], ...]:
    """Return relative path/replacement pairs, preserving all edits to each file."""
    root = root.absolute()
    if root.resolve(strict=True) != root or not root.is_dir():
        raise PayloadError("project root must be a canonical physical directory")
    tool = data.get("tool_name", "")
    if not isinstance(tool, str):
        raise PayloadError("tool name must be a string")
    if tool == "exec":
        edits = [
            edit
            for patch in _exec_patches(data.get("tool_input"))
            for edit in _patch_edits(patch)
        ]
        return tuple(
            dict.fromkeys(
                (_relative_target(root, path), text)
                for path, text in edits
                if _repository_edit(root, path)
            )
        )
    if tool and tool not in EDIT_TOOLS:
        return ()
    source = data.get("tool_input", {})
    if not isinstance(source, dict):
        raise PayloadError("edit input must be an object")
    edits: list[tuple[str, str]] = []

    def add(
        record: object, default_path: object = None, *, optional: bool = False
    ) -> None:
        if isinstance(record, str):
            edits.append((record, ""))
        elif isinstance(record, dict):
            paths = ("file_path", "path", "notebook_path")
            texts = ("content", "new_string", "new_text", "new_source")
            for key in (*paths, *texts):
                if key in record and not isinstance(record[key], str):
                    raise PayloadError(
                        "edit path and replacement fields must be strings"
                    )
                if key in paths and key in record and not record[key]:
                    raise PayloadError("explicit edit path must not be empty")
            if len({record[k] for k in paths if record.get(k)}) > 1:
                # The check must see the path the tool writes, not a decoy.
                raise PayloadError("edit record names more than one target path")
            path = next((record[k] for k in paths if record.get(k)), default_path)
            if isinstance(path, str):
                text = next(
                    (record[k] for k in texts if isinstance(record.get(k), str)),
                    "",
                )
                edits.append((path, text))
            elif not optional:
                raise PayloadError("edit record has no valid target")
        else:
            raise PayloadError("edit record must be a path or object")
        if len(edits) > MAX_TARGETS:
            raise PayloadError("too many edit targets")

    if tool in {"apply_patch", "ApplyPatch"}:
        edits = _patch_edits(source.get("command"))
    else:
        add(source, optional=True)
        for key in ("files", "paths", "edits"):
            records = source.get(key, [])
            if not isinstance(records, list):
                raise PayloadError("edit target collection must be a list")
            for record in records:
                add(record, source.get("file_path") or source.get("path"))
    if tool in EDIT_TOOLS and not edits:
        raise PayloadError("matched edit tool has no valid targets")
    return tuple(
        dict.fromkeys(
            (_relative_target(root, path), text)
            for path, text in edits
            if _repository_edit(root, path)
        )
    )


def _names_file(value: str, bases: list) -> bool:
    """Whether a value outside a path key reads as a path. A relative one with a
    `/` must look local, so `owner/secrets` or a branch name stays data."""
    if value.split() != [value]:
        return False
    if "/" not in value:
        return value.startswith(".env")
    first = value.split("/", 1)[0]
    return (
        value.startswith(("/", ".", "~", "secrets"))
        or ".env" in value
        or any(os.path.lexists(os.path.join(base, first)) for base in bases)
    )


def mcp_targets(
    root: Path, data: dict[str, object]
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The strings of an MCP tool input that may name files, as written and
    resolved, and its file globs.

    A tool's schema is unknown, so keys and values are walked. Under a path-like
    key every string counts; elsewhere `_names_file` decides, so search words
    and prose stay data. A URL other than `file:` names no local file.
    """
    tool = data.get("tool_name")
    if not isinstance(tool, str) or not tool.startswith("mcp__"):
        return (), ()
    cwd = data.get("cwd")
    bases = [root, *([cwd] if isinstance(cwd, str) and os.path.isabs(cwd) else [])]
    found: dict[str, None] = {}
    globs: list[str] = []
    pending = [(data.get("tool_input"), "", 0)]
    count = 0
    while pending:
        value, key, depth = pending.pop()
        if isinstance(value, (dict, list)):
            if depth >= MAX_MCP_DEPTH:
                raise PayloadError("MCP tool input is nested too deeply")
            if isinstance(value, list):
                pending.extend((item, key, depth + 1) for item in value)
                continue
            for name, item in value.items():
                pending.append((name, "", depth + 1))
                pending.append((item, name, depth + 1))
            continue
        if not isinstance(value, str):
            continue
        count += 1
        if count > MAX_MCP_STRINGS:
            raise PayloadError("MCP tool input holds too many strings")
        if key in _GLOB_KEYS:
            globs.append(value)
            continue
        if _PATTERN_PATHS_KEY.search(key):
            continue
        path_key = bool(_PATH_KEY.search(key))
        if value[:5].lower() == "file:":
            value, path_key = unquote(urlsplit(value).path), True
        elif _URL.match(value):
            continue
        # No file system path is longer than PATH_MAX or holds NUL.
        if not value or len(value) > 4096 or "\0" in value:
            continue
        if not path_key and not _names_file(value, bases):
            continue
        found[value] = None
        for base in bases:
            expanded = os.path.join(base, os.path.expanduser(value))
            found[os.path.realpath(expanded)] = None
    return tuple(found), tuple(globs)
