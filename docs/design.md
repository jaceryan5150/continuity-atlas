# How the exercise works

The example combines three concurrent jobs. An operator restores the observing feed, an investigator accounts for the data already collected and a change chair decides when to retire the previous index. One team may finish while another is waiting for proof.

## Reading the examples

The [research desk](research.md) shows two answers to the same vendor question. Both come from the [same document search](../research.py) as the live workspace, before and after adding the sample reply. The offline page stores these answers in the file. It cannot run a new search.

The [morning review](morning.md) looks for patterns before someone asks a question. It uses a separate example with dated records, including two reviewed email excerpts from the vendor exercise. The [review logic](../questions.py) decides which questions apply and evaluates each combination of follow-up records. The offline page stores those combinations so readers can compare outcomes without contacting a service.

[Discovery](discovery.md) asks a model to suggest questions across 18 fictional emails, PDFs and notes. The [reader](../library.py) checks each file and each PDF’s text transcript against the fingerprints in the [source list](../corpus/index.json). The [code](../discovery.py) sends the model each distinct text once, so a forward with the same wording counts as one source. Each proposed question must cite at least two records. The software checks that the references exist. A person still needs to decide whether the records support the claim.

The [offline page](../demo/discovery.html) shows saved questions and a second look at each one. Challenging a suggestion leaves the original records and release decisions unchanged.

The [team study](trial.md) uses four fresh cases. The facilitator randomly assigns 2, 4 or 8 operators to two groups. One group gets AI suggestions and the other works unaided. Each operator stays in the same group. One person from each group handles each case.

A reviewer sees only the note and its evidence, with the group hidden. After three days, two other people each take over one handoff per case. An immediate rehearsal is available separately.

The [completed study](sample.md) uses suggestions saved from a local AI model. All decisions, ratings and times are scripted to illustrate how the report works. Participants should wait until the study ends to open this example because it reveals the cases and answers.

The [decision exercise](judgment.md) asks what you would do with the records available at two moments. The replay shows the full sequence. Moving to another time restores the recorded staffing. Turning the switch on tests who could cover if the lead left at that point. It keeps earlier results intact. **Worth asking** draws on the current checkpoint’s results, queue and available cover. It can call attention to a missing test without changing a single task or approval.

## Information flow

```mermaid
flowchart LR
    A[Authored actions and roles] --> R[Checkpoint replay]
    L[Time ordered event log] --> R
    F[Instrument and catalogue exports] --> C[Digest and frame comparison]
    C --> R
    R --> D[Release path and evidence]
    R --> S[Shift plan and restart note]
    R --> B[Edition check]
    M[Reviewed copy] --> B
    B --> P[Bulletin]
```

The Python engine computes the work state once per checkpoint and staffing assumption. The browser receives these views and handles navigation. The shift files use the selected checkpoint. The bulletin writer projects only the reviewed fields, so a reader of the bulletin receives a different file from an operator using the replay.

| Question | Authoritative input | Rule |
| --- | --- | --- |
| What work is required? | [Mission](../case/mission.json) | Each action has an accountable role and a test. Every branch of the prerequisite graph must reach the release decision. Cycles are rejected. |
| What happened by the cutoff? | [Event log](../case/events.jsonl) | UTC observations are ordered. An event ID appears once. Repeated signals can reference one action. Ticket updates have their own lifecycle. |
| Which frames differ? | [Instrument export](../case/instrument.csv) and the two captured catalogue reads | Validate the fixture digests, then compare unique frame keys, multiplicity and the filter/count payload. Preserve failed readings after a successful replay. |
| Who can execute a check? | Assigned role and a task-specific handoff observation | A proposal to take responsibility confers no capability. The model requires an authored demonstration by a different operator before substitution. |
| What can be released? | [Reviewed editions](../case/updates.json) | The edition must match the checkpoint, release state and the fingerprint of the copy plus supporting event history. An edit requires a fresh review. |

The event log describes the results of human tests. The engine computes the file comparison directly. A reviewer still decides whether a real-world check is adequate. The fixture digests detect drift in the supplied data. The exercise assumes trust in the fixture author and reviewer identities.

## The control loop

The exception stock is measured from a known empty opening balance. Each interval adds newly diverted frames and subtracts verified removals. At 22:00, four carried over, one entered and two cleared, leaving three. The next interval ends at zero. The operator must still send a new observation through the repaired path. Another arrival invalidates that clearance and any downstream acceptance.

When a check fails or becomes unknown, the engine revokes the affected proofs, including dependent sign-off. The original evidence remains inspectable. When a prerequisite is restored, each affected dependent needs a fresh check. A release that has been withdrawn in the simulation represents a need for reassessment. External actions are outside this model.

The immediate work list includes tasks whose prerequisites have passed. A missing operator is shown explicitly. The list sorts by how many distinct actions follow each task and breaks ties by ID. A downstream count describes reach. Calendar commitments, effort and urgency require their own inputs.

## Reproduce a failure

The integrity tests change isolated copies of the fictional case. Run them with `python3 -m unittest discover -s tests -v`.

| Perturbation | Observable outcome |
| --- | --- |
| Close the archive ticket early | The proof requirements persist. |
| Supply the replay export as the only custody evidence | The build refuses the incomplete capture. |
| Record an unknown recovery test immediately before sign-off | The sign-off lacks its prerequisite and the build refuses it. |
| Record another relay failure after sign-off | Only preservation remains valid. The release returns to pending. |
| Change a supporting observation after wording was reviewed | The old bulletin is withheld even when the release state is the same. |

The build checks the entire exercise up front, including files needed by later checkpoints. Checkpoint views limit the time horizon of the displayed events. The rendered HTML holds the full exercise, so only the separate bulletin is designed for a narrower audience. The [readback check](../validate.py) inspects staged files before replacing any prior output. Files are replaced individually after validation. The [decision rehearsal](judgment.md) uses dated evidence and leaves acceptance unchanged. Use separate output directories for concurrent runs.

## The workspace and the exercise

The [launcher](../start.py) selects the example or a named project. It renders native tabs from the same names used by the browser and command line. The browser passes typed actions through [the dispatcher](../workspace.py) into [the console](../console.py). Both paths append to the same local conversation journal for the selected project. The source desk maintains a separate history of questions, citations and revisions for the exercise. A worker can reference a source record or post an independently calculated result. A reply has no effect on recorded acceptance, even if the author labels it successful.

The [handoff test](workshop.md) demonstrates how an operator launches the comparison worker and recovers both readings. A new deployment could use the same operator interface with its own checkers, each returning an observation, a reference and an explicit limit on the conclusion.

## Decisions over time

The [follow-up exercise](changes.md) starts with the original five questions and separately authored opening judgments. The browser uses one matching function for a saved practice sequence and an explicitly selected local inbox. It compares incoming text with the question, related sources and operators’ reasoning. A candidate match asks for review. It cannot change the last human disposition. Neither folder imports nor judgments feed the release engine.

The [local journal](../tracking.py) appends files, judgments, challenges, questions and manual links under the selected folder and sample edition. Incoming files are identified by content hash. A call refers to the log entries reviewed with it. If another tab records a change before the call is committed, the server refuses the stale write and keeps the new evidence.

## Compare the human decisions

The [comparison exercise](comparison.md) keeps the first and second reading separate. The [builder](../evaluation.py) checks the distinct documents, saved suggestion and four later records against the reviewed versions. The [answer key](../web/value.js) and inputs determine which handoffs can be reopened together. Results are recalculated from the saved choices. Files are editable and the exercise cannot authenticate participants.

The reader picks a note to send. A successor describes the inherited call before opening the updates. Understanding the note, inheriting a supported call, correctly adapting and doing so without the previous operator’s help are different checks. An optional second results file compares both notes from the same two readings. The financial model accepts user assumptions only.

## Implementation plan

**Working today.** A single command validates the three synthetic manifests, replays the event log, derives the graph for two staffing scenarios, and emits the operator and bulletin files. The reference exercise has one release goal. It models prerequisites and demonstrated cover at the level of a single action.

The next increments each test a different operating assumption. They are proposals.

| Order | Deliverable | How to decide it works |
| --- | --- | --- |
| 1 | A second, independently authored synthetic case with a late or unavailable source | Use the same replay engine. A late record changes the next edition while earlier decisions remain reproducible. Distinguish collection time, event time and review time. |
| 2 | A structured handoff rehearsal for detection, interpretation, authority, execution and verification | Remove one operator and identify exactly which stage needs new access or knowledge. Repeat with a witnessed transfer and show which risks remain. |
| 3 | A shift calendar with capacity and decision windows | Schedule actionable work against actual available roles and flag impossible overlaps. Keep unknown durations visible. Test a missed window and a delayed approval. |
| 4 | A synthetic publisher and a separate read-only viewer | Match a complete release to its manifest. Simulate a sleeping producer, a partial transfer and a restart. Alert on source age, serve the last good edition and rehearse rollback. |
| 5 | An independent portfolio review | Reproduce the output from a fresh clone, inspect every tracked file and image, confirm all examples are invented, and review the claims and access setting before any public release. |

All eight examples work offline. Only a new Discovery reading needs a local model.
