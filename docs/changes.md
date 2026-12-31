# When a decision needs another look

You are taking over the shift at a fictional observatory. Sam has read the original records. You can see the question an AI suggested, what Sam believed at the time and the check Sam wanted someone to make. You can disagree.

## Try the handoff in a browser

Extract the project or office ZIP and open **START HERE.html → Review new records**. Use **Read the next file** one at a time.

| New information | What to look for |
| --- | --- |
| A PDF signed by the driver | The 22:30 minibus is booked. One trip has only 12 seats for 18 guests. |
| A garden note | The file is available under **All incoming records**. It should leave the five calls alone. |
| An email offering a separate van | Six more seats cover the bookings on paper. Decide whether that settles the question. Has anyone told the guests the pickup point changed? |
| A forwarded email | The same wording with different headers stays visible and contributes no new seats. |
| A breakdown note | A decision previously marked **Resolved** should come back for review. Read the earlier reasoning before choosing what to change. |
| An email about the workshop | Two groups of 14 fit the room plan. Someone still needs to confirm the physical setup. |

After the third file, choose **Leave your judgment**. Enter a fictional role and give your reason. Try **Resolved** for the seating question. Choose **Save a handoff** and open the downloaded JSON in a fresh copy of the same exercise using **Open a handoff**. Now take over as a different operator. Continue with the forward and the breakdown. Check **Read the original judgment and full history**. The later entry explains what changed without rewriting the decision the previous person made.

**Save a handoff** carries the original five questions, challenges against that reading, follow-up records, added questions, links and judgments. It leaves out unsaved drafts and separate AI runs. The file can be edited, and the names are self-reported. It uses the same version of the exercise to recover the source text. **Download shift history** gives you the readable text version. Keep the files private.

## What else changes when the van breaks down?

Choose **Trace the effects across the office** on the first page or read the fifth file in **Review new records**. The [withdrawal](../arrivals/05-withdrawal.md) leaves six guests without a confirmed ride. The four connections come from a human review of the office records. The map opens only for an exact copy of the withdrawal file. AI does not decide which duties apply.

1. Choose **Closing cover**. The [checklist](../office/02-closing.md) says the duty lead stays until the last guest leaves. Cover runs through 22:45. The guests might still be waiting then. These records give no actual departure time.
2. Choose **Challenge this connection**. Enter a fictional name or role. Try **Narrow**, cite the checklist and explain why the delay is uncertain. For the next check, try “Ask the duty office who can stay if pickup runs past 22:45.” Choose **Save my view**.
3. Choose **Read the staffing email**. In a live folder, copy [office/05-relief.eml](../office/05-relief.eml) into the inbox after the withdrawal. Relief is confirmed through 23:30. Check when the last guest leaves. The six guests still need a ride.

Check the other three connections too. The [visitor desk](../office/01-guests.eml) must contact booking leads and log replies. [Written authorization](../office/03-costs.md) applies only if the replacement costs money. The [viewing](../office/04-schedule.eml) still ends at 22:05 unless the events lead changes it.

In the live folder, try adding a new text file that says “Finance requested a quote for a replacement vehicle. Purchase authorization is pending.” Under **Replacement cost**, open **Possible connection**. You can see which words matched and cite this note in a challenge. It could describe a different event. The missing approval stays missing.

For the four original connections, the [matching code](../web/office.js) looks for at least two distinct words found in one office record and absent from the other three. It skips the reviewed files and repeated text. Matches can be coincidental and a paraphrase can slip through. The staffing reply has to match the reviewed file exactly to update the closing details. A suggested connection never changes the documented facts.

### Watch for a concern you spotted

1. Choose **Add a connection**. Try “Could the car park gate close before the replacement driver arrives?” Explain why a locked gate could prevent pickup. For the next check, ask the grounds team to confirm access at pickup time. You can suggest an owner and cite a record.
2. Enter one to six words or phrases separated by commas. Try `parking gate, gate code`. Choose **Start watching**.
3. Offline, choose **Add a practice note**. Give a fictional operator’s name and enter plain text such as “The staff parking gate closes at 22:00.” Choose **Add note**. With `--inbox`, put a new text file in the watched folder instead.
4. Choose **Challenge this connection**. As a second operator, try **Set aside** with the reason “The driver will use the service entrance, so I expect no access problems.” Ask the driver to confirm the route. Choose **Save my view**.

![An operator proposes checking car park access. A practice note about the east gate appears as a possible connection that another operator can question.](connection.png)

The watch checks the title and body of later, distinct records. Any one phrase can match if its whole words appear together in order. Capitalization and punctuation can vary. A match may refer to a different gate, so the connection stays unverified. Watching continues even after **Set aside**.

### Compare both views with what happened

For a ready-made example, choose **Compare the gate outcome** on the first page. The fictional handoff includes both views and a report from Facilities. You decide how to interpret it.

If you’re continuing your own example, add another practice note. Try “The service entrance gate code had changed. The old code failed. Facilities gave the driver updated instructions. The driver entered at 22:20 on 18 May.”

1. Choose **Record what happened**. Enter your fictional name or role, what happened and when. Choose **Succeeded** for getting through the gate. You can cite the note.
2. Try **Helped**. Describe what Facilities did and why you give them credit. The driver entered after getting instructions. That sequence alone cannot prove what caused the success.
3. Compare every earlier view with the result and explain each choice. Try **Mixed** for the original proposal because access mattered at a different gate. Try **Challenged** for the second view because the code failed.
4. Enter the next check, “Did all six guests board and reach town?” Choose **Save outcome**. Entry alone leaves that question open.

The first outcome keeps the list of views logged before it. Mark a view **After the event** if its author already knew the result. Later outcomes add to the history without changing that list. The watch stays active.

Use **Save a handoff** to pass on your views, outcomes and practice notes in the offline exercise. Reopen it through **Review new records → Open a handoff** on a fresh page. Anyone can edit the file. Check the cited records before relying on it. Saving a view sends no notices and approves no spending.

## Check a folder as files arrive

Use the full project and Python 3.10 or later. On Windows use `py -3` in place of `python3`. Install Poppler's `pdftotext` for live PDF extraction. The office ZIP works offline without it.

1. Create a new empty folder named `practice-inbox` inside your own working copy. Keep only fictional material there.
2. From that working copy, run `python3 start.py --inbox practice-inbox`. Open the private link printed in the terminal and choose **Review new records**.
3. Copy the files from [arrivals](../arrivals/) into the selected folder one at a time. The page checks roughly every ten seconds while open. **Check now** makes a request immediately. The browser may slow checks in a background tab. Nothing runs when the page or server is closed. Files left in place are picked up when you return.
4. Try a new note of your own. Use **Follow another question** to describe what matters and what evidence would settle it. You can connect a missed record to the selected question under **All incoming records**.
5. Stop with Ctrl+C. Start with the same folder and project again. You should see the earlier judgments and the text as it was originally captured. Adding `--fresh` starts a disposable workspace instead. Reopening that folder in a fresh session rereads the files still in it.

The reader accepts plain-text `.eml` messages, text PDFs, and UTF-8 `.md` or `.txt` notes. Save attachments separately. Use up to 100 entries in one folder, files up to 256 KiB each and up to 12,000 text characters per file. It skips hidden files, refuses links and subfolders and reports problems with unreadable records. It cannot read scanned pages or connect to a mailbox.

Records arriving together are considered in filename order. A file date is separate from the time the operator logged it. A late letter can describe an earlier event. Check the dates before deciding which account to trust. Changing the contents of a file can add a new version. Identical bytes already seen in that folder count once, even after renaming. Removing a file does not revoke a promise or erase the copy captured in history. Supply an explicit correction or withdrawal.

## How the tools work together

- **Discovery** can use a local model to spot an unexpected question across the original files. Open **Explore the original questions** to inspect the source text or challenge a suggestion. On a different reading choose **Follow this question on the next shift** to turn it into a question in your own words.
- **Review new records** uses the [same matching code](../web/watch.js) for saved examples and live folders. It looks for shared terms in questions, document titles, cited evidence and human judgments. A shared identifier, two direct terms or a broader overlap with a distinctive term can trigger review. Matching can miss a paraphrase or join unrelated subjects. Read all incoming records and add missing links. Copies with the same body after whitespace and case normalization stay visible without raising another alert.
- **The practice guide** contains human-written interpretations for the six example files. Live inbox results show the actual record, matching language and previous check. No model reads the watched folder. If you add `--local-model`, model calls are still confined to the separate [document exercise](discovery.md) and what you explicitly enter there.
- **Prepare a check for a teammate** creates a draft. Edit what you share with a colleague or paste a short question into a [workspace tab](console.md). Use an existing ticket tool if that is where the answer belongs. Nothing is sent automatically.

The [reader](../intake.py) takes only the folder selected at launch. The [journal](../tracking.py) stores the extracted text, file fingerprints, operator entries and review links in the local sample database under `.state`. History is separated by folder and sample edition. Changing the folder path or edition starts a separate view. The local database is readable by anyone with file access. A review is a record of human judgment. It cannot authorize an operational action.
