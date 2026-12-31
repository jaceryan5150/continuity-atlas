# Who can approve a second delivery?

A coordinator has left. The team needs to send a delivery again. Can you find out who can approve the retry and show a colleague how you know?

This desk looks up answers to questions you already have. To see what you might have missed, try [Discovery](discovery.md). It uses a separate collection of fictional emails, PDFs and notes. You can check the model’s suggestions against the records and challenge its reading.

## Check sources in the browser

The fastest way to see the example is to open `START HERE.html` in the extracted folder. To ask questions yourself, open the full project and run `python3 desk.py` (Windows PowerShell, `py -3 desk.py`). Open the printed link. The desk keeps a local history. Use fictional questions only.

1. Choose **Look up answer** for the suggested question. With a fresh set of records the first answer directs you to the contracts desk.
2. Choose **Import simulated reply**. The existing answer stays on screen. Choose **Look up answer** again to check the updated documents.
3. The new answer names the duty superintendent for 10 April through 30 June 2032. The exercise takes place on 10 April. You still need written approval for this specific delivery.
4. Choose the first question in the history to see the original answer. **Check again** performs a new search and adds a separate entry.

To pick up where you left off, use **Reopen last answer and recent checks**. This shows up to eight recent checks without creating a new one. If you already imported the reply, it stays available across restarts. Use the [temporary workspace](console.md) to practice again from the beginning without touching saved work.

Try asking how much a retry costs. A matching passage can point you toward the right document even when the price is missing.

![The office has a previous approver’s departure message but still needs a current name](desk.png)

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

The desk uses local rules for five topics. They cover approval, retention, delivery lookup, retry requirements and vendor duties. It makes no model calls. Each lookup saves the question, answer, role, references and source version. The `packet` command returns one finding, excerpts, attribution and open questions. It omits the original query and other records.

The [reviewed catalogue](../archive/catalogue.json) identifies each source by location and file fingerprint. Each lookup checks approved excerpts against the email bodies, exported notebook and [PDF transcript](../archive/terms.txt). It also checks the PDF file. An unexpected change stops the search for review. Importing the one staged reply creates a new version.

The supplied transcript lets the exercise run with Python alone. With Poppler installed, compare it to the PDF using `pdftotext -layout -nopgbrk archive/terms.pdf - | diff - archive/terms.txt`. New scans and native notebook files would need extraction and human checking.

The browser and Zellij normally share local SQLite files in `.state/`. The browser connects to this machine only. Its temporary key grants all desk and lane actions. The browser removes the key from the address and keeps it in memory. Anyone with access to the project can read the sample files. The databases and generated pages are excluded from version control.

If someone closes a discussion while a check is running, the desk saves the finding even when the discussion rejects the reply.
