"""Read back the staged deliverables against the supplied replay and approval decisions."""

import csv
import json
from pathlib import Path
import tempfile

from atlas import Case, require


def unique_fields(pairs):
    row = dict(pairs)
    require(len(row) == len(pairs), "Duplicate JSON field")
    return row


def exact(actual, expected):
    # Ordinary Python equality would allow 0 in place of false.
    return json.dumps(actual, sort_keys=True, allow_nan=False) == json.dumps(
        expected, sort_keys=True, allow_nan=False)


def embedded(path, element):
    page = path.read_text(encoding="utf-8")
    marker = f'<script type="application/json" id="{element}">'
    require(page.count(marker) == 1, f"Missing or repeated model in {path.name}")
    payload, end, _ = page.partition(marker)[2].partition("</script>")
    require(end and "<" not in payload, f"Invalid model boundary in {path.name}")
    return json.loads(payload, object_pairs_hook=unique_fields)


def check(folder: Path, case: Case, snapshot: dict, approved: list) -> None:
    """Refuse a mismatched artifact before any previous deliverable is replaced."""
    try:
        public = json.loads((folder / "bulletin.json").read_text(encoding="utf-8"),
                            object_pairs_hook=unique_fields)
        require(isinstance(public, list) and all(
            isinstance(row, dict) and set(row) == {"at", "released", "message"}
            and type(row["released"]) is bool and isinstance(row["at"], str)
            and isinstance(row["message"], str) for row in public)
            and exact(public, approved), "Unexpected or unapproved bulletin.json content")

        with (folder / "shift.csv").open(encoding="utf-8", newline="") as source:
            rows = list(csv.reader(source, strict=True))
        columns = ["checkpoint_utc", "id", "action", "workstream", "state", "owner",
                   "assigned_to", "waiting_for", "acceptance_test", "proof", "verified_by"]
        work = snapshot["work"]
        require(len(rows) == len(work) + 1 and rows[0] == columns, "Invalid shift.csv table")
        for row, (key, task) in zip(rows[1:], work.items()):
            assigned = "" if task["proof"] else task["assigned"] or "Uncovered"
            require(row == [snapshot["at"], key, task["name"], task["lane"], task["state"],
                            task["owner"], assigned, " | ".join(task["pending"]), task["test"],
                            task["proof"] or "", task["verified_by"] or ""],
                    f"Incorrect shift.csv entry for {key}")

        lines = (folder / "handoff.md").read_text(encoding="utf-8").splitlines()
        require(lines and lines[0] == f"# Shift handoff · {snapshot['at']}"
                and lines.count("## Evidence index") == 1, "Invalid handoff.md header")
        entries = lines[lines.index("## Evidence index") + 1:]
        require(entries and entries[0] == "" and
                [line.split(" · ", 2)[:2] for line in entries[1:]] ==
                [["- " + e["id"], e["at"]] for e in snapshot["events"]],
                "Incorrect handoff.md evidence index")

        model = embedded(folder / "index.html", "case")
        step = model["step"]
        require(type(step) is int and 1 <= step <= len(case.steps)
                and case.steps[step - 1]["at"] == snapshot["at"]
                and model["away"] is snapshot["away"]
                and exact(model["steps"][step - 1][int(model["away"])], snapshot),
                "Incorrect index.html scenario")

        exercise = embedded(folder / "judgment.html", "scenario")
        responsibilities = {key: {field: task[field] for field in ("owner", "test")}
                            for key, task in case.actions.items()}
        require(exact(exercise["responsibilities"], responsibilities), "Incorrect judgment.html responsibilities")
        rounds = exercise["rounds"]
        checkpoints = [s for s in case.steps if "decision" in s or s is case.steps[-1]]
        require(len(rounds) == len(checkpoints), "Incorrect judgment.html round count")
        for frame, checkpoint in zip(rounds, checkpoints):
            cutoff = checkpoint["at"]
            require(frame["at"] == cutoff and exact(frame["events"],
                    [e for e in case.events if e["at"] <= cutoff]),
                    f"Incorrect judgment.html evidence at {cutoff}")
    except (OSError, csv.Error, KeyError, TypeError, IndexError) as exc:
        raise ValueError(f"Unreadable staged output: {exc}") from exc


def main():
    from run import approved_updates, build

    source = Path(__file__).resolve().parent / "case"
    case = Case(source)
    for step in range(1, len(case.steps) + 1):
        for away in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                snapshot = build(source, Path(tmp), step, away)
                check(Path(tmp), case, snapshot, approved_updates(source, snapshot))
            print(f"Verified checkpoint {step} ({'away' if away else 'staffed'})")


if __name__ == "__main__":
    main()
