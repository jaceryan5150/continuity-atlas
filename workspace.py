"""Translate a fixed set of browser actions into local console operations."""

from argparse import Namespace
from contextlib import closing
from pathlib import Path

import console


FIELDS = {
    "history": set(),
    "ask": {"destination", "body"},
    "reply": {"thread", "body"},
    "resolve": {"thread", "body"},
    "check": {"thread"},
    "admit": set(),
}


def dispatch(database: Path, data: dict) -> dict:
    """Accept only operator actions. Keep both journals in the selected state directory."""
    if not isinstance(data, dict):
        raise ValueError("Expected a lane action.")
    lane, action = data.get("lane"), data.get("action")
    if not isinstance(lane, str) or lane not in console.LANES:
        raise ValueError("Unknown lane.")
    if not isinstance(action, str) or action not in FIELDS:
        raise ValueError("Unknown action.")
    if set(data) != {"lane", "action"} | FIELDS[action]:
        raise ValueError("Unexpected or missing fields for this action.")
    if action in {"admit", "check"} and lane != "investigation":
        raise ValueError("Only the investigation lane can check or admit evidence.")
    if action == "ask":
        dest = data["destination"]
        if not isinstance(dest, str) or dest not in console.LANES or dest == lane:
            raise ValueError("Choose a different destination lane.")
    if "thread" in data:
        number = data["thread"]
        if type(number) is not int or not 1 <= number < 2**63:
            raise ValueError("Expected a positive thread number.")
    if "body" in data:
        body = data["body"]
        limit = console.MAX_QUESTION if action == "ask" else 2000
        if not isinstance(body, str) or len(body) > limit or not body.strip() or not body.isprintable():
            raise ValueError(f"Use one printable line of 1 to {limit} characters.")

    cmd = Namespace(kind=action, ref=[], **{key: data[key] for key in FIELDS[action]})
    with closing(console.connect(database.with_name("console.sqlite3"))) as db:
        result = console.execute(db, lane, None, cmd, desk_path=database)
    field = "evidence" if isinstance(result, dict) else "threads"
    return {"identity": console.identity(lane, None), "lanes": list(console.LANES), field: result}
