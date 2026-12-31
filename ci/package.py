"""Build a portable source ZIP and exercise the native launcher after extraction."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
FOLDER = "continuity-atlas"
HOST = {"win32": "windows", "darwin": "macos", "linux": "linux"}.get(sys.platform)
LAUNCHERS = {"windows": "atlas.cmd", "macos": "atlas.command", "linux": "atlas.sh"}

# Never walk the checkout. Local conversations, custom lanes and unrelated files stay private.
FILES = """
LICENSE README.md observatory.kdl demo/questions.html demo/index.html demo/judgment.html demo/discovery.html demo/comparison.html demo/trial.html demo/sample.html
atlas.py console.py desk.py discovery.py library.py projects.py questions.py research.py run.py start.py validate.py verify.py workspace.py
archive/catalogue.json archive/former.eml archive/notebook.md archive/reply.eml
archive/terms.pdf archive/terms.txt
case/events.jsonl case/first_read.csv case/instrument.csv case/mission.json
case/morning.json case/replay.csv case/updates.json
ci/get_zellij.py ci/package.py ci/rehearsal_smoke.py ci/zellij_smoke.py
corpus/index.json corpus/d01.pdf corpus/d01.txt corpus/d02.eml corpus/d03.md
corpus/d04.pdf corpus/d04.txt corpus/d05.md corpus/d06.eml corpus/d07.pdf corpus/d07.txt
corpus/d08.eml corpus/d09.md corpus/d10.eml corpus/d11.pdf corpus/d11.txt corpus/d12.md
corpus/d13.pdf corpus/d13.txt corpus/d14.eml corpus/d15.md corpus/d16.pdf corpus/d16.txt
corpus/d17.eml corpus/d18.md
office/01-guests.eml office/02-closing.md office/03-costs.md office/04-schedule.eml office/05-relief.eml
examples/office.json examples/gate.json office_links.py tests/test_office_links.py web/office.js web/office.css web/proposals.js web/proposals.css web/outcomes.js web/outcomes.css docs/office.png docs/connection.png docs/outcome.png
evaluation.py tests/test_evaluation.py web/value.js web/comparison.js web/comparison.css web/comparison.html
docs/comparison.md docs/comparison.png
trial_cases.py trial.py tests/test_trial_cases.py tests/test_trial.py examples/trial.json docs/trial.md docs/trial.png
web/trial.html web/trial.js web/trial.css web/trial-engine.js web/trial-role.html web/trial-role.js
sample.py tests/test_sample.py examples/sample.json web/sample.html web/sample.css web/sample.js web/money.js
docs/sample.md docs/sample.png
tracking.py intake.py tests/test_tracking.py tests/test_intake.py web/watch.js web/watch.css
arrivals/01-overtime.pdf arrivals/02-garden.md arrivals/03-van.eml arrivals/04-forward.eml
arrivals/05-withdrawal.md arrivals/06-worktables.eml examples/changes.json docs/changes.md docs/changes.png
docs/discovery.md docs/discovery.png examples/discovery.json examples/extra.json
docs/console.md docs/decision.png docs/design.md docs/judgment.md docs/desk.png docs/platforms.md docs/preview.png
docs/morning.md docs/morning.png docs/research.md docs/workshop.md docs/workspace.png docs/welcome.png
tests/test_console.py tests/test_desk.py tests/test_discovery.py tests/test_library.py tests/test_outputs.py tests/test_package.py
tests/test_questions.py tests/test_projects.py tests/test_replay.py tests/test_start.py tests/test_validate.py tests/test_workspace.py
web/discovery.css web/discovery.js web/discovery.html
web/questions.css web/questions.js web/questions.html web/welcome.html web/judgment.css web/judgment.html web/judgment.js
web/app.js web/desk.css web/desk.html web/desk.js web/page.html web/style.css
web/workspace.css web/workspace.html web/workspace.js
""".split() + ["START HERE.html"]
OFFICE = ("START HERE.html", "demo/index.html", "demo/judgment.html", "demo/questions.html",
          "demo/discovery.html", "demo/comparison.html", "demo/trial.html", "demo/sample.html", "LICENSE")

POSIX = b'''#!/bin/sh
exec python3 -X utf8 "$(dirname "$0")/start.py" "$@"
'''
WINDOWS = b'''@echo off
setlocal
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 goto launcher
python -X utf8 "%~dp0start.py" %*
exit /b %errorlevel%
:launcher
py -3 -X utf8 "%~dp0start.py" %*
exit /b %errorlevel%
'''.replace(b"\n", b"\r\n")


def source_bytes(root, name):
    path = root
    for part in Path(name).parts:
        path = path / part
        if path.is_symlink():
            raise ValueError(f"Refusing linked source {name}")
    if not path.is_file():
        raise ValueError(f"Missing regular source {name}")
    return path.read_bytes()


def build(target, output, root=ROOT):
    names = OFFICE if target == "office" else FILES
    files = {name: source_bytes(root, name) for name in names}
    launcher = None
    if target != "office":
        launcher = LAUNCHERS[target]
        files["lanes.json"] = b"[]\n"
        files[launcher] = WINDOWS if target == "windows" else POSIX
    with ZipFile(output, "w") as archive:
        for name, content in sorted(files.items()):
            entry = ZipInfo(f"{FOLDER}/{name}")
            entry.create_system = 3
            entry.external_attr = (0o100755 if name == launcher else 0o100644) << 16
            archive.writestr(entry, content, compress_type=ZIP_DEFLATED)


def smoke(path):
    with tempfile.TemporaryDirectory(prefix="atlas release ") as temp:
        with ZipFile(path) as archive:
            archive.extractall(temp)
        app = Path(temp) / FOLDER
        launcher = app / LAUNCHERS[HOST]
        if HOST == "windows":
            command = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", launcher.name]
        else:
            launcher.chmod(0o755)
            command = [str(launcher)]

        def run(*args):
            result = subprocess.run(args, cwd=app, capture_output=True, input="",
                                    encoding="utf-8", errors="replace", timeout=30)
            if result.returncode:
                raise RuntimeError(f"{args} failed\n{result.stdout}\n{result.stderr}")
            return result.stdout

        tour = run(*command, "--tour")
        if "RESOLVED" not in tour or "investigation/agent:iris" not in tour:
            raise RuntimeError("Launcher tour did not complete")
        run(*command, "--init", "studio", "--lanes", "delivery", "review")
        python = [sys.executable, "-X", "utf8"]
        console = [*python, "console.py", "--project", "studio"]
        run(*console, "delivery", "ask", "review", "Ready to release?")
        history = json.loads(run(*console, "review", "history"))
        if history["threads"][0]["events"][0]["body"] != "Ready to release?":
            raise RuntimeError("Project did not retain the question across processes")
        # Rebuild from the extracted sample and saved readings, without starting a model.
        demos = [app / name for name in OFFICE if name.endswith(".html")]
        for demo in demos:
            demo.rename(demo.with_suffix(".original"))
        run(*python, "run.py", "--refresh-demos")
        for demo in demos:
            if not demo.is_file() or demo.read_bytes() != demo.with_suffix(".original").read_bytes():
                raise RuntimeError(f"Offline exercise differs from the packaged source: {demo.name}")
        run(*python, "run.py")
        for name in ("index.html", "judgment.html", "handoff.md", "shift.csv", "bulletin.json"):
            if not (app / "build" / name).stat().st_size:
                raise RuntimeError(f"Empty replay output {name}")


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=[*LAUNCHERS, 'office'], default=HOST)
    target = parser.parse_args(argv).target
    if not target:
        parser.error("Choose a target for cross-packaging on this host")
    output = root / "build" / f"{FOLDER}-{target}.zip"
    output.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp) / output.name
        build(target, candidate, root)
        if target == HOST:
            smoke(candidate)
        candidate.replace(output)
    message = "(native checks passed)" if target == HOST else "(built only, foreign target)"
    print(output, "(offline exercises)" if target == "office" else message)


if __name__ == "__main__":
    main()
