"""Sleeping child that spawns a grandchild; records pids; never reads stdin."""

import json
import subprocess
import sys
import time

grand = subprocess.Popen(
    [
        getattr(sys, "_base_executable", sys.executable),
        "-c",
        "import time; time.sleep(300)",
    ]
)
with open(sys.argv[-1], "w") as handle:
    json.dump({"child": __import__("os").getpid(), "grandchild": grand.pid}, handle)
time.sleep(300)
