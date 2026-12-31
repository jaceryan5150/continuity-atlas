# Pass a question between teams

A **lane** is a tab for one area of work. A **thread** keeps the question, replies and decision together. In this exercise Migration asks who can approve a retry, Investigation checks the records and Migration decides what to do next.

## Try it in a browser

From the project folder, run `python3 start.py --fresh` with Python 3.10 or later. On Windows, use `py -3` in place of `python3`. Open the printed link and keep it private.

1. You play both roles. In **Migration**, choose **Ask Investigation** to send the suggested question. Choose **Open Investigation**.
2. Choose **Run source check**. Iris, a local program, posts what it found and what is missing. Open **View original evidence for check #1** to read the dated records in a new tab. Close that tab to return.
3. Choose **Import simulated reply**. This adds an email to the available documents. Choose **Run source check** again to post a new answer.
4. Choose **Open Migration**. Check both replies. The duty superintendent can approve the request during the dates listed. The team still needs permission for the specific delivery.
5. Type a next step, such as “Ask the operator for the original delivery ID. Get written approval before asking the vendor to resend.” Choose **Save decision and close question**.

![Two answers to one question, each with its own evidence, and a decision ready to record](workspace.png)

Only the tab that asked the question can close it. The conversation will say **closed**. That means your next step is recorded. The exercise never sends the file, requests approval or contacts a vendor. Anyone with local access can select any role and read the records. Use fictional details.

This practice history disappears when you stop the program. Use `python3 start.py` to keep history across restarts. To watch the whole exchange in a temporary terminal session, use `python3 start.py --tour`.

Choose **Morning review** at the top of the sample workspace to try [five questions the office might overlook](morning.md). That page opens in a separate tab with fictional records. It never reads the local conversation history.

## Try it in terminal tabs

Install [Zellij](https://zellij.dev/documentation/installation) 0.44 or later and make sure the terminal can find it. Run the following in the project folder.

```sh
python3 start.py --zellij
```

Use the numbers shown on your screen. The thread number identifies a conversation. A desk record number identifies a finding. Each starts at 1 in an empty workspace.

| Tab | Type | What to look for |
| --- | --- | --- |
| Migration | `ask investigation "Who can approve a retry?"` | Note the thread number. |
| Investigation | `inbox` then `check 1` | Iris posts a finding and a desk record number. |
| Investigation | `packet 1` | Dated excerpts show the missing decision. |
| Investigation | `admit` then `check 1` | The new reply names an approver and date range. |
| Migration | `history 1` then `resolve 1 "Request written approval. Keep the retry on hold."` | Both findings and the decision are visible. |
| Operations | `history` | This lane was outside the conversation. |

Run `python3 start.py` alongside Zellij to share the same history. Choose **Refresh** in the browser or press Enter in a terminal after switching views. An imported reply stays available on restart.

## Write your own replies

Without Zellij, use separate terminals or type `quit` to switch roles in one terminal.

```sh
python3 console.py operations
python3 console.py investigation
python3 console.py migration
```

Try these in a new workspace. Replace the example numbers as needed. The `--ref` labels tell the next reader where to look.

| Tab | Type |
| --- | --- |
| Operations | `ask investigation "Does closing intake clear the catalogue?" --ref e07 --ref e09` |
| Investigation | `inbox` |
| Investigation | `reply 1 "No. Equal row counts hide a discrepancy. Keep the old catalogue." --ref R-03` |
| Operations | `history 1` |
| Operations | `resolve 1 "Keep the old catalogue pending a fresh comparison."` |
| Migration | `ask operations "Has the corrected copy been compared?" --ref e12` |

Restart Operations. The new question appears on startup. Type `history` to recover the earlier decision.

### Check the records yourself

Use a fresh workspace for this version. Investigation owns the lookup commands. You can also open the [Evidence desk](research.md) with `python3 desk.py`.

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

## Optional setup and technical details

To add tabs, set [lanes.json](../lanes.json) to `["quality", "contracts"]` and restart. Try `ask quality "Who witnessed the retrieval drill?"` in Operations. Add up to 20 unique names, each starting with a lowercase letter and using up to 31 lowercase letters, digits, underscores or hyphens. Restore `[]` for the original three tabs. Earlier conversations stay on disk.

The launcher uses your Python executable for every pane and writes a layout under `.state/`. If `python3` is on your PATH, `zellij --new-session-with-layout ./observatory.kdl` uses the [three-tab fallback](../observatory.kdl).

### Read and write messages from a script

Use the number of a Migration question sent to Operations in place of 4. The `--agent` option labels the sender. A person starts each script.

```sh
python3 console.py operations --agent iris inbox
python3 console.py operations --agent iris reply 4 "The comparison is recorded. Review the remaining checks." --ref e12
python3 console.py migration history 4
```

Successful commands print JSON with `identity` and either `threads` or `evidence`. Threads include a number, status and ordered events. Invalid actions return exit code 1 with a JSON error on stderr. Usage errors return 2 with help text.

The console records UTC times in `.state/console.sqlite3`. Messages are stored as text. Sender labels are self-declared and references are plain labels.
