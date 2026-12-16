"""Linux attester DNS supervision, using only synthetic child processes."""

import os
import select
import signal
import socket
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from publisher import attester, dns_resolver
from publisher.source_fetch import FetchFailure


@unittest.skipUnless(sys.platform == "linux", "Linux attester only")
class ResolverTests(unittest.TestCase):
    def test_attester_supplies_the_bounded_resolver(self):
        with patch.object(
            attester.source_fetch, "fetch", return_value="result"
        ) as fetch:
            self.assertEqual(attester._fetch("https://example.com"), "result")
        self.assertIs(fetch.call_args.kwargs["resolve"], dns_resolver.resolve)

    def test_resolver_preserves_all_results_for_vetting(self):
        result = dns_resolver.resolve("localhost", 443, type=socket.SOCK_STREAM)
        self.assertTrue(result)
        self.assertTrue(all(item[4][0] for item in result))
        with self.assertRaises(FetchFailure) as error:
            attester.source_fetch._vet("https://localhost", dns_resolver.resolve)
        self.assertEqual(error.exception.reason, "address")

    def test_mixed_public_and_private_answers_are_refused(self):
        code = 'print(\'["8.8.8.8", "127.0.0.1"]\')'
        with patch.object(
            dns_resolver, "_command", return_value=[sys.executable, "-I", "-c", code]
        ):
            with self.assertRaises(FetchFailure) as error:
                attester.source_fetch._vet("https://example.com", dns_resolver.resolve)
        self.assertEqual(error.exception.reason, "address")

    def test_dns_failure_is_transient(self):
        command = [sys.executable, "-I", "-c", "raise SystemExit(1)"]
        with patch.object(dns_resolver, "_command", return_value=command):
            with self.assertRaises(FetchFailure) as error:
                attester.source_fetch._vet("https://example.com", dns_resolver.resolve)
        self.assertEqual(
            (error.exception.reason, error.exception.transient), ("dns", True)
        )

    def test_timeout_kills_and_reaps_child(self):
        children = []
        original = subprocess.Popen

        def spawn(*args, **kwargs):
            process = original(*args, **kwargs)
            children.append(process)
            return process

        command = [sys.executable, "-I", "-c", "import time; time.sleep(60)"]
        start = time.monotonic()
        with (
            patch.object(dns_resolver, "_command", return_value=command),
            patch.object(dns_resolver.subprocess, "Popen", side_effect=spawn),
        ):
            with self.assertRaises(OSError):
                dns_resolver.resolve(
                    "example.com", 443, type=socket.SOCK_STREAM, timeout=0.2
                )
        self.assertLess(time.monotonic() - start, 4)
        self.assertIsNotNone(children[0].returncode)
        self.assertFalse(os.path.exists(f"/proc/{children[0].pid}"))

    def test_interruption_kills_and_reaps_child(self):
        children = []
        original = subprocess.Popen
        event_type = threading.Event
        finished = event_type()
        events = iter([finished])

        def event_factory():
            return next(events, None) or event_type()

        def spawn(*args, **kwargs):
            process = original(*args, **kwargs)
            children.append(process)
            return process

        command = [sys.executable, "-I", "-c", "import time; time.sleep(60)"]
        with (
            patch.object(dns_resolver, "_command", return_value=command),
            patch.object(dns_resolver.subprocess, "Popen", side_effect=spawn),
            patch.object(dns_resolver.threading, "Event", side_effect=event_factory),
            patch.object(finished, "wait", side_effect=KeyboardInterrupt),
        ):
            with self.assertRaises(KeyboardInterrupt):
                dns_resolver.resolve("example.com", 443, type=socket.SOCK_STREAM)
        self.assertIsNotNone(children[0].returncode)

    def test_reader_start_failure_becomes_a_transient_dns_failure(self):
        command = [sys.executable, "-I", "-c", "import time; time.sleep(60)"]
        children = []
        original = subprocess.Popen

        def spawn(*args, **kwargs):
            process = original(*args, **kwargs)
            children.append(process)
            return process

        with (
            patch.object(dns_resolver, "_command", return_value=command),
            patch.object(dns_resolver.subprocess, "Popen", side_effect=spawn),
            patch.object(
                dns_resolver.threading.Thread,
                "start",
                side_effect=RuntimeError("start failed"),
            ),
        ):
            with self.assertRaises(FetchFailure) as error:
                attester.source_fetch._vet("https://example.com", dns_resolver.resolve)
            self.assertEqual(
                (error.exception.reason, error.exception.transient), ("dns", True)
            )
        self.assertIsNotNone(children[0].returncode)

    def test_malformed_oversized_and_failure_are_rejected(self):
        for output in (
            "not-json",
            "[]",
            '["bad-address"]',
            "x" * 20000,
            "[" * 2000 + "]" * 2000,
        ):
            code = f"import sys; sys.stdout.write({output!r})"
            with (
                self.subTest(output=output[:20]),
                patch.object(
                    dns_resolver,
                    "_command",
                    return_value=[sys.executable, "-I", "-c", code],
                ),
            ):
                with self.assertRaises(OSError):
                    dns_resolver.resolve("example.com", 443, type=socket.SOCK_STREAM)

    def test_parent_guard_refusal_precedes_dns(self):
        for result, parent in ((-1, 17), (0, 18)):
            with (
                self.subTest(result=result, parent=parent),
                patch.object(sys, "argv", ["resolver", "17"]),
                patch.object(
                    dns_resolver.ctypes,
                    "CDLL",
                    return_value=SimpleNamespace(
                        prctl=lambda *args, value=result: value
                    ),
                ),
                patch.object(dns_resolver.os, "getppid", return_value=parent),
                patch.object(dns_resolver.socket, "getaddrinfo") as lookup,
            ):
                with self.assertRaises(RuntimeError):
                    dns_resolver._child()
                lookup.assert_not_called()

    @unittest.skipUnless(
        hasattr(os, "pidfd_open") and hasattr(signal, "pidfd_send_signal"),
        "pidfd required",
    )
    def test_real_helper_dies_when_its_parent_is_killed(self):
        workload = str(Path(__file__).resolve().parents[1])
        child_code = (
            "import sys,time;sys.path.insert(0," + repr(workload) + ");"
            "from publisher import dns_resolver as d;"
            "d.socket.getaddrinfo=lambda *a,**k:(print('READY',flush=True),time.sleep(60));"
            "d._child()"
        )
        supervisor_code = (
            "import os,subprocess,sys,time;"
            "p=subprocess.Popen([sys.executable,'-I','-c',"
            + repr(child_code)
            + ",str(os.getpid())],"
            "stdin=subprocess.PIPE);"
            "p.stdin.write(b'[\"example.com\",443]');p.stdin.close();"
            "print(p.pid,flush=True);time.sleep(60)"
        )
        supervisor = subprocess.Popen(
            [sys.executable, "-I", "-c", supervisor_code],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0,
        )
        child = None
        child_fd = None
        try:
            self.assertTrue(select.select([supervisor.stdout], [], [], 5)[0])
            child = int(supervisor.stdout.readline())
            child_fd = os.pidfd_open(child)
            self.assertTrue(select.select([supervisor.stdout], [], [], 5)[0])
            self.assertEqual(supervisor.stdout.readline().strip(), b"READY")
            supervisor.kill()
            supervisor.wait(timeout=5)
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                try:
                    state = Path(f"/proc/{child}/stat").read_text().split()[2]
                except (FileNotFoundError, ProcessLookupError):
                    # The child can exit between opening and reading the file.
                    break
                if state == "Z":
                    break
                time.sleep(0.05)
            else:
                self.fail("resolver survived parent death")
        finally:
            if supervisor.poll() is None:
                supervisor.kill()
            supervisor.wait(timeout=5)
            supervisor.stdout.close()
            if child_fd is not None:
                try:
                    signal.pidfd_send_signal(child_fd, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                os.close(child_fd)


if __name__ == "__main__":
    unittest.main()
