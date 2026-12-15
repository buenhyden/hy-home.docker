"""Firecrawl worker metrics proxy: only GET /metrics passes (SPEC-0276 TSK-0044)."""

import http.client
import http.server
import importlib.util
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "firecrawl_metrics_proxy", ROOT / "infra/08-ai/firecrawl/firecrawl_metrics_proxy.py"
)
proxy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(proxy)

METRICS = b"# TYPE nuq_pool_waiting_count gauge\nnuq_pool_waiting_count 0\n"


SEEN: list[str] = []


class Upstream(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        SEEN.append(self.path)
        body = METRICS if self.path == "/metrics" else b"api"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def start(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class ProxyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.upstream = start(
            http.server.ThreadingHTTPServer(("127.0.0.1", 0), Upstream)
        )
        port = cls.upstream.server_address[1]
        cls.proxy = start(
            http.server.ThreadingHTTPServer(
                ("127.0.0.1", 0), proxy.make_handler(port, "127.0.0.1")
            )
        )

    @classmethod
    def tearDownClass(cls):
        for server in (cls.proxy, cls.upstream):
            server.shutdown()
            server.server_close()

    def call(self, method, path, body=None):
        conn = http.client.HTTPConnection(
            "127.0.0.1", self.proxy.server_address[1], timeout=5
        )
        conn.request(method, path, body=body)
        resp = conn.getresponse()
        return resp.status, resp.read()

    def test_get_metrics_is_forwarded(self):
        self.assertEqual(self.call("GET", "/metrics"), (200, METRICS))

    def test_other_paths_and_methods_are_refused_without_reaching_upstream(self):
        SEEN.clear()
        for method, path in (
            ("GET", "/"),
            ("GET", "/v1/scrape"),
            ("GET", "/admin/key/queues"),
            ("GET", "/metrics?x=1"),
            ("GET", "/metrics/../v1/scrape"),
        ):
            self.assertEqual(self.call(method, path)[0], 404, path)
        for method in ("POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"):
            self.assertEqual(self.call(method, "/metrics", b"x")[0], 405, method)
        self.assertEqual(SEEN, [])

    def test_only_worker_ports_are_served(self):
        self.assertEqual(proxy.PORTS, (3006, 3007, 3008))
        self.assertNotIn(3002, proxy.PORTS)

    def test_upstream_failure_is_502(self):
        handler = proxy.make_handler(1, "127.0.0.1")  # nothing listens on port 1
        server = start(http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler))
        try:
            conn = http.client.HTTPConnection(
                "127.0.0.1", server.server_address[1], timeout=10
            )
            conn.request("GET", "/metrics")
            self.assertEqual(conn.getresponse().status, 502)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
