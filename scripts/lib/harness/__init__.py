"""Shared harness runtime helpers (strict JSON and secret detection)."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator
from typing import Any


def unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Build an object, refusing a duplicate key."""
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_strict_json_bytes(raw: bytes) -> Any:
    """Decode strict UTF-8 JSON while rejecting duplicates and constants."""

    def reject_constant(value: str) -> object:
        raise ValueError(f"non-finite JSON constant: {value}")

    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique_json_object,
        parse_constant=reject_constant,
    )


GITHUB_TOKEN_PATTERN = (
    r"(?:gh[opusr]_[A-Za-z0-9_]{20,}|"
    r"github_pat_[A-Za-z0-9_]{20,})"
)
GITHUB_TOKEN_RE = re.compile(GITHUB_TOKEN_PATTERN)

SECRET_KEY_PATTERN = (
    r"(?:api[_-]?key|secret[_-]?key|token|secret|password|passwd|pwd|"
    r"database_url|db_url|access[_-]?key|private[_-]?key)"
)
CREDENTIAL_KEY_PATTERN = rf"(?:authorization|{SECRET_KEY_PATTERN})"
# A quoted key may carry a prefix (`"db_password"`) and close a subscript.
_KEY = (
    r"(?P<key>(?P<key_quote>\\{0,8}[\"'])(?:(?:proxy-)?authorization|"
    rf"[A-Za-z0-9_.-]{{0,64}}?{SECRET_KEY_PATTERN})(?P=key_quote)\]?"
    rf"|{CREDENTIAL_KEY_PATTERN})"
)
_ASSIGN = r"\s*(?::=|=>|[:=])\s*"
# `password: str = "..."` assigns after its annotation.
_ANNOTATED = r"(?:[ \t]*:[ \t]*[A-Za-z_][A-Za-z0-9_.\[\], |]{0,64}?[ \t]*=[ \t]*)"
_OPENING = r"(?:\([ \t]*)?(?:[bBrRfFuU]{1,2}|\$)?"
_LINE_END = r"(?=\r?$)"
# The value may be cut off at the end of its line, so a missing closing quote
# does not hide it; but a quote that ends a literal (`"key:" + name`) opens none.
_OPENS_VALUE = r"(?=[^\s),;\]}+.]|[^\r\n]*?(?P=quote))"
QUOTED_CREDENTIAL_RE = re.compile(
    rf"(?P<prefix>{_KEY}(?:{_ASSIGN}|{_ANNOTATED}){_OPENING}(?P<quote>[\"']))"
    rf"{_OPENS_VALUE}"
    r"(?P<value>(?:\\[^\r\n]|(?!(?P=quote))[^\r\n])*)"
    rf"(?:(?P=quote)|{_LINE_END})",
    re.IGNORECASE | re.MULTILINE,
)
# JSON inside a JSON string: every quote carries the same run of backslashes,
# and a longer run is a quote inside the value.
ESCAPED_CREDENTIAL_RE = re.compile(
    rf"(?P<prefix>{_KEY}{_ASSIGN}(?P<quote>\\{{1,8}}[\"']))"
    rf"{_OPENS_VALUE}"
    r"(?P<value>(?:(?!(?<!\\)(?P=quote))[^\r\n])*)"
    rf"(?:(?P=quote)|{_LINE_END})",
    re.IGNORECASE | re.MULTILINE,
)
# Triple quotes span lines. A backtick is a string only after `=`; after `:` it
# is a code span of ordinary Markdown.
LONG_STRING_CREDENTIAL_RE = re.compile(
    rf"{_KEY}(?:{_ASSIGN}|{_ANNOTATED}){_OPENING}(?P<quote>\"{{3}}|'{{3}})"
    r"(?P<value>(?:(?!(?P=quote))[\s\S]){1,4096})",
    re.IGNORECASE,
)
BACKTICK_CREDENTIAL_RE = re.compile(
    rf"{_KEY}[ \t]*:?=[ \t]*`(?P<value>[^`\r\n]+)", re.IGNORECASE
)
YAML_BLOCK_CREDENTIAL_RE = re.compile(
    rf"^(?P<indent>[ \t]*)(?:-[ \t]+)?[\"']?[A-Za-z0-9_.-]{{0,64}}?{SECRET_KEY_PATTERN}"
    r"[\"']?[ \t]*:[ \t]*[|>][-+0-9]{0,2}[ \t]*\r?\n(?P=indent)[ \t]+"
    r"(?P<value>\S[^\r\n]*(?:\s*?\n(?P=indent)[ \t]+\S[^\r\n]*)*)",
    re.IGNORECASE | re.MULTILINE,
)
_BLOCK_INDICATOR_RE = re.compile(r"[|>][-+0-9]{0,2}")
FLAG_CREDENTIAL_RE = re.compile(
    rf"(?<![A-Za-z0-9_-])--?[A-Za-z0-9-]{{0,64}}?{SECRET_KEY_PATTERN}[ \t]+[\"']?"
    r"(?P<value>[^\s\"'`=:-][^\s\"'`]*)"
    # `user:value`, whatever the command; `1000:1000` is a user and a group id.
    r"|(?<![A-Za-z0-9_-])(?:-u|--user|--proxy-user)[ \t]+[\"']?"
    r"(?!\d+:\d+(?![^\s\"'`]))[^\s:\"'`]{1,256}:"
    r"(?P<user_value>[^\s\"'`]+)",
    re.IGNORECASE,
)
# A quoted key with a bare value: a JSON number, or a name in program text.
QUOTED_KEY_BARE_RE = re.compile(
    rf"(?P<prefix>(?=[\\\"']){_KEY}[ \t]*[:=][ \t]*)"
    r"(?!=)(?P<value>[^\s\"'`\\,;()\[\]{}]+)",
    re.IGNORECASE,
)
URL_USERINFO_RE = re.compile(
    r"(?P<prefix>://[^\s/:@\"'`]{0,256}:)(?P<value>[^\s/\"'`]{1,1024})(?=@)"
)
AUTHORIZATION_UNQUOTED_RE = re.compile(
    r"(?P<prefix>(?P<key>authorization)\s*[:=](?!\s*[\"'])\s*)"
    r"(?P<value>[^\r\n]*[^\r\n),;]|)",
    re.IGNORECASE | re.MULTILINE,
)
# A reference names a variable; `_defaults_are_safe` reads what it falls back to.
_REFERENCE_RE = re.compile(
    r"\$\{\{[^}]*\}\}|\$\{[A-Za-z_][A-Za-z0-9_]*\}|\$[A-Z_][A-Z0-9_]*(?![a-z])"
    r"|%[A-Z_][A-Z0-9_]*%"
)
_REFERENCE_GLUE = frozenset(" :/.@-_")
# The literal an expansion can yield is a value; `${X:?text}` is a message.
_DEFAULT_RE = re.compile(
    r"\$\{!?\w+(?:\[[^\]]*\])?:?[-=+](?P<shell>[^{}]+)\}|(?:\|\||&&)\s*'(?P<workflow>[^']+)'"
)
EXPANSION_PATTERN = (
    r"(?:\$\{\{[^}]*\}\}|\$\{[^{}]*\}|"
    r"\$[A-Za-z_][A-Za-z0-9_]*|%[A-Za-z_][A-Za-z0-9_]*%)"
)
# The value must sit on the key's line: `\s*` let a line-final `token:` (an
# `if` or `for` header) take the next line's first word as its value.
UNQUOTED_CREDENTIAL_RE = re.compile(
    rf"(?P<prefix>(?P<key>{SECRET_KEY_PATTERN})[ \t]*[:=][ \t]*)"
    rf"(?P<value>\[REDACTED(?: PRIVATE KEY)?\]|{EXPANSION_PATTERN}(?![A-Za-z0-9_])"
    r"|[^\s\"'`]+)",
    re.IGNORECASE,
)
# A YAML plain scalar may sit alone on the indented line after its key. The
# key must start its line, so `if "/" in token:` is not a key; a value ending
# in `:` is a nested mapping key, not a scalar.
YAML_NEXT_LINE_CREDENTIAL_RE = re.compile(
    rf"(?P<prefix>^[ \t]*(?:-[ \t]+)?[A-Za-z0-9_.-]*{SECRET_KEY_PATTERN}"
    r"[ \t]*:[ \t]*\r?\n[ \t]+)"
    r"(?P<value>[^\s\"'`]*[^\s\"'`:])(?=[ \t]*(?:#[^\r\n]*)?\r?$)",
    re.IGNORECASE | re.MULTILINE,
)
SAFE_CREDENTIAL_SCHEMA_VALUES = frozenset(
    {
        "array",
        "boolean",
        "integer",
        "null",
        "number",
        "object",
        "string",
    }
)
SAFE_CREDENTIAL_PLACEHOLDER_RE = re.compile(
    r"(?:\[REDACTED(?: PRIVATE KEY)?\]|"
    r"\$\{[A-Z][A-Z0-9_]*\}|"
    r"\$[A-Z][A-Z0-9_]*|"
    r"<[A-Z][A-Z0-9_-]*>)",
    re.IGNORECASE,
)
VALUE_DELIMITERS = frozenset(",;()[]{}")
SAFE_LANGUAGE_LITERALS = frozenset(
    {
        "!0",
        "!1",
        # Type annotations (`token: str`), as `string` is for schemas.
        "any",
        "bool",
        "bytes",
        "float",
        "int",
        "optional",
        "str",
        "await",
        "class",
        "false",
        "function",
        "new",
        "nil",
        "none",
        "null",
        "return",
        "true",
        "typeof",
        "undefined",
        "void",
    }
)
EXPANSION_RE = re.compile(EXPANSION_PATTERN)
IDENTIFIER_CHAIN_RE = re.compile(
    r"[A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)*"
)
CALL_CREDENTIAL_RE = re.compile(
    rf"{SECRET_KEY_PATTERN}[\"']?[ \t]*[:=][ \t]*(?:(?:await|new|return)[ \t]+)?"
    r"[A-Za-z_$][A-Za-z0-9_$.]{0,256}\(",
    re.IGNORECASE,
)
_CALL_LIMIT = 4096
_SHIELD_LIMIT = 1024
_RESCAN = 160  # longer than any quoted key with its prefix
_BRACE_RE = re.compile(r"\$\{|\}")
_CALL_STRING_RE = re.compile(
    r"(?P<quote>[\"'`])(?P<value>(?:\\[^\r\n]|(?!(?P=quote))[^\r\n])*)"
    rf"(?:(?P=quote)|{_LINE_END})",
    re.MULTILINE,
)
_WORD_RE = re.compile(r"[A-Za-z0-9_+/=-]{8,}")
_CONSTANT_RE = re.compile(r"[A-Z][A-Z0-9_]*")
_CHANGE_RE = re.compile(r"(?<=[A-Za-z])(?=[0-9])|(?<=[0-9])(?=[A-Za-z])")
PATH_CREDENTIAL_RE = re.compile(
    rf"(?:{GITHUB_TOKEN_PATTERN}|"
    rf"{SECRET_KEY_PATTERN}(?:[._:=+-]|%3[dD])[^/\\]{{6,}})",
    re.IGNORECASE,
)


def _leading_value_token(value: str) -> tuple[str, str]:
    """Split a value into the token the syntax assigns and what follows it."""

    expansion = EXPANSION_RE.match(value)
    if expansion is not None:
        remainder = value[expansion.end() :]
        # A word character directly after the expansion means the value
        # continues into a literal, which the expansion must not shield.
        if not remainder[:1].isalnum() and not remainder.startswith("_"):
            return expansion.group(0), remainder
    for index, character in enumerate(value):
        if character.isspace() or character in VALUE_DELIMITERS:
            return value[:index], value[index:]
    return value, ""


def _opaque(text: str) -> bool:
    """Whether a word mixes letters and digits the way a generated secret does.

    ponytail: a heuristic for values inside program text, where a plain word
    cannot be told from a name; a value assigned directly never relies on it.
    """

    return any(
        _CONSTANT_RE.fullmatch(word) is None and len(_CHANGE_RE.findall(word)) >= 3
        for word in _WORD_RE.findall(text)
    )


def credential_value_is_safe(value: str) -> bool:
    """Return whether an unquoted value is a placeholder or program text."""

    normalized = value.strip()
    if normalized.lower() in SAFE_CREDENTIAL_SCHEMA_VALUES:
        return True
    if SAFE_CREDENTIAL_PLACEHOLDER_RE.fullmatch(normalized) is not None:
        return True
    if _BLOCK_INDICATOR_RE.fullmatch(normalized) is not None:
        return True  # the block's own lines hold the value

    token, remainder = _leading_value_token(normalized)
    if not token or _opaque(token) or _opaque(re.split(r"[,;]", remainder)[0]):
        return False
    if EXPANSION_RE.fullmatch(token) is not None:
        return _defaults_are_safe(token)
    if token.lower() in SAFE_LANGUAGE_LITERALS:
        return True
    return (
        remainder.startswith("(") and IDENTIFIER_CHAIN_RE.fullmatch(token) is not None
    )


def _defaults_are_safe(text: str) -> bool:
    """Whether every literal the expansions in a text can yield is a placeholder."""

    found = (m["shell"] or m["workflow"] for m in _DEFAULT_RE.finditer(text))
    values = (value.strip("\"'") for value in found)
    return all(not value or _quoted_value_is_safe(value) for value in values)


def _quoted_value_is_safe(value: str) -> bool:
    """A quoted value is a literal: only the whole of it can be a placeholder."""

    normalized = value.strip()
    if normalized.lower() in SAFE_CREDENTIAL_SCHEMA_VALUES | SAFE_LANGUAGE_LITERALS:
        return True
    if SAFE_CREDENTIAL_PLACEHOLDER_RE.fullmatch(normalized) is not None:
        return True
    if normalized.startswith("$("):
        return not _opaque(normalized)  # a command's output, not its text
    return (
        _REFERENCE_RE.match(normalized) is not None
        and _REFERENCE_GLUE.issuperset(_REFERENCE_RE.sub("", normalized))
        and _defaults_are_safe(normalized)
    )


def _bare_value_is_safe(value: str) -> bool:
    """After a quoted key, a dotted name is program text and a number is not."""

    if IDENTIFIER_CHAIN_RE.fullmatch(value) is not None:
        return not _opaque(value)
    return credential_value_is_safe(value)


def _call_string_is_safe(value: str) -> bool:
    """A string argument that names a setting or prompts is not a secret."""

    normalized = value.strip()
    if _opaque(normalized):
        return False
    return (
        len(normalized) < 8
        or normalized.endswith((":", "?"))
        or _CONSTANT_RE.fullmatch(normalized) is not None
        or SAFE_CREDENTIAL_PLACEHOLDER_RE.fullmatch(normalized) is not None
        or re.search(CREDENTIAL_KEY_PATTERN, normalized, re.IGNORECASE) is not None
    )


def _call_spans(text: str) -> Iterator[tuple[int, int]]:
    """Spans of the values inside a call that is assigned to a secret key."""

    done = 0
    for match in CALL_CREDENTIAL_RE.finditer(text):
        start = match.end()
        if start < done:
            continue
        line_end = text.find("\n", start)
        limit = min(len(text) if line_end < 0 else line_end, start + _CALL_LIMIT)
        depth, index = 1, start
        while index < limit and depth:
            string = _CALL_STRING_RE.match(text, index)
            if string is not None:
                if not _call_string_is_safe(string["value"]):
                    yield string.span("value")
                index = max(string.end(), index + 1)
                continue
            word = _WORD_RE.match(text, index)
            if word is not None:
                if _opaque(word[0]):
                    yield word.span()
                index = word.end()
                continue
            depth += {"(": 1, ")": -1}.get(text[index], 0)
            index += 1
        done = index


def _shielded(text: str, match: re.Match[str], value: str) -> bool:
    """Whether a match sits inside an expansion that closes on its own line."""

    start = match.start()
    # Looking only so far either way keeps a hostile line cheap; past it, redact.
    near = max(0, start - _SHIELD_LIMIT)
    line_start = max(text.rfind("\n", near, start) + 1, near)
    if text.find("${", line_start, start) < 0:
        return False
    if "}" not in text[start : start + _SHIELD_LIMIT].split("\n", 1)[0]:
        return False
    depth = 0
    for brace in _BRACE_RE.findall(text, line_start, start):
        depth = depth + 1 if brace == "${" else max(0, depth - 1)
    return depth > 0 and not _opaque(value)


def _flag_value_is_safe(value: str) -> bool:
    """A flag named in a sentence is followed by a word, not by its value."""

    return value.lower() in _SENTENCE_WORDS or credential_value_is_safe(value)


_SENTENCE_WORDS = frozenset(
    "a an and are as can flag for from has in is it must not of on option or"
    " the to was when which with".split()
)
_MATCHERS = (
    (QUOTED_CREDENTIAL_RE, _quoted_value_is_safe),
    (ESCAPED_CREDENTIAL_RE, _quoted_value_is_safe),
    (LONG_STRING_CREDENTIAL_RE, _quoted_value_is_safe),
    (BACKTICK_CREDENTIAL_RE, _quoted_value_is_safe),
    (YAML_BLOCK_CREDENTIAL_RE, _quoted_value_is_safe),
    (FLAG_CREDENTIAL_RE, _flag_value_is_safe),
    (QUOTED_KEY_BARE_RE, _bare_value_is_safe),
    (AUTHORIZATION_UNQUOTED_RE, credential_value_is_safe),
    (UNQUOTED_CREDENTIAL_RE, credential_value_is_safe),
    (YAML_NEXT_LINE_CREDENTIAL_RE, credential_value_is_safe),
    (URL_USERINFO_RE, _quoted_value_is_safe),
)


def _pattern_spans(
    pattern: re.Pattern[str], is_safe: Callable[[str], bool], text: str
) -> Iterator[tuple[int, int]]:
    """Spans of one pattern; every key counts, also one inside another's value.

    The search restarts just behind each key. Behind a hidden value only a key
    that reaches past its end matters, so the restart may skip most of it.
    """

    position = 0
    while (match := pattern.search(text, position)) is not None:
        group = "user_value" if match.lastgroup == "user_value" else "value"
        value = match[group]
        # A long value is never program text; this also bounds the restarts.
        hidden = len(value) > _CALL_LIMIT or not (
            is_safe(value) or _shielded(text, match, value)
        )
        if hidden:
            yield match.span(group)
        position = max(match.end(), match.start() + 1)
        if "key" in pattern.groupindex:
            key_end = match.end("key")
            position = max(key_end, match.end() - _RESCAN) if hidden else key_end


def _credential_spans(text: str) -> list[tuple[int, int]]:
    """Ordered, disjoint spans of every value that must not be shown."""

    spans = [
        span
        for pattern, is_safe in _MATCHERS
        for span in _pattern_spans(pattern, is_safe, text)
    ]
    merged: list[tuple[int, int]] = []
    for start, end in sorted([*spans, *_call_spans(text)]):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def contains_unredacted_credential(text: str) -> bool:
    """Detect secret-key assignments without exposing their captured values."""

    return bool(_credential_spans(text))


def redact_credential_assignments(text: str) -> str:
    """Redact only assigned values while retaining keys, quotes, and punctuation."""

    # Hiding a value can remove a brace that shielded another one, so look again.
    for _ in range(4):
        spans = _credential_spans(text)
        if not spans:
            break
        parts, position = [], 0
        for start, end in spans:
            parts += [text[position:start], "[REDACTED]"]
            position = end
        text = "".join([*parts, text[position:]])
    return text


def redact_repository_path(path: str) -> str:
    """Return a non-correlatable label when a path itself contains credentials."""
    if PATH_CREDENTIAL_RE.search(path) is None:
        return path
    return "[REDACTED-PATH]"
