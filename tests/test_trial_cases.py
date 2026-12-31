"""Check the four reviewed exercises and their saved model inputs entirely offline."""

from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import discovery
import trial_cases


class TrialCasesTests(unittest.TestCase):
    def setUp(self):
        for method in ("api", "installed", "HTTPConnection"):
            guard = patch.object(discovery, method, side_effect=AssertionError("Trials must run offline"))
            guard.start()
            self.addCleanup(guard.stop)
        self.packet = json.loads(trial_cases.SOURCE.read_text(encoding="utf-8"))

    def test_same_four_cases_without_leaking_authoring_fields(self):
        cases = trial_cases.load()
        self.assertEqual(cases, self.packet["cases"])
        self.assertEqual([case["id"] for case in cases], ["mail", "invoice", "rota", "pickup"])
        self.assertEqual(set(self.packet["provenance"]), {case["id"] for case in cases})
        for case in cases:
            self.assertEqual(set(case), {"id", "title", "question", "records", "choices", "answer", "why",
                                         "keyRefs", "ai", "updates", "nextQuestion", "nextChoices", "nextAnswer",
                                         "nextWhy"})
            self.assertEqual(set(case["ai"]), {"model", "text", "refs"})
            self.assertRegex(case["id"], r"^[a-z]+$")
            self.assertEqual([r["id"] for r in case["records"]], list("ABCD"))
            self.assertEqual([r["id"] for r in case["updates"]], ["E"])
            docs = case["records"] + case["updates"]
            for doc in docs:
                self.assertEqual(set(doc), {"id", "date", "title", "text"})
                self.assertTrue(doc["title"].strip() and doc["text"].strip())
            dates = [date.fromisoformat(doc["date"]) for doc in docs]
            self.assertEqual(dates, sorted(dates))
            self.assertEqual((dates[-1] - dates[-2]).days, 3)
            self.assertEqual(len(case["keyRefs"]), 3)
            for refs in (case["keyRefs"], case["ai"]["refs"]):
                self.assertTrue(set(refs) and set(refs) <= set("ABCD"))
                self.assertEqual(len(set(refs)), len(refs))
            self.assertTrue(0 < len(case["ai"]["text"].split()) <= 45)
        cases[0]["ai"]["text"] = "Local edit"
        self.assertEqual(trial_cases.load(), self.packet["cases"])

    def test_actions_follow_the_facts_in_each_round(self):
        expected = {
            "mail": ("Order one pack", "Order one more pack"),
            "invoice": ("Enter only 581 for $195", "Ask the manager for approval"),
            "rota": ("Arrange cover or move a booking", "Keep Robin for both bookings"),
            "pickup": ("Hold P36 and verify the change", "Release P36 to Lee"),
        }
        for case in trial_cases.load():
            with self.subTest(case=case["id"]):
                actions = case["choices"][case["answer"]], case["nextChoices"][case["nextAnswer"]]
                self.assertEqual(actions, expected[case["id"]])
                for field in ("title", "question", "why", "nextQuestion", "nextWhy"):
                    self.assertTrue(case[field].strip())
        # The saved response can land on the right action for a wrong reason.
        mail = trial_cases.load()[0]
        self.assertIn("162 households", mail["records"][1]["text"])
        self.assertIn("186 households", mail["ai"]["text"])

    def test_request_fingerprints_cover_only_the_opening_records(self):
        self.assertEqual(discovery.digest(self.packet), trial_cases.EDITION)
        for case in trial_cases.load():
            proof = self.packet["provenance"][case["id"]]
            request = trial_cases._request(case["records"])
            self.assertEqual(request["model"], case["ai"]["model"])
            self.assertEqual(request["system"], trial_cases.SYSTEM)
            preface, body = request["prompt"].split("\n", 1)
            self.assertEqual(preface, trial_cases.PROMPT)
            self.assertEqual(json.loads(body), case["records"])
            self.assertEqual(proof["records"], discovery.digest(case["records"]))
            self.assertEqual(proof["request"], discovery.digest(request))
            self.assertEqual(proof["output"], discovery.digest(case["ai"]))
            self.assertRegex(proof["model_hash"], "^[0-9a-f]{64}$")
            self.assertNotIn(case["updates"][0]["text"], json.dumps(request, ensure_ascii=False))
            self.assertEqual(request["format"]["properties"]["refs"]["items"]["enum"], list("ABCD"))
        with patch.object(trial_cases, "PROMPT", "Changed"), self.assertRaisesRegex(ValueError, "source"):
            trial_cases.load()

    def test_rewritten_records_keys_updates_and_rehashed_suggestions_need_review(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(trial_cases, "SOURCE", Path(tmp) / "edited.json"):
            for part in ("records", "updates", "answer", "nextAnswer", "ai", "model_hash"):
                changed = deepcopy(self.packet)
                case = changed["cases"][0]
                proof = changed["provenance"][case["id"]]
                if part in ("records", "updates"):
                    case[part][0]["text"] = "Changed document."
                elif part in ("answer", "nextAnswer"):
                    case[part] = 0
                elif part == "ai":
                    case["ai"]["text"] = "A rewritten suggestion."
                    proof["output"] = discovery.digest(case["ai"])
                else:
                    proof["model_hash"] = "0" * 64
                trial_cases.SOURCE.write_text(json.dumps(changed), encoding="utf-8")
                with self.subTest(part=part), self.assertRaisesRegex(ValueError, "Review changes"):
                    trial_cases.load()

    def test_future_records_are_forbidden_in_opening_citations(self):
        case = self.packet["cases"][0]
        proof = self.packet["provenance"][case["id"]]
        for edited in (dict(case, keyRefs=["A", "E"]), dict(case, ai=dict(case["ai"], refs=["E"]))):
            with self.assertRaisesRegex(ValueError, "only original records"):
                trial_cases._check_case(edited, proof)
