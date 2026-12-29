#!/usr/bin/env python3
"""Drop the read positions of removed containers from Alloy's position file.

Alloy rewrites the whole file every 10 seconds and never drops a removed container.
Reads the tar of `docker cp CONTAINER:FILE -` on stdin and writes a tar for
`docker cp - CONTAINER:DIR` on stdout, with the owner and mode unchanged. The arguments
are the full IDs of all containers that exist. RUN-0040 has the procedure.
"""

import io
import re
import sys
import tarfile

BLOCK = re.compile(
    r"  \? path: (?P<path>[^\n]+)\n    labels: [^\n]*\n  : [^\n]+\n", re.ASCII
)
CURSOR = re.compile(r"cursor-([0-9a-f]{64})\Z")
ID = re.compile(r"[0-9a-f]{64}\Z")


def prune(text, existing):
    """Return the text without the blocks of removed containers, and both counts."""
    head = "positions:\n"
    if not text.startswith(head):
        raise ValueError("unknown position file")
    kept, dropped, at = [], 0, len(head)
    while at < len(text):
        block = BLOCK.match(text, at)
        if block is None:
            raise ValueError("unknown position entry")
        cursor = CURSOR.match(block["path"])
        # An entry that names no container is not ours to judge.
        if cursor and cursor[1] not in existing:
            dropped += 1
        else:
            kept.append(block[0])
        at = block.end()
    if not kept:
        raise ValueError("no entry would remain")
    return head + "".join(kept), len(kept), dropped


def main(ids, source, target):
    if not ids or not all(ID.match(i) for i in ids):
        raise ValueError("give the full ID of every container")
    with tarfile.open(fileobj=source, mode="r|") as tar:
        member = tar.next()
        if member is None or not member.isfile():
            raise ValueError("the input holds no file")
        text = tar.extractfile(member).read().decode("utf-8")
    result, kept, dropped = prune(text, frozenset(ids))
    data = result.encode("utf-8")
    member.size = len(data)
    with tarfile.open(fileobj=target, mode="w|") as tar:
        tar.addfile(member, io.BytesIO(data))
    print(
        f"kept {kept}, dropped {dropped}, {len(text)} -> {len(result)} characters",
        file=sys.stderr,
    )


if __name__ == "__main__":
    try:
        main(sys.argv[1:], sys.stdin.buffer, sys.stdout.buffer)
    except (ValueError, tarfile.TarError) as error:
        sys.exit(f"STOP: {error}")
