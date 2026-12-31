# What needs a closer look?

On Monday morning, the office has five questions hiding in routine records. Open `demo/questions.html` in the extracted folder. The **Morning review** link in the sample workspace opens the same exercise.

## A three-minute exercise

1. Choose **Morning reports**. Open the original records. Four reports are missing from the front desk inbox. Would you ask for a resend?
2. Choose **Check the sender’s log**. Could a report be marked sent and still fail to reach the right desk?
3. Choose **Trace the deliveries** too. This adds a second record. Now decide whom to call and what to ask. Use **Add your own view** to write down your reasoning.
4. Open another question. Your choices stay in the page as you move around. **Clear selected checks** takes one question back to its original evidence and keeps your comment.
5. Choose **Download shift notes** before closing the page. Give a colleague the text file. Can they find the record behind your decision and explain what remains uncertain?

![The two delivery checks point to a different mailbox. A supervisor still needs to check who reads it.](morning.png)

## What raised each question?

| Look for | What would help settle it? |
| --- | --- |
| A daily report is due and a search of one inbox cannot find it. | Trace the missing dates to their destination. Check whether someone is reading the reports there. |
| Work remains assigned to someone who left. | Match each duty to an assignment and a person who has demonstrated the work independently. |
| Two instructions name different approvers for the same request on the same date. | Ask the person responsible for the rules to reconcile them in writing. Check permission for this specific file separately. |
| The supplier reports a repair, but the office lacks a complete test. | Have a receptionist find a sample booking and open its attachment in the same test. |
| Staff keep using the paper process after a repair. | Compare distinct pass numbers against training and shift notes. A repeated entry can describe the same pass. |

**Explored** means you have selected at least one check for that question. The office still has to decide what to do. An empty search of one inbox tells you nothing about the other inboxes. Finding a file tells you nothing about who read it.

The suggested contacts and next steps are part of the exercise. Nothing is sent. The downloaded text file includes all original questions and their sources, only the follow-up checks still selected, and your comments identified as unverified. Anyone with the file can read and edit it. Use fictional details.

## For someone testing the rules

The [sample](../case/morning.json) distinguishes the 09:00 review from records obtained later that morning. Two entries refer to the [reviewed email excerpts](../archive/catalogue.json). The [rules](../questions.py) compare dates, assignments, test results and individual pass numbers. A person wrote the questions, explanations and suggested checks. This exercise has no access to your actual inbox, company systems or workspace history.

The rules run when the bundled examples are built or when the sample workspace serves the review. Both versions include all possible follow-ups in the page. The controls let you compare the four combinations of evidence for each question. A person can inspect the source to see later information.

To see a question disappear, try this in a disposable copy of the full project. In record M2, add the four dates from M4 to the list of received dates. Run `python3 run.py --refresh-demos` (Windows, `py -3 run.py --refresh-demos`) and reopen `demo/questions.html`. The missing reports question disappears because every report is accounted for. The other questions remain. The [automated tests](../tests/test_questions.py) use separate copies of the data to try similar changes without editing the project.
