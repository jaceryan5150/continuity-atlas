"""Keep the original records, their interpretation and the later reply distinct."""

from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import discovery
import intake
import office_links


ROOT = Path(__file__).resolve().parents[1]


class OfficeLinksTests(unittest.TestCase):
    def setUp(self):
        block = patch("discovery.api", side_effect=AssertionError("The office example must run offline"))
        self.api = block.start()
        self.addCleanup(block.stop)

    def test_starting_sources_match_the_files_and_exclude_the_later_reply(self):
        rows, issues = intake.read_folder(ROOT / "office")
        self.assertEqual(issues, [])
        for row in rows:
            original = (ROOT / "office" / row["file"]).read_bytes()
            self.assertEqual(row["sha256"], sha256(original).hexdigest())
        initial = {row["file"]: row for row in rows}
        reply = initial.pop("05-relief.eml")
        data = office_links.office_data()
        self.assertEqual(data["sources"], initial)
        self.assertEqual(data["reply"], reply)
        self.assertNotIn(reply["file"], [edge["source"] for edge in data["edges"].values()])
        self.api.assert_not_called()

    def test_only_the_withdrawal_triggers_this_edition(self):
        data = office_links.office_data()
        withdrawal = (ROOT / "arrivals" / "05-withdrawal.md").read_bytes()
        self.assertEqual(data["trigger"], sha256(withdrawal).hexdigest())
        edition = {key: value for key, value in data.items() if key != "version"}
        self.assertEqual(data["version"], discovery.digest(edition))
        self.assertEqual(data["version"], office_links.office_data()["version"])

    def test_changing_the_suggested_check_also_changes_the_edition(self):
        first = office_links.office_data()
        review = json.loads(office_links.RULES.read_text(encoding="utf-8"))
        review["edges"]["cost"]["check"] = "Ask finance whether a paid ride is needed."
        with patch("office_links.RULES") as rules:
            rules.read_text.return_value = json.dumps(review)
            changed = office_links.office_data()
        self.assertEqual(first["sources"], changed["sources"])
        self.assertNotEqual(first["version"], changed["version"])

    def test_each_link_names_its_evidence_uncertainty_and_next_check(self):
        data = office_links.office_data()
        edges = data["edges"]
        classified = {key: (edge["source"], edge["kind"]) for key, edge in edges.items()}
        self.assertEqual(classified, {
            "notice": ("01-guests.eml", "Documented"), "closing": ("02-closing.md", "Inferred"),
            "cost": ("03-costs.md", "Missing"), "schedule": ("04-schedule.eml", "Documented"),
        })
        for key, edge in edges.items():
            with self.subTest(edge=key):
                self.assert_readable(edge, ("title", "owner"))
                self.assert_claims(edge)

    def assert_readable(self, entry, fields):
        for field in fields:
            self.assertIsInstance(entry[field], str)
            self.assertTrue(entry[field].strip(), field)

    def assert_claims(self, entry):
        self.assert_readable(entry, ("summary", "documented", "inferred", "missing", "check"))
        self.assertEqual(len({entry["documented"], entry["inferred"], entry["missing"]}), 3)

    def test_only_staffing_changes_with_the_later_email(self):
        data = office_links.office_data()
        self.assertEqual([key for key, entry in data["edges"].items() if "after" in entry], ["closing"])
        closing = data["edges"]["closing"]
        self.assert_claims(closing["after"])
        self.assertIn("23:30", data["reply"]["text"])
        self.assertNotIn("23:30", closing["documented"])
        self.assertIn("23:30", closing["after"]["documented"])

    def test_rejects_changed_receipts_and_unsupported_links(self):
        original = office_links.RULES.read_text(encoding="utf-8")
        withdrawal = (ROOT / "arrivals/05-withdrawal.md").read_bytes()
        for section, key, value in [
            ((), "trigger", None),
            (("files",), "01-guests.eml", None),
            (("files",), "05-relief.eml", None),
            ((), "trigger", sha256(withdrawal + b"\n").hexdigest()),
            (("files",), "01-guests.eml", "0" * 64),
            (("files",), "05-relief.eml", "0" * 64),
            (("edges", "closing"), "kind", "Approved"),
            (("edges", "closing"), "source", "05-relief.eml"),
            (("edges", "closing"), "source", "absent.md"),
        ]:
            review = json.loads(original)
            target = review
            for part in section:
                target = target[part]
            target[key] = value
            with self.subTest(key=key, value=value), patch("office_links.RULES") as rules:
                rules.read_text.return_value = json.dumps(review)
                with self.assertRaises(ValueError):
                    office_links.office_data()
