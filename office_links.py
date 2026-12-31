"""Reviewed connections between one transport withdrawal and four office responsibilities."""

import json
import re
from pathlib import Path

from atlas import require
from discovery import digest
import intake
import library


ROOT = Path(__file__).resolve().parent
OFFICE = ROOT / "office"
RULES = ROOT / "examples/office.json"


def office_data():
    """Read only named records. A changed policy or triggering receipt needs a new review."""
    review = json.loads(RULES.read_text(encoding="utf-8"))
    for expected in [review["trigger"], *review["files"].values()]:
        require(isinstance(expected, str) and re.fullmatch("[0-9a-f]{64}", expected), "Invalid office digest")
    library._read(ROOT / "arrivals/05-withdrawal.md", review["trigger"])
    require(OFFICE.is_dir() and not OFFICE.is_symlink(), "Check the fictional office folder")
    sources = {}
    for name, expected in review["files"].items():
        path = OFFICE / name
        require(path.name == name and path.suffix in (".md", ".eml"), "Invalid office source")
        content = library._read(path, expected)
        sources[name] = intake._extract(OFFICE, path, content, expected, library.KINDS[path.suffix])
    reply = sources.pop(review["reply"])
    for edge in review["edges"].values():
        require(edge["source"] in sources and edge["kind"] in ("Documented", "Inferred", "Missing"),
                "Check the office connection and its original source")
    data = {"trigger": review["trigger"], "sources": sources, "reply": reply, "edges": review["edges"]}
    return {**data, "version": digest(data)}
