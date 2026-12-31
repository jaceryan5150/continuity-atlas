"""Local, append-only follow-ups for a particular discovery edition and selected folder."""

from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from atlas import require
import discovery

ROOT = Path(__file__).resolve().parent
GUIDE = ROOT / "examples" / "changes.json"
CALLS = {"Keep open", "Narrow the question", "Set aside", "Resolved"}
OFFICE_FIELDS = {
    "proposal": {"reason", "title", "owner", "watch"},
    "connection": {"reason", "edge", "view"},
    "outcome": {"edge", "when", "result", "actual", "intervention", "action", "basis", "comparisons"},
}


class Stale(ValueError):
    """A new record or another operator's entry arrived during review."""


def _text(value, maximum=800, required=True):
    return (isinstance(value, str) and len(value) <= maximum and (not required or bool(value.strip()))
            and value.replace("\n", " ").replace("\r", " ").replace("\t", " ").isprintable())


def _decision(data, ids):
    require(_text(data["actor"], 80) and _text(data["reason"])
            and _text(data["next"], required=False) and _text(data["call"], 40)
            and data["call"] in CALLS and data["counter"] in ["", *ids], "Check the decision")


def setup(first, records):
    """Bind the fictional handoff to exact questions and the evidence available at the start."""
    guide = json.loads(GUIDE.read_text(encoding="utf-8"))
    require(guide["basis"] == discovery.digest(first)
            and len(guide["opening"]) == len(first["items"]), "Review the opening judgments")
    ids = [r["id"] for r in records]
    for entry in guide["opening"]:
        require(set(entry) == {"actor", "call", "reason", "next", "counter"}, "Invalid opening call")
        _decision(entry, ids)
    for doc in guide["arrivals"]:
        name = doc["file"]
        require(Path(name).name == name and name not in (".", ".."), "Invalid arrival")
        path = ROOT / "arrivals" / name
        require(not path.is_symlink() and sha256(path.read_bytes()).hexdigest() == doc["sha256"],
                "Review the new edition of the example record")
    return {**guide, "edition": discovery.digest(guide)}


def _outcome(event, events, proposal_id):
    """Compare every earlier view, excluding hindsight even when correcting an outcome."""
    result, intervention, action = event["result"], event["intervention"], event["action"]
    require(_text(event["when"], 100) and _text(event["actual"]) and _text(event["basis"])
            and result in ("Succeeded", "Partly succeeded", "Failed", "Unknown")
            and intervention in ("Made the difference", "Helped", "No effect", "No intervention", "Unclear"),
            "Describe the result, when it happened and what supports your assessment")
    require(intervention != "Made the difference" or result == "Succeeded",
            "Choose ‘Made the difference’ only for a successful result")
    require(result != "Unknown" or intervention in ("Unclear", "No intervention"),
            "An unknown result cannot establish an effect")
    if intervention == "No intervention":
        require(action == "", "Leave the action blank if nobody intervened")
    else:
        require(_text(action) or (intervention == "Unclear" and action == ""), "Describe who did what")

    refs = [proposal_id] if proposal_id is not None else []
    for earlier in events:
        if (earlier.get("edge") != event["edge"] or earlier.get("trigger") != event["trigger"]
                or earlier.get("version") != event["version"]):
            continue
        if earlier["type"] == "outcome":
            break
        if earlier["type"] == "connection":
            refs.append(earlier["id"])

    comparisons = event["comparisons"]
    require(isinstance(comparisons, list) and len(comparisons) == len(refs),
            "Compare all views recorded before the first outcome")
    for comparison, ref in zip(comparisons, refs):
        require(isinstance(comparison, dict) and set(comparison) == {"ref", "assessment", "explanation"}
                and type(comparison["ref"]) is int and comparison["ref"] == ref and ref > 0
                and comparison["assessment"] in ("Supported", "Mixed", "Challenged", "Unclear",
                                                 "Not a prediction", "After the event")
                and _text(comparison["explanation"], 400), "Check each earlier view and explain your assessment")


def _office_event(event, events, ids):
    """A proposal, its responses and outcomes share the same withdrawal and office edition."""
    from office_links import office_data

    kind = event["type"]
    fields = {"type", "trigger", "version", "actor", "next", "cite"} | OFFICE_FIELDS[kind]
    require(set(event) == fields and type(event["trigger"]) is int and event["trigger"] > 0
            and isinstance(event["cite"], str) and _text(event["actor"], 80) and _text(event["next"]),
            "Enter your name and what to check next")
    if kind == "proposal":
        require(_text(event["title"], 100) and (event["owner"] == "" or _text(event["owner"], 100))
                and _text(event["watch"], 240) and _text(event["reason"]), "Check the title, owner, phrases and reason")
        phrases = event["watch"].split(",")
        require(len(phrases) <= 6 and all(any(c.isalpha() or c.isdigit() for c in phrase) for phrase in phrases),
                "List one to six phrases, each containing a letter or digit")
    elif kind == "connection":
        require(_text(event["reason"]) and event["view"] in ("Challenge", "Narrow", "Keep for review", "Set aside"),
                "Choose a connection and explain your view")

    office = office_data()
    require(type(event["version"]) is type(office["version"]) and event["version"] == office["version"],
            "Check the office edition")
    records = {e["id"]: e["doc"]["sha256"] for e in events if e["type"] == "record"}
    require(event["trigger"] in records and records[event["trigger"]] == office["trigger"],
            "Select the recorded withdrawal")
    citations = {""}
    citations.update(f"source:{key}" for key in ids)
    citations.update(f"office:{name}" for name in office["sources"])
    citations.update(f"entry:{number}" for number in records)
    require(event["cite"] in citations, "Check the cited evidence")

    if kind != "proposal":
        proposals = {f'p{e["id"]}': e["id"] for e in events if e["type"] == "proposal"
                     and e["trigger"] == event["trigger"] and e["version"] == event["version"]}
        edge = event["edge"]
        require(isinstance(edge, str) and (edge in office["edges"] or edge in proposals), "Check the connection")
        if kind == "outcome":
            _outcome(event, events, proposals.get(edge))


def _check(event, events, questions, ids):
    require(isinstance(event, dict) and isinstance(event.get("type"), str), "Missing entry")
    kind = event["type"]
    if kind in OFFICE_FIELDS:
        return _office_event(event, events, ids)
    if kind == "question":
        require(set(event) == {"type", "actor", "question", "test"}
                and _text(event["actor"], 80) and _text(event["question"], 350)
                and _text(event["test"]), "Enter the question and the check still needed")
        return
    keys = {f"q{i+1}" for i in range(questions)}
    keys.update(f'w{e["id"]}' for e in events if e["type"] == "question")
    require(isinstance(event.get("key"), str) and event["key"] in keys, "Unknown question")
    docs = {e["id"] for e in events if e["type"] == "record"}
    if kind == "link":
        require(set(event) == {"type", "key", "record"} and type(event["record"]) is int
                and event["record"] in docs and not any(e["type"] == "link" and e["key"] == event["key"]
                and e["record"] == event["record"] for e in events), "Check the selected record")
        return
    require(kind in {"judgment", "challenge"}
            and set(event) == {"type", "key", "actor", "call", "reason", "next", "counter", "refs"},
            "Unexpected fields")
    _decision(event, ids)
    refs = event["refs"]
    require(isinstance(refs, list) and all(type(n) is int and n in docs for n in refs)
            and len(set(refs)) == len(refs), "Check the cited records")
    if kind == "judgment":
        require(event["call"] == "Resolved" or event["next"].strip(), "What do we still need to check?")
    else:
        require(not refs and event["key"].startswith("q") and event["call"] != "Resolved",
                "A challenge cannot sign off a review")


def _history(db, stream):
    return [json.loads(row[0]) for row in db.execute(
        "SELECT body FROM followups WHERE stream = ? ORDER BY seq", (stream,))]


def dispatch(database, inbox, data):
    """Import arrivals before accepting a call. A stale call never acknowledges unseen records."""
    import intake
    require(isinstance(data, dict) and data.get("action") in ("sync", "append"), "Unknown request")
    append = data["action"] == "append"
    require(set(data) == ({"action", "edition", "revision", "event"} if append else
                          {"action", "edition", "revision"})
            and type(data["revision"]) is int and data["revision"] >= 0, "Check the revision")
    records = discovery.library.load()
    first = json.loads(discovery.SNAPSHOT.read_text(encoding="utf-8"))["first"]
    discovery.verify_reading(records, first)
    edition = setup(first, records)["edition"]
    if data["edition"] != edition:
        raise Stale("The sample changed")
    stream = discovery.digest([str(Path(inbox).absolute()), edition])
    with closing(sqlite3.connect(database, timeout=5)) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS followups (
            stream TEXT NOT NULL, seq INTEGER NOT NULL, body TEXT NOT NULL,
            PRIMARY KEY (stream, seq))""")
        initial = _history(db, stream)
        known = {e["doc"]["sha256"] for e in initial if e["type"] == "record"}
        arrivals, issues = intake.read_folder(inbox, known=known)
        # PDF extraction is outside the transaction. Two tabs can see the same arrival.
        with db:
            db.execute("BEGIN IMMEDIATE")
            history = _history(db, stream)
            known = {e["doc"]["sha256"] for e in history if e["type"] == "record"}

            def add(event):
                seq = len(history) + 1
                entry = {**event, "id": seq, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                db.execute("INSERT INTO followups VALUES (?, ?, ?)", (stream, seq, json.dumps(entry)))
                history.append(entry)

            for doc in arrivals:
                if doc["sha256"] not in known:
                    add({"type": "record", "doc": doc})
                    known.add(doc["sha256"])
            stale = data["revision"] != len(history) or len(initial) != len(history)
            if append and not stale:
                _check(data["event"], history, len(first["items"]), [r["id"] for r in records])
                add(data["event"])
        if append and stale:
            raise Stale("Review what changed before recording your call")
        return {"revision": len(history), "events": history if append or stale else None, "issues": issues}
