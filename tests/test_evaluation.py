"""Verify the source boundary, review checkpoints and offline comparison edition."""

from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import discovery
import evaluation
import library
import tracking


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.snapshot = json.loads(discovery.SNAPSHOT.read_text(encoding="utf-8"))
        self.guide = json.loads(tracking.GUIDE.read_text(encoding="utf-8"))
        self.rubric = self.root / "value.js"
        self.money = self.root / "money.js"
        self.money.write_text("const rate = 1;\n", encoding="utf-8")
        self.rubric.write_text("/* MONEY */\nconst score = 2;", encoding="utf-8")
        for guard in (patch.object(evaluation, "WEB", self.root),
                      patch.object(discovery, "HTTPConnection", side_effect=AssertionError("Unexpected model call"))):
            guard.start()
            self.addCleanup(guard.stop)

    def test_same_documents_and_ai_question_without_practice_answers(self):
        data = evaluation.comparison_data()
        self.assertEqual(set(data), {"documents", "ai", "model", "model_hash", "sources", "updates", "edition"})
        records = library.load()
        self.assertEqual(data["documents"], discovery.distinct(records))
        self.assertEqual(len(data["documents"]), 17)
        self.assertNotIn("d10", [r["id"] for r in data["documents"]])
        first = self.snapshot["first"]
        self.assertEqual(data["ai"], first["items"][0])
        self.assertEqual(data["ai"]["refs"], ["d01", "d02"])
        for field in ("model", "model_hash", "sources"):
            self.assertEqual(data[field], first[field])
        self.assertEqual(data["sources"], discovery.digest(records))
        expected = [{k: v for k, v in self.guide["arrivals"][i].items() if k not in ("change", "open")}
                    for i in (0, 2, 3, 4)]
        self.assertEqual(data["updates"], expected)
        self.assertEqual([r["file"] for r in expected],
                         ["01-overtime.pdf", "03-van.eml", "04-forward.eml", "05-withdrawal.md"])
        self.assertEqual(expected[1]["text"], expected[2]["text"])
        self.assertNotEqual(expected[1]["sha256"], expected[2]["sha256"])

    def test_newly_rehashed_reading_and_sources_still_need_review(self):
        path = self.root / "changed.json"
        with patch.object(discovery, "SNAPSHOT", path):
            item = self.snapshot["first"]["items"][0]
            item["why"] = "A rewritten explanation."
            self.snapshot["reviews"][0]["original"] = discovery.digest(item)
            path.write_text(json.dumps(self.snapshot), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "shuttle question"):
                evaluation.comparison_data()
        records = library.load()
        records[0]["text"] = "An updated timetable."
        saved = json.loads(discovery.SNAPSHOT.read_text(encoding="utf-8"))
        saved["first"]["sources"] = discovery.digest(records)
        path.write_text(json.dumps(saved), encoding="utf-8")
        with patch.object(discovery, "SNAPSHOT", path), patch.object(library, "load", return_value=records), \
                self.assertRaisesRegex(ValueError, "original comparison"):
            evaluation.comparison_data()

    def test_even_unused_review_must_belong_to_the_saved_question(self):
        self.snapshot["reviews"][-1]["original"] = "a" * 64
        path = self.root / "snapshot.json"
        path.write_text(json.dumps(self.snapshot), encoding="utf-8")
        with patch.object(discovery, "SNAPSHOT", path), self.assertRaisesRegex(ValueError, "does not belong"):
            evaluation.comparison_data()

    def test_rejects_changed_receipts_rehashed_files_and_edited_transcripts(self):
        folder = shutil.copytree(tracking.ROOT / "arrivals", self.root / "arrivals")
        path = self.root / "guide.json"
        doc = self.guide["arrivals"][2]
        with patch.object(tracking, "ROOT", self.root), patch.object(tracking, "GUIDE", path):
            path.write_text(json.dumps(self.guide), encoding="utf-8")
            (folder / doc["file"]).write_bytes(b"Changed")
            with self.assertRaisesRegex(ValueError, "new edition"):
                evaluation.comparison_data()
            doc["sha256"] = sha256(b"Changed").hexdigest()
            path.write_text(json.dumps(self.guide), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "comparison evidence"):
                evaluation.comparison_data()
        self.guide["arrivals"][0]["text"] = "An edited capacity."
        with patch.object(tracking, "setup", return_value=self.guide), self.assertRaisesRegex(ValueError, "overtime"):
            evaluation.comparison_data()

    def test_order_matters_but_practice_commentary_is_excluded(self):
        baseline = evaluation.comparison_data()
        arrivals = self.guide["arrivals"]
        with patch.object(tracking, "setup", return_value=self.guide):
            arrivals[2].update(change="Do not reveal", open="Do not suggest")
            self.assertEqual(evaluation.comparison_data(), baseline)
            arrivals[2], arrivals[3] = arrivals[3], arrivals[2]
            with self.assertRaisesRegex(ValueError, "order"):
                evaluation.comparison_data()

    def test_edition_changes_with_scoring_code_and_page_embeds_that_exact_rubric(self):
        (self.root / "comparison.html").write_text(
            '<style>/* STYLE */</style><script type="application/json">/* CASE */</script><script>/* APP */</script>',
            encoding="utf-8")
        (self.root / "discovery.css").write_text("body {}", encoding="utf-8")
        (self.root / "comparison.css").write_text("h1 {}", encoding="utf-8")
        (self.root / "comparison.js").write_text("show(score);", encoding="utf-8")
        first = evaluation.comparison_data()
        self.rubric.write_text("/* MONEY */\nconst score = 3;", encoding="utf-8")
        rescored = evaluation.comparison_data()
        self.assertNotEqual(rescored["edition"], first["edition"])
        self.money.write_text("const rate = 4;\n", encoding="utf-8")
        current = evaluation.comparison_data()
        self.assertNotEqual(current["edition"], rescored["edition"])
        rubric = "const rate = 4;\nconst score = 3;"
        inputs = {k: v for k, v in current.items() if k != "edition"}
        self.assertEqual(current["edition"], discovery.digest({**inputs, "rubric": rubric}))
        page = evaluation.render_comparison()
        self.assertEqual(page, evaluation.render_comparison())
        self.assertIn("<style>body {}\nh1 {}</style>", page)
        self.assertIn(f"<script>{rubric}\nshow(score);</script>", page)
        self.assertEqual(json.loads(page.split('type="application/json">')[1].split("</script>")[0]), current)
        current["ai"]["title"] = "</script><script>unexpected()</script>"
        with patch.object(evaluation, "_comparison", return_value=(current, rubric)):
            safe = evaluation.render_comparison()
        self.assertNotIn(current["ai"]["title"], safe)
        self.assertEqual(json.loads(safe.split('type="application/json">')[1].split("</script>")[0]), current)

    def test_missing_or_duplicate_estimate_marker_is_rejected(self):
        for count in (0, 2):
            self.rubric.write_text("/* MONEY */\n" * count, encoding="utf-8")
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "estimate placeholder"):
                evaluation.comparison_data()


class ShippedPageTests(unittest.TestCase):
    def test_offline_page_matches_the_reviewed_build(self):
        page = evaluation.render_comparison()
        self.assertEqual(page.encode("utf-8"), (evaluation.WEB.parent / "demo/comparison.html").read_bytes())
        self.assertNotIn('src="/', page)
        self.assertNotIn('href="/', page)
        money = (evaluation.WEB / "money.js").read_text(encoding="utf-8")
        self.assertEqual(page.count(money), 1)
        self.assertNotIn("/* MONEY */", page)
