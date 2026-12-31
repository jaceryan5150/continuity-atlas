# Test a handoff in a new project

For an exercise with no setup, open `START HERE.html` and choose **Make a decision before seeing the outcome**. [Practice a handoff with a colleague](judgment.md) walks through the two decisions. The workshop below uses Python and the full project.

Give a colleague five minutes to decide whether the team can retire the old catalogue. The intake service is running again. Two exports have the same number of rows. What would prove the records are safe to use?

Use fictional information only. A **lane** is a tab for one area of work. A **thread** keeps a question, its replies and the decision together.

## 1. Ask for a comparison

Open a terminal in the project folder. Use Python 3.10 or later. In Windows PowerShell, substitute `py -3` for `python3`.

```sh
python3 start.py --init studio --lanes delivery discovery review
python3 start.py --project studio
```

The first command creates **studio** once. To reopen it, run just the second command. Open the printed link in a browser.

1. In **Delivery**, choose **Discovery** and ask “Both exports have six rows. Are they equivalent?”
2. Note the thread number. A new project starts at 1.
3. Switch to **Discovery** and find the question.

If you prefer terminal tabs, use `python3 start.py --project studio --zellij`. In Delivery type `ask discovery "Both exports have six rows. Are they equivalent?"`. Press Enter in Discovery to refresh.

## 2. Check what changed

In a second terminal, run one line at a time. Replace 1 with your thread number. After each line choose **Refresh** in Delivery or type `history 1` in its terminal tab.

```sh
python3 verify.py --project studio discovery 1 --step 2
python3 verify.py --project studio discovery 1 --step 3
```

| Check | What to look for |
| --- | --- |
| First comparison | [Original](../case/instrument.csv) and [first copy](../case/first_read.csv) both have six rows. One record is missing, one repeats and a third has a different value. |
| Second comparison | The [corrected copy](../case/replay.csv) matches. Only the copy gets a new file fingerprint. The team still needs to retrieve an older record and test a restart. |

In Delivery, record your decision and choose **Resolve**. The terminal equivalent is `resolve 1 "Reconciliation accepted. Keep the old catalogue until retrieval and restart are proven."`

## 3. Hand over the keyboard

Close and reopen the project. Ask your colleague to find both results, identify who decided and explain what still needs testing. In a new terminal, `python3 console.py --project studio delivery history 1` recovers the same history.

**Review** sees conversations it joins. Send it a new question if you want a second opinion.

## Check the result

Ask the next person to show which record is missing, who can repeat the check, and whether the corrected copy alone is enough to turn off the old system. They should be able to explain the answer using the records without asking the author of the original decision.

![The comparison failed even though both lists have six records. The old search system stays on.](preview.png)

## What to measure in a pilot

Compare similar shifts with and without the workspace. Time how long a new person takes to find a cited answer or identify who can help. Count unanswered questions, checks a deputy can repeat alone and decisions missing required evidence. The demo supplies no customer savings estimates.

## Optional tests

- Run `python3 start.py --fresh` and try the [approval exercise](research.md). Ask who can approve the retry and whether approval has arrived.
- Run `python3 run.py` and open `build/index.html`. At 22:00, turn on **Night lead leaves at 22:00**. At 23:00, turn the switch on again. Each time starts with its recorded staffing. Find the check a deputy can perform after a witnessed handoff. Explain why a closed ticket can still leave the release on hold.
- Run `python3 -m unittest discover -s tests -v`. The [platform checks](platforms.md) cover the Python suite, transcript, replay build, launcher and detached Zellij session across three operating systems. Check individual run results before reporting support.

## Optional technical details

The [project loader](../projects.py) accepts 2–24 distinct lane names. Use up to 31 lowercase letters, digits, underscores or hyphens for lane and project names, starting with a letter. The first lane opens by default.

Each project stores its lanes, layout and conversations in `.state/projects/<name>/`. Anyone with file access can read or change them and select any role. The built-in research exercise has its own records. Projects have no background sync.

The [comparison script](../verify.py) uses the [replay rules](../atlas.py) on the bundled files only. Each run posts a separate result as `discovery/agent:verifier`. Messages are treated as text. The operator decides.

To connect another local checker, select an incoming thread by number and supply only the inputs needed. Give the result a reference that someone else can follow.

```sh
python3 console.py --project studio discovery --agent probe inbox
python3 console.py --project studio discovery --agent probe reply 1 "Observed result" --ref run-42
```

A real service would need verified identities, access rules for each source, retention rules and review of any model inputs and outputs. Keep release approval separate from closing a discussion.
