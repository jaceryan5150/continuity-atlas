"""Check the completed fictional study against the same sources as a fresh trial."""

import json
import unittest
from unittest.mock import patch

import discovery
import run
import sample
import trial
import trial_cases


class CompletedStudyTests(unittest.TestCase):
    def setUp(self):
        network = patch.object(discovery, "HTTPConnection", side_effect=AssertionError("Unexpected model call"))
        network.start()
        self.addCleanup(network.stop)

    def test_four_paired_cases_without_participant_or_return_metadata(self):
        data = sample.sample_data()
        self.assertEqual(set(data), {"cases", "script"})
        self.assertEqual(data["cases"], trial_cases.load())
        cases = {case["id"]: case for case in data["cases"]}
        rows = data["script"]
        self.assertEqual(len(cases), 4)
        self.assertEqual(len(rows), 8)
        self.assertCountEqual([(r["id"], r["assisted"]) for r in rows],
                              [(key, arm) for key in cases for arm in (False, True)])
        for row in rows:
            with self.subTest(case=row["id"], assisted=row["assisted"]):
                self.assertIsInstance(row["assisted"], bool)
                self.assertEqual(set(row), {"id", "assisted", "decision", "review", "transfer", "highlight"})
                self.assertEqual(set(row["decision"]), {"choice", "reason", "next", "refs", "ms"})
                self.assertEqual(set(row["review"]), {"support", "actionability", "risk", "reason", "compromised"})
                self.assertEqual(set(row["transfer"]), {"initial", "choice", "reason", "next", "help", "ms"})
                self.assertTrue(row["highlight"].strip())
                opening = {doc["id"] for doc in cases[row["id"]]["records"]}
                refs = row["decision"]["refs"]
                self.assertTrue(refs and len(set(refs)) == len(refs) and set(refs) <= opening)

    def test_saved_suggestions_only_saw_opening_records(self):
        saved = json.loads(trial_cases.SOURCE.read_text(encoding="utf-8"))
        for case in sample.sample_data()["cases"]:
            proof = saved["provenance"][case["id"]]
            opening = {doc["id"] for doc in case["records"]}
            self.assertTrue(opening.isdisjoint(doc["id"] for doc in case["updates"]))
            self.assertTrue(case["ai"]["refs"] and set(case["ai"]["refs"]) <= opening)
            request = trial_cases._request(case["records"])
            self.assertEqual(json.loads(request["prompt"].split("\n", 1)[1]), case["records"])
            self.assertEqual(proof["request"], discovery.digest(request))
            self.assertEqual(proof["output"], discovery.digest(case["ai"]))

    def test_changed_script_requires_review(self):
        rows = sample.sample_data()["script"]
        rows[0]["decision"]["ms"] += 1
        with patch.object(sample, "SCRIPT") as script:
            script.read_text.return_value = json.dumps(rows)
            with self.assertRaisesRegex(ValueError, "Review the completed example"):
                sample.sample_data()

    def test_offline_page_embeds_the_reviewed_data_and_shared_calculations(self):
        page = sample.render_sample()
        tag = '<script id="sample-data" type="application/json">'
        embedded = json.loads(page.split(tag, 1)[1].split("</script>", 1)[0])
        self.assertEqual(embedded, sample.sample_data())
        for filename in ("trial-engine.js", "money.js"):
            self.assertEqual(page.count((sample.WEB / filename).read_text(encoding="utf-8")), 1)
        self.assertNotRegex(page, r'(?i)<script\b[^>]*\bsrc\s*=|<input\b[^>]*type="file"')
        self.assertEqual(page.encode("utf-8"), (sample.ROOT / "demo/sample.html").read_bytes())

    def test_both_entry_points_link_to_the_same_completed_study(self):
        self.assertIn('href="demo/sample.html"', run.render_welcome())
        self.assertIn('link.href = "sample.html"', trial.render_trial())
