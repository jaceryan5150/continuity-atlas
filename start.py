"""Launch the lane workspace, or replay the entire handoff in a temporary journal."""

import argparse
import json
from pathlib import Path, PurePath, PureWindowsPath
import shutil
import subprocess
import sys
import tempfile

import console
from desk import inbox_folder, serve
from projects import project
from workspace import dispatch


ROOT = Path(__file__).resolve().parent
STATE = ROOT / ".state"


def layout(executable, script, lanes, profile=None):
    """KDL arguments are quoted separately. No shell or command strings."""
    header = """layout {
    default_tab_template {
        pane size=1 borderless=true {
            plugin location="zellij:tab-bar"
        }
        children
        pane size=2 borderless=true {
            plugin location="zellij:status-bar"
        }
    }"""
    python = json.dumps(str(executable), ensure_ascii=False)
    # Keep the executable native. Zellij 0.44.3 can drop backslashes in quoted
    # script arguments on Windows, e.g. after extracting into a folder with spaces.
    path = script if isinstance(script, PurePath) else Path(script)
    target = json.dumps(path.as_posix(), ensure_ascii=False)
    pane_io = ' "--windows-pane"' if isinstance(path, PureWindowsPath) and path.is_absolute() else ""
    prefix = profile.name + "/" if profile else ""
    if profile:
        target += ' "--project" ' + json.dumps(profile.name)
    tabs = []
    for lane in lanes:
        focus = " focus=true" if lane == lanes[0] else ""
        tabs.append(f'''    tab name="{lane.capitalize()}"{focus} {{
        pane name="{prefix}{lane}/operator" command={python} {{
            args "-X" "utf8" {target} "{lane}"{pane_io}
        }}
    }}''')
    return "\n".join([header, *tabs, "}", ""])


def open_zellij(profile=None):
    binary = shutil.which("zellij")
    if not binary:
        raise ValueError("Zellij was not found on PATH. Run start.py without --zellij for browser tabs.")
    folder = profile.directory if profile else STATE
    lanes = profile.lanes if profile else console.LANES
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder / "workspace.kdl"
    path.write_text(layout(sys.executable, ROOT / "console.py", lanes, profile), encoding="utf-8")
    return subprocess.run([binary, "--new-session-with-layout", str(path)], cwd=ROOT).returncode


def tour(folder):
    """Use the operator API for each step so this doubles as an integration check."""
    def act(lane, action, **fields):
        return dispatch(folder / "desk.sqlite3", dict(lane=lane, action=action, **fields))

    opened = act("migration", "ask", destination="investigation", body="Who can approve a retry?")
    number = opened["threads"][0]["thread"]
    act("investigation", "check", thread=number)
    act("investigation", "admit")
    act("investigation", "check", thread=number)
    act("migration", "resolve", thread=number,
        body="Request written approval for this delivery. Keep the retry on hold.")
    recovered = act("migration", "history")["threads"]
    console.show(recovered)
    return recovered


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--zellij", action="store_true", help="launch the native terminal tabs")
    mode.add_argument("--tour", action="store_true", help="run the complete offline example and exit")
    mode.add_argument("--fresh", action="store_true", help="use disposable state for the browser session")
    mode.add_argument("--init", metavar="NAME", help="create a blank local project and exit")
    parser.add_argument("--local-model", action="store_true",
                        help="enable on-demand discovery with local Ollama in the sample browser workspace")
    parser.add_argument("--inbox", metavar="PATH", action="append",
                        help="check one folder of fictional documents from the sample browser workspace")
    parser.add_argument("--lanes", nargs="+", help="two or more labels for --init")
    parser.add_argument("--project", metavar="NAME", help="open an existing local project")
    args = parser.parse_args()
    if (args.local_model or args.inbox) and (args.project is not None or args.init is not None or args.zellij or args.tour):
        parser.error("--inbox and --local-model are available only in the sample browser workspace")
    if args.inbox and len(args.inbox) != 1:
        parser.error("Choose only one folder with --inbox")
    try:
        inbox = inbox_folder(args.inbox[0]) if args.inbox else None
    except (ValueError, OSError):
        parser.error("Use --inbox with one existing folder of fictional documents. Linked folders are unavailable.")
    if (args.init is None) != (args.lanes is None):
        parser.error("Use --init NAME with --lanes one two")
    if args.project is not None and (args.fresh or args.tour or args.init is not None):
        parser.error("Use --project NAME on its own or with --zellij")
    try:
        if args.init is not None:
            created = project(args.init, create=args.lanes)
            print("Created", created.name, "with lanes", ", ".join(created.lanes))
            print(f"Open with start.py --project {created.name} or add --zellij for terminal tabs.")
            return 0
        profile = project(args.project) if args.project is not None else None
        if args.zellij:
            return open_zellij(profile)
        if profile:
            serve(profile.directory / "console.sqlite3", "lanes", profile=profile)
            return 0
        if args.tour or args.fresh:
            with tempfile.TemporaryDirectory() as tmp:
                if args.tour:
                    tour(Path(tmp))
                else:
                    print("Temporary session. This session ends when you stop the server.")
                    serve(Path(tmp) / "desk.sqlite3", "lanes", temporary=True,
                          local_model=args.local_model, inbox=inbox)
        else:
            serve(STATE / "desk.sqlite3", "lanes", local_model=args.local_model, inbox=inbox)
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Workspace unavailable: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
