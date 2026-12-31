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


def wait_for_tabs(action, timeout=20):
    """The background server can accept a request before it returns a pane list."""
    expected = [(lane.capitalize(), f"studio/{lane}/operator") for lane in LANES]
    deadline = time.monotonic() + timeout
    attempts = 0
    while True:
        attempts += 1
        result = action("list-panes", "--json", "--tab", "--state", check=False)
        issue = "command failed"
        if result.returncode == 0:
            try:
                listing = json.loads(result.stdout)
                if not isinstance(listing, list):
                    raise ValueError("expected a JSON array")
                tabs = sorted((p for p in listing if not p["is_plugin"]),
                              key=lambda p: p["tab_position"])
                labels = [(p["tab_name"], p["title"]) for p in tabs]
                if labels == expected and all("id" in p for p in tabs):
                    return tabs
                issue = f"unexpected tabs {labels!r}"
            except (ValueError, KeyError, TypeError) as error:
                issue = f"invalid pane listing ({type(error).__name__}: {error})"
        detail = (f"Zellij list-panes attempt {attempts}: {issue}. "
                  f"Exit {result.returncode}, stdout={result.stdout[:500]!r}, "
                  f"stderr={result.stderr[:500]!r}")
        if time.monotonic() >= deadline:
            raise RuntimeError(detail)
        if attempts == 1:
            print(f"Waiting for startup. {detail}", flush=True)
        time.sleep(0.15)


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
    env["PYTHONUNBUFFERED"] = "1"
    if os.name != "nt":
        env.setdefault("SHELL", "/bin/sh")

    def zellij(*args, capture=True, check=True):
        result = subprocess.run([binary, *args], cwd=app, env=env, timeout=20,
                                stdin=subprocess.DEVNULL, capture_output=capture, encoding="utf-8")
        if check and result.returncode:
            raise RuntimeError(f"Zellij {args} exited {result.returncode}. "
                               f"{result.stderr or result.stdout or 'See startup output above.'}")
        return result

    def action(*args, check=True):
        return zellij("--session", session, "action", *args, check=check)

    def wait_for(lane, *markers):
        deadline = time.monotonic() + 20
        refreshed = False
        while True:
            screen = action("dump-screen", "--pane-id", panes[lane], "--full").stdout
            # dump-screen can omit whitespace at soft line wraps.
            compact = "".join(screen.split())
            if all("".join(marker.split()) in compact for marker in markers):
                return
            if not refreshed and not compact and time.monotonic() > deadline - 17:
                # Enter asks our console to redraw its inbox and prompt.
                action("write", "--pane-id", panes[lane], "13")
                refreshed = True
            if time.monotonic() >= deadline:
                state = action("list-panes", "--json", "--tab", "--state", check=False)
                print("Journal created:", (profile.directory / "console.sqlite3").is_file())
                print("Pane state:", state.stdout[:3500], flush=True)
                raise RuntimeError(f"{lane} never showed {markers}: {screen.strip()!r}")
            time.sleep(0.15)

    def send(lane, command):
        action("write-chars", "--pane-id", panes[lane], command)
        action("write", "--pane-id", panes[lane], "13")

    # Do not pass capture pipes to a persistent background server.
    zellij("--new-session-with-layout", str(layout), "attach", "--create-background",
           session, capture=False)
    try:
        tabs = wait_for_tabs(action)
        panes = {lane: f"terminal_{p['id']}" for lane, p in zip(LANES, tabs)}
        for lane in LANES:
            wait_for(lane, f"studio/{lane}/operator >")
        print("Verified tabs and prompts", [p["title"] for p in tabs])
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
        # After kill-session the server can still remove its own pane directories.
        # Windows may also retain process handles briefly.
        deadline = time.monotonic() + 8
        while True:
            try:
                shutil.rmtree(tmp)
                break
            except OSError as error:
                if not tmp.exists() and isinstance(error, FileNotFoundError):
                    break
                if (os.name != "nt" and not isinstance(error, FileNotFoundError)) or time.monotonic() >= deadline:
                    raise
                time.sleep(0.2)
