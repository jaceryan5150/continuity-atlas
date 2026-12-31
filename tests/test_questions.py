"""Exercise the morning review against changed evidence, without using a browser."""

import json
from pathlib import Path
import unittest

import questions


SAMPLE = Path(__file__).resolve().parents[1] / "case" / "morning.json"
CHECKS = {
    "reports": ("sender", "destination"),
    "cover": ("rota", "practice"),
    "authority": ("history", "contracts"),
    "repair": ("desk", "status"),
    "workaround": ("training", "notes"),
}


class MorningReviewTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(SAMPLE.read_text(encoding="utf-8"))

    def items(self):
        return {item["id"]: item for item in questions.review(self.data)["items"]}

    def row(self, group, key):
        return next(row for row in self.data[group] if row["id"] == key)

    def test_initial_questions_and_followups_have_dated_sources_and_next_steps(self):
        review = questions.review()
        self.assertEqual(review["at"], self.data["at"])
        self.assertCountEqual([item["id"] for item in review["items"]], CHECKS)
        for item in review["items"]:
            group = item["id"]
            with self.subTest(group=group):
                for field in ("title", "question", "caught", "why", "owner", "proof"):
                    self.assertTrue(item[field].strip(), field)
                self.assertEqual(tuple(c["id"] for c in item["options"]), CHECKS[group])
                original = [r["id"] for r in self.data[group] if "check" not in r]
                self.assertCountEqual([r["id"] for r in item["records"]], original)
                for record in item["records"]:
                    self.assertLessEqual(record["at"], review["at"])
                    self.assertTrue(record["source"] and record["text"])
                for check in item["options"]:
                    self.assertTrue(check["label"] and check["hint"])
                    expected = [r["id"] for r in self.data[group] if r.get("check") == check["id"]]
                    self.assertCountEqual([r["id"] for r in check["records"]], expected)
                    for record in check["records"]:
                        self.assertGreater(record["at"], review["at"])
                        self.assertLessEqual(record["at"], self.data["through"])
                        self.assertTrue(record["source"] and record["text"])
                self.assertEqual(len(item["results"]), 4)
                for result in item["results"]:
                    self.assertTrue(result["label"] and result["finding"] and result["next"])
                self.assertNotEqual(item["results"][1], item["results"][2])
        by_group = {item["id"]: item for item in review["items"]}
        for group, count in (("reports", 4), ("cover", 3), ("workaround", 6)):
            self.assertRegex(by_group[group]["caught"], rf"\b{count}\b")

    def test_no_report_claim_without_a_search_of_the_expected_folder(self):
        self.row("reports", "M2")["folder"] = "Other inbox"
        self.assertNotIn("reports", self.items())

    def test_reports_count_missing_dates_instead_of_messages(self):
        received = self.row("reports", "M2")
        received["dates"] += ["2032-04-09", "2032-04-09"]
        self.assertRegex(self.items()["reports"]["caught"], r"\b3\b")
        received["dates"] += ["2032-04-10", "2032-04-11", "2032-04-12"]
        self.assertNotIn("reports", self.items())

    def test_assignment_alone_does_not_demonstrate_cover(self):
        for key, time in (("C3", "08:15"), ("C4", "08:40")):
            row = self.row("cover", key)
            row.pop("check")
            row["at"] = f"2032-04-12T{time}Z"
            row["tasks"] = self.row("cover", "C2")["tasks"][:]
            if key == "C3":
                self.assertIn("cover", self.items())
        self.assertNotIn("cover", self.items())

    def test_only_conflicting_current_guidance_needs_reconciliation(self):
        guide = self.row("authority", "A1")
        guide["to"] = "2032-04-11"
        self.assertNotIn("authority", self.items())
        guide["to"] = "2032-04-30"
        guide["role"] = self.row("authority", "A2")["role"]
        self.assertNotIn("authority", self.items())

    def test_repair_needs_all_steps_in_a_test_after_the_fix(self):
        result = self.row("repair", "R3")
        steps = self.row("repair", "R1")["steps"]
        result["steps"] = steps[:1]
        self.data["repair"].append({**result, "id": "R6", "at": "2032-04-12T08:50Z",
                                    "steps": steps[1:]})
        self.assertIn("repair", self.items())
        self.data["repair"].pop()
        result["steps"] = steps[:]
        result["at"] = "2032-04-11T16:39Z"
        self.assertIn("repair", self.items())
        result["at"] = "2032-04-11T16:41Z"
        self.assertNotIn("repair", self.items())

    def test_one_manual_pass_repeated_and_one_before_the_fix_do_not_trigger(self):
        book = self.row("workaround", "W2")
        before, after = book["entries"][:2]
        book["entries"] = [before, after, after]
        self.assertNotIn("workaround", self.items())

    def test_split_training_lists_account_for_the_same_passes(self):
        original = self.items()["workaround"]["results"]
        training = self.row("workaround", "W3")
        self.data["workaround"].append({**training, "id": "W5", "passes": training["passes"][2:]})
        training["passes"] = training["passes"][:2]
        self.assertEqual(self.items()["workaround"]["results"], original)

    def test_future_receipt_cannot_change_the_sender_check_or_prove_arrival(self):
        original = self.items()["reports"]["results"]
        self.row("reports", "M4")["at"] = "2032-04-12T11:01Z"
        reports = self.items()["reports"]
        self.assertEqual(reports["results"][:2], original[:2])
        self.assertNotIn("M4", [r["id"] for c in reports["options"] for r in c["records"]])
        self.assertNotEqual(reports["results"][3], original[3])

    def test_reviewed_register_cannot_be_relabelled_as_another_approver(self):
        self.row("authority", "A2")["role"] = "Finance manager"
        with self.assertRaises(ValueError):
            questions.review(self.data)

    def test_followup_cannot_be_backdated_into_opening_evidence(self):
        self.row("authority", "A4")["at"] = self.data["at"]
        with self.assertRaises(ValueError):
            questions.review(self.data)

    def test_duplicate_receipt_ids_are_ambiguous(self):
        self.row("reports", "M4")["id"] = "M2"
        with self.assertRaises(ValueError):
            questions.review(self.data)
