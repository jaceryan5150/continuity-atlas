"""Source-bounded local retrieval and a durable shift journal for the fictional exercise."""

from email import policy
from email.parser import BytesParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3

from atlas import require


MAX_QUESTION = 300
ARCHIVE = Path(__file__).resolve().parent / "archive"
ALLOWED = {"former.eml", "terms.pdf", "notebook.md", "reply.eml"}


def checked_bytes(folder, name, digest):
    path = folder / name
    require(name in ALLOWED | {"terms.txt"} and path.is_file() and not path.is_symlink(),
            "Unrecognized archive input")
    data = path.read_bytes()
    require(sha256(data).hexdigest() == digest, f"Review source change in {name}")
    return data


def read_excerpts(folder, include_reply):
    """Only reviewed spans enter the query results. Re-check admission on each request."""
    entries = json.loads((folder / "catalogue.json").read_text(encoding="utf-8"))
    require({entry["file"] for entry in entries} == ALLOWED and len(entries) == len(ALLOWED),
            "Unexpected source manifest")
    excerpts = {}
    for entry in entries:
        name = entry["file"]
        if name == "reply.eml" and not include_reply:
            continue
        data = checked_bytes(folder, name, entry["hash"])
        if name.endswith(".eml"):
            content = BytesParser(policy=policy.default).parsebytes(data).get_content()
        elif name == "terms.pdf":
            content = checked_bytes(folder, "terms.txt", entry["transcript_hash"]).decode("utf-8")
        else:
            content = data.decode("utf-8")
        text = " ".join(content.split())
        for passage in entry["excerpts"]:
            key = passage["topic"]
            require(key not in excerpts and passage["quote"] and passage["quote"] in text,
                    f"Unverified passage in {name}")
            excerpts[key] = {
                **{field: entry[field] for field in ("date", "title", "kind", "hash")},
                "locator": name + " · " + passage["locator"], "quote": passage["quote"],
            }
    require(("roster" in excerpts) == include_reply, "Roster admission mismatch")
    return excerpts


def lookup(question, passages):
    """Recognize bounded questions. Use reviewed quotations for everything factual."""
    # Answer only complete question forms. Matching a few words supplies leads, never proof.
    normalized = " ".join(question.casefold().split()).rstrip("?.!")
    response = {"status": "Supported", "next": ""}
    if re.fullmatch(
        r"who (?:(?:can |may )(?:approve|authori[sz]e)|approves|authori[sz]es|signs off on) "
        r"(?:(?:(?:a|an|the|our|this) )?(?:mica ferry )?(?:export )?(?:retry|retries|redelivery|resend)"
        r"(?: for mica ferry)?|sending (?:a|the|this|our) (?:mica ferry )?file again"
        r"|resending (?:a|the|this|our) (?:mica ferry )?file)"
        r"|who is the (?:mica ferry )?retry (?:approver|signatory)", normalized
    ):
        if "roster" in passages:
            keys = ["roster", "requirement", "locate", "former"]
            response["answer"] = passages["roster"]["quote"]
            response["next"] = (
                "Keep the resend on hold. Ask the operator to open Transfers > History "
                "in the instrument console and copy the original delivery ID. "
                "Confirm the date is covered and request written approval for that ID. "
                "Check the register again for dates outside this period."
            )
        else:
            keys = ["requirement", "practice", "former", "routing"]
            response.update({
                "status": "Open question",
                "answer": "The vendor needs approval from an authorized person. The usual approver left. These records don’t say who took over.",
                "next": "Ask the contracts desk for the signed list of approvers. Who can approve a resend for this delivery date?",
            })
    elif re.fullmatch(
        r"how long (?:are (?:the )?(?:calibration )?bundles (?:retained|kept)|"
        r"does (?:mica ferry|the vendor) (?:retain|keep) (?:calibration )?bundles)"
        r"|what is the retention period for calibration bundles", normalized
    ):
        keys = ["retention"]
        response["answer"] = passages["retention"]["quote"]
    elif re.fullmatch(
        r"(?:where (?:is|can (?:i|we) find)|how do (?:i|we) find) "
        r"(?:the )?(?:original )?delivery (?:id|identifier|receipt)", normalized
    ):
        keys = ["locate", "requirement"]
        response["answer"] = passages["locate"]["quote"]
    elif re.fullmatch(
        r"(?:what (?:do (?:i|we) need|is (?:required|needed)) (?:for|to request)|how do (?:i|we) request)"
        r" (?:a |an )?(?:mica ferry )?(?:export )?retry|what does a retry require", normalized
    ):
        keys = ["requirement", "locate"]
        response["answer"] = passages["requirement"]["quote"]
        response["next"] = "Check the signatory register and obtain written approval before requesting a retry."
    elif re.fullmatch(
        r"what does (?:the vendor|mica ferry) (?:deliver|provide)|who delivers (?:the )?"
        r"(?:nightly )?calibration bundles|who is mica ferry|mica ferry", normalized
    ):
        keys = ["vendor"]
        response["answer"] = passages["vendor"]["quote"]
    else:
        tokens = set(re.findall(r"[a-z0-9]+", normalized))
        terms = {t for t in tokens if len(t) >= 4} - {"where", "what", "does", "mica", "ferry", "with", "when", "which"}
        matches = {key: len(terms.intersection(re.findall(r"[a-z0-9]+", p["quote"].lower())))
                   for key, p in passages.items()}
        keys = sorted((k for k in matches if matches[k]), key=matches.get, reverse=True)[:3]
        response.update({
            "status": "No match",
            "answer": "There is no reviewed answer to this question. Any related excerpts are leads.",
            "next": "Try one of the sample questions. If a fact is missing, ask the contracts desk for a dated source.",
        })
    response["sources"] = [passages[key] for key in keys]
    return response


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS revisions (
            id INTEGER PRIMARY KEY,
            recorded TEXT DEFAULT CURRENT_TIMESTAMP,
            has_reply INTEGER NOT NULL,
            excerpts TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS journal (
            id INTEGER PRIMARY KEY,
            recorded TEXT DEFAULT CURRENT_TIMESTAMP,
            revision INTEGER NOT NULL REFERENCES revisions(id),
            question TEXT NOT NULL,
            status TEXT NOT NULL,
            response TEXT NOT NULL
        );
    """)


def refresh(db, admit_reply=False, folder=ARCHIVE):
    latest = db.execute("SELECT id, has_reply, excerpts FROM revisions ORDER BY id DESC LIMIT 1").fetchone()
    included = admit_reply or bool(latest and latest[1])
    passages = read_excerpts(folder, included)
    encoded = json.dumps(passages, sort_keys=True)
    if latest and latest[2] == encoded:
        return latest[0], passages
    result = db.execute("INSERT INTO revisions (has_reply, excerpts) VALUES (?, ?)", (included, encoded))
    return result.lastrowid, passages


def recent_checks(db):
    rows = db.execute("SELECT id, question, status, revision FROM journal ORDER BY id DESC LIMIT 8")
    return [dict(zip(("id", "question", "status", "revision"), row)) for row in rows]


def request(path, question=None, *, admit_reply=False, folder=ARCHIVE, actor="desk/operator"):
    if question is not None:
        require(isinstance(question, str) and question.strip() and len(question) <= MAX_QUESTION, "Enter a short question")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    try:
        initialize(db)
        with db:
            db.execute("BEGIN IMMEDIATE")
            revision, passages = refresh(db, admit_reply, folder)
            if question is None:
                return {"ok": True, "revision": revision}
            result = lookup(question, passages)
            result["actor"] = actor
            db.execute("INSERT INTO journal (revision, question, status, response) VALUES (?,?,?,?)",
                       (revision, question, result["status"], json.dumps(result)))
            return {**result, "revision": revision, "question": question, "log": recent_checks(db),
                    "can_import": "roster" not in passages}
    finally:
        db.close()
