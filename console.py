"""Local, lane-addressed discussion for the observatory exercise."""
import argparse
import json
import re
import shlex
import sqlite3
import sys
from contextlib import closing, redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

from projects import project, valid_label
from research import MAX_QUESTION


BASE = ("operations", "investigation", "migration")


def lane_names(path):
    if not path.is_file():
        return BASE
    extra = json.loads(path.read_text(encoding="utf-8-sig"))
    if (not isinstance(extra, list) or len(extra) > 20
            or not all(map(valid_label, extra))
            or len(set((*BASE, *extra))) != len(BASE) + len(extra)):
        raise ValueError("Use up to 20 extra, unique lowercase lane labels in lanes.json.")
    return (*BASE, *extra)


LANES = lane_names(Path(__file__).with_name("lanes.json"))

DATABASE = Path(__file__).resolve().parent / ".state" / "console.sqlite3"


def connect(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY, parent INTEGER REFERENCES events(id),
            at TEXT NOT NULL, kind TEXT NOT NULL, sender TEXT NOT NULL,
            agent TEXT, destination TEXT NOT NULL, body TEXT NOT NULL, refs TEXT NOT NULL
        )
    """)
    return db


def identity(lane, agent):
    return f"{lane}/agent:{agent}" if agent else f"{lane}/operator"


def timeline(db, lane, thread=None):
    rows = db.execute("""
        SELECT *, coalesce(parent, id) AS thread FROM events
        WHERE (sender = ? OR destination = ?)
          AND (? IS NULL OR coalesce(parent, id) = ?)
        ORDER BY id
    """, (lane, lane, thread, thread))
    threads = {}
    for row in rows:
        event = dict(row)
        event["identity"] = identity(event["sender"], event["agent"])
        key = event["thread"]
        entry = threads.setdefault(key, {"thread": key, "status": "open", "events": []})
        if event["kind"] == "resolve":
            entry["status"] = "resolved"
        event["refs"] = json.loads(event["refs"])
        entry["events"].append(event)
    if thread is not None and thread not in threads:
        raise ValueError("No such thread in this lane.")
    return list(threads.values())


def research_command(lane, agent, cmd, path):
    """Route research from the investigation tab without forwarding private query history."""
    if lane != "investigation":
        raise ValueError("Send an addressed question to investigation for a source check.")
    from desk import recall
    from research import request

    if cmd.kind == "admit":
        if agent:
            raise ValueError("The investigation operator admits the simulated reply.")
        return request(path, admit_reply=True)
    if cmd.kind == "packet":
        return recall(path, cmd.record)
    answer = request(path, cmd.question, actor=identity(lane, agent))
    return recall(path, answer["log"][0]["id"])


def execute(db, lane, agent, cmd, *, desk_path=None):
    if desk_path is None:
        file = db.execute("PRAGMA database_list").fetchone()[2]
        desk_path = Path(file).with_name("desk.sqlite3")
    if cmd.kind == "check":
        if lane != "investigation" or agent:
            raise ValueError("The investigation operator starts a source check.")
        thread = timeline(db, lane, cmd.thread)[0]
        root = thread["events"][0]
        if thread["status"] != "open" or root["destination"] != lane:
            raise ValueError("Select an open question addressed to investigation.")
        packet = research_command(lane, "iris", argparse.Namespace(
            kind="lookup", question=root["body"]), desk_path)
        message = f"{packet['status']} · {packet['finding']} {packet['next']}".strip()
        reply = argparse.Namespace(kind="reply", thread=cmd.thread, body=message,
                                   ref=[f"desk-{packet['record']}", f"revision-{packet['revision']}"])
        # Conversation status is checked again under the write lock before posting.
        return execute(db, lane, "iris", reply, desk_path=desk_path)

    if cmd.kind in {"lookup", "packet", "admit"}:
        return research_command(lane, agent, cmd, desk_path)
    if cmd.kind in ("inbox", "history"):
        threads = timeline(db, lane, getattr(cmd, "thread", None))
        return [t for t in threads if cmd.kind == "history" or t["status"] == "open"]

    limit = MAX_QUESTION if cmd.kind == "ask" else 2000
    if not cmd.body.strip() or not cmd.body.isprintable() or len(cmd.body) > limit:
        raise ValueError(f"Use a single printable message of 1 to {limit} characters.")
    if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", ref) for ref in cmd.ref):
        raise ValueError("Use short reference labels, e.g. e09 or R-03.")

    # Serialize checking the last committed state and appending the next event.
    with db:
        db.execute("BEGIN IMMEDIATE")
        if cmd.kind == "ask":
            parent, destination = None, cmd.destination
            if lane == destination:
                raise ValueError("Choose a different lane.")
        else:
            parent = cmd.thread
            thread = timeline(db, lane, parent)[0]
            question = thread["events"][0]
            if thread["status"] == "resolved":
                raise ValueError("Thread already resolved.")
            if cmd.kind == "resolve" and (lane != question["sender"] or agent):
                raise ValueError("The operator in the originating lane resolves the question.")
            destination = (question["destination"] if lane == question["sender"]
                           else question["sender"])

        event = db.execute("""
            INSERT INTO events (parent, at, kind, sender, agent, destination, body, refs)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (parent, datetime.now(timezone.utc).isoformat(timespec="seconds"),
              cmd.kind, lane, agent, destination, cmd.body, json.dumps(cmd.ref)))
        return timeline(db, lane, parent or event.lastrowid)


def commands(interactive=False, profile=None):
    lanes = profile.lanes if profile else LANES
    parser = argparse.ArgumentParser(prog="" if interactive else "console.py")
    if not interactive:
        parser.epilog = "For a named project, put --project NAME before the lane."
        parser.add_argument("lane", choices=lanes)
        parser.add_argument("--windows-pane", action="store_true", help=argparse.SUPPRESS)
        parser.add_argument("--agent", help="self-declared handle, scoped to this lane")
    actions = parser.add_subparsers(dest="kind", required=interactive)
    if profile is None:
        actions.add_parser("check", help="run a source check on an incoming question").add_argument("thread", type=int)
        actions.add_parser("lookup", help="investigation only, check the archive").add_argument("question")
        actions.add_parser("packet", help="investigation only, recall a cited answer").add_argument("record", type=int)
        actions.add_parser("admit", help="investigation operator only, import simulated reply")
    actions.add_parser("inbox", help="open conversations involving this lane")
    actions.add_parser("history", help="include resolved conversations").add_argument(
        "thread", type=int, nargs="?")
    for kind in ("ask", "reply", "resolve"):
        sub = actions.add_parser(kind)
        if kind == "ask":
            sub.add_argument("destination", choices=lanes)
        else:
            sub.add_argument("thread", type=int)
        sub.add_argument("body", help="quote the message")
        sub.add_argument("--ref", action="append", default=[])
    return parser


def show(threads):
    if isinstance(threads, dict):
        if threads.get("ok"):
            print(f"Simulated reply admitted · revision {threads['revision']}")
            return
        print(f"desk-{threads['record']} · {threads['status']} · {threads['finding']}")
        for receipt in threads["citations"]:
            print(f"  {receipt['date']} · {receipt['locator']} · {receipt['quote']}")
        if threads["next"]:
            print(threads["next"])
        return
    if not threads:
        print("No matching conversations.")
    for thread in threads:
        print(f"\n#{thread['thread']}   {thread['status'].upper()}")
        for event in thread["events"]:
            sender = event["identity"]
            refs = " ".join(f"[{r}]" for r in event["refs"])
            print(f"  {event['at']}  {sender} -> {event['destination']}  {event['kind']} {refs}")
            print(f"    {event['body']}")


HELP = """
ask LANE "question" [--ref ID]    reply N "answer"    resolve N "decision"
inbox (or Enter)    history [N]    help    quit
Handles are self-declared. Keep sensitive data out of this workspace."""


def interact(db, lane, agent, profile=None, keyboard=None):
    parser = commands(interactive=True, profile=profile)
    lanes = profile.lanes if profile else LANES
    scope = profile.name if profile else "local exercise"
    prefix = profile.name + "/" if profile else ""
    instructions = "  /  ".join(lanes) + "     ·     " + scope + HELP
    if not profile and lane == "investigation":
        instructions += '\nlookup "question"    packet N    check N (Iris reply)    admit (simulated reply)'
    print(instructions)
    show(execute(db, lane, agent, parser.parse_args(["inbox"])))
    while True:
        try:
            prompt = f"\n{prefix}{identity(lane, agent)} > "
            if keyboard is None:
                line = input(prompt)
            else:
                print(prompt, end="", flush=True)
                line = keyboard.readline()
                if not line:
                    raise EOFError
            words = shlex.split(line) or ["inbox"]
            if words == ["quit"]:
                return
            if words == ["help"]:
                print(instructions)
                continue
            show(execute(db, lane, agent, parser.parse_args(words)))
        except (EOFError, KeyboardInterrupt):
            print()
            return
        except SystemExit:  # argparse has already displayed usage
            continue
        except (OSError, ValueError, sqlite3.Error, KeyError, TypeError, OverflowError) as exc:
            print(exc)


def main(argv=None, path=DATABASE):
    words = list(sys.argv[1:] if argv is None else argv)
    try:
        profile = None
        if words[:1] == ["--project"]:
            if len(words) < 2:
                raise ValueError("Provide a project name before the lane.")
            profile = project(words[1])
            words = words[2:]
            path = profile.directory / "console.sqlite3"
        args = commands(profile=profile).parse_args(words)
        if args.agent is not None and not valid_label(args.agent):
            raise ValueError("Use a lowercase handle starting with a letter (max 31).")
        with closing(connect(path)) as db:
            if args.kind:
                result = execute(db, args.lane, args.agent, args)
                field = "evidence" if isinstance(result, dict) else "threads"
                response = {"identity": identity(args.lane, args.agent), field: result}
                if profile:
                    response["project"] = profile.name
                print(json.dumps(response))
            elif args.windows_pane and sys.platform == "win32":
                # A detached Windows launcher can pass empty standard streams.
                # Read and write this pane's console only for a generated layout.
                with (open("CONIN$", "r", encoding="utf-8") as keyboard,
                      open("CONOUT$", "w", encoding="utf-8", buffering=1) as screen,
                      redirect_stdout(screen), redirect_stderr(screen)):
                    interact(db, args.lane, args.agent, profile, keyboard)
            else:
                interact(db, args.lane, args.agent, profile)
    except (ValueError, OSError, sqlite3.Error, KeyError, TypeError, OverflowError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
