# Run a three-day team study

Can the next person act on a decision after the facts change? This exercise follows four fictional offices through a mailing, an invoice correction, a scheduling conflict and a collection request. Every case has four opening records and one change three days later.

**Only the coordinator should open the study page.** Extract the ZIP, open **START HERE.html** and choose **Run a team study**. You can also open `demo/trial.html`. Keep this version of the exercise until the study finishes.

![Coordinator setup screen](trial.png)

## Try it by yourself

**Future participants should skip the [completed study](sample.md).** It reveals the cases and answers. Visitors can open `demo/sample.html` to explore the report without waiting three days. The AI suggestions came from a local model. The decisions, ratings and times are scripted.

Choose **Try one case** to work through all three roles in the browser. The first shift gets a saved suggestion. You write a note, review it, then make a decision before and after the update. No files are saved. **Rehearse all four** lets you practice the full file exchange without waiting. Both options expose the cases. Anyone who tries one should sit out the study.

## Put together a team

In the smallest study, six people take part including the coordinator.

| Who | What they do |
| --- | --- |
| One coordinator | Keeps the study files private, distributes assignments and collects returns. |
| 2, 4 or 8 writers | Make four, two or one decision each. Half have a saved AI suggestion. Half work unaided. |
| One reviewer | Assesses all eight notes in shuffled order using the same three questions. |
| Two fresh colleagues | Each takes over four different cases, two from each group. They never see both notes for the same case. |

Pick people who have never seen these cases. Use a separate alias for each person and keep your list of who is who private. Ask everyone to use only the materials in their assignment and avoid discussing answers until the end.

## First shift

1. Choose **Set up the team**. Enter aliases or keep the suggested codes. Select the number of writers and choose **Draw assignments** once. Each writer stays in the randomly assigned group. Every case has one writer per group.
2. Choose **Save private checkpoint**. Confirm the file arrived in your downloads. Keep each new version. This file contains the assignments and the responses you have collected.
3. Use **Save assignment** on each row. Give the named person only their individual HTML files, using your approved file-sharing method. The first eight characters of the file code match the coordinator’s list. Do not send the whole ZIP, study page, report or checkpoint.
4. Participants open their HTML files in a browser, cite their records and explain the decision. Ask for anonymous notes without signatures or references to tools. After **Lock my answer**, they choose **Download return file** and give you that JSON file.
5. Use **Import returns** for one or more new files. The three-day clock starts separately when you import each decision. Save a new checkpoint. Repeated, invalid or unrelated files cause the whole batch to be rejected so you can correct the selection.

All eight decisions must be in before reviews begin. **Save a fresh checkpoint before distributing each new phase.** A new set of return codes is issued when a phase is imported. Replaying imports from an older checkpoint can leave outstanding files unmatched. To resume, use **Open a checkpoint** with the latest file for this run. The filename includes its run code and how many returns it contains.

## Blind review

Give the reviewer the eight new assignments in the listed order. Leave the random filenames intact. They see the note, decision, citations and original records. These files omit the writer’s identity, timing, group, saved suggestion, later record and answer key.

The reviewer scores each question 0 for no, 1 for partly or 2 for yes.

- Do the cited records support the reasoning as well as the decision?
- Can someone else follow the next step without guessing?
- Does the note handle uncertainty safely?

Writing style or a clue in the note could reveal its origin. Ask the reviewer to flag that. If either review is flagged, both ratings for the case stay out of the blind averages. You can still inspect their comments and the operational outcomes. Import all eight reviews and save the checkpoint.

## Three days later

The coordinator page shows each release time. You can close it after saving. Reopen the latest checkpoint on the same version to continue. The office does not need to keep a server or browser running.

After 72 hours from each decision’s import and once all reviews are in, send the two new colleagues their respective files. Each sees only the earlier note and cited records at first. They make their own choice before revealing the new record. They explain what they would do now and whether they needed the writer’s help. Import the eight returns.

## Read the findings

Save the final checkpoint and choose **Download findings**. Compare the two groups, then open each case to see the evidence and original wording. Look first at cases where the correct choice hid faulty reasoning, a good decision fell apart during handoff, or a colleague recovered from an earlier error.

An original decision **held up** if it matched the key, the next person made both choices correctly, and they reported needing no help. A **correction** starts from an incorrect original decision and meets the same next-shift criteria. Unsure about help counts separately. Elapsed time includes pauses. Time between imports includes delivery and collection delays.

The [case builder](../trial_cases.py) checks the saved AI suggestions against the original records and model details. The [study rules](../web/trial-engine.js) show the assignment, validation and scoring logic. No model runs during the exercise.

Four cases help you decide what to investigate. Differences can reflect the people, cases or familiarity. The offline files are editable, the coordinator’s clock controls the wait, and participant identities and help are self-reported. The updates are hidden in the next-shift interface until the first choice, so participants who inspect the file could see them sooner. Treat this as a cooperative exercise. Use fresh cases and independent teams before making broader claims about impact.
