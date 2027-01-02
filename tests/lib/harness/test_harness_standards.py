from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import tomllib
import unittest

import yaml

from scripts.lib.harness import (
    anti_tamper,
    eval_flywheel,
    harness_profile,
    otel_trace,
    workspace_scratch,
)

ROOT = pathlib.Path(__file__).resolve().parents[3]


class HarnessStandardsTests(unittest.TestCase):
    def test_workspace_profile_yaml_and_manifest_zero_drift(self) -> None:
        profile = yaml.safe_load(
            (ROOT / ".agents/config/workspace-profile.yaml").read_text(encoding="utf-8")
        )
        self.assertEqual("2027.01.3", profile["schema_version"])
        self.assertEqual("container-infra", profile["role_purpose"])
        self.assertEqual("posix-shell", profile["pack"])
        codification = profile["periodic_request_codification"]
        self.assertEqual("weekly", codification["cadence"])
        self.assertEqual(2, codification["min_recurrence_threshold"])
        self.assertEqual(30, codification["stale_rule_prune_days"])
        self.assertEqual([], harness_profile.drift(ROOT))

    def test_harness_routing_2027_01_01_four_tier_and_codex_profiles(self) -> None:
        routing = json.loads(
            (ROOT / ".agents/config/harness-routing.json").read_text(encoding="utf-8")
        )
        self.assertTrue(routing["zero_token_deterministic_first"])
        self.assertEqual(2, routing["escalate_after_consecutive_identical_failures"])
        self.assertEqual(
            "claude-fable-5-2", routing["providers"]["claude"]["reasoning"]["model"]
        )
        self.assertEqual(
            "gpt-6.1-terra", routing["providers"]["codex"]["implementation"]["model"]
        )
        self.assertEqual(
            "gemini-4-hydrogen-low",
            routing["providers"]["antigravity"]["bounded"]["model"],
        )

        codex = tomllib.loads((ROOT / ".codex/config.toml").read_text(encoding="utf-8"))
        self.assertFalse(codex["memories"]["generate_memories"])
        self.assertFalse(codex["memories"]["use_memories"])
        self.assertEqual("gpt-6.3-astra", codex["profiles"]["reasoning"]["model"])
        self.assertEqual("gpt-6-luna", codex["profiles"]["bounded"]["model"])

    def test_golden_dataset_has_fifteen_cases_across_all_three_classes(self) -> None:
        dataset = json.loads(
            (ROOT / ".agents/evaluations/golden-dataset.json").read_text(
                encoding="utf-8"
            )
        )
        cases = dataset["cases"]
        self.assertGreaterEqual(len(cases), 15)
        classes = {case["class"] for case in cases}
        self.assertEqual({"golden", "trajectory", "adversarial"}, classes)

    def test_clean_workspace_tmp_sh_and_python_scratch_helper(self) -> None:
        script = ROOT / "scripts/harness/packs/posix-shell/clean-workspace-tmp.sh"
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            scratch = base / ".workspace-tmp" / "sub"
            scratch.mkdir(parents=True)
            (scratch / "note.txt").write_text("temp\n", encoding="utf-8")
            proc = subprocess.run(
                ["sh", str(script), "--root", str(base)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, proc.returncode, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["removed"])
            self.assertFalse((base / ".workspace-tmp").exists())

            # Python helper matches contract and refuses symlinks
            (base / ".workspace-tmp").mkdir()
            (base / ".workspace-tmp/file.txt").write_text("x", encoding="utf-8")
            result = workspace_scratch.clean_workspace_tmp(base)
            self.assertTrue(result["removed"])
            self.assertFalse((base / ".workspace-tmp").exists())

            # POSIX pack verify-fast.sh passes on clean temp git repo
            pack_verify = ROOT / "scripts/harness/packs/posix-shell/verify-fast.sh"
            subprocess.run(["git", "init", "-q"], cwd=base, check=True)
            subprocess.run(
                ["git", "config", "user.email", "t@example.invalid"],
                cwd=base,
                check=True,
            )
            subprocess.run(["git", "config", "user.name", "Test"], cwd=base, check=True)
            (base / "README.md").write_text("# ok\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=base, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=base, check=True)
            vproc = subprocess.run(
                ["sh", str(pack_verify), "--root", str(base)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, vproc.returncode, vproc.stderr)
            self.assertEqual("pass", json.loads(vproc.stdout)["status"])

    def test_otel_trace_budgets_and_runtime_profile(self) -> None:
        runtime = json.loads(
            (ROOT / ".agents/config/workspace-runtime-profile.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(4, runtime["concurrency"]["max_parallel_agents"])
        budgets = runtime["budgets"]
        self.assertEqual(60, budgets["max_steps"])
        self.assertEqual(1800, budgets["max_wall_time_sec"])
        self.assertEqual(500000, budgets["max_tokens"])
        self.assertEqual(10.0, budgets["max_cost_usd"])

        ok = otel_trace.check_budgets(
            {"steps": 10, "wall_time_sec": 30, "tokens": 5000, "cost_usd": 0.5},
            budgets,
        )
        self.assertEqual("within_budget", ok["status"])
        over = otel_trace.check_budgets(
            {"steps": 61, "wall_time_sec": 30, "tokens": 5000, "cost_usd": 0.5},
            budgets,
        )
        self.assertEqual("exceeded", over["status"])
        self.assertEqual(["max_steps"], [v["dimension"] for v in over["violations"]])

    def test_anti_tamper_flags_new_test_skip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(
                ["git", "config", "user.email", "t@example.invalid"],
                cwd=repo,
                check=True,
            )
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            test_file = repo / "tests" / "test_sample.py"
            test_file.parent.mkdir(parents=True)
            test_file.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)
            test_file.write_text(
                "@unittest.skip('temporary')\ndef test_ok():\n    assert True\n",
                encoding="utf-8",
            )
            report = anti_tamper.scan_diff(repo, base="HEAD")
            self.assertEqual("tamper", report["status"])
            self.assertTrue(report["findings"], report)

    def test_eval_flywheel_rejects_unredacted_secrets(self) -> None:
        with self.assertRaises(eval_flywheel.FlywheelError):
            eval_flywheel.build_candidate(
                {
                    "id": "leak-test-case",
                    "class": "adversarial",
                    "expected": "fail",
                    "summary": "token=" + "ghp_" + "1234567890" * 3 + "123456",
                    "subject": {"kind": "text", "content": "x"},
                }
            )

    def test_stop_verify_loop_honors_stop_hook_active_guard(self) -> None:
        script = ROOT / "scripts/hooks/stop-verify-loop.py"
        proc = subprocess.run(
            [sys.executable, str(script), "hook", "--provider", "antigravity"],
            input=json.dumps({"stop_hook_active": True, "session_id": "s1"}),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertEqual("{}", proc.stdout.strip())

    def test_docs_survey_runs_read_only_smoke(self) -> None:
        survey = ROOT / ".agents/skills/docs-upkeep/scripts/docs-survey.py"
        proc = subprocess.run(
            [sys.executable, str(survey), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(0, proc.returncode, proc.stderr)
