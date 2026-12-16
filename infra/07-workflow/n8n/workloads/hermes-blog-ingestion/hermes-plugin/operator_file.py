"""Operator-owned configuration files (the address policy) on Windows.

The POSIX check: regular file, owned by the executing user, not group/world writable, at most
4 KiB, opened without following a link.  The Windows check: regular file that is not a reparse
point, owner SID is the account, no write access granted to anyone else.  Any problem reads
as an empty policy, which the transport treats as "closed".
"""

from __future__ import annotations

import os

from . import acl_policy, winfs


def read_text(path, limit: int = 4096) -> str:
    descriptor = None
    try:
        descriptor = winfs.open_existing_file(path)
        info = winfs.fd_info(descriptor)
        if info.is_dir or info.is_reparse or info.size > limit:
            return ""
        if acl_policy.write_access_problems(
            winfs.fd_sddl(descriptor),
            winfs.current_user_sid(),
            elevated=winfs.is_elevated(),
        ):
            return ""
        raw = b""
        while len(raw) <= limit:
            part = os.read(descriptor, limit + 1 - len(raw))
            if not part:
                break
            raw += part
        return raw.decode("utf-8-sig").strip() if len(raw) <= limit else ""
    except (OSError, UnicodeDecodeError):
        return ""
    finally:
        if descriptor is not None:
            os.close(descriptor)
