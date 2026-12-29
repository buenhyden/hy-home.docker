"""The position file keeps every existing container and loses the removed ones."""

import contextlib
import importlib.util
import io
import tarfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "prune_positions",
    ROOT / "infra/06-observability/alloy/scripts/prune_positions.py",
)
prune_positions = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prune_positions)

LIVE, GONE = "a" * 64, "b" * 64


def entry(path, labels='{a="1"}'):
    return f"  ? path: {path}\n    labels: '{labels}'\n  : \"1798529660\"\n"


def packed(text):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w|") as tar:
        info = tarfile.TarInfo("positions.yml")
        info.size, info.mode, info.uid, info.gid = len(text), 0o600, 473, 473
        tar.addfile(info, io.BytesIO(text.encode()))
    return io.BytesIO(out.getvalue())


class PrunePositionsTests(unittest.TestCase):
    def test_only_removed_containers_go(self) -> None:
        live = entry(f"cursor-{LIVE}") + entry(f"cursor-{LIVE}", '{a="2"}')
        file = entry("/var/log/some.log")
        text = "positions:\n" + entry(f"cursor-{GONE}") + live + file
        self.assertEqual(
            ("positions:\n" + live + file, 3, 1), prune_positions.prune(text, {LIVE})
        )

    def test_owner_and_mode_survive(self) -> None:
        text = "positions:\n" + entry(f"cursor-{LIVE}") + entry(f"cursor-{GONE}")
        out = io.BytesIO()
        with contextlib.redirect_stderr(io.StringIO()) as said:
            prune_positions.main([LIVE], packed(text), out)
        with tarfile.open(fileobj=io.BytesIO(out.getvalue())) as tar:
            info = tar.getmember("positions.yml")
            self.assertEqual((0o600, 473, 473), (info.mode, info.uid, info.gid))
            self.assertEqual(
                "positions:\n" + entry(f"cursor-{LIVE}"),
                tar.extractfile(info).read().decode(),
            )
        self.assertIn("kept 1, dropped 1", said.getvalue())

    def test_doubtful_input_changes_nothing(self) -> None:
        good = "positions:\n" + entry(f"cursor-{LIVE}")
        for ids, text in (
            ([], good),
            ([LIVE[:12]], good),
            ([GONE], good),
            ([LIVE], "other: 1\n"),
            ([LIVE], good + "  odd\n"),
        ):
            with self.subTest(ids=ids, text=text[-8:]):
                out = io.BytesIO()
                with self.assertRaises(ValueError):
                    prune_positions.main(ids, packed(text), out)
                self.assertEqual(b"", out.getvalue())


if __name__ == "__main__":
    unittest.main()
