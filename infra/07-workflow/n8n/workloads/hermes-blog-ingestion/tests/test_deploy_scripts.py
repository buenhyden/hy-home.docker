"""The operator scripts stay site-neutral and feed the unit what it reads."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WORKLOAD = Path(__file__).resolve().parents[1]
DEPLOY = WORKLOAD / "deploy"
SCRIPTS = ("install-attester.sh", "update-hermes-plugin.sh", "update-cron-prompts.sh")


class DeployScriptTests(unittest.TestCase):
    def test_scripts_parse(self):
        for name in SCRIPTS:
            result = subprocess.run(
                ["bash", "-n", str(DEPLOY / name)], capture_output=True, check=False
            )
            self.assertEqual(0, result.returncode, (name, result.stderr))

    def test_scripts_carry_no_site_values(self):
        for name in SCRIPTS:
            text = (DEPLOY / name).read_text()
            self.assertNotIn("/home/", text, name)
            self.assertIsNone(re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", text), name)
            self.assertNotIn("hy.home.arpa", text, name)

    def test_environment_file_holds_what_the_attester_reads(self):
        unit = (DEPLOY / "hermes-attester.service").read_text()
        install = (DEPLOY / "install-attester.sh").read_text()
        fetch = (WORKLOAD / "publisher/source_fetch.py").read_text()
        (printf,) = re.findall(
            r'printf .([^\n]*?). "\$SITE".*?"\$STAGE/environment"\n', install, re.S
        )
        written = set(re.findall(r"([A-Z_]+)=", printf))
        read = set(re.findall(r"\$\{([A-Z_]+)\}", unit))
        read |= set(re.findall(r'os\.environ\.get\("([A-Z_]+)"', fetch))
        self.assertEqual(read, written)
        self.assertIn("EnvironmentFile=/etc/hermes-attester/environment", unit)
        self.assertIn("/etc/hermes-attester/environment\n", install)

    def test_failed_install_stops_the_timer(self):
        install = (DEPLOY / "install-attester.sh").read_text()
        failure = install.split("else", 1)[1]
        self.assertIn("systemctl disable --now hermes-attester.timer", failure)


class AttesterReleasePinTests(unittest.TestCase):
    """The installer runs only the pinned release of hermes-producer-plugin."""

    def setUp(self):
        self.install = (DEPLOY / "install-attester.sh").read_text()
        (self.fetch,) = re.findall(
            r"^fetch_release\(\) \{\n.*?^\}\n", self.install, re.M | re.S
        )
        self.commit = "0" * 39 + "1"
        self.archive = subprocess.run(
            ["git", "archive", "--format=tar", "HEAD", "--", "deploy"],
            cwd=WORKLOAD,
            capture_output=True,
            check=True,
        ).stdout
        self.head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=WORKLOAD, text=True
        ).strip()

    def run_fetch(self, commit, digest, download="cat {source}"):
        """Run the script's own function with a stand-in for the download."""
        with tempfile.TemporaryDirectory() as directory:
            source, target = Path(directory) / "source", Path(directory) / "target"
            source.write_bytes(self.archive)
            result = subprocess.run(
                [
                    "bash",
                    "-c",
                    f"set -euo pipefail\nas_user() {{ {download.format(source=source)}; }}\n"
                    f"TAG=v0 COMMIT={commit} SHA256={digest}\n"
                    f"{self.fetch}fetch_release {target}\n",
                ],
                capture_output=True,
                check=False,
                text=True,
            )
            return result, target.exists()

    def test_exact_release_is_accepted(self):
        digest = hashlib.sha256(self.archive).hexdigest()
        result, kept = self.run_fetch(self.head, digest)
        self.assertEqual((0, True), (result.returncode, kept), result.stderr)

    def test_other_bytes_or_another_commit_are_refused(self):
        digest = hashlib.sha256(self.archive).hexdigest()
        for name, commit, pinned in (
            ("bytes", self.head, "0" * 64),
            ("commit", self.commit, digest),
        ):
            with self.subTest(name):
                result, kept = self.run_fetch(commit, pinned)
                self.assertNotEqual(0, result.returncode)
                self.assertFalse(kept, "a refused archive must not stay")

    def test_failed_download_is_refused_even_with_the_right_bytes(self):
        digest = hashlib.sha256(self.archive).hexdigest()
        result, kept = self.run_fetch(self.head, digest, "cat {source}; return 22")
        self.assertNotEqual(0, result.returncode)
        self.assertFalse(kept)

    def test_root_writes_the_download_and_curl_reads_no_user_config(self):
        self.assertIn("as_user curl -q ", self.fetch)
        self.assertIn('| cat > "$1"', self.fetch)

    def test_units_cannot_replace_the_verified_installer(self):
        self.assertEqual(
            {"deploy/hermes-attester.service", "deploy/hermes-attester.timer"},
            set(re.findall(r'"\$WL/([^"]+)"', self.install)),
        )
        self.assertIn('tar -xf - -C "$STAGE/units" "${UNIT_FILES[@]}"', self.install)

    def test_release_is_linked_after_the_last_step_that_can_fail(self):
        order = [
            self.install.index(step)
            for step in (
                '"$STAGE/environment" /etc/hermes-attester/environment',
                "\nsystemctl daemon-reload",
                "\nln -sfn",
                "\nif systemctl start hermes-attester.service",
            )
        ]
        self.assertEqual(sorted(order), order)

    def test_pin_is_complete_and_checked_before_root_runs_it(self):
        self.assertRegex(self.install, r"(?m)^TAG=v\d+\.\d+\.\d+$")
        self.assertRegex(self.install, r"(?m)^COMMIT=[0-9a-f]{40}$")
        self.assertRegex(self.install, r"(?m)^SHA256=[0-9a-f]{64}$")
        body = self.install.replace(self.fetch, "")
        order = [
            body.index("fetch_release "),
            body.index('tar -xf "$TAR"'),
            body.index('install.py" --role attester'),
        ]
        self.assertEqual(sorted(order), order)

    def test_program_code_of_this_repository_is_not_installed(self):
        self.assertNotIn("$WL/install.py", self.install)
        for path in re.findall(r"archive --format=tar .*?(?=\|)", self.install, re.S):
            self.assertNotRegex(path, r'-- "\$WL"\s')


class CronPromptTests(unittest.TestCase):
    """The tracked prompt asks for exactly what the plugin accepts."""

    def setUp(self):
        sys.path.insert(0, str(WORKLOAD / "hermes-plugin"))
        import tools  # type: ignore

        self.tools = tools
        self.prompt = (DEPLOY / "research-submission-prompt.txt").read_text()

    def test_prompt_names_the_fields_the_tool_sets_and_accepts(self):
        parameters = self.tools.SUBMIT_RESEARCH_REPORT_SCHEMA["parameters"]
        self.assertIn(
            "with payload and report_path; source_receipts is optional", self.prompt
        )
        self.assertIn("pairs each item with its collected page by item_id", self.prompt)
        self.assertEqual(
            set(parameters["properties"]),
            {"payload", "source_receipts", "report_path"},
        )
        self.assertNotIn("report_markdown", self.prompt)
        # 2026-11-29 DevOps: the retry passed the stored report.report_path from
        # the result and was refused; the retry must reuse the first call's path.
        self.assertIn(
            "with the report_path you passed in the first call, never "
            "report.report_path from the result",
            self.prompt,
        )
        self.assertIn('payload has schema_version "1.0" and items', self.prompt)
        self.assertIn("exactly item_id and source_url", self.prompt)
        for trusted in (
            "identity",
            "timestamps",
            "source text",
            "source digest",
            "idempotency key",
        ):
            self.assertIn(trusted, self.prompt)
        item = re.search(r"Each item has exactly (.*?)\.", self.prompt)[1]
        self.assertEqual(
            self.tools._ITEM_FIELDS, set(re.findall(r"[a-z_]+", item)) - {"and"}
        )

    def sentences(self):
        return [x.strip() for x in re.split(r"(?<=[.;:])\s+", self.prompt)]

    def test_prompt_finalizes_the_report_before_one_submission_and_sending(self):
        self.assertTrue(self.prompt.startswith("DIRECT RESEARCH SUBMISSION"))
        self.assertEqual(self.prompt.count("DIRECT RESEARCH SUBMISSION"), 1)
        order = [
            self.prompt.index(step)
            for step in ("Step 1. Write the complete report", "Step 2.", "Step 3.")
        ]
        order.append(self.prompt.index("Step 4."))
        self.assertEqual(order, sorted(order))
        self.assertIn("call submit_research_report once", self.prompt)
        self.assertIn("Do not send the email or Telegram before step 3", self.prompt)
        for path in ("email_path", "telegram_path", "report_sha256"):
            self.assertIn(path, self.prompt)
        self.assertIn("never resend an email", self.prompt)
        self.assertIn(
            "record the email, Telegram and Gateway results separately", self.prompt
        )
        self.assertIn("mktemp -d", self.prompt)
        self.assertIn("report BLOCKED instead of shortening it", self.prompt)
        (fallback,) = [x for x in self.sentences() if "not preserved" in x]
        self.assertIn("If that is still BLOCKED", fallback)
        self.assertIn("call it with items []:", self.prompt)
        self.assertNotIn("source_receipts []", self.prompt)
        self.assertIn("only the Gateway submission is skipped", self.prompt)
        self.assertIn(
            "Then update the report file so it names each kept item's final "
            "source_url exactly as returned",
            self.prompt,
        )
        self.assertIn(
            "The tool leaves out each item its page does not back and names it in "
            "dropped_items: never call again for those items. One exception: error "
            "source_quality means no item is backed, and its failed_items say why; "
            "call submit_research_report once more, items [], with the report_path "
            "you passed in the first call, never report.report_path from the result, "
            "leaving the file unchanged. Send the email and Telegram "
            "only after that call, and "
            "never call submit_research_report again after it.",
            self.prompt,
        )
        self.assertIn("exactly the text of telegram_path", self.prompt)
        self.assertIn("call submit_research_report once more", self.prompt)
        self.assertNotIn("do not call submit", self.prompt)
        self.assertNotIn("does not keep the full report", self.prompt)

    def test_prompt_writes_the_report_to_a_private_file(self):
        self.assertTrue(
            self.prompt.startswith(
                "DIRECT RESEARCH SUBMISSION (additional, contract v3):"
            )
        )
        self.assertIn(
            "into a new file such as report.md inside a directory you create with "
            "mktemp -d for this run",
            self.prompt,
        )
        self.assertIn("never a draft, outline, summary, pointer", self.prompt)
        self.assertIn("names each item's source URL", self.prompt)
        self.assertIn("at least 800 characters", self.prompt)
        self.assertIn(
            "report_path is the absolute path of the report file from step 1",
            self.prompt,
        )
        (blocked,) = [x for x in self.sentences() if x.startswith("A BLOCKED result")]
        for reason in ("too short", "missing an item's source URL", "mktemp -d"):
            self.assertIn(reason, blocked)
        self.assertIn(
            "fix the report file and call submit_research_report once more", self.prompt
        )

    def test_prompt_sends_the_stored_report_on_a_conflict(self):
        self.assertIn(
            "Otherwise, whenever a result carries report paths, including ok false with "
            "report_conflict, send those stored files unchanged and never submit "
            "again for this run.",
            self.prompt,
        )

    def test_prompt_never_uses_the_shared_scratch_file_or_disables_the_verifier(self):
        for sentence in self.sentences():
            if "email_body.html" in sentence:
                self.assertTrue(sentence.startswith("Never write"), sentence)
            if re.search(r"\bdisabl", sentence, re.IGNORECASE):
                self.assertTrue(sentence.startswith("Never ask to disable"), sentence)
        self.assertNotIn(
            "/scratch/",
            self.prompt.replace("~/.hermes/cache/scratch/email_body.html", ""),
        )

    def test_prompt_carries_the_owner_item_rules(self):
        # H, D-03, G-02 and G-03 as producer prompt text.
        for rule in (
            "never item-1, D6 or G7",  # H: semantic stable ids
            "One item per article, event or change",
            "product and version, CVE or GHSA, or final URL",  # H/G-01: dedupe
            "an earlier day's report",
            "a real new version, event or official correction is an update",
            "Never delete or rewrite earlier reports, acknowledgements or item ids",
            "A name you coined",  # H: titles
            "never merge several release-note changes into one item",
            "stitch separate sentences",  # H: quotes
            "a relative time is never the source time",
            "Keep the page's publish date apart from the fetch date",  # H, D-04
            "list, portal, changelog index, release list",  # D-03, G-02
            "unless the specific version or paragraph is identified",
            "Do not add scope, field, country, industry or stack fields",  # G-03
            "claim no automatic classification",
        ):
            self.assertIn(rule, self.prompt)

    def test_script_reads_the_plugin_job_list(self):
        script = (DEPLOY / "update-cron-prompts.sh").read_text()
        (expr,) = re.findall(r"sed -n '([^']*)'", script)
        source = (WORKLOAD / "hermes-plugin/tools.py").read_text()
        out = subprocess.run(
            ["sed", "-n", expr],
            input=source,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(set(self.tools._ALLOWED_JOBS), set(out.stdout.split()))


class CronPromptScriptRunTests(unittest.TestCase):
    """Run update-cron-prompts.sh against a throwaway repo, HOME and hermes."""

    JOBS = ("6eabd835f969", "25674fbc0bf3", "8d0925bc571d")

    def run_script(self, prompts):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        repo, home, bin_dir = tmp / "repo", tmp / "home", tmp / "bin"
        wl = repo / "infra/07-workflow/n8n/workloads/hermes-blog-ingestion"
        for rel in (
            "deploy/update-cron-prompts.sh",
            "deploy/research-submission-prompt.txt",
            "hermes-plugin/tools.py",
        ):
            (wl / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(WORKLOAD / rel, wl / rel)

        def git(*a):
            return subprocess.run(
                ["git", "-C", str(repo), *a], check=True, capture_output=True
            )

        git("init", "-q", "-b", "main")
        git(
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "commit",
            "-qm",
            "x",
            "--allow-empty",
        )
        git("add", ".")
        git(
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "commit",
            "-qm",
            "y",
        )
        git("remote", "add", "origin", str(repo))
        (home / ".hermes/cron").mkdir(parents=True)
        jobs = home / ".hermes/cron/jobs.json"
        jobs.write_text(
            json.dumps({"jobs": [{"id": i, "prompt": p} for i, p in prompts.items()]})
        )
        bin_dir.mkdir()
        log = tmp / "edits.jsonl"
        (bin_dir / "hermes").write_text(
            "#!/usr/bin/env python3\nimport json, sys\n"
            f"open({str(log)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
        )
        (bin_dir / "hermes").chmod(0o755)
        env = {
            **os.environ,
            "HOME": str(home),
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
        }
        result = subprocess.run(
            ["bash", str(wl / "deploy/update-cron-prompts.sh")],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        edits = (
            [json.loads(x) for x in log.read_text().splitlines()]
            if log.exists()
            else []
        )
        return result, edits

    def test_paragraph_is_replaced_and_the_job_text_before_it_kept(self):
        prompts = {
            i: f"Job {i} work.\n\n\nDIRECT RESEARCH SUBMISSION old text"
            for i in self.JOBS
        }
        result, edits = self.run_script(prompts)
        self.assertEqual(0, result.returncode, result.stderr)
        block = (DEPLOY / "research-submission-prompt.txt").read_text().rstrip("\n")
        self.assertEqual(
            {i: f"Job {i} work.\n\n\n{block}" for i in self.JOBS},
            {
                e[2]: e[4]
                for e in edits
                if e[:2] == ["cron", "edit"] and e[3] == "--prompt"
            },
        )

    def test_rerun_with_the_current_block_edits_nothing(self):
        block = (DEPLOY / "research-submission-prompt.txt").read_text().rstrip("\n")
        prompts = {i: f"Job {i} work.\n\n{block}" for i in self.JOBS}
        result, edits = self.run_script(prompts)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([], edits)
        self.assertEqual(3, result.stdout.count(" unchanged"))

    def test_a_repeated_marker_stops_naming_the_job_and_count(self):
        prompts = {i: "work.\n\nDIRECT RESEARCH SUBMISSION old" for i in self.JOBS}
        prompts[self.JOBS[1]] = (
            "work that mentions DIRECT RESEARCH SUBMISSION early.\n\n"
            "DIRECT RESEARCH SUBMISSION old"
        )
        result, edits = self.run_script(prompts)
        self.assertNotEqual(0, result.returncode)
        self.assertEqual([], edits)
        self.assertIn(
            f"{self.JOBS[1]}: 2 DIRECT RESEARCH SUBMISSION markers, expected exactly 1",
            result.stderr,
        )

    def test_a_job_still_using_the_shared_scratch_file_stops_before_any_edit(self):
        prompts = {i: "work.\n\nDIRECT RESEARCH SUBMISSION old" for i in self.JOBS}
        prompts[self.JOBS[0]] = (
            "8. Write the email to ~/.hermes/cache/scratch/email_body.html.\n\n"
            "DIRECT RESEARCH SUBMISSION old"
        )
        result, edits = self.run_script(prompts)
        self.assertNotEqual(0, result.returncode)
        self.assertEqual([], edits)
        self.assertIn(
            f"{self.JOBS[0]}: job text before DIRECT RESEARCH SUBMISSION still uses "
            "email_body.html",
            result.stderr,
        )

    def test_a_job_without_the_paragraph_stops_before_any_edit(self):
        prompts = {i: "work.\n\nDIRECT RESEARCH SUBMISSION old" for i in self.JOBS}
        prompts[self.JOBS[2]] = "work without the paragraph"
        result, edits = self.run_script(prompts)
        self.assertNotEqual(0, result.returncode)
        self.assertEqual([], edits)
        self.assertIn("backup:", result.stdout)
        self.assertIn(
            f"{self.JOBS[2]}: 0 DIRECT RESEARCH SUBMISSION markers", result.stderr
        )


if __name__ == "__main__":
    unittest.main()
