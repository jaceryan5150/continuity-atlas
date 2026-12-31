"""Check the operator view and the narrowly projected bulletin independently."""

import csv
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from run import ROOT, build, judgment_frames, render_welcome
from atlas import Case
from discovery import render_discovery
from questions import render_questions, review


class OutputTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.case = shutil.copytree(ROOT / "case", Path(temporary.name) / "case")
        self.output = Path(temporary.name) / "output"

    def test_downloadable_examples_are_the_current_build(self):
        build(self.case, self.output, 2, False)
        for name in ("index.html", "judgment.html"):
            expected = (self.output / name).read_text(encoding="utf-8")
            self.assertEqual((ROOT / "demo" / name).read_text(encoding="utf-8"), expected)

    def test_welcome_uses_the_reviewed_answers_and_only_links_bundled_demos(self):
        page = (ROOT / "START HERE.html").read_text(encoding="utf-8")
        self.assertEqual(page, render_welcome())
        sample = json.loads(page.split('id="sample">')[1].split("</script>")[0])
        self.assertEqual(sample["before"]["status"], "Open question")
        self.assertEqual(sample["after"]["status"], "Supported")
        self.assertNotIn("duty superintendent", str(sample["before"]))
        self.assertIn("duty superintendent", sample["after"]["answer"])
        self.assertIn("written approval", sample["after"]["next"])
        self.assertIn('href="demo/index.html"', page)
        self.assertIn('href="demo/judgment.html"', page)

    def test_morning_page_has_current_rules_and_needs_no_server(self):
        page = (ROOT / "demo/questions.html").read_text(encoding="utf-8")
        self.assertEqual(page, render_questions())
        self.assertIn('href="demo/questions.html"', render_welcome())
        self.assertIn('href="../START%20HERE.html"', page)
        self.assertNotIn('src="/', page)
        self.assertNotIn('href="/', page)
        self.assertEqual(json.loads(page.split('id="morning">')[1].split("</script>")[0]), review())

    def test_discovery_page_matches_the_saved_review_and_needs_no_server(self):
        page = (ROOT / "demo/discovery.html").read_bytes()
        self.assertEqual(page, render_discovery().encode("utf-8"))
        self.assertIn('href="demo/discovery.html"', render_welcome())
        self.assertNotIn(b'src="/', page)
        self.assertNotIn(b'href="/', page)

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

    def test_rehearsal_separates_evidence_available_at_each_call(self):
        first, next_call, debrief = judgment_frames(Case(self.case))
        for cut in (first, next_call, debrief):
            self.assertNotIn("released", cut)
            self.assertNotIn("frontier", cut)
            self.assertNotIn("brief", cut)
            self.assertTrue(all(e["at"] <= cut["at"] for e in cut["events"]))
        self.assertEqual(first["events"][-1]["result"], "unknown")
        self.assertEqual(next_call["events"][-1]["kind"], "handoff")
        self.assertEqual(debrief["events"][-1]["id"], "e19")
        self.assertNotIn("decision", debrief)

    def test_prior_calls_cannot_silently_follow_a_modified_exercise(self):
        def edition():
            build(self.case, self.output, 2, False)
            page = (self.output / "judgment.html").read_text(encoding="utf-8")
            payload = page.split('id="scenario">')[1].split("</script>")[0]
            return json.loads(payload)["edition"]
        original = edition()
        ledger = self.case / "events.jsonl"
        ledger.write_text(ledger.read_text(encoding="utf-8").replace("Four observations", "Several observations"),
                          encoding="utf-8")
        self.assertNotEqual(edition(), original)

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
        for name in ("index.html", "judgment.html"):
            self.assertNotIn(value, (self.output / name).read_text(encoding="utf-8"))
