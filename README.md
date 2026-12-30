# Continuity Atlas

**Could someone else pick up the work tomorrow and know when to change course?**

I built this on Linux because the person coming back to an interrupted investigation was often me. I needed to remember what I had checked, what was still a guess and who could make the next decision.

Imagine the office is changing software. Support says the problem is fixed. Your old and new systems show the same number of records. A colleague says something is missing. Do you keep working, pause the switch or ask for another check?

## Try it in a browser

**No installation or account needed once you have the files.** On GitHub, choose **Code → Download ZIP**. Extract the folder, open **demo** and double-click **judgment.html**. Both examples work offline.

1. **Make a call.** The fictional team works at an observatory. It has a limited window to take pictures and a problem with the system that stores them. Select a record to see which other tasks it affects.
2. **Invite disagreement.** Give the best argument against your decision. Say what would change your mind. Choose **Save for someone else to review first**, then **Download handoff**. A colleague can open that file with **Open handoff**, add a different account and reach another conclusion.
3. **See what happened.** Choose **Save and see what happens next**. Later results appear beside the earlier reasoning. Compare what each person could reasonably know at the time.

Next, open **demo/index.html**. Choose **Compare records** and try **Night lead away**. See what can still move and where the team needs someone else to demonstrate the work.

![A sample decision showing the records considered, other work affected, an objection and when to stop](docs/decision.png)

[How to review a decision](docs/judgment.md) · [Five-minute team exercise](docs/workshop.md) · [Platform guide](docs/platforms.md)

## Try a question after someone leaves

The person who approved a vendor request has left. An old email tells you who used to do it. Can anyone approve it today?

The working version needs Python 3.10 or later. Open a terminal in this folder. Run `python3 start.py --fresh` on Linux or macOS, or `py -3 start.py --fresh` on Windows. Open the link it prints. This practice session ends when you stop the program.

* In **Migration**, send the suggested question to **Investigation**.
* Choose **Open Investigation** and **Run source check**. Review what the records can establish and who to ask next.
* Choose **Import simulated reply** and check again. Go back to Migration. You know who can approve the request. You still need their written approval.

![Two answers to one question with the new information and the next decision](docs/workspace.png)

Use fictional information. This version runs under one local account. Anyone with access can choose a role. The built-in helper checks a small set of reviewed sources. It sends no email, calls no outside AI service and grants no approval.

## Set up your own tabs

Each tab represents a part of the job. Call them whatever makes sense in your office. The example below creates three tabs and starts a workspace that remembers conversations after you close it. On Windows replace `python3` with `py -3`.

```sh
python3 start.py --init studio --lanes delivery discovery review
python3 start.py --project studio
```

I use [Zellij](https://zellij.dev/documentation/installation) to keep several terminal tabs open together. Add `--zellij` to the second command to use it. The browser and terminal share the same saved history. The [walkthrough](docs/workshop.md) shows a small program comparing two files and reporting the differences to the person who asked.

## For engineers and reviewers

A person, a script or a permitted AI tool can return a finding through the same [message interface](docs/console.md). The working example includes a [file comparison](verify.py) and a [local document search](docs/research.md). Teams can keep their existing ticket systems and choose where a model adds value. Live connections to those systems would need separate permissions and integration work.

| Command | What to check |
| --- | --- |
| `python3 start.py --tour` | Read a complete exchange in the terminal. |
| `python3 run.py` | In `build`, inspect the two browser exercises, shift instructions, task spreadsheet and approved update. |
| `python3 validate.py` | Check the five files at four times, with and without the lead. |
| `python3 -m unittest discover -s tests -v` | Test bad inputs, conflicting results, altered outputs and recovery after a restart. |

The approved update stays empty when the wording lacks a matching review. Closing a discussion leaves the actual work checks unchanged. If a required check fails again, dependent tasks lose their earlier clearance and the history remains visible.

[Design and next steps](docs/design.md) · [Testing on each operating system](docs/platforms.md) · [Sample records](case/)

## License

[MIT](LICENSE) covers this repository’s original code, documentation and fictional examples. Zellij and Python are separate dependencies.
