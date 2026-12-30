# Running on Linux, macOS and Windows

To try the two browser examples, extract the ZIP and open `demo/judgment.html` or `demo/index.html` directly. For the live workspace, use Python 3.10 or later with SQLite. Zellij 0.44.3 is the tested integration target. You can use the browser workspace with Python alone. Each package includes the source, a platform launcher, the fictional case and the test suite. Install [Zellij](https://zellij.dev/documentation/installation) separately to use the terminal layout.

## From an extracted ZIP

Open a terminal inside the extracted `continuity-atlas` folder. Run the tour before starting a session.

| Host | Terminal tour | Native Zellij | Browser |
| --- | --- | --- | --- |
| Linux | `./atlas.sh --tour` | `./atlas.sh --zellij` | `./atlas.sh` |
| macOS | `./atlas.command --tour` | `./atlas.command --zellij` | `./atlas.command` |
| Windows PowerShell | `.\atlas.cmd --tour` | `.\atlas.cmd --zellij` | `.\atlas.cmd` |

If the extractor drops the executable bit, run `sh ./atlas.sh --tour` on Linux or `sh ./atlas.command --tour` on macOS. For the source checkout use `python3 start.py` or `py -3 start.py` on Windows. To use a blank project, follow the [handoff exercise](workshop.md). The same arguments work with the platform launchers.

## What the checks establish

The workflow in `.github/workflows/portable.yml` runs for pushes to main, pull requests targeting main and manual dispatches. Each of the three hosted runners uses Python 3.12. Jobs run independently. Open the **Portable exercise** run in Actions and read the individual steps.

| Check | Evidence of success |
| --- | --- |
| Python tests | A fresh journal survives a process change, overlapping project names stay separate, incorrect source versions stop retrieval, and recorded outcomes retain their evidence. |
| Transcript and replay | A temporary investigation preserves the original gap and the correction. A separate offline build emits the exercise, replay, plan, handoff and reviewed bulletin. |
| Output readback | All four checkpoints in both staffing scenarios are rebuilt and checked against their own records. |
| Browser rehearsal | Headless Chrome makes competing calls, checks the visible time horizon and rejects hidden fields and future evidence in handoffs. |
| Native launcher | Build a ZIP from an explicit list, extract under a path with spaces, run the host launcher, recover a project question across processes and verify all five generated files. |
| Native Zellij | Verify the downloaded binary archive against a pinned SHA-256, start a detached session, inspect live tab titles and operator prompts, send a question and read its reply from the other pane. |
| Review package | A successful main or manual job retains the tested ZIP in Actions for five days. Pull request runs skip artifact storage. There is no deployment or release step. |

The hosted terminal check exercises the local Zellij server, layout, processes and input routing. A desktop operator still needs to check keyboard shortcuts, fonts, resizing, clipboard behavior and session reattachment in the actual terminal they use. Interactive desktop and visual checks are separate from the automated browser exercise.

## Run the checks locally

```sh
python3 -m unittest discover -s tests -v
python3 run.py
python3 validate.py
python3 ci/rehearsal_smoke.py
python3 ci/package.py
python3 ci/zellij_smoke.py
```

The browser check needs Chrome or Chromium on the machine. Set `CHROME_BIN` if it is outside the default locations. The last command uses the Zellij executable on PATH. It creates a short-lived project and a uniquely named background session and shuts down that session on completion. The launcher's default build target is the host operating system. You can use `python3 ci/package.py --target windows`, `--target macos` or `--target linux` to assemble another platform's files. A cross-built ZIP has only been assembled until its own launcher runs on the target.

The CI-only [installer](../ci/get_zellij.py) fetches a pinned Zellij release into a temporary folder on each runner. It does not run during ordinary use. The ZIP builder excludes live project directories, generated layouts, local journals and extra lanes. Build redistributable packages from a clean checkout of reviewed source, since edits to an included file travel with that file.
