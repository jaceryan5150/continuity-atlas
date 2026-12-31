"""Build an offline exercise and the requested shift handoff from a local case."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import tempfile

from atlas import Case, timestamp
import validate


ROOT = Path(__file__).resolve().parent


def review_digest(row, snapshot):
    """Bind copy to the supporting event history, including captured source digests."""
    packet = {"bulletin": row, "evidence": snapshot["events"]}
    encoded = json.dumps(packet, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def approved_updates(folder, snapshot):
    """Publish only previously reviewed copy for the exact checkpoint and decision."""
    approvals = folder / "updates.json"
    if not approvals.exists():
        return []
    public = []
    for entry in json.loads(approvals.read_text(encoding="utf-8")):
        row = {key: entry[key] for key in ("at", "released", "message")}
        if (row["at"] == snapshot["at"] and row["released"] is snapshot["released"]
                and entry.get("reviewer") and entry.get("digest") == review_digest(row, snapshot)):
            public.append(row)
    return public


def render(case, step, away):
    template = (ROOT / "web/page.html").read_text(encoding="utf-8")
    replay = {**case.replay(), "step": step, "away": away}
    data = json.dumps(replay, separators=(",", ":")).replace("<", r"\u003c")
    return (template.replace("/* STYLE */", (ROOT / "web/style.css").read_text(encoding="utf-8"))
            .replace("/* APP */", (ROOT / "web/app.js").read_text(encoding="utf-8"))
            .replace("/* CASE */", data))


def judgment_frames(case):
    """Expose only observations through each checkpoint and the authored exercise prompt."""
    rounds = []
    for step, checkpoint in enumerate(case.steps, start=1):
        snapshot = case.snapshot(step)
        if "decision" in checkpoint or step == len(case.steps):
            rounds.append({key: snapshot[key] for key in ("at", "events", "queue", "decision")
                           if key in snapshot})
    return rounds


def render_judgment(case):
    screen = (ROOT / "web/judgment.html").read_text(encoding="utf-8")
    css = "\n".join((ROOT / "web" / name).read_text(encoding="utf-8")
                    for name in ("style.css", "judgment.css"))
    context = {key: {"name": task["name"], "requires": task["requires"]}
               for key, task in case.actions.items()}
    content = {"name": case.name, "rounds": judgment_frames(case), "work": context}
    content["edition"] = hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()
    # Additional labels explain existing tasks. Keep earlier decision records importable.
    content["responsibilities"] = {key: {"owner": item["owner"], "test": item["test"]}
                                   for key, item in case.actions.items()}
    encoded = json.dumps(content, separators=(",", ":")).replace("<", r"\u003c")
    return (screen.replace("/* STYLE */", css)
            .replace("/* APP */", (ROOT / "web/judgment.js").read_text(encoding="utf-8"))
            .replace("/* CASE */", encoded))


def write_plan(snapshot, path):
    with path.open("w", newline="", encoding="utf-8") as output:
        table = csv.writer(output)
        table.writerow(["checkpoint_utc", "id", "action", "workstream", "state", "owner",
                        "assigned_to", "waiting_for", "acceptance_test", "proof", "verified_by"])
        for task in snapshot["work"].values():
            operator = "" if task["proof"] else task["assigned"] or "Uncovered"
            table.writerow([snapshot["at"], task["id"], task["name"], task["lane"], task["state"],
                            task["owner"], operator, " | ".join(task["pending"]),
                            task["test"], task["proof"], task["verified_by"]])


def handoff(snapshot):
    work = snapshot["work"]
    lines = [f"# Shift handoff · {snapshot['at']}", ""]
    if snapshot["away"]:
        lines.extend(["The lead is away for this shift. Assignments reflect demonstrated cover.", ""])
    if snapshot["released"]:
        lines.append("Release approved. The checks below record the accepted results.")
    else:
        lines.append("Release pending. Start with the following independent checks.\n")
        for key in snapshot["frontier"]:
            item = work[key]
            lines.append(f"- **{item['name']}** · {item['assigned'] or 'Needs cover'} · {item['test']}")
    for lane in sorted({item["lane"] for item in work.values()}):
        lines.extend(["", f"## {lane}", ""])
        for item in work.values():
            if item["lane"] != lane:
                continue
            if item["proof"]:
                next_step = f"Verified by {item['verified_by']} · {item['proof']}"
            else:
                waiting = ", ".join(work[key]["name"] for key in item["pending"])
                next_step = f"{item['assigned'] or 'Needs cover'} · {item['test']}"
                if waiting:
                    next_step += f" Waiting for {waiting}."
                if item["last"] in ("fail", "unknown"):
                    next_step += f" Last result · {item['last']}."
            trail = [event for event in item["receipts"] if event != item["proof"]]
            detail = f"- **{item['name']}** · {next_step}"
            if trail:
                detail += "  \n  Related evidence · " + ", ".join(trail)
            elif not item["proof"]:
                detail += " No direct evidence yet."
            lines.append(detail)
    lines.extend(["", "## Evidence index", ""])
    for event in snapshot["events"]:
        summary = [event["id"], event["at"], event["source"]]
        if event.get("result"):
            summary.append(event["result"])
        if event.get("ticket"):
            summary.append(event["ticket"] + " " + event["state"])
        summary.append(event["note"])
        for field, frames in event.get("differences", {}).items():
            if frames:
                summary.append(field + " " + ", ".join(frames))
        lines.append("- " + " · ".join(summary))
    return "\n".join(lines) + "\n"


def build(folder, destination, step, away):
    case = Case(folder)
    snapshot = case.snapshot(step, away)
    html = render(case, step, away)
    approved = approved_updates(folder, snapshot)
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination) as temp:
        staging = Path(temp)
        (staging / "index.html").write_text(html, encoding="utf-8")
        (staging / "judgment.html").write_text(render_judgment(case), encoding="utf-8")
        write_plan(snapshot, staging / "shift.csv")
        (staging / "handoff.md").write_text(handoff(snapshot), encoding="utf-8")
        (staging / "bulletin.json").write_text(json.dumps(approved, indent=2) + "\n", encoding="utf-8")
        validate.check(staging, case, snapshot, approved)
        for artifact in staging.iterdir():
            artifact.replace(destination / artifact.name)
    return snapshot


def render_welcome():
    """Use exactly the same reviewed excerpts and answers as the live sample."""
    import research

    question = "Who can approve sending the file again?"
    sample = {stage: research.lookup(question, research.read_excerpts(research.ARCHIVE, include))
              for stage, include in (("before", False), ("after", True))}
    template = (ROOT / "web/welcome.html").read_text(encoding="utf-8")
    return template.replace("/* SAMPLE */", json.dumps(sample).replace("<", r"\u003c"))


def refresh_demos():
    from discovery import render_discovery
    from evaluation import render_comparison
    from trial import render_trial
    from sample import render_sample
    from questions import render_questions

    welcome = render_welcome()
    morning = render_questions()
    discovery = render_discovery()
    comparison = render_comparison()
    trial = render_trial()
    sample = render_sample()
    destination = ROOT / "demo"
    destination.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        build(ROOT / "case", Path(temp), 2, False)
        for name in ("index.html", "judgment.html"):
            html = (Path(temp) / name).read_text(encoding="utf-8")
            (destination / name).write_text(html, encoding="utf-8", newline="\n")
    (destination / "questions.html").write_text(morning, encoding="utf-8", newline="\n")
    (destination / "discovery.html").write_text(discovery, encoding="utf-8", newline="\n")
    (destination / "comparison.html").write_text(comparison, encoding="utf-8", newline="\n")
    (destination / "trial.html").write_text(trial, encoding="utf-8", newline="\n")
    (destination / "sample.html").write_text(sample, encoding="utf-8", newline="\n")
    (ROOT / "START HERE.html").write_text(welcome, encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, default=ROOT / "case", help="trusted synthetic case folder")
    parser.add_argument("--out", type=Path, default=ROOT / "build")
    parser.add_argument("--step", type=int, default=2, help="checkpoint for the shift plan and bulletin")
    parser.add_argument("--away", action="store_true", help="model the lead leaving at the selected checkpoint")
    parser.add_argument("--refresh-demos", action="store_true",
                        help="regenerate only the eight bundled examples from the standard sample")
    args = parser.parse_args()
    try:
        if args.refresh_demos:
            if args.case != ROOT / "case" or args.out != ROOT / "build" or args.step != 2 or args.away:
                parser.error("--refresh-demos uses only the bundled case and default options")
            refresh_demos()
            return
        data = build(args.case, args.out, args.step, args.away)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f"Build refused: {exc}\n")
    print(timestamp(data["at"]).strftime("%d %b %Y %H:%M UTC"), "·", data["title"])
    print("Release", "approved" if data["released"] else "pending")
    for key in data["frontier"]:
        item = data["work"][key]
        print(f"{item['name']} · {item['assigned'] or 'Uncovered'} · {item['test']}")
    scenario = "away" if args.away else "staffed"
    print(f"Rehearse {(args.out / 'judgment.html').resolve().as_uri()}")
    print(f"Open {(args.out / 'index.html').resolve().as_uri()}#{args.step}/{scenario}")


if __name__ == "__main__":
    main()
