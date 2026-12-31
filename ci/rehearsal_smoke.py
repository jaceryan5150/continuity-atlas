"""Exercise all five offline demos in isolated headless Chrome profiles."""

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
                         ("demo/discovery.html", DISCOVERY), ("demo/discovery.html", FOLLOW), ("demo/index.html", REPLAY), ("build/judgment.html", CHECKS)):
        exercise(chrome, name, checks)
        print(f"Passed browser checks for {name}")


def exercise(chrome, name, checks):
    page = (ROOT / name).read_text(encoding="utf-8")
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
            "--user-data-dir=" + str(Path(temp) / "profile"), "--dump-dom", path.as_uri(),
        ], capture_output=True, timeout=60, encoding="utf-8", errors="replace")
        if process.returncode or 'data-checked="passed"' not in process.stdout:
            line = next((s for s in process.stdout.splitlines() if s.startswith("<body")), "")
            raise SystemExit(f"Browser check failed for {name}. {line[:200]} {process.stderr[-400:]}")



if __name__ == "__main__":
    main()
