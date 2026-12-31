"""Each call is a new process, sharing only this test's local database."""
from contextlib import closing, redirect_stdout
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path


class ConsoleTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        source = Path(__file__).resolve().parents[1]
        for name in ("console.py", "projects.py", "research.py", "desk.py", "atlas.py"):
            shutil.copyfile(source / name, self.root / name)
        shutil.copytree(source / "archive", self.root / "archive")

    def cli(self, *args, keyboard=None, code=0):
        result = subprocess.run([sys.executable, "-X", "utf8", "console.py", *args], cwd=self.root,
                                input=keyboard or "", capture_output=True, text=True, encoding="utf-8", timeout=8)
        self.assertEqual(result.returncode, code, result.stderr)
        if keyboard is not None:
            return result.stdout
        return json.loads(result.stderr if code else result.stdout)

    def test_exchange_survives_restart(self):
        opened = self.cli("operations", "ask", "investigation", "Safe?", "--ref", "e09")
        self.assertEqual(opened["identity"], "operations/operator")
        self.assertEqual(opened["threads"], self.cli("investigation", "inbox")["threads"])
        self.assertEqual(opened["threads"][0]["status"], "open")
        answer = self.cli("investigation", "--agent", "iris", "reply", "1", "Hold.",
                          "--ref", "R-03", "--ref", "e10")
        self.assertEqual(answer["identity"], "investigation/agent:iris")
        self.cli("operations", "resolve", "1", "Decision recorded.")
        self.assertFalse(self.cli("operations", "inbox")["threads"])
        history = self.cli("investigation", "history", "1")["threads"][0]
        self.assertEqual(history["status"], "resolved")
        events = history["events"]
        self.assertEqual([e["kind"] for e in events], ["ask", "reply", "resolve"])
        self.assertEqual(events[1]["destination"], "operations")
        self.assertEqual(events[1]["agent"], "iris")
        self.assertEqual(events[1]["identity"], answer["identity"])
        self.assertEqual(events[1]["refs"], ["R-03", "e10"])
        self.assertEqual(datetime.fromisoformat(events[1]["at"]).utcoffset(), timedelta(0))
        self.cli("investigation", "reply", "1", "Late.", code=1)

    def test_lane_boundaries_and_resolution(self):
        self.cli("migration", "ask", "migration", "Loop?", code=1)
        self.cli("migration", "ask", "investigation", "a" * 301, code=1)
        self.cli("migration", "--agent", "iris", "ask", "operations", "Recovered?")
        self.assertFalse(self.cli("investigation", "history")["threads"])
        self.cli("investigation", "reply", "1", "Wrong lane.", code=1)
        self.cli("operations", "resolve", "1", "Wrong operator.", code=1)
        self.cli("migration", "--agent", "iris", "resolve", "1", "Too soon.", code=1)
        self.cli("migration", "resolve", "1", "Checked.")
        self.cli("migration", "resolve", "1", "Again.", code=1)

    def test_research_is_scoped_and_follows_the_question_across_sessions(self):
        query = "Who can approve a retry?"
        self.cli("operations", "lookup", query, code=1)
        first = self.cli("investigation", "--agent", "iris", "lookup", query)["evidence"]
        self.assertEqual(first["status"], "Open question")
        self.assertEqual(first["actor"], "investigation/agent:iris")
        self.cli("investigation", "--agent", "iris", "admit", code=1)
        self.cli("investigation", "admit")
        current = self.cli("investigation", "lookup", query)["evidence"]
        self.assertEqual(current["status"], "Supported")
        self.assertEqual(self.cli("investigation", "packet", "1")["evidence"], first)
        self.cli("migration", "packet", "1", code=1)

    def test_pane_keyboard_reaches_the_same_conversation(self):
        import console
        screen = io.StringIO()
        keyboard = io.StringIO('ask investigation "Can you cover?"\nhistory\nquit\n')
        with closing(console.connect(self.root / "pane.sqlite3")) as db, redirect_stdout(screen):
            console.interact(db, "migration", None, keyboard=keyboard)
            message = console.timeline(db, "investigation")[0]["events"][0]
        self.assertIn("migration/operator >", screen.getvalue())
        self.assertEqual(message["body"], "Can you cover?")

    def test_prompt_and_literal_messages(self):
        screen = self.cli("operations", keyboard='ask migration "Check $(touch unexpected)"\nquit\n')
        self.assertIn("operations/operator >", screen)
        screen = self.cli("migration", "--agent", "iris", keyboard='reply 1 "Seen."\nquit\n')
        self.assertIn("Check $(touch unexpected)", screen)
        self.assertIn("migration/agent:iris -> operations", screen)
        self.assertFalse((self.root / "unexpected").exists())
        self.cli("operations", "--agent", "x/operator", "inbox", code=1)
        self.cli("operations", "ask", "migration", "\x1b[2J", code=1)
        self.cli("operations", "ask", "migration", "test", "--ref", "../file", code=1)
