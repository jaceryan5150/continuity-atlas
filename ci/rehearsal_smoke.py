"""Exercise the offline demos in isolated headless Chrome profiles."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]

WELCOME = """
const el = selector => document.querySelector(selector);
if (!el("#after").hidden || el("#exercise").hidden) throw Error("Missing opening question");
el("#before summary").click();
if (!el("#before details").open || !el("#before .source") ||
    el("#before").innerText.includes("duty superintendent")) throw Error("Bad initial sources");
el("#reveal").click();
if (el("#after").hidden || document.activeElement !== el("#after h2") ||
    !el("#after .answer").innerText.includes("duty superintendent") ||
    !el("#after .next").innerText.includes("written approval")) throw Error("Missing approval boundary");
el("#after summary").click();
if (!el("#after .source").innerText.includes("2032")) throw Error("Missing dated reply");
"""

MORNING = """
function expect(ok, message) { if (!ok) throw Error(message); }
const press = selector => el(selector).click();
const first = "#options button:first-child", second = "#options button:last-child";
const pick = index => press("#topics button:nth-child(" + index + ")");
const displayed = () => el("#result").innerText;
expect(el("#topics").children.length === 5 && el("#result").hidden, "Missing opening questions");
expect(!shiftNotes().includes("M4 ·") && !shiftNotes().includes("A4 ·"), "Future evidence in download");
press("#original");
expect(el("#records").innerText.includes("Mailbox search"), "Missing dated sources");
press(first);
expect(displayed().includes("4 of these reports sent") && !displayed().includes("Daily operations"),
       "Sending confused with receipt");
press(second);
expect(displayed().includes("Found in another mailbox") && displayed().includes("Daily operations"),
       "Missed new mailbox");
el("#note").value = "Check the reading schedule.";
el("#note").dispatchEvent(new Event("input"));
pick(2);
press(second);
expect(displayed().includes("Cover unconfirmed"), "Practice alone granted cover");
press(first);
expect(displayed().includes("Review delivery charges"), "Missing remaining duty");
pick(3);
press(first);
expect(displayed().includes("Conflicting instructions"), "Historical signature treated as current");
press(second);
expect(displayed().includes("No permission for this file"), "Authority mistaken for approval");
pick(4);
press(second);
expect(displayed().includes("Office test needed"), "Status page treated as a completed test");
press(first);
expect(displayed().includes("A step failed") && displayed().includes("attachment"), "Missed partial failure");
pick(5);
press(first);
press(second);
expect(displayed().includes("4 linked to training") && displayed().includes("2 linked to reported jams"),
       "Could not account for manual passes");
expect(el("#progress").innerText.includes("5 of 5"), "Exploration count drifted");
press("#next-question");
expect(el("#note").value === "Check the reading schedule." && shiftNotes().includes("M4 ·"), "Lost history");
press("#rewind");
expect(el("#result").hidden && !shiftNotes().includes("M4 ·") && shiftNotes().includes("Check the reading schedule.")
       && shiftNotes().includes("W4 ·"), "Reset changed unrelated evidence or note");
"""

DISCOVERY = """
function check(ok, message) { if (!ok) throw Error(message); }
function type(id, value) {
  get(id).value = value;
  get(id).dispatchEvent(new Event("input", {bubbles:true}));
}
const select = (id, index) => get(id).children[index].click();
check(!get("app").hidden && get("live").hidden && !token, "Unexpected model connection");
check(get("source").length === 18 && get("counter").length === 18, "Copy counted twice");
check(![...get("counter").options].some(o => o.value === "d10"), "Can cite an omitted copy");
check(get("records").innerText.includes("21:40") && get("records").innerText.includes("22:05"), "No source text");
get("browse").click();
type("search","EVENING vehicle");
check(get("source").length === 1 && get("preview").innerText.includes("twelve-seat"), "Missing diary");
type("search","no matching records");
check(get("source").disabled && !get("preview").textContent, "Old match displayed");
get("browse").click();
get("leads").querySelector("summary").click();
get("leads").querySelector("button").click();
check(get("counter").value === "d05" && get("evidence").innerText.includes("overtime"), "Lost counterexample");
get("second").querySelector("summary").click();
check(get("reply").innerText.includes("Another AI reading"), "No second opinion");
const opening = get("question").textContent;
type("reason","   ");
get("objection").requestSubmit();
check(!get("history").childElementCount, "Accepted blank challenge");
type("reason","Can all 18 ride? <b>Check</b>");
type("call","Narrow the question");
type("next","Ask about a second trip.");
select("topics",1);
select("topics",0);
check(get("reason").value.includes("18") && get("counter").value==="d05", "Lost draft on navigation");
get("objection").requestSubmit();
type("reason","Count only confirmed seats.");
get("objection").requestSubmit();
check(get("history").children.length===2 && !get("history").querySelector("b,.ask"), "Unsafe or lost objection");
select("runs",1);
check(get("added").innerText.includes("green-circle") && current().item.refs.includes("note") &&
      get("records").innerText.includes("weeklong") && get("second").hidden, "No newly grounded question");
check(get("history").childElementCount===0, "Mixed different editions");
select("runs",0);
check(get("question").textContent===opening && get("history").children.length===2, "Overwrote first reading");
const text = handoff();
check(["d05","Narrow the question","second trip","Count only confirmed","overtime","green-circle"].every(
  part => text.includes(part)), "Incomplete handoff");
check(!performance.getEntriesByType("resource").some(r => r.name.startsWith("http")), "Network request");
"""

FOLLOW = """
function expect(ok, message) { if (!ok) throw Error(message); }
function change(id, value) {
  get(id).value = value;
  get(id).dispatchEvent(new Event("input", {bubbles:true}));
}
const step = () => get("receive").click();
const view = key => get("follow-list").querySelector("[data-key="+key+"]").click();
const needs = () => [...get("follow-list").querySelectorAll(".needs")].map(n=>n.dataset.key).sort().join(",");
get("follow-button").click();
expect(needs()==="" && get("earlier").innerText.includes("Sam"), "Missing opening call");
expect(!watcher.notes().includes("withdrawn the van"), "Future record in opening handoff");
step();
expect(needs()==="q1" && get("signals").innerText.includes("12") && get("unresolved").innerText.includes("6"),
       "Wrong scope of signed slip");
step();
expect(needs()==="q1" && get("arrival-news").innerText.includes("No automatic match"), "Unrelated note promoted");
step();
change("operator","Ari");
change("rationale","Both vehicles now listed. <b>Check</b>.");
change("decision","Resolved");
get("judge").requestSubmit();
expect(needs()==="" && get("earlier").innerText.includes("Ari") && !get("earlier").querySelector("b"),
       "Operator decision missing or rendered markup");
step();
expect(needs()==="" && get("arrival-news").innerText.includes("Counted once"), "Forward changed status");
change("rationale","Draft for next shift");
step();
expect(needs()==="q1" && get("signals").innerText.includes("withdrawn") &&
       get("save-judgment").disabled && get("rationale").value.includes("Draft"), "Unseen withdrawal could be cleared");
get("accept-new").click();
change("operator","Jo");
change("remaining","Confirm replacement seats.");
change("rationale","The second vehicle is unavailable.");
get("judge").requestSubmit();
expect(needs()==="" && get("earlier").innerText.includes("Jo"), "Second review failed");
step();
expect(needs()==="q2" && get("unresolved").innerText.includes("14"), "Wrong workshop review");
view("q1");
get("trail").open=true;
expect(["Sam","Ari","Jo","withdrawn"].every(word=>get("entries").innerText.includes(word)), "Lost judgment");
expect(get("outgoing").value.includes("replacement seats"), "Handoff lost next check");
expect(watcher.notes().includes("Counted once") || watcher.notes().includes("Same text as"), "Missing copy receipt");
const saved = JSON.parse(watcher.serialize());
expect(saved.events.length===8 && !saved.events[0].doc, "Unbound handoff");
get("new-topic").open=true;
change("own-actor","Morgan");
change("own-question","Who keeps the spare garden shed key?");
change("own-test","Check where the key is kept.");
get("add-topic").requestSubmit();
expect(needs()==="q2,w9" && get("signals").innerText.includes("green ring"), "New question missed earlier evidence");
view("q5");
get("file-list").querySelector("button").click();
expect(needs()==="q2,q5,w9", "Could not link a missed record");
"""

OFFICE = """
function expect(ok, message) { if (!ok) throw Error(message); }
const events = () => JSON.parse(watcher.serialize()).events;
const branch = key => get("office-branches").querySelector("button[data-edge=" + key + "]").click();
const details = () => get("office-detail").textContent;
function review(actor, view, reason, next, cite) {
  get("office-challenge").open = true;
  for (const [key, value] of Object.entries({actor, view, reason, next, cite})) {
    const field = get("office-" + key);
    field.value = value;
    field.dispatchEvent(new Event("input", {bubbles:true}));
    expect(field.value === value, "Unavailable review choice " + key);
  }
  get("office-review").requestSubmit();
}
get("follow-button").click();
for (let i = 0; i < 5; i++) {
  expect(get("office").hidden, "Showed connections before the withdrawal");
  get("receive").click();
}
expect(!get("office").hidden && get("office-branches").querySelectorAll("button[data-edge]").length === 4,
       "Missing office connections");
for (const [key, edge] of Object.entries(sample.office.edges)) {
  branch(key);
  const source = sample.office.sources[edge.source];
  expect([edge.documented, edge.inferred, edge.missing, edge.owner, edge.check, source.text,
          sample.follow.arrivals[4].text].every(part => details().includes(part)),
         "Missing explanation or source for " + key);
}
branch("closing");
expect(!details().includes("23:30") && !watcher.notes().includes(sample.office.reply.text),
       "Leaked the later staffing email");
review("Ari", "Challenge", "  ", "Confirm departure.", "entry:5");
expect(events().length === 5, "Accepted an empty reason");
review("Ari", "Challenge", "The ride might arrive <em>early</em>.", "Check the booking.", "office:02-closing.md");
const first = events().at(-1);
expect(first.type === "connection" && first.edge === "closing" && first.trigger === 5 &&
       first.cite === "office:02-closing.md" && first.version === sample.office.version &&
       get("office-history").textContent.includes(first.reason) && !get("office-history").querySelector("em"),
       "Lost the operator's objection or treated it as markup");
branch("notice");
expect(!get("office-history").textContent.includes(first.reason), "Objection moved to another connection");
branch("closing");
get("office-challenge").open = true;
get("office-reason").value = "A draft before relief was confirmed.";
get("office-reason").dispatchEvent(new Event("input", {bubbles:true}));
expect(!get("office-reply").hidden, "No way to read the later email");
const pendingBefore = get("pending").innerText;
get("office-reply").click();
expect(get("pending").innerText === pendingBefore, "Staffing changed an unrelated decision");
expect(details().includes("23:30") && get("office-history").textContent.includes(first.reason) &&
       !get("receive").disabled, "Reply erased a challenge or consumed the workshop arrival");
expect(get("follow-list").querySelector('[data-key="q1"].needs'), "Staffing settled the ride");
expect(!get("office-stale").hidden && get("office-save").disabled &&
       get("office-reason").value.includes("A draft"), "Earlier draft could bypass the new evidence");
get("office-accept").click();
review("Jo", "Narrow", "Cover ends at 23:30.", "Check the last departure.", "entry:7");
const second = events().at(-1);
branch("cost");
expect(!details().includes(sample.office.reply.text), "Staffing changed an unrelated cost check");
expect(second.type === "connection" && second.actor === "Jo" && second.view === "Narrow" &&
       second.cite === "entry:7" && watcher.notes().includes(first.reason) && watcher.notes().includes(second.next),
       "Missing earlier or later view in handoff");
get("receive").click();
const expected = sample.follow.arrivals.map(doc => doc.file);
expected.splice(5, 0, sample.office.reply.file);
expect(events().filter(e => e.type === "record").map(e => e.file).join() === expected.join() &&
       get("receive").disabled && get("follow-list").querySelector('[data-key="q2"].needs'),
       "Final workshop file was lost or duplicated");

// A newly written note with two distinctive terms can surface without an authored file ID.
const quote = {title:"Another quote", text:"A replacement vehicle needs purchase authorization.", sha256:"new"};
const similar = officeCandidates(sample.office, sample.follow.arrivals,
  [{id:10,doc:quote}, {id:11,doc:quote,copy:"#10"},
   {id:12,doc:{title:"News",text:"Late Light walk",sha256:"other"}}, {id:13,doc:sample.office.reply}],
  text => new Set(text.toLowerCase().split(/[^a-z]+/).filter(w => w.length >= 4)));
expect([...similar.values()].flat().length === 1 && similar.get("cost")[0].file.id === 10 &&
       similar.get("cost")[0].why.includes("replacement"), "Possible connection ignored, duplicated or overclaimed");
"""

OFFICE_WITH_CHALLENGE = """
function expect(ok, message) { if (!ok) throw Error(message); }
const events = () => JSON.parse(watcher.serialize()).events;
const branch = id => get("office").querySelector("button[data-edge=" + id + "]");
const pending = () => branch("p6").textContent.includes("Possible match");
const detail = () => get("office-detail").textContent;
function submit(panel, form, prefix, values) {
  expect(!get(panel).hidden, "Missing form " + panel);
  get(panel).open = true;
  for (const [name, value] of Object.entries(values)) {
    const field = get(prefix + name);
    field.value = value;
    field.dispatchEvent(new Event("input", {bubbles:true}));
    expect(field.value === value, "Unavailable choice " + name);
  }
  get(form).requestSubmit();
}
const addNote = text => submit("practice-note", "add-note", "note-", {actor:"Nadia", text});
get("follow-button").click();
get("office-jump").click();
expect(events().length === 5 && !get("office").hidden, "Could not reach the withdrawal");
const siblings = () => Object.keys(sample.office.edges).map(key => branch(key).textContent).join("|");
const transport = () => get("follow-list").querySelector('[data-key="q1"]').textContent;
const before = siblings(), ride = transport();
const proposal = {actor:"Rowan", title:"Access after hours", owner:"Grounds crew", cite:"entry:5",
  reason:"The exit could lock before everyone leaves.", next:"Ask who has the key.", watch:"parking gate"};
submit("office-add", "add-connection", "add-", {...proposal, watch:"parking gate, ---"});
expect(events().length === 5, "Created a connection with an unusable phrase");
submit("office-add", "add-connection", "add-", proposal);
const first = events().at(-1);
expect(first.type === "proposal" && first.id === 6 && first.trigger === 5 && first.version === sample.office.version &&
       Object.entries(proposal).every(([key, value]) => first[key] === value), "Lost proposal details");
branch("p6").click();
expect([first.actor, first.title, first.reason, first.next, first.owner].every(part => detail().includes(part)) &&
       !pending(), "Proposal missing, unattributed or already matched");
const matched = "Security will padlock the PARKING-GATE at midnight.";
addNote(matched);
const note = events().at(-1);
expect(note.type === "note" && note.id === 7 && note.actor === "Nadia" && note.text === matched &&
       pending() && detail().includes(matched), "Missed a new note or its source");
const objection = {actor:"Rae", view:"Challenge", cite:"entry:7",
  reason:"That may be the east exit.", next:"Ask for a map."};
submit("office-challenge", "office-review", "office-", objection);
const review = events().at(-1);
expect(review.type === "connection" && review.edge === "p6" && review.cite === "entry:7" && !pending() &&
       get("office-history").textContent.includes(objection.reason), "Challenge lost the note or stayed pending");
"""

OFFICE_PROPOSAL = OFFICE_WITH_CHALLENGE + """
for (const text of ["New shelving for the pantry.", "The parking gateway was painted.",
                    "Parking tickets are beside the gate.", matched]) {
  addNote(text);
  if (text !== matched) expect(events().at(-1).text === text, "Lost an unrelated note");
  expect(!pending(), "Unrelated words, a partial phrase or a duplicate revived the concern");
}
const changed = "The parking gate now requires a badge.";
addNote(changed);
expect(pending() && detail().includes(changed) && detail().includes(first.reason) &&
       get("office-history").textContent.includes(objection.reason), "A fresh note lost the earlier reasoning");
expect(siblings() === before && transport() === ride, "An operator proposal changed another branch or the ride");
expect([first.actor, first.reason, objection.actor, objection.reason, changed].every(s => watcher.notes().includes(s)),
       "Incomplete proposal history for the next operator");
expect(!get("receive").disabled, "Operator notes consumed the sixth scheduled arrival");
const watched = new Map([["p6",{id:6,watch:"parking gate, gate code"}],["p9",{id:9,watch:"gate code"}]]);
const leads = proposalMatches(watched, [
  {id:5, doc:{title:"Parking gate",text:"Previously on file."}},
  {id:7, doc:{title:"Updated GATE-CODE",text:"For the service entrance."}},
  {id:8, doc:{title:"Parking",text:"Gate hours have changed."}},
  {id:10, doc:{title:"Change",text:"Gate code revised."}}
]);
expect(leads.get("p6").map(x => x.file.id).join() === "7,10" && leads.get("p9").map(x => x.file.id).join() === "10",
       "Matched across fields, lost a title match, or used evidence from before the watch");
"""


OFFICE_OUTCOME = OFFICE_WITH_CHALLENGE + """
function recordResult(values, comparisons) {
  const set = (id, value) => {
    const field = get(id);
    expect(field, "Missing outcome field " + id);
    field.value = value;
    field.dispatchEvent(new Event("input", {bubbles:true}));
    if (field.matches("select")) field.dispatchEvent(new Event("change", {bubbles:true}));
    expect(field.value === value, "Unavailable outcome choice " + id);
  };
  expect(!get("record-outcome").hidden, "Proposal cannot record an outcome");
  get("record-outcome").open = true;
  for (const [key, value] of Object.entries(values)) set("out-" + key, value);
  for (const {ref, assessment, explanation} of comparisons) {
    set("assessment-" + ref, assessment);
    set("explanation-" + ref, explanation);
  }
  get("outcome-form").requestSubmit();
}
const result = {actor:"Toni", when:"19 May at 00:08", result:"Succeeded", actual:"Both cars got out at 00:08.",
  intervention:"Made the difference", action:"Taylor held the west gate for eight minutes.",
  basis:"The gate log shows a midnight lock delay and no other open exit.", cite:"entry:7",
  next:"Confirm the next evening's lock time."};
const comparisons = [
  {ref:6, assessment:"Supported", explanation:"The gate would have locked before departure."},
  {ref:8, assessment:"Challenged", explanation:"The log names the west exit."}
];
recordResult(result, [comparisons[0], {...comparisons[1], explanation:" "}]);
expect(events().length === 8, "Saved an outcome without comparing the challenge");
recordResult(result, comparisons);
const recorded = events().at(-1);
expect(recorded.type === "outcome" && recorded.edge === "p6" && recorded.trigger === 5 &&
       recorded.version === sample.office.version && Object.entries(result).every(([k,v]) => recorded[k] === v) &&
       recorded.comparisons.length === 2 && comparisons.every((c,i) =>
         Object.entries(c).every(([k,v]) => recorded.comparisons[i][k] === v)), "Lost outcome, credit or comparisons");
const history = () => get("outcomes").textContent;
const evidence = [first.actor, review.actor, result.actor, result.actual, result.intervention, result.action,
                  result.basis, ...comparisons.flatMap(c => [c.assessment, c.explanation])];
expect(evidence.every(part => history().includes(part)), "Outcome omitted an author, assessment or intervention");
submit("office-challenge", "office-review", "office-", {...objection, actor:"Finn",
       reason:"The side exit may still have been open.", next:"Ask the overnight porter."});
expect(events().at(-1).type === "connection" && events().at(-1).id === 10, "No follow-up challenge");
const revised = {...result, actor:"Lee", intervention:"Unclear", action:"", cite:"",
                 basis:"The log does not cover the side exit.", next:"Request the porter's log."};
recordResult(revised, [comparisons[0], {ref:8, assessment:"Mixed", explanation:"The other exit is unverified."}]);
const latest = events().at(-1);
expect(latest.type === "outcome" && latest.actor === revised.actor && latest.intervention === "Unclear" &&
       latest.comparisons.map(c => c.ref).join() === "6,8" && !get("assessment-10"),
       "A later challenge was counted as an earlier prediction");
expect(history().includes(result.basis) && history().includes(revised.basis) &&
       get("office-history").textContent.includes("Finn"), "An update overwrote a recorded view");
addNote("The parking gate now needs a badge.");
expect(pending() && siblings() === before && transport() === ride, "An outcome stopped the watch or changed another call");
const exported = watcher.notes();
expect([...evidence, result.next, revised.actor, revised.basis, revised.next].every(part => exported.includes(part)),
       "Handoff dropped an outcome, comparison or reason for credit");
"""


GATE = """
if (get("updates").hidden || get("office").hidden || !get("office-detail").innerText.includes("Car park access") ||
    !get("office-history").innerText.includes("Parker") || !get("office-detail").innerText.includes("22:25") ||
    JSON.parse(watcher.serialize()).events.some(e => e.type === "outcome")) throw Error("Gate handoff did not open");
get("office-detail").querySelector(".line button").click();
if (!get("record-outcome").open || get("out-views").querySelectorAll("select").length !== 2 ||
    get("out-result").value || get("out-intervention").value) throw Error("Expected two unscored earlier views");
"""

OFFICE_RESUME = """
function expect(ok, message) { if (!ok) throw Error(message); }
const at = "2032-05-18T17:00:00.000Z";
const arrival = (doc, index) => ({type:"record", id:index+1, at, file:doc.file,
  ...(doc === sample.office.reply ? {version:sample.office.version} : {})});
const files = sample.follow.arrivals.map(arrival);
const review = {type:"connection", id:6, at, trigger:5, edge:"closing", version:sample.office.version,
  actor:"Jo", view:"Challenge", reason:"Pickup could be early.", next:"Check pickup.", cite:"office:02-closing.md"};
const saved = {edition:sample.follow.edition, events:[...files.slice(0,5), review,
  arrival(sample.office.reply,6), {...files[5], id:8}]};
function reject(events, message) {
  let rejected = false;
  try { watcher.restore({...saved, events}); } catch { rejected = true; }
  expect(rejected, message);
}
for (const invalid of [{trigger:4}, {edge:"unknown"}, {version:"old"}, {view:"Approved"}, {reason:" "},
                       {cite:"office:05-relief.eml"}, {cite:"entry:7"}, {cite:"source:d999"}, {approved:true}]) {
  const edited = saved.events.slice();
  edited[5] = {...review, ...invalid};
  reject(edited, "Accepted a forged connection " + JSON.stringify(invalid));
}
reject([...files.slice(0,5), {...arrival(sample.office.reply,5), version:"old"}], "Accepted a changed staffing email");
reject([arrival(sample.office.reply,0)], "Accepted a staffing reply before withdrawal");
reject([...saved.events, arrival(sample.office.reply,8)], "Accepted a duplicate staffing reply");
const restored = watcher.restore(saved);
expect(restored[5].reason === review.reason && restored[6].doc.sha256 === sample.office.reply.sha256 &&
       restored[7].doc.sha256 === sample.follow.arrivals[5].sha256, "Lost the review or evidence during restore");

const proposal = {type:"proposal", id:6, at, trigger:5, version:sample.office.version,
  actor:"Rowan", title:"After hours", reason:"The exit could lock.", owner:"", next:"Ask for the key.",
  cite:"", watch:"parking gate, exit badge"};
const note = {type:"note", id:7, at, actor:"Nadia", text:"A parking gate now locks at midnight."};
const objection = {...review, id:8, edge:"p6", cite:"entry:7"};
const log = [...files.slice(0,5), proposal, note, objection];
for (const [index, edits] of [
  [5, [{trigger:1}, {version:"old"}, {cite:"entry:7"}, {actor:" "}, {title:""}, {reason:""}, {next:" "},
       {watch:""}, {watch:"..."}, {watch:"a, ,b"}, {watch:"a,b,c,d,e,f,g"}, {watch:"w".repeat(241)},
       {watch:["gate"]}, {approved:true}]],
  [6, [{actor:" "}, {actor:"a".repeat(81)}, {text:" "}, {text:"n".repeat(2001)}, {doc:{}}]],
  [7, [{edge:"p5"}, {edge:"p7"}, {edge:"p9"}, {cite:"entry:6"}]]
]) {
  for (const edit of edits) {
    const altered = log.slice();
    altered[index] = {...log[index], ...edit};
    reject(altered, "Accepted an invalid proposal, note or citation at " + index + " (" + Object.keys(edit) + ")");
  }
}
const resumed = watcher.restore({edition:sample.follow.edition, events:log});
expect(resumed[5].actor === proposal.actor && resumed[5].watch === proposal.watch &&
       (resumed[6].doc?.text ?? resumed[6].text) === note.text &&
       resumed[7].edge === "p6" && resumed[7].cite === "entry:7", "Lost a new connection or its evidence on restore");

const a = {ref:6, assessment:"Supported", explanation:"The lock time was confirmed."};
const b = {ref:8, assessment:"Mixed", explanation:"Only one exit appears in the log."};
const outcome = {type:"outcome", id:9, at, trigger:5, version:sample.office.version, edge:"p6",
  actor:"Toni", when:"After midnight", result:"Succeeded", actual:"Both cars got out.",
  intervention:"Made the difference", action:"Taylor kept the gate open.", basis:"The other exit was shut.",
  cite:"entry:7", next:"Check tomorrow's hours.", comparisons:[a,b]};
for (const edit of [
  {edge:"p7"}, {version:"old"}, {trigger:4}, {actor:""}, {when:" "}, {when:"x".repeat(101)},
  {actual:""}, {basis:" "}, {next:""}, {cite:"entry:8"}, {approved:true}, {result:"Approved"},
  {result:"Failed"}, {result:"Partly succeeded"}, {result:"Unknown", intervention:"Helped"},
  {intervention:"No intervention"}, {action:" "}, {intervention:"Helped", action:""},
  {intervention:"No effect", action:""}, {intervention:"Approved"}, {comparisons:null}
]) reject([...log, {...outcome, ...edit}], "Accepted an invalid outcome " + Object.keys(edit));
for (const comparisons of [
  [], [a], [b,a], [a,a], [a,{...b,ref:7}], [a,{...b,ref:"8"}], [a,{...b,assessment:"Won"}],
  [a,{...b,explanation:" "}], [a,{...b,explanation:"x".repeat(401)}], [a,{...b,approved:true}]
]) reject([...log, {...outcome, comparisons}], "Accepted a missing, reordered or malformed comparison");
const independent = {...outcome, id:10, result:"Unknown", intervention:"No intervention", action:"",
  comparisons:[{...a, assessment:"Not a prediction"}, {...b, assessment:"After the event"}]};
const otherBranch = [...log, {...review, id:9}];
reject([...otherBranch, {...independent, comparisons:[a,b,{...a,ref:9}]}], "Compared an unrelated branch");
expect(watcher.restore({...saved, events:[...otherBranch, independent]}).at(-1).comparisons.length === 2,
       "An unrelated branch changed which views were compared");
const later = {...objection, id:10, actor:"Finn"};
const update = {...outcome, id:11, result:"Unknown", intervention:"Unclear", action:"", basis:"Log incomplete."};
const prior = [...log, outcome, later];
reject([...prior, {...update, comparisons:[a,b,{...a,ref:10}]}], "Backfilled a view made after the outcome");
const history = watcher.restore({edition:sample.follow.edition, events:[...prior, update]});
expect(history[8].action === outcome.action && history[9].actor === later.actor &&
       history[10].basis === update.basis && history[10].comparisons.map(c => c.ref).join() === "6,8",
       "Lost the intervention or changed the earlier comparison set on restore");
"""


COMPARISON = r"""
function expect(ok, message) { if (!ok) throw Error(message); }
const field = id => document.getElementById(id);
const visible = id => !!field(id)?.getClientRects().length && !field(id).closest("[hidden]");
const unscored = () => !["score", "scores", "report"].some(visible);
function fill(values) {
  for (const [id, value] of Object.entries(values)) {
    const control = field(id);
    expect(control && !control.disabled, "Missing exercise control " + id);
    control.value = value;
    control.dispatchEvent(new Event("input", {bubbles:true}));
    control.dispatchEvent(new Event("change", {bubbles:true}));
    expect(field(id).value === value, "Unavailable choice " + id);
  }
}
const sources = ["d01", "d02", "d05"];
function cite(refs) {
  for (const id of sources) {
    const checkbox = field("cite-" + id);
    if (checkbox.checked !== refs.includes(id)) checkbox.click();
  }
}
expect(!visible("ai-reading") && unscored(), "Early AI or score on the starting screen");
field("begin").click();
expect(visible("read-form") && !visible("ai-reading") && unscored(), "Baseline was not independent");
const before = {timing:"works", diary:"confirmed", seats:"0", promise:"promise",
                reason:"I thought the confirmation included a ride.", next:"Print the guest list."};
fill({...before, reader:""});
cite(["d02"]);
field("read-form").requestSubmit();
expect(visible("read-form") && !visible("ai-reading"), "Accepted an unnamed baseline");
fill({reader:"Riley"});
field("read-form").requestSubmit();
expect(visible("read-form") && visible("ai-reading") && field("ai-reading").textContent.trim() &&
       unscored(), "Assisted pass missing or scored too early");
const after = {timing:"miss", diary:"tentative", seats:"6", promise:"hold",
               reason:"The diary leaves the vehicle unconfirmed.", next:"Ask the driver to confirm capacity."};
fill({...after, influence:""});
cite(sources);
field("read-form").requestSubmit();
expect(visible("read-form") && !visible("handover"), "Accepted no account of the AI's influence");
const influence = "The suggestion prompted me to compare the two departure times.";
fill({influence});
field("read-form").requestSubmit();
expect(visible("handover") && visible("rehearse") && unscored(), "Missing handoff or premature result");

const copy = value => JSON.parse(JSON.stringify(value));
const handoff = copy(makeHandoff("assisted"));
expect(validateHandoff(handoff) === true && handoff.from === "assisted", "Rejected an intact handoff");
for (const [pass, values, refs] of [[handoff.baseline, before, ["d02"]], [handoff.assisted, {...after, influence}, sources]]) {
  expect(pass.actor === "Riley" && Object.entries(values).every(([key,value]) => pass[key] === value) &&
         pass.refs.length === refs.length && refs.every(id => pass.refs.includes(id)) &&
         Number.isFinite(pass.ms) && pass.ms >= 0, "Lost or overwrote a reading, citation or elapsed time");
}
for (const edit of [
  h => h.edition = "old", h => h.from = "automatic", h => h.approved = true, h => h.assisted = null,
  h => h.baseline.actor = "", h => h.baseline.timing = "later", h => h.assisted.diary = "signed",
  h => h.baseline.seats = "7", h => h.assisted.promise = "approve", h => h.baseline.reason = "",
  h => h.assisted.next = " ", h => h.assisted.influence = "", h => h.baseline.influence = "Hidden hint",
  h => h.assisted.refs = ["d999"], h => h.baseline.refs = ["d02","d02"],
  h => h.baseline.ms = -1, h => h.assisted.ms = "30"
]) {
  const invalid = copy(handoff);
  edit(invalid);
  expect(validateHandoff(invalid) === false, "Accepted a damaged handoff: " + edit);
}

// Exercise alternative readings without changing the saved participant answers.
{
  const {baseline, assisted} = handoff;
  const early = readScore(baseline), late = readScore(assisted);
  expect(early.correct === 0 && early.promiseRisk && early.sources.join() === "d02" &&
         late.correct === 4 && !late.promiseRisk && late.sources.length === 3, "Reading totals or promise risk drifted");
  const diary = checks.find(q => q.id === "diary");
  for (const [first, second, label] of [
    [baseline, assisted, "Corrected on second read"], [assisted, baseline, "Lost on second read"],
    [baseline, baseline, "Still needs review"], [assisted, assisted, "Caught before AI"],
    [baseline, {...assisted, diary:"wrongDate"}, "Changed, still open"]
  ]) expect(difference(diary, first, second) === label, "Misclassified change: " + label);

  const colleague = {actor:"Morgan", role:"colleague", initial:"hold", booked:"18", gap:"6",
    respond:"replace", contacted:"no", reason:"The van was withdrawn.", next:"Find a second driver.", ms:12000};
  const clean = continuity(handoff, colleague);
  expect(validSuccessor(colleague) && clean.peer && clean.carried && clean.adapted === 3 &&
         clean.held === 0 && clean.independent, "Missed a self-reported independent handoff");
  const original = {...handoff, from:"baseline"};
  const repeated = continuity(original, {...colleague, initial:"promise"});
  expect(repeated.carried && !repeated.independent && !continuity(original, colleague).carried,
         "Confused repeating the sent call with making the right call");
  expect(continuity({...handoff, baseline:{...baseline, seats:"6"}}, colleague).held === 1,
         "Counted corrected answers as already known");
  for (const edit of [{initial:"cancel"}, {contacted:"yes"}, {contacted:"unsure"},
                      {booked:"24"}, {gap:"0"}, {respond:"ready"}, {role:"rehearsal"}, {actor:" RILEY "}]) {
    const result = continuity(handoff, {...colleague, ...edit});
    expect(!result.independent && (!(edit.role || edit.actor) || !result.peer),
           "Credited an unsupported independent handoff: " + JSON.stringify(edit));
  }

  const inputs = {minutes:15, volume:8, rate:40, cost:20};
  const paired = {handoff:original, successor:colleague, alternate:null, assumptions:inputs};
  expect(matchesOther(handoff, paired) && !matchesOther(original, paired) &&
         validResults({...paired, alternate:colleague, assumptions:null}), "Results paired with the wrong note");
  for (const edit of [
    d => d.handoff.assisted.ms++, d => d.handoff.baseline.reason = "Different run",
    d => d.handoff.assisted.refs.pop(), d => d.handoff.edition = "old",
    d => d.alternate = {}, d => d.successor.contacted = "maybe", d => d.assumptions.cost = -1,
    d => d.assumptions.roi = 100, d => d.score = 4
  ]) {
    const changed = copy(paired);
    edit(changed);
    expect(!matchesOther(handoff, changed), "Paired a different run or accepted invalid results: " + edit);
  }
  const gain = estimate(inputs), loss = estimate({...inputs, minutes:-15}), free = estimate({...inputs, cost:0});
  expect(gain.hours === 2 && gain.capacity === 80 && gain.net === 60 && gain.roi === 300 &&
         loss.hours === -2 && loss.capacity === -80 && loss.net === -100 && loss.roi === -500 &&
         free.net === 80 && free.roi === null, "Lost negative time or invented a return on zero cost");
  for (const edit of [{volume:-1}, {volume:1.5}, {rate:-1}, {cost:-1}, {minutes:"15"},
                      {minutes:Infinity}, {rate:NaN}, {cost:Infinity}, {minutes:Number.MAX_VALUE}]) {
    expect(estimate({...inputs, ...edit}) === null, "Accepted invalid or overflowing estimate: " + Object.keys(edit));
  }
}

const independent = () => !["ai-reading","read-form","reader","timing","influence","handover"].some(visible) &&
                          unscored();
field("rehearse").click();
expect(visible("successor") && visible("initial") && visible("reveal") && !visible("booked") && independent(),
       "Updates, AI, original controls or score appeared before the inherited decision");
fill({successor:"", initial:"hold"});
field("reveal").click();
expect(!visible("booked") && independent(), "Accepted an unnamed successor");
fill({successor:"riley"});
field("reveal").click();
expect(!visible("booked") && independent(), "Accepted the first shift's name again");
fill({successor:"Morgan"});
field("reveal").click();
expect(visible("takeover-form") && visible("booked") && independent() &&
       (!visible("initial") || field("initial").disabled), "Updates did not preserve an independent initial decision");
const successor = {"successor-reason":"The remaining seats need a second vehicle.",
                   "successor-next":"Confirm a second driver before calling the groups."};
fill({...successor, "successor-next":"", booked:"18", gap:"6", respond:"replace", contacted:"unsure"});
field("takeover-form").requestSubmit();
expect(visible("takeover-form") && independent(), "Scored a successor without a next step");
fill({"successor-next":successor["successor-next"]});
field("takeover-form").requestSubmit();
expect(visible("report"), "Missing final comparison");
const report = field("report").textContent;
expect(report.includes("Elapsed") && field("report").contains(field("limits")) && field("limits").textContent.trim(),
       "Comparison omitted elapsed time or its limitations");
for (const part of ["Riley", "Morgan", before.reason, before.next, after.reason, after.next, influence,
                    ...Object.values(successor), ...sources]) {
  expect(report.includes(part), "Report missing " + part);
}
expect(!field("minutes").value && !field("cost").value, "Used elapsed time or a default as a financial assumption");
fill({minutes:"-15", volume:"8", rate:"40", cost:"20"});
expect(field("estimate").innerText.includes("-$100.00") && field("estimate").innerText.includes("-500%"),
       "Hid a negative estimate");
fill({cost:"0"});
expect(field("estimate").innerText.includes("undefined"), "Reported ROI at zero cost");
fill({rate:""});
expect(!field("estimate").innerText.includes("net"), "Left a stale estimate after clearing an assumption");
expect(!performance.getEntriesByType("resource").some(r => r.name.startsWith("http")), "Comparison went online");
"""


SAMPLE = r"""
(() => {
  function expect(test, message) { if (!test) throw Error(message); }
  const by = id => document.getElementById(id);
  const visible = () => document.body.innerText;
  const edit = (id,value) => {
    by(id).value = value;
    by(id).dispatchEvent(new Event("input",{bubbles:true}));
  };
  expect(visible().includes("scripted") && by("scores") &&
    firstGain===3 && laterCost===2 && saved===1, "Missing time costs or fictional label");
  expect(without.mean.toFixed(2)==="4.67" && withAI.mean.toFixed(2)==="2.67",
    "Sample review means include excluded notes");
  for (const g of [without,withAI]) {
    expect(g.n===4 && g.paired===3 && g.original===3 && g.held===2 && g.rescued===1 &&
      g.asked===1 && g.unaided===3, "Lost handoff outcomes or a matched pair");
  }
  expect(sample.mode==="scripted" && !sample.run && !document.querySelector('input[type=file]'),
    "Sample overlaps coordinator data");
  by("trace").click();
  for (const c of bank.cases) {
    by("case-"+c.id).click();
    by("sources").open = true;
    expect(visible().includes(c.title) && visible().includes(c.ai.text) &&
      [...c.records,...c.updates].every(r => visible().includes(r.text)), "Lost a record for "+c.id);
    for (const j of sample.jobs.filter(j=>j.id===c.id)) {
      expect([j.decision,j.review,j.transfer].every(r=>visible().includes(r.answer.reason)) &&
        visible().includes(j.highlight), "Missing operator views for "+c.id);
    }
  }
  expect(visible().includes("excluded"), "Missing disclosure");
  by("costs").click();
  const result = () => by("estimate").innerText;
  expect(result().includes("$54 net") && result().includes("60% ROI") && result().includes("37.5"),
    "Wrong example value or break-even point");
  by("verify").click();
  expect(result().includes("-$18 net") && result().includes("-20% ROI"), "Extra work didn't reduce the return");
  edit("cost",0);
  expect(result().includes("undefined") && result().includes("$72 net"), "Invented ROI at zero cost");
  for (const [id,val] of [["volume",""],["rate",-10],["volume",1.5],["seconds",-1]]) {
    by("reset").click();
    edit(id,val);
    expect(!result().includes("net"), "Stale estimate after invalid "+id);
  }
  by("reset").click();
  edit("seconds",120);
  expect(result().includes("-$234 net") && result().includes("seconds added"), "Lost negative capacity");
  by("review").click();
  expect(by("case-pickup").getAttribute("aria-pressed")==="true","Lost current case");
  by("value").click();
  expect(by("seconds").value==="120","Lost assumptions during walk-through");
  by("reset").click();
  by("restart").click();
  expect(by("scores") && !performance.getEntriesByType("resource").some(r=>r.name.startsWith("http")),
    "Broken path back or remote request");
})();
"""


TRIAL = r"""
(() => {
  function expect(ok, message) { if (!ok) throw Error(message); }
  function reject(action, message) {
    try { action(); } catch { return; }
    throw Error(message);
  }
  const copy = o => JSON.parse(JSON.stringify(o));
  const start = Date.UTC(2034,4,1,9);
  const roster = n => ({operators:Array.from({length:n},(_,i) => "OperatorAlias-"+i),
    reviewer:"ReviewAlias",successors:["NextAlias-1","NextAlias-2"]});
  const index = job => bank.cases.indexOf(situation(job));
  const hidden = study => reject(() => compareStudy(study),"Released results with missing returns");
  for (const size of [2,4,8]) {
    const sample = newStudy(roster(size),"delayed",start);
    const {jobs,reviewOrder} = sample;
    expect(jobs.length===8 && reviewOrder.length===8 && new Set(reviewOrder).size===8 &&
      jobs.every(j => reviewOrder.includes(j.ticket)), "Broken assignment or review order");
    for (const name of sample.roster.operators) {
      const mine = jobs.filter(j => j.operator===name);
      expect(mine.length===8/size && new Set(mine.map(j => j.assisted)).size===1,
        "Unequal workload or operator in both groups");
    }
    for (const c of bank.cases) {
      const pair = jobs.filter(j => j.id===c.id);
      expect(pair.length===2 && pair[0].assisted!==pair[1].assisted && pair[0].successor!==pair[1].successor,
        "Case missing a group or both copies given to the same successor");
    }
    for (const name of sample.roster.successors) {
      const mine = jobs.filter(j => j.successor===name);
      expect(mine.length===4 && mine.filter(j => j.assisted).length===2, "Unbalanced successor assignments");
    }
  }
  reject(() => newStudy({...roster(2),reviewer:" operatoralias-0 "},"delayed",start),"Repeated alias accepted");

  function assigned(study,job,role,now) {
    const c = situation(job);
    const html = taskPage(study,job,role,now);
    const doc = new DOMParser().parseFromString(html,"text/html");
    const task = JSON.parse(doc.getElementById("task").textContent);
    expect(!doc.getElementById("bank") && !doc.querySelector("script[src], link[rel=stylesheet]") &&
      !/OperatorAlias|ReviewAlias|NextAlias/.test(html) && !html.includes(study.run),
      "Task contains coordinator data or external dependencies");
    const expected = {token:taskToken(job,role),role,title:c.title,question:c.question,records:c.records,choices:c.choices};
    if (role==="operator" && job.assisted) expected.ai = c.ai;
    if (role!=="operator") {
      const {choice,reason,next,refs} = job.decision.answer;
      expected.note = {choice,reason,next,refs};
      expect(task.token!==job.ticket && !html.includes(c.ai.text),"Review or handoff leaked the original ticket or suggestion");
      if (role==="successor") Object.assign(expected,{
        records:c.records.filter(r => refs.includes(r.id)),updates:c.updates,
        nextQuestion:c.nextQuestion,nextChoices:c.nextChoices});
    }
    expect(hasFields(task,Object.keys(expected)) && Object.keys(expected).every(k =>
      JSON.stringify(task[k])===JSON.stringify(expected[k])), "Unexpected data in standalone "+role+" page");
    return task.token;
  }
  function operator(j) {
    const c = situation(j);
    return {choice:index(j)===1 ? (c.answer+1)%c.choices.length : c.answer,
      reason:"Read the <notice> carefully.",next:"Ask the desk.",refs:index(j)===2 ? ["A"] : c.keyRefs,ms:100};
  }
  function reviewer(j) {
    const excluded = index(j)===0;
    return {support:excluded ? 0 : j.assisted ? 2 : 1,actionability:excluded ? 0 : 2,
      risk:excluded ? 0 : Number(j.assisted),reason:"Check the note.",compromised:excluded && j.assisted};
  }
  function successor(j) {
    const c = situation(j), last = index(j)===3;
    return {initial:last ? (c.answer+1)%c.choices.length : c.answer,
      choice:last ? (c.nextAnswer+1)%c.nextChoices.length : c.nextAnswer,
      reason:"Checked the update.",next:"Confirm with the office.",help:["no","no","unknown","yes"][index(j)],ms:200};
  }
  const written = start+1000, later = written+60000, rated = later+1000;
  const release = written+72*60*60*1000;
  let s = newStudy(roster(4),"delayed",start);
  hidden(s);
  reject(() => taskFor(s,s.jobs[0],"reviewer",start),"Premature review");
  const decisions = s.jobs.map(j => ({token:assigned(s,j,"operator",start),answer:operator(j)}));
  const one = decisions[0];
  for (const invalid of [decisions[1],{...one,extra:"private"},{...one,token:token()},
      {...one,answer:{...one.answer,refs:["E"]}},{...one,answer:{...one.answer,reason:"AI suggested it."}},
      {...one,answer:reviewer(s.jobs[0])}]) {
    reject(() => recordBatch(s,[decisions[1],invalid],written),"Duplicate or tampered return accepted");
    expect(s.jobs.every(j => !j.decision),"Failed batch consumed a return");
  }
  s = recordBatch(s,[one],written);
  reject(() => recordBatch(s,[one],later),"Reused return accepted");
  s = recordBatch(s,decisions.slice(1),later);
  hidden(s);
  reject(() => recordBatch(s,[one],rated),"Operator return accepted during review");
  const reviews = s.jobs.map(j => ({token:assigned(s,j,"reviewer",later),answer:reviewer(j)}));
  s = recordBatch(s,reviews,rated);
  s = checkStudy(copy(s),rated);
  hidden(s);
  expect(s.jobs[0].decision.at===written && s.jobs[1].decision.at===later &&
    due(s,s.jobs[0])===release && due(s,s.jobs[1])===release+60000,"Resume changed the release dates");
  reject(() => checkStudy(copy(s),rated-1),"Checkpoint accepted future records");
  const invalid = copy(s);
  invalid.jobs[0].review.at = written;
  reject(() => checkStudy(invalid,rated),"Review predates the final decision");
  const early = s.jobs[0];
  const transfer = {token:early.review.ticket,answer:successor(early)};
  reject(() => taskPage(s,early,"successor",release-1),"Handoff visible before 72 hours");
  reject(() => recordBatch(s,[transfer],release-1),"Transfer accepted before 72 hours");
  reject(() => taskFor(s,s.jobs[1],"successor",release),"Later release used the first participant's deadline");
  expect(assigned(s,early,"successor",release)===transfer.token,"Wrong handoff code at 72 hours");
  s = recordBatch(s,[transfer],release);
  hidden(s);
  const tooSoon = copy(s);
  tooSoon.jobs[0].transfer.at--;
  reject(() => checkStudy(tooSoon,release),"Restored an early transfer");
  const end = release+60000;
  const rest = s.jobs.slice(1).map(j => ({token:assigned(s,j,"successor",end),answer:successor(j)}));
  s = recordBatch(s,rest,end);
  for (const row of compareStudy(checkStudy(copy(s),end))) {
    expect(row.n===4 && row.people===2 && row.paired===3 && row.mean===(row.arm ? 5 : 3),
      "Compromised pair contributed to blind scores");
    expect(row.original===3 && row.coverage===3 && row.initial===3 && row.adapted===3 &&
      row.unaided===2 && row.held===1 && row.rescued===1 && row.asked===1 && row.unknown===1 &&
      row.writing===100 && row.reading===200,"Incorrect independent, rescued, help or timing counts");
  }
  const unblind = copy(s);
  unblind.jobs.forEach(j => j.review.answer.compromised=true);
  expect(compareStudy(unblind).every(row => !row.paired && row.mean===null),"No blind scores counted as zero");
  let practice = newStudy(roster(2),"practice",start);
  for (const [role,make] of [["operator",operator],["reviewer",reviewer],["successor",successor]]) {
    hidden(practice);
    const batch = practice.jobs.map(j => ({token:taskFor(practice,j,role,start).token,answer:make(j)}));
    practice = recordBatch(practice,batch,start);
  }
  expect(practice.mode==="practice" && currentRole(practice)==="results" && practice.run!==s.run,
    "Practice failed to finish independently");
  practice.mode="delayed";
  reject(() => checkStudy(practice,end),"Immediate practice passed as a delayed run");
})();
"""


REPLAY = """
function move(selector) {
  find(selector).click();
  readLocation();
}
if (find("#inspector .badge").textContent !== "Failed · retry" ||
    !find("#reason").textContent.includes("A04 missing") ||
    !find("#release").textContent.includes("Keep old search")) throw Error("Misleading status");
move("#steps button:first-child");
find("#question summary").click();
if (!find("#clue").innerText.includes("e05") || find("#clue").innerText.includes("e06"))
  throw Error("Wrong time horizon");
move("#steps button:nth-child(2)");
if (!find("#question-title").innerText.includes("3 images") ||
    !["S-18","e07","e08"].every(id => find("#clue").innerText.includes(id)) ||
    !["Night lead","Duty engineer"].every(role => find("#check").innerText.includes(role)))
  throw Error("Missing queue question or next step");
move("#away");
if (!find("#question-title").innerText.includes("Who can repeat") ||
    !find("#clue").innerText.includes("e09")) throw Error("Question missed coverage gap");
if (find("#inspector .badge").textContent !== "Failed · no cover") throw Error("Missing coverage gap");
move("#steps button:nth-child(3)");
if (location.hash !== "#3/staffed" || find("#away").checked) throw Error("Departure carried forward");
move("#away");
if (!["e11","e15"].every(id => find("#clue").innerText.includes(id)) ||
    find("#clue").innerText.includes("e16") || !find("#check").innerText.includes("Shift deputy"))
  throw Error("Access mistaken for successful retrieval");
find("#question-links button").click();
if (!find("#inspector h2").innerText.includes("Find an old image")) throw Error("Wrong task link");
find(".node[data-action=lookup]").click();
if (!find("#inspector").textContent.includes("Assigned to Shift deputy")) throw Error("Missing deputy");
move("#steps button:last-child");
if (!find("#clue").innerText.includes("e19") || !find("#question-title").innerText.includes("What did"))
  throw Error("Open concern after sign-off");
if (find("#away").checked || find("#release").textContent !== "Retirement approved")
  throw Error("Missing final approval");
"""

CHECKS = """
function testRehearsal() {
  function require(ok, reason) {
    if (!ok) throw Error(reason);
  }
  function fill(actor) {
    for (const el of form.elements) {
      if (el.name) el.value = el.name === "actor" ? actor : "Record this check.";
    }
  }
  function add(kind) {
    find("#kind").value = kind;
    for (const el of context.querySelectorAll("textarea")) el.value = "Limited to this shift.";
    context.requestSubmit();
  }
  const text = () => document.body.innerText;
  require(!text().includes("e12") && !text().includes("E12"), "Future receipt on first screen");
  fill("Lead");
  find("#commit").click();
  require(!entries.length, "Accepted a call with neither evidence nor context");
  find('#receipts input[value=e09]').click();
  require(find("#related").textContent.includes("Find an old image"), "Missing dependent");
  add("Expected but missing");
  find("#stay").click();
  require(!find("#continue").hidden && !find("#save").disabled, "Cannot continue a paused decision");
  find('#receipts input[value=e09]').click();
  require(find("#continue").disabled && !find("#discard").hidden, "Unclear selection state");
  find("#discard").click();
  require(!find("#continue").disabled && entries[0].refs[0] === "e09", "Clearing selection changed the record");
  const original = JSON.stringify({edition, entries, index, reflection: ""});
  require(validate(JSON.parse(original)) && index === 0, "Cannot resume at the same point");
  for (const change of [
    x => x.private = true,
    x => x.entries[0].approved = true,
    x => x.entries[0].context[0].privateNotes = "unseen",
    x => x.entries[0].refs = ["e19"],
    x => x.entries[0].context[0].kind = "approved",
    x => x.edition = "out-of-date",
    x => x.index = 2
  ]) {
    const bad = JSON.parse(original);
    change(bad);
    require(!validate(bad), "Imported an unsupported claim or wrong edition");
  }
  fill("Deputy");
  add("Could not check");
  add("Different account");
  find("#commit").click();
  require(index === 1 && entries.length === 2, "Missing competing call");
  require(find("#past").textContent.includes("e12"), "Missing later evidence");
  require(!text().includes("e16") && !text().includes("E16"), "Premature retrieval result");
  find("#duties summary").click();
  require(find("#duties").innerText.includes("Restart a test copy") &&
          find("#duties").innerText.includes("Find an older image"), "Deputy duties unclear");
  fill("Duty engineer");
  find('#receipts input[value=e15]').click();
  find("#stay").click();
  const actor = form.elements.actor;
  actor.value = "Unrecorded opinion";
  actor.dispatchEvent(new Event("input", {bubbles:true}));
  require(find("#save").disabled && find("#continue").disabled && !find("#draft").hidden,
          "Draft could be silently lost");
  actor.value = "";
  actor.dispatchEvent(new Event("input", {bubbles:true}));
  find("#continue").click();
  require(entries[2].actor === "Duty engineer" && entries[2].refs[0] === "e15", "Decision overwritten");
  require(index === 2 && !find("#review").hidden && entries.length === 3, "Incomplete review");
  require(validate({edition, entries, index, reflection: "Review again."}), "Invalid final record");
}
testRehearsal();
"""


def main():
    candidates = [
        os.environ.get("CHROME_BIN"), shutil.which("google-chrome"), shutil.which("chromium"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        str(Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Google/Chrome/Application/chrome.exe"),
    ]
    chrome = next((c for c in candidates if c and Path(c).is_file()), None)
    if not chrome:
        raise SystemExit("Set CHROME_BIN to a Chrome or Chromium executable.")
    for name, checks in (("START HERE.html", WELCOME), ("demo/questions.html", MORNING),
                         ("demo/discovery.html", DISCOVERY), ("demo/discovery.html", FOLLOW),
                         ("demo/discovery.html", OFFICE), ("demo/discovery.html", OFFICE_PROPOSAL),
                         ("demo/discovery.html", OFFICE_OUTCOME), ("demo/discovery.html", OFFICE_RESUME),
                         ("demo/discovery.html#gate", GATE), ("demo/comparison.html", COMPARISON),
                         ("demo/trial.html", TRIAL), ("demo/sample.html", SAMPLE),
                         ("demo/index.html", REPLAY), ("build/judgment.html", CHECKS)):
        exercise(chrome, name, checks)
        print(f"Passed browser checks for {name}")


def exercise(chrome, name, checks):
    filename, separator, anchor = name.partition("#")
    page = (ROOT / filename).read_text(encoding="utf-8")
    probe = """<script>
try {
""" + checks + """
  document.body.dataset.checked = "passed";
} catch (error) {
  document.body.dataset.failed = error.message;
}
</script>"""
    with tempfile.TemporaryDirectory(prefix="handoff browser ") as temp:
        path = Path(temp) / "exercise.html"
        path.write_text(page.replace("</body>", probe + "</body>"), encoding="utf-8")
        process = subprocess.run([
            chrome, "--headless", "--no-first-run", "--disable-background-networking",
            "--user-data-dir=" + str(Path(temp) / "profile"), "--dump-dom", path.as_uri() + separator + anchor,
        ], capture_output=True, timeout=60, encoding="utf-8", errors="replace")
        if process.returncode or 'data-checked="passed"' not in process.stdout:
            line = next((s for s in process.stdout.splitlines() if s.startswith("<body")), "")
            raise SystemExit(f"Browser check failed for {name}. {line[:200]} {process.stderr[-400:]}")



if __name__ == "__main__":
    main()
