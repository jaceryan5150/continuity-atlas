"""Regression tests for the observatory handover."""

import json
import shutil
import tempfile
import unittest
from graphlib import CycleError
from pathlib import Path

from atlas import Case


FIXTURE = Path(__file__).resolve().parents[1] / "case"


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.case = Case(FIXTURE)

    def test_checkpoints_and_queue_movements(self):
        fields = ("start", "arrived", "cleared", "end")
        expected = [
            (1, ["relay"], (0, 4, 0, 4), False),
            (2, ["compare"], (4, 1, 2, 3), False),
            (4, ["drill", "lookup"], (3, 0, 3, 0), False),
            (7, [], (0, 0, 0, 0), True),
        ]
        steps = self.case.replay()["steps"]
        self.assertEqual(len(steps), len(expected))
        for (snapshot, _), (count, frontier, movement, released) in zip(steps, expected):
            with self.subTest(at=snapshot["at"]):
                self.assertEqual(snapshot["verified"], count)
                self.assertEqual(snapshot["frontier"], frontier)
                self.assertEqual(snapshot["queue"], dict(zip(fields, movement)))
                self.assertEqual(snapshot["released"], released)

    def test_absence_exposes_a_gap_until_the_deputy_demonstrates_access(self):
        earlier = self.case.snapshot(2, away=True)["work"]
        self.assertEqual(earlier["compare"]["state"], "Uncovered")
        self.assertIsNone(earlier["compare"]["assigned"])
        self.assertEqual(earlier["lookup"]["state"], "Waiting")
        self.assertIsNone(earlier["lookup"]["backup"])
        later = self.case.snapshot(3, away=True)["work"]
        self.assertEqual(later["compare"]["proof"], "e12")
        self.assertEqual(later["lookup"]["assigned"], "Shift deputy")
        self.assertEqual(later["lookup"]["state"], "Ready")
        self.assertEqual(self.case.snapshot(3)["work"]["lookup"]["assigned"], "Night lead")

    def test_comparison_checks_identity_and_values_across_row_orders(self):
        first, replay = [e for e in self.case.events if e["kind"] == "comparison"]
        self.assertEqual(first["sizes"], [6, 6])
        self.assertEqual(first["differences"], {
            "missing": ["A04"], "repeated": ["A02"], "changed": ["A05"], "unexpected": [],
        })
        self.assertEqual(first["result"], "fail")
        self.assertEqual(replay["result"], "pass")
        self.assertFalse(any(replay["differences"].values()))


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = shutil.copytree(FIXTURE, Path(temp.name) / "case")
        self.ledger = self.folder / "events.jsonl"
        rows = map(json.loads, self.ledger.read_text(encoding="utf-8").splitlines())
        self.events = {row["id"]: row for row in rows}

    def reload_case(self):
        lines = (json.dumps(row) for row in self.events.values())
        self.ledger.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return Case(self.folder)

    def test_ticket_states_cannot_change_verification(self):
        self.events["e07"]["state"] = "open"
        self.events["e10"]["state"] = "closed"
        altered = self.reload_case().snapshot(2)
        original = Case(FIXTURE).snapshot(2)
        self.assertNotEqual(altered["tickets"], original["tickets"])
        self.assertEqual(altered["work"], original["work"])

    def test_source_tampering(self):
        with (self.folder / "instrument.csv").open("ab") as source:
            source.write(b"A07,blue,10\n")
        with self.assertRaisesRegex(ValueError, "Source changed"):
            Case(self.folder)

    def test_cyclic_dependency(self):
        path = self.folder / "mission.json"
        mission = json.loads(path.read_text(encoding="utf-8"))
        relay = next(action for action in mission["actions"] if action["id"] == "relay")
        relay["requires"] = ["switch"]
        path.write_text(json.dumps(mission), encoding="utf-8")
        with self.assertRaises(CycleError):
            Case(self.folder)

    def test_reject_invalid_ledger(self):
        for key, changes, reason in [
            ("e04", {"files": ["replay.csv"]}, "Missing custody"),
            ("e02", {"id": "e01"}, "Duplicate identifier"),
            ("e02", {"at": "2032-04-08T20:29Z"}, "Out-of-sequence"),
            ("e08", {"cleared": 6}, "Queue cleared more"),
            ("e13", {"cleared": 2}, "Queue must be measured and empty"),
            ("e15", {"by": "Night lead"}, "A second operator"),
            ("e16", {"by": "Archivist"}, "Unqualified verifier"),
            ("e18", {"result": "unknown"}, "Premature acceptance of switch"),
        ]:
            with self.subTest(event=key, reason=reason):
                original = self.events[key]
                self.events[key] = {**original, **changes}
                with self.assertRaisesRegex(ValueError, reason):
                    self.reload_case().snapshot(4)
                self.events[key] = original

    def test_new_relay_failure_revokes_release_and_all_dependent_proofs(self):
        self.events["e20"] = {**self.events["e05"], "id": "e20", "at": "2032-04-08T23:55Z"}
        final = self.reload_case().snapshot(4)
        self.assertFalse(final["released"])
        self.assertEqual(final["frontier"], ["relay"])
        proofs = {key: w["proof"] for key, w in final["work"].items() if w["proof"]}
        self.assertEqual(proofs, {"seal": "e04"})
        self.assertEqual(final["work"]["switch"]["last"], "pass")
        self.assertEqual(final["work"]["switch"]["state"], "Waiting")
