#!/usr/bin/python3 -I
"""Renew the two Qdrant tokens of the LLM Wiki.

hyhome-wiki-tokens.timer runs this every 30 minutes. A token lives for two hours, so a
stolen one is soon worthless, and the Wiki reads the new file without a restart. The
API gets the alias to read, the worker the collection behind it to write; neither can
make or drop a collection or see another one. The management key signs them and stays
on this host.

Usage: wiki_tokens.py <file of the management key> <folder of the Wiki> <metric file>
"""

import base64
import hashlib
import hmac
import json
import logging
import os
import re
import sys
import tempfile
import time
from pathlib import Path

log = logging.getLogger("wiki_tokens")
SPEC = Path(__file__).resolve().with_name("hy-home-llm-wiki.json")
LIFETIME = 7200
# Folder of the token, the name in the definition that it opens, the access.
TOKENS = (
    ("qdrant-reader", "alias", "r"),
    ("qdrant-collector", "collection", "rw"),
)
NAME = re.compile(r"hy-home-llm-wiki(-g\d{4})?\Z")
METRIC = "hyhome_wiki_qdrant_token_expiry_timestamp_seconds"


def _part(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def sign(key: str, claims: dict) -> str:
    words = ({"alg": "HS256", "typ": "JWT"}, claims)
    text = ".".join(_part(json.dumps(w, separators=(",", ":")).encode()) for w in words)
    seal = hmac.new(key.encode(), text.encode(), hashlib.sha256).digest()
    return f"{text}.{_part(seal)}"


def _replace(target: Path, text: str, mode: int, group: int | None = None) -> None:
    """A new file beside the old one and a rename: no reader sees a half of it."""
    handle, made = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(text)
            file.flush()
            # Before the rename: the Wiki ignores a file it cannot read, in silence.
            if group is not None:
                os.fchown(file.fileno(), -1, group)
            os.fchmod(file.fileno(), mode)
            os.fsync(file.fileno())
        os.replace(made, target)
    except BaseException:
        os.unlink(made)
        raise


def renew(key_file: Path, home: Path, metric: Path, now: int) -> None:
    key = key_file.read_text(encoding="utf-8").strip()
    if len(key) < 32:
        raise ValueError("the management key is missing or too short")
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    expiry, made = now + LIFETIME, []
    for name, field, access in TOKENS:
        if not NAME.fullmatch(spec[field]):
            raise ValueError(f"{field} is not a name of the Wiki")
        folder = home / name
        # Both are looked at before either is written.
        if folder.is_symlink() or not folder.is_dir():
            raise NotADirectoryError(f"{folder} is no folder")
        grant = [{"collection": spec[field], "access": access}]
        made.append((folder, sign(key, {"exp": expiry, "access": grant})))
    for folder, token in made:
        _replace(folder / "key", token, 0o640, folder.stat().st_gid)
    lines = [
        f"# HELP {METRIC} When the Qdrant token of the LLM Wiki ends",
        f"# TYPE {METRIC} gauge",
        *(f'{METRIC}{{token="{folder.name}"}} {expiry}' for folder, _ in made),
    ]
    _replace(metric, "\n".join([*lines, ""]), 0o644)


def main(args: list[str]) -> int:
    logging.basicConfig(format="%(message)s", level=logging.INFO)
    try:
        renew(*map(Path, args), int(time.time()))
    except (OSError, ValueError, KeyError) as error:
        log.error("the tokens were not renewed: %s", error)
        return 1
    log.info("two tokens renewed for %d minutes", LIFETIME // 60)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
