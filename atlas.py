"""Replay an operations case from independent evidence, ticket and flow events."""

import csv
import hashlib
import io
import json
import re
from collections import Counter
from datetime import datetime
from graphlib import TopologicalSorter
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def timestamp(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%MZ")


def index(rows):
    result = {}
    for row in rows:
        key = row["id"]
        require(re.fullmatch(r"[A-Za-z][A-Za-z0-9-]*", key), f"Invalid identifier {key}")
        require(key not in result, f"Duplicate identifier {key}")
        result[key] = row
    return result


def read_manifest(folder, name, digest):
    require(re.fullmatch(r"[a-z0-9_]+\.csv", name), "Invalid manifest name")
    path = folder / name
    require(path.is_file() and not path.is_symlink(), f"Missing regular file {name}")
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, f"Source changed: {name}")
    rows = csv.DictReader(io.StringIO(data.decode("utf-8")))
    require(rows.fieldnames == ["frame", "filter", "counts"], f"Unexpected columns in {name}")
    frames = []
    for row in rows:
        require(None not in row and all(row.values()), f"Incomplete row in {name}")
        frames.append((row["frame"], row["filter"], int(row["counts"])))
    require(frames, f"Empty manifest {name}")
    return frames


def compare(reference, observed):
    """Compare keyed payloads without silently dropping repeated records."""
    expected = {frame: (band, count) for frame, band, count in reference}
    require(len(expected) == len(reference), "Ambiguous reference frame identifiers")
    counts = Counter(frame for frame, _, _ in observed)
    altered = {frame for frame, band, count in observed
               if frame in expected and expected[frame] != (band, count)}
    return {
        "missing": sorted(expected.keys() - counts.keys()),
        "repeated": sorted(frame for frame, count in counts.items() if count > 1),
        "changed": sorted(altered),
        "unexpected": sorted(counts.keys() - expected.keys()),
    }


class Case:
    def __init__(self, folder):
        folder = Path(folder)
        case = json.loads((folder / "mission.json").read_text(encoding="utf-8"))
        self.name = case["name"]
        self.operator = case["operator"]
        self.goal = case["goal"]
        self.steps = case["checkpoints"]
        dates = [timestamp(step["at"]) for step in self.steps]
        require(dates and dates == sorted(set(dates)), "Checkpoints must increase")
        self.actions = index(case["actions"])
        self.tickets = index(case["tickets"])
        graph = {}
        for key, action in self.actions.items():
            parents = action["requires"]
            require(len(set(parents)) == len(parents), f"Duplicate prerequisite of {key}")
            require(set(parents) <= self.actions.keys(), f"Unknown prerequisite of {key}")
            require(action.get("mode", "check") in {"check", "queue", "manifest", "custody"},
                    f"Invalid verification mode on {key}")
            require(action["owner"] and action["test"], f"Missing owner or test on {key}")
            graph[key] = parents
        self.order = list(TopologicalSorter(graph).static_order())
        self.children = {key: set() for key in graph}
        self.depth = {}
        for key in self.order:
            self.depth[key] = 1 + max((self.depth[parent] for parent in graph[key]), default=-1)
        for key in reversed(self.order):
            for parent in graph[key]:
                self.children[parent].add(key)
                self.children[parent].update(self.children[key])
        require(self.goal in self.actions and all(self.goal in self.children[key]
                for key in graph if key != self.goal), "All work must lead to the release goal")
        for ticket in self.tickets.values():
            require(ticket["actions"] and set(ticket["actions"]) <= graph.keys(),
                    f"Invalid ticket association on {ticket['id']}")

        self.digests = case["sources"]
        manifests = {name: read_manifest(folder, name, digest)
                     for name, digest in self.digests.items()}
        lines = (folder / "events.jsonl").read_text(encoding="utf-8").splitlines()
        self.events = [json.loads(line) for line in lines if line.strip()]
        index(self.events)
        last = datetime.min
        for event in self.events:
            date = timestamp(event["at"])
            require(last <= date <= dates[-1], f"Out-of-sequence event {event['id']}")
            last = date
            self._prepare(event, manifests)
            if event.get("files"):
                event["digests"] = {name: self.digests[name] for name in event["files"]}

    def _prepare(self, event, manifests):
        kind = event["kind"]
        require(event["source"] and event["note"], "Event needs a source and description")
        if kind == "ticket":
            require(event["state"] in {"open", "closed"}, "Invalid ticket state")
            event["links"] = self.tickets[event["ticket"]]["actions"]
            return

        key = event["action"]
        action = self.actions[key]
        event["links"] = [key]
        mode = action.get("mode", "check")
        if kind == "queue":
            require(mode == "queue" and all(type(event[k]) is int and event[k] >= 0
                    for k in ("arrived", "cleared")), "Invalid queue movement")
        elif kind == "comparison":
            require(mode == "manifest", "Unexpected manifest comparison")
            left, right = event["files"]
            require(left == action["reference"] and left != right,
                    "Compare the captured reference with a separate manifest")
            differences = compare(manifests[left], manifests[right])
            event["differences"] = differences
            event["sizes"] = [len(manifests[left]), len(manifests[right])]
            event["result"] = "fail" if any(differences.values()) else "pass"
        elif kind == "handoff":
            require(event["by"] and event["by"] != action["owner"], "A second operator is required")
        elif kind == "check":
            require(mode != "manifest", "Manifest checks require file comparison")
            require(event["result"] in {"pass", "fail", "unknown"}, "Invalid test result")
            if mode == "custody":
                require(event["files"] and sorted(event["files"]) == sorted(action["required_files"])
                        and set(event["files"]) <= manifests.keys(),
                        "Missing custody evidence")
        else:
            require(kind == "signal", f"Unknown event kind {kind}")
        if kind in {"check", "comparison"}:
            require(event["by"], "Verification needs an operator")

    def snapshot(self, step, away=False):
        """Replay to one checkpoint. An absence changes staffing from that instant forward."""
        require(1 <= step <= len(self.steps), "Checkpoint outside the case")
        checkpoint = self.steps[step - 1]
        cutoff = checkpoint["at"]
        start = self.steps[step - 2]["at"] if step > 1 else ""
        events = [e for e in self.events if e["at"] <= cutoff]
        tickets = {}
        balances = Counter()
        movement = {"start": 0, "arrived": 0, "cleared": 0}
        backups, last_check, proofs = {}, {}, {}
        trail = {key: [] for key in self.actions}
        for event in events:
            for linked in event["links"]:
                trail[linked].append(event["id"])
            kind = event["kind"]
            if kind == "ticket":
                ticket = event["ticket"]
                tickets[ticket] = {**self.tickets[ticket], "state": event["state"]}
                continue
            key = event["action"]
            if kind == "handoff":
                backups[key] = event["by"]
            if kind == "queue":
                delta = event["arrived"] - event["cleared"]
                balances[key] += delta
                require(balances[key] >= 0, "Queue cleared more observations than were available")
                if event["at"] <= start:
                    movement["start"] += delta
                else:
                    for field in ("arrived", "cleared"):
                        movement[field] += event[field]
                if event["arrived"]:
                    self._invalidate(key, proofs)
            if kind in {"check", "comparison"}:
                action = self.actions[key]
                last_check[key] = event
                if event["result"] != "pass":
                    self._invalidate(key, proofs)
                    continue
                require(event["by"] in (action["owner"], backups.get(key)),
                        f"Unqualified verifier for {key}")
                require(all(p in proofs for p in action["requires"]),
                        f"Premature acceptance of {key}")
                if action.get("mode") == "queue":
                    require(key in balances and balances[key] == 0, "Queue must be measured and empty")
                proofs[key] = event["id"]

        movement["end"] = sum(balances.values()) if balances else None
        work = {}
        for key in self.order:
            action = self.actions[key]
            pending = [p for p in action["requires"] if p not in proofs]
            owner = action["owner"]
            assigned = backups.get(key) if away and owner == self.operator else owner
            if key in proofs:
                state = "Verified"
            elif pending:
                state = "Waiting"
            elif not assigned:
                state = "Uncovered"
            else:
                state = "Ready"
            work[key] = {
                **action, "state": state, "pending": pending, "assigned": assigned,
                "backup": backups.get(key), "proof": proofs.get(key),
                "verified_by": last_check[key]["by"] if key in proofs else None,
                "receipts": trail[key], "depth": self.depth[key],
                "last": last_check.get(key, {}).get("result"),
                "downstream": [child for child in self.order if child in self.children[key]],
            }
        team = [w for w in work.values() if w["state"] in {"Ready", "Uncovered"}]
        priority = sorted(team, key=lambda w: (-len(w["downstream"]), w["id"]))
        return {
            **checkpoint, "work": work, "queue": movement, "tickets": list(tickets.values()),
            "events": events, "frontier": [w["id"] for w in priority],
            "verified": len(proofs), "released": self.goal in proofs, "away": away,
        }

    def _invalidate(self, key, proofs):
        for affected in self.children[key] | {key}:
            proofs.pop(affected, None)

    def replay(self):
        return {"name": self.name, "operator": self.operator, "goal": self.goal,
                "sources": self.digests, "steps": [
                    [self.snapshot(step), self.snapshot(step, away=True)]
                    for step in range(1, len(self.steps) + 1)
                ]}
