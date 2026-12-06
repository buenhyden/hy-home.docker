#!/usr/bin/env python3
"""Call a registered self-hosted service for Claude Code or Codex (TSK-0048).

Reads the JSON payload from stdin and credentials from owner-provided files
(never argv). Prints one JSON result; exit 0 = OK, 2 = refused before send,
1 = any other outcome (the caller must not retry UNKNOWN_OUTCOME).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.lib.ops import agent_service_call as svc  # noqa: E402


def _secret(path: str) -> str:
    return Path(path).read_text(encoding="utf-8").strip()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("service", choices=sorted(svc.ORIGINS))
    parser.add_argument("operation")
    parser.add_argument("--credential-file", required=True)
    parser.add_argument("--ca-file", default=os.environ.get("HYHOME_CA_FILE"))
    parser.add_argument("--cloud-credential-file")
    parser.add_argument("--cloud-budget-file")
    parser.add_argument(
        "--public",
        action="store_true",
        help="content is public; only then may Firecrawl fall back to the cloud",
    )
    args = parser.parse_args(argv)
    if not args.ca_file:
        print(
            json.dumps({"outcome": "REFUSED_LOCAL", "error": "HOME CA file required"})
        )
        return 2
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        cloud = None
        if args.cloud_credential_file and args.cloud_budget_file:
            cloud = (
                _secret(args.cloud_credential_file),
                svc.opener(None),
                svc.Budget(args.cloud_budget_file),
                args.public,
            )
        result = svc.call(
            args.service,
            args.operation,
            payload,
            _secret(args.credential_file),
            svc.opener(args.ca_file),
            cloud=cloud,
        )
    except (svc.CallError, ValueError, OSError) as error:
        print(json.dumps({"outcome": "REFUSED_LOCAL", "error": str(error)}))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["outcome"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
