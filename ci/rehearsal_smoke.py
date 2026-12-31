"""Exercise all three offline demos in isolated headless Chrome profiles."""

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

REPLAY = """
function move(selector) {
  find(selector).click();
  readLocation();
}
if (find("#inspector .badge").textContent !== "Failed · retry" ||
    !find("#reason").textContent.includes("A04 missing") ||
    !find("#release").textContent.includes("Keep old search")) throw Error("Misleading status");
move("#away");
if (find("#inspector .badge").textContent !== "Failed · no cover") throw Error("Missing coverage gap");
move("#steps button:nth-child(3)");
if (location.hash !== "#3/staffed" || find("#away").checked) throw Error("Departure carried forward");
move("#away");
find(".node[data-action=lookup]").click();
if (!find("#inspector").textContent.includes("Assigned to Shift deputy")) throw Error("Missing deputy");
move("#steps button:last-child");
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
    for name, checks in (("START HERE.html", WELCOME), ("demo/index.html", REPLAY), ("build/judgment.html", CHECKS)):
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
