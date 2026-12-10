"""Read-only Firecrawl worker metrics proxy (SPEC-0276 TSK-0044, D-OBS stage 2).

The pinned Firecrawl API binds every port on all addresses, so Prometheus must
not share a network with it. This proxy joins firecrawl_data_net and
firecrawl_metrics_net and forwards only ``GET /metrics`` on the worker ports
(3006 NuQ worker, 3007 prefetch, 3008 concurrency-queue reconciler) to the same
port on firecrawl-api. Every other method, path or port is refused; no request
body is read and the upstream answer is bounded in time and size.
"""

import http.client
import http.server
import sys
import threading

UPSTREAM = "firecrawl-api"
PORTS = (3006, 3007, 3008)
TIMEOUT_SECONDS = 5
MAX_BYTES = 4 * 1024 * 1024


def make_handler(port, upstream=UPSTREAM):
    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = "firecrawl-metrics-proxy"
        sys_version = ""

        def _refuse(self, status):
            self.send_response(status)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()

        def do_GET(self):
            if self.path != "/metrics":
                return self._refuse(404)
            try:
                conn = http.client.HTTPConnection(
                    upstream, port, timeout=TIMEOUT_SECONDS
                )
                conn.request("GET", "/metrics", headers={"Accept": "text/plain"})
                resp = conn.getresponse()
                body = resp.read(MAX_BYTES + 1)
                conn.close()
            except OSError:
                return self._refuse(502)
            if resp.status != 200 or len(body) > MAX_BYTES:
                return self._refuse(502)
            self.send_response(200)
            self.send_header(
                "Content-Type",
                resp.getheader("Content-Type", "text/plain; version=0.0.4"),
            )
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_HEAD(self):
            self._refuse(405)

        do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = do_HEAD

        def log_message(self, fmt, *args):
            # Status lines only; the request carries no secret or query.
            sys.stderr.write(f"{port} {fmt % args}\n")

    return Handler


def serve(ports=PORTS, host="0.0.0.0", upstream=UPSTREAM):
    servers = [
        http.server.ThreadingHTTPServer((host, p), make_handler(p, upstream))
        for p in ports
    ]
    for s in servers[1:]:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    servers[0].serve_forever()


if __name__ == "__main__":
    # Listen on the firecrawl_metrics_net address only, so firecrawl_data_net
    # peers cannot use the proxy either.
    serve(host=sys.argv[1] if len(sys.argv) > 1 else "0.0.0.0")
