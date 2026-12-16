"""Operator-provided bearer tokens under the Hermes home, read only when private.

POSIX: a regular file opened without following a link, owned by the executing user, with no
group or other permission bits, one link. Windows: a regular file that is not a reparse
point, one link, owned by the account and with a DACL private to it (``acl_policy``).
Any problem, including a missing file, reads as ``""``: the caller then does not send.
"""

from __future__ import annotations

import os
import stat

MAX_BYTES = 4096


def _decode(raw: bytes) -> str:
    if len(raw) > MAX_BYTES:
        return ""
    try:
        text = raw.decode("utf-8-sig").strip()
    except UnicodeDecodeError:
        return ""
    # One header value: a token never spans lines (that would split the header).
    return "" if any(c in text for c in "\r\n\x00") else text


def _read_all(descriptor: int) -> bytes:
    raw = b""
    while len(raw) <= MAX_BYTES:
        part = os.read(descriptor, MAX_BYTES + 1 - len(raw))
        if not part:
            break
        raw += part
    return raw


def _read_nt(path) -> str:
    from . import acl_policy, winfs

    descriptor = winfs.open_existing_file(path)
    try:
        info = winfs.fd_info(descriptor)
        if info.is_dir or info.is_reparse or info.links != 1 or info.size > MAX_BYTES:
            return ""
        if acl_policy.private_acl_problems(
            winfs.fd_sddl(descriptor),
            winfs.current_user_sid(),
            elevated=winfs.is_elevated(),
        ):
            return ""
        return _decode(_read_all(descriptor))
    finally:
        os.close(descriptor)


def _read_posix(path) -> str:
    # O_NONBLOCK: a FIFO planted at the path must not hang the tool.
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NOCTTY | os.O_NONBLOCK
    descriptor = os.open(path, flags)
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or info.st_mode & 0o077
            or info.st_nlink != 1
            or info.st_size > MAX_BYTES
        ):
            return ""
        return _decode(_read_all(descriptor))
    finally:
        os.close(descriptor)


def read(path) -> str:
    """The token in ``path``, or ``""`` when it is missing or not private."""
    try:
        return _read_nt(path) if os.name == "nt" else _read_posix(path)
    except OSError:
        return ""
