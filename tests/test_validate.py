"""Mutate the rendered bytes independently of the replay inputs."""

import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from atlas import Case
from run import ROOT, approved_updates, build
from validate import check


class ReadbackTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        source = ROOT / "case"
        self.case = Case(source)
        self.snapshot = build(source, self.folder, 2, True)
        self.public = approved_updates(source, self.snapshot)
        self.verify()

    def verify(self):
        check(self.folder, self.case, self.snapshot, self.public)

    def test_bad_staged_csv_cannot_replace_previous_outputs(self):
        original = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        def wrong_table(snapshot, path):
            path.write_text("unverified table", encoding="utf-8")
        with patch("run.write_plan", wrong_table), self.assertRaisesRegex(ValueError, "shift.csv"):
            build(ROOT / "case", self.folder, 4, False)
        self.assertEqual(original, {p.name: p.read_bytes() for p in self.folder.iterdir()})

    def test_bulletin_rejects_private_fields_type_substitution_and_new_copy(self):
        path = self.folder / "bulletin.json"
        for change in [{"reviewer": "private"}, {"released": 0}, {"message": "Changed."}]:
            with self.subTest(change=change):
                path.write_text(json.dumps([{**self.public[0], **change}]), encoding="utf-8")
                with self.assertRaises(ValueError):
                    self.verify()

    def test_shift_columns_and_duplicate_action(self):
        path = self.folder / "shift.csv"
        with path.open(newline="", encoding="utf-8") as source:
            rows = list(csv.reader(source))
        for column in ("id", "assigned_to", "state", "proof", "verified_by"):
            with self.subTest(column=column):
                altered = [row[:] for row in rows]
                altered[1][rows[0].index(column)] = rows[2][1] if column == "id" else "Changed"
                with path.open("w", newline="", encoding="utf-8") as target:
                    csv.writer(target).writerows(altered)
                with self.assertRaises(ValueError):
                    self.verify()

    def test_handoff_cutoff_and_evidence_sequence(self):
        path = self.folder / "handoff.md"
        note = path.read_text(encoding="utf-8")
        for text in (note.replace(self.snapshot["at"], "Later", 1),
                     note.replace("- e01 ·", "- e02 ·"), note.replace("20:30Z", "20:31Z"),
                     note + "- e12 · 2032-04-08T22:08Z · Too late\n"):
            path.write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                self.verify()

    def test_wrong_responsibility_or_test_is_rejected(self):
        path = self.folder / "judgment.html"
        page = path.read_text(encoding="utf-8")
        payload = page.split('id="scenario">')[1].split("</script>")[0]
        for field in ("owner", "test"):
            with self.subTest(field=field):
                model = json.loads(payload)
                model["responsibilities"]["drill"][field] = "Changed"
                path.write_text(page.replace(payload, json.dumps(model)), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "responsibilities"):
                    self.verify()

    def test_changed_scenario_and_future_round_evidence(self):
        for name, element in (("index.html", "case"), ("judgment.html", "scenario")):
            with self.subTest(name=name):
                path = self.folder / name
                page = path.read_text(encoding="utf-8")
                payload = page.split(f'id="{element}">')[1].split("</script>")[0]
                model = json.loads(payload)
                if name == "index.html":
                    model["steps"][1][1]["released"] = True
                else:
                    model["rounds"][0]["events"].append(self.case.events[-1])
                path.write_text(page.replace(payload, json.dumps(model)), encoding="utf-8")
                with self.assertRaises(ValueError):
                    self.verify()
                path.write_text(page, encoding="utf-8")
