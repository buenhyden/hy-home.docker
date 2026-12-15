"""Bound Linux attester DNS lookups in a disposable child process."""

import ctypes
import ipaddress
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

TIMEOUT = 5.0
MAX_INPUT = 1024
MAX_WIRE = 16384
MAX_ADDRESSES = 128


def _command():
    return [
        os.path.realpath(sys.executable),
        "-I",
        str(Path(__file__).resolve()),
        str(os.getpid()),
    ]


def resolve(host, port, *, type, timeout=TIMEOUT):
    if (
        sys.platform != "linux"
        or type != socket.SOCK_STREAM
        or not 0 < timeout <= TIMEOUT
    ):
        raise OSError("dns_unavailable")
    payload = json.dumps([host, port]).encode("ascii")
    if len(payload) > MAX_INPUT:
        raise OSError("dns_input")
    deadline = time.monotonic() + timeout
    process = None
    reader = None
    output = []
    finished = threading.Event()

    def read_output():
        try:
            output.append(process.stdout.read(MAX_WIRE + 1))
        finally:
            finished.set()

    try:
        process = subprocess.Popen(
            _command(),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env={},
            close_fds=True,
        )
        reader = threading.Thread(target=read_output, daemon=True)
        try:
            reader.start()
        except RuntimeError:
            raise OSError("dns_reader_unavailable") from None
        process.stdin.write(payload)
        process.stdin.close()
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not finished.wait(remaining):
            raise OSError("dns_timeout")
        if not output or len(output[0]) > MAX_WIRE:
            raise OSError("dns_protocol")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise OSError("dns_timeout")
        try:
            process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            raise OSError("dns_timeout") from None
        if process.returncode:
            raise OSError("dns_failed")
        addresses = json.loads(output[0])
        if not isinstance(addresses, list) or not 0 < len(addresses) <= MAX_ADDRESSES:
            raise OSError("dns_protocol")
        if any(not isinstance(item, str) or len(item) > 64 for item in addresses):
            raise OSError("dns_protocol")
        for item in addresses:
            ipaddress.ip_address(item)
        return [(None, None, None, None, (item, port)) for item in addresses]
    except (ValueError, UnicodeError, RecursionError, BrokenPipeError):
        raise OSError("dns_protocol") from None
    finally:
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.wait()
            if reader is not None and reader.ident is not None:
                reader.join(timeout=1)
            for pipe in (process.stdin, process.stdout):
                if pipe and not pipe.closed:
                    pipe.close()


def _child():
    parent = int(sys.argv[1])
    if (
        ctypes.CDLL(None).prctl(1, signal.SIGKILL, 0, 0, 0) != 0
        or os.getppid() != parent
    ):
        raise RuntimeError("parent_guard")
    raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise ValueError("dns_input")
    host, port = json.loads(raw)
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not 0 < len(infos) <= MAX_ADDRESSES:
        raise ValueError("dns_count")
    encoded = json.dumps([item[4][0] for item in infos]).encode("ascii")
    if len(encoded) > MAX_WIRE:
        raise ValueError("dns_output")
    sys.stdout.buffer.write(encoded)


if __name__ == "__main__":
    _child()
