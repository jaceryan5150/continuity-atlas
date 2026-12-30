# Who can approve a second delivery?

A coordinator has left. The team needs to send a delivery again. Can you find out who can approve the retry and show a colleague how you know?

## Check sources in the browser

Run `python3 desk.py` in the project folder and open the printed link. Use fictional questions only. The desk saves recent questions on this computer.

1. Ask “Who can approve a retry?” The first answer directs you to the contracts desk.
2. Choose **Import simulated reply** and ask again. The new record names the duty superintendent through June 2032. The exercise takes place in April 2032.
3. Compare the two answers. The first record still shows what was unknown. You now know whom to ask. The delivery still needs written approval.

Try asking how much a retry costs. A matching passage may give you a lead. Check whether it actually answers the question.

## What each record proves

| Source | What you can learn | What is still missing |
| --- | --- | --- |
| [Departure email](../archive/former.eml) | Who handled earlier requests | A successor |
| [Service terms, page 1](../archive/terms.pdf) | Vendor duties, how long records are kept and what a retry requires | The observatory’s chosen approver |
| [Exported notebook](../archive/notebook.md) | Where to find the original delivery number | The actual number for this delivery |
| [Simulated follow-up](../archive/reply.eml) | Which role can approve during a stated period | Approval for this delivery |

Keep the printed link private. If you reload the page, reopen the original link. Stop the desk with Ctrl+C. Restarting it creates a new access link.

## Optional terminal walkthrough

Use a new folder for each practice run so the first answer starts with the missing information. These commands share the same local record book. The last command shows the original finding and its sources.

```sh
python3 desk.py --state .state/trial --ask "Who can approve a retry?"
python3 desk.py --state .state/trial --reply
python3 desk.py --state .state/trial --ask "Who can approve a retry?"
python3 desk.py --state .state/trial --packet 1
```

## Optional technical details

The desk uses local rules for five topics. They cover approval, retention, delivery lookup, retry requirements and vendor duties. It makes no model calls. Each lookup saves the question, answer, role, references and source version. The `packet` command returns one finding, excerpts, attribution and open questions. It omits the original query and other records. A model integration would need a data-sharing decision, checks for unsupported claims and a recorded human review.

The [reviewed catalogue](../archive/catalogue.json) identifies each source by location and file fingerprint. Each lookup checks approved excerpts against the email bodies, exported notebook and [PDF transcript](../archive/terms.txt). It also checks the PDF file. An unexpected change stops the search for review. Importing the one staged reply creates a new version.

The supplied transcript lets the exercise run with Python alone. With Poppler installed, compare it to the PDF using `pdftotext -layout -nopgbrk archive/terms.pdf - | diff - archive/terms.txt`. New scans and native notebook files would need extraction and human checking.

The browser and Zellij normally share local SQLite files in `.state/`. The browser connects to this machine only. Its temporary key grants all desk and lane actions. The browser removes the key from the address and keeps it in memory. Anyone with access to the project can read the sample files. The databases and generated pages are excluded from version control.

If someone closes a discussion while a check is running, the desk saves the finding even when the discussion rejects the reply.
