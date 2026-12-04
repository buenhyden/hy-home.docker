"""Records its pid, then reads stdin completely and records the length: did credentials arrive?"""

import os
import sys

with open(sys.argv[-1] + ".pid", "w") as handle:
    handle.write(str(os.getpid()))
data = sys.stdin.buffer.read()
with open(sys.argv[-1], "w") as handle:
    handle.write(str(len(data)))
