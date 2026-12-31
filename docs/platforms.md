# Running on Linux, macOS and Windows

**To try all eight examples**, extract the whole ZIP and double-click `START HERE.html`. Your browser needs JavaScript. Keep the `demo` folder beside that file. If you see code, open the extracted file with a web browser. If the next page is missing, extract the entire ZIP again.

## Which download do I have?

| Download | What’s inside |
| --- | --- |
| `continuity-atlas-office.zip` | Eight offline examples and the license. Discovery and the [comparison exercise](comparison.md) use saved AI results. No installation is needed. |
| GitHub **Code → Download ZIP** | The examples and the full project. Use the Python commands in the [workspace guide](console.md). |
| `continuity-atlas-linux.zip`, `continuity-atlas-macos.zip` or `continuity-atlas-windows.zip` | The full project plus the launcher for that operating system. If downloaded from Actions, extract the outer archive first, then extract the ZIP you want. |

**If you plan to participate, skip the [completed study](sample.md).** It reveals the cases and answers. Visitors can open `demo/sample.html` offline to see a finished example immediately. No sign-in or upload is needed.

For an offline [team study](trial.md), the facilitator opens `demo/trial.html` and gives each participant their own standalone HTML assignment. Participants open it in a browser and return a JSON file. The facilitator saves a private JSON checkpoint to resume later.

## From an extracted platform ZIP

For the live workspace, use Python 3.10 or later with SQLite. Install [Zellij](https://zellij.dev/documentation/installation) separately if you want terminal tabs. The automated tests target Zellij 0.44.3.

Open a terminal inside the extracted `continuity-atlas` folder. Run the tour before starting a session.

| Host | Terminal tour | Native Zellij | Browser |
| --- | --- | --- | --- |
| Linux | `./atlas.sh --tour` | `./atlas.sh --zellij` | `./atlas.sh` |
| macOS | `./atlas.command --tour` | `./atlas.command --zellij` | `./atlas.command` |
| Windows PowerShell | `.\atlas.cmd --tour` | `.\atlas.cmd --zellij` | `.\atlas.cmd` |

If the extractor drops the executable bit, run `sh ./atlas.sh --tour` on Linux or `sh ./atlas.command --tour` on macOS. For the source checkout use `python3 start.py` or `py -3 start.py` on Windows. To use a blank project, follow the [handoff exercise](workshop.md). The same arguments work with the platform launchers.

To generate new questions in [Discovery](discovery.md), follow its setup guide and add `--fresh --local-model` to the browser command above. This starts a temporary sample session and uses Ollama on your computer at `127.0.0.1:11434` when you request a new reading. Use fictional material only. Custom projects cannot use this option.

Use `--inbox arrivals` on the browser command to [review the follow-up files](changes.md). For PDFs in a live folder, install Poppler with `pdftotext` on PATH. The offline replay includes their text.

## What the checks establish

The workflow in `.github/workflows/portable.yml` runs for pushes to main, pull requests targeting main and manual dispatches. Each of the three hosted runners uses Python 3.12. Jobs run independently. Open the **Portable exercise** run in Actions and read the individual steps.

| Check | Evidence of success |
| --- | --- |
| Python tests | A fresh journal survives a process change, overlapping project names stay separate, incorrect source versions stop retrieval, and recorded outcomes retain their evidence. |
| Transcript and replay | A temporary investigation preserves the original gap and the correction. A separate offline build emits the exercise, replay, plan, handoff and reviewed bulletin. |
| Output readback | All four checkpoints in both staffing scenarios are rebuilt and checked against their own records. |
| Browser rehearsal | Chrome reveals the vendor reply, tries both checks on five morning questions, records a challenge, compares saved AI readings, brings a resolved question back after a withdrawal, checks coverage at two different times, records competing decisions, resumes a pause without a duplicate and rejects future evidence in handoffs. |
| Comparison exercise | Chrome checks two readings of the same records, one with a saved AI suggestion and one without. A second operator takes over and responds when the van is withdrawn. |
| Native launcher | Build a ZIP from an explicit list, extract under a path with spaces, run the host launcher, recover a project question across processes, rebuild the eight examples and verify the five replay files. |
| Native Zellij | Verify the downloaded binary archive against a pinned SHA-256, start a detached session, inspect live tab titles and operator prompts, send a question and read its reply from the other pane. |
| Review package | A successful main or manual job retains both the office and launcher ZIPs in Actions for five days. Pull request runs skip artifact storage. There is no deployment or release step. |

The hosted terminal check exercises the local Zellij server, layout, processes and input routing. A desktop operator still needs to check keyboard shortcuts, fonts, resizing, clipboard behavior and session reattachment in the actual terminal they use. Interactive desktop and visual checks are separate from the automated browser exercise.

## Run the checks locally

```sh
python3 -m unittest discover -s tests -v
python3 run.py
python3 validate.py
python3 ci/rehearsal_smoke.py
python3 ci/package.py --target office
python3 ci/package.py
python3 ci/zellij_smoke.py
```

For changes to the bundled pages, run `python3 run.py --refresh-demos` before the tests. This rebuilds all eight examples from the supplied files. It reuses the saved Discovery results without running a model. The browser check needs Chrome or Chromium on the machine. Set `CHROME_BIN` if it is outside the default locations. The last command uses the Zellij executable on PATH. It creates a short-lived project and a uniquely named background session and shuts down that session on completion. The launcher's default build target is the host operating system. You can use `python3 ci/package.py --target windows`, `--target macos` or `--target linux` to assemble another platform's files. A cross-built ZIP has only been assembled until its own launcher runs on the target.

The CI-only [installer](../ci/get_zellij.py) fetches a pinned Zellij release into a temporary folder on each runner. It does not run during ordinary use. The ZIP builder excludes live project directories, generated layouts, local journals and extra lanes. Build redistributable packages from a clean checkout of reviewed source, since edits to an included file travel with that file.
