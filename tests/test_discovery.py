"""Exercise the inference boundary with synthetic responses and no running model."""

from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import discovery
import library


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        transport = patch("discovery.HTTPConnection", side_effect=AssertionError("Network disabled in tests"))
        transport.start()
        self.addCleanup(transport.stop)
        client = patch("discovery.api", side_effect=self.local_response)
        self.api = client.start()
        self.addCleanup(client.stop)
        self.requests = []
        self.records = library.load()
        self.proposal = {
            "title": "Compare dates", "question": "Do these records cover the same date?",
            "refs": ["d01", "d02"], "why": "Different dates could affect delivery.",
            "doubt": "The request might have changed.", "test": "Ask the desk for the dated request."
        }
        self.reply = {"items": [self.proposal]}
        self.review = {"reading": "Another record may narrow the scope.",
                       "refs": ["d03"], "test": "Compare the dates on the signed copy."}

    def local_response(self, path, data=None):
        if path == "/api/tags":
            return {"models": [{"name": discovery.MODEL, "size": 123, "digest": "a" * 64}]}
        if path == "/api/show":
            return {"details": {"format": "gguf"}}
        self.assertEqual(path, "/api/generate")
        self.requests.append(data)
        answer = self.reply if "items" in data["format"]["properties"] else self.review
        return {"done": True, "done_reason": "stop", "model": discovery.MODEL,
                "prompt_eval_count": 500, "response": json.dumps(answer)}

    def packet(self):
        return json.loads(self.requests[-1]["prompt"].splitlines()[-1])

    def snapshot(self):
        with redirect_stdout(io.StringIO()):
            return discovery.second_pass(discovery.scan())

    def test_full_sample_uses_one_copy_and_no_authority_fields(self):
        first = discovery.scan()
        discovery.verify_reading(self.records, first)
        request, = self.requests
        docs = self.packet()["documents"]
        identities = [doc["id"] for doc in docs]
        self.assertEqual(len(docs), len({row["text"].casefold() for row in self.records}))
        self.assertIn("d06", identities)
        self.assertNotIn("d10", identities)
        self.assertEqual(self.records[5]["text"], self.records[9]["text"])
        instructions = request["system"] + "\n" + request["prompt"].rsplit("\n", 1)[0]
        for title in [r["title"] for r in self.records] + ["Cedar School", "Meteor workshop", "Star Dial"]:
            self.assertNotIn(title.casefold(), instructions.casefold())
        fields = request["format"]["properties"]["items"]["items"]["properties"]
        self.assertEqual(set(fields), set(self.proposal))
        self.assertCountEqual(fields["refs"]["items"]["enum"], identities)

    def test_new_documents_and_note_travel_as_data_and_change_the_edition(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            body = b"Clay needs a day to dry before the wheel demonstration."
            (folder / "d201.md").write_bytes(body)
            index = [{"id": "d201", "file": "d201.md", "title": "Pottery studio",
                      "date": "2033-11-25", "sha256": sha256(body).hexdigest()}]
            (folder / "index.json").write_text(json.dumps(index), encoding="utf-8")
            self.reply = {"items": []}
            before = discovery.scan(folder=folder)
            self.assertEqual(before["items"], [])
            note = "The clay delivery may arrive on the demonstration day."
            self.reply = {"items": [{**self.proposal, "refs": ["d201", "note"],
                                     "question": "Will the clay dry in time?"}]}
            after = discovery.scan(note, folder=folder)
            self.assertNotEqual(before["sources"], after["sources"])
            self.assertEqual(before["prompt"], after["prompt"])
            docs = self.packet()["documents"]
            self.assertEqual([d["id"] for d in docs], ["d201", "note"])
            self.assertEqual(docs[1]["text"], note)
            self.assertIn("unverified", docs[1]["title"].lower())
            for record in self.records:
                self.assertNotIn(record["title"], self.requests[-1]["prompt"])
            self.assertNotIn("Pottery studio", self.requests[-1]["system"])
            self.assertNotIn("Will the clay dry in time?", self.requests[-1]["prompt"])
            self.assertRaises(ValueError, discovery.verify_reading, library.load(folder), after)
            self.reply = {"items": [{**self.proposal, "refs": ["d201", "d01"]}]}
            with self.assertRaises(ValueError):
                discovery.scan(note, folder=folder)

    def test_scan_rejects_fabricated_or_dependent_evidence(self):
        for refs in (["d01", "d999"], ["d01", "note"], ["d06", "d10"],
                     ["d01", "d01"], ["d01"], ["d01", "d10"]):
            with self.subTest(refs=refs), self.assertRaises(ValueError):
                self.reply = {"items": [{**self.proposal, "refs": refs}]}
                discovery.scan()

    def test_invalid_or_overreaching_model_response_is_rejected(self):
        for reply in ({"items": [], "approval": True},
                      {"items": [{**self.proposal, "approved": True}]},
                      {"items": [{**self.proposal, "question": "Release is approved."}]},
                      {"items": [self.proposal, {**self.proposal, "question": self.proposal["question"].upper()}]}):
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                self.reply = reply
                discovery.scan()

    def test_challenge_uses_other_records_without_replacing_original(self):
        question, refs = self.proposal["question"], self.proposal["refs"]
        original = deepcopy(self.proposal)
        objection = "The third record may refer to a different week."
        result = discovery.reconsider(question, refs, "", objection, "d03")
        packet = self.packet()
        self.assertEqual(packet["review"]["objection"], objection)
        self.assertEqual(packet["review"]["additional_record"], "d03")
        self.assertEqual(["d01", "d02", "d03"], [r["id"] for r in packet["documents"]])
        self.assertNotIn("question", packet["review"])
        self.assertEqual(result["refs"], ["d03"])
        self.assertEqual(self.proposal, original)
        for counter in ("d999", "d10"):
            with self.subTest(counter=counter), self.assertRaises(ValueError):
                discovery.reconsider(question, refs, "", objection, counter)
        self.assertEqual(len(self.requests), 1)
        review = self.review
        for change in ({"refs": ["d999"]}, {"refs": ["d10"]}, {"approval": "granted"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.review = {**review, **change}
                discovery.reconsider(question, refs, "", objection, "d03")

    def test_challenge_scope_and_stale_evidence(self):
        question, refs = self.proposal["question"], self.proposal["refs"]
        note, objection = "Something new", "Does the latest note change our view?"
        first = discovery.scan(note, sources=discovery.digest(self.records))
        discovery.reconsider(question, refs, note, objection, "", sources=first["sources"])
        self.assertEqual(self.packet()["review"]["question"], question)
        self.assertEqual(self.packet()["documents"][-1]["id"], "note")
        self.assertEqual(len(self.packet()["documents"]), 18)
        with self.assertRaises(ValueError):
            discovery.scan(note, sources="b" * 64)
        with self.assertRaises(ValueError):
            discovery.reconsider(question, refs, "Changed", objection, "d03", sources=first["sources"])
        with self.assertRaises(ValueError):
            discovery.scan(self.records[0]["text"])
        self.assertEqual(len(self.requests), 2)
        self.review["refs"] = ["d04"]
        with self.assertRaises(ValueError):
            discovery.reconsider(question, refs, note, objection, "d03", sources=first["sources"])

    def test_saved_page_escapes_untrusted_model_text(self):
        self.proposal["why"] = "</script><b>Untrusted</b>"
        page = discovery.render_discovery(snapshot=self.snapshot())
        self.assertNotIn(self.proposal["why"], page)
        data = json.loads(page.split('id="library">')[1].split("</script>")[0])
        self.assertEqual(data["first"]["items"][0]["why"], self.proposal["why"])
        self.assertIsNone(data["extra"])
        self.assertEqual(data["copies"], {"d10": "d06"})

    def test_saved_reading_binds_content_ids_and_prompt(self):
        saved = discovery.scan()
        for change in ({"text": "Revised"}, {"id": "d998"}, {"sha256": "b" * 64}):
            records = deepcopy(self.records)
            records[0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                discovery.verify_reading(records, saved)
        for change in ({"prompt": "f" * 64}, {"model": "other"}, {"model_hash": None}, {"approved": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                discovery.verify_reading(self.records, {**saved, **change})

    def test_reassessment_must_belong_to_the_same_question_and_model(self):
        snapshot = self.snapshot()
        discovery.verify_snapshot(self.records, snapshot)
        review, = snapshot["reviews"]
        for change in ({"original": "e" * 64}, {"model_hash": "0" * 64}, {"approved": True},
                       {"refs": ["d999"]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                discovery.verify_snapshot(self.records, {**snapshot, "reviews": [{**review, **change}]})
        for change in ({"reviews": []}, {"reviews": [None]}, {"extra": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                discovery.verify_snapshot(self.records, {**snapshot, **change})

    def test_remote_model_is_rejected_before_any_documents_leave(self):
        self.api.side_effect = [{"models": [{"name": discovery.MODEL, "size": 1, "digest": "a" * 64}]},
                                {"details": {"format": "gguf"}, "remote_model": "other"}]
        with self.assertRaises(ValueError):
            discovery.scan()
        self.assertEqual([call.args[0] for call in self.api.call_args_list], ["/api/tags", "/api/show"])
