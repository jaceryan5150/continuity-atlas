"""A complete fictional study. Reuse the live scoring and financial arithmetic."""

import json
from pathlib import Path

from atlas import require
from discovery import digest
import trial_cases


ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
SCRIPT = ROOT / "examples/sample.json"
# The narrative, reference answers and time example are reviewed as one edition.
EDITION = "7be8e59606859ce03862990f13f2cc62e080ba4a0f3bd269ec203265f5326c0d"


def sample_data():
    data = {"cases": trial_cases.load(), "script": json.loads(SCRIPT.read_text(encoding="utf-8"))}
    require(digest(data) == EDITION, "Review the completed example, walkthrough and study records together")
    return data


def render_sample():
    def join(*files):
        return "\n".join((WEB / file).read_text(encoding="utf-8") for file in files)

    page = join("sample.html")
    for marker, text in (
        ("/* STYLE */", join("discovery.css", "sample.css")),
        ("/* APP */", join("trial-engine.js", "money.js", "sample.js")),
        ("/* DATA */", json.dumps(sample_data(), separators=(",", ":")).replace("<", r"\u003c")),
    ):
        require(page.count(marker) == 1, f"Check completed study marker {marker}")
        page = page.replace(marker, text)
    return page
