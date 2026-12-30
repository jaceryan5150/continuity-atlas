"""Launch the lane workspace, or replay the entire handoff in a temporary journal."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import console
from desk import serve
from workspace import dispatch


ROOT = Path(__file__).resolve().parent
STATE = ROOT / ".state"


def layout(executable, script, lanes):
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
    target = json.dumps(str(script), ensure_ascii=False)
    tabs = []
    for lane in lanes:
        focus = " focus=true" if lane == "operations" else ""
        tabs.append(f'''    tab name="{lane.capitalize()}"{focus} {{
        pane name="{lane}/operator" command={python} {{
            args "-X" "utf8" {target} "{lane}"
        }}
    }}''')
    return "\n".join([header, *tabs, "}", ""])


def open_zellij():
    binary = shutil.which("zellij")
    if not binary:
        raise ValueError("Zellij was not found on PATH. Run start.py without --zellij for browser tabs.")
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = STATE / "workspace.kdl"
    path.write_text(layout(sys.executable, ROOT / "console.py", console.LANES), encoding="utf-8")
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
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--zellij", action="store_true", help="launch the native terminal tabs")
    mode.add_argument("--tour", action="store_true", help="run the complete offline example and exit")
    mode.add_argument("--fresh", action="store_true", help="use disposable state for the browser session")
    args = parser.parse_args()
    try:
        if args.zellij:
            return open_zellij()
        if args.tour or args.fresh:
            with tempfile.TemporaryDirectory() as tmp:
                if args.tour:
                    tour(Path(tmp))
                else:
                    print("Temporary session. This session ends when you stop the server.")
                    serve(Path(tmp) / "desk.sqlite3", "lanes")
        else:
            serve(STATE / "desk.sqlite3", "lanes")
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Workspace unavailable: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
