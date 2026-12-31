# Practice a handoff with a colleague

At 22:00 the team has a limited window to take pictures before daylight. A new picture got through, but older records disagree. What can continue safely while the team investigates?

## Make a decision on your own

1. Open `demo/judgment.html`. Choose a shift note that matters to you. Look below the list to see who is responsible for the check and which other tasks depend on it.
2. Fill in the five short fields. The exercise asks for your role, your decision and reasoning, the strongest objection, who can approve the plan and when to reconsider. If you don’t know who can approve it, say whom you would ask.
3. Choose **Record and see what happens next**. At 23:00, what can the deputy do alone? Compare the records about signing in, finding an image and restarting the service.
4. After the second decision, review your reasons against what happened. Describe what you would change, then choose **Download handoff with my review**. Refreshing or closing the page clears your work.

![A decision in progress with a selected record, the work it affects and an objection](decision.png)

## Pause at either decision

Choose **Pause for a second opinion** after filling in the fields. You and your colleague can now work from the same set of facts.

- **Continuing alone?** Choose **Continue with this decision**. There’s no need to type it again.
- **Asking a colleague?** Choose **Download handoff**. Look in Downloads for a file such as `judgment-handoff-1.json`. Give them the exercise folder from the same version and that file. Nothing is sent automatically.
- **Receiving a handoff?** Open `demo/judgment.html` in a fresh tab. Choose **Open handoff** and select the downloaded file. Opening the file by itself shows text. If the import fails, check that you have the same version of the exercise and an unchanged download.

Read the first decision. You can accept it for the exercise or select different notes and add a second opinion. For example, if you could not open a log, choose **Could not check**, explain where you looked and choose **Add to this decision**. Finish the decision fields, then choose **Record and see what happens next**. Both accounts remain visible. Download a new copy to keep the changes.

## What does a missing record tell you?

| What you saw | What you can say | What to check next |
| --- | --- | --- |
| Image A04 appears in the original list and is missing from the complete first copy. | This copy is missing an expected image. | Can the team recover it from a different copy? |
| You couldn’t open the search log. | You still don’t know whether anyone found an old image. | Can someone else find it and compare its value with the original? |
| The waiting list is empty and one new image arrived. | The backlog cleared and that delivery worked. | How will you know if the next delivery fails? |

## Limits and validation

The local page contains the complete case so it can run offline. It reveals only the current observations in the interface. Scenario time stays separate from when a participant happens to open the exercise. A participant can inspect the source or consult the replay. Treat this as a rehearsal, with no claim of a blind assessment.

The exercise labels information that participants add. It cannot change the underlying test results, clear a prerequisite, grant authority or enter the reviewed bulletin. A handoff is an editable account, and the next operator should question its contents. The file includes a code that identifies this version of the exercise. It does not authenticate a person or prove that a statement is true. The importer rejects extra fields, references to future events, invalid sequences and mismatched editions. Only recorded decisions and the final reflection travel. Drafts disappear on reload. Use fictional information.

The [readback check](../validate.py) compares generated files with the supplied evidence and reviewed wording before replacing existing files. It checks the selected replay, evidence cutoffs, handoff index, assignments, verifier identities and bulletin fields. A mismatch stops the build. A consistent set of files can still reflect a mistaken source, which is why the decision record asks what would invalidate the call.
