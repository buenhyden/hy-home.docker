#!/usr/bin/env python3
"""Plan a source-bound explicit Compose selection, or run an operator plan."""

import argparse
import json
import re
import signal
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.lib.ops.compose_start import (  # noqa: E402
    create_plan,
    execute_plan,
    load_plan,
    recover_abandoned,
    recover_start,
)
from scripts.operations.lab import LabError  # noqa: E402


def _interrupt(signum, frame):
    raise KeyboardInterrupt


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, '{"result":"BLOCKED"}\n')


def main(argv=None):
    parser = SafeParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan")
    selection = plan.add_mutually_exclusive_group(required=True)
    selection.add_argument("--selection", choices=["HOME"])
    selection.add_argument("--profile", action="append")
    selection.add_argument("--target", action="append")
    plan.add_argument("--dev-data-expected", choices=["on", "off"])
    up = commands.add_parser("up")
    up.add_argument("--plan", required=True)
    recover = commands.add_parser("recover")
    # Without --token, recover every owned start whose process has exited.
    recover.add_argument("--token")
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            mode = "home" if args.selection else "profile" if args.profile else "target"
            values = args.profile or args.target or []
            result = create_plan(
                args.root,
                mode=mode,
                values=values,
                dev_data_expected=args.dev_data_expected,
            )
        elif args.command == "up":
            if args.root != ROOT:
                raise ValueError("unsupported_execution_root")
            # SIGTERM ends a start like Ctrl-C, so the claim's token is printed.
            signal.signal(signal.SIGTERM, _interrupt)
            result = execute_plan(args.root, load_plan(args.root, args.plan))
        else:
            if args.root != ROOT:
                raise ValueError("unsupported_execution_root")
            result = (
                recover_start(args.root, args.token)
                if args.token
                else recover_abandoned(args.root)
            )
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        LabError,
        subprocess.SubprocessError,
    ) as error:
        # Only a fixed refusal code (e.g. cpus_budget_exceeded) is named;
        # other text may carry paths, so it is reduced to the class name.
        text = str(error)
        reason = (
            text
            if re.fullmatch(r"[a-z][a-z0-9_]{0,63}", text)
            else type(error).__name__
        )
        print(json.dumps({"reason": reason, "result": "BLOCKED"}))
        return 2
    except KeyboardInterrupt:
        # execute_plan returns a claim's token itself; this is before any claim.
        print(json.dumps({"result": "BLOCKED"}))
        return 130
    print(json.dumps(result, sort_keys=True, ensure_ascii=True))
    return 1 if result.get("result") in {"START_FAILED", "RECOVERY_BLOCKED"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
