# Continuity Atlas

**Could a colleague pick up your work tomorrow and know when to change course?**

A vendor wants to resend a file. The person who used to approve it has left. Your coworker found an old email with a name in it. Is that enough to say yes?

Continuity Atlas lets you check the records behind an answer, see what is missing and leave the next person a decision they can question. I built it on Linux after coming back to enough interrupted investigations to realize how often the next person was me.

This early [MIT-licensed](LICENSE) project shows how I work. I like starting alongside the people who do the job, following one problem across the tools they already use, then building the missing piece. I’m looking for a team that values that kind of hands-on engineering and wants the next person to be able to question the result.

## [Walk through a completed study on GitHub →](docs/sample.md)

**Where did the three minutes go?** In this fictional study, the writer with an AI suggestion finished three minutes sooner. The next shift spent two more. Open the four cases to see what the people caught, how a reviewer rated the notes and what happened three days later. The walkthrough reveals the study answers.

[![Scripted comparison of the time, decision quality and handoffs for the same four cases](docs/sample.png)](docs/sample.md)

The [walkthrough](docs/sample.md) works right here. To try your own costs and see when the return turns negative, open `demo/sample.html` in the extracted folder and choose **Test the return**. The AI suggestions come from a local model. The people, ratings and timing are scripted.

## Start here · One minute

1. **Get the folder.** On GitHub choose **Code → Download ZIP**. If someone gave you `continuity-atlas-office.zip`, you already have the eight exercises.
2. **Extract the whole ZIP.** On Windows, right-click and choose **Extract All**. On a Mac, double-click the ZIP. On Linux, choose **Extract Here** in your file manager.
3. **Open the extracted folder and double-click `START HERE.html`.** Choose a web browser if prompted. All eight examples work offline with JavaScript enabled. You can leave the rest of the files alone.

Choose **Read the dated records**. Decide what you would tell your coworker before you click **Show the sample reply**. Then check whether the reply names someone who *can* approve the request or gives permission for *this* delivery.

![Opening question with the records on file and a button to reveal the contracts desk’s reply](docs/welcome.png)

## Can someone else make the next decision three days later?

Choose **Run a team study** from the start page. If you’re looking around on your own, **Try one case** walks you through all three roles in the browser. If you plan to participate in a team run, keep the cases fresh and wait for your assignment.

In the [team study](docs/trial.md), two people decide each of four new office cases. Atlas randomly assigns half the writers a saved AI suggestion. Each writer stays in one group. The same person reviews the notes without seeing the names, group assignments or answer key. Three days later, different colleagues receive the notes and face a change.

Sometimes a person picks the right action for the wrong reason. Sometimes the next shift fixes a mistake. The report lets you inspect both, alongside blind ratings, the original records, the AI’s words and any help people needed.

![Coordinator page for the four-case team study and one-person walkthrough](docs/trial.png)

## Did AI help, and could someone else take over?

Try **Compare with and without AI** before reading the rest of the examples. An observatory needs a ride home for its guests. Read the office records and decide what you can promise. Then open a saved suggestion from a local AI. You get the same files and the same questions. What would you change?

Pass either note to someone else. They tell you what they understood before four more records arrive. Can they make the next call without you? Try both roles yourself or give a different note to each of two colleagues.

The [comparison guide](docs/comparison.md) shows how to spot a correction, a lost insight or a risky promise. The report also compares sources, time and handoffs. Enter your own costs to see how much time you would have to save to break even. Repeating a case can make it easier, so the timer stays separate from that estimate.

<details>
<summary>See a worked example after trying it yourself</summary>

This is an illustrated rehearsal with scripted answers. The two readings earned different scores and reached the same decision about the guests.

![Example comparison of two readings with the saved AI suggestion and a solo handoff](docs/comparison.png)

</details>

## Take over a decision someone else made

Choose **Review new records** on the first page. An observatory has promised 18 visitors a ride home. The person who spotted the problem has left you their reasoning. Can you take the next shift without calling them?

1. Read the signed PDF. One vehicle is confirmed. How many people still need a ride?
2. Read the next two records. If you think the return trip is covered, record **Resolved** and explain what you relied on.
3. Save a handoff. A colleague can open it in a fresh exercise and read the next two records. One repeats an earlier message. The other changes the decision. Can they tell which one matters and why?

![A new breakdown report brings a resolved transport decision back for review while keeping the original reasoning and bookings visible](docs/changes.png)

**The same work can move between tools.** An office manager can review files in a browser. An engineer can use the terminal and Zellij to run checks in parallel. A local AI can suggest connections, and ordinary code watches for changed records and repeated text. The operator makes the call. **Prepare a check for a teammate** gives you a draft to use in the workspace or your usual ticket or messaging tool. You choose what to share.

The [handoff guide](docs/changes.md) shows how to start a live folder, follow a question of your own and inspect the record after restarting. You can use this part without a model or subscription.

## The van fell through. Who else needs to know?

Choose **Trace the effects across the office** on the first page, or keep going until you reach the breakdown. Six guests have lost their ride. Does someone now have to stay late? Can you book a replacement? Would you change the finish time you gave the guests?

![The van breakdown connects to guest notices, closing cover, replacement cost and the viewing schedule. The closing checklist is separate from the possibility of a late pickup.](docs/office.png)

Choose **Closing cover → Challenge this connection**. Explain why a late pickup is still uncertain and what would change your mind. Save your view, then **Read the staffing email**. Someone can stay until 23:30. How many seats did that add?

The four starting connections come from a [review of fictional records](examples/office.json). You can check the dated sources, dispute a connection or leave a narrower question. In a live folder, new files with similar wording can also surface for review. The [walkthrough](docs/changes.md) shows what gets saved for the next person.

### Something we missed?

Maybe the driver can’t get through the parking gate after hours. You can add that concern yourself.

1. Choose **Add a connection**. Explain why it matters, what would settle it and whom you’d ask. Enter `parking gate, gate code` and choose **Start watching**.
2. Choose **Add a practice note**. Try “The east parking gate locks at 22:15.” Atlas shows which phrase matched. Does the driver even use the east gate?
3. **Save a handoff**. Have a colleague open it in **Review new records**, select your proposal, and **Challenge this connection**. Even if they set it aside, a different note mentioning the gate code can bring it back.

You can try your own concern with different phrases. The [watch](web/proposals.js) checks the words you choose in later records. A match leaves the proposal unverified. Offline, add fictional notes or step through the remaining files. With a live folder, the page checks new files while it’s open.

## The driver got through. Did someone make the difference?

Choose **Compare the gate outcome** on the first page. Robin raised an access concern. Parker thought using another entrance would solve it. The driver’s first attempt failed. Facilities called. Five minutes after the first attempt, the driver got in.

Choose **Record what happened**. Compare both people’s original words with what the driver experienced. Was the call essential, helpful or coincidental? Cite the report and explain what remains uncertain. Entry through the gate still leaves six people’s return trip to verify.

![An example gate outcome credits Facilities with helping and compares each original view with the result.](docs/outcome.png)

The [walkthrough](docs/changes.md) shows how to add a correction and keep watching. The first outcome fixes the list of earlier views. Each update preserves earlier assessments.

## What would you miss on a busy morning?

Choose **Open the morning review** on the first page, or open `demo/questions.html` directly. The office has five things worth checking. Nobody had to type a question to find them.

Start with **Morning reports**. Read the two records and choose **Check the sender’s log**. Would you ask the sender to try again? Now choose **Trace the deliveries**. See whether you’d make the same phone call.

Try the staff departure, conflicting approval guides, booking repair and handwritten passes. Each question shows why it came up, who could check it and what a useful answer would include. **Add your own view** if you disagree. **Download shift notes** saves a text file with the questions, selected evidence, suggested next steps and your comments. Refreshing the page clears your choices.

The review uses [five rules](questions.py) and a small set of fictional records. The [review guide](docs/morning.md) explains how changing a record can change which questions appear.

## What if nobody wrote a rule for it?

Choose **Explore the documents** or open `demo/discovery.html`. A local AI read six fictional emails, six PDFs and six notes. Its first question is worth asking. Part of its explanation is wrong.

1. Read the transport question. The tour ends at 22:05. The last shuttle leaves at 21:40.
2. Open **The AI left out a possible source**. Compare the date and seat count in the vehicle diary with the booking email. Select **Use this record in my challenge**. What still needs to happen before you promise 18 guests a ride home?
3. Record your objection and choose **With one new note**. Look for the question about a library loan. Both readings used the same instructions. Nobody wrote a rule for shuttle times or library loans.
4. **Download review notes** keeps the AI’s suggestion, the records it cited and your challenge together. In the offline exercise, save a handoff before refreshing to keep your original questions and challenges.

The offline exercise replays saved model output. The [document guide](docs/discovery.md) shows how to try your own fictional note, run the model on this computer and ask it to reconsider an objection. You can check every file yourself.

![The office review catches an uncited source behind a transport question](docs/discovery.png)

## Try a handoff

The links at the bottom of the first page take you to a fictional observatory. Think of an office changing filing systems. Today’s files are arriving again. Can you still find yesterday’s?

| Choose | What to try |
| --- | --- |
| **Make a decision before seeing the outcome** · about 5 minutes | Pick a shift note, explain your choice and say what would change your mind. Choose **Record and see what happens next**. You get two decisions, then a chance to review them. |
| **See what happened and who can cover** · about 2 minutes | This reveals the outcome. At 22:00 open **Worth asking** and compare the two lists. They have the same number of entries. Why is the switch on hold? Try **Night lead leaves at 22:00**. Move to 23:00 and turn the switch on again. Who can find an old image now? |

**Want a second opinion?** Choose **Pause for a second opinion**, then **Download handoff**. Give your colleague the same exercise folder and the downloaded file. They open `demo/judgment.html`, choose **Open handoff** and select the file. They can disagree or continue with your decision. [See the steps and an example](docs/judgment.md).

Use fictional details only. Nothing is sent. Download your record before closing or refreshing the page. The file contains what you wrote, and anyone with it can read or edit it.

## Try the local workspace

This optional version lets you play both sides of a conversation, search sample documents and keep a history. You need the full project and Python 3.10 or later. The office ZIP contains just the browser exercises and license.

Open a terminal in the project folder. Run `python3 start.py --fresh` on Linux or macOS, or `py -3 start.py --fresh` on Windows. Open the private link it prints and keep the terminal open.

1. In **Migration**, select **Ask Investigation** and then **Open Investigation**.
2. Select **Run source check**. Read the answer. Choose **Import simulated reply**, then **Run source check** again.
3. Select **Open Migration**. Open the original evidence for each check to see what changed. Record who will ask for written approval and choose **Save decision and close question**. The file remains on hold.

The sample uses a small set of reviewed documents. It sends no email, contacts no outside AI service and grants no approval. Stop with Ctrl+C. The practice history disappears when the program stops. Omit `--fresh` to keep a separate history on this computer. Anyone with local access can select any role.

[Workspace walkthrough](docs/console.md) · [How to check a saved answer](docs/research.md) · [Platform guide](docs/platforms.md)

<details>
<summary>Set up your own tabs or run the tests</summary>

### Set up your own tabs

Each tab represents a part of the job. Call them whatever makes sense in your office. The example below creates three tabs and starts a workspace that remembers conversations after you close it. On Windows replace `python3` with `py -3`.

```sh
python3 start.py --init studio --lanes delivery discovery review
python3 start.py --project studio
```

I use [Zellij](https://zellij.dev/documentation/installation) to keep several terminal tabs open together. Add `--zellij` to the second command to use it. The browser and terminal share the same saved history. The [walkthrough](docs/workshop.md) shows a small program comparing two files and reporting the differences to the person who asked.

### For engineers and reviewers

A person, a script or a permitted AI tool can return a finding through the same [message interface](docs/console.md). The working example includes a [file comparison](verify.py) and a [local document search](docs/research.md). Teams can keep their existing ticket systems and choose where a model adds value. Live connections to those systems would need separate permissions and integration work.

| Command | What to check |
| --- | --- |
| `python3 start.py --tour` | Read a complete exchange in the terminal. |
| `python3 run.py` | In `build`, inspect the two browser exercises, shift instructions, task spreadsheet and approved update. |
| `python3 ci/package.py --target office` | Build the browser-only ZIP from the eight bundled pages and the license. |
| `python3 start.py --inbox arrivals` | Check the six incoming example files in one batch. Open **Review new records**. |
| `python3 discovery.py` | Verify the 18 original files and the six PDF transcripts against the file list. |
| `python3 validate.py` | Check the five files at four times, with and without the lead. |
| `python3 -m unittest discover -s tests -v` | Test bad inputs, conflicting results, altered outputs and recovery after a restart. |

The approved update stays empty when the wording lacks a matching review. Closing a discussion leaves the actual work checks unchanged. If a required check fails again, dependent tasks lose their earlier clearance and the history remains visible.

[Design and next steps](docs/design.md) · [Testing on each operating system](docs/platforms.md) · [Sample records](case/)

</details>

## License

[MIT](LICENSE) covers this repository’s original code, documentation and fictional examples. Zellij and Python are separate dependencies.
