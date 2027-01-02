from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
VERIFY_FAST = ROOT / "scripts/validation/verify-fast.sh"
PRE_PUSH_GUARD = ROOT / "scripts/hooks/pre-push-guard.sh"


def _clean_git_env() -> dict[str, str]:
    return {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("GIT_") and k != "PRE_COMMIT_REMOTE_BRANCH"
    }


def _init_temp_repo(base: pathlib.Path) -> tuple[pathlib.Path, str]:
    repo = base / "repo"
    repo.mkdir()
    env = _clean_git_env()
    subprocess.run(
        ["git", "init", "-q", "-b", "feat/test"], cwd=repo, env=env, check=True
    )
    subprocess.run(
        ["git", "config", "user.email", "test@example.invalid"],
        cwd=repo,
        env=env,
        check=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test"], cwd=repo, env=env, check=True
    )
    (repo / "README.md").write_text("# Test\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=repo, env=env, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, env=env, check=True)
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=repo, env=env, text=True
    ).strip()
    return repo, head


class VerifyFastTests(unittest.TestCase):
    def test_help_and_unknown_argument(self) -> None:
        help_result = subprocess.run(
            ["bash", str(VERIFY_FAST), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(0, help_result.returncode, help_result.stderr)
        self.assertIn("Usage: verify-fast.sh", help_result.stdout)

        bad_result = subprocess.run(
            ["bash", str(VERIFY_FAST), "--unknown-flag"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(2, bad_result.returncode)
        self.assertIn("unknown argument", bad_result.stderr)

    def test_clean_repo_passes_and_residual_temp_dirs_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo, _ = _init_temp_repo(pathlib.Path(tmp))
            clean = subprocess.run(
                ["bash", str(VERIFY_FAST), "--changed", "--root", str(repo)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, clean.returncode, clean.stderr)
            self.assertIn("PASS: verify-fast", clean.stdout)

            for forbidden in (".workspace-tmp", ".workspace"):
                with self.subTest(forbidden=forbidden):
                    target = repo / forbidden
                    target.mkdir()
                    blocked = subprocess.run(
                        ["bash", str(VERIFY_FAST), "--changed", "--root", str(repo)],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(2, blocked.returncode)
                    self.assertIn(forbidden, blocked.stderr)
                    self.assertIn("rm -rf", blocked.stderr)
                    shutil.rmtree(target)

    def test_forbidden_agent_surfaces_and_instruction_files_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo, _ = _init_temp_repo(pathlib.Path(tmp))
            # Allowed 3 agent dirs, 2 instruction files, and nested Stage 00 architecture pass
            for allowed_dir in (
                ".agents",
                ".claude",
                ".codex",
                "docs/00.workspace/02.architecture/01.descriptions",
            ):
                (repo / allowed_dir).mkdir(parents=True, exist_ok=True)
            (repo / "AGENTS.md").write_text("# AGENTS\n", encoding="utf-8")
            (repo / "CLAUDE.md").write_text("# CLAUDE\n", encoding="utf-8")
            allowed = subprocess.run(
                ["bash", str(VERIFY_FAST), "--changed", "--root", str(repo)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, allowed.returncode, allowed.stderr)

            for forbidden_dir in (
                ".agent",
                ".gemini",
                ".cursor",
                ".windsurf",
                "docs/02.architecture",
            ):
                with self.subTest(forbidden_dir=forbidden_dir):
                    target = repo / forbidden_dir
                    target.mkdir(parents=True, exist_ok=True)
                    blocked = subprocess.run(
                        ["bash", str(VERIFY_FAST), "--changed", "--root", str(repo)],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(2, blocked.returncode)
                    self.assertIn(forbidden_dir, blocked.stderr)
                    self.assertIn("rm -rf", blocked.stderr)
                    shutil.rmtree(target)

            for forbidden_file in (
                "GEMINI.md",
                "AGENTS.override.md",
                "CLAUDE.local.md",
                "CODEX.md",
                "docs/GEMINI.md",
            ):
                with self.subTest(forbidden_file=forbidden_file):
                    target = repo / forbidden_file
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text("# forbidden\n", encoding="utf-8")
                    blocked = subprocess.run(
                        ["bash", str(VERIFY_FAST), "--changed", "--root", str(repo)],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(2, blocked.returncode)
                    self.assertIn(forbidden_file, blocked.stderr)
                    self.assertIn("rm -f", blocked.stderr)
                    target.unlink()

    def test_pre_push_guard_invokes_verify_fast_on_real_feature_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo, head = _init_temp_repo(pathlib.Path(tmp))
            hooks_dir = repo / "scripts/hooks"
            val_dir = repo / "scripts/validation"
            hooks_dir.mkdir(parents=True)
            val_dir.mkdir(parents=True)
            guard_copy = hooks_dir / "pre-push-guard.sh"
            verify_copy = val_dir / "verify-fast.sh"
            shutil.copy2(PRE_PUSH_GUARD, guard_copy)
            shutil.copy2(VERIFY_FAST, verify_copy)
            guard_copy.chmod(0o755)
            verify_copy.chmod(0o755)

            stdin_payload = (
                f"refs/heads/feat/test {head} refs/heads/feat/test {'0' * 40}\n"
            )
            env = _clean_git_env()

            # Clean push passes and runs verify-fast
            ok = subprocess.run(
                ["bash", str(guard_copy)],
                cwd=repo,
                input=stdin_payload,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(0, ok.returncode, ok.stderr)
            self.assertIn("PASS: verify-fast", ok.stdout)

            # Residual .workspace-tmp blocks the feature push with exit 2
            (repo / ".workspace-tmp").mkdir()
            blocked = subprocess.run(
                ["bash", str(guard_copy)],
                cwd=repo,
                input=stdin_payload,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(2, blocked.returncode)
            self.assertIn(".workspace-tmp", blocked.stderr)

            # Explicit HY_HOME_PRE_PUSH_VERIFY=0 skips verify-fast cleanly
            env["HY_HOME_PRE_PUSH_VERIFY"] = "0"
            skipped = subprocess.run(
                ["bash", str(guard_copy)],
                cwd=repo,
                input=stdin_payload,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(0, skipped.returncode, skipped.stderr)


if __name__ == "__main__":
    unittest.main()
