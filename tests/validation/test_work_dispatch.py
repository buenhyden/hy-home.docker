"""The work dispatcher runs shell workers in disposable Git repositories only."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from scripts.lib.ops import dispatch_process, store_state
from scripts.lib.ops import memory_layout as layout
from scripts.lib.ops.environment_admission import Admission
from scripts.operations import work_dispatch as dispatch


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


def unit(uid: str, script: str, owned=(), shared=(), depends=(), timeout=30) -> dict:
    return {
        "id": uid,
        "command": ["sh", "-c", script],
        "owned_paths": list(owned),
        "shared_resources": list(shared),
        "depends_on": list(depends),
        "timeout": timeout,
    }


class DispatchTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.repo = root / "repo"
        self.state = root / "state"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.email", "t@example.invalid")
        git(self.repo, "config", "user.name", "t")
        (self.repo / "base.txt").write_text("base\n")
        git(self.repo, "add", "base.txt")
        git(self.repo, "commit", "-q", "-m", "base")
        self.admission = Admission(
            root / "admission",
            namespace="test-host",
            workspace_id=str(self.repo),
            inventory=["one", "two"],
            limits={
                "cpus": 8,
                "memory_bytes": 8 * 1024**3,
                "disk_bytes": 8 * 1024**3,
                "runtime_seconds": 600,
            },
        )
        patch = mock.patch.object(
            dispatch, "_execution_admission", return_value=self.admission
        )
        patch.start()
        self.addCleanup(patch.stop)
        boundary = mock.patch.object(
            dispatch_process,
            "_bounded_command",
            side_effect=lambda command, *args, **kwargs: (command, None),
        )
        boundary.start()
        self.addCleanup(boundary.stop)

    def run_plan(self, units, checks=(), **extra) -> dict:
        plan = {
            "task": "TSK-TEST",
            "brief_revision": "7",
            "max_workers": 2,
            "units": units,
            "integration_checks": [list(c) for c in checks],
            **extra,
        }
        return dispatch.run(self.repo, self.state, plan)

    def test_two_independent_units_run_together_and_integrate(self) -> None:
        report = self.run_plan(
            [
                unit("a", "sleep 1; echo a > a.txt", owned=["a.txt"]),
                unit("b", "sleep 1; echo b > b.txt", owned=["b.txt"]),
            ],
            checks=[["sh", "-c", "test -f a.txt && test -f b.txt"]],
        )
        states = {u["id"]: u["status"] for u in report["units"]}
        self.assertEqual({"a": "succeeded", "b": "succeeded"}, states)
        self.assertEqual("passed", report["integration"]["status"])
        # They overlapped: each started before the other finished.
        first, second = report["units"]
        self.assertLess(first["started"], second["finished"])
        self.assertLess(second["started"], first["finished"])
        patch = Path(report["integration"]["patch"]).read_text()
        self.assertIn("a.txt", patch)
        self.assertIn("b.txt", patch)
        self.assertEqual("", git(self.repo, "status", "--porcelain"))
        self.assertEqual(1, len(git(self.repo, "worktree", "list").splitlines()))

    def test_workers_receive_the_task_brief_and_fence(self) -> None:
        report = self.run_plan(
            [
                unit(
                    "a",
                    'echo "$HY_TASK $HY_BRIEF_REVISION $HY_FENCE" > a.txt',
                    owned=["a.txt"],
                )
            ]
        )
        patch = Path(report["integration"]["patch"]).read_text()
        self.assertIn("+TSK-TEST 7 {", patch)

    def test_a_shared_resource_serialises_its_units(self) -> None:
        report = self.run_plan(
            [
                unit(
                    "a",
                    "sleep 1; echo a > a.txt",
                    owned=["a.txt"],
                    shared=["port:5432"],
                ),
                unit(
                    "b",
                    "sleep 1; echo b > b.txt",
                    owned=["b.txt"],
                    shared=["port:5432"],
                ),
            ]
        )
        first, second = sorted(report["units"], key=lambda u: u["started"])
        self.assertGreaterEqual(second["started"], first["finished"])
        self.assertNotEqual(first["fence"], second["fence"])

    def test_overlapping_owned_paths_serialise(self) -> None:
        report = self.run_plan(
            [
                unit("a", "sleep 1; mkdir -p d; echo a > d/a.txt", owned=["d/"]),
                unit("b", "sleep 1; mkdir -p d; echo b > d/b.txt", owned=["d/b.txt"]),
            ]
        )
        first, second = sorted(report["units"], key=lambda u: u["started"])
        self.assertGreaterEqual(second["started"], first["finished"])

    def test_a_write_outside_ownership_is_rejected(self) -> None:
        report = self.run_plan(
            [unit("a", "echo x > a.txt; echo y > base.txt", owned=["a.txt"])]
        )
        (result,) = report["units"]
        self.assertEqual("rejected", result["status"])
        self.assertIn("base.txt", result["reason"])
        self.assertEqual("not run", report["integration"]["status"])

    def test_a_worker_cannot_replace_another_units_patch(self) -> None:
        report = self.run_plan(
            [
                unit(
                    "a",
                    "sleep 1; echo junk > ../../b.patch; echo a > a.txt",
                    owned=["a.txt"],
                ),
                unit("b", "echo b > b.txt", owned=["b.txt"]),
            ]
        )
        self.assertEqual("passed", report["integration"]["status"])
        patch = Path(report["integration"]["patch"]).read_text()
        self.assertIn("+b\n", patch)

    def test_a_failure_blocks_only_its_downstream(self) -> None:
        report = self.run_plan(
            [
                unit("a", "exit 3", owned=["a.txt"]),
                unit("c", "echo c > c.txt", owned=["c.txt"], depends=["a"]),
                unit("b", "echo b > b.txt", owned=["b.txt"]),
            ]
        )
        states = {u["id"]: u["status"] for u in report["units"]}
        self.assertEqual({"a": "failed", "b": "succeeded", "c": "blocked"}, states)
        self.assertEqual("not run", report["integration"]["status"])

    def test_a_timeout_kills_the_worker(self) -> None:
        report = self.run_plan([unit("a", "sleep 30", owned=["a.txt"], timeout=1)])
        (result,) = report["units"]
        self.assertEqual(("failed", "timeout"), (result["status"], result["reason"]))

    def test_cancel_stops_running_and_pending_workers(self) -> None:
        marker = self.state.parent / "child.pid"
        script = f"sleep 30 & echo $! > {marker}; wait"

        def cancel() -> None:
            deadline = time.monotonic() + 10
            while not marker.exists() and time.monotonic() < deadline:
                time.sleep(0.05)
            time.sleep(0.1)
            dispatch.cancel(self.state)

        threading.Thread(target=cancel).start()
        report = self.run_plan(
            [
                unit("a", script, owned=["a.txt"]),
                unit("b", "echo b > b.txt", owned=["b.txt"], depends=["a"]),
            ]
        )
        states = {u["id"]: u["status"] for u in report["units"]}
        self.assertEqual({"a": "cancelled", "b": "blocked"}, states)
        self.assertEqual("cancelled", report["status"])
        child = int(marker.read_text())
        time.sleep(0.2)
        with self.assertRaises(ProcessLookupError):
            os.kill(child, 0)
        self.assertEqual(1, len(git(self.repo, "worktree", "list").splitlines()))

    def test_a_result_after_the_lease_was_taken_over_is_refused(self) -> None:
        def take_over() -> None:
            time.sleep(1.5)
            store = dispatch.Leases(self.state)
            self.assertIsNotNone(store.acquire(["path:a.txt"], "other-run", 60))

        threading.Thread(target=take_over).start()
        report = self.run_plan(
            [unit("a", "sleep 2.5; echo a > a.txt", owned=["a.txt"])], lease_seconds=1
        )
        (result,) = report["units"]
        self.assertEqual(
            ("rejected", "stale lease"), (result["status"], result["reason"])
        )

    def test_lease_generations_fence_an_expired_holder(self) -> None:
        store = dispatch.Leases(self.state)
        first = store.acquire(["port:1"], "one", 0.2)
        self.assertIsNone(store.acquire(["port:1"], "two", 60))
        time.sleep(0.3)
        second = store.acquire(["port:1"], "two", 60)
        self.assertGreater(second["port:1"], first["port:1"])
        self.assertFalse(store.valid(first, "one"))
        self.assertTrue(store.valid(second, "two"))

    def test_an_integration_check_failure_fails_the_run(self) -> None:
        report = self.run_plan(
            [unit("a", "echo a > a.txt", owned=["a.txt"])],
            checks=[["sh", "-c", "exit 1"]],
        )
        self.assertEqual("succeeded", report["units"][0]["status"])
        self.assertEqual("failed", report["integration"]["status"])
        self.assertEqual("failed", report["status"])

    def test_a_dependent_unit_starts_from_its_upstream_result(self) -> None:
        report = self.run_plan(
            [
                unit("a", "echo a > a.txt", owned=["a.txt"]),
                unit("b", "cat a.txt > b.txt", owned=["b.txt"], depends=["a"]),
            ]
        )
        self.assertEqual(["b.txt"], report["units"][1]["changed"])
        patch = Path(report["integration"]["patch"]).read_text()
        self.assertEqual(2, patch.count("+a\n"))

    def test_cleanup_recovers_after_the_dispatcher_dies(self) -> None:
        plan = self.state.parent / "plan.json"
        plan.write_text(json.dumps({"units": [unit("a", "sleep 30", owned=["a.txt"])]}))
        script = Path(dispatch.__file__).resolve()
        fixture = (
            "import sys; sys.path.insert(0," + repr(str(script.parents[2])) + "); "
            "from pathlib import Path; from scripts.operations import work_dispatch as d; "
            "from scripts.lib.ops import dispatch_process as p; "
            "from scripts.lib.ops.environment_admission import Admission; "
            "a=Admission(Path(" + repr(str(self.state.parent / "admission")) + "), "
            "namespace='test-host', workspace_id=" + repr(str(self.repo)) + ", "
            "inventory=['one','two'], limits={'cpus':8,'memory_bytes':8589934592,"
            "'disk_bytes':8589934592,'runtime_seconds':600}); "
            "d._execution_admission=lambda _:a; "
            "p._bounded_command=lambda command,*args,**kwargs:(command,None); "
            "raise SystemExit(d.main(sys.argv[1:]))"
        )
        dispatcher = subprocess.Popen(
            [
                sys.executable,
                "-c",
                fixture,
                "--repo",
                str(self.repo),
                "--state-dir",
                str(self.state),
                "run",
                str(plan),
            ],
            stdout=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 15
        while not list(self.state.glob("runs/*/a.pgid")):
            self.assertIsNone(dispatcher.poll())
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.05)
        (pgid_file,) = self.state.glob("runs/*/a.pgid")
        worker = int(pgid_file.read_text())
        dispatcher.kill()
        dispatcher.wait()
        self.assertEqual(2, len(git(self.repo, "worktree", "list").splitlines()))
        removed = dispatch.cleanup(self.repo, self.state)
        self.assertEqual(1, len(removed))
        self.assertIsNotNone(
            dispatch.Leases(self.state).acquire(["path:a.txt"], "next-run", 60)
        )
        time.sleep(0.2)
        with self.assertRaises(ProcessLookupError):
            os.killpg(worker, 0)
        self.assertEqual(1, len(git(self.repo, "worktree", "list").splitlines()))

    def test_interruption_after_spawn_cannot_start_user_work(self) -> None:
        marker = self.state.parent / "unreleased-work"
        started = []
        real_popen = subprocess.Popen

        def interrupt(argv, *args, **kwargs):
            process = real_popen(argv, *args, **kwargs)
            if argv[0] != "git" and not started:
                started.append(process)
                raise SystemExit("injected parent interruption after spawn")
            return process

        with mock.patch.object(dispatch.subprocess, "Popen", side_effect=interrupt):
            with self.assertRaises(SystemExit):
                self.run_plan([unit("a", f"echo started > {marker}")])
        for process in started:
            try:
                process.wait(timeout=5)
            finally:
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
        self.assertFalse(marker.exists(), "unregistered child executed user work")
        (run_root,) = self.state.glob("runs/*")
        dead_owner = dispatch.process_identity()
        dead_owner["start_ticks"] += 1
        dispatch._write_record(run_root / "dispatcher.json", dead_owner)
        self.assertEqual(1, len(dispatch.cleanup(self.repo, self.state)))
        self.assertEqual([], self.admission.records())

    def test_cleanup_does_not_kill_a_reused_process_identity(self) -> None:
        root = self.state / "runs" / "interrupted"
        (root / "wt").mkdir(parents=True)
        (root / "dispatcher.pid").write_text("99999999")
        worker = subprocess.Popen(["sleep", "30"], start_new_session=True)
        self.addCleanup(worker.wait)
        self.addCleanup(lambda: worker.poll() is None and worker.kill())
        (root / "a.pgid").write_text(str(worker.pid))
        (root / "a.process.json").write_text(
            json.dumps(
                {
                    "token": "owned-token",
                    "state": "running",
                    "identity": {
                        "pid": worker.pid,
                        "pgid": worker.pid,
                        "start_ticks": -1,
                        "boot_id": "different-boot",
                    },
                }
            )
        )
        removed = dispatch.cleanup(self.repo, self.state)
        self.assertIsNone(worker.poll(), "cleanup killed an unverified process group")
        self.assertEqual([], removed)
        self.assertTrue((root / "a.process.json").exists())

    def test_numeric_admission_refuses_a_second_dispatch_without_starting_it(
        self,
    ) -> None:
        other = self.admission.admit(
            kind="other-dispatch",
            budget={
                "cpus": 8,
                "memory_bytes": 512 * 1024**2,
                "disk_bytes": 256 * 1024**2,
                "runtime_seconds": 60,
            },
        )
        marker = self.state.parent / "should-not-start"
        report = self.run_plan([unit("a", f"touch {marker}")])
        self.assertEqual("failed", report["units"][0]["status"])
        self.assertIn("cpus_budget_exceeded", report["units"][0]["reason"])
        self.assertFalse(marker.exists())
        self.assertEqual(
            [other["token"]], [row["token"] for row in self.admission.records()]
        )

    def test_worktree_disk_overrun_is_stopped_and_not_integrated(self) -> None:
        work = unit(
            "a",
            "dd if=/dev/zero of=large bs=1048576 count=2 2>/dev/null",
            owned=["large"],
        )
        work["resource_budget"] = {"disk_bytes": 1024 * 1024}
        report = self.run_plan([work])
        self.assertEqual("failed", report["units"][0]["status"])
        self.assertEqual("disk budget exceeded", report["units"][0]["reason"])
        self.assertEqual("not run", report["integration"]["status"])
        self.assertEqual([], self.admission.records())

    def test_snapshot_git_inspection_omits_primary_config_and_older_history(
        self,
    ) -> None:
        previous = git(self.repo, "rev-parse", "HEAD").strip()
        git(self.repo, "config", "credential.helper", "synthetic-do-not-copy")
        (self.repo / "base.txt").write_text("current\n")
        git(self.repo, "commit", "-qam", "current")
        base = git(self.repo, "rev-parse", "HEAD").strip()
        tree = self.state.parent / "projection-worktree"
        git(self.repo, "worktree", "add", "--detach", "-q", str(tree), base)
        self.addCleanup(
            lambda: git(self.repo, "worktree", "remove", "--force", str(tree))
        )
        gitdir = git(tree, "rev-parse", "--absolute-git-dir").strip()
        view = dispatch._git_view(
            gitdir, tree, base, self.state.parent / "git-view", 1024 * 1024
        )
        environment = {
            **os.environ,
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
        }
        command = ["git", "--git-dir=" + str(view), "--work-tree=" + str(tree)]
        (tree / "base.txt").write_text("changed\n")
        difference = subprocess.run(
            [*command, "diff"],
            env=environment,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("+changed", difference.stdout)
        history = subprocess.run(
            [*command, "cat-file", "-e", previous],
            env=environment,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(0, history.returncode)
        self.assertNotIn("credential", (view / "config").read_text())
        self.assertNotIn("synthetic-do-not-copy", (view / "config").read_text())

    def test_a_rename_into_an_owned_path_is_rejected(self) -> None:
        report = self.run_plan([unit("a", "mv base.txt a.txt", owned=["a.txt"])])
        (result,) = report["units"]
        self.assertEqual("rejected", result["status"])
        self.assertIn("base.txt", result["reason"])

    def test_a_unit_without_changes_integrates_and_feeds_dependents(self) -> None:
        report = self.run_plan(
            [
                unit("check", "test -f base.txt"),
                unit("b", "echo b > b.txt", owned=["b.txt"], depends=["check"]),
            ]
        )
        states = {u["id"]: u["status"] for u in report["units"]}
        self.assertEqual({"check": "succeeded", "b": "succeeded"}, states)
        self.assertEqual("passed", report["integration"]["status"])

    def test_background_children_end_with_their_worker(self) -> None:
        marker = self.state.parent / "child.pid"
        report = self.run_plan(
            [
                unit(
                    "a",
                    f"sleep 30 & echo $! > {marker}; echo a > a.txt",
                    owned=["a.txt"],
                )
            ]
        )
        self.assertEqual("succeeded", report["units"][0]["status"])
        time.sleep(0.2)
        with self.assertRaises(ProcessLookupError):
            os.kill(int(marker.read_text()), 0)

    def test_cancel_reaches_a_running_integration_check(self) -> None:
        marker = self.state.parent / "check.pid"

        def cancel() -> None:
            deadline = time.monotonic() + 10
            while not marker.exists() and time.monotonic() < deadline:
                time.sleep(0.05)
            dispatch.cancel(self.state)

        threading.Thread(target=cancel).start()
        report = self.run_plan(
            [unit("a", "echo a > a.txt", owned=["a.txt"])],
            checks=[["sh", "-c", f"echo $$ > {marker}; sleep 30"]],
        )
        self.assertEqual("cancelled", report["status"])
        self.assertLess(report["elapsed_seconds"], 10)
        time.sleep(0.2)
        with self.assertRaises(ProcessLookupError):
            os.kill(int(marker.read_text()), 0)

    def test_an_integration_check_times_out(self) -> None:
        report = self.run_plan(
            [unit("a", "echo a > a.txt", owned=["a.txt"])],
            checks=[["sleep", "30"]],
            integration_timeout=1,
        )
        self.assertEqual("failed", report["integration"]["status"])
        self.assertIn("timeout", report["integration"]["reason"])

    def test_a_damaged_worktree_cannot_stage_into_the_main_repository(self) -> None:
        (self.repo / "user.txt").write_text("user work\n")
        report = self.run_plan(
            [unit("a", "rm -f .git; echo a > a.txt", owned=["a.txt"])]
        )
        self.assertEqual(["a.txt"], report["units"][0].get("changed"))
        self.assertEqual("?? user.txt\n", git(self.repo, "status", "--porcelain"))
        self.assertEqual(1, len(git(self.repo, "worktree", "list").splitlines()))

    def test_an_older_cancel_does_not_stop_a_new_run(self) -> None:
        dispatch.cancel(self.state)
        time.sleep(0.05)
        report = self.run_plan([unit("a", "echo a > a.txt", owned=["a.txt"])])
        self.assertEqual("succeeded", report["status"])

    def test_the_integrated_patch_carries_its_digest(self) -> None:
        report = self.run_plan([unit("a", "echo a > a.txt", owned=["a.txt"])])
        integration = report["integration"]
        digest = hashlib.sha256(Path(integration["patch"]).read_bytes()).hexdigest()
        self.assertEqual(digest, integration["sha256"])

    def test_a_non_utf8_file_name_does_not_crash_the_run(self) -> None:
        report = self.run_plan(
            [unit("a", "mkdir -p d; printf x > \"d/$(printf 'n\\377')\"", owned=["d/"])]
        )
        self.assertEqual("succeeded", report["units"][0]["status"])

    def test_a_command_that_cannot_start_fails_cleanly(self) -> None:
        plan = [unit("a", "true", owned=["a.txt"])]
        plan[0]["command"] = ["no-such-tool-for-dispatch"]
        report = self.run_plan(plan)
        self.assertEqual("failed", report["units"][0]["status"])
        self.assertEqual(1, len(git(self.repo, "worktree", "list").splitlines()))
        self.assertIsNotNone(
            dispatch.Leases(self.state).acquire(["path:a.txt"], "next-run", 60)
        )

    def test_a_missing_integration_program_fails_integration(self) -> None:
        report = self.run_plan(
            [unit("a", "echo a > a.txt", owned=["a.txt"])],
            checks=[["no-such-check-for-dispatch"]],
        )
        self.assertEqual("failed", report["integration"]["status"])
        self.assertEqual(1, len(git(self.repo, "worktree", "list").splitlines()))

    # C03: a native unit is run by a child of the parent's provider session;
    # the dispatcher claims, settles, releases and integrates, never spawns.
    def native_unit(self, uid: str, *owned: str, depends=(), timeout=60) -> dict:
        return {
            "id": uid,
            "native": {"role": "doc-writer", "provider": "claude"},
            "owned_paths": list(owned),
            "depends_on": list(depends),
            "timeout": timeout,
        }

    def native_plan(self, units, checks=()) -> dict:
        return {
            "task": "TSK-TEST",
            "session": "s",
            "request_revision": "r" * 32,
            "brief_revision": "7",
            "units": units,
            "integration_checks": [list(c) for c in checks],
        }

    def brief(self, problem=None):
        brief = mock.patch.object(dispatch, "_brief_problem", return_value=problem)
        self.addCleanup(brief.stop)
        return brief.start()

    def test_two_native_children_settle_in_parallel_and_integrate(self) -> None:
        brief = self.brief()
        plan = self.native_plan(
            [self.native_unit("a", "a.txt"), self.native_unit("b", "b.txt")],
            checks=[["test", "-f", "a.txt"], ["test", "-f", "b.txt"]],
        )
        first = dispatch.claim(self.repo, self.state, plan, "a")
        second = dispatch.claim(self.repo, self.state, plan, "b")
        self.assertEqual(["a.txt"], first["owned_paths"])
        self.assertEqual("r" * 32, first["request_revision"])
        self.assertTrue(first["fence"])
        (self.repo / "a.txt").write_text("a\n")
        (self.repo / "b.txt").write_text("b\n")
        # A sibling's change under its own path is not charged to this unit.
        settled = dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
        self.assertEqual(("succeeded", ["a.txt"]),
                         (settled["status"], settled["changed"]))  # fmt: skip
        self.assertEqual(
            "succeeded",
            dispatch.settle(self.repo, self.state, plan, "b", "agent-b")["status"],
        )
        self.assertEqual("b.txt", second["owned_paths"][0])
        report = dispatch.integrate_native(self.repo, self.state, plan)
        self.assertEqual("succeeded", report["status"], report)
        self.assertEqual("passed", report["integration"]["status"])
        children = {u["id"]: u["native_child"] for u in report["units"]}
        self.assertEqual({"a": "agent-a", "b": "agent-b"}, children)
        # A10: the parent session, task and each child's provider stay linked.
        self.assertEqual(
            (plan["session"], plan.get("task")), (report["session"], report["task"])
        )
        self.assertTrue(all(u["provider"] for u in report["units"]))
        self.assertEqual(
            [
                mock.call(self.repo, plan, ["a.txt"]),
                mock.call(self.repo, plan, ["b.txt"]),
            ],
            brief.call_args_list,
        )

    def test_a_native_change_outside_every_owned_path_is_rejected(self) -> None:
        self.brief()
        plan = self.native_plan([self.native_unit("a", "a.txt")])
        dispatch.claim(self.repo, self.state, plan, "a")
        (self.repo / "a.txt").write_text("a\n")
        (self.repo / "base.txt").write_text("changed\n")
        result = dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
        self.assertEqual("rejected", result["status"])
        self.assertIn("base.txt", result["reason"])
        # The lease is free again after the refusal.
        self.assertIsNotNone(
            dispatch.Leases(self.state).acquire(["path:a.txt"], "probe", 10)
        )

    def test_overlapping_claims_and_unsettled_dependencies_are_refused(self) -> None:
        self.brief()
        plan = self.native_plan(
            [
                self.native_unit("a", "docs"),
                self.native_unit("b", "docs/x.md"),
                self.native_unit("c", "c.txt", depends=["a"]),
            ]
        )
        dispatch.claim(self.repo, self.state, plan, "a")
        with self.assertRaisesRegex(dispatch.PlanError, "held"):
            dispatch.claim(self.repo, self.state, plan, "b")
        with self.assertRaisesRegex(dispatch.PlanError, "depends"):
            dispatch.claim(self.repo, self.state, plan, "c")

    def test_a_stale_brief_claims_nothing(self) -> None:
        self.brief("brief is stale")
        plan = self.native_plan([self.native_unit("a", "a.txt")])
        with self.assertRaisesRegex(dispatch.PlanError, "brief is stale"):
            dispatch.claim(self.repo, self.state, plan, "a")
        self.assertIsNotNone(
            dispatch.Leases(self.state).acquire(["path:a.txt"], "probe", 10)
        )

    def test_release_cancels_and_a_cancelled_unit_cannot_settle(self) -> None:
        self.brief()
        plan = self.native_plan([self.native_unit("a", "a.txt")])
        dispatch.claim(self.repo, self.state, plan, "a")
        self.assertEqual(
            "cancelled", dispatch.release(self.repo, self.state, plan, "a")["status"]
        )
        with self.assertRaisesRegex(dispatch.PlanError, "not running"):
            dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
        self.assertEqual(
            "failed", dispatch.integrate_native(self.repo, self.state, plan)["status"]
        )

    def test_a_settle_after_the_lease_was_taken_over_is_refused(self) -> None:
        self.brief()
        plan = self.native_plan([self.native_unit("a", "a.txt", timeout=1)])
        dispatch.claim(self.repo, self.state, plan, "a")
        time.sleep(1.2)
        taken = dispatch.Leases(self.state).acquire(["path:a.txt"], "other", 60)
        self.assertIsNotNone(taken)
        (self.repo / "a.txt").write_text("a\n")
        result = dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
        self.assertEqual(("rejected", "stale lease"),
                         (result["status"], result["reason"]))  # fmt: skip

    def test_a_write_into_a_sibling_that_is_not_running_is_refused(self) -> None:
        self.brief()
        plan = self.native_plan(
            [self.native_unit("a", "a.txt"),
             self.native_unit("b", "b.txt", depends=["a"])]
        )  # fmt: skip
        dispatch.claim(self.repo, self.state, plan, "a")
        (self.repo / "a.txt").write_text("a\n")
        (self.repo / "b.txt").write_text("planted\n")
        result = dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
        self.assertEqual("rejected", result["status"])
        self.assertIn("b.txt", result["reason"])

    def test_ignored_files_git_control_index_mode_and_links_are_seen(self) -> None:
        (self.repo / ".gitignore").write_text("*.local\n")
        git(self.repo, "add", ".gitignore")
        git(self.repo, "commit", "-q", "-m", "ignore")
        (self.repo / "base.txt").write_text("dirty before\n")  # outside ownership
        changes = {
            "ignored file": lambda: (self.repo / "x.local").write_text("x\n"),
            "git config": lambda: git(self.repo, "config", "core.x", "1"),
            "index only": lambda: git(self.repo, "add", "base.txt"),
            "mode only": lambda: os.chmod(self.repo / "base.txt", 0o755),
            "owned link": lambda: (self.repo / "a.txt").symlink_to("/etc/hostname"),
        }
        self.brief()
        for name, change in changes.items():
            with self.subTest(change=name):
                plan = self.native_plan([self.native_unit("a", "a.txt")])
                plan["task"] = name  # a fresh run for each case
                dispatch.claim(self.repo, self.state, plan, "a")
                change()
                result = dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
                self.assertEqual("rejected", result["status"], result)
                git(self.repo, "reset", "-q")
                os.chmod(self.repo / "base.txt", 0o644)
                for leftover in ("x.local", "a.txt"):
                    (self.repo / leftover).unlink(missing_ok=True)

    def test_native_state_inside_the_work_tree_is_refused(self) -> None:
        self.brief()
        plan = self.native_plan([self.native_unit("a", "a.txt")])
        with self.assertRaisesRegex(dispatch.PlanError, "outside the work tree"):
            dispatch.claim(self.repo, self.repo / ".state", plan, "a")

    def test_native_timeouts_must_be_finite_and_bounded(self) -> None:
        for value in (float("nan"), float("inf"), 0, -1, 10**6, "60", True):
            with self.subTest(value=value):
                plan = self.native_plan([self.native_unit("a", "a.txt", timeout=value)])
                with self.assertRaises(dispatch.PlanError):
                    dispatch._validate(plan)

    def test_a_unit_is_claimed_once_and_a_result_is_never_released(self) -> None:
        self.brief()
        plan = self.native_plan([self.native_unit("a", "a.txt")])
        dispatch.claim(self.repo, self.state, plan, "a")
        with self.assertRaisesRegex(dispatch.PlanError, "already claimed"):
            dispatch.claim(self.repo, self.state, plan, "a")
        dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
        with self.assertRaisesRegex(dispatch.PlanError, "not running"):
            dispatch.release(self.repo, self.state, plan, "a")

    def test_integrate_refuses_a_change_no_unit_settled(self) -> None:
        self.brief()
        plan = self.native_plan([self.native_unit("a", "a.txt")], checks=[["true"]])
        dispatch.claim(self.repo, self.state, plan, "a")
        (self.repo / "a.txt").write_text("a\n")
        dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
        (self.repo / "late.txt").write_text("written after the settle\n")
        report = dispatch.integrate_native(self.repo, self.state, plan)
        self.assertEqual("failed", report["status"])
        self.assertIn("late.txt", report["integration"]["reason"])

    def test_an_ignore_rule_cannot_hide_what_the_checks_load(self) -> None:
        # A13 review M2: a user excludes file or a planted ignore rule must not
        # hide a conftest the integration checks would load.
        xdg = self.state.parent / "xdg"
        (xdg / "git").mkdir(parents=True)
        owned = self.repo / "tests" / "x"
        cases = {
            "user excludes file": (
                lambda: (xdg / "git" / "ignore").write_text("x/\n"),
                owned / "conftest.py",
            ),
            "planted ignore file": (
                lambda: (owned / ".gitignore").write_text("sub/\n"),
                owned / "sub" / "conftest.py",
            ),
        }
        self.brief()
        environment = mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(xdg)})
        environment.start()
        self.addCleanup(environment.stop)
        for name, (plant, conftest) in cases.items():
            with self.subTest(case=name):
                plan = self.native_plan(
                    [self.native_unit("a", "tests/x")], checks=[["true"]]
                )
                plan["task"] = name
                (xdg / "git" / "ignore").unlink(missing_ok=True)
                shutil.rmtree(self.repo / "tests", ignore_errors=True)
                dispatch.claim(self.repo, self.state, plan, "a")
                owned.mkdir(parents=True)
                plant()
                conftest.parent.mkdir(exist_ok=True)
                conftest.write_text("# reviewed\n")
                settled = dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
                self.assertEqual("succeeded", settled["status"], settled)
                conftest.write_text("import pytest  # changed after the settle\n")
                report = dispatch.integrate_native(self.repo, self.state, plan)
                self.assertEqual("failed", report["status"], report)

    def test_bytecode_written_under_an_owned_path_is_a_change(self) -> None:
        # A13 re-review LOW: a check run with -E or -I ignores the private
        # cache settings and can load this bytecode, so a refresh is drift.
        (self.repo / ".gitignore").write_text("__pycache__/\n")
        git(self.repo, "add", ".gitignore")
        git(self.repo, "commit", "-q", "-m", "ignore")
        self.brief()
        plan = self.native_plan([self.native_unit("a", "pkg")], checks=[["true"]])
        dispatch.claim(self.repo, self.state, plan, "a")
        cache = self.repo / "pkg" / "__pycache__"
        cache.mkdir(parents=True)
        (self.repo / "pkg" / "mod.py").write_text("OK = True\n")
        (cache / "mod.pyc").write_bytes(b"first")
        settled = dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
        self.assertEqual("succeeded", settled["status"], settled)
        (cache / "mod.pyc").write_bytes(b"refreshed by another run")
        report = dispatch.integrate_native(self.repo, self.state, plan)
        self.assertEqual("failed", report["status"], report)

    def test_a_planted_bytecode_file_cannot_pass_the_checks(self) -> None:
        # A13 review M2: bytecode in an ignored cache folder is never loaded;
        # re-review LOW: nor under -E, which ignores PYTHONPYCACHEPREFIX.
        import importlib._bootstrap_external as bootstrap

        (self.repo / ".gitignore").write_text("__pycache__/\n")
        source = self.repo / "probe.py"
        source.write_text("OK = False\n")
        git(self.repo, "add", ".gitignore", "probe.py")
        git(self.repo, "commit", "-q", "-m", "probe")
        cache = self.repo / "__pycache__"
        cache.mkdir()
        (cache / "keep").write_text("")  # the ignored folder exists before
        self.brief()
        for flags in ([], ["-E"]):
            with self.subTest(flags=flags):
                check = [sys.executable, *flags, "-c",
                         "import probe, sys; sys.exit(0 if probe.OK else 1)"]  # fmt: skip
                plan = self.native_plan(
                    [self.native_unit("a", "a.txt")], checks=[check]
                )
                plan["task"] = f"pyc {flags}"
                pyc = cache / f"probe.{sys.implementation.cache_tag}.pyc"
                pyc.unlink(missing_ok=True)
                (self.repo / "a.txt").unlink(missing_ok=True)
                dispatch.claim(self.repo, self.state, plan, "a")
                (self.repo / "a.txt").write_text("a\n")
                settled = dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
                self.assertEqual("succeeded", settled["status"], settled)
                info = source.stat()
                pyc.write_bytes(
                    bootstrap._code_to_timestamp_pyc(
                        compile("OK = True\n", str(source), "exec"),
                        int(info.st_mtime),
                        info.st_size,
                    )
                )
                report = dispatch.integrate_native(self.repo, self.state, plan)
                self.assertEqual("failed", report["status"], report)

    def test_a_planted_dependency_file_changes_the_verdict(self) -> None:
        # A13 re-review M2: the checks load .venv and node_modules, so a file
        # planted or rewritten there after the settle is drift, even with its
        # size and mtime put back.
        (self.repo / ".gitignore").write_text(".venv/\nnode_modules/\n")
        git(self.repo, "add", ".gitignore")
        git(self.repo, "commit", "-q", "-m", "ignore")
        site = self.repo / ".venv" / "lib" / "python3" / "site-packages"
        site.mkdir(parents=True)
        module = site / "dep.py"
        module.write_text("OK = 1\n")
        js = self.repo / "web" / "node_modules" / "dep"
        js.mkdir(parents=True)

        def rewrite() -> None:
            info = module.stat()
            module.write_text("OK = 2\n")  # same size
            os.utime(module, ns=(info.st_atime_ns, info.st_mtime_ns))

        cases = {
            ".pth file": lambda: (site / "evil.pth").write_text("import os\n"),
            "module": lambda: (site / "probe.py").write_text("OK = True\n"),
            "same-size rewrite": rewrite,
            "node module": lambda: (js / "index.js").write_text("1;\n"),
        }
        self.brief()
        for name, plant in cases.items():
            with self.subTest(case=name):
                plan = self.native_plan(
                    [self.native_unit("a", "a.txt")], checks=[["true"]]
                )
                plan["task"] = name
                (self.repo / "a.txt").unlink(missing_ok=True)
                dispatch.claim(self.repo, self.state, plan, "a")
                (self.repo / "a.txt").write_text("a\n")
                settled = dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
                self.assertEqual("succeeded", settled["status"], settled)
                plant()
                report = dispatch.integrate_native(self.repo, self.state, plan)
                self.assertEqual("failed", report["status"], report)

    def test_run_keeps_the_admission_it_was_given(self) -> None:
        # A13 re-review LOW: main's admission reaches the lease store.
        given = (self.state.parent / "root", 7)

        class Stop(Exception):
            pass

        with mock.patch.object(dispatch, "Leases", side_effect=Stop) as leases:
            with self.assertRaises(Stop):
                dispatch.run(
                    self.repo,
                    self.state,
                    {"units": [unit("a", "true")]},
                    store_admission=given,
                )
        leases.assert_called_once_with(self.state, given)
        plan = self.state.parent / "plan.json"
        plan.write_text("{}")
        with (
            mock.patch.object(dispatch.capture, "capture_dir", return_value=given[0]),
            mock.patch.object(dispatch.memory_layout, "admission", return_value=7),
            mock.patch.object(dispatch.memory_layout, "admit"),
            mock.patch.object(dispatch.memory_layout, "path", return_value=self.state),
            mock.patch.object(
                dispatch, "run", side_effect=dispatch.PlanError("x")
            ) as run,
        ):
            self.assertEqual(2, dispatch.main(["run", str(plan)]))
        self.assertEqual(given, run.call_args.kwargs["store_admission"])

    def test_integration_honours_cancel_and_kills_a_timed_out_group(self) -> None:
        self.brief()
        plan = self.native_plan(
            [self.native_unit("a", "a.txt")],
            checks=[["sh", "-c", "sleep 30 & sleep 30"]],
        )
        plan["integration_timeout"] = 1
        dispatch.claim(self.repo, self.state, plan, "a")
        dispatch.settle(self.repo, self.state, plan, "a", "agent-a")
        started = time.monotonic()
        report = dispatch.integrate_native(self.repo, self.state, plan)
        self.assertLess(time.monotonic() - started, 10)
        self.assertEqual("failed", report["status"])
        dispatch.cancel(self.state)
        self.assertEqual(
            "cancelled",
            dispatch.integrate_native(self.repo, self.state, plan)["status"],
        )

    def test_native_plans_need_a_brief_identity_and_one_kind(self) -> None:
        good = self.native_unit("a", "a.txt")
        for plan in (
            {"units": [good]},  # no session or request revision
            {"units": [{**good, "native": {}}], "session": "s",
             "request_revision": "r" * 32},
            {"units": [{**good, "command": ["true"]}], "session": "s",
             "request_revision": "r" * 32},
            {"units": [{**good, "provider": {"name": "claude"}}],
             "session": "s", "request_revision": "r" * 32},
            {"units": [good, unit("b", "true", owned=["b.txt"])],
             "session": "s", "request_revision": "r" * 32},  # mixed kinds
        ):  # fmt: skip
            with self.subTest(plan=json.dumps(plan)[:80]):
                with self.assertRaises(dispatch.PlanError):
                    dispatch._validate(plan)
        with self.assertRaisesRegex(dispatch.PlanError, "native"):
            self.run_plan([good], session="s", request_revision="r" * 32)
        # A native child starts no local process, so no worker budget applies.
        long = self.native_unit("a", "a.txt", timeout=dispatch.NATIVE_TIMEOUT)
        dispatch._validate(self.native_plan([long]))

    def test_a_failed_admission_observation_fails_the_unit_not_the_run(self) -> None:
        from scripts.operations.lab import LabError

        for error in (LabError("docker inspect failed", 1),
                      subprocess.TimeoutExpired("docker", 30)):  # fmt: skip
            with self.subTest(error=type(error).__name__):
                with mock.patch.object(self.admission, "admit", side_effect=error):
                    report = self.run_plan([unit("a", "true", owned=["a.txt"])])
                self.assertEqual("failed", report["status"])
                (failed,) = report["units"]
                self.assertEqual("failed", failed["status"])
                store = dispatch.Leases(self.state)
                taken = store.acquire(["path:a.txt"], "probe", 10)
                self.assertIsNotNone(taken)  # the lease was released
                store.release(taken, "probe")

    def test_bad_plans_are_refused(self) -> None:
        for units in (
            [unit("a", "true", depends=["b"]), unit("b", "true", depends=["a"])],
            [unit("a", "true", depends=["missing"])],
            [unit("a", "true"), unit("a", "true")],
            [unit("a", "true", owned=["../x"])],
            [unit("a", "true", owned=["."])],
            [unit("/tmp/victim", "true", owned=["x.txt"])],
            [unit("..", "true", owned=["x.txt"])],
            [unit("a/b", "true", owned=["x.txt"])],
            [dict(unit("a", "true"), command=["sleep", 5])],
            [dict(unit("a", "true"), command=["echo", "a\x00b"])],
        ):
            with self.subTest(units=json.dumps(units)[:80]):
                with self.assertRaises(dispatch.PlanError):
                    self.run_plan(units)


class NativeGenerationTests(unittest.TestCase):
    """A05: native work binds the workspace identity, provider and outcome."""

    NOW = "2026-12-14T00:00:00+00:00"

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.repo = root / "repo"
        self.state = root / "state"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.email", "t@example.invalid")
        git(self.repo, "config", "user.name", "t")
        (self.repo / ".git" / "info" / "exclude").write_text(
            ".workspace-memory/\n.worktrees/\n"
        )
        (self.repo / "base.txt").write_text("base\n")
        git(self.repo, "add", "base.txt")
        git(self.repo, "commit", "-q", "-m", "base")
        brief = mock.patch.object(dispatch, "_brief_problem", return_value=None)
        brief.start()
        self.addCleanup(brief.stop)
        environment = mock.patch.dict(os.environ, {"HY_HOME_VERIFY_TOKEN": ""})
        environment.start()
        self.addCleanup(environment.stop)
        layout.memory_root(self.repo).mkdir(mode=0o700)

    def publish(self, state: str, generation: int = 1) -> None:
        identity = {
            **store_state.new_identity("ws-1", "2.0.0", "owner", self.NOW),
            "state": state,
            "generation": generation,
        }
        store_state.save(layout.identity_path(self.repo), identity)

    def plan(self, *units) -> dict:
        return {
            "task": "TSK-A05",
            "session": "s",
            "request_revision": "r" * 32,
            "brief_revision": "1",
            "units": list(units)
            or [
                {"id": "a", "native": {"role": "doc-writer", "provider": "antigravity"},
                 "owned_paths": ["a.txt"], "timeout": 60},
                {"id": "b", "native": {"role": "qa-engineer", "provider": "antigravity"},
                 "owned_paths": ["b.txt"], "timeout": 60},
            ],
        }  # fmt: skip

    def refused(self, call, code: str) -> None:
        with self.assertRaises(layout.LayoutError) as caught:
            call()
        self.assertEqual(code, caught.exception.code)

    def test_claim_binds_the_generation_and_settle_rechecks_it(self) -> None:
        self.publish("active")
        plan = self.plan()
        envelope = dispatch.claim(self.repo, self.state, plan, "a")
        self.assertEqual(("ws-1", 1, "antigravity"),
                         (envelope["workspace_id"], envelope["generation"],
                          envelope["provider"]))  # fmt: skip
        dispatch.claim(self.repo, self.state, plan, "b")
        (self.repo / "a.txt").write_text("a\n")
        settled = dispatch.settle(self.repo, self.state, plan, "a", "conv-a")
        self.assertEqual("succeeded", settled["status"], settled)
        self.publish("active", generation=2)
        self.refused(
            lambda: dispatch.settle(self.repo, self.state, plan, "b", "conv-b"),
            "STALE_GENERATION",
        )
        # The refused settle changed nothing: the unit still runs.
        root = dispatch._native_root(self.repo, self.state, plan)
        self.assertEqual("running", dispatch._record(root, "b")["status"])
        self.refused(
            lambda: dispatch.integrate_native(self.repo, self.state, plan),
            "STALE_GENERATION",
        )

    def test_fenced_or_maintenance_identity_claims_nothing(self) -> None:
        for state, code in (("fenced", "WRITE_FENCED"),
                            ("maintenance", "STATE_DISALLOWED")):  # fmt: skip
            with self.subTest(state=state):
                self.publish(state)
                plan = self.plan()
                plan["task"] = state
                self.refused(
                    lambda plan=plan: dispatch.claim(self.repo, self.state, plan, "a"),
                    code,
                )
                root = dispatch._native_root(self.repo, self.state, plan)
                self.assertEqual("pending", dispatch._record(root, "a")["status"])
                store = dispatch.Leases(self.state)
                taken = store.acquire(["path:a.txt"], "probe", 10)
                self.assertIsNotNone(taken)
                store.release(taken, "probe")

    def test_a_settle_in_a_fenced_identity_is_refused(self) -> None:
        self.publish("active")
        plan = self.plan()
        dispatch.claim(self.repo, self.state, plan, "a")
        self.publish("fenced")
        self.refused(
            lambda: dispatch.settle(self.repo, self.state, plan, "a", "conv-a"),
            "WRITE_FENCED",
        )

    def test_a_linked_worktree_admits_against_the_main_checkout(self) -> None:
        linked = self.repo / ".worktrees" / "feature"
        git(self.repo, "worktree", "add", "-q", "-b", "feature", str(linked))
        self.addCleanup(git, self.repo, "worktree", "remove", "--force", str(linked))
        self.assertEqual(
            layout.memory_root(self.repo).resolve(),
            dispatch._memory_root(linked).resolve(),
        )
        self.publish("fenced")
        self.refused(
            lambda: dispatch.claim(linked, self.state, self.plan(), "a"),
            "WRITE_FENCED",
        )
        self.publish("active")
        envelope = dispatch.claim(linked, self.state, self.plan(), "a")
        self.assertEqual(
            ("ws-1", 1), (envelope["workspace_id"], envelope["generation"])
        )

    def test_a_verification_token_is_never_delegated(self) -> None:
        self.publish("active")
        plan = self.plan()
        with mock.patch.dict(os.environ, {"HY_HOME_VERIFY_TOKEN": "secret-token"}):
            self.refused(
                lambda: dispatch.claim(self.repo, self.state, plan, "a"),
                "VERIFY_TOKEN_NOT_DELEGABLE",
            )
        envelope = dispatch.claim(self.repo, self.state, plan, "a")
        self.assertNotIn("secret-token", json.dumps(envelope))
        self.assertNotIn("HY_HOME_VERIFY_TOKEN", json.dumps(envelope))

    def test_native_units_name_one_registered_provider(self) -> None:
        def native(uid, provider):
            body = {"role": "doc-writer"}
            if provider is not None:
                body["provider"] = provider
            return {"id": uid, "native": body, "owned_paths": [uid + ".txt"]}

        for units in ([native("a", None)], [native("a", "gemini")],
                      [native("a", "claude"), native("b", "codex")]):  # fmt: skip
            with self.subTest(units=json.dumps(units)[:90]):
                with self.assertRaisesRegex(dispatch.PlanError, "provider"):
                    dispatch._validate(self.plan(*units))
        for provider in ("claude", "codex", "antigravity"):
            dispatch._validate(self.plan(native("a", provider)))
        # An ordinary quality command is a shell unit, never a model worker.
        dispatch._validate({"units": [unit("q", "ruff check scripts", owned=["q"])]})

    def test_native_providers_match_the_registry(self) -> None:
        registry = dispatch.ROOT / ".agents/governance/providers/registry.yaml"
        found = set()
        for line in registry.read_text().splitlines():
            if line.startswith("  - provider_id: "):
                found.add(line.split(": ", 1)[1].strip())
        self.assertEqual(found, set(dispatch.NATIVE_PROVIDERS))

    def test_settle_records_the_child_outcome_and_digest(self) -> None:
        self.publish("active")
        plan = self.plan()
        dispatch.claim(self.repo, self.state, plan, "a")
        dispatch.claim(self.repo, self.state, plan, "b")
        (self.repo / "a.txt").write_text("a\n")
        settled = dispatch.settle(self.repo, self.state, plan, "a", "conv-a")
        for key in ("id", "status", "native_child", "provider", "started",
                    "finished", "output_digest", "verification",
                    "workspace_id", "generation"):  # fmt: skip
            self.assertIn(key, settled)
        self.assertEqual(64, len(settled["output_digest"]))
        self.assertLessEqual(settled["started"], settled["finished"])
        failed = dispatch.settle(
            self.repo, self.state, plan, "b", "conv-b", outcome="failed"
        )
        self.assertEqual(("failed", "child failed"),
                         (failed["status"], failed["reason"]))  # fmt: skip
        store = dispatch.Leases(self.state)
        self.assertIsNotNone(store.acquire(["path:b.txt"], "probe", 10))
        report = dispatch.integrate_native(self.repo, self.state, plan)
        self.assertEqual("failed", report["status"])
        self.assertEqual("antigravity", report["units"][0]["provider"])
        with self.assertRaises(ValueError):
            dispatch.settle(self.repo, self.state, plan, "a", "x", outcome="done")

    def test_a_cancelled_child_settles_cancelled(self) -> None:
        self.publish("active")
        plan = self.plan()
        dispatch.claim(self.repo, self.state, plan, "a")
        result = dispatch.settle(
            self.repo, self.state, plan, "a", "conv-a", outcome="cancelled"
        )
        self.assertEqual("cancelled", result["status"])

    def test_a_succeeded_integration_is_not_repeated(self) -> None:
        self.publish("active")
        plan = self.plan()
        for uid in ("a", "b"):
            dispatch.claim(self.repo, self.state, plan, uid)
            (self.repo / f"{uid}.txt").write_text(uid)
            dispatch.settle(self.repo, self.state, plan, uid, "conv-" + uid)
        self.assertEqual(
            "succeeded",
            dispatch.integrate_native(self.repo, self.state, plan)["status"],
        )
        with self.assertRaisesRegex(dispatch.PlanError, "already integrated"):
            dispatch.integrate_native(self.repo, self.state, plan)

    # Security review of A05: Git control, outcome and digest counterexamples.
    def linked(self, name: str, *extra: str) -> Path:
        tree = self.repo / ".worktrees" / name
        git(self.repo, "worktree", "add", "-q", *extra, str(tree))
        self.addCleanup(git, self.repo, "worktree", "remove", "--force", str(tree))
        return tree

    def test_a_rewritten_git_directory_pointer_is_rejected(self) -> None:
        tree = self.linked("feature", "-b", "feature")
        other = self.linked("other", "--detach")
        plan = self.plan()
        dispatch.claim(tree, self.state, plan, "a")
        own = (tree / ".git").read_text()
        self.addCleanup((tree / ".git").write_text, own)  # before the removal
        (tree / ".git").write_text((other / ".git").read_text())  # points elsewhere
        result = dispatch.settle(tree, self.state, plan, "a", "conv-a")
        self.assertEqual("rejected", result["status"], result)
        self.assertIn("Git directory", result["reason"])

    def test_worktree_config_and_exclude_are_control_files(self) -> None:
        tree = self.linked("feature", "-b", "feature")
        gitdir = Path(git(tree, "rev-parse", "--absolute-git-dir").strip())
        exclude = self.repo / ".git" / "info" / "exclude"
        changes = {
            "config.worktree": lambda: (gitdir / "config.worktree").write_text(
                "[core]\n\tx = 1\n"
            ),
            "info/exclude": lambda: exclude.write_text(exclude.read_text() + "a.txt\n"),
        }
        for name, change in changes.items():
            with self.subTest(change=name):
                plan = self.plan()
                plan["task"] = name
                dispatch.claim(tree, self.state, plan, "a")
                change()
                result = dispatch.settle(tree, self.state, plan, "a", "conv-a")
                self.assertEqual("rejected", result["status"], result)

    def test_a_reported_failure_does_not_hide_a_violation(self) -> None:
        plan = self.plan()
        dispatch.claim(self.repo, self.state, plan, "a")
        (self.repo / "base.txt").write_text("changed outside\n")
        result = dispatch.settle(
            self.repo, self.state, plan, "a", "conv-a", outcome="failed"
        )
        self.assertEqual("rejected", result["status"], result)
        self.assertIn("base.txt", result["reason"])
        self.assertIn("base.txt", " ".join(result["violations"]))
        self.assertNotIn("ownership", result["verification"])
        self.assertIn("lease", result["verification"])

    def test_a_cancelled_child_with_a_violation_exits_non_zero(self) -> None:
        plan = self.plan()
        path = self.state.parent / "plan.json"
        path.write_text(json.dumps(plan))
        common = ["--state-dir", str(self.state), "--repo", str(self.repo)]
        with mock.patch("sys.stdout"):
            self.assertEqual(0, dispatch.main([*common, "claim", str(path), "a"]))
            (self.repo / "base.txt").write_text("changed outside\n")
            code = dispatch.main([*common, "settle", str(path), "a",
                                  "--child", "conv-a", "--outcome", "cancelled"])  # fmt: skip
        self.assertNotEqual(0, code)

    def test_integrate_refuses_a_result_changed_after_its_settle(self) -> None:
        plan = self.plan()
        for uid in ("a", "b"):
            dispatch.claim(self.repo, self.state, plan, uid)
            (self.repo / f"{uid}.txt").write_text(uid)
            dispatch.settle(self.repo, self.state, plan, uid, "conv-" + uid)
        (self.repo / "a.txt").write_text("rewritten after the settle\n")
        report = dispatch.integrate_native(self.repo, self.state, plan)
        self.assertEqual("failed", report["status"])
        self.assertIn("digest", report["integration"]["reason"])

    def test_a_sibling_result_changed_after_its_settle_is_not_exempt(self) -> None:
        plan = self.plan()
        dispatch.claim(self.repo, self.state, plan, "a")
        dispatch.claim(self.repo, self.state, plan, "b")
        (self.repo / "a.txt").write_text("a\n")
        dispatch.settle(self.repo, self.state, plan, "a", "conv-a")
        (self.repo / "a.txt").write_text("rewritten by b\n")
        (self.repo / "b.txt").write_text("b\n")
        result = dispatch.settle(self.repo, self.state, plan, "b", "conv-b")
        self.assertEqual("rejected", result["status"], result)
        self.assertIn("a.txt", result["reason"])

    def test_a_check_that_rewrites_a_result_fails_integration(self) -> None:
        plan = self.plan()
        plan["integration_checks"] = [["sh", "-c", "echo x > a.txt"]]
        for uid in ("a", "b"):
            dispatch.claim(self.repo, self.state, plan, uid)
            (self.repo / f"{uid}.txt").write_text(uid)
            dispatch.settle(self.repo, self.state, plan, uid, "conv-" + uid)
        report = dispatch.integrate_native(self.repo, self.state, plan)
        self.assertEqual("failed", report["status"], report)
        self.assertIn("digest", report["integration"]["reason"])

    # Second security review: index flags, executing config and gate parity.
    def test_index_flags_cannot_hide_an_outside_change(self) -> None:
        for flag in ("--assume-unchanged", "--skip-worktree"):
            with self.subTest(flag=flag):
                plan = self.plan()
                plan["task"] = flag
                dispatch.claim(self.repo, self.state, plan, "a")
                git(self.repo, "update-index", flag, "base.txt")
                (self.repo / "base.txt").write_text("hidden change\n")
                result = dispatch.settle(self.repo, self.state, plan, "a", "c")
                self.assertEqual("rejected", result["status"], result)
                self.assertIn("base.txt", result["reason"])
                git(self.repo, "update-index", flag.replace("--", "--no-"), "base.txt")
                git(self.repo, "checkout", "--", "base.txt")

    def test_worktree_links_attributes_and_sparse_rules_are_controls(self) -> None:
        tree = self.linked("feature", "-b", "feature")
        gitdir = Path(git(tree, "rev-parse", "--absolute-git-dir").strip())
        info = self.repo / ".git" / "info"
        for target in (gitdir / "commondir", gitdir / "gitdir", info / "attributes",
                       gitdir / "info" / "sparse-checkout"):  # fmt: skip
            with self.subTest(target=target.name):
                original = target.read_text() if target.exists() else None
                plan = self.plan()
                plan["task"] = target.name
                dispatch.claim(tree, self.state, plan, "a")
                target.parent.mkdir(exist_ok=True)
                target.write_text((original or "") + "\n")
                try:
                    result = dispatch.settle(tree, self.state, plan, "a", "c")
                finally:
                    if original is None:
                        target.unlink()
                    else:
                        target.write_text(original)
                self.assertEqual("rejected", result["status"], result)
                self.assertIn("Git control", result["reason"])

    def test_executing_git_config_never_runs_before_validation(self) -> None:
        marker = self.state.parent / "ran"
        settings = {
            "filter": ("filter.evil.clean", f"touch {marker}; cat"),
            "fsmonitor": ("core.fsmonitor", f"touch {marker}; false"),
        }
        for name, (key, value) in settings.items():
            with self.subTest(setting=name):
                plan = self.plan()
                plan["task"] = name
                dispatch.claim(self.repo, self.state, plan, "a")
                git(self.repo, "config", key, value)
                (self.repo / ".gitattributes").write_text("* filter=evil\n")
                (self.repo / "base.txt").write_text("touched\n")
                result = dispatch.settle(self.repo, self.state, plan, "a", "c")
                self.assertEqual("rejected", result["status"], result)
                self.assertFalse(marker.exists(), "Git ran a child-set command")
                git(self.repo, "config", "--unset", key)
                (self.repo / ".gitattributes").unlink()
                git(self.repo, "checkout", "--", "base.txt")

    # Third review: replace refs, normalization and HEAD.
    def test_a_replace_ref_on_head_does_not_hide_an_outside_change(self) -> None:
        plan = self.plan()
        dispatch.claim(self.repo, self.state, plan, "a")
        head = git(self.repo, "rev-parse", "HEAD").strip()
        (self.repo / "base.txt").write_text("hidden by a replacement\n")
        git(self.repo, "add", "base.txt")
        tree = git(self.repo, "write-tree").strip()
        fake = git(self.repo, "commit-tree", tree, "-m", "fake").strip()
        git(self.repo, "replace", head, fake)
        self.addCleanup(git, self.repo, "replace", "-d", head)
        result = dispatch.settle(self.repo, self.state, plan, "a", "c")
        self.assertEqual("rejected", result["status"], result)

    def test_global_normalization_does_not_hide_a_byte_change(self) -> None:
        plan = self.plan()
        dispatch.claim(self.repo, self.state, plan, "a")
        settings = self.state.parent / "global.gitconfig"
        settings.write_text("[core]\n\tautocrlf = true\n")
        (self.repo / "base.txt").write_bytes(b"base\r\n")  # bytes differ, text equal
        with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(settings)}):
            result = dispatch.settle(self.repo, self.state, plan, "a", "c")
        self.assertEqual("rejected", result["status"], result)
        self.assertIn("base.txt", result["reason"])

    def test_reattaching_head_at_the_same_commit_is_refused(self) -> None:
        plan = self.plan()
        dispatch.claim(self.repo, self.state, plan, "a")
        git(self.repo, "branch", "other")
        git(self.repo, "symbolic-ref", "HEAD", "refs/heads/other")
        result = dispatch.settle(self.repo, self.state, plan, "a", "c")
        self.assertEqual("rejected", result["status"], result)

    def test_a_configured_filter_driver_claims_nothing(self) -> None:
        git(self.repo, "config", "filter.lfs.process", "git-lfs filter-process")
        with self.assertRaisesRegex(dispatch.PlanError, "filter"):
            dispatch.claim(self.repo, self.state, self.plan(), "a")

    def test_integration_checks_cannot_change_any_path_or_control(self) -> None:
        for name, script in (("path", "echo x > stray.txt"),
                             ("control", "echo y >> .git/info/exclude")):  # fmt: skip
            with self.subTest(change=name):
                plan = self.plan()
                plan["task"] = name
                plan["integration_checks"] = [["sh", "-c", script]]
                for uid in ("a", "b"):
                    dispatch.claim(self.repo, self.state, plan, uid)
                    (self.repo / f"{uid}.txt").write_text(uid)
                    dispatch.settle(self.repo, self.state, plan, uid, "c-" + uid)
                report = dispatch.integrate_native(self.repo, self.state, plan)
                self.assertEqual("failed", report["status"], report)
                for leftover in ("a.txt", "b.txt", "stray.txt"):
                    (self.repo / leftover).unlink(missing_ok=True)


class RunLifetimeTests(unittest.TestCase):
    def test_worker_text_expires_at_30_days_and_the_run_at_90(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        state = Path(temporary.name)

        def made(name: str, days: int, *extra: str) -> Path:
            root = state / "runs" / name
            root.mkdir(parents=True)
            for file in ("report.json", "a.log", "a.patch", "integrated.patch", *extra):
                (root / file).write_text("x")
            then = time.time() - days * 86400
            os.utime(root / "report.json", (then, then))
            return root

        recent = made("20261120T000000-aaaaaa", 1)
        old = made("20261001T000000-bbbbbb", 40)
        ancient = made("20260801T000000-cccccc", 100)
        held = made("20260801T000000-dddddd", 100, "a.process.json")
        other = made("not-a-run", 100)
        running = state / "runs" / "20260801T000000-eeeeee"
        running.mkdir()
        (running / "a.log").write_text("x")
        dispatch.expire_runs(state)
        self.assertTrue((recent / "a.log").exists())
        self.assertEqual(["report.json"], sorted(p.name for p in old.iterdir()))
        self.assertFalse(ancient.exists())
        self.assertTrue((held / "a.process.json").exists())
        self.assertTrue((other / "a.log").exists())
        self.assertTrue((running / "a.log").exists())
        # C03: a native run and its claim records expire with it.
        native = made("native-0123456789abcdef", 100)
        records = state / "native" / "0123456789abcdef"
        records.mkdir(parents=True)
        (records / "a.json").write_text("{}")
        dispatch.expire_runs(state)
        self.assertFalse(native.exists())
        self.assertFalse(records.exists())


if __name__ == "__main__":
    unittest.main()
