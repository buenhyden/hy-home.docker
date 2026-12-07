import ctypes
import json
import os
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

if os.name != "nt":
    raise unittest.SkipTest("Windows backend")

from ._bundle import SCRATCH  # builds the deployed package

# isort: split

from research_report import gateway_receipt, source_transport, winproc
from research_report import webhook_transport as wt

HERE = Path(__file__).resolve().parent
PY = getattr(sys, "_base_executable", sys.executable)
TOKEN = "synthetic-token"
RECEIPT = {
    "id": "0123abcd-0123-4abc-8abc-0123456789ab",
    "persisted": True,
    "duplicate": False,
    "status": "received",
    "candidate_count": 1,
    "status_url": "/v1/ingestions/0123abcd-0123-4abc-8abc-0123456789ab",
}


def read_json(path):
    with open(path) as handle:
        return json.load(handle)


def alive(pid):
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = ctypes.c_void_p
    handle = k32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        k32.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
        return code.value == 259
    finally:
        k32.CloseHandle(ctypes.c_void_p(handle))


def wait_dead(*pids, timeout=10):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if not any(alive(p) for p in pids):
            return True
        time.sleep(0.1)
    return False


class SourceTransport(unittest.TestCase):
    def test_flat_bundle_child_checks_job_and_rejects_loopback(self):
        reply = json.loads(source_transport._run("https://127.0.0.1/", timeout=10))
        self.assertEqual(reply["reason"], "address")
        self.assertFalse(reply["ok"])

    def test_timeout_reaps_job_child(self):
        code = "import sys,time; sys.stdin.buffer.readline(); time.sleep(60)"
        command = [PY, "-I", "-c", code]
        popen = subprocess.Popen
        processes = []

        def spawn(*args, **kwargs):
            process = popen(*args, **kwargs)
            processes.append(process)
            return process

        with (
            mock.patch.object(source_transport, "_command", return_value=command),
            mock.patch.object(source_transport.subprocess, "Popen", side_effect=spawn),
            self.assertRaisesRegex(source_transport.Failure, "timeout"),
        ):
            source_transport._run("https://example.org/", timeout=1)
        self.assertEqual(len(processes), 1)
        self.assertIsNotNone(processes[0].poll())


class FakeGateway:
    """A real TLS server for n8n.hy.home.arpa on loopback with a throw-away certificate."""

    def __init__(self, directory, mode="ok"):
        self.mode, self.captured = mode, []
        cert, key = str(directory / "c.pem"), str(directory / "k.pem")
        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-keyout",
                key,
                "-out",
                cert,
                "-days",
                "2",
                "-subj",
                "/CN=n8n.hy.home.arpa",
                "-addext",
                "subjectAltName=DNS:n8n.hy.home.arpa",
            ],
            capture_output=True,
            check=True,
        )
        self.cafile = cert
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(cert, key)
        self.socket = socket_listen(context)
        self.port = self.socket.getsockname()[1]
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def serve(self):
        while True:
            try:
                conn, _ = self.socket.accept()
            except OSError:
                return
            threading.Thread(target=self.handle, args=(conn,), daemon=True).start()

    def handle(self, conn):
        try:
            data = b""
            while b"\r\n\r\n" not in data:
                chunk = conn.recv(65536)
                if not chunk:
                    return
                data += chunk
            head, _, body = data.partition(b"\r\n\r\n")
            lines = head.decode().split("\r\n")
            headers = {
                k.lower(): v for k, v in (line.split(": ", 1) for line in lines[1:])
            }
            while len(body) < int(headers.get("content-length", 0)):
                body += conn.recv(65536)
            self.captured.append(
                {"request": lines[0], "headers": headers, "body": body}
            )
            if self.mode == "hang":
                time.sleep(60)
                return
            payload = json.dumps(RECEIPT).encode()
            conn.sendall(
                b"HTTP/1.1 201 Created\r\nContent-Type: application/json\r\n"
                b"Content-Length: %d\r\nConnection: close\r\n\r\n"
                % len(payload)
                + payload
            )
        except OSError:
            pass
        finally:
            conn.close()

    def close(self):
        self.socket.close()


def socket_listen(context):
    import socket

    raw = socket.socket()
    raw.bind(("127.0.0.1", 0))
    raw.listen(8)
    return context.wrap_socket(raw, server_side=True)


@unittest.skipUnless(
    shutil.which("openssl"), "openssl needed for the throw-away certificate"
)
class Post(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.dir = Path(tempfile.mkdtemp(prefix="tr-", dir=str(SCRATCH)))
        self.addCleanup(lambda: shutil.rmtree(self.dir, ignore_errors=True))
        self.dump = str(self.dir / "dump.json")
        self.original = wt._child_command

        def restore():
            wt._child_command = self.original

        self.addCleanup(restore)

    def use_fake_child(self, gateway):
        wt._child_command = lambda ppid: [
            PY,
            str(HERE / "_fake_child.py"),
            str(ppid),
            str(gateway.port),
            gateway.cafile,
            self.dump,
        ]

    def test_full_request_through_the_real_child_protocol_and_tls(self):
        gateway = FakeGateway(self.dir)
        self.addCleanup(gateway.close)
        self.use_fake_child(gateway)
        body = json.dumps({"items": [{"title": "x"}]}).encode()
        response = wt.post(
            wt.APPROVED_WEBHOOK_URL, body, TOKEN, "192.0.2.0/24", timeout=20
        )
        self.assertEqual(response.status, 201)
        self.assertEqual(json.loads(response.body), RECEIPT)
        self.assertEqual(
            gateway_receipt.validate(
                response.status, response.content_type, response.body, 1
            ),
            RECEIPT,
        )
        seen = gateway.captured[0]
        self.assertEqual(
            seen["request"], "POST /webhook/hermes-blog-ingestion HTTP/1.1"
        )
        self.assertEqual(seen["body"], body)
        self.assertEqual(seen["headers"]["x-hermes-ingest-token"], TOKEN)
        self.assertEqual(seen["headers"]["host"], "n8n.hy.home.arpa")

    def test_credential_never_reaches_argv_or_environment_and_environment_is_minimal(
        self,
    ):
        gateway = FakeGateway(self.dir)
        self.addCleanup(gateway.close)
        self.use_fake_child(gateway)
        os.environ["RR_TEST_SECRET_PROBE"] = "leak-me"
        self.addCleanup(os.environ.pop, "RR_TEST_SECRET_PROBE", None)
        wt.post(wt.APPROVED_WEBHOOK_URL, b"{}", TOKEN, "192.0.2.0/24", timeout=20)
        dump = read_json(self.dump)
        self.assertNotIn(TOKEN, " ".join(dump["argv"]))
        self.assertEqual({k.upper() for k in dump["env"]}, {"SYSTEMROOT"})
        self.assertEqual(
            os.path.normcase(dump["cwd"]), os.path.normcase(os.environ["SystemRoot"])
        )

    def test_timeout_kills_the_whole_child_tree(self):
        pids = str(self.dir / "pids.json")
        wt._child_command = lambda ppid: [PY, str(HERE / "_sleep_child.py"), pids]
        t0 = time.monotonic()
        with self.assertRaises(wt.TransportFailure) as c:
            wt.post(wt.APPROVED_WEBHOOK_URL, b"{}", TOKEN, "192.0.2.0/24", timeout=2)
        self.assertEqual((c.exception.reason, c.exception.retryable), ("timeout", True))
        self.assertLess(time.monotonic() - t0, 15)
        found = read_json(pids)
        self.assertTrue(wait_dead(found["child"], found["grandchild"]), found)

    def test_unguardable_child_is_killed_before_any_credential_is_sent(self):
        sent = str(self.dir / "sent.txt")
        wt._child_command = lambda ppid: [PY, str(HERE / "_stdin_child.py"), sent]
        original = winproc.Job.assign

        def refuse(self, process):
            raise OSError("assignment refused")

        winproc.Job.assign = refuse
        self.addCleanup(setattr, winproc.Job, "assign", original)
        with self.assertRaises(wt.TransportFailure) as c:
            wt.post(wt.APPROVED_WEBHOOK_URL, b"{}", TOKEN, "192.0.2.0/24", timeout=5)
        self.assertEqual(c.exception.reason, "parent_guard_unavailable")
        self.assertFalse(
            os.path.exists(sent) and Path(sent).read_text() not in ("", "0")
        )
        end = time.monotonic() + 5
        while not os.path.exists(sent + ".pid") and time.monotonic() < end:
            time.sleep(0.05)
        if os.path.exists(sent + ".pid"):
            self.assertTrue(
                wait_dead(int(Path(sent + ".pid").read_text()))
            )  # killed, not left waiting

    def test_child_refuses_to_run_outside_the_parents_job(self):
        gateway = FakeGateway(self.dir)
        self.addCleanup(gateway.close)
        for job in (None, "Local\\hermes-rr-does-not-exist"):
            request = {
                "url": wt.APPROVED_WEBHOOK_URL,
                "body": "e30=",
                "token": TOKEN,
                "policy": "192.0.2.0/24",
                "timeout": 5.0,
            }
            if job:
                request["job"] = job
            result = subprocess.run(
                [
                    PY,
                    str(HERE / "_fake_child.py"),
                    str(os.getpid()),
                    str(gateway.port),
                    gateway.cafile,
                    self.dump,
                ],
                input=json.dumps(request).encode(),
                capture_output=True,
                check=False,
                timeout=30,
            )
            out = json.loads(result.stdout)
            self.assertEqual(out["reason"], "parent_guard_unavailable", out)
            self.assertEqual(result.returncode, 2)
        self.assertEqual(gateway.captured, [])  # nothing was sent

    def test_unresponsive_gateway_times_out_retryably(self):
        gateway = FakeGateway(self.dir, mode="hang")
        self.addCleanup(gateway.close)
        self.use_fake_child(gateway)
        with self.assertRaises(wt.TransportFailure) as c:
            wt.post(wt.APPROVED_WEBHOOK_URL, b"{}", TOKEN, "192.0.2.0/24", timeout=2)
        self.assertEqual(c.exception.reason, "timeout")
        self.assertTrue(c.exception.retryable)


class Job(unittest.TestCase):
    def test_terminate_kills_the_tree(self):
        job = winproc.Job()
        self.addCleanup(job.close)
        pids = str(Path(tempfile.mkdtemp(dir=str(SCRATCH))) / "p.json")
        child = subprocess.Popen([PY, str(HERE / "_sleep_child.py"), pids])
        job.assign(child)
        end = time.monotonic() + 10
        while (
            not (os.path.exists(pids) and Path(pids).read_text().endswith("}"))
            and time.monotonic() < end
        ):
            time.sleep(0.05)
        time.sleep(0.3)
        found = read_json(pids)
        job.terminate()
        self.assertTrue(wait_dead(found["child"], found["grandchild"]))
        child.wait(10)

    def test_closing_the_last_handle_kills_members(self):
        job = winproc.Job()
        child = subprocess.Popen([PY, "-c", "import time; time.sleep(300)"])
        job.assign(child)
        job.close()
        self.assertTrue(wait_dead(child.pid))
        child.wait(10)

    def test_parent_death_kills_the_guarded_children(self):
        pids = str(Path(tempfile.mkdtemp(dir=str(SCRATCH))) / "pp.json")
        parent = subprocess.Popen(
            [PY, str(HERE / "_parent_probe.py"), pids],
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            self.assertEqual(parent.stdout.readline().strip(), "READY")
            found = read_json(pids)
            self.assertTrue(alive(found["child"]) and alive(found["grandchild"]))
            parent.kill()  # TerminateProcess: no handler, no atexit
            parent.wait(10)
            self.assertTrue(wait_dead(found["child"], found["grandchild"]), found)
        finally:
            parent.kill()
            parent.stdout.close()

    def test_membership_check(self):
        job = winproc.Job()
        self.addCleanup(job.close)
        self.assertFalse(winproc.is_member(job.name))  # this process is not in it
        child = subprocess.Popen([PY, "-c", "import time; time.sleep(30)"])
        self.addCleanup(lambda: (child.kill(), child.wait(10)))
        job.assign(child)
        self.assertTrue(winproc.is_member(job.name, pid=child.pid))
        self.assertFalse(winproc.is_member("Local\\no-such-job"))


if __name__ == "__main__":
    unittest.main()
