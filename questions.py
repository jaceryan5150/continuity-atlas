"""Build the fictional morning review. Only reviewed, dated records feed the five checks."""

from datetime import date, datetime, timedelta
import json
from pathlib import Path

from research import ARCHIVE, read_excerpts


ROOT = Path(__file__).resolve().parent


def instant(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%MZ")


def day(value):
    parsed = date.fromisoformat(value)
    month = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[parsed.month - 1]
    return f"{parsed.day} {month}"


def latest(rows, kind):
    return next((r for r in reversed(rows) if r["kind"] == kind), None)


def finding(label, text, action):
    return {"label": label, "finding": text, "next": action}


def receipt(r):
    """Render the facts the rules actually read, retaining the original reference."""
    kind = r["kind"]
    if "quote" in r:
        text = r["quote"]
    elif kind == "schedule":
        text = f"Daily exception report due by {r['due']} in {r['folder']} every day from {day(r['first'])}, including weekends."
    elif kind in ("received", "sent"):
        dates = ", ".join(day(d) for d in r["dates"]) or "none"
        if kind == "received":
            scope = " since " + day(r["since"]) if r.get("since") else ""
            text = f"{r['folder']} · Report dates found{scope} — {dates}."
        else:
            text = "Reports marked sent for " + dates + "."
    elif kind in ("assigned", "witnessed"):
        verb = "assigned" if kind == "assigned" else "demonstrated independently"
        text = f"{r['role']} · {verb} — " + " / ".join(r["tasks"])
    elif kind == "guide":
        text = f"Route Mica Ferry resend requests to the {r['role']} for approval from {day(r['from'])} through {day(r['to'])}."
    elif kind == "example":
        text = f"The {r['role']} approved one resend on {day(r['on'])}."
    elif kind == "correction":
        text = f"Withdraw instruction {r['retires']}. Use the signed register in {r['confirms']} for this service and date."
    elif kind == "test":
        text = "Required in a single test — " + " / ".join(r["steps"])
    elif kind == "result":
        text = "Completed steps — " + (" / ".join(r["steps"]) or "none recorded") + "."
        if r.get("failed"):
            text += " Failed step — " + " / ".join(r["failed"]) + "."
    elif kind == "manual":
        text = "Handwritten passes including log copies — " + " · ".join(
            f"{number} on {day(at[:10])} at {at[11:16]}" for at, number in r["entries"])
    elif kind in ("practice", "jam"):
        reason = "Training exercise" if kind == "practice" else "Staff reported a paper jam"
        text = reason + " — " + ", ".join(r["passes"]) + "."
    else:
        text = r["description"]
    return {**{key: r[key] for key in ("id", "at", "source")}, "text": text}


def reports(base, now):
    plan = latest(base, "schedule")
    if not plan:
        return
    search = next((r for r in reversed(base) if r["kind"] == "received"
                   and r["folder"] == plan["folder"] and r.get("since")), None)
    if not search:
        return  # No search coverage. An empty inbox cannot be inferred.
    start = max(date.fromisoformat(plan["first"]), date.fromisoformat(search["since"]))
    end = min(now, instant(search["at"]))
    first_due = instant(start.isoformat() + "T" + plan["due"] + "Z")
    due = {(start + timedelta(days=n)).isoformat() for n in range((end - first_due).days + 1)}

    def missing(rows):
        return due.difference(*(r["dates"] for r in rows if r["kind"] == "received"))

    gap = sorted(missing(base))
    if not gap:
        return

    def assess(rows):
        remaining = sorted(missing(rows))
        if not remaining:
            folders = sorted({r["folder"] for r in rows if r["kind"] == "received"
                              and set(r["dates"]).intersection(gap)})
            moved = any(folder != plan["folder"] for folder in folders)
            return finding("Found in another mailbox" if moved else "Delivery confirmed",
                           f"Receipts in {', '.join(folders)} cover every missing date. We still don’t know who read the reports.",
                           ("Check whether the move was approved and update the routing instructions if needed. " if moved else "")
                           + "Confirm who reads the reports and follows up on missing deliveries.")
        sent = set(remaining) & {d for r in rows if r["kind"] == "sent" for d in r["dates"]}
        clue = f"The sender marked {len(sent)} of these reports sent. " if sent else ""
        return finding("Receipt still needed", clue + "The office needs delivery records for " +
                       ", ".join(day(d) for d in remaining) + ".",
                       "Ask the mail administrator to trace each report to the receiving mailbox before requesting a resend.")

    dates = ", ".join(day(d) for d in gap)
    noun = "report" if len(gap) == 1 else "reports"
    return (f"{len(gap)} missing from one inbox",
            f"The {search['folder']} inbox is missing {len(gap)} daily {noun} due by {plan['due']} "
            f"({dates}). The search covered only that inbox.", assess)


def cover(base, now):
    departure = latest(base, "left")
    if not departure:
        return
    former = departure["role"]
    listed = [r for r in base if r["kind"] == "assigned" and r["role"] == former and r["at"] >= departure["at"]]
    if not listed:
        return
    tasks = set(listed[-1]["tasks"])

    def gaps(rows):
        assigned, seen = {}, set()
        for r in rows:
            if r["at"] < departure["at"]:
                continue
            if r["kind"] == "assigned":
                assigned.update(dict.fromkeys(r["tasks"], r["role"]))
            if r["kind"] == "witnessed":
                seen.update((task, r["role"]) for task in r["tasks"])
        open_tasks = {t for t in tasks if assigned.get(t) == former or (t, assigned.get(t)) not in seen}
        return open_tasks, {t for t in tasks if assigned.get(t) == former}

    gap, unassigned = gaps(base)
    if not gap:
        return

    def assess(rows):
        remaining, unnamed = gaps(rows)
        if not remaining:
            return finding("Cover demonstrated", "Every duty has an assigned person who demonstrated it.",
                           "Update the duty list and give the next shift the corrected copy.")
        if remaining != tasks:
            return finding("Partial cover", "Still to verify — " + ", ".join(sorted(remaining)) + ".",
                           "Before the next shift, assign the remaining work and watch the new owner complete it unaided.")
        if latest(rows, "witnessed"):
            text = "A practice run shows ability. Confirm who actually has the assignment."
        elif len(unnamed) < len(tasks):
            text = "The schedule shows who was assigned. We still need to see what that person can do without help."
        else:
            text = "The duty list alone cannot tell us who is doing the work."
        return finding("Cover unconfirmed", text,
                       "Match the current schedule to a witnessed run for each duty before the next shift.")

    return (f"{len(gap)} duties need a handoff check",
            f"The coordinator left on {day(departure['at'][:10])}. The duty list still assigns "
            f"{len(unassigned)} tasks to them. There’s no confirmed handoff for {len(gap)} tasks.", assess)


def authority(base, now):
    today = now.date().isoformat()
    guide, register = latest(base, "guide"), latest(base, "register")
    if not guide or not register or guide["role"] == register["role"]:
        return
    if not all(r["from"] <= today <= r["to"] for r in (guide, register)):
        return

    def corrected(rows):
        return any(r["kind"] == "correction" and r["retires"] == guide["id"] and
                   r["confirms"] == register["id"] and r["at"] >= max(guide["at"], register["at"]) for r in rows)

    if corrected(base):
        return

    def assess(rows):
        if corrected(rows):
            return finding("Instructions clarified",
                           f"The guide was withdrawn. The {register['role']} can approve requests through {day(register['to'])}. No permission for this file is recorded.",
                           "Replace the desk guide. Keep the resend on hold until written approval names the original delivery ID.")
        return finding("Conflicting instructions",
                       "A past approval applies to that request only." if latest(rows, "example") else
                       "Two sets of instructions cover today. The staff copy may be out of date.",
                       "Hold the resend. Ask Contracts which instruction to withdraw and who can sign for this delivery date.")

    return ("Different approvers for today",
            f"The desk guide names the {guide['role'].lower()}. The signed register names the {register['role'].lower()}. Both cover today.", assess)


def repair(base, now):
    fix, test = latest(base, "repair"), latest(base, "test")
    if not fix or not test or not test["steps"]:
        return
    required = set(test["steps"])

    def outcome(rows):
        for r in reversed(rows):
            if r["kind"] != "result" or r["at"] <= fix["at"]:
                continue
            failed = required.intersection(r.get("failed", []))
            if failed:
                return "failed", sorted(failed)
            if required.issubset(r["steps"]):
                return "passed", []
        return "unknown", []

    if outcome(base)[0] == "passed":
        return

    def assess(rows):
        state, failed = outcome(rows)
        if state == "failed":
            return finding("A step failed", "The office test failed at this step — " + ", ".join(failed) + ".",
                           "Ask the desk lead for an approved fallback. Give the supplier the failed sample and repeat the whole test after repair.")
        if state == "passed":
            return finding("Test completed", "One sample passed every required step.",
                           "Keep the receipt and check the next real booking for a repeat problem.")
        return finding("Office test needed",
                       "A service can respond even if the booking is unusable." if latest(rows, "status") else
                       "The desk may have tested it elsewhere. No complete result appears in this log.",
                       "Before relying on the new route, ask the visitor desk to test a sample booking and record both results.")

    return ("Supplier says it’s fixed",
            "The supplier marked the problem fixed. The office log has no complete passing test since the repair.", assess)


def workaround(base, now):
    fix = latest(base, "repair")
    if not fix:
        return
    ids = {number for r in base if r["kind"] == "manual" for at, number in r["entries"]
           if instant(fix["at"]) < instant(at) <= min(now, instant(r["at"]))}
    if len(ids) < 2:
        return

    def assess(rows):
        training = ids & {p for r in rows if r["kind"] == "practice" for p in r["passes"]}
        jams = ids & {p for r in rows if r["kind"] == "jam" for p in r["passes"]}
        if training & jams:
            return finding("Notes disagree", "The same pass was listed for practice and a jam.",
                           "Ask the shift lead to reconcile the conflicting entries by pass number.")
        unknown = ids - training - jams
        counts = []
        if latest(rows, "practice"):
            counts.append(f"{len(training)} linked to training")
        if latest(rows, "jam"):
            counts.append(f"{len(jams)} linked to reported jams")
        if unknown:
            counts.append(f"{len(unknown)} still unexplained")
        text = " · ".join(counts) + "."
        if jams:
            return finding("Check reported jams", text + " The reports do not establish the cause.",
                           "Send the technician the affected pass numbers. Test a print together and check the next shift’s log.")
        if not unknown:
            return finding("Practice accounted for", text, "Keep practice entries separate when reviewing the next shift.")
        return finding("Reason still unclear", text, "Match each pass number to training and shift notes before calling for another repair.")

    known_practice = {p for r in base if r["kind"] == "practice" for p in r["passes"]}
    known_jams = {p for r in base if r["kind"] == "jam" for p in r["passes"]}
    if ids <= known_practice - known_jams:
        return
    return (f"{len(ids)} written after a repair",
            f"Staff wrote {len(ids)} distinct passes by hand after the printer repair. Duplicate log entries count once.", assess)


# Prompts and suggested checks are editorial. The trigger and what each combination
# of receipts establishes are computed independently of which button was pressed.
TOPICS = {
    "reports": (
        reports, "Morning reports", "Did the daily reports stop, or did they move?",
        "These reports flag missing deliveries. If nobody reads them, nobody knows which files to chase.",
        "Office supervisor", "Trace each due date to a receiving mailbox. Confirm who reviews it and where they record follow-up.",
        [("sender", "Check the sender’s log", "Did the job run on the missing dates?"),
         ("destination", "Trace the deliveries", "Which mailbox actually received them?")]),
    "cover": (
        cover, "Staff departure", "Who took over when the coordinator left?",
        "A task can still happen because someone remembers it. It may stop the first day that person is away.",
        "Office manager", "For each duty, match an assigned person to a witnessed run without the former coordinator’s help.",
        [("rota", "Read the staff schedule", "Who has the assignment?"),
         ("practice", "Watch a practice run", "Which tasks can someone perform alone?")]),
    "authority": (
        authority, "Two approval guides", "Which instruction should the desk follow today?",
        "Staff following different instructions might release a file without the right permission or leave it waiting in the wrong inbox.",
        "Contracts lead", "Confirm the rule for this vendor and date in writing. Separately obtain approval for the specific delivery.",
        [("history", "Find a previous approval", "Who signed last time, and when?"),
         ("contracts", "Ask Contracts to reconcile the guides", "Which instruction applies to today’s request?")]),
    "repair": (
        repair, "Booking repair", "Can staff use the whole booking again?",
        "A booking can arrive without its attachment. A visitor could turn up before the desk has their instructions.",
        "Visitor desk lead", "Have a receptionist find a new sample booking and open its attachment. Keep the booking number and both results.",
        [("desk", "Run a booking through the desk", "What can the receptionist open?"),
         ("status", "Check the supplier’s status page", "Does the service respond?")]),
    "workaround": (
        workaround, "Handwritten passes", "Why are staff still writing passes by hand?",
        "A paper workaround can hide a recurring failure. Practice entries can also make a working printer look unreliable.",
        "Reception supervisor", "Match each pass to a reason. Witness a normal print and check whether staff need the workaround again.",
        [("training", "Check the training list", "Were any passes written for practice?"),
         ("notes", "Match the shift notes", "Which pass numbers are tied to a reported problem?")]),
}


def prepare(row, archive):
    if "archive" not in row:
        instant(row["at"])
        return row
    excerpt = archive[row["archive"]]
    # Structured annotations accompany two reviewed excerpts. Reject drift
    # rather than extracting authority or employment changes from free text.
    if row["archive"] == "roster":
        expected = f"the {row['role'].lower()} as the designated signatory"
        if ((row["from"], row["to"]) != ("2032-04-10", "2032-06-30")
                or "10 April through 30 June 2032" not in excerpt["quote"] or expected not in excerpt["quote"]):
            raise ValueError("Review the approver annotation")
    elif row["archive"] != "former" or "leaving the observatory today" not in excerpt["quote"]:
        raise ValueError("Review the departure annotation")
    return {**row, "at": excerpt["date"], "source": excerpt["title"] + " · " + excerpt["locator"],
            "quote": excerpt["quote"]}


def review(data=None):
    if data is None:
        data = json.loads((ROOT / "case/morning.json").read_text(encoding="utf-8"))
    now = instant(data["at"])
    if instant(data["through"]) <= now:
        raise ValueError("Review window must end after the morning check")
    archive = read_excerpts(ARCHIVE, True)
    items = []
    ids = set()
    for key, (detect, title, question, why, owner, proof, choices) in TOPICS.items():
        rows = sorted((prepare(r, archive) for r in data[key]), key=lambda r: r["at"])
        for row in rows:
            if not row["id"] or row["id"] in ids:
                raise ValueError("Missing or duplicate record ID")
            ids.add(row["id"])
            if "check" in row and (row["check"] not in {c[0] for c in choices} or row["at"] <= data["at"]):
                raise ValueError("Invalid follow-up record")
        base = [r for r in rows if r["at"] <= data["at"]]
        match = detect(base, now)
        if not match:
            continue
        brief, caught, assess = match
        options = []
        followups = {}
        for bit, (check, label, hint) in enumerate(choices):
            selected = [r for r in rows if r.get("check") == check and r["at"] <= data["through"]]
            followups[1 << bit] = selected
            options.append({"id": check, "label": label, "hint": hint, "records": list(map(receipt, selected))})
        results = []
        for mask in range(1 << len(choices)):
            extra = [r for bit, records in followups.items() if mask & bit for r in records]
            results.append(assess(base + sorted(extra, key=lambda r: r["at"])))
        items.append({"id": key, "title": title, "brief": brief, "question": question, "why": why, "owner": owner,
                      "caught": caught, "proof": proof, "records": list(map(receipt, base)),
                      "options": options, "results": results})
    return {"at": data["at"], "items": items}


def render_questions(*, offline=True):
    template = (ROOT / "web/questions.html").read_text(encoding="utf-8")
    sample = json.dumps(review(), separators=(",", ":")).replace("<", r"\u003c")
    if offline:
        css = (ROOT / "web/questions.css").read_text(encoding="utf-8")
        js = (ROOT / "web/questions.js").read_text(encoding="utf-8")
        template = (template.replace('<link rel="stylesheet" href="/questions.css">', f"<style>{css}</style>")
                    .replace('<script src="/questions.js"></script>', f"<script>{js}</script>")
                    .replace('<span id="return">Close this tab to return to the workspace</span>',
                             '<a class="link" href="../START%20HERE.html">← Back to start</a>'))
    return template.replace("/* REVIEW */", sample)
