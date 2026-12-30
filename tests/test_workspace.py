"""Browser and terminal handoffs share a local state directory."""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import console
from desk import recall
from workspace import dispatch


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.database = Path(temp.name) / "shift" / "desk.sqlite3"

    def act(self, lane, action, **fields):
        return dispatch(self.database, {"lane": lane, "action": action, **fields})

    def test_operator_history_shared_with_console(self):
        opened = self.act("migration", "ask", destination="operations", body="Is intake back?")
        self.assertEqual(opened["identity"], "migration/operator")
        number = opened["threads"][0]["thread"]
        self.assertEqual(self.act("investigation", "history")["threads"], [])
        with self.assertRaises(ValueError):
            self.act("investigation", "reply", thread=number, body="Wrong lane.")
        with self.assertRaises(ValueError):
            self.act("operations", "resolve", thread=number, body="Wrong operator.")

        self.act("operations", "reply", thread=number, body="Intake is serving new observations.")
        resolved = self.act("migration", "resolve", thread=number, body="Logged.")
        output = io.StringIO()
        with redirect_stdout(output):
            code = console.main(["operations", "history"], self.database.with_name("console.sqlite3"))
        self.assertEqual(code, 0)
        self.assertEqual({**json.loads(output.getvalue()), "lanes": list(console.LANES)},
                         self.act("operations", "history"))
        thread = resolved["threads"][0]
        self.assertEqual(thread["status"], "resolved")
        self.assertEqual([e["kind"] for e in thread["events"]], ["ask", "reply", "resolve"])
        with self.assertRaises(ValueError):
            self.act("operations", "reply", thread=number, body="Late.")

    def test_extra_lane_comes_from_the_console_configuration(self):
        config = self.database.parent.parent / "lanes.json"
        self.assertEqual(console.lane_names(config), console.BASE)
        config.write_text('["photometry"]', encoding="utf-8")
        lanes = console.lane_names(config)
        with patch.object(console, "LANES", lanes):
            self.act("photometry", "ask", destination="operations", body="Ready?")
            result = self.act("operations", "history")
            self.assertEqual(result["lanes"], list(lanes))
            self.assertEqual(result["threads"][0]["events"][0]["sender"], "photometry")

    def test_evidence_changes_without_rewriting_the_first_reply(self):
        self.act("operations", "ask", destination="investigation", body="Who can approve a retry?")
        self.act("investigation", "check", thread=1)
        first = self.act("operations", "history")["threads"][0]["events"]
        self.assertEqual(len(first), 2)
        self.assertEqual(first[1]["agent"], "iris")
        self.assertEqual(first[1]["refs"], ["desk-1", "revision-1"])
        self.assertEqual(first[1]["destination"], "operations")
        self.assertEqual(recall(self.database, 1)["status"], "Open question")

        admitted = self.act("investigation", "admit")
        self.assertTrue(admitted["evidence"]["ok"])
        self.act("investigation", "check", thread=1)
        latest = self.act("operations", "history")["threads"][0]["events"]
        self.assertEqual(latest[:-1], first)
        self.assertIn("duty superintendent", latest[-1]["body"])
        self.assertEqual(latest[-1]["refs"], ["desk-2", "revision-2"])
        self.assertEqual(recall(self.database, 1)["status"], "Open question")
        self.assertEqual(recall(self.database, 2)["status"], "Supported")
        self.act("operations", "resolve", thread=1, body="Recorded.")
        with self.assertRaises(ValueError):
            self.act("investigation", "check", thread=1)

    def test_invalid_requests_never_open_the_journals(self):
        history = {"lane": "operations", "action": "history"}
        ask = {**history, "action": "ask", "destination": "investigation", "body": "Question?"}
        invalid = [
            None, [], {}, {**history, "lane": []}, {**history, "action": {}},
            {**history, "action": "lookup"}, {**history, "agent": "iris"},
            {**history, "action": "admit"}, {**history, "action": "check", "thread": 1},
            {**history, "action": "reply", "thread": 1}, {**ask, "destination": "operations"},
            {**ask, "destination": {}}, {**ask, "ref": []},
            {**ask, "action": "resolve", "thread": 1},
            {**history, "action": "reply", "thread": 1, "body": "x" * 2001},
        ]
        invalid.extend({**ask, "body": value} for value in [None, 0, [], " ", "a\nb", "x" * 301])
        invalid.extend({"lane": "investigation", "action": "check", "thread": value}
                       for value in [None, 0, -1, True, 1.0, "1", 2**63])
        for payload in invalid:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                dispatch(self.database, payload)
        self.assertFalse(self.database.parent.exists())
