#!/usr/bin/env python3
"""Check trailing whitespace and the final newline; rewrite only with --write."""

from __future__ import annotations

import argparse
import io
import os
import stat
import sys


def invalid_eof(data: bytes) -> bool:
    ending = data[len(data.rstrip(b"\r\n")) :]
    return bool(data) and (
        len(ending) == len(data) or ending not in {b"\n", b"\r\n", b"\r"}
    )


def trailing_whitespace(data: bytes) -> bool:
    for line in io.BytesIO(data):
        if line.endswith(b"\r\n"):
            line = line[:-2]
        elif line.endswith(b"\n"):
            line = line[:-1]
        if line != line.rstrip():
            return True
    return False


def normalized(data: bytes) -> bytes:
    """The bytes both checks accept; lines split on LF only and CRLF stays."""
    lines = []
    for line in io.BytesIO(data):
        ending = b"\r\n" if line.endswith(b"\r\n") else b"\n"
        lines.append(line.rstrip() + (ending if line.endswith(b"\n") else b""))
    body = b"".join(lines)
    text = body.rstrip(b"\r\n")
    if not text:
        return b""
    return text + (b"\r\n" if body[len(text) :].startswith(b"\r\n") else b"\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", choices=("eof", "trailing", "all"))
    mode.add_argument("--write", action="store_true")
    parser.add_argument("filenames", nargs="+")
    arguments = parser.parse_args()
    checks = {
        "eof": (invalid_eof,),
        "trailing": (trailing_whitespace,),
    }.get(arguments.check, (invalid_eof, trailing_whitespace))
    status = 0
    for filename in arguments.filenames:
        try:
            access = os.O_RDWR if arguments.write else os.O_RDONLY
            descriptor = os.open(filename, access | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(descriptor, "r+b" if arguments.write else "rb") as source:
                if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                    raise ValueError("a regular file is required")
                data = source.read()
                invalid = any(check(data) for check in checks)
                if invalid and arguments.write:
                    source.seek(0)
                    source.write(normalized(data))
                    source.truncate()
                    invalid = False
        except (OSError, ValueError) as error:
            print(f"{filename}: text style input error: {error}", file=sys.stderr)
            status = 2
            continue
        if invalid:
            print(
                f"{filename}: trailing whitespace or not exactly one final newline; "
                "fix it, or run scripts/validation/check-text-style.py --write",
                file=sys.stderr,
            )
            status = max(status, 1)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
