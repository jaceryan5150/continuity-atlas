# Continuity Atlas

I built this on Linux because the person picking up an interrupted investigation was often me. After a shift spent keeping services running, I needed to know which conclusion I could still trust, where the evidence lived and who could act on it.

Continuity Atlas gives each workstream a named terminal tab. An operator can ask a question in Zellij, a script can check two exports, and a second operator can recover the decision in a browser. The journal lives on the machine. The processes taking turns can change.

[Try the five-minute handoff](docs/workshop.md) · [Run on Linux, macOS or Windows](docs/platforms.md) · [Read the design](docs/design.md)

## Try the workspace

Use Python 3.10+ with SQLite. No package install, service account or model key is needed. Open a terminal in the project directory.

| Experience | Linux or macOS | Windows PowerShell |
| --- | --- | --- |
| Replay one complete conversation and exit | `python3 start.py --tour` | `py -3 start.py --tour` |
| Open persistent browser tabs via the printed local link | `python3 start.py` | `py -3 start.py` |
| Launch native [Zellij](https://zellij.dev/documentation/installation) tabs | `python3 start.py --zellij` | `py -3 start.py --zellij` |
| Start a disposable browser demo | `python3 start.py --fresh` | `py -3 start.py --fresh` |

**Try this first.** In Migration, send the prefilled question to Investigation. Open Investigation and run the source check. Iris identifies a missing decision and who to ask. Import the simulated reply and check again. Return to Migration to record what the operator will do. Identifying an approver still leaves the delivery on hold until written approval arrives.

![A handoff across two lanes with the first uncertainty, a revised answer and a pending operator decision](docs/workspace.png)

The terminal and browser use the same local journals by default. Add tabs in [lanes.json](lanes.json), send labeled messages from the command line, or run both views at once. [Follow the Zellij walkthrough](docs/console.md) · [Review the evidence controls](docs/research.md).

Use fictional material only. This is a single-user exercise. Labels are self-declared. Iris runs local rules on reviewed sources. A person triggers each check and records each decision. No cloud model runs, no real messages are sent and nothing is approved automatically.

## Build a workspace of your own

```sh
python3 start.py --init studio --lanes delivery discovery review
python3 start.py --project studio --zellij
```

Omit `--zellij` for the browser. Each project starts with an empty conversation history and its own lane list. Give Discovery a question, run a local worker against two exports and check the operator's decision after a restart. [Follow the five-minute handoff test](docs/workshop.md).

## Where other tools fit

I wrote the parts that needed to match the work. Zellij manages terminals. SQLite retains the conversation. A small Python worker compares the contents of two exports and sends back the measured differences. Try [the worker](verify.py) and inspect the two files behind its answer.

A team with an existing ticket system can keep it as the authority for queue state. A model with permission to read a source could draft a finding from [one cited record](docs/research.md). Both can use the same [message interface](docs/console.md). Those integrations are extension points. The included exercise runs offline.

## Explore a migration decision

At 22:00, an observatory's intake service is back up. A migration engineer has two exports, each with six rows. The service desk has closed its incident. **Is it safe to retire the old catalogue?**

Continuity Atlas is an offline decision exercise. Follow an observing shift through a service interruption, an evidence review and a catalogue change. Try taking the night lead off shift and watch which decisions lose their only qualified operator. All records, roles, measurements and events in this exercise are fictional.

![The recovery checkpoint showing the release path, a manifest discrepancy and the outstanding tests](docs/preview.png)

### Run the replay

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

## Recover a process after someone leaves

A different problem appears on the next shift. The coordinator who approved vendor retries has left. An old email describes their practice, the service terms specify the vendor's requirements and a notebook shows how to find the delivery receipt. Who has authority today?

```sh
python3 desk.py
```

Open the loopback link printed in the terminal. Review the missing signatory, choose **Import simulated reply**, then compare the two logged revisions. The console and browser share a local journal. [Explore the evidence desk and its boundaries](docs/research.md).

![An open authority question with dated sources, a precise escalation and the shift log](docs/desk.png)

## Route work across named lanes

Run `python3 start.py --zellij` from this directory for Operations, Investigation and Migration tabs. Alternatively, run `python3 console.py operations` in a terminal and switch lanes between sessions. A question has an origin, a receiving lane, evidence references and a durable outcome. The Investigation tab provides source checks and the operator can admit a simulated reply. The JSON interface lets a local agent return a labeled finding to the originating lane.

[Try a complete cross-lane exchange](docs/console.md). Labels describe who is speaking in the exercise. The roles share a local account.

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

## License

[MIT](LICENSE) covers this repository’s original code, documentation and fictional examples. Zellij and Python are separate dependencies.
