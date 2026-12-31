"""Exercise the local inbox journal with real files, SQLite connections and two operators."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from threading import Barrier
import unittest
from unittest.mock import patch

import discovery
import intake
from office_links import office_data
import tracking


ARRIVALS = tracking.ROOT / "arrivals"


def judgment(**changes):
    return {"type": "judgment", "key": "q1", "actor": "Ari", "call": "Keep open",
            "reason": "The pick-up point is unclear.", "next": "Confirm with the driver.",
            "counter": "d05", "refs": [], **changes}


class TrackingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.database = Path(temp.name) / "journal.sqlite3"
        self.inbox = Path(temp.name) / "training inbox"
        self.inbox.mkdir()
        self.edition = discovery.digest(json.loads(tracking.GUIDE.read_text(encoding="utf-8")))
        offline = patch("discovery.HTTPConnection", side_effect=AssertionError("Unexpected model request"))
        offline.start()
        self.addCleanup(offline.stop)

    def sync(self, revision=0, folder=None):
        return tracking.dispatch(self.database, folder or self.inbox,
                                 {"action": "sync", "edition": self.edition, "revision": revision})

    def append(self, revision, event):
        return tracking.dispatch(self.database, self.inbox,
                                 {"action": "append", "edition": self.edition, "revision": revision, "event": event})

    def after_restart(self, request):
        program = """
import json, sys, tracking
from pathlib import Path
print(json.dumps(tracking.dispatch(Path(sys.argv[1]), Path(sys.argv[2]), json.load(sys.stdin))))
"""
        return json.loads(subprocess.check_output(
            [sys.executable, "-B", "-c", program, str(self.database), str(self.inbox)],
            input=json.dumps({"edition": self.edition, **request}).encode(), cwd=tracking.ROOT, timeout=15))

    def proposal(self):
        return {"type": "proposal", "trigger": 1, "version": office_data()["version"],
                "title": "Will the side gate still be open?", "actor": "Ari", "owner": "",
                "reason": "The last guests may leave later than expected.",
                "next": "Ask the duty lead for the gate closing time.", "cite": "office:02-closing.md",
                "watch": "side gate, closing time, 22:45"}

    def outcome(self, *refs, **changes):
        return {"type": "outcome", "trigger": 1, "version": office_data()["version"], "edge": "notice",
                "actor": "Jo", "when": "After the last tour", "result": "Succeeded",
                "actual": "The last booking lead confirmed the new pickup point.",
                "intervention": "Helped", "action": "Ari called the last group.",
                "basis": "The lead acknowledged the call but may also have read the message.",
                "cite": "office:01-guests.eml", "next": "Check the contact log tomorrow.",
                "comparisons": [{"ref": n, "assessment": "Unclear", "explanation": "No time was recorded."}
                                for n in refs], **changes}

    def test_outcome_survives_restart_and_corrections_stop_at_each_edges_first_result(self):
        shutil.copyfile(ARRIVALS / "05-withdrawal.md", self.inbox / "notice.md")
        self.sync()
        self.append(1, self.proposal())
        self.append(2, self.connection())
        gate_view = dict(self.connection(), edge="p2")
        self.append(3, gate_view)
        self.append(4, self.outcome(3))
        self.append(5, dict(gate_view, actor="Kim"))
        gate = self.outcome(2, 4, 6, edge="p2", actual="The gate stayed open.", cite="entry:1")
        first = self.append(6, gate)
        self.append(7, dict(gate_view, actor="Pat"))
        self.append(8, dict(self.connection(), actor="Pat"))
        for edge, refs in (("notice", [3, 9]), ("p2", [2, 4, 6, 8]), ("p2", [4, 6]), ("p2", [2, 4])):
            with self.subTest(edge=edge, refs=refs), self.assertRaises(ValueError):
                self.append(9, self.outcome(*refs, edge=edge))
        revised = self.outcome(2, 4, 6, edge="p2", actor="Sam", result="Failed", intervention="No effect",
                               actual="The gate closed early.", action="Ari called security.",
                               basis="The closing log records no delay.", cite="")
        for item, assessment in zip(revised["comparisons"], ("Supported", "After the event", "Not a prediction")):
            item["assessment"] = assessment
        saved = self.after_restart({"action": "append", "revision": 9, "event": revised})
        self.assertEqual(saved["events"][:7], first["events"])
        self.assertEqual({k: saved["events"][-1][k] for k in revised}, revised)
        final = self.append(10, self.outcome(3, actor="Kim", cite="source:d02"))
        self.assertEqual(self.sync(), final)

    def test_empty_comparisons_and_stale_outcome_after_arrival(self):
        outcome = self.outcome(result="Unknown", intervention="Unclear", action="", cite="")
        with self.assertRaises(ValueError):
            self.append(0, outcome)
        shutil.copyfile(ARRIVALS / "05-withdrawal.md", self.inbox / "notice.md")
        self.sync()
        (self.inbox / "message.txt").write_bytes(b"The last group called back.")
        with self.assertRaises(tracking.Stale):
            self.append(1, outcome)
        self.assertEqual(self.sync()["revision"], 2)
        first = self.append(2, dict(outcome, cite="entry:2"))
        self.append(3, self.connection())
        with self.assertRaises(ValueError):
            self.append(4, self.outcome(4))
        with self.assertRaises(ValueError):
            self.append(4, dict(outcome, cite="entry:3"))
        saved = self.append(4, dict(outcome, intervention="No intervention"))
        self.assertEqual(saved["events"][:3], first["events"])
        self.assertEqual(saved["events"][-1]["comparisons"], [])

    def test_outcome_ignores_other_office_editions_and_withdrawals(self):
        shutil.copyfile(ARRIVALS / "05-withdrawal.md", self.inbox / "notice.md")
        replacement = b"An earlier withdrawal"
        (self.inbox / "other.txt").write_bytes(replacement)
        self.sync()
        office = office_data()
        with patch("office_links.office_data", return_value=dict(office, version="different")):
            self.append(2, dict(self.connection(), version="different"))
            self.append(3, self.outcome(3, version="different"))
        with patch("office_links.office_data", return_value=dict(office, trigger=sha256(replacement).hexdigest())):
            self.append(4, dict(self.connection(), trigger=2))
            self.append(5, self.outcome(5, trigger=2))
        self.append(6, self.connection())
        with self.assertRaises(ValueError):
            self.append(7, self.outcome(3, 5, 7))
        self.assertEqual(self.append(7, self.outcome(7))["revision"], 8)

    def test_outcome_requires_exact_ordered_comparisons_with_explanations(self):
        shutil.copyfile(ARRIVALS / "05-withdrawal.md", self.inbox / "notice.md")
        self.sync()
        self.append(1, self.connection())
        self.append(2, dict(self.connection(), edge="closing"))
        saved = self.append(3, dict(self.connection(), actor="Kim"))
        event = self.outcome(2, 4)
        first, second = event["comparisons"]
        for invalid in (None, {}, [], [first], [first, first], [second, first], [first, second, second],
                        [None, second], [dict(first, score=1), second], [{"ref": 2}, second],
                        [dict(first, assessment="Right"), second], [dict(first, assessment=[]), second],
                        [dict(first, explanation=" "), second], [dict(first, explanation="a" * 401), second]):
            with self.subTest(comparisons=invalid), self.assertRaises(ValueError):
                self.append(4, dict(event, comparisons=invalid))
        for ref in (0, 1, 3, 5, True, 2.0, "2", []):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                self.append(4, dict(event, comparisons=[dict(first, ref=ref), second]))
        self.assertEqual(self.sync(), saved)
        first.update(assessment="Mixed", explanation="a" * 400)
        second.update(assessment="Challenged")
        self.assertEqual(self.append(4, event)["revision"], 5)

    def test_outcome_requires_specific_evidence_and_consistent_intervention(self):
        shutil.copyfile(ARRIVALS / "05-withdrawal.md", self.inbox / "notice.md")
        saved = self.sync()
        event = self.outcome()
        for field, invalid in (
            ("version", ["old"]), ("trigger", [True, 2]), ("edge", ["other", "p2", []]),
            ("id", [2]), ("reason", ["extra"]), ("actor", [" ", "a" * 81]),
            ("when", ["", "a" * 101]), ("result", ["Yes", []]), ("actual", [None, "", "a" * 801]),
            ("action", [None, " ", "a" * 801]), ("intervention", ["Resolved", []]),
            ("basis", [" ", "a" * 801]), ("next", ["", "a" * 801]),
            ("cite", [None, "office:05-relief.eml", "source:d99", "entry:2"]),
        ):
            for value in invalid:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.append(1, {**event, field: value})
        with self.assertRaises(ValueError):
            self.append(1, {key: value for key, value in event.items() if key != "comparisons"})
        for effect in ("Made the difference", "Helped", "No effect"):
            with self.assertRaises(ValueError):
                self.append(1, dict(event, intervention=effect, action=""))
            with self.assertRaises(ValueError):
                self.append(1, dict(event, intervention=effect, result="Unknown"))
        for result in ("Failed", "Partly succeeded"):
            with self.assertRaises(ValueError):
                self.append(1, dict(event, intervention="Made the difference", result=result))
        with self.assertRaises(ValueError):
            self.append(1, dict(event, intervention="No intervention"))
        self.assertEqual(self.sync(), saved)
        self.append(1, dict(event, intervention="Made the difference"))
        self.append(2, dict(event, result="Partly succeeded", intervention="Unclear"))
        self.assertEqual(self.append(3, dict(event, result="Failed", intervention="Helped"))["revision"], 4)

    def test_proposal_can_be_challenged_after_restart_without_rewriting_it(self):
        proposed = self.proposal()
        with self.assertRaises(ValueError):
            self.append(0, proposed)
        shutil.copyfile(ARRIVALS / "05-withdrawal.md", self.inbox / "notice.md")
        with self.assertRaises(tracking.Stale):
            self.append(0, proposed)
        first = self.append(1, proposed)
        self.assertEqual({k: first["events"][1][k] for k in proposed}, proposed)
        response = dict(self.connection(), actor="Jo", edge="p2", reason="The gate stays open for late tours.",
                        next="Ask whether this group qualifies.", cite="entry:3")
        (self.inbox / "late-tours.txt").write_bytes(b"The side gate stays open for late tours.")
        with self.assertRaises(tracking.Stale):
            self.append(2, response)
        self.assertEqual(self.sync()["revision"], 3)
        saved = self.after_restart({"action": "append", "revision": 3, "event": response})
        self.assertEqual(saved, self.sync())
        self.assertEqual(saved["events"][:2], first["events"])
        self.assertEqual({k: saved["events"][3][k] for k in response}, response)
        # A second proposal can use the same title. Only its event number selects it.
        same_title = dict(proposed, actor="Jo", owner="Duty lead", cite="entry:3")
        self.append(4, same_title)
        later = self.append(5, dict(response, edge="p5", cite="source:d02"))
        self.assertEqual(later["events"][:4], saved["events"])
        self.assertEqual(later["events"][-1]["edge"], "p5")

    def test_proposal_schema_and_watch_phrases(self):
        proposed = self.proposal()
        shutil.copyfile(ARRIVALS / "05-withdrawal.md", self.inbox / "withdrawal.md")
        saved = self.sync()
        for field, invalid in (
            ("watch", ["", [], " ", "a,,b", "x,   ", ",x", "a,b,c,d,e,f,g", "a" * 241, "!,x", "x, —!?"]),
            ("title", [None, " ", "a" * 101]), ("owner", [None, "a" * 101]),
            ("actor", ["", "a" * 81]), ("reason", [" ", "a" * 801]), ("next", ["", "a" * 801]),
            ("trigger", [True, 2]), ("version", ["old"]), ("edge", ["notice"]), ("id", [2]),
            ("note", ["Extra text"]), ("key", ["q1"]), ("view", ["Resolved"]),
            ("cite", ["entry:2", "source:d99", "office:05-relief.eml", "office:../costs.md", []]),
        ):
            for value in invalid:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.append(1, {**proposed, field: value})
        with self.assertRaises(ValueError):
            self.append(1, {k: v for k, v in proposed.items() if k != "owner"})
        self.assertEqual(self.sync(), saved)
        self.append(1, dict(proposed, watch="a, B, é, 4, gate 5, #6", cite=""))
        limit = dict(proposed, watch="x" * 240, title="t" * 100, owner="o" * 100, cite="source:d02")
        self.assertEqual(self.append(2, limit)["revision"], 3)

    def test_only_prior_proposals_on_this_edition_and_trigger_can_be_challenged(self):
        shutil.copyfile(ARRIVALS / "05-withdrawal.md", self.inbox / "notice.md")
        self.sync()
        self.append(1, self.proposal())
        saved = self.append(2, judgment())
        review = dict(self.connection(), edge="p2")
        for key in ("p1", "p02", "p3", "p4", "p-2", "p2 "):
            with self.subTest(edge=key), self.assertRaises(ValueError):
                self.append(3, dict(review, edge=key))
        for event in (review, self.proposal()):
            with self.assertRaises(ValueError):
                self.append(3, dict(event, cite="entry:2"))
        self.assertEqual(self.sync(), saved)
        office = office_data()
        with patch("office_links.office_data", return_value=dict(office, version="new")), self.assertRaises(ValueError):
            self.append(3, dict(review, version="new"))
        replacement = b"Later withdrawal"
        (self.inbox / "second.txt").write_bytes(replacement)
        current = self.sync()
        changed = dict(office, trigger=sha256(replacement).hexdigest())
        with patch("office_links.office_data", return_value=changed), self.assertRaises(ValueError):
            self.append(4, dict(review, trigger=4))
        self.assertEqual(self.sync(), current)

    def connection(self):
        return {"type": "connection", "trigger": 1, "edge": "notice", "version": office_data()["version"],
                "actor": "Ari", "view": "Challenge", "reason": "The email may cover another group.",
                "next": "Ask the organizer for the guest list.", "cite": "office:01-guests.eml"}

    def test_connection_views_append_for_each_operator_without_replacing_the_first(self):
        proposal = self.connection()
        shutil.copyfile(ARRIVALS / "05-withdrawal.md", self.inbox / "renamed.md")
        self.sync()
        first = self.append(1, proposal)
        second = dict(proposal, actor="Jo", view="Narrow", reason="Six guests still need seats.",
                      next="Ask which six need a ride.", cite="source:d02")
        with self.assertRaises(tracking.Stale):
            self.append(1, second)
        self.append(2, second)
        self.append(3, dict(proposal, view="Keep for review", cite="entry:1"))
        saved = self.append(4, dict(proposal, view="Set aside", cite=""))
        self.assertEqual(saved, self.sync())
        self.assertEqual(saved["events"][:2], first["events"])
        self.assertEqual([(e["actor"], e["view"], e["cite"]) for e in saved["events"][1:]], [
            ("Ari", "Challenge", "office:01-guests.eml"), ("Jo", "Narrow", "source:d02"),
            ("Ari", "Keep for review", "entry:1"), ("Ari", "Set aside", "")])

    def test_connection_requires_the_actual_withdrawal_before_the_review(self):
        proposal = self.connection()
        with self.assertRaises(ValueError):
            self.append(0, proposal)
        notice = self.inbox / "05-withdrawal.md"
        notice.write_bytes(b"Same name but a different notice")
        self.sync()
        with self.assertRaises(ValueError):
            self.append(1, proposal)
        shutil.copyfile(ARRIVALS / notice.name, notice)
        with self.assertRaises(tracking.Stale):
            self.append(1, dict(proposal, trigger=2))
        self.assertEqual(self.sync()["revision"], 2)
        with self.assertRaises(ValueError):
            self.append(2, proposal)
        self.assertEqual(self.append(2, dict(proposal, trigger=2))["revision"], 3)

    def test_later_reply_is_only_citable_after_arrival_as_a_record(self):
        proposal = dict(self.connection(), edge="closing")
        shutil.copyfile(ARRIVALS / "05-withdrawal.md", self.inbox / "notice.md")
        self.sync()
        with self.assertRaises(ValueError):
            self.append(1, dict(proposal, cite="office:05-relief.eml"))
        with self.assertRaises(ValueError):
            self.append(1, dict(proposal, cite="entry:2"))
        shutil.copyfile(tracking.ROOT / "office/05-relief.eml", self.inbox / "reply.eml")
        self.sync()
        accepted = self.append(2, dict(proposal, cite="entry:2"))
        self.assertEqual(accepted["events"][-1]["cite"], "entry:2")

    def test_connection_rejects_forged_evidence_fields_and_authority(self):
        proposal = self.connection()
        shutil.copyfile(ARRIVALS / "05-withdrawal.md", self.inbox / "notice.md")
        self.sync()
        saved = self.append(1, judgment())
        for field, bad_values in (
            ("trigger", [True, 0, -1, 1.0, "1", 2, 3]),
            ("edge", ["other", []]), ("view", ["Resolved", "Approve", []]),
            ("version", ["old", None]), ("actor", [" ", "a" * 81]),
            ("reason", ["", "a" * 801]), ("next", ["  ", "a" * 801]),
            ("cite", ["source:d99", "office:../01-guests.eml", "office:unknown", "entry:2",
                      "entry:3", "entry:01", "entry:-1", "entry:1 ", "source:d02,entry:1", None, []]),
            ("key", ["q1"]), ("refs", [[1]]), ("id", [3]),
        ):
            for value in bad_values:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.append(2, {**proposal, field: value})
        with self.assertRaises(ValueError):
            self.append(2, {key: value for key, value in proposal.items() if key != "cite"})
        self.assertEqual(self.sync(), saved)

    def test_repeat_and_same_name_edits_preserve_both_versions(self):
        path = self.inbox / "shift.md"
        path.write_bytes(b"First draft")
        first = self.sync()
        self.assertEqual(first["revision"], 1)
        self.assertEqual(first["issues"], [])
        self.assertIsNone(self.sync(1)["events"])
        shutil.copyfile(path, self.inbox / "copy.md")
        self.assertIsNone(self.sync(1)["events"])
        path.write_bytes(b"Corrected draft")
        history = self.sync(1)["events"]
        self.assertEqual(history[:1], first["events"])
        self.assertEqual([e["doc"]["file"] for e in history], ["shift.md", "shift.md"])
        self.assertEqual([e["doc"]["text"] for e in history], ["First draft", "Corrected draft"])
        self.assertNotEqual(history[0]["doc"]["sha256"], history[1]["doc"]["sha256"])
        path.write_bytes(b"First draft")
        self.assertEqual(self.sync()["events"], history)

    def test_forward_preserves_distinct_headers_and_identical_body(self):
        for name in ("03-van.eml", "04-forward.eml"):
            shutil.copyfile(ARRIVALS / name, self.inbox / name)
        original, forward = [e["doc"] for e in self.sync()["events"]]
        self.assertNotEqual(original["sha256"], forward["sha256"])
        self.assertEqual(forward["title"], "Fwd: " + original["title"])
        self.assertEqual(forward["text"], original["text"])
        self.assertIsNone(self.sync(2)["events"])

    def test_new_arrival_commits_but_stale_judgment_does_not_even_after_restart(self):
        revision = self.sync()["revision"]
        path = self.inbox / "notice.txt"
        path.write_bytes(b"Ride cancelled")
        with self.assertRaises(tracking.Stale):
            self.append(revision, judgment(call="Resolved"))
        # Remove the source from view before restarting so a second scan cannot mask a rollback.
        path.rename(self.database.parent / path.name)
        recovered = self.after_restart({"action": "sync", "revision": 0})
        self.assertEqual(recovered["revision"], 1)
        record, = recovered["events"]
        self.assertEqual(record["type"], "record")
        self.assertEqual(record["doc"]["text"], "Ride cancelled")
        self.assertEqual(self.append(1, judgment(refs=[1]))["revision"], 2)

    def test_guessed_revision_cannot_approve_an_unseen_arrival(self):
        path = self.inbox / "notice.txt"
        path.write_bytes(b"The driver is unavailable.")
        with self.assertRaises(tracking.Stale):
            self.append(1, judgment(call="Resolved", refs=[1]))
        path.rename(self.database.parent / path.name)
        entry, = self.sync()["events"]
        self.assertEqual((entry["id"], entry["type"]), (1, "record"))

    def test_simultaneous_polls_import_the_same_arrival_once(self):
        self.sync()
        (self.inbox / "note.txt").write_bytes(b"Meet outside")
        read = intake.read_folder
        both_ready = Barrier(2, timeout=10)

        def pause_after_read(*args, **kwargs):
            result = read(*args, **kwargs)
            both_ready.wait()
            return result

        with patch.object(intake, "read_folder", pause_after_read), ThreadPoolExecutor(2) as pool:
            tabs = [pool.submit(self.sync) for _ in range(2)]
            self.assertEqual(tabs[0].result(), tabs[1].result())
        self.assertEqual(self.sync()["revision"], 1)

    def test_later_operator_adds_a_separate_judgment_without_overwriting(self):
        first = self.append(0, judgment())
        second = judgment(actor="Jo", call="Narrow the question", reason="The desk confirmed the stop.",
                          next="Check the departure time.")
        with self.assertRaises(tracking.Stale):
            self.append(0, second)
        self.assertEqual(self.sync()["events"], first["events"])
        saved = self.append(1, second)
        self.assertEqual(self.sync()["events"], saved["events"])
        self.assertEqual(saved["events"][:1], first["events"])
        self.assertEqual([(e["id"], e["actor"], e["call"]) for e in saved["events"]],
                         [(1, "Ari", "Keep open"), (2, "Jo", "Narrow the question")])

    def test_clients_cannot_forge_records_references_or_edition(self):
        (self.inbox / "readme.txt").write_bytes(b"Meet at the gate")
        self.sync()
        saved = self.append(1, judgment(refs=[1]))
        for event in ({"type": "record", "doc": {"sha256": "0" * 64, "text": "Invented"}},
                      {"type": "link", "key": "q1", "record": 3},
                      judgment(refs=[3]), judgment(refs=[2]), judgment(refs=[True]),
                      judgment(refs=[1, 1]), judgment(counter="d999"), judgment(key="w3"),
                      judgment(type="challenge", call="Resolved"), judgment(id=42)):
            with self.subTest(event=event), self.assertRaises(ValueError):
                self.append(2, event)
        with self.assertRaises(tracking.Stale):
            tracking.dispatch(self.database, self.inbox, {
                "action": "append", "edition": "unknown", "revision": 2, "event": judgment()})
        self.assertEqual(self.sync(), saved)

    def test_two_folders_sharing_one_database_have_separate_histories(self):
        other = self.database.parent / "other"
        other.mkdir()
        for folder in (self.inbox, other):
            (folder / "handoff.txt").write_bytes(b"New pickup details")
        self.sync()
        saved = self.append(1, judgment(refs=[1]))
        isolated = self.sync(folder=other)
        self.assertEqual(isolated["revision"], 1)
        self.assertEqual(isolated["events"][0]["doc"], saved["events"][0]["doc"])
        (other / "handoff.txt").write_bytes(b"Separate pickup information")
        self.assertEqual(self.sync(1, other)["revision"], 2)
        self.assertEqual(self.sync(), saved)

    def test_followup_question_links_only_known_records_once(self):
        (self.inbox / "van.txt").write_bytes(b"Van departs at dusk.")
        self.sync()
        opened = self.append(1, {"type": "question", "actor": "Jo", "question": "What time is dusk?",
                                 "test": "Ask for a local departure time."})
        link = {"type": "link", "key": "w2", "record": 1}
        linked = self.append(opened["revision"], link)
        with self.assertRaises(ValueError):
            self.append(linked["revision"], link)
        self.assertEqual(self.append(3, judgment(key="w2", refs=[1]))["revision"], 4)


class ArrivalTests(unittest.TestCase):
    def test_saved_arrivals_match_fingerprints_and_extracted_content(self):
        guide = json.loads(tracking.GUIDE.read_text(encoding="utf-8"))
        self.assertEqual([d["file"] for d in guide["arrivals"]], [
            "01-overtime.pdf", "02-garden.md", "03-van.eml", "04-forward.eml",
            "05-withdrawal.md", "06-worktables.eml"])
        with tempfile.TemporaryDirectory() as tmp:
            expected = []
            for doc in guide["arrivals"]:
                source = ARRIVALS / doc["file"]
                self.assertEqual(sha256(source.read_bytes()).hexdigest(), doc["sha256"])
                if source.suffix != ".pdf" or shutil.which("pdftotext"):
                    shutil.copyfile(source, Path(tmp) / doc["file"])
                    expected.append(doc)
            actual, issues = intake.read_folder(Path(tmp))
        self.assertEqual(issues, [])
        self.assertEqual([r["file"] for r in actual], [d["file"] for d in expected])
        for record, doc in zip(actual, expected):
            with self.subTest(file=doc["file"]):
                for field in ("kind", "title", "date", "sha256"):
                    self.assertEqual(record[field], doc[field])
                if doc["kind"] == "PDF":
                    # Poppler builds can vary in spacing around the footer's page numbers.
                    self.assertEqual(re.findall(r"\w+|[^\w\s]", record["text"]),
                                     re.findall(r"\w+|[^\w\s]", doc["text"]))
                else:
                    self.assertEqual(record["text"], doc["text"])
