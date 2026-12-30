# Recovering the reason behind a procedure

The research exercise asks how an unfamiliar operator would locate an answer after the person who used to know it has gone. The initial sources support an operating procedure, a retention period, and an escalation path. The current signatory needs a later, dated reply.

## Try it from a terminal

Use a new state directory for a repeatable exercise. Each command below uses the same local SQLite journal. The browser and Zellij console normally share the default `.state/` directory.

```sh
python3 desk.py --state .state/trial --ask "Who can approve a retry?"
python3 desk.py --state .state/trial --reply
python3 desk.py --state .state/trial --ask "Who can approve a retry?"
python3 desk.py --state .state/trial --packet 1
```

The first answer points to the contracts desk. The next query cites a new register with an explicit date range. Record 1 still describes the earlier gap. A successor can inspect the original logic even after the conclusion changes. The scenario takes place in April 2032. The new authority expires at the end of June in the fictional case.

## What supports each answer

| Source | What it can establish | Limit |
| --- | --- | --- |
| [Departure email](../archive/former.eml) | Who handled requests informally in the past | No successor is named. |
| [Service terms, page 1](../archive/terms.pdf) | Vendor role, retention period and requirements for a retry | The signatory is defined by the observatory. |
| [Exported notebook](../archive/notebook.md) | How to locate the original delivery identifier | The example value illustrates the format. |
| [Simulated follow-up](../archive/reply.eml) | Which role the register names for a specified period | A particular retry still needs its own approval. |

The [reviewed catalogue](../archive/catalogue.json) anchors selected quotations to source digests and locations. The program parses the email bodies, reads the notebook export and checks the PDF plus its [text rendition](../archive/terms.txt). The rendition is included so the demo runs with the standard library. If Poppler is installed, compare the PDF and transcript with `pdftotext -layout -nopgbrk archive/terms.pdf - | diff - archive/terms.txt`. New scans and proprietary notebook formats would need their own extraction and human verification before admission.

## Where judgment enters

The desk recognizes a short list of complete question patterns for approval, retention, delivery lookup, retry prerequisites and vendor responsibilities. It returns cited statements from a deliberately narrow collection. A question without a recognized answer can still surface matching passages as leads. Try asking for the price of a retry. A human should check that the returned passages address the question before using them.

The exercise uses a fixed source list. Every lookup verifies the admitted source versions and their quoted text. Changes to the approved excerpt set create a new revision. An unexpected file change stops the lookup for review. The operator can admit the one staged follow-up. The local journal retains the question, answer, actor label, citations and revision. It contains only exercise material when used as intended.

The packet command returns one finding with supporting excerpts, attribution and remaining uncertainty. A local operator or an authorized model integration could use that packet to draft an answer. This implementation uses deterministic retrieval and makes zero model calls. Model-assisted synthesis would require deciding what can leave the local process, testing unsupported claims, and preserving a reviewer’s disposition before promoting an answer.

## Access and recovery

Run `python3 desk.py` to start the optional browser view. It binds to loopback on an available port and prints an access link for the current session. The browser removes the fragment and keeps the key in memory. Reopen the printed link after a reload. The service exposes a fixed set of UI files, the question endpoint, admission of the simulated reply and typed lane actions. The session key grants access to all of these functions. Each source check records a finding before it attempts to post its reference. If an operator closes the thread concurrently, the finding remains in the journal even when the reply is rejected. Stop it with Ctrl+C. A new session gets a new key.

The synthetic files are intentionally visible to whoever has the repository. Local lane checks are workflow controls for one trusted user. Use the sample materials and fictional questions throughout. The web desk displays recent questions. The narrower packet omits the original question and the rest of the journal. Both SQLite files and generated builds are excluded from version control.
