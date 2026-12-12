from __future__ import annotations

import json
import os
import pathlib
import shutil
import tempfile
import unittest

from scripts.lib.document_governance.governance_ownership import (
    REGISTER,
    SCHEMA,
    check,
)

ROOT = pathlib.Path(__file__).resolve().parents[3]


def _entry(rule_id: str = "R", **overrides: object) -> dict[str, object]:
    entry: dict[str, object] = {
        "rule_id": rule_id,
        "owner_role": "@owner",
        "scope": "workspace",
        "status": "active",
        "normative_owner": {"path": "owner.md", "format": "markdown"},
        "consumers": [{"path": "consumer.py", "format": "native"}],
        "projections": [],
    }
    entry.update(overrides)
    return entry


class GovernanceOwnershipTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        base = pathlib.Path(self._temp.name)
        self.root = base / "root"
        (self.root / SCHEMA).parent.mkdir(parents=True)
        shutil.copyfile(ROOT / SCHEMA, self.root / SCHEMA)
        (self.root / "owner.md").write_text("# Owner\n\n## Real Heading\n")
        (self.root / "consumer.py").write_text("")
        (self.root / "value.json").write_text('{"a": {"b/c": [1]}}')
        self.outside = base / "outside"
        self.outside.mkdir()
        (self.outside / "x.py").write_text("")

    def codes(self, *entries: dict[str, object]) -> list[str]:
        register = {
            "contract_id": "WORKSPACE-GOVERNANCE-OWNERSHIP",
            "version": "1.0.1",
            "entries": list(entries),
        }
        (self.root / REGISTER).write_text(json.dumps(register), encoding="utf-8")
        return [code for code, _, _ in check(self.root)]

    def test_real_instance_passes(self) -> None:
        self.assertEqual([], check(ROOT))

    def test_valid_fixture_with_anchor_and_pointer_passes(self) -> None:
        entry = _entry(
            normative_owner={
                "path": "owner.md",
                "format": "markdown",
                "anchor": "real-heading",
            },
            value_owner={
                "path": "value.json",
                "format": "json",
                "pointer": "/a/b~1c/0",
            },
        )
        self.assertEqual([], self.codes(entry))

    def test_duplicate_active_owner_for_one_rule_fails(self) -> None:
        codes = self.codes(_entry("R"), _entry("R"))
        self.assertIn("ownership-duplicate-rule", codes)
        self.assertIn("ownership-duplicate-owner", codes)

    def test_missing_active_path_fails(self) -> None:
        entry = _entry(consumers=[{"path": "absent.py", "format": "native"}])
        self.assertEqual(["ownership-path-missing"], self.codes(entry))

    def test_planned_row_may_name_a_future_owner(self) -> None:
        entry = _entry(
            status="planned",
            normative_owner={"path": "later/owner.md", "format": "markdown"},
            consumers=[],
        )
        self.assertEqual([], self.codes(entry))

    def test_active_row_without_consumer_fails(self) -> None:
        self.assertEqual(["ownership-consumer"], self.codes(_entry(consumers=[])))

    def test_missing_anchor_fails(self) -> None:
        entry = _entry(
            normative_owner={"path": "owner.md", "format": "markdown", "anchor": "nope"}
        )
        self.assertEqual(["ownership-anchor"], self.codes(entry))

    def test_bad_json_pointer_fails(self) -> None:
        for pointer in ("/a/missing", "/a/b~1c/01", "/a/b~1c/1"):
            with self.subTest(pointer=pointer):
                entry = _entry(
                    value_owner={
                        "path": "value.json",
                        "format": "json",
                        "pointer": pointer,
                    }
                )
                self.assertEqual(["ownership-pointer"], self.codes(entry))

    def test_forbidden_path_forms_fail_in_every_path_field(self) -> None:
        forms = (
            "",
            "/etc/passwd",
            "C:\\x",
            "C:x",
            "\\\\h\\s",
            "file:///x",
            "../x",
            "a/../b",
            "a\x01b",
            "a\x7fb",
            "consumer.py\n",
        )
        for form in forms:
            fields = {
                "consumer": _entry(consumers=[{"path": form, "format": "native"}]),
                "projection": _entry(
                    projections=[
                        {
                            "path": form,
                            "format": "native",
                            "generated_from": {
                                "path": "owner.md",
                                "format": "markdown",
                            },
                        }
                    ]
                ),
                "generator": _entry(
                    projections=[
                        {
                            "path": "consumer.py",
                            "format": "native",
                            "generated_from": {
                                "path": "owner.md",
                                "format": "markdown",
                            },
                            "generator": form,
                        }
                    ]
                ),
            }
            for field, entry in fields.items():
                with self.subTest(form=form, field=field):
                    self.assertEqual(["ownership-path-grammar"], self.codes(entry))

    def test_symlink_escaping_the_root_fails(self) -> None:
        os.symlink(self.outside, self.root / "link")
        entry = _entry(consumers=[{"path": "link/x.py", "format": "native"}])
        self.assertEqual(["ownership-path-escape"], self.codes(entry))

    def test_planned_output_resolves_nearest_existing_parent(self) -> None:
        os.symlink(self.outside, self.root / "link")
        entry = _entry(
            status="planned",
            normative_owner={"path": "link/new/owner.md", "format": "markdown"},
            consumers=[],
        )
        self.assertEqual(["ownership-path-escape"], self.codes(entry))

    def test_korean_and_space_filename_passes(self) -> None:
        name = "문서 폴더/소비자 파일.v1.py"
        (self.root / name).parent.mkdir()
        (self.root / name).write_text("")
        entry = _entry(consumers=[{"path": name, "format": "native"}])
        self.assertEqual([], self.codes(entry))


if __name__ == "__main__":
    unittest.main()
