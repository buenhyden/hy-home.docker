"""Job objects: the Windows replacement for process groups and PR_SET_PDEATHSIG.

The POSIX transport runs its network child in its own session, kills it with ``killpg`` and
arms ``PR_SET_PDEATHSIG`` so the child dies with its parent.  Windows has neither.  A job
object created with ``KILL_ON_JOB_CLOSE`` gives both: terminating the job kills the child and
anything it started, and when the parent exits by any means (crash, TerminateProcess, logoff)
the kernel closes the parent's last handle and kills the members.
"""

from __future__ import annotations

import ctypes
import os
import secrets
from ctypes import wintypes

if os.name != "nt":  # pragma: no cover
    raise ImportError("winproc is Windows only")

_k32 = ctypes.WinDLL("kernel32", use_last_error=True)

JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
JobObjectExtendedLimitInformation = 9
JOB_OBJECT_QUERY = 0x4
PROCESS_TERMINATE = 0x1
PROCESS_SET_QUOTA = 0x100
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


class _Basic(ctypes.Structure):
    _fields_ = [
        ("per_process_user_time", ctypes.c_longlong),
        ("per_job_user_time", ctypes.c_longlong),
        ("limit_flags", wintypes.DWORD),
        ("min_working_set", ctypes.c_size_t),
        ("max_working_set", ctypes.c_size_t),
        ("active_process_limit", wintypes.DWORD),
        ("affinity", ctypes.c_size_t),
        ("priority_class", wintypes.DWORD),
        ("scheduling_class", wintypes.DWORD),
    ]


class _IoCounters(ctypes.Structure):
    _fields_ = [
        (name, ctypes.c_ulonglong)
        for name in (
            "read_ops",
            "write_ops",
            "other_ops",
            "read_bytes",
            "write_bytes",
            "other_bytes",
        )
    ]


class _Extended(ctypes.Structure):
    _fields_ = [
        ("basic", _Basic),
        ("io", _IoCounters),
        ("process_memory_limit", ctypes.c_size_t),
        ("job_memory_limit", ctypes.c_size_t),
        ("peak_process_memory", ctypes.c_size_t),
        ("peak_job_memory", ctypes.c_size_t),
    ]


_k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
_k32.CreateJobObjectW.restype = ctypes.c_void_p
_k32.OpenJobObjectW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
_k32.OpenJobObjectW.restype = ctypes.c_void_p
_k32.SetInformationJobObject.argtypes = [
    ctypes.c_void_p,
    ctypes.c_int,
    ctypes.c_void_p,
    wintypes.DWORD,
]
_k32.SetInformationJobObject.restype = wintypes.BOOL
_k32.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_k32.AssignProcessToJobObject.restype = wintypes.BOOL
_k32.TerminateJobObject.argtypes = [ctypes.c_void_p, wintypes.UINT]
_k32.TerminateJobObject.restype = wintypes.BOOL
_k32.IsProcessInJob.argtypes = [
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.POINTER(wintypes.BOOL),
]
_k32.IsProcessInJob.restype = wintypes.BOOL
_k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_k32.OpenProcess.restype = ctypes.c_void_p
_k32.CloseHandle.argtypes = [ctypes.c_void_p]
_k32.GetCurrentProcess.restype = ctypes.c_void_p


def _fail():
    return ctypes.WinError(ctypes.get_last_error())


class Job:
    """A named job whose members are killed when it is terminated or its last handle closes."""

    def __init__(self):
        self.name = f"Local\\hermes-rr-{os.getpid()}-{secrets.token_hex(8)}"
        self._handle = _k32.CreateJobObjectW(None, self.name)
        if not self._handle:
            raise _fail()
        limits = _Extended()
        limits.basic.limit_flags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not _k32.SetInformationJobObject(
            self._handle,
            JobObjectExtendedLimitInformation,
            ctypes.byref(limits),
            ctypes.sizeof(limits),
        ):
            error = _fail()
            self.close()
            raise error

    def assign(self, process) -> None:
        handle = _k32.OpenProcess(
            PROCESS_SET_QUOTA | PROCESS_TERMINATE, False, process.pid
        )
        if not handle:
            raise _fail()
        try:
            if not _k32.AssignProcessToJobObject(self._handle, handle):
                raise _fail()
        finally:
            _k32.CloseHandle(handle)

    def terminate(self) -> None:
        if self._handle:
            _k32.TerminateJobObject(self._handle, 1)

    def close(self) -> None:
        handle, self._handle = self._handle, None
        if handle:
            _k32.CloseHandle(handle)


def is_member(name, pid=None) -> bool:
    """True if the process (default: this one) belongs to the named job."""
    if not isinstance(name, str) or not name.startswith("Local\\hermes-rr-"):
        return False
    job = _k32.OpenJobObjectW(JOB_OBJECT_QUERY, False, name)
    if not job:
        return False
    process = None
    try:
        if pid is None:
            process = _k32.GetCurrentProcess()
        else:
            process = _k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not process:
                return False
        result = wintypes.BOOL()
        ok = _k32.IsProcessInJob(process, job, ctypes.byref(result))
        return bool(ok and result.value)
    finally:
        if pid is not None and process:
            _k32.CloseHandle(process)
        _k32.CloseHandle(job)
