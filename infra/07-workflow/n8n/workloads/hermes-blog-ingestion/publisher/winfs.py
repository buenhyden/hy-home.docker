"""Windows file-system primitives for the research-report port (stdlib + ctypes, no pywin32).

POSIX gives the original plugin four guarantees; this module supplies the Windows mechanism
for each one.

=====================  ===========================  =====================================
guarantee              POSIX mechanism              Windows mechanism here
=====================  ===========================  =====================================
no link anywhere in    openat(O_NOFOLLOW) per       CreateFileW(FILE_FLAG_OPEN_REPARSE_
the path               component                    POINT) per component, then refuse any
                                                    reparse point (symlink, junction,
                                                    mount point, cloud placeholder)
path cannot change     the held directory fd        every component handle stays open with
under us                                            no FILE_SHARE_DELETE, so the directory
                                                    (and each ancestor) cannot be renamed
                                                    or replaced while we use it
owner only (0700/      st_uid == geteuid(),         owner SID and DACL read from the
0600)                  mode bits                    handle; ALLOW entries only for the
                                                    account, SYSTEM, Administrators
single link            st_nlink == 1                nNumberOfLinks == 1
=====================  ===========================  =====================================

Everything refuses by raising ``OSError`` subclasses; callers translate to value-free codes.
"""

from __future__ import annotations

import ctypes
import functools
import msvcrt
import os
from ctypes import wintypes
from dataclasses import dataclass

if os.name != "nt":  # pragma: no cover - guarded by the dispatcher
    raise ImportError("winfs is Windows only")

_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_a32 = ctypes.WinDLL("advapi32", use_last_error=True)

FILE_READ_ATTRIBUTES = 0x80
FILE_LIST_DIRECTORY = 0x1
READ_CONTROL = 0x00020000
GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
SHARE_READ, SHARE_WRITE, SHARE_DELETE = 1, 2, 4
CREATE_NEW, OPEN_EXISTING, OPEN_ALWAYS = 1, 3, 4
FILE_ATTRIBUTE_NORMAL = 0x80
FILE_ATTRIBUTE_DIRECTORY = 0x10
FILE_ATTRIBUTE_REPARSE_POINT = 0x400
FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
FILE_TYPE_DISK = 1
MOVEFILE_REPLACE_EXISTING = 0x1
MOVEFILE_WRITE_THROUGH = 0x8
SE_FILE_OBJECT = 1
OWNER_SECURITY_INFORMATION = 1
DACL_SECURITY_INFORMATION = 4
TOKEN_QUERY = 0x8
TOKEN_USER = 1
TOKEN_ELEVATION = 20

_INVALID = ctypes.c_void_p(-1).value


class ReparsePointError(OSError):
    """The path, or one of its components, is a symlink, junction or other reparse point."""


class _FILETIME(ctypes.Structure):
    _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]


class _ByHandleInfo(ctypes.Structure):
    _fields_ = [
        ("attrs", wintypes.DWORD),
        ("created", _FILETIME),
        ("accessed", _FILETIME),
        ("written", _FILETIME),
        ("volume", wintypes.DWORD),
        ("size_hi", wintypes.DWORD),
        ("size_lo", wintypes.DWORD),
        ("links", wintypes.DWORD),
        ("index_hi", wintypes.DWORD),
        ("index_lo", wintypes.DWORD),
    ]


class _SecurityAttributes(ctypes.Structure):
    _fields_ = [
        ("length", wintypes.DWORD),
        ("descriptor", ctypes.c_void_p),
        ("inherit", wintypes.BOOL),
    ]


_k32.CreateFileW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.c_void_p,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.c_void_p,
]
_k32.CreateFileW.restype = ctypes.c_void_p
_k32.CloseHandle.argtypes = [ctypes.c_void_p]
_k32.CloseHandle.restype = wintypes.BOOL
_k32.GetFileInformationByHandle.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(_ByHandleInfo),
]
_k32.GetFileInformationByHandle.restype = wintypes.BOOL
_k32.GetFileType.argtypes = [ctypes.c_void_p]
_k32.GetFileType.restype = wintypes.DWORD
_k32.CreateDirectoryW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p]
_k32.CreateDirectoryW.restype = wintypes.BOOL
_k32.MoveFileExW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD]
_k32.MoveFileExW.restype = wintypes.BOOL
_k32.LocalFree.argtypes = [ctypes.c_void_p]
_k32.LocalFree.restype = ctypes.c_void_p
_k32.GetCurrentProcess.restype = ctypes.c_void_p
_a32.OpenProcessToken.argtypes = [
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(ctypes.c_void_p),
]
_a32.OpenProcessToken.restype = wintypes.BOOL
_a32.GetTokenInformation.argtypes = [
    ctypes.c_void_p,
    ctypes.c_int,
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
]
_a32.GetTokenInformation.restype = wintypes.BOOL
_a32.ConvertSidToStringSidW.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(wintypes.LPWSTR),
]
_a32.ConvertSidToStringSidW.restype = wintypes.BOOL
_a32.GetSecurityInfo.argtypes = [
    ctypes.c_void_p,
    ctypes.c_int,
    wintypes.DWORD,
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(ctypes.c_void_p),
]
_a32.GetSecurityInfo.restype = wintypes.DWORD
_a32.ConvertSecurityDescriptorToStringSecurityDescriptorW.argtypes = [
    ctypes.c_void_p,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.LPWSTR),
    ctypes.POINTER(wintypes.DWORD),
]
_a32.ConvertSecurityDescriptorToStringSecurityDescriptorW.restype = wintypes.BOOL
_a32.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.DWORD,
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(wintypes.DWORD),
]
_a32.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = wintypes.BOOL


def _fail(code: int | None = None):
    return ctypes.WinError(code if code is not None else ctypes.get_last_error())


def extended(path) -> str:
    """Absolute ``\\\\?\\`` path: skips Win32 normalisation, so ``con.md`` is just a file name.

    UNC and drive-relative paths are refused: the port only trusts local drive-letter paths.
    """
    text = os.path.abspath(os.fspath(path))
    if text.startswith("\\\\?\\"):
        text = text[4:]
    if len(text) < 3 or not text[0].isalpha() or text[1:3] != ":\\":
        raise OSError(f"not a local drive path: {text!r}")
    return "\\\\?\\" + text


@dataclass(frozen=True)
class FileInfo:
    attrs: int
    volume: int
    index: int
    size: int
    links: int
    written: int

    @property
    def is_dir(self) -> bool:
        return bool(self.attrs & FILE_ATTRIBUTE_DIRECTORY)

    @property
    def is_reparse(self) -> bool:
        return bool(self.attrs & FILE_ATTRIBUTE_REPARSE_POINT)

    @property
    def identity(self) -> tuple[int, int]:
        return (self.volume, self.index)

    def stable_fields(self) -> tuple:
        return (self.volume, self.index, self.size, self.written)


def file_info(handle) -> FileInfo:
    info = _ByHandleInfo()
    if not _k32.GetFileInformationByHandle(handle, ctypes.byref(info)):
        raise _fail()
    return FileInfo(
        attrs=info.attrs,
        volume=info.volume,
        index=(info.index_hi << 32) | info.index_lo,
        size=(info.size_hi << 32) | info.size_lo,
        links=info.links,
        written=(info.written.hi << 32) | info.written.lo,
    )


def _open(path, access, share, disposition, flags, security=None):
    handle = _k32.CreateFileW(
        extended(path), access, share, security, disposition, flags, None
    )
    if handle in (None, _INVALID):
        raise _fail()
    return handle


def close_handle(handle) -> None:
    if handle not in (None, _INVALID):
        _k32.CloseHandle(handle)


# ---------------------------------------------------------------- directories


class DirPin:
    """An open directory handle that blocks rename or deletion of that directory."""

    def __init__(self, handle, info: FileInfo, path: str):
        self.handle, self.info, self.path = handle, info, path

    def close(self) -> None:
        close_handle(self.handle)
        self.handle = None


def _open_dir(path, flags):
    """Open a directory for pinning.

    FILE_LIST_DIRECTORY matters: share modes are only enforced against handles that hold a data
    access right, so a handle with just attribute/security rights would not stop a rename.  An
    ancestor we may traverse but not list falls back to attribute rights; renaming it is still
    refused by NTFS while a descendant handle is open.
    """
    last = None
    for access in (
        FILE_LIST_DIRECTORY | FILE_READ_ATTRIBUTES | READ_CONTROL,
        FILE_READ_ATTRIBUTES | READ_CONTROL,
    ):
        try:
            return _open(
                path,
                access,
                SHARE_READ | SHARE_WRITE,
                OPEN_EXISTING,
                FILE_FLAG_BACKUP_SEMANTICS | flags,
            )
        except PermissionError as error:
            last = error
    raise last


def open_dir_pin(path, *, allow_reparse: bool = False) -> DirPin:
    handle = _open_dir(path, FILE_FLAG_OPEN_REPARSE_POINT)
    try:
        info = file_info(handle)
        if info.is_reparse and not allow_reparse:
            raise ReparsePointError(f"reparse point: {os.fspath(path)}")
        if info.is_reparse and allow_reparse:
            # Operator-configured link: follow it by re-opening without the reparse flag.
            close_handle(handle)
            handle = _open_dir(path, 0)
            info = file_info(handle)
        if not info.is_dir:
            raise NotADirectoryError(os.fspath(path))
        return DirPin(handle, info, os.path.abspath(os.fspath(path)))
    except BaseException:
        close_handle(handle)
        raise


def stat_nofollow(path) -> FileInfo:
    """Information about the entry itself, never its target."""
    handle = _open(
        path,
        FILE_READ_ATTRIBUTES,
        SHARE_READ | SHARE_WRITE | SHARE_DELETE,
        OPEN_EXISTING,
        FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT,
    )
    try:
        return file_info(handle)
    finally:
        close_handle(handle)


def create_private_dir(path) -> None:
    """Create one directory with a protected DACL: this account, SYSTEM, Administrators.

    Explicit rather than relying on ``os.mkdir(mode=0o700)``: that only does this on
    CPython 3.13+, and it grants OWNER RIGHTS, which resolves to Administrators when the
    process is elevated and then locks the unelevated user out (the problem
    ``hermes_dir_acl`` documents).
    """
    from . import acl_policy

    sddl = acl_policy.private_dir_sddl(current_user_sid())
    descriptor = ctypes.c_void_p()
    if not _a32.ConvertStringSecurityDescriptorToSecurityDescriptorW(
        sddl, 1, ctypes.byref(descriptor), None
    ):
        raise _fail()
    try:
        attributes = _SecurityAttributes(
            ctypes.sizeof(_SecurityAttributes), descriptor, False
        )
        if not _k32.CreateDirectoryW(extended(path), ctypes.byref(attributes)):
            raise _fail()
    finally:
        _k32.LocalFree(descriptor)


# ---------------------------------------------------------------- files (CRT descriptors)


def _to_fd(handle, flags) -> int:
    return msvcrt.open_osfhandle(handle, flags | os.O_BINARY)


def open_existing_file(path) -> int:
    """Read-only descriptor on the entry itself (a link is opened as a link, then refused)."""
    handle = _open(
        path,
        GENERIC_READ | READ_CONTROL,
        SHARE_READ | SHARE_WRITE,
        OPEN_EXISTING,
        FILE_ATTRIBUTE_NORMAL
        | FILE_FLAG_BACKUP_SEMANTICS
        | FILE_FLAG_OPEN_REPARSE_POINT,
    )
    return _to_fd(handle, os.O_RDONLY)


def create_new_file(path) -> int:
    """Exclusive creation: fails if the name exists in any form, even as a dangling link."""
    handle = _open(
        path,
        GENERIC_WRITE | READ_CONTROL,
        SHARE_READ,
        CREATE_NEW,
        FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OPEN_REPARSE_POINT,
    )
    return _to_fd(handle, os.O_WRONLY)


def open_lock_file(path) -> int:
    """Lock-file descriptor; no SHARE_DELETE, so it cannot be unlinked while it is held."""
    handle = _open(
        path,
        GENERIC_READ | GENERIC_WRITE | READ_CONTROL,
        SHARE_READ | SHARE_WRITE,
        OPEN_ALWAYS,
        FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OPEN_REPARSE_POINT,
    )
    return _to_fd(handle, os.O_RDWR)


def fd_info(fd: int) -> FileInfo:
    return file_info(msvcrt.get_osfhandle(fd))


def fd_sddl(fd: int) -> str:
    return sddl_of_handle(msvcrt.get_osfhandle(fd))


def move_file(source, destination, *, replace: bool) -> None:
    """Rename within one directory, written through to disk before returning.

    ``replace=False`` fails with ``FileExistsError`` if the destination exists: the atomic
    "create once" step.  ``MOVEFILE_WRITE_THROUGH`` stands in for ``fsync(directory)``.
    """
    flags = MOVEFILE_WRITE_THROUGH | (MOVEFILE_REPLACE_EXISTING if replace else 0)
    if not _k32.MoveFileExW(extended(source), extended(destination), flags):
        raise _fail()


# ---------------------------------------------------------------- identity and security


def _string_sid(sid_pointer) -> str:
    text = wintypes.LPWSTR()
    if not _a32.ConvertSidToStringSidW(sid_pointer, ctypes.byref(text)):
        raise _fail()
    try:
        return text.value
    finally:
        _k32.LocalFree(ctypes.cast(text, ctypes.c_void_p))


def _token_information(kind: int):
    """The token structure in a buffer the caller keeps alive (it holds interior pointers)."""
    token = ctypes.c_void_p()
    if not _a32.OpenProcessToken(
        _k32.GetCurrentProcess(), TOKEN_QUERY, ctypes.byref(token)
    ):
        raise _fail()
    try:
        size = wintypes.DWORD()
        _a32.GetTokenInformation(token, kind, None, 0, ctypes.byref(size))
        buffer = ctypes.create_string_buffer(size.value)
        if not _a32.GetTokenInformation(token, kind, buffer, size, ctypes.byref(size)):
            raise _fail()
        return buffer
    finally:
        close_handle(token)


@functools.lru_cache(maxsize=1)
def current_user_sid() -> str:
    buffer = _token_information(
        TOKEN_USER
    )  # TOKEN_USER: a SID pointer into this buffer
    return _string_sid(ctypes.c_void_p.from_buffer(buffer).value)


@functools.lru_cache(maxsize=1)
def is_elevated() -> bool:
    return bool(int.from_bytes(_token_information(TOKEN_ELEVATION).raw[:4], "little"))


def sddl_of_handle(handle) -> str:
    owner, dacl, descriptor = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    status = _a32.GetSecurityInfo(
        handle,
        SE_FILE_OBJECT,
        OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION,
        ctypes.byref(owner),
        None,
        ctypes.byref(dacl),
        None,
        ctypes.byref(descriptor),
    )
    if status:
        raise _fail(status)
    try:
        text = wintypes.LPWSTR()
        if not _a32.ConvertSecurityDescriptorToStringSecurityDescriptorW(
            descriptor,
            1,
            OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION,
            ctypes.byref(text),
            None,
        ):
            raise _fail()
        try:
            return text.value
        finally:
            _k32.LocalFree(ctypes.cast(text, ctypes.c_void_p))
    finally:
        _k32.LocalFree(descriptor)


def sddl_of_path(path) -> str:
    handle = _open(
        path,
        READ_CONTROL | FILE_READ_ATTRIBUTES,
        SHARE_READ | SHARE_WRITE | SHARE_DELETE,
        OPEN_EXISTING,
        FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT,
    )
    try:
        return sddl_of_handle(handle)
    finally:
        close_handle(handle)
