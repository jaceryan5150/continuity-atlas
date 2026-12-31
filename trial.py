"""Build the offline coordinator with a separate, blank participant template."""

import json
from pathlib import Path

from atlas import require
from discovery import digest
import trial_cases


WEB = Path(__file__).resolve().parent / "web"


def render_trial():
    def read(name):
        return (WEB / name).read_text(encoding="utf-8")

    def fill(page, marker, text):
        require(page.count(marker) == 1, f"Check trial template marker {marker}")
        return page.replace(marker, text)

    style = read("discovery.css") + "\n" + read("trial.css")
    template = fill(read("trial-role.html"), "/* STYLE */", style)
    template = fill(template, "/* APP */", read("trial-role.js"))
    require(template.count("/* TASK */") == 1, "Check participant template")
    data = {"template": template, "cases": trial_cases.load()}
    engine = read("trial-engine.js")
    data["edition"] = digest({**data, "engine": engine})
    encoded = json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    page = fill(read("trial.html"), "/* STYLE */", style)
    page = fill(page, "/* APP */", engine + "\n" + read("trial.js"))
    return fill(page, "/* BANK */", encoded)
