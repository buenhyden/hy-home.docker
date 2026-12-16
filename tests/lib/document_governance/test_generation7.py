"""Required observations cannot be hidden by a separate successful check."""

from __future__ import annotations

import dataclasses
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

from scripts.lib.document_governance import spec_packages as module
from scripts.lib.document_governance.registry import load_registry, package_generation
from tests.lib.document_governance._recorded import (
    recorded_registry,
    recorded_registry_document,
)
from tests.lib.document_governance.test_generation6 import (
    ACCEPT_BOTH,
    PASS_BOTH,
    PENDING_BOTH,
    PLAN,
    SPEC,
    generation6_registry,
    task,
)


def current_task(result: str, *, required: str = "required", resolves: str = "-"):
    source = task("", "")
    return dataclasses.replace(
        source,
        body=f"""## Evidence

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Broken | 1 | W1 | Integration | candidate A | {result} | receipt | {required} | - |
| Good | 1 | W1 | Unit | candidate A | PASS | receipt | required | {resolves} |
| Other | 2 | W2 | Unit | candidate A | PASS | receipt | required | - |

## Criterion Acceptance

| Criterion | Acceptance | Evidence | Decision | Current Owner |
| --- | --- | --- | --- | --- |
| 1 | accepted | Good | reviewed | [Owner](../spec.md) |
| 2 | accepted | Other | reviewed | [Owner](../spec.md) |
""",
    )


class Generation7EvidenceTests(unittest.TestCase):
    # The fixture package 0001 reads the recorded generation 7 tables through
    # recorded_registry(); the current Registry places it in generation 8.
    def test_the_p17_root_places_the_fixture_package_in_generation_8(self):
        self.assertEqual(8, package_generation(load_registry().common, SPEC.path))
        self.assertEqual(7, package_generation(recorded_registry().common, SPEC.path))

    def contract(self, task):
        return module._v6_evidence_contract(SPEC, PLAN, (task,), recorded_registry())

    def test_required_nonpass_observation_blocks_acceptance(self):
        for result in ("FAIL", "ERROR", "NOT_RUN", "CANCELLED", "NOT_APPLICABLE"):
            with self.subTest(result=result):
                with self.assertRaisesRegex(
                    module.SpecPackageError, "unresolved required"
                ):
                    self.contract(current_task(result))

    def test_common_envelope_keeps_numeric_evidence_and_actual_acceptance_separate(
        self,
    ):
        from scripts.lib.document_governance.common_document import wrap_document

        spec = dataclasses.replace(
            SPEC,
            body=wrap_document(
                "# Spec\n\n## Acceptance Criteria\n\n"
                "- **AC-0001**: First.\n- **AC-0002**: Second.\n",
                kind="spec",
            ),
        )
        plan = dataclasses.replace(
            PLAN, body=wrap_document("# Plan\n\n" + PLAN.body, kind="plan")
        )
        for result in ("ERROR", "PASS"):
            source = current_task(result)
            wrapped = dataclasses.replace(
                source,
                body=wrap_document("# Task\n\n" + source.body, kind="task"),
            )
            with self.subTest(result=result):
                if result == "ERROR":
                    with self.assertRaisesRegex(
                        module.SpecPackageError, "unresolved required"
                    ):
                        module._v6_evidence_contract(
                            spec, plan, (wrapped,), recorded_registry()
                        )
                else:
                    evidence = module._v6_evidence_contract(
                        spec, plan, (wrapped,), recorded_registry()
                    )
                    self.assertFalse(evidence.unresolved_failures)

    def test_ac_displays_in_plan_evidence_and_decisions_keep_one_semantic_identity(
        self,
    ):
        registry = recorded_registry()
        spec = dataclasses.replace(
            SPEC,
            body="## Acceptance Criteria\n- **AC-0001**: First.\n- **AC-0002**: Second.\n",
        )
        plan = dataclasses.replace(
            PLAN,
            body=PLAN.body.replace("| W1 | 1 |", "| W1 | AC-0001 |").replace(
                "| W2 | 2 |", "| W2 | AC-0002 |"
            ),
        )
        source = current_task("PASS")
        canonical = dataclasses.replace(
            source,
            body=source.body.replace("| 1 | W1 |", "| AC-0001 | W1 |")
            .replace("| 2 | W2 |", "| AC-0002 | W2 |")
            .replace("| 1 | accepted |", "| AC-0001 | accepted |")
            .replace("| 2 | accepted |", "| AC-0002 | accepted |"),
        )
        evidence = module._v6_evidence_contract(spec, plan, (canonical,), registry)
        self.assertEqual({"1", "2"}, evidence.criteria)
        self.assertEqual({"1": "accepted", "2": "accepted"}, evidence.acceptance)
        before = module.SpecPackage(
            pathlib.Path(SPEC.path.parent), "0001", "example", SPEC, PLAN, (source,), ()
        )
        after = dataclasses.replace(before, spec=spec, plan=plan, tasks=(canonical,))
        self.assertEqual(
            module._acceptance_basis(before, source.path, "1", registry),
            module._acceptance_basis(after, canonical.path, "1", registry),
        )
        for invalid in ("AC-0000", "AC-0003", "1, AC-0001"):
            with (
                self.subTest(invalid=invalid),
                self.assertRaises(module.SpecPackageError),
            ):
                module._v6_evidence_contract(
                    spec,
                    dataclasses.replace(
                        plan, body=plan.body.replace("AC-0001", invalid)
                    ),
                    (canonical,),
                    registry,
                )

    def test_optional_observation_does_not_erase_a_valid_acceptance(self):
        self.contract(current_task("ERROR", required="optional"))

    def test_resolution_requires_the_same_check_and_work_unit(self):
        with self.assertRaisesRegex(
            module.SpecPackageError, "same Check or a declared equivalent"
        ):
            self.contract(current_task("ERROR", resolves="Broken"))
        fixed = current_task("ERROR", resolves="Broken")
        fixed = dataclasses.replace(
            fixed,
            body=fixed.body.replace(
                "| Good | 1 | W1 | Unit |", "| Good | 1 | W1 | Integration |"
            ),
        )
        self.assertFalse(self.contract(fixed).unresolved_failures)

    def test_an_equivalent_declared_check_may_resolve_an_earlier_one(self):
        # C07 (D-01, D-02): a later PASS resolves an earlier non-PASS when the
        # Check is the same, or when it is equivalent and declared: same
        # method, same tool at an equal or newer version, the same or an
        # extended command, and the later row names the earlier one in its
        # Input or Location or in the Resolution Links.  Recency alone never
        # makes a different review a resolver.
        def task(earlier, later, later_input="candidate A", links=""):
            fixed = current_task("NOT_RUN", resolves="Broken")
            body = fixed.body.replace(
                "| Broken | 1 | W1 | Integration |", f"| Broken | 1 | W1 | {earlier} |"
            ).replace(
                "| Good | 1 | W1 | Unit | candidate A |",
                f"| Good | 1 | W1 | {later} | {later_input} |",
            )
            if links:
                body += f"\n##### Resolution Links\n\n{links}\n"
            return dataclasses.replace(fixed, body=body)

        review = "method=review; tool=Claude CLI2.1.329; direct context; command=-"
        newer = "method=review; tool=Claude CLI2.1.331; safe/restricted; command=-"
        probe = "method=observation; tool=Codex CLI0.171.0 exec, account; command=codex exec probe"
        probe_new = "method=observation; tool=Codex CLI0.172.0 exec, account; command=codex exec probe creating a file"
        accepted = (
            (review, newer, "patch with the Broken findings", ""),
            (
                probe,
                probe_new,
                "candidate A",
                "Good resolves Broken: same probe guarantee.",
            ),
        )
        for earlier, later, later_input, links in accepted:
            with self.subTest(later=later):
                self.assertFalse(
                    self.contract(
                        task(earlier, later, later_input, links)
                    ).unresolved_failures
                )
        refused = (
            (review, newer, "README wording only", ""),  # undeclared: unrelated review
            (
                review,
                "method=review; tool=Claude CLI2.1.300; command=-",
                "Broken findings",
                "",
            ),
            (
                review,
                "method=review; tool=Codex CLI0.172.0; command=-",
                "Broken findings",
                "",
            ),
            (
                review,
                "method=automated; tool=Claude CLI2.1.331; command=-",
                "Broken findings",
                "",
            ),
            (
                probe,
                "method=observation; tool=Codex CLI0.172.0 exec, account; command=codex",
                "Broken",
                "",
            ),
            (
                probe,
                "method=observation; tool=Codex CLI0.172.0 exec, account; command=codex exec other",
                "Broken",
                "",
            ),
        )
        for earlier, later, later_input, links in refused:
            with self.subTest(refused=later, input=later_input):
                with self.assertRaisesRegex(
                    module.SpecPackageError, "same Check or a declared equivalent"
                ):
                    self.contract(task(earlier, later, later_input, links))

    def test_a_declared_replacement_of_a_removed_procedure_may_resolve(self):
        # When the earlier row's procedure was removed or replaced, a
        # later PASS of the replacement on the same Work Unit and method
        # resolves it only if a Resolution Links sentence says the later row
        # replaces the earlier one and cites the commit that changed the
        # procedure.  Anything less stays a different Check.
        earlier = "method=observation; tool=psql; command=ledger.sql with pg_read_file"
        later = "method=observation; tool=psql; command=catalog check after ledger-password.psql"

        def task(later_check, links):
            fixed = current_task("FAIL", resolves="Broken")
            body = fixed.body.replace(
                "| Broken | 1 | W1 | Integration |", f"| Broken | 1 | W1 | {earlier} |"
            ).replace("| Good | 1 | W1 | Unit |", f"| Good | 1 | W1 | {later_check} |")
            if links:
                body += f"\n##### Resolution Links\n\n{links}\n"
            return dataclasses.replace(fixed, body=body)

        declared = "Good replaces Broken: `cf4887255` removed that procedure."
        self.assertFalse(self.contract(task(later, declared)).unresolved_failures)
        refused = (
            (later, ""),  # nothing declared
            (later, "Good replaces Broken after the procedure changed."),  # no commit
            (later, "Good resolves Broken: `cf4887255` removed that procedure."),
            (later, "Other replaces Broken: `cf4887255` removed that procedure."),
            (later, "Broken replaces Good: `cf4887255` removed that procedure."),
            (  # another method is not a replacement of the same observation
                "method=automated; tool=psql; command=catalog check",
                declared,
            ),
        )
        for later_check, links in refused:
            with self.subTest(check=later_check, links=links):
                with self.assertRaisesRegex(
                    module.SpecPackageError, "same Check or a declared"
                ):
                    self.contract(task(later_check, links))

    def test_replacement_reads_the_method_of_both_check_forms(self):
        self.assertEqual(
            "observation",
            module._check_method("method=observation; tool=psql; command=x"),
        )
        self.assertEqual(
            "observation", module._check_method("observation / `ledger.sql` with x")
        )
        self.assertIsNone(module._check_method("Unit"))

    def test_registry_resolves_meaning_names_every_resolution_path(self):
        # The Registry describes the column the checker enforces: the same
        # Check, a declared equivalent one, or a declared replacement of a
        # removed procedure.
        meaning = recorded_registry().common["table_column_definitions"]["Resolves"][
            "meaning"
        ]
        for phrase in ("same Check", "declared equivalent", "declared replacement"):
            self.assertIn(phrase, meaning)

    def test_acceptance_requires_a_current_owner(self):
        missing = current_task("PASS")
        missing = dataclasses.replace(
            missing, body=missing.body.replace("[Owner](../spec.md)", "-")
        )
        with self.assertRaisesRegex(module.SpecPackageError, "Current Owner"):
            self.contract(missing)

    def test_acceptance_rejects_values_outside_the_registered_domain(self):
        approved = current_task("PASS")
        approved = dataclasses.replace(
            approved, body=approved.body.replace("| 1 | accepted |", "| 1 | approved |")
        )
        with self.assertRaisesRegex(
            module.SpecPackageError, "registered acceptance domain"
        ):
            self.contract(approved)

    def test_failed_observations_cannot_be_deleted_or_downgraded(self):
        registry = recorded_registry()
        before = current_task("ERROR")
        before = dataclasses.replace(
            before, body=before.body.replace("| accepted |", "| pending |")
        )
        package = module.SpecPackage(
            pathlib.Path(SPEC.path.parent), "0001", "example", SPEC, PLAN, (before,), ()
        )
        for changed in (
            before.body.replace(
                "| Broken | 1 | W1 | Integration | candidate A | ERROR | receipt | required | - |\n",
                "",
            ),
            before.body.replace(
                "| ERROR | receipt | required |", "| ERROR | receipt | optional |"
            ),
            before.body.replace("| ERROR | receipt |", "| PASS | receipt |"),
        ):
            with self.subTest(changed=changed):
                after = dataclasses.replace(
                    package, tasks=(dataclasses.replace(before, body=changed),)
                )
                self.assertTrue(
                    module._failed_observation_findings(
                        (package,), (after,), registry, registry
                    )
                )
        resolved = dataclasses.replace(
            before,
            body=before.body.replace(
                "\n\n## Criterion Acceptance",
                "\n| Fixed | 1 | W1 | Integration | candidate A | PASS | receipt | required | Broken |\n\n## Criterion Acceptance",
            ),
        )
        after = dataclasses.replace(package, tasks=(resolved,))
        self.assertEqual(
            (),
            module._failed_observation_findings(
                (package,), (after,), registry, registry
            ),
        )

    def test_legacy_failure_projection_preserves_every_observed_cell(self):
        legacy = task(
            "| Broken | 1 | W1 | Integration | candidate A | FAIL | receipt | Historical failure |\n",
            "| 1 | pending | - | - |\n| 2 | pending | - | - |\n",
        )
        before = module.SpecPackage(
            pathlib.Path(SPEC.path.parent), "0001", "example", SPEC, PLAN, (legacy,), ()
        )
        after = dataclasses.replace(before, tasks=(current_task("FAIL"),))
        self.assertEqual(
            (),
            module._failed_observation_findings(
                (before,), (after,), generation6_registry(), recorded_registry()
            ),
        )

    def test_failed_observation_identity_excludes_only_resolves(self):
        registry = recorded_registry()
        path = pathlib.PurePosixPath(
            "docs/03.specs/0001-example/01.tasks/tsk-0040-x.md"
        )
        corrections = (
            ("Follow-up local boundary gate", "51", "W56", "Full local boundary gate"),
            (
                "Follow-up local inventory gate",
                "52",
                "W57",
                "Full local inventory gate",
            ),
            ("Follow-up local reuse gate", "53", "W58", "Full local reuse gate"),
            (
                "Follow-up local ownership gate",
                "54",
                "W59",
                "Full local ownership gate",
            ),
            ("Follow-up local research gate", "55", "W60", "Full local research gate"),
        )

        def evidence_rows(resolves):
            return "\n".join(
                "| "
                + " | ".join(
                    (
                        name,
                        criterion,
                        work_unit,
                        "Registered full local gate",
                        "Actual Python 3.14.8 controller/children",
                        "FAIL",
                        "localfollowup-ci.json: route exit1",
                        "required",
                        resolves.get(name, old),
                    )
                )
                + " |"
                for name, criterion, work_unit, old in corrections
            )

        header = """## Evidence

| Evidence | Criteria | Work Unit | Check | Input | Result | Location | Required | Resolves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
"""
        source = dataclasses.replace(
            task("", ""),
            path=path,
            body=header + evidence_rows({}) + "\n",
        )
        corrected = dataclasses.replace(
            source,
            body=header + evidence_rows({name: "-" for name, *_ in corrections}) + "\n",
        )
        before = module.SpecPackage(
            path.parent,
            "0001",
            "example",
            SPEC,
            PLAN,
            (source,),
            (),
        )
        after = dataclasses.replace(before, tasks=(corrected,))
        self.assertEqual(
            (),
            module._failed_observation_findings(
                (before,), (after,), registry, registry
            ),
        )

        first_name, *_ = corrections[0]
        first_row = next(
            line
            for line in corrected.body.splitlines()
            if line.startswith(f"| {first_name} |")
        )

        def replace_cell(index, value):
            cells = [cell.strip() for cell in first_row.strip("|").split("|")]
            cells[index] = value
            replacement = "| " + " | ".join(cells) + " |"
            return corrected.body.replace(first_row, replacement, 1)

        invalid = {"deleted": corrected.body.replace(first_row + "\n", "", 1)}
        protected = (
            "changed-evidence",
            "changed-criteria",
            "changed-work-unit",
            "changed-check",
            "changed-input",
            "changed-result",
            "changed-location",
            "changed-required",
        )
        invalid.update(
            {
                name: replace_cell(index, f"different-{index}")
                for index, name in enumerate(protected)
            }
        )
        for case, body in invalid.items():
            with self.subTest(case=case):
                changed = dataclasses.replace(corrected, body=body)
                changed_package = dataclasses.replace(before, tasks=(changed,))
                self.assertTrue(
                    module._failed_observation_findings(
                        (before,), (changed_package,), registry, registry
                    )
                )

    def test_nonpass_row_still_cannot_resolve_an_observation(self):
        invalid = current_task("FAIL")
        invalid = dataclasses.replace(
            invalid,
            body=invalid.body.replace(
                "| FAIL | receipt | required | - |",
                "| FAIL | receipt | required | Historical failure |",
                1,
            ),
        )
        with self.assertRaisesRegex(module.SpecPackageError, "only a PASS row"):
            self.contract(invalid)

    def test_multi_item_task_round_trips_through_a_committed_base(self):
        text = """---
title: "Items"
version: "0.1.0"
type: "sdlc/task"
owner: "@owner"
updated: "2026-10-15"
artifact_id: "SPEC-0001-TSK-0001"
parent_ids:
- "SPEC-0001-PLAN-0001"
---

# Items

## Work Log

### Execution Items

| Item | Work Unit | Scope | Owner | Status | Blocker |
| --- | --- | --- | --- | --- | --- |
| A | W1 | First | @owner | draft | - |
| B | W2 | Second | @owner | ready | - |
"""
        registry = recorded_registry()
        document = module._snapshot_document(
            SPEC.path.parent / "tasks/tsk-0001-items.md", text, registry=registry
        )
        self.assertEqual("ready", document.status)
        self.assertEqual(text, document.source_text)
        legacy = dataclasses.replace(
            registry, common={**registry.common, "lifecycle_generation": 5}
        )
        for invalid_text, profile, source_registry in (
            (text, "task", legacy),
            (
                text.replace("| B | W2 | Second | @owner | ready | - |\n", ""),
                "task",
                registry,
            ),
            (text.replace("SPEC-0001-TSK-0001", "SPEC-0001"), "spec", registry),
        ):
            path = (
                SPEC.path
                if profile == "spec"
                else SPEC.path.parent / "tasks/tsk-0001-items.md"
            )
            with self.subTest(
                profile=profile,
                generation=source_registry.common["lifecycle_generation"],
            ):
                with self.assertRaises(module.SpecPackageError):
                    module._snapshot_document(
                        path, invalid_text, registry=source_registry
                    )
        repository = pathlib.Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(root), *args],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip()

            git("init", "-q")
            git("config", "core.hooksPath", "")
            git("config", "user.name", "Snapshot Fixture")
            git("config", "user.email", "fixture@example.invalid")
            for relative in (
                "docs/99.templates/registry.json",
                "docs/99.templates/01.contracts/document-profile.schema.json",
            ):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((repository / relative).read_bytes())
            # The committed base records package 0001 in generation 7.
            target = root / "docs/99.templates/registry.json"
            target.write_text(
                json.dumps(recorded_registry_document(json.loads(target.read_text())))
            )
            task_path = root / SPEC.path.parent / "tasks/tsk-0001-items.md"
            task_path.parent.mkdir(parents=True)
            task_path.write_text(text)
            (root / SPEC.path).write_text(
                '---\nartifact_id: "SPEC-0001"\nstatus: "approved"\nparent_ids: []\n---\n\n# Spec\n'
            )
            git("add", ".")
            git("commit", "-qm", "multi-item source")
            packages = module._load_base_spec_packages(root, base_ref="HEAD")
            self.assertEqual("ready", packages[0].tasks[0].status)
            self.assertEqual(text, packages[0].tasks[0].source_text)

    def test_legacy_tables_allow_prose_correction_but_no_new_decision(self):
        original = task(PASS_BOTH, ACCEPT_BOTH)
        corrected = dataclasses.replace(
            original, body=original.body + "\nCurrent source handoff.\n"
        )
        admitted = module._bind_legacy_task_tables(
            corrected, original, generation6_registry()
        )
        self.contract(admitted)
        altered = dataclasses.replace(
            corrected, body=corrected.body.replace("| One | 1", "| Invented | 1")
        )
        for candidate, source in ((altered, original), (corrected, None)):
            with self.subTest(source=source is None):
                with self.assertRaisesRegex(module.SpecPackageError, "must match"):
                    module._bind_legacy_task_tables(
                        candidate, source, generation6_registry()
                    )

    def test_generation_source_exists_before_any_main_merge(self):
        repository = pathlib.Path(__file__).resolve().parents[3]
        registry_path = pathlib.Path("docs/99.templates/registry.json")
        schema_path = pathlib.Path(
            "docs/99.templates/01.contracts/document-profile.schema.json"
        )
        current = json.loads((repository / registry_path).read_text())
        earlier = json.loads(json.dumps(current))
        legacy = generation6_registry()
        for key in (
            "contract_id",
            "lifecycle_generation",
            "evidence_columns",
            "criterion_acceptance_columns",
            "result_domain",
        ):
            earlier["common"][key] = legacy.common[key]
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(root), *args],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip()

            git("init", "-q")
            git("config", "core.hooksPath", "")
            git("config", "user.name", "Contract Fixture")
            git("config", "user.email", "fixture@example.invalid")
            for relative in (registry_path, schema_path):
                (root / relative).parent.mkdir(parents=True, exist_ok=True)
            (root / schema_path).write_text((repository / schema_path).read_text())
            (root / registry_path).write_text(json.dumps(earlier))
            legacy_task = task(
                "| Broken | 1 | W1 | Integration | candidate A | FAIL | receipt | - |\n",
                PENDING_BOTH,
            )
            for document in (SPEC, PLAN, legacy_task):
                target = root / document.path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(
                    "---\n"
                    + f"artifact_id: {document.artifact_id}\nstatus: {document.status}\n"
                    + f"parent_ids: {json.dumps(document.parent_ids)}\n---\n\n"
                    + document.body
                )
            git("add", ".")
            git("commit", "-qm", "source generation")
            source = git("rev-parse", "HEAD")
            self.assertEqual(source, module.previous_generation_revision(root, 7))
            (root / registry_path).write_text(json.dumps(current))
            git("add", ".")
            git("commit", "-qm", "local amendment")
            self.assertEqual(source, module.previous_generation_revision(root, 7))
            self.assertEqual("", git("rev-list", "--merges", "HEAD"))
            snapshots = module._load_base_spec_packages(root, base_ref="HEAD")
            context = module.HistoricalSpecSnapshotContext()
            with mock.patch.object(
                module, "_bounded_git", wraps=module._bounded_git
            ) as read:
                bound = module._bind_legacy_evidence(snapshots, root, context)
                repeated = module._bind_legacy_evidence(snapshots, root, context)
            self.assertEqual(bound, repeated)
            self.assertEqual(
                1,
                sum(
                    call.args[1:3] == ("rev-list", "--first-parent")
                    for call in read.call_args_list
                ),
            )
            self.assertIn(
                mock.call(
                    root,
                    "rev-list",
                    "--first-parent",
                    f"--max-count={module.MAX_TOTAL_ENTRIES}",
                    git("rev-parse", "HEAD"),
                    byte_limit=module.MAX_TOTAL_ENTRIES * 65,
                ),
                read.call_args_list,
            )
            self.assertEqual(
                6, bound[0].tasks[0].evidence_registry.common["lifecycle_generation"]
            )
            self.assertEqual(
                (),
                module._failed_observation_findings(
                    bound, bound, recorded_registry(), recorded_registry()
                ),
            )
            (root / registry_path).write_text(json.dumps(earlier))
            git("add", ".")
            git("commit", "-qm", "different predecessor")
            self.assertEqual(
                git("rev-parse", "HEAD"),
                module.previous_generation_revision(root, 7, context=context),
            )

    def test_generation_search_retries_an_invalid_ancestor(self):
        root = pathlib.Path(".")
        source = "a" * 40
        context = module.HistoricalSpecSnapshotContext()
        with (
            mock.patch.object(
                module, "_bounded_git", return_value=source.encode()
            ) as read,
            mock.patch.object(
                module,
                "load_registry_document_at_revision",
                return_value={"common": {"lifecycle_generation": 6}},
            ),
            mock.patch.object(
                module,
                "_validate_source_registry",
                side_effect=(module.SpecPackageError("invalid Registry"), None),
            ),
        ):
            with self.assertRaisesRegex(module.SpecPackageError, "invalid Registry"):
                module.previous_generation_revision(root, 7, context=context)
            self.assertEqual(
                source, module.previous_generation_revision(root, 7, context=context)
            )
        self.assertEqual(
            2, sum(call.args[1] == "rev-list" for call in read.call_args_list)
        )


if __name__ == "__main__":
    unittest.main()
