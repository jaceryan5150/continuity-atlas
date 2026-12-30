# Hand off a catalogue question

Launch from the project root with Python 3.10+ and [Zellij](https://zellij.dev/documentation/installation) 0.44 or later on PATH. On Windows, replace `python3` with `py -3` in the launch commands. The launcher passes the absolute path of the interpreter you used to every pane, including virtual environments and paths with spaces.

```sh
python3 start.py --zellij
```

## Run a source check from three tabs

Start in a fresh checkout. The thread number comes from the first command. Use yours in the later commands.

| Tab | Command | Observable result |
| --- | --- | --- |
| Migration | `ask investigation "Who can approve a retry?"` | The question gets a thread number. |
| Investigation | `inbox` then `check 1` | Iris posts a finding with a desk record and revision. The current signatory is missing. |
| Investigation | `packet 1` | Dated excerpts explain the missing decision. Use the actual desk record number. |
| Investigation | `admit` then `check 1` | The simulated register supplies a role and term. The earlier reply remains in the thread. |
| Migration | `history 1` then `resolve 1 "Request written approval. Keep the retry on hold."` | The originating operator records the next step. |
| Operations | `history` | This unrelated lane has no copy of the discussion. |

Run `python3 start.py` alongside Zellij to view the same thread in the browser. Use Refresh after a terminal action and Enter in the console after a browser action. Stop and restart either surface to demonstrate recovery. Use `--fresh` for an isolated browser exercise or `--tour` for a repeatable terminal transcript. Each uses a temporary directory that is discarded on exit. The printed access URL is private to this exercise. Keep it out of screenshots and messages.

## Add a lane

Set [lanes.json](../lanes.json) to `["quality", "contracts"]` and restart the workspace. Both tab views and the CLI read the same list. Try `ask quality "Who witnessed the retrieval drill?"` in Operations. Extra lanes can ask, reply and resolve their own questions. Investigation owns the evidence commands. Restore `[]` for the three original tabs. An omitted lane's history stays in the local journal. Use unique lowercase handles up to 31 characters, starting with a letter. Digits, underscores and hyphens are allowed. Up to 20 extra tabs can be added.

The native launcher writes an ignored, machine-specific layout under `.state/`. [observatory.kdl](../observatory.kdl) is a ready-made three-tab fallback for systems where `python3` is on PATH. Launch it with `zellij --new-session-with-layout ./observatory.kdl` from the project root. It uses the built-in lanes only.

## Try operator messaging

Without Zellij, run one line per terminal. One terminal also works if you `quit` and switch lanes.

```sh
python3 console.py operations
python3 console.py investigation
python3 console.py migration
```

Each prompt shows a fixed lane and operator label. Press Enter to refresh open threads. On a fresh database, try the following exchange. Otherwise substitute the thread number shown after each question.

| Tab | Type |
| --- | --- |
| Operations | `ask investigation "Does closing intake clear the catalogue?" --ref e07 --ref e09` |
| Investigation | `inbox` |
| Investigation | `reply 1 "No. Equal row counts hide a discrepancy. Keep the old catalogue." --ref R-03` |
| Operations | `history 1` |
| Operations | `resolve 1 "Keep the old catalogue pending a fresh comparison."` |
| Migration | `ask operations "Has the corrected copy been compared?" --ref e12` |

Restart Operations. The second question appears on startup. Use `history` to recover the first conversation and its decision. Both lanes can reply. Only the originating lane's operator can resolve. Resolution closes a discussion and leaves the replay, acceptance records and release decision unchanged.

## Resolve a question about authority

This example uses a new exercise. Substitute the numbers shown on your own screen. Discussion IDs and desk record IDs belong to separate journals. If you have already admitted the reply in the browser, the lookup will use the newer revision.

| Tab | Type |
| --- | --- |
| Migration | `ask investigation "Who can approve a retry?"` |
| Investigation | `lookup "Who can approve a retry?"` |
| Investigation | `reply 1 "Prior coordinator left. Request a signed roster from contracts." --ref desk-1` |
| Investigation | `admit` |
| Investigation | `lookup "Who can approve a retry?"` |
| Investigation | `packet 1` |
| Investigation | `reply 1 "Duty superintendent through June. Obtain written approval for this delivery." --ref desk-2` |
| Migration | `resolve 1 "Approver identified. Request approval before retrying."` |

The first packet still shows the earlier gap. The later packet cites the new roster. Only Investigation has the lookup commands inside the workspace. The local operator can also run the separate Evidence desk. This demonstrates routing on a trusted, single-user machine.

## Use the JSON interface

Append any command from the table to a launch command for one JSON response. To label a local agent, supply its handle before the command. For the Migration question above, use its actual number in place of 4.

```sh
python3 console.py operations --agent iris inbox
python3 console.py operations --agent iris reply 4 "The comparison is recorded. Review the remaining checks." --ref e12
python3 console.py migration history 4
```

Read `identity` and `threads` on stdout for messages. Research commands return `identity` and `evidence`. Each thread contains its number, status and ordered events. Check the exit code before parsing. Invalid actions return 1 with a JSON error on stderr. Usage errors return 2 with help text.

The console records UTC wall time in `.state/console.sqlite3`. References are plain labels. Messages are never run as commands. Handles are self-declared and shared by lane. Anyone with local access can select a lane or read its database. Use synthetic data only. No agent starts automatically. To inspect evidence separately, run `python3 desk.py` in another terminal and keep its access details out of messages.
