"""Safe read of the agent's report file on Windows (the counterpart of ``tools._read_report``).

Only a single-link regular file directly inside a private ``mktemp -d`` directory of a
configured temporary root is read, so the tool never becomes a way to send secrets or host
files to the Gateway.  Same refusal codes as the POSIX version.

Windows-specific points:

* The agent runs in Git Bash, so a path may arrive as ``/c/Users/...`` or with forward
  slashes.  Both are converted (``/tmp`` is not: it depends on the MSYS mount table, so the
  prompt must hand over ``cygpath -w`` output).
* ``:`` in a name is an alternate data stream, and ``con.md`` or ``nul.md`` name devices in
  Win32 path syntax; both are refused, and files are opened through ``\\\\?\\`` paths.
* "Owned by me, mode 0700" becomes "owner SID is me and nobody else is granted access".
"""

from __future__ import annotations

import ntpath
import os
import re

from . import acl_policy, winfs

_DIR_NAME = re.compile(r"tmp\.[A-Za-z0-9]{6,}")
_FILE_NAME = re.compile(r"[A-Za-z0-9._-]{1,64}\.md")
DEFAULT_MAX_BYTES = 524288 * 4


class Refused(Exception):
    """str(error) is the stable refusal code."""


def _split(report_path, roots):
    if not isinstance(report_path, str) or "\x00" in report_path:
        raise Refused("report_path_not_allowed")
    text = acl_policy.msys_to_windows(report_path).replace("/", "\\")
    drive = ntpath.splitdrive(text)[0]
    if (
        text.startswith("\\\\")
        or len(drive) != 2
        or not ntpath.isabs(text)
        or ntpath.normpath(text) != text
    ):
        raise Refused("report_path_not_allowed")
    directory, name = ntpath.split(text)
    temp, directory_name = ntpath.split(directory)
    allowed = {ntpath.normcase(ntpath.normpath(root)) for root in roots}
    if (
        ntpath.normcase(temp) not in allowed
        or not _DIR_NAME.fullmatch(directory_name)
        or not _FILE_NAME.fullmatch(name)
        or acl_policy.is_reserved_name(name)
    ):
        raise Refused("report_path_not_allowed")
    return temp, directory_name, name


def _private(sddl):
    return not acl_policy.private_acl_problems(
        sddl, winfs.current_user_sid(), elevated=winfs.is_elevated()
    )


def read_report(report_path, roots, *, max_bytes=DEFAULT_MAX_BYTES):
    temp, directory_name, name = _split(report_path, roots)
    pins = []
    fd = None
    try:
        try:
            # The temporary directory is operator configuration; links stop below it.
            pins.append(winfs.open_dir_pin(temp, allow_reparse=True))
            directory = ntpath.join(temp, directory_name)
            pins.append(winfs.open_dir_pin(directory))
            if not _private(winfs.sddl_of_handle(pins[1].handle)):
                raise Refused("report_path_not_allowed")
            fd = winfs.open_existing_file(ntpath.join(directory, name))
            info = winfs.fd_info(fd)
            if (
                info.is_dir
                or info.is_reparse
                or info.links != 1
                or not _private(winfs.fd_sddl(fd))
            ):
                # No DACL requirement beyond "private": inside a private directory with a
                # single name nobody else can reach the file.
                raise Refused("report_path_not_allowed")
            if info.size > max_bytes:
                raise Refused("report_too_large")
            chunks, total = [], 0
            while total <= info.size:
                part = os.read(fd, min(65536, info.size + 1 - total))
                if not part:
                    break
                chunks.append(part)
                total += len(part)
            if total > info.size:
                raise Refused(
                    "report_too_large"
                )  # grew past its size: never a truncation
            if total < info.size:
                raise Refused("report_unreadable")  # shrank
            return b"".join(chunks)
        except (winfs.ReparsePointError, NotADirectoryError):
            raise Refused("report_path_not_allowed") from None
        except OSError:
            raise Refused("report_unreadable") from None
    finally:
        if fd is not None:
            os.close(fd)
        for pin in reversed(pins):
            pin.close()
