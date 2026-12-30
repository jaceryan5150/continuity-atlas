"""Exercise the generated decision page in an isolated headless Chrome profile."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]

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
  fill("Duty engineer");
  find('#receipts input[value=e15]').click();
  find("#commit").click();
  require(index === 2 && !find("#review").hidden && entries.length === 3, "Incomplete review");
  require(validate({edition, entries, index, reflection: "Review again."}), "Invalid final record");
}
try {
  testRehearsal();
  document.body.dataset.checked = "passed";
} catch (error) {
  document.body.dataset.failed = error.message;
}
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
    page = (ROOT / "build/judgment.html").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="handoff browser ") as temp:
        path = Path(temp) / "exercise.html"
        path.write_text(page.replace("</body>", f"<script>{CHECKS}</script></body>"), encoding="utf-8")
        process = subprocess.run([
            chrome, "--headless", "--no-first-run", "--disable-background-networking",
            "--user-data-dir=" + str(Path(temp) / "profile"), "--dump-dom", path.as_uri(),
        ], capture_output=True, timeout=60, encoding="utf-8", errors="replace")
        if process.returncode or '<body data-checked="passed">' not in process.stdout:
            line = next((s for s in process.stdout.splitlines() if s.startswith("<body")), "")
            raise SystemExit(f"Browser check failed. {line[:200]} {process.stderr[-400:]}")
    print("Passed evidence cutoff, dependency view, competing accounts, import validation and debrief.")


if __name__ == "__main__":
    main()
