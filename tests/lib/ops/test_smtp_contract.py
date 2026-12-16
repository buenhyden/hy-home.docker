"""Synthetic SMTP source and retirement regressions; unittest CI compatible."""

import hashlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import yaml

from scripts.lib.ops import retire_materials
from scripts.lib.ops import smtp_contract as module
from scripts.lib.ops.smtp_contract import (
    ALIAS_ROW,
    CANONICAL_PATH,
    LOCK_PATH,
    OLD_PATH,
    ContractError,
    main,
    metadata_retired,
    retire,
    retirement_lock,
    root_identity,
    source_hashes,
    summarize,
    unify,
)
from scripts.lib.ops.smtp_public_source import LAB_SMTP_SOURCE_FILE


def model():
    return {
        "secrets": {
            "smtp_password": {"file": "./" + CANONICAL_PATH},
            "supabase_smtp_password": {"file": "./" + OLD_PATH},
        },
        "services": {
            "auth": {
                "secrets": ["supabase_smtp_password", "other"],
                "environment": {
                    "GOTRUE_SMTP_PASS_FILE": "/run/secrets/supabase_smtp_password"
                },
            },
            "n8n": {"secrets": ["smtp_password"]},
        },
    }


def tree(tmp_path):
    for relative in (CANONICAL_PATH, OLD_PATH):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"synthetic-password\n")
    metadata = tmp_path / "secrets/SENSITIVE_ENV_VARS.md"
    metadata.write_bytes(
        b"prefix unchanged\r\n"
        + b"| **COMM-002** | `X` | `PW` | `synthetic-password` | `-` | `"
        + CANONICAL_PATH.encode()
        + b"` | date | canonical |\r\n"
        + b"| **COMM-003** | `X` | `PW` | `synthetic-password` | `-` | `"
        + OLD_PATH.encode()
        + b"` | date | retired |\r\n"
        + b"| **OTHER-001** | `X` | `PW` | `synthetic-untouched` | `-` | `secrets/other.txt` | date | untouched |\r\n"
    )
    return tmp_path


def apply(tree, **kwargs):
    return retire(
        tree,
        apply=True,
        proof="synthetic-proof",
        verifier=lambda root, proof: None,
        **kwargs,
    )


def public_source(tree):

    root = unify(model())
    root["include"] = ["infra/auth.yml"]
    root.pop("services")
    (tree / "docker-compose.yml").write_text(yaml.safe_dump(root))
    (tree / "infra").mkdir()
    (tree / "infra/auth.yml").write_text(
        yaml.safe_dump({"services": unify(model())["services"]})
    )
    return tree


def common_source(tree, *, old_path=False, service="template-infra-med"):
    common = tree / "infra/common-optimizations.yml"
    common.parent.mkdir(parents=True, exist_ok=True)
    template = {"init": True, "labels": {"hy-home.managed": "true"}}
    if old_path:
        template["environment"] = {"OLD_SMTP": OLD_PATH}
    common.write_text(yaml.safe_dump({"services": {service: template}}))
    return common


def lab_source(
    tree,
    *,
    old_source=False,
    missing_wrapper=False,
    image="supabase/gotrue:v2.197.0",
    entrypoint=None,
    environment=None,
    profiles=None,
    labels=None,
    extends=None,
    command=None,
    write_common=True,
):
    if write_common:
        common_source(tree)
    lab = tree / "labs/supabase/docker-compose.yml"
    lab.parent.mkdir(parents=True, exist_ok=True)
    if entrypoint is None:
        entrypoint = [
            "/bin/sh",
            "-ec",
            'fail() { echo \'SMTP secret input rejected\' >&2; exit 1; }\n[ "$${GOTRUE_SMTP_PASS+x}" != x ] || fail\n[ -n "$${GOTRUE_SMTP_PASS_FILE:-}" ] || fail\n[ -f "$$GOTRUE_SMTP_PASS_FILE" ] && [ -r "$$GOTRUE_SMTP_PASS_FILE" ] && [ -s "$$GOTRUE_SMTP_PASS_FILE" ] || fail\nGOTRUE_SMTP_PASS="$$(cat "$$GOTRUE_SMTP_PASS_FILE" 2>/dev/null)" || fail\n[ -n "$$GOTRUE_SMTP_PASS" ] || fail\nexport GOTRUE_SMTP_PASS\n[ "$$#" -gt 0 ] || fail\nexec "$$@"\n',
            "--",
        ]
    if environment is None:
        environment = {"GOTRUE_SMTP_PASS_FILE": "/run/secrets/supabase_smtp_password"}
    service = {
        "profiles": ["supabase"] if profiles is None else profiles,
        "extends": {
            "file": "../../infra/common-optimizations.yml",
            "service": "template-infra-med",
        }
        if extends is None
        else extends,
        "image": image,
        "labels": {"hy-home.tier": "lab"} if labels is None else labels,
        "secrets": [{"source": "smtp_password", "target": "supabase_smtp_password"}],
        "environment": environment,
        "entrypoint": entrypoint,
    }
    selected_command = ["auth"] if command is None else command
    if not missing_wrapper:
        service["command"] = selected_command
    secrets = {"smtp_password": {"file": LAB_SMTP_SOURCE_FILE}}
    if old_source:
        secrets["supabase_smtp_password"] = {"file": "../" + OLD_PATH}
        service["secrets"] = ["supabase_smtp_password"]
    lab.write_text(
        yaml.safe_dump(
            {
                "name": "hy-home-lab-supabase",
                "secrets": secrets,
                "services": {"auth": service},
            }
        )
    )
    return lab


class SMTPContractTests(unittest.TestCase):
    def _prepare(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.tree = tree(self.root)
        public_source(self.tree)
        self.monkeypatch = self
        self.capture = self
        self._output = io.StringIO()
        self.setattr(__import__("sys"), "stdout", self._output)

    def setattr(self, target, name, value):
        replacement = patch.object(target, name, value)
        replacement.start()
        self.addCleanup(replacement.stop)

    def readouterr(self):
        text = self._output.getvalue()
        self._output.seek(0)
        self._output.truncate(0)
        return SimpleNamespace(out=text)

    def test_unify_preserves_mount_and_input(self):
        self._prepare()
        original = model()
        untouched = deepcopy(original)
        output = unify(original)
        assert list(output["secrets"]) == ["smtp_password"]
        assert output["services"]["auth"]["secrets"][0] == {
            "source": "smtp_password",
            "target": "supabase_smtp_password",
        }
        assert original == untouched
        assert unify(output) == output

    def test_private_snapshot_rejects_oversized_file_without_returning_content(self):
        with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
            path = Path(directory) / "private"
            path.write_bytes(b"x" * (2 * 1024 * 1024 + 1))
            parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            stack.callback(os.close, parent)
            with self.assertRaises(ContractError):
                module._snapshot(parent, path.name, stack)

    def test_private_snapshot_rejects_name_rebind_after_last_fstat(self):
        with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
            path = Path(directory) / "private"
            path.write_bytes(b"synthetic-original")
            replacement = Path(directory) / "replacement"
            replacement.write_bytes(b"synthetic-replacement")
            parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            stack.callback(os.close, parent)
            original_fstat = os.fstat
            inode = path.stat().st_ino
            observations = 0

            def race(fd):
                nonlocal observations
                result = original_fstat(fd)
                if result.st_ino == inode:
                    observations += 1
                    if observations == 2:
                        os.replace(replacement, path)
                return result

            with patch.object(module.os, "fstat", side_effect=race):
                with self.assertRaises(ContractError):
                    module._snapshot(parent, path.name, stack)
            self.assertEqual(path.read_bytes(), b"synthetic-replacement")

    def test_private_snapshot_growth_is_bounded_and_redacted(self):
        with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
            path = Path(directory) / "private"
            path.write_bytes(b"synthetic-confidential-marker")
            parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            stack.callback(os.close, parent)
            original_fdopen = os.fdopen
            requests = []

            class GrowingReader:
                def __init__(self, stream):
                    self.stream = stream

                def __enter__(self):
                    self.stream.__enter__()
                    return self

                def __exit__(self, *args):
                    return self.stream.__exit__(*args)

                def read(self, size=-1):
                    requests.append(size)
                    with path.open("ab") as output:
                        output.write(b"x" * (2 * 1024 * 1024))
                    return self.stream.read(size)

            def growing_open(fd, mode):
                return GrowingReader(original_fdopen(fd, mode))

            with patch.object(module.os, "fdopen", side_effect=growing_open):
                with self.assertRaises(ContractError) as caught:
                    module._snapshot(parent, path.name, stack)
            self.assertNotIn("synthetic-confidential-marker", str(caught.exception))
            self.assertEqual(requests, [2 * 1024 * 1024 + 1])

    def test_private_recheck_rejects_rebind_after_last_fstat(self):
        with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
            path = Path(directory) / "private"
            path.write_bytes(b"synthetic-original")
            replacement = Path(directory) / "replacement"
            replacement.write_bytes(b"synthetic-replacement")
            parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            stack.callback(os.close, parent)
            snapshot = module._snapshot(parent, path.name, stack)
            original_fstat = os.fstat
            inode = path.stat().st_ino

            def race(fd):
                result = original_fstat(fd)
                if result.st_ino == inode and replacement.exists():
                    os.replace(replacement, path)
                return result

            with patch.object(module.os, "fstat", side_effect=race):
                with self.assertRaises(ContractError):
                    module._unchanged(parent, path.name, snapshot)
            self.assertEqual(path.read_bytes(), b"synthetic-replacement")

    def test_dry_run_rejects_canonical_parent_directory_rebind(self):
        self._prepare()
        parent = (self.tree / CANONICAL_PATH).parent
        saved = parent.with_name("original-smtp-directory")
        original_snapshot = module._snapshot

        def race(parent_fd, name, stack, required=True):
            result = original_snapshot(parent_fd, name, stack, required=required)
            if name == "SENSITIVE_ENV_VARS.md":
                parent.rename(saved)
                parent.mkdir()
            return result

        with patch.object(module, "_snapshot", side_effect=race):
            with self.assertRaises(ContractError):
                retire(self.tree)
        self.assertEqual(
            (saved / Path(CANONICAL_PATH).name).read_bytes(), b"synthetic-password\n"
        )
        self.assertTrue((self.tree / OLD_PATH).exists())

    def test_apply_rejects_canonical_parent_rebind_before_mutation(self):
        self._prepare()
        parent = (self.tree / CANONICAL_PATH).parent
        saved = parent.with_name("original-smtp-directory")
        metadata = self.tree / "secrets/SENSITIVE_ENV_VARS.md"
        before = metadata.read_bytes()

        def race():
            parent.rename(saved)
            parent.mkdir()

        with self.assertRaises(ContractError):
            apply(self.tree, before_commit=race)
        self.assertEqual(metadata.read_bytes(), before)
        self.assertTrue((self.tree / OLD_PATH).exists())
        self.assertEqual(
            (saved / Path(CANONICAL_PATH).name).read_bytes(), b"synthetic-password\n"
        )

    def test_dry_run_rechecks_parent_after_metadata_computation(self):
        self._prepare()
        parent = (self.tree / CANONICAL_PATH).parent
        saved = parent.with_name("original-smtp-directory")
        original = module.metadata_retired

        def race(data):
            result = original(data)
            parent.rename(saved)
            parent.mkdir()
            return result

        with patch.object(module, "metadata_retired", side_effect=race):
            with self.assertRaises(ContractError):
                retire(self.tree)
        self.assertTrue((saved / Path(CANONICAL_PATH).name).is_file())
        self.assertTrue((self.tree / OLD_PATH).is_file())

    def test_dry_run_rechecks_old_absence_after_metadata_computation(self):
        self._prepare()
        old = self.tree / OLD_PATH
        old.unlink()
        original = module.metadata_retired

        def race(data):
            result = original(data)
            old.write_bytes(b"synthetic-new-old-file")
            return result

        with patch.object(module, "metadata_retired", side_effect=race):
            with self.assertRaises(ContractError):
                retire(self.tree)
        self.assertEqual(old.read_bytes(), b"synthetic-new-old-file")

    def test_duplicate_targets_rejected(self):
        self._prepare()
        original = model()
        original["services"]["auth"]["secrets"].append(
            {"source": "smtp_password", "target": "supabase_smtp_password"}
        )
        with self.assertRaises(ContractError):
            unify(original)

    def test_long_syntax_preserves_fields(self):
        for item, expected in [
            (
                {"source": "supabase_smtp_password", "target": "custom", "mode": 288},
                {"source": "smtp_password", "target": "custom", "mode": 288},
            ),
            (
                {"source": "supabase_smtp_password"},
                {"source": "smtp_password", "target": "supabase_smtp_password"},
            ),
        ]:
            with self.subTest():
                self._prepare()
                original = model()
                original["services"]["auth"]["secrets"][0] = item
                assert unify(original)["services"]["auth"]["secrets"][0] == expected

    def test_model_drift_rejected(self):
        for mutation in [
            lambda m: m["secrets"].pop("smtp_password"),
            lambda m: m["secrets"]["smtp_password"].update(file="wrong"),
            lambda m: m["secrets"]["supabase_smtp_password"].update(file="wrong"),
            lambda m: m.update(secrets=[]),
            lambda m: m.update(services=[]),
            lambda m: m["services"].update(auth=42),
            lambda m: m["services"]["auth"].update(secrets=[42]),
            lambda m: m["services"]["auth"].update(secrets=[{}]),
            lambda m: m["services"]["auth"].update(
                secrets=[{"source": "x", "target": 42}]
            ),
            lambda m: m["services"]["auth"].update(secrets=None),
            lambda m: m["services"]["auth"].update(
                secrets=["supabase_smtp_password", "smtp_password"]
            ),
        ]:
            with self.subTest():
                self._prepare()
                original = model()
                mutation(original)
                with self.assertRaises(ContractError):
                    unify(original)

    def test_summary_is_value_free(self):
        self._prepare()
        original = model()
        original["services"]["auth"]["environment"]["X"] = "synthetic-private-probe"
        assert "synthetic-private-probe" not in json.dumps(summarize(original))
        original["services"]["other"] = {}
        assert "other" not in summarize(original)["changed_services"]

    def test_duplicate_definition_path_rejected(self):
        for relative in (CANONICAL_PATH, OLD_PATH):
            with self.subTest(relative=relative):
                original = model()
                original["secrets"]["unexpected_duplicate"] = {"file": relative}
                with self.assertRaises(ContractError):
                    unify(original)

    def test_retirement_equal_and_idempotent_preserves_bytes(self):
        self._prepare()
        metadata = self.tree / "secrets/SENSITIVE_ENV_VARS.md"
        original = metadata.read_bytes()
        canonical = (self.tree / CANONICAL_PATH).read_bytes()
        status, summary = retire(self.tree)
        assert status == 1 and summary == {
            "status": "pending",
            "equal": True,
            "applied": False,
        }
        assert metadata.read_bytes() == original
        assert apply(self.tree) == (
            0,
            {"status": "retired", "equal": True, "applied": True},
        )
        assert not (self.tree / OLD_PATH).exists()
        assert not (self.tree / OLD_PATH).parent.exists()
        assert (self.tree / CANONICAL_PATH).read_bytes() == canonical
        assert metadata.read_bytes() == metadata_retired(original)
        assert metadata.stat().st_mode & 511 == 384
        assert ALIAS_ROW in metadata.read_bytes()
        assert b"synthetic-untouched" in metadata.read_bytes()
        assert not list((self.tree / "secrets").glob(".smtp-retirement-*"))
        assert retire(self.tree) == (
            0,
            {"status": "already_retired", "equal": None, "applied": False},
        )

    def test_apply_needs_receipt(self):
        self._prepare()
        with self.assertRaisesRegex(ContractError, "audit_receipt_required"):
            retire(self.tree, apply=True)
        assert (self.tree / OLD_PATH).exists()

    def test_unsafe_private_input_rejected(self):
        for unsafe in [
            "mismatch",
            "empty",
            "symlink",
            "parent_symlink",
            "hardlink",
            "fifo",
            "missing_canonical",
            "missing_metadata",
        ]:
            with self.subTest():
                self._prepare()
                old = self.tree / OLD_PATH
                canonical = self.tree / CANONICAL_PATH
                if unsafe == "mismatch":
                    old.write_bytes(b"synthetic-mismatch")
                elif unsafe == "empty":
                    canonical.write_bytes(b"")
                elif unsafe == "symlink":
                    old.unlink()
                    old.symlink_to(canonical)
                elif unsafe == "parent_symlink":
                    moved = old.parent.with_name("moved")
                    old.parent.rename(moved)
                    old.parent.symlink_to(moved, target_is_directory=True)
                elif unsafe == "hardlink":
                    old.unlink()
                    os.link(canonical, old)
                elif unsafe == "fifo":
                    old.unlink()
                    os.mkfifo(old)
                elif unsafe == "missing_canonical":
                    canonical.unlink()
                else:
                    (self.tree / "secrets/SENSITIVE_ENV_VARS.md").unlink()
                with self.assertRaises((ContractError, OSError)):
                    apply(self.tree)

    def test_missing_old_retires_metadata_and_keeps_unknown_entry(self):
        self._prepare()
        old = self.tree / OLD_PATH
        old.unlink()
        extra = old.parent / "preserved.txt"
        extra.write_bytes(b"synthetic-unknown")
        assert apply(self.tree)[0] == 0
        assert extra.read_bytes() == b"synthetic-unknown"

    def test_concurrent_change_preserves_duplicate(self):
        for phase in ["before", "after_metadata"]:
            with self.subTest():
                self._prepare()
                old = self.tree / OLD_PATH
                metadata = self.tree / "secrets/SENSITIVE_ENV_VARS.md"
                original = metadata.read_bytes()
                if phase == "before":

                    def hook(old=old):
                        old.write_bytes(b"synthetic-concurrent-change")

                    with self.assertRaisesRegex(
                        ContractError, "concurrent_file_change"
                    ):
                        apply(self.tree, before_commit=hook)
                    assert metadata.read_bytes() == original
                else:
                    rename = module._rename_noreplace

                    def race(parent, source, target, old=old, rename=rename):
                        rename(parent, source, target)
                        if target == "SENSITIVE_ENV_VARS.md":
                            old.write_bytes(b"synthetic-concurrent-change")

                    self.setattr(module, "_rename_noreplace", race)
                    with self.assertRaisesRegex(
                        ContractError, "concurrent_file_change"
                    ):
                        apply(self.tree)
                assert old.read_bytes() == b"synthetic-concurrent-change"
                assert (
                    self.tree / CANONICAL_PATH
                ).read_bytes() == b"synthetic-password\n"

    def test_metadata_failure_keeps_duplicate_and_cleans_temporary(self):
        self._prepare()

        def fail(*args, **kwargs):
            raise OSError("synthetic-failure")

        self.setattr(module, "_rename_noreplace", fail)
        with self.assertRaises(OSError):
            apply(self.tree)
        assert (self.tree / OLD_PATH).exists()
        assert not list((self.tree / "secrets").glob(".smtp-retirement-*"))

    def test_metadata_drift_rejected(self):
        for data in [
            b"no canonical\n",
            b"| COMM-002 | x | x | x | x | wrong | x | x |\n",
            b"| COMM-003 | WRONG-002 |\n",
            b"| COMM-003 | COMM-002 | path |\n",
        ]:
            with self.subTest():
                self._prepare()
                with self.assertRaises(ContractError):
                    metadata_retired(data)

    def test_source_cutover_guard(self):
        for change in [
            "root_old",
            "include_old",
            "old_path",
            "include_symlink",
            "include_escape",
            "invalid_document",
            "bad_include",
        ]:
            with self.subTest():
                self._prepare()
                public_source = self.tree
                root_path = public_source / "docker-compose.yml"
                include = public_source / "infra/auth.yml"
                root = yaml.safe_load(root_path.read_text())
                if change == "root_old":
                    root["secrets"]["supabase_smtp_password"] = {"file": OLD_PATH}
                elif change == "include_old":
                    include.write_text(
                        yaml.safe_dump(
                            {"secrets": {"supabase_smtp_password": {"file": OLD_PATH}}}
                        )
                    )
                elif change == "old_path":
                    include.write_text(yaml.safe_dump({"x-legacy": OLD_PATH}))
                elif change == "include_symlink":
                    include.unlink()
                    include.symlink_to(root_path)
                elif change == "include_escape":
                    root["include"] = ["../escape.yml"]
                elif change == "bad_include":
                    root["include"] = [{}]
                else:
                    include.write_text("[]\n")
                root_path.write_text(yaml.safe_dump(root))
                with self.assertRaises((ContractError, ValueError)):
                    source_hashes(public_source)

    def test_missing_auth_alias_is_allowed_after_supabase_lab_removal(self):
        # A retired Spec task (2026-11-06): no Auth consumer remains, so the alias
        # is no longer required; the old source/path guards above still hold.
        self._prepare()
        (self.tree / "infra/auth.yml").write_text("services: {}\n")
        self.assertIn("docker-compose.yml", source_hashes(self.tree))

    def test_service_less_include_old_path_is_rejected(self):
        self._prepare()
        rootfile = self.root / "docker-compose.yml"
        document = yaml.safe_load(rootfile.read_text())
        document["include"].append("infra/legacy.yml")
        rootfile.write_text(yaml.safe_dump(document))
        (self.root / "infra/legacy.yml").write_text(
            yaml.safe_dump({"x-legacy": OLD_PATH})
        )
        with self.assertRaises(ContractError):
            source_hashes(self.root)

    def test_source_hashes_include_valid_lab_supabase_public_source_digest(self):
        self._prepare()
        lab = lab_source(self.root)
        hashes = source_hashes(self.root)
        self.assertEqual(
            hashlib.sha256(lab.read_bytes()).hexdigest(),
            hashes["labs/supabase/docker-compose.yml"],
        )
        self.assertTrue(set(hashes) >= {"docker-compose.yml", "infra/auth.yml"})

    def test_lab_auth_satisfies_consumer_when_root_auth_is_not_included(self):
        self._prepare()
        rootfile = self.root / "docker-compose.yml"
        document = yaml.safe_load(rootfile.read_text())
        document["include"] = []
        rootfile.write_text(yaml.safe_dump(document))
        lab_source(self.root)
        hashes = source_hashes(self.root)
        self.assertIn("labs/supabase/docker-compose.yml", hashes)

    def test_lab_source_rejects_root_gotrue_reintroduction(self):
        self._prepare()
        include = self.root / "infra/auth.yml"
        document = yaml.safe_load(include.read_text())
        document["services"]["auth"]["image"] = "supabase/gotrue:v2.197.0"
        include.write_text(yaml.safe_dump(document))
        lab_source(self.root)
        with self.assertRaisesRegex(ContractError, "root_gotrue_forbidden"):
            source_hashes(self.root)

    def test_root_gotrue_rejected_without_lab_source(self):
        self._prepare()
        include = self.root / "infra/auth.yml"
        document = yaml.safe_load(include.read_text())
        document["services"]["auth"]["image"] = "docker.io/supabase/gotrue:v2.197.0"
        include.write_text(yaml.safe_dump(document))
        with self.assertRaisesRegex(ContractError, "root_gotrue_forbidden"):
            source_hashes(self.root)

    def test_root_gotrue_interpolated_image_fails_closed(self):
        self._prepare()
        include = self.root / "infra/auth.yml"
        document = yaml.safe_load(include.read_text())
        document["services"]["auth"]["image"] = (
            "${GOTRUE_IMAGE:-supabase/gotrue:v2.197.0}"
        )
        include.write_text(yaml.safe_dump(document))
        with self.assertRaises(ContractError):
            source_hashes(self.root)

    def test_root_registry_qualified_gotrue_rejected_without_lab_source(self):
        self._prepare()
        include = self.root / "infra/auth.yml"
        document = yaml.safe_load(include.read_text())
        document["services"]["auth"]["image"] = "ghcr.io/supabase/gotrue:v2.197.0"
        include.write_text(yaml.safe_dump(document))
        with self.assertRaisesRegex(ContractError, "root_gotrue_forbidden"):
            source_hashes(self.root)

    def test_lab_source_rejects_root_extends_inherited_gotrue(self):
        self._prepare()
        parent = self.root / "infra/root-auth-parent.yml"
        parent.write_text(
            yaml.safe_dump(
                {"services": {"template-auth": {"image": "supabase/gotrue:v2.197.0"}}}
            )
        )
        include = self.root / "infra/auth.yml"
        document = yaml.safe_load(include.read_text())
        document["services"]["auth"].pop("image", None)
        document["services"]["auth"]["extends"] = {
            "file": "root-auth-parent.yml",
            "service": "template-auth",
        }
        include.write_text(yaml.safe_dump(document))
        lab_source(self.root)
        with self.assertRaisesRegex(ContractError, "root_gotrue_forbidden"):
            source_hashes(self.root)

    def test_lab_supabase_public_shape_rejects_old_source_and_missing_wrapper(self):
        for case, kwargs in (
            ("old_source", {"old_source": True}),
            ("missing_wrapper", {"missing_wrapper": True}),
            ("wrong_image", {"image": "example.invalid/gotrue:v2.197.0"}),
        ):
            with self.subTest(case=case):
                self._prepare()
                lab_source(self.root, **kwargs)
                with self.assertRaises(ContractError):
                    source_hashes(self.root)

    def test_lab_supabase_public_shape_rejects_reviewer_negative_probes(self):
        cases = (
            ("entrypoint_true", {"entrypoint": ["/bin/true"]}),
            (
                "wrong_file_env",
                {"environment": {"GOTRUE_SMTP_PASS_FILE": "/run/secrets/unrelated"}},
            ),
            ("scalar_profiles", {"profiles": "prefix-supabase-suffix"}),
            (
                "direct_secret_env",
                {
                    "environment": {
                        "GOTRUE_SMTP_PASS_FILE": "/run/secrets/supabase_smtp_password",
                        "GOTRUE_SMTP_PASS": "inline",
                    }
                },
            ),
            ("malformed_labels", {"labels": ["hy-home.tier=lab"]}),
            ("malformed_env", {"environment": ["GOTRUE_SMTP_PASS_FILE=x"]}),
            ("empty_entrypoint_body", {"entrypoint": ["/bin/sh", "-ec", "", "--"]}),
            (
                "arbitrary_entrypoint_body",
                {
                    "entrypoint": [
                        "/bin/sh",
                        "-ec",
                        'GOTRUE_SMTP_PASS_FILE=ok; cat "$$GOTRUE_SMTP_PASS_FILE"; export GOTRUE_SMTP_PASS; exec "$$@"',
                        "--",
                    ]
                },
            ),
            ("wrong_command", {"command": ["/bin/true"]}),
        )
        for case, kwargs in cases:
            with self.subTest(case=case):
                self._prepare()
                lab_source(self.root, **kwargs)
                with self.assertRaises(ContractError):
                    source_hashes(self.root)

    def test_lab_source_hashes_include_exact_common_extends_parent(self):
        self._prepare()
        common = common_source(self.root)
        lab = lab_source(self.root, write_common=False)
        hashes = source_hashes(self.root)
        self.assertEqual(
            hashlib.sha256(lab.read_bytes()).hexdigest(),
            hashes["labs/supabase/docker-compose.yml"],
        )
        self.assertEqual(
            hashlib.sha256(common.read_bytes()).hexdigest(),
            hashes["infra/common-optimizations.yml"],
        )

    def test_lab_source_rejects_unsafe_common_extends_parent(self):
        cases = (
            (
                "escape",
                {
                    "file": "../../../infra/common-optimizations.yml",
                    "service": "template-infra-med",
                },
                {},
            ),
            (
                "wrong_service",
                {
                    "file": "../../infra/common-optimizations.yml",
                    "service": "template-infra-low",
                },
                {},
            ),
            (
                "old_path",
                {
                    "file": "../../infra/common-optimizations.yml",
                    "service": "template-infra-med",
                },
                {"old_path": True},
            ),
        )
        for case, extends, common_kwargs in cases:
            with self.subTest(case=case):
                self._prepare()
                common_source(self.root, **common_kwargs)
                lab_source(self.root, extends=extends, write_common=False)
                with self.assertRaises(ContractError):
                    source_hashes(self.root)

    def test_lab_common_extends_symlink_is_rejected(self):
        self._prepare()
        common = common_source(self.root)
        target = self.root / "infra/common-target.yml"
        target.write_text(common.read_text())
        common.unlink()
        common.symlink_to(target)
        lab_source(self.root, write_common=False)
        with self.assertRaises(ContractError):
            source_hashes(self.root)

    def test_lab_common_extends_untracked_file_is_rejected_when_git_root(self):
        self._prepare()
        common_source(self.root)
        lab_source(self.root, write_common=False)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(
            [
                "git",
                "add",
                "--",
                "docker-compose.yml",
                "infra/auth.yml",
                "labs/supabase/docker-compose.yml",
            ],
            cwd=self.root,
            check=True,
        )
        with self.assertRaises(ContractError):
            source_hashes(self.root)

    def test_lab_supabase_symlink_is_rejected(self):
        self._prepare()
        lab = lab_source(self.root)
        target = self.root / "labs/elsewhere.yml"
        target.write_text(lab.read_text())
        lab.unlink()
        lab.symlink_to(target)
        with self.assertRaises(ContractError):
            source_hashes(self.root)

    def test_lab_supabase_untracked_file_is_rejected_when_git_root(self):
        self._prepare()
        lab_source(self.root)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(
            ["git", "add", "--", "docker-compose.yml", "infra/auth.yml"],
            cwd=self.root,
            check=True,
        )
        with self.assertRaises(ContractError):
            source_hashes(self.root)

    def test_final_name_race_is_preserved(self):
        self._prepare()
        old = self.tree / OLD_PATH
        original_unchanged = module._unchanged
        checks = 0

        def race(parent, name, snapshot):
            nonlocal checks
            original_unchanged(parent, name, snapshot)
            if name == old.name:
                checks += 1
                if checks == 3:
                    os.rename(old, old.with_suffix(".saved"))
                    old.write_bytes(b"synthetic-raced-new-file")

        self.setattr(module, "_unchanged", race)
        with self.assertRaises(ContractError):
            apply(self.tree)
        assert old.read_bytes() == b"synthetic-raced-new-file"
        assert old.with_suffix(".saved").read_bytes() == b"synthetic-password\n"

    def test_mounts_rechecked_before_and_after_deletion(self):
        self._prepare()
        checks = []

        def verifier(root, proof):
            checks.append((self.tree / OLD_PATH).exists())

        retire(self.tree, apply=True, proof="synthetic-proof", verifier=verifier)
        assert checks == [True, True, False]

    def test_mount_scan_race_fails_before_or_after_deletion(self):
        for failure in (2, 3):
            with self.subTest(failure=failure):
                self._prepare()
                scans = 0

                def verifier(root, proof, failure=failure):
                    nonlocal scans
                    scans += 1
                    if scans == failure:
                        raise ContractError("old_runtime_mount")

                with self.assertRaisesRegex(ContractError, "old_runtime_mount"):
                    retire(
                        self.tree,
                        apply=True,
                        proof="synthetic-proof",
                        verifier=verifier,
                    )
                assert (self.tree / OLD_PATH).exists() is (failure == 2)
                assert (
                    self.tree / CANONICAL_PATH
                ).read_bytes() == b"synthetic-password\n"

    def test_quarantine_restore_never_overwrites_new_original(self):
        self._prepare()
        old = self.tree / OLD_PATH
        original_unchanged = module._unchanged

        def conflict(parent, name, snapshot):
            if name.startswith(".smtp-quarantine-"):
                old.write_bytes(b"synthetic-new-original")
                raise ContractError("concurrent_file_change")
            original_unchanged(parent, name, snapshot)

        self.setattr(module, "_unchanged", conflict)
        with self.assertRaisesRegex(ContractError, "quarantine_restore_conflict"):
            apply(self.tree)
        assert old.read_bytes() == b"synthetic-new-original"
        preserved = list(old.parent.glob(".smtp-quarantine-*"))
        assert len(preserved) == 1
        assert preserved[0].read_bytes() == b"synthetic-password\n"

    def test_quarantine_destination_collision_never_overwrites(self):
        self._prepare()
        old = self.tree / OLD_PATH
        existing = old.parent / ".smtp-quarantine-fixed"
        existing.write_bytes(b"synthetic-unrelated")
        self.setattr(module.secrets, "token_hex", lambda size: "fixed")
        with self.assertRaises(OSError):
            apply(self.tree)
        assert existing.read_bytes() == b"synthetic-unrelated"
        assert old.read_bytes() == b"synthetic-password\n"

    def test_directory_identity_swap_is_preserved(self):
        self._prepare()
        old = (self.tree / OLD_PATH).parent
        fd = os.open(old, os.O_RDONLY | os.O_DIRECTORY)
        parent = os.open(old.parent, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, fd)
        self.addCleanup(os.close, parent)
        old.rename(old.with_name("preserved-directory"))
        old.mkdir()
        with self.assertRaisesRegex(ContractError, "concurrent_directory_change"):
            module._remove_empty_directory(parent, old.name, fd)
        assert old.is_dir()
        assert (
            old.with_name("preserved-directory") / "supabase_smtp_password.txt"
        ).exists()

    def test_atomic_rename_unavailable_preserves_original(self):
        self._prepare()
        self.setattr(module.ctypes, "CDLL", lambda *args, **kwargs: object())
        with self.assertRaisesRegex(ContractError, "atomic_restore_unavailable"):
            apply(self.tree)
        assert (self.tree / OLD_PATH).read_bytes() == b"synthetic-password\n"

    def test_old_name_created_after_quarantine_is_preserved_and_unsafe(self):
        self._prepare()
        old = self.tree / OLD_PATH
        rename = module._rename_noreplace

        def create_after_move(parent, source, target):
            rename(parent, source, target)
            if source == old.name:
                old.write_bytes(b"synthetic-recreated-old")

        self.setattr(module, "_rename_noreplace", create_after_move)
        with self.assertRaises(ContractError):
            apply(self.tree)
        assert old.read_bytes() == b"synthetic-recreated-old"

    def test_metadata_replacement_after_commit_is_unsafe(self):
        self._prepare()
        metadata = self.tree / "secrets/SENSITIVE_ENV_VARS.md"
        rename = module._rename_noreplace

        def overwrite_after_commit(parent, source, target):
            rename(parent, source, target)
            if source.startswith(".smtp-retirement-"):
                metadata.write_bytes(b"synthetic-raced-metadata")

        self.setattr(module, "_rename_noreplace", overwrite_after_commit)
        with self.assertRaises(ContractError):
            apply(self.tree)
        assert metadata.read_bytes() == b"synthetic-raced-metadata"

    def test_cli_failure_after_mutation_reports_partial_truthfully(self):
        for failure in (2, 3):
            with self.subTest(failure=failure):
                self._prepare()
                original_retire = module.retire
                scans = 0

                def verifier(root, proof, failure=failure):
                    nonlocal scans
                    scans += 1
                    if scans == failure:
                        raise ContractError("old_runtime_mount")

                def synthetic_retire(
                    *args, original_retire=original_retire, verifier=verifier, **kwargs
                ):
                    return original_retire(*args, verifier=verifier, **kwargs)

                self.setattr(module, "retire", synthetic_retire)
                result = module.main(
                    ["--retire", "--root", str(self.tree), "--proof", "synthetic-proof"]
                )
                assert result == 2
                assert json.loads(self.readouterr().out) == {
                    "status": "unsafe_after_mutation",
                    "applied": True,
                    "completed": False,
                }
                assert (self.tree / OLD_PATH).exists() is (failure == 2)

    def test_every_include_rejects_canonical_redefinitions(self):
        for name, relative in (
            ("smtp_password", CANONICAL_PATH),
            ("alias", CANONICAL_PATH),
            ("alias", OLD_PATH),
            ("alias", "../" + CANONICAL_PATH),
            ("alias", "../" + OLD_PATH),
        ):
            with self.subTest(name=name, relative=relative):
                self._prepare()
                rootfile = self.root / "docker-compose.yml"
                document = yaml.safe_load(rootfile.read_text())
                document["include"].append("infra/redefinition.yml")
                rootfile.write_text(yaml.safe_dump(document))
                (self.root / "infra/redefinition.yml").write_text(
                    yaml.safe_dump({"secrets": {name: {"file": relative}}})
                )
                with self.assertRaises(ContractError):
                    source_hashes(self.root)

    def test_metadata_race_before_publication_is_preserved(self):
        self._prepare()
        metadata = self.tree / "secrets/SENSITIVE_ENV_VARS.md"
        rename = module._rename_noreplace
        raced = metadata.read_bytes().replace(
            b"synthetic-untouched", b"synthetic-concurrent-private-row"
        )

        def change_before_move(parent, source, target):
            if source == "SENSITIVE_ENV_VARS.md":
                metadata.write_bytes(raced)
            return rename(parent, source, target)

        self.setattr(module, "_rename_noreplace", change_before_move)
        with self.assertRaises(ContractError):
            apply(self.tree)
        assert metadata.read_bytes() == raced
        assert (self.tree / OLD_PATH).read_bytes() == b"synthetic-password\n"
        assert not list(metadata.parent.glob(".smtp-metadata-quarantine-*"))

    def test_readonly_check_does_not_create_lock(self):
        self._prepare()
        assert retire(self.tree)[0] == 1
        assert not (self.tree / LOCK_PATH).exists()

    def test_smtp_lock_is_persistent_exclusive_and_identity_bound(self):
        self._prepare()
        identity = root_identity(self.tree)
        with retirement_lock(self.tree, identity) as actual:
            assert actual == identity
            with self.assertRaisesRegex(ContractError, "retirement_lock_busy"):
                with retirement_lock(self.tree, identity):
                    self.fail("lock must be exclusive")
            with self.assertRaisesRegex(ContractError, "retirement_lock_busy"):
                apply(self.tree)
        lock = self.tree / LOCK_PATH
        assert lock.is_file() and lock.stat().st_mode & 0o777 == 0o600
        with retirement_lock(self.tree, identity):
            pass
        with self.assertRaisesRegex(ContractError, "root_identity_mismatch"):
            with retirement_lock(
                self.tree, dict(identity, st_ino=identity["st_ino"] + 1)
            ):
                self.fail("wrong root identity must fail")

    def test_smtp_lock_blocks_cln_root_retirement_lock(self):
        self._prepare()
        with retirement_lock(self.tree):
            with self.assertRaises(OSError):
                with retire_materials.retirement_lock(self.tree):
                    self.fail("CLN acquired while SMTP held the shared root lock")

    def test_root_replacement_between_shared_and_smtp_lock_fails_closed(self):
        self._prepare()
        original = retire_materials.retirement_lock
        displaced = self.root.with_name(self.root.name + "-displaced")

        @contextmanager
        def replace_root_after_shared_lock(root, *args, **kwargs):
            with original(root, *args, **kwargs) as shared:
                Path(root).rename(displaced)
                Path(root).mkdir()
                (Path(root) / "secrets").mkdir()
                yield shared

        with patch.object(
            module.retire_materials,
            "retirement_lock",
            side_effect=replace_root_after_shared_lock,
        ):
            with self.assertRaisesRegex(ContractError, "root_identity_mismatch"):
                with retirement_lock(self.tree):
                    self.fail("SMTP entered a replacement root")
        self.assertFalse((self.tree / LOCK_PATH).exists())

    def test_with_fds_closes_root_and_smtp_descriptors(self):
        self._prepare()
        with module.retirement_lock(self.tree, with_fds=True) as (identity, fds):
            self.assertEqual(root_identity(self.tree), identity)
            self.assertEqual(2, len(fds))
            for fd in fds:
                os.fstat(fd)
                self.assertFalse(os.get_inheritable(fd))
            with self.assertRaisesRegex(ContractError, "retirement_lock_busy"):
                with retirement_lock(self.tree):
                    self.fail("SMTP lock was not held")
            with self.assertRaises(OSError):
                with retire_materials.retirement_lock(self.tree):
                    self.fail("CLN root lock was not held")
        for fd in fds:
            with self.assertRaises(OSError):
                os.fstat(fd)

    def test_child_root_fd_binds_dispatch_after_path_replacement(self):
        self._prepare()
        displaced = self.root.with_name(self.root.name + "-displaced")
        with self.assertRaisesRegex(ContractError, "root_identity_mismatch"):
            with module.retirement_lock(self.tree, with_child_fds=True) as (
                identity,
                fds,
                root_fd,
            ):
                self.assertEqual(root_identity(self.tree), identity)
                self.assertEqual(3, len(fds))
                self.assertEqual(root_fd, fds[2])
                self.root.rename(displaced)
                self.root.mkdir()
                (self.tree / "secrets").mkdir()
                with retire_materials.retirement_lock(self.tree):
                    pass
                result = subprocess.run(
                    [
                        __import__("sys").executable,
                        "-c",
                        "from pathlib import Path; Path('old-root-marker').write_text('ok')",
                    ],
                    cwd=f"/proc/self/fd/{root_fd}",
                    pass_fds=fds,
                    check=False,
                )
                self.assertEqual(0, result.returncode)
        self.assertTrue((displaced / "old-root-marker").exists())
        self.assertFalse((self.root / "old-root-marker").exists())

    def test_smtp_lock_rejects_symlink_hardlink_and_wrong_mode(self):
        for unsafe in ("symlink", "hardlink", "mode"):
            with self.subTest(unsafe=unsafe):
                self._prepare()
                lock = self.tree / LOCK_PATH
                if unsafe == "symlink":
                    lock.symlink_to(self.tree / CANONICAL_PATH)
                elif unsafe == "hardlink":
                    os.link(self.tree / CANONICAL_PATH, lock)
                else:
                    lock.write_bytes(b"")
                    lock.chmod(0o644)
                with self.assertRaises((OSError, ContractError)):
                    with retirement_lock(self.tree):
                        self.fail("unsafe lock must fail")

    def test_metadata_create_race_preserves_both_private_records(self):
        self._prepare()
        metadata = self.tree / "secrets/SENSITIVE_ENV_VARS.md"
        original = metadata.read_bytes()
        rename = module._rename_noreplace

        def create_during_gap(parent, source, target):
            rename(parent, source, target)
            if source == "SENSITIVE_ENV_VARS.md":
                metadata.write_bytes(b"synthetic-new-private-record")

        self.setattr(module, "_rename_noreplace", create_during_gap)
        with self.assertRaisesRegex(ContractError, "metadata_restore_conflict"):
            apply(self.tree)
        assert metadata.read_bytes() == b"synthetic-new-private-record"
        displaced = list(metadata.parent.glob(".smtp-metadata-quarantine-*"))
        assert len(displaced) == 1 and displaced[0].read_bytes() == original
        assert not list(metadata.parent.glob(".smtp-retirement-*"))
        assert (self.tree / OLD_PATH).read_bytes() == b"synthetic-password\n"

    def test_cli_public_summary_and_unsafe_redaction(self):
        self._prepare()
        capsys = self.capture
        assert main(["--retire-check", "--root", str(self.tree)]) == 1
        assert "synthetic-password" not in capsys.readouterr().out
        (self.tree / OLD_PATH).write_bytes(b"synthetic-mismatch")
        assert main(["--retire", "--root", str(self.tree)]) == 2
        output = capsys.readouterr().out
        assert "synthetic" not in output
        assert '"unsafe"' in output


if __name__ == "__main__":
    unittest.main()
