"""Check the operator view and the narrowly projected bulletin independently."""

import csv
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from run import ROOT, build


class OutputTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.case = shutil.copytree(ROOT / "case", Path(temporary.name) / "case")
        self.output = Path(temporary.name) / "output"

    def test_handoff_stops_at_the_selected_checkpoint(self):
        build(self.case, self.output, 2, True)
        note = (self.output / "handoff.md").read_text(encoding="utf-8")
        self.assertIn("Needs cover", note)
        self.assertIn("e11", note)
        self.assertNotIn("e12", note)
        self.assertIn("Last result · unknown", note)
        self.assertIn("e19", (self.output / "index.html").read_text(encoding="utf-8"))

    def test_assignment_and_verifier_remain_distinct(self):
        build(self.case, self.output, 4, False)
        with (self.output / "shift.csv").open(newline="", encoding="utf-8") as handle:
            rows = {r["id"]: r for r in csv.DictReader(handle)}
        self.assertEqual(rows["lookup"]["owner"], "Night lead")
        self.assertEqual(rows["lookup"]["verified_by"], "Shift deputy")
        self.assertEqual(rows["lookup"]["assigned_to"], "")

    def test_approved_projection_is_allowlisted_and_edition_specific(self):
        def bulletin(step):
            build(self.case, self.output, step, False)
            return json.loads((self.output / "bulletin.json").read_text(encoding="utf-8"))

        approved, = bulletin(2)
        self.assertEqual(set(approved), {"at", "released", "message"})
        self.assertFalse(approved["released"])
        self.assertEqual(bulletin(3), [])
        updates = self.case / "updates.json"
        rows = json.loads(updates.read_text(encoding="utf-8"))
        rows[0]["message"] = "New wording"
        rows[1]["reviewer"] = ""
        updates.write_text(json.dumps(rows))
        self.assertEqual(bulletin(2), [])
        self.assertEqual(bulletin(4), [])

    def test_new_evidence_with_same_decision_invalidates_copy(self):
        ledger = self.case / "events.jsonl"
        ledger.write_text(ledger.read_text(encoding="utf-8").replace("Four observations", "Several observations"), encoding="utf-8")
        build(self.case, self.output, 2, False)
        self.assertEqual(json.loads((self.output / "bulletin.json").read_text(encoding="utf-8")), [])

    def test_refused_build_keeps_previous_files(self):
        build(self.case, self.output, 2, False)
        before = {p.name: p.read_bytes() for p in self.output.iterdir()}
        (self.case / "replay.csv").write_text("bad")
        with self.assertRaises(ValueError):
            build(self.case, self.output, 4, False)
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, before)

    def test_embedded_case_text_cannot_terminate_the_data_element(self):
        ledger = self.case / "events.jsonl"
        value = "</script><script>test()</script>"
        ledger.write_text(ledger.read_text(encoding="utf-8").replace("Service desk", value), encoding="utf-8")
        build(self.case, self.output, 2, False)
        self.assertNotIn(value, (self.output / "index.html").read_text(encoding="utf-8"))
