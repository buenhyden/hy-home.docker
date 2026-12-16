"""Parent that owns a guarded child (via post()), then waits to be killed from outside."""

import os
import sys
import threading
import time

sys.path.insert(0, os.environ["RR_BUNDLE"])
from research_report import webhook_transport as wt

pids_file = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
wt._child_command = lambda parent_pid: [
    getattr(sys, "_base_executable", sys.executable),
    os.path.join(here, "_sleep_child.py"),
    pids_file,
]


def go():
    try:
        wt.post(wt.APPROVED_WEBHOOK_URL, b"{}", "t0ken", "192.0.2.0/24", timeout=40)
    except Exception:
        pass


threading.Thread(target=go, daemon=True).start()
while not os.path.exists(pids_file) or not open(pids_file).read().endswith("}"):
    time.sleep(0.05)
print("READY", flush=True)
time.sleep(300)
