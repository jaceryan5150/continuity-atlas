# Continuity Atlas

At 22:00, an observatory's intake service is back up. A migration engineer has two exports, each with six rows. The service desk has closed its incident. **Is it safe to retire the old catalogue?**

Continuity Atlas is an offline decision exercise. Follow an observing shift through a service interruption, an evidence review and a catalogue change. Try taking the night lead off shift and watch which decisions lose their only qualified operator. All records, roles, measurements and events in this exercise are fictional.

![The recovery checkpoint showing the release path, a manifest discrepancy and the outstanding tests](docs/preview.png)

## Run the exercise

Use Python 3.10 or later. The build uses the standard library and a browser with JavaScript. It runs entirely from local files.

```sh
python3 run.py
```

Open `build/index.html` in a browser. The command prints a link to the selected checkpoint. The HTML contains the entire simulation and can be opened offline.

1. **Investigate the disagreement.** At *Service restored*, select *Reconcile frames*. The comparison finds a missing frame, a duplicated frame and an altered count. Expand the source files and compare them to the CSVs in [case](case/).
2. **Remove the night lead.** Four downstream actions depend on the reconciliation. The next check loses its operator. Select *Tickets* to see why closing the intake incident left a migration question open.
3. **Move to Recovery.** Leave the switch on and open *Test retrieval*. The deputy can perform this specific check after an observed access drill. The queue has drained, and a separate recovery rehearsal is still due.
4. **Inspect Sign-off.** Follow the evidence behind the decision. Return to *Signal loss* to see only the observations available at the earlier checkpoint.

The absence switch asks who can act **from the selected checkpoint forward**. Each checkpoint starts from the recorded history. Moving forward replays what happened, including any work the lead actually performed.

## Take a shift handoff

```sh
python3 run.py --step 2 --away --out build/short-staffed
python3 run.py --step 4 --out build/release
python3 -m unittest discover -s tests -v
```

| Output | Purpose |
| --- | --- |
| `index.html` | Full internal replay with a graph, linked tickets, operator coverage and the evidence trail |
| `handoff.md` | Restart note with immediate actions, owners, current gaps and a dated evidence index through the chosen time |
| `shift.csv` | Prerequisites, responsible role, assignment, actual verifier and acceptance record for each action |
| `bulletin.json` | Reviewed, checkpoint-specific wording with only the timestamp and release decision attached. An empty list means there is no matching approval. |

The browser explores scenarios in memory. Run the command with the desired checkpoint to regenerate the files. Treat the case directory as trusted synthetic input.

## Why the release waits

The first comparison checks record identity and content. A corrective replay aligns the catalogue with the instrument export. Queue clearance, an independent historical lookup and a cold-start drill then supply different evidence about whether service can continue. The change chair records the final decision.

The exercise makes those decisions inspectable. A new upstream failure withdraws each dependent acceptance while retaining its history. The regression tests exercise that reversal, changed inputs, unavailable evidence, transfer of responsibility and edits to reviewed copy.

[Read the architecture and implementation plan](docs/design.md) · [Inspect the event stream](case/events.jsonl) · [Review the replay engine](atlas.py)
