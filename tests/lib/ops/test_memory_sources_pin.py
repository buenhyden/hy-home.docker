"""Source pins are re-confirmed against the current baseline, never an old commit.

Synthetic Git repositories only; nothing here opens a real memory store.
"""

from __future__ import annotations

import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.lib.ops.memory_sources import reuse_state, source_state

GIT = (
    "git",
    "-c",
    "user.name=t",
    "-c",
    "user.email=t@example.invalid",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "init.defaultBranch=main",
)


def _git(cwd: Path, *arguments: str) -> str:
    return subprocess.run(
        (*GIT, *arguments), cwd=cwd, capture_output=True, text=True, check=True
    ).stdout.strip()


def _repository(base: Path, name: str, text: str) -> Path:
    """One synthetic repository; the name makes each root commit distinct."""
    root = base / name
    root.mkdir()
    (root / "owner.md").write_text(text)
    _git(root, "init", "-q")
    _git(root, "add", "owner.md")
    _git(root, "commit", "-qm", f"seed {name}")
    return root


def _pin(text: str, **extra: str) -> dict[str, str]:
    return {
        "kind": "repository-file",
        "path": "owner.md",
        "hash_algorithm": "sha256",
        "digest": hashlib.sha256(text.encode()).hexdigest(),
        "context": "synthetic pin",
        **extra,
    }


class SourcePinTests(unittest.TestCase):
    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.base = Path(self._directory.name).resolve()

    def tearDown(self) -> None:
        self._directory.cleanup()

    def test_a_pin_without_a_revision_is_confirmed_by_the_current_owner(self) -> None:
        root = _repository(self.base, "w", "reviewed")
        self.assertEqual("current", source_state(_pin("reviewed"), root))
        self.assertEqual("current", reuse_state("current", [_pin("reviewed")], root))

    def test_a_revision_absent_from_the_history_is_not_needed(self) -> None:
        # The old history is gone (a new root commit holds the same owner),
        # so the recorded revision names an object this repository lacks.
        old = _repository(self.base, "old", "reviewed")
        revision = _git(old, "rev-parse", "HEAD")
        fresh = _repository(self.base, "fresh", "reviewed")
        with self.assertRaises(subprocess.CalledProcessError):
            _git(fresh, "cat-file", "-e", f"{revision}^{{commit}}")
        pin = _pin("reviewed", revision=revision)
        self.assertEqual("current", source_state(pin, fresh))

    def test_changing_only_the_revision_never_revalidates_a_changed_owner(
        self,
    ) -> None:
        root = _repository(self.base, "w", "reviewed")
        pin = _pin("reviewed", revision=_git(root, "rev-parse", "HEAD"))
        (root / "owner.md").write_text("rewritten")
        _git(root, "commit", "-qam", "rewrite")
        self.assertEqual("changed", source_state(pin, root))
        moved = {**pin, "revision": _git(root, "rev-parse", "HEAD")}
        self.assertEqual("changed", source_state(moved, root))
        self.assertEqual("needs-review", reuse_state("current", [moved], root))
        # Re-review: a new pin of the current content is current again.
        self.assertEqual("current", source_state(_pin("rewritten"), root))

    def test_a_removed_owner_is_not_used_until_re_reviewed(self) -> None:
        root = _repository(self.base, "w", "reviewed")
        _git(root, "rm", "-q", "owner.md")
        _git(root, "commit", "-qm", "remove")
        (root / "owner.md").write_text("reviewed")  # untracked leftover
        self.assertEqual("unavailable", source_state(_pin("reviewed"), root))
        self.assertEqual(
            "needs-review", reuse_state("current", [_pin("reviewed")], root)
        )

    def test_worktree_bytes_must_match_the_current_baseline(self) -> None:
        root = _repository(self.base, "w", "reviewed")
        pin = _pin("reviewed", revision=_git(root, "rev-parse", "HEAD"))
        (root / "owner.md").write_text("rewritten")
        _git(root, "commit", "-qam", "rewrite")
        # An uncommitted revert to the pinned bytes is not the current baseline.
        (root / "owner.md").write_text("reviewed")
        self.assertEqual("changed", source_state(pin, root))

    def test_review_state_still_gates_reuse(self) -> None:
        root = _repository(self.base, "w", "reviewed")
        for state in ("candidate", "needs-review", "withdrawn"):
            with self.subTest(state=state):
                self.assertEqual(state, reuse_state(state, [_pin("reviewed")], root))

    def test_a_malformed_revision_is_still_refused(self) -> None:
        root = _repository(self.base, "w", "reviewed")
        for revision in ("main", "", "HEAD~1"):
            with self.subTest(revision=revision):
                pin = _pin("reviewed", revision=revision)
                self.assertEqual("unavailable", source_state(pin, root))


if __name__ == "__main__":
    unittest.main()
