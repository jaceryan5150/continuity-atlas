"""Exercise project creation and isolation through independent CLI processes."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.projects = self.root / ".state" / "projects"
        source = Path(__file__).resolve().parents[1]
        for path in [*source.glob("*.py"), source / "lanes.json"]:
            shutil.copyfile(path, self.root / path.name)
        for folder in ("archive", "web", "case"):
            shutil.copytree(source / folder, self.root / folder)

    def cli(self, *args, reject=False):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", *args], cwd=self.root, input="",
            capture_output=True, encoding="utf-8", timeout=8,
        )
        if reject:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def create(self, project, *lanes, reject=False):
        self.cli("start.py", "--init", project, "--lanes", *lanes, reject=reject)

    def console(self, project, *args, reject=False):
        prefix = ("--project", project) if project is not None else ()
        output = self.cli("console.py", *prefix, *args, reject=reject)
        if not reject:
            return json.loads(output)

    def test_restart_reply_and_resolution_preserve_the_original_project(self):
        lanes = ["delivery", "discovery", "review"]
        self.create("studio", *lanes)
        manifest = self.projects / "studio" / "lanes.json"
        self.assertEqual(json.loads(manifest.read_text(encoding="utf-8")), lanes)
        opened = self.console("studio", "delivery", "ask", "discovery", "What happened?")
        self.assertEqual(opened["threads"][0]["thread"], 1)
        self.create("studio", "new", "lanes", reject=True)
        self.assertEqual(json.loads(manifest.read_text(encoding="utf-8")), lanes)
        self.assertEqual(self.console("studio", "discovery", "inbox")["threads"], opened["threads"])
        self.assertEqual(self.console("studio", "review", "history")["threads"], [])
        reply = self.console("studio", "discovery", "--agent", "fin", "reply", "1", "Done")
        self.assertEqual(reply["identity"], "discovery/agent:fin")
        self.assertEqual(self.console("studio", "delivery", "history")["threads"], reply["threads"])
        self.console("studio", "delivery", "resolve", "1", "Recorded.")
        thread = self.console("studio", "discovery", "history", "1")["threads"][0]
        self.assertEqual(thread["status"], "resolved")
        self.assertEqual([e["kind"] for e in thread["events"]], ["ask", "reply", "resolve"])
        self.assertEqual(thread["events"][1]["identity"], reply["identity"])
        self.assertEqual(thread["events"][1]["body"], "Done")

    def test_worker_posts_measured_evidence_without_closing_a_thread(self):
        self.create("studio", "delivery", "discovery")
        self.console("studio", "delivery", "ask", "discovery", "Are the files equivalent?")
        worker = ("verify.py", "--project", "studio", "discovery", "1", "--step")
        self.cli(*worker, "1", reject=True)
        self.cli(*worker, "2")
        self.cli(*worker, "3")
        thread, = self.console("studio", "delivery", "inbox")["threads"]
        _, first, second = thread["events"]
        self.assertEqual(first["identity"], "discovery/agent:verifier")
        self.assertIn("Missing A04. Repeated A02. Changed A05", first["body"])
        self.assertIn("Reconciliation accepted. Catalogue release pending", second["body"])
        self.assertEqual([first["refs"][0], second["refs"][0]], ["e09", "e12"])
        self.assertEqual(first["refs"][1], second["refs"][1])
        self.assertNotEqual(first["refs"][2], second["refs"][2])
        self.console("studio", "delivery", "resolve", "1", "Await the remaining tests.")
        self.cli(*worker, "3", reject=True)

    def test_unsafe_names_duplicates_and_missing_projects_are_refused(self):
        for name, lanes in [
            ("../outside", ["one", "two"]), ("bad/name", ["one", "two"]),
            ("empty", []), ("single", ["one"]), ("repeat", ["one", "one"]),
            ("unsafe", ["one", "../two"]), ("spaces", ["one", "two words"]),
        ]:
            with self.subTest(name=name):
                self.create(name, *lanes, reject=True)
        self.console("missing", "operations", "history", reject=True)
        self.console("../outside", "operations", "history", reject=True)
        self.assertEqual(list((self.root / ".state").rglob("lanes.json")), [])
        self.assertFalse((self.projects / "missing").exists())

    def test_matching_names_do_not_share_threads_with_other_projects_or_the_exercise(self):
        for project in ("studio", "annex"):
            self.create(project, "operations", "investigation")
        cases = [(None, "Exercise?"), ("studio", "Studio?"), ("annex", "Annex?")]
        for project, question in cases:
            self.assertEqual(self.console(project, "operations", "history")["threads"], [])
            self.console(project, "operations", "ask", "investigation", question)
        for project, question in cases:
            threads = self.console(project, "investigation", "history")["threads"]
            self.assertEqual([t["events"][0]["body"] for t in threads], [question])
        self.console("studio", "migration", "history", reject=True)
        self.console("studio", "operations", "ask", "migration", "Unknown lane?", reject=True)

    def test_investigation_label_does_not_enable_the_exercise_archive(self):
        question = "Who can approve a retry?"
        first = self.console(None, "investigation", "lookup", question)["evidence"]
        self.assertEqual(first["status"], "Open question")
        self.create("studio", "delivery", "investigation")
        self.console("studio", "delivery", "ask", "investigation", question)
        for command in [("lookup", question), ("admit",), ("packet", "1"), ("check", "1")]:
            with self.subTest(command=command):
                self.console("studio", "investigation", *command, reject=True)
        events = self.console("studio", "delivery", "history")["threads"][0]["events"]
        self.assertEqual([e["kind"] for e in events], ["ask"])
        later = self.console(None, "investigation", "lookup", question)["evidence"]
        self.assertEqual(later["status"], "Open question")
        self.assertEqual(later["record"], first["record"] + 1)
