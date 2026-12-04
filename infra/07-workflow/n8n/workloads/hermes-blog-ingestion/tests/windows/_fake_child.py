"""Fake transport child: the real child protocol (_child_main) with test seams for the network.

argv: <parent pid> <port> <cafile> <dump file>
The seams mirror what the unit tests of the original transport inject: a resolver answer
that passes the address policy and a connector that reaches the local fake server.
"""

import importlib.util
import json
import os
import socket
import ssl
import sys

# Load the module the way the production child does: standalone from its file, no package.
_spec = importlib.util.spec_from_file_location(
    "webhook_transport",
    os.path.join(
        os.path.dirname(__file__), "..", "..", "hermes-plugin", "webhook_transport.py"
    ),
)
wt = importlib.util.module_from_spec(_spec)
sys.modules["webhook_transport"] = wt
_spec.loader.exec_module(wt)

parent_pid, port, cafile, dump = (
    int(sys.argv[1]),
    int(sys.argv[2]),
    sys.argv[3],
    sys.argv[4],
)
with open(dump, "w") as handle:
    json.dump({"env": sorted(os.environ), "cwd": os.getcwd(), "argv": sys.argv}, handle)

context = ssl.create_default_context(cafile=cafile)
real = wt.send_once


def seamed(url, body, token, policy, *, timeout):
    def resolver(host, p, **kw):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.10", p))]

    def connector(ip, p, hostname, t, ctx):
        raw = socket.create_connection(("127.0.0.1", port), t)
        return ctx.wrap_socket(raw, server_hostname=hostname)

    return real(
        url,
        body,
        token,
        policy,
        timeout=timeout,
        resolver=resolver,
        connector=connector,
        context=context,
    )


wt.send_once = seamed
raise SystemExit(wt._child_main(parent_pid))
