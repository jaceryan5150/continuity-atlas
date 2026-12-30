# A five-minute handoff test

A team has restored an intake service during a migration. Can a new operator work out what still needs proof and who can authorize it? Hand the keyboard to someone who has never seen this case. Ask them to show the evidence behind their answer. All events and data are fictional.

## 1. Start from an empty workspace

Run these commands at the project root with Python 3.10 or later. In Windows PowerShell use `py -3` in place of `python3`. The first command creates a local project once. It refuses to overwrite a previous project.

```sh
python3 start.py --init studio --lanes delivery discovery review
python3 start.py --project studio --zellij
```

Alternatively run `python3 start.py --project studio` for the browser. Both views use the same local project journal. Three lanes here are just an example. The [project loader](../projects.py) accepts 2 to 24 distinct lowercase lane names. Project and lane labels start with a letter and may contain letters, digits, underscores and hyphens, up to 31 characters. The first lane opens by default.

In Delivery type `ask discovery "Both exports have six rows. Are they equivalent?"`. In the browser, pick Discovery as the destination, type just the question, and send. Note the thread number. It will be 1 in a fresh project. Open Discovery and press Enter to check the inbox.

## 2. Give the question to a worker

Run these in a separate terminal, one at a time. Substitute the thread number from the question. The operator selects the checkpoint and the target thread. The [worker](../verify.py) can read only the included exercise as its comparison input. It posts a finding under the label `discovery/agent:verifier`.

```sh
python3 verify.py --project studio discovery 1 --step 2
python3 verify.py --project studio discovery 1 --step 3
```

Read the result in Delivery with `history 1`, or Refresh in the browser.

| What changed | What the operator can verify |
| --- | --- |
| First read | Both files contain six rows. One frame is missing, one repeats and a third has an altered value. Compare [instrument.csv](../case/instrument.csv) with [first_read.csv](../case/first_read.csv). |
| Corrected read | The repaired [replay.csv](../case/replay.csv) agrees with the source. The source digest stays the same and the observed digest changes. A separate retrieval test and restart drill still need evidence. |

The worker uses [the same comparison and release rules as the replay](../atlas.py). No message body is executed. The two results have different event IDs and both survive. The original operator still has the decision. In Delivery type `resolve 1 "Reconciliation accepted. Keep the old catalogue until retrieval and restart are proven."`

## 3. Change operators

Leave the workspace. In a new terminal, recover the decision with `python3 console.py --project studio delivery history 1`. Show the evidence identifiers, the two results, who made the decision and which work remains. The Review lane sees only threads it participates in. Send a new, addressed question to involve it.

A named project stores its lane list, generated layout and conversation database under `.state/projects/<name>/`. There is no background synchronization. Projects use distinct files under one local account. Anyone with access to those files can read or change them and select any role. Keep confidential data out. The built-in research desk stays separate from named projects. The worker adds sample findings only when explicitly invoked.

## 4. Test what a second person could recover

* Run `python3 start.py --fresh` and follow the retry question. A former coordinator's email establishes past practice. The terms specify the approval required. A later reply identifies the authorized role for a specific period. Ask the reviewer to distinguish identifying the approver from obtaining approval.
* Run `python3 run.py` and open `build/index.html`. Remove the lead. Explain why a ticket can close while a release stays blocked. Show exactly which step gains a deputy after a witnessed handoff.
* Run `python3 -m unittest discover -s tests -v` to check the counterexamples. The [platform checks](platforms.md) exercise the Python suite, transcript, replay build, native launcher and a detached Zellij session on three operating systems. Check the results of each run before reporting support.

## What to measure in a real pilot

Record the elapsed time from an unfamiliar question to the first cited answer or named escalation. Track whether a second operator can repeat the check without the original lead, and whether any release decision lacks a required receipt. Compare two comparable shifts with and without the workspace. Keep unanswered questions in the denominator. The exercise supplies a way to run that experiment. It provides no measured customer savings.

## Adding a different worker

Have the worker read `console.py --project studio discovery --agent probe inbox` through Python. Select one incoming question by its numeric thread ID. Give the worker only the necessary input for its check. Return a short finding with `console.py --project studio discovery --agent probe reply 1 "Observed result" --ref run-42`. Keep the source with its owner. Record what the reference identifies and how another person can reproduce the observation.

Before connecting a real service, require authenticated participants, per-source authorization, a defined retention policy and a reviewed path for model inputs and outputs. Keep promotion to release state separate from conversation resolution.
