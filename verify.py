"""A local worker that posts a measured comparison to a selected discussion."""

import argparse
from pathlib import Path

from atlas import Case
import console


def finding(snapshot):
    """Describe a result computed by the replay, never infer it from a ticket or chat text."""
    event = next((item for item in reversed(snapshot["events"])
                  if item["kind"] == "comparison" and item["action"] == "compare"), None)
    if event is None:
        raise ValueError("The selected checkpoint has no file comparison yet.")
    counts = ", ".join(f"{name} ({count} rows)" for name, count in zip(event["files"], event["sizes"]))
    detail = ". ".join(f"{key.capitalize()} {', '.join(values)}"
                       for key, values in event["differences"].items() if values)
    if not detail:
        detail = "The frame identities and values match"
    proof = snapshot["work"]["compare"]["proof"]
    status = "accepted" if proof == event["id"] else "pending"
    release = "approved" if snapshot["released"] else "pending"
    message = (f"Observatory exercise at {snapshot['at']}. Compared {counts}. {detail}. "
               f"Reconciliation {status}. Catalogue release {release}.")
    return message, [event["id"], *(event["digests"][name] for name in event["files"])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", help="use a named project instead of the example workspace")
    parser.add_argument("lane")
    parser.add_argument("thread", type=int)
    parser.add_argument("--step", required=True, type=int, choices=range(1, 5))
    args = parser.parse_args()
    try:
        case = Case(Path(__file__).resolve().parent / "case")
        message, refs = finding(case.snapshot(args.step))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"No finding posted: {exc}\n")
    prefix = [] if args.project is None else ["--project", args.project]
    command = [*prefix, args.lane, "--agent", "verifier", "reply", str(args.thread), message]
    for ref in refs:
        command.extend(["--ref", ref])
    return console.main(command)


if __name__ == "__main__":
    raise SystemExit(main())
