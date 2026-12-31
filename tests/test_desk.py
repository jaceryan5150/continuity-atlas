"""Evidence boundaries and history under revision."""

from concurrent.futures import ThreadPoolExecutor
import http.client
import json
from pathlib import Path
import shutil
import tempfile
from threading import Thread
import unittest

from desk import recall, server
from research import ARCHIVE, request


class DeskTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "desk.sqlite3"

    def test_unanswered_handoff_and_new_evidence(self):
        question = "Who can approve a retry?"
        prior = request(self.path, question)
        self.assertEqual(prior["status"], "Open question")
        self.assertIn("contracts desk", prior["next"])
        self.assertEqual({s["kind"] for s in prior["sources"]}, {"Email", "PDF", "Notebook export"})
        with ThreadPoolExecutor(max_workers=3) as pool:
            receipts = list(pool.map(lambda _: request(self.path, admit_reply=True), range(3)))
        self.assertEqual({r["revision"] for r in receipts}, {2})
        current = request(self.path, question)
        self.assertEqual(current["status"], "Supported")
        self.assertIn("duty superintendent", current["answer"])
        self.assertEqual([item["revision"] for item in current["log"]], [2, 1])
        packet = recall(self.path, 1)
        self.assertEqual(packet["status"], "Open question")
        self.assertNotIn("superintendent", json.dumps(packet))
        self.assertNotIn(question, json.dumps(packet))
        self.assertNotIn("@", json.dumps(packet))

    def test_dated_source_and_unknown_question(self):
        known = request(self.path, "How long are calibration bundles retained?")
        self.assertIn("45 days", known["answer"])
        self.assertEqual(known["sources"][0]["kind"], "PDF")
        lookup = request(self.path, "Where is the delivery ID?")
        self.assertIn("Transfers > History", lookup["answer"])
        for question in ["How long is winter?", "Who approves payroll?", "What is the price per retry?"]:
            self.assertEqual(request(self.path, question)["status"], "No match")

    def test_unrelated_questions_are_not_promoted_by_a_similar_keyword(self):
        request(self.path, admit_reply=True)
        for question in [
            "How much does a retry cost?", "Who is the payroll approver?",
            "Who is on the safety roster?", "How long does delivery take?",
            "Who can approve a retry in December?", "Who can approve a retry and how much is it?",
        ]:
            with self.subTest(question=question):
                self.assertEqual(request(self.path, question)["status"], "No match")
        for question in ["Who can authorize an export retry?",
                         "What do I need for a retry?", "What does Mica Ferry deliver?"]:
            self.assertEqual(request(self.path, question)["status"], "Supported")

    def test_source_change_stops_new_answers(self):
        folder = shutil.copytree(ARCHIVE, self.path.parent / "archive")
        request(self.path, "Where is the delivery ID?", folder=folder)
        (folder / "terms.txt").write_text("Replaced transcript")
        with self.assertRaisesRegex(ValueError, "Review source change"):
            request(self.path, "What does the vendor deliver?", folder=folder)
        self.assertEqual(recall(self.path, 1)["revision"], 1)
        with self.assertRaises(ValueError):
            recall(self.path, 2)

    def test_viewer_session_and_fixed_routes(self):
        httpd, key = server(self.path)
        worker = Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.02})
        worker.start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(httpd.shutdown)
        def fetch(path, token="", origin=None):
            conn = http.client.HTTPConnection(*httpd.server_address, timeout=3)
            headers = {"Content-Type": "application/json", "Authorization": "Bearer " + token}
            if origin:
                headers["Origin"] = origin
            try:
                if path == "/ask":
                    conn.request("POST", path, json.dumps({"question": "Where is the delivery ID?"}), headers)
                else:
                    conn.request("GET", path)
                response = conn.getresponse()
                return response.status, response.read()
            finally:
                conn.close()

        self.assertNotIn(key.encode(), fetch("/")[1])
        self.assertEqual(fetch("/archive/terms.pdf")[0], 404)
        self.assertEqual(fetch("/ask")[0], 403)
        self.assertEqual(fetch("/ask", key, "https://untrusted.invalid")[0], 403)
        self.assertEqual(fetch("/ask", key)[0], 200)

    def test_resend_question_and_scope(self):
        for question in ["Who can approve sending the file again?", "Who may authorize resending this file?",
                         "Who approves a resend?"]:
            self.assertEqual(request(self.path, question)["status"], "Open question")
        request(self.path, admit_reply=True)
        answer = request(self.path, "Who can approve sending the file again?")
        self.assertEqual(answer["status"], "Supported")
        self.assertIn("on hold", answer["next"])
        self.assertIn("original delivery ID", answer["next"])
        for question in ["Did they approve resending this file?", "Who can approve sending the file again in July?",
                         "Who can approve sending the payroll file again?", "Can I resend this file?"]:
            self.assertEqual(request(self.path, question)["status"], "No match")

    def test_record_reopens_without_a_lookup_or_unrelated_history(self):
        prior = request(self.path, "Who can approve a retry?")
        request(self.path, "Unrelated private question")
        request(self.path, admit_reply=True)
        httpd, key = server(self.path, temporary=True)
        worker = Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.02})
        worker.start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(httpd.shutdown)

        def fetch(data, token=key, path="/record", method="POST"):
            conn = http.client.HTTPConnection(*httpd.server_address, timeout=3)
            try:
                conn.request(method, path, json.dumps(data), {
                    "Content-Type": "application/json", "Authorization": "Bearer " + token})
                response = conn.getresponse()
                return response.status, json.loads(response.read())
            finally:
                conn.close()

        self.assertTrue(fetch({"action": "config"}, path="/lane")[1]["temporary"])
        state = fetch({"action": "history", "lane": "investigation"}, path="/lane")[1]
        self.assertEqual(state["sources"], {"revision": 2, "has_reply": True})
        self.assertEqual(fetch({}, token="", path="/recent")[0], 403)
        self.assertEqual(fetch({"id": 1}, path="/recent")[0], 400)
        status, history = fetch({}, path="/recent")
        self.assertEqual(status, 200)
        self.assertEqual([row["id"] for row in history["log"]], [2, 1])
        self.assertFalse(history["can_import"])
        self.assertEqual(fetch({"id": 1}, token="")[0], 403)
        self.assertEqual(fetch({"id": 1}, method="GET")[0], 404)
        self.assertEqual(fetch({"id": 1}, path="/record?all")[0], 404)
        for invalid in [[], {}, {"id": True}, {"id": "1"}, {"id": 1.0}, {"id": 0}, {"id": 2**63},
                        {"id": 1, "question": "private"}]:
            self.assertEqual(fetch(invalid)[0], 400)
        self.assertEqual(fetch({"id": 3})[0], 404)
        code, saved = fetch({"id": 1})
        self.assertEqual(code, 200)
        self.assertEqual(saved["citations"], prior["sources"])
        self.assertEqual(saved["finding"], prior["answer"])
        self.assertEqual(saved["revision"], 1)
        self.assertNotIn("question", saved)
        self.assertNotIn("log", saved)
        self.assertNotIn("Unrelated", json.dumps(saved))
        self.assertEqual(request(self.path, "Who can approve a retry?")["log"][0]["id"], 3)
