"""Run the native terminal workspace without a desktop or an attached terminal."""

import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time


SOURCE = Path(__file__).resolve().parents[1]
LANES = ("delivery", "discovery", "review")


def exercise(root: Path, binary: str) -> None:
    app = root / "project with spaces"
    app.mkdir()
    for script in SOURCE.glob("*.py"):
        shutil.copyfile(script, app / script.name)
    sys.path.insert(0, str(app))
    import start

    profile = start.project("studio", create=list(LANES))
    layout = profile.directory / "workspace.kdl"
    layout.write_text(start.layout(sys.executable, app / "console.py", LANES, profile),
                      encoding="utf-8")

    session = "ci-" + secrets.token_hex(6)
    env = {k: v for k, v in os.environ.items() if not k.startswith("ZELLIJ")}
    # Windows resolves its known folders through the user profile. Redirecting
    # USERPROFILE without a valid AppData tree breaks Zellij before startup.
    directories = {"ZELLIJ_SOCKET_DIR": "run", "ZELLIJ_CONFIG_DIR": "config"}
    if os.name != "nt":
        directories.update(HOME="home", XDG_RUNTIME_DIR="run", XDG_CONFIG_HOME="config",
                           XDG_CACHE_HOME="cache", XDG_DATA_HOME="data")
    for key, folder in directories.items():
        (root / folder).mkdir(mode=0o700, exist_ok=True)
        env[key] = str(root / folder)
    env["TERM"] = "xterm-256color"
    if os.name != "nt":
        env.setdefault("SHELL", "/bin/sh")

    def zellij(*args, capture=True):
        result = subprocess.run([binary, *args], cwd=app, env=env, timeout=20,
                                stdin=subprocess.DEVNULL, capture_output=capture, encoding="utf-8")
        if result.returncode:
            raise RuntimeError(f"Zellij {args} exited {result.returncode}. "
                               f"{result.stderr or result.stdout or 'See startup output above.'}")
        return result.stdout

    def action(*args):
        return zellij("--session", session, "action", *args)

    def wait_for(lane, *markers):
        deadline = time.monotonic() + 20
        while True:
            screen = action("dump-screen", "--pane-id", panes[lane], "--full")
            # dump-screen can omit whitespace at soft line wraps.
            compact = "".join(screen.split())
            if all("".join(marker.split()) in compact for marker in markers):
                return
            if time.monotonic() >= deadline:
                raise RuntimeError(f"{lane} never showed {markers}:\n{screen}")
            time.sleep(0.15)

    def send(lane, command):
        action("write-chars", "--pane-id", panes[lane], command)
        action("write", "--pane-id", panes[lane], "13")

    # Do not pass capture pipes to a persistent background server.
    zellij("--new-session-with-layout", str(layout), "attach", "--create-background",
           session, capture=False)
    try:
        # A background session can answer CLI requests before its tabs finish loading.
        deadline = time.monotonic() + 20
        while True:
            listing = json.loads(action("list-panes", "--json", "--tab", "--state"))
            tabs = sorted((p for p in listing if not p["is_plugin"]), key=lambda p: p["tab_position"])
            labels = [(p["tab_name"], p["title"]) for p in tabs]
            if labels == [(lane.capitalize(), f"studio/{lane}/operator") for lane in LANES]:
                break
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Unexpected tabs: {labels}")
            time.sleep(0.15)
        panes = {lane: f"terminal_{p['id']}" for lane, p in zip(LANES, tabs)}
        for lane in LANES:
            wait_for(lane, f"studio/{lane}/operator >")
        print("Verified tabs and prompts", labels)
        send("delivery", 'ask discovery "Ready for review?"')
        wait_for("delivery", "delivery/operator -> discovery", "#1")
        send("discovery", "inbox")
        wait_for("discovery", "Ready for review?")
        send("discovery", 'reply 1 "Ready to proceed."')
        wait_for("discovery", "discovery/operator -> delivery")
        send("delivery", "history")
        wait_for("delivery", "discovery/operator -> delivery", "Ready to proceed.")
        print("Verified delivery received the discovery reply in thread 1.")
    finally:
        zellij("kill-session", session)


if __name__ == "__main__":
    executable = shutil.which("zellij")
    if not executable:
        sys.exit("Install Zellij and put it on PATH to run the native smoke test.")
    # Keep Unix socket paths short even on macOS runners with long TMPDIR values.
    tmp = Path(tempfile.mkdtemp(prefix="zci-", dir=None if os.name == "nt" else "/tmp"))
    try:
        exercise(tmp, executable)
    finally:
        # Windows can retain process handles briefly after kill-session returns.
        deadline = time.monotonic() + 8
        while True:
            try:
                shutil.rmtree(tmp)
                break
            except OSError:
                if os.name != "nt" or time.monotonic() >= deadline:
                    raise
                time.sleep(0.2)
