"""Behavior tests for scripts/operations/app-db-account.py (SPEC-0276 TSK-0040)."""

import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/operations/app-db-account.py"
PROVISION = ROOT / "infra/04-data/dev-db/pg/provision"
_SPEC = importlib.util.spec_from_file_location(
    "dev_pg_project", ROOT / "infra/04-data/dev-db/pg/provision/project.py"
)
project = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(project)


def run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "plan", *args],
        capture_output=True,
        text=True,
        check=False,
    )


class AppDbAccountPlanTests(unittest.TestCase):
    def plan(self, *args):
        result = run(*args)
        self.assertEqual(0, result.returncode, result.stderr)
        return json.loads(result.stdout)

    def test_dev_plan_is_a_valid_project_manifest_with_owner_steps(self):
        plan = self.plan("--project-id", "hyhome-sample", "--cluster", "dev")
        manifest = plan["manifest"]
        project.validate(manifest)  # the provisioning engine accepts it
        self.assertEqual("sample_dev", manifest["database"])
        self.assertEqual(
            {"owner", "migrator", "runtime", "reader"}, set(manifest["roles"])
        )
        self.assertEqual(
            "infra/04-data/dev-db/pg/provision/hyhome-sample.json",
            plan["manifest_path"],
        )
        paths = [f["path"] for f in plan["secret_files"]]
        self.assertEqual(
            [
                f"secrets/db/dev-pg/sample_{kind}_password.txt"
                for kind in ("migrator", "runtime", "reader")
            ],
            paths,
        )
        ids = [row["id"] for row in plan["catalog_rows"]]
        self.assertEqual(3, len(set(ids)))
        catalog = json.loads(
            (ROOT / "infra/03-security/openbao/secret-catalog.json").read_text()
        )
        taken = {entry["id"] for entry in catalog["entries"]}
        self.assertFalse(set(ids) & taken)  # the next free IDs
        for row, line in zip(plan["catalog_rows"], plan["registry_lines"], strict=True):
            self.assertEqual(
                ("X", "Pass", None),
                (row["automation"], row["value_type"], row["env_key"]),
            )
            self.assertIn(row["source_path"], line)
            self.assertIn("(비어있음)", line)
        self.assertIn("hyhome-sample.json", plan["compose_job"])
        self.assertNotIn("lan_route", plan)  # runtime defaults to undecided

    def test_windows_runtime_adds_the_lan_route_checklist(self):
        plan = self.plan(
            "--project-id", "hyhome-sample", "--cluster", "dev", "--runtime", "windows"
        )
        route = "\n".join(plan["lan_route"])
        for marker in (
            "15432",
            "HostSNI",
            "192.168.0.22",
            "verify-full",
            "owner approval",
        ):
            self.assertIn(marker, route)

    def test_invalid_project_ids_are_refused(self):
        for bad in ("Bad_ID", "1sample", "pg-sample", "x" * 70):
            with self.subTest(bad=bad):
                result = run("--project-id", bad, "--cluster", "dev")
                self.assertNotEqual(0, result.returncode)

    def test_mng_has_no_engine_so_no_manifest_is_planned(self):
        plan = self.plan("--project-id", "hyhome-sample", "--cluster", "mng")
        self.assertNotIn("manifest", plan)
        self.assertIn("0028", plan["manual_path"])

    def test_plan_writes_nothing(self):
        before = sorted(p.name for p in PROVISION.iterdir())
        self.plan("--project-id", "hyhome-sample", "--cluster", "dev")
        self.assertEqual(before, sorted(p.name for p in PROVISION.iterdir()))
        result = run("--project-id", "hyhome-sample", "--cluster", "dev", "--write")
        self.assertNotEqual(0, result.returncode)

    def test_no_secret_value_is_produced(self):
        plan = self.plan(
            "--project-id", "hyhome-sample", "--cluster", "dev", "--runtime", "windows"
        )
        for line in plan["registry_lines"]:
            self.assertIn("(비어있음)", line)
        for item in plan["secret_files"]:
            self.assertEqual({"path", "secret_name", "mode"}, set(item))


if __name__ == "__main__":
    unittest.main()
