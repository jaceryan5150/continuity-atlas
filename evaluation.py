"""Reproduce the reviewed shuttle comparison offline, with no new model calls."""

import json
from pathlib import Path

from atlas import require
import discovery
import library
import tracking


WEB = Path(__file__).resolve().parent / "web"

# Changing a reviewed input requires an explicit review of the exercise, even
# if someone also regenerated the corresponding discovery or arrival manifest.
FIRST_READING = "373ac6ab6799402139f562134e52f7e429084e5476cdbcfab1ccf1dbd4642a31"
DISTINCT_DOCUMENTS = "1689a51a436ea9e7d76670bb82664be3aaa394514112a6a2f25f305b69a0d225"
SHUTTLE_ITEM = "7268944ed78a8c7ac685f1de69633a0f3e2fbbff0d77a8bb2dd825dc9eb5b06e"
# Each digest includes the original file hash, extracted text and visible metadata.
UPDATE_FIELDS = ("file", "sha256", "text", "kind", "title", "date")
UPDATES = (
    (0, "01-overtime.pdf", "a25a9e446bb2df6e6ee5f6e03e7b2b771fb2e4a710cbb8ce1a84b4e38435d50e"),
    (2, "03-van.eml", "e3c74b862f05f7922b44d267b7a211e8e47f8ad45db5e3f312a44def2826c03c"),
    (3, "04-forward.eml", "ad8889b8c326d3596a5dbdfd1c81901f2967e79cc4325ce090e2030998026dbb"),
    (4, "05-withdrawal.md", "056817b75495f04122bf5b0490736406c36b320360794b28c3f70f5679c1e01d"),
)


def _comparison():
    records = library.load()
    snapshot = json.loads(discovery.SNAPSHOT.read_text(encoding="utf-8"))
    discovery.verify_snapshot(records, snapshot)
    first = snapshot["first"]
    require(first["items"] and discovery.digest(first["items"][0]) == SHUTTLE_ITEM,
            "Review the saved shuttle question before using it for comparison")
    documents = discovery.distinct(records)
    require(discovery.digest(first) == FIRST_READING and discovery.digest(documents) == DISTINCT_DOCUMENTS,
            "Review the original comparison documents and model reading")

    arrivals = tracking.setup(first, records)["arrivals"]
    updates = []
    for index, filename, expected in UPDATES:
        require(index < len(arrivals) and arrivals[index]["file"] == filename,
                "Review the order of the shuttle updates")
        record = {key: arrivals[index][key] for key in UPDATE_FIELDS}
        require(discovery.digest(record) == expected, f"Review the comparison evidence for {filename}")
        updates.append(record)

    case = {"documents": documents, "ai": first["items"][0], "model": first["model"],
            "model_hash": first["model_hash"], "sources": first["sources"], "updates": updates}
    rubric = (WEB / "value.js").read_text(encoding="utf-8")
    require(rubric.count("/* MONEY */") == 1, "Check the comparison estimate placeholder")
    money = (WEB / "money.js").read_text(encoding="utf-8")
    rubric = rubric.replace("/* MONEY */", money.removesuffix("\n"))
    case["edition"] = discovery.digest({**case, "rubric": rubric})
    return case, rubric


def comparison_data():
    """Return exactly the evidence and saved question available for this comparison."""
    return _comparison()[0]


def render_comparison():
    """Embed the same scoring code used to identify this edition."""
    case, rubric = _comparison()
    template = (WEB / "comparison.html").read_text(encoding="utf-8")
    require(all(template.count(marker) == 1 for marker in ("/* STYLE */", "/* APP */", "/* CASE */")),
            "Check the comparison page template")
    css = "\n".join((WEB / name).read_text(encoding="utf-8") for name in ("discovery.css", "comparison.css"))
    app = rubric + "\n" + (WEB / "comparison.js").read_text(encoding="utf-8")
    encoded = json.dumps(case, separators=(",", ":")).replace("<", r"\u003c")
    return template.replace("/* STYLE */", css).replace("/* APP */", app).replace("/* CASE */", encoded)
