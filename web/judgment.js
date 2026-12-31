"use strict";
const find = s => document.querySelector(s);
const {rounds, work, responsibilities, name: site, edition} = JSON.parse(find("#scenario").textContent);
const form = find("#call-form");
const context = find("#context-form");
const file = find("#file");
const statusLine = find("#status");
const review = find("#reflection");
const hints = {
  "New information": "What changed? Name the source and say whether anyone else verified it.",
  "Different account": "Which earlier claim does this challenge? What would distinguish the two accounts?",
  "Expected but missing": "What should have been present? Why would this particular check have detected it? Limit your claim to the scope you checked.",
  "Could not check": "An unavailable log leaves the result unknown. What other signal could test it?",
  "Assumption to test": "What are you assuming for now? Which observation would disprove it?"
};
const questions = {actor: "Role", call: "Decision", objection: "Reason to reconsider",
  owner: "Who to ask", trigger: "When to check again"};
let index = 0;
let entries = [];
let notes = [];

function node(tag, text, style) {
  const item = document.createElement(tag);
  item.textContent = text;
  if (style) item.className = style;
  return item;
}

function describe(event) {
  const details = [event.note];
  if (event.result) details.push("Result · " + event.result);
  if (event.ticket) details.push(event.ticket + " · " + event.state);
  if (event.differences) {
    for (const [kind, keys] of Object.entries(event.differences)) {
      if (keys.length) details.push(kind + " " + keys.join(", "));
    }
  }
  return details.join(" · ");
}

function refs() {
  return [...document.querySelectorAll("#receipts input:checked")].map(box => box.value);
}

function related() {
  const panel = find("#related");
  const events = rounds[index].events;
  const selected = new Set(refs());
  panel.replaceChildren();
  panel.hidden = !selected.size;
  const keys = new Set(events.filter(e => selected.has(e.id)).flatMap(e => e.links));
  const names = set => [...set].map(key => work[key].name).join(", ");
  const before = new Set([...keys].flatMap(key => work[key].requires));
  const after = new Set(Object.keys(work).filter(key => work[key].requires.some(k => keys.has(k))));
  for (const key of keys) { before.delete(key); after.delete(key); }
  panel.append(node("h3", "What else does this touch?"));
  for (const [title, group] of [["What must happen first", before], ["Your selection", keys], ["What depends on this", after]]) {
    if (group.size) panel.append(node("p", title + " · " + names(group)));
  }
  for (const key of keys) {
    const details = node("details", "");
    details.append(node("summary", work[key].name + " · Who is responsible?"),
      node("p", responsibilities[key].owner + " · " + responsibilities[key].test),
      node("p", "Being responsible for a check does not grant authority to switch systems.", "sub"));
    panel.append(details);
  }
  const linked = events.filter(e => !selected.has(e.id) && e.links.some(k => keys.has(k)));
  if (linked.length) panel.append(node("h3", "Other notes on this work"));
  for (const event of linked) {
    const row = node("button", event.id + " · " + describe(event));
    row.type = "button";
    row.onclick = () => {
      const target = [...find("#receipts").querySelectorAll("input")].find(x => x.value === event.id);
      target.focus();
      target.scrollIntoView({block: "nearest"});
    };
    panel.append(row);
  }
}

function count() {
  find("#error").textContent = "";
  related();
  find("#selection").textContent = refs().length + " selected · " + notes.length + " added";
  updateDraft();
}

function noteText(note) {
  return [note.kind + " · added by a participant", note.detail, "Where they checked · " + note.coverage,
    "What this changes · " + note.effect].join("\n");
}

function renderNotes() {
  const list = find("#notes");
  list.replaceChildren();
  notes.forEach((note, i) => {
    const remove = node("button", "Remove this context");
    remove.onclick = () => { notes.splice(i, 1); renderNotes(); };
    list.append(node("p", noteText(note)), remove);
  });
  count();
}

function showEntry(entry, last) {
  const info = rounds[entry.round];
  const card = node("details", "");
  card.open = last;
  card.append(node("summary", info.at.slice(11,16) + " · " + entry.actor + " · " + info.decision.question));
  card.append(node("p", "A participant’s account. Check it before relying on it.", "small"));
  for (const [field, label] of Object.entries(questions)) {
    if (field !== "actor") card.append(node("p", label + " · " + entry[field]));
  }
  for (const id of entry.refs) {
    const event = info.events.find(e => e.id === id);
    card.append(node("p", id + " · " + event.source + " · " + describe(event), "sub"));
  }
  for (const note of entry.context) card.append(node("p", noteText(note)));
  if (entry.round < index) {
    card.append(node("blockquote", info.decision.challenge));
    const selected = new Set(entry.refs);
    const scope = new Set(info.events.filter(e => selected.has(e.id)).flatMap(e => e.links));
    const newRecords = rounds[index].events.slice(info.events.length);
    const later = newRecords.filter(e => e.links.some(k => scope.has(k)));
    if (later.length) {
      card.append(node("h3", "What happened next on the same work"));
      for (const event of later) card.append(node("p", event.id + " · " + describe(event), "sub"));
    } else {
      card.append(node("p", scope.size ? "No later notes refer directly to the tasks you selected." :
        "You added your own information. Compare it with the new shift notes.", "sub"));
    }
    if (newRecords.length) {
      const all = node("button", "See all " + newRecords.length + " notes since this decision", "jump");
      all.onclick = () => {
        const list = find("#receipts");
        list.querySelectorAll("label").forEach((row, n) => row.classList.toggle("recent", n < newRecords.length));
        list.scrollTop = 0;
        list.focus();
        list.scrollIntoView({block: "center"});
      };
      card.append(all);
    }
  }
  find("#past").append(card);
}

function render() {
  const current = rounds[index];
  const done = !current.decision;
  const previous = entries.at(-1);
  const newCount = current.events.length - (previous ? rounds[previous.round].events.length : 0);
  const paused = previous && previous.round === index;
  find("#phase").textContent = [site, done ? "What happened" :
    "Decision " + (index + 1) + " of " + (rounds.length - 1)].join(" · ");
  find("#role").textContent = done
    ? "Your decisions are below. Compare them with the team’s actual records. There is no score."
    : index === 0
      ? "You’re managing the shift. Decide whether to keep taking images. Turning off the old search system is a separate decision."
      : "You’re arranging cover. Can the deputy find an old image and test a restart without help? Decide when to call for backup.";
  find("#example").hidden = done;
  find("h1").textContent = done ? "What was reasonable at the time?" : current.decision.question;
  find("#situation").textContent = done
    ? "Look for something the team learned later that might have changed your decision."
    : current.decision.context;
  find("#cutoff").textContent = current.at.slice(0, 16).replace("T", " ") + " UTC";
  const left = current.queue.end;
  find("#records-title").textContent = done ? "The final shift notes" : "1. Choose the facts you used";
  const waiting = left === null ? "Number waiting unknown" : left === 0 ? "No images waiting" :
    left + (left === 1 ? " image waiting" : " images waiting");
  find("#count").textContent = waiting + " · " + (previous && newCount ? newCount + " new notes. " :
    current.events.length + " shift notes. ") + (done ? "" : "Select one or more, or add your own information below.");
  const list = find("#receipts");
  list.replaceChildren();
  list.tabIndex = 0;
  for (const event of [...current.events].reverse()) {
    const row = node("label", "");
    if (previous && list.children.length < newCount) row.classList.add("recent");
    if (!done) {
      const check = document.createElement("input");
      check.type = "checkbox";
      check.value = event.id;
      check.onchange = count;
      row.append(check);
    }
    const text = node("span", "");
    const parts = [event.at.slice(11,16), event.id, event.source];
    if (event.by) parts.push(event.by);
    text.append(node("span", parts.join(" · "), "small"), node("span", describe(event), "summary"));
    row.append(text);
    list.append(row);
  }
  list.scrollTop = 0;
  find("#past").replaceChildren();
  entries.forEach((entry, i) => showEntry(entry, i === entries.length - 1));
  find("#choice h2").textContent = done ? "Review your decisions" :
    paused ? "2. Add a second opinion" : "2. Make your decision";
  find("#handoff").hidden = !previous;
  find("#continue").hidden = !paused;
  find("#final-save").hidden = !done;
  find("#saved-count").textContent = entries.length + (entries.length === 1 ? " decision recorded" : " decisions recorded");
  find("#saved-info").textContent = paused
    ? "You can continue without retyping. For another opinion, download the handoff or add a response below."
    : done ? "Your download includes the final review below." : "Download a copy now, or finish the next decision first.";
  find("#sharing").open = !!paused;
  find("#supplement").hidden = form.hidden = find("#selection").hidden = done;
  find("#review").hidden = !done;

  find("#resume").hidden = entries.length !== 0;
  find("#error").textContent = "";
  renderNotes();
  find("h1").focus();
  window.scrollTo(0, 0);
}

function hasWriting() {
  return notes.length || [...document.querySelectorAll("form textarea,form input")]
    .some(el => el.value.trim());
}
function hasDraft() {
  return refs().length > 0 || Boolean(hasWriting());
}
function updateDraft() {
  const editing = !!hasDraft();
  find("#draft").hidden = !editing;
  find("#draft").textContent = !editing ? "" : hasWriting()
    ? "Record your unfinished response below, or discard it before downloading or continuing."
    : "Uncheck the notes you selected to continue with the recorded decision, or add a second opinion below.";
  find("#discard").hidden = !editing;
  find("#discard").textContent = hasWriting() ? "Discard unfinished response" : "Clear selection";
  find("#save").disabled = find("#continue").disabled = editing;
}
form.oninput = context.oninput = updateDraft;
find("#discard").onclick = () => {
  if (hasWriting() && !confirm("Discard your unfinished response and extra notes? Recorded decisions will stay.")) return;
  notes = [];
  form.reset();
  context.reset();
  guidance();
  render();
  statusLine.textContent = "Response cleared. All recorded decisions are still here.";
};
find("#continue").onclick = () => {
  const latest = entries.at(-1);
  if (hasDraft() || !latest || latest.round !== index || latest.advance) return;
  // Moving the exercise forward preserves the author, reasoning, references and choice.
  latest.advance = true;
  index++;
  statusLine.textContent = "Continuing with the decision already recorded. No second answer needed.";
  render();
};
function guidance() { find("#guide").textContent = hints[find("#kind").value]; }
function fields(source) {
  return Object.fromEntries([...new FormData(source)].map(([key, value]) => [key, value.trim()]));
}
function filled(source) {
  for (const field of source.querySelectorAll("[required]")) {
    if (!field.value.trim()) {
      field.value = "";
      field.reportValidity();
      return false;
    }
  }
  return true;
}

find("#kind").onchange = guidance;
context.onsubmit = event => {
  event.preventDefault();
  if (!filled(context)) return;
  notes.push(fields(context));
  context.reset();
  guidance();
  renderNotes();
};
form.onsubmit = event => {
  event.preventDefault();
  if (!filled(form)) return;
  if ([...context.querySelectorAll("textarea")].some(el => el.value.trim())) {
    find("#error").textContent = "Finish adding your extra information, or clear those fields first.";
    context.scrollIntoView({block: "center"});
    return;
  }
  if (!refs().length && !notes.length) {
    find("#error").textContent = "Choose at least one shift note or add your own information before recording this decision.";
    return;
  }
  const advance = event.submitter?.value !== "stay";
  entries.push({...fields(form), round: index, advance, refs: refs(), context: notes});
  if (advance) index++;
  notes = [];
  form.reset();
  statusLine.textContent = "";
  render();
};

// Imported entries are statements by the participant. Reattach evidence from this edition only.
function exact(value, keys) {
  return value && typeof value === "object" && !Array.isArray(value)
    && Object.keys(value).length === keys.length && keys.every(key => Object.hasOwn(value, key));
}

function validate(data) {
  if (!exact(data, ["edition", "entries", "index", "reflection"]) || data.edition !== edition || !Array.isArray(data.entries) || !data.entries.length
      || typeof data.reflection !== "string" || data.reflection.length > 1400) return false;
  let expected = 0;
  const valid = (item, key, max) => typeof item[key] === "string" && item[key].trim() && item[key].length <= max;
  for (const entry of data.entries) {
    const round = rounds[expected];
    if (!exact(entry, [...Object.keys(questions), "round", "advance", "refs", "context"])
        || !round?.decision || entry.round !== expected || typeof entry.advance !== "boolean"
        || !Object.keys(questions).every(k => valid(entry, k, form.elements[k].maxLength))
        || !Array.isArray(entry.refs) || !entry.refs.every(id => round.events.some(e => e.id === id))
        || new Set(entry.refs).size !== entry.refs.length || !Array.isArray(entry.context)
        || !(entry.refs.length || entry.context.length)) return false;
    for (const item of entry.context) {
      if (!exact(item, ["kind", "detail", "coverage", "effect"])
          || typeof item.kind !== "string" || !Object.hasOwn(hints, item.kind)
          || !["detail","coverage","effect"].every(k => valid(item, k, 800))) return false;
    }
    if (entry.advance) expected++;
  }
  return expected === data.index && expected < rounds.length && (!rounds[expected].decision || !data.reflection);
}

find("#resume").onclick = () => file.click();
file.onchange = async () => {
  const selected = file.files[0];
  if (!selected) return;
  try {
    if (selected.size > 2_000_000) throw Error();
    const data = JSON.parse(await selected.text());
    if (!validate(data)) throw Error();
    if (entries.length || hasDraft() || review.value.trim()) {
      statusLine.textContent = "Open a blank copy of the exercise to import a handoff without losing your draft.";
      return;
    }
    entries = data.entries;
    index = data.index;
    review.value = data.reflection;
    statusLine.textContent = "Handoff loaded. Check each person’s account against the dated records.";
    render();
  } catch {
    statusLine.textContent = "Unable to open this handoff. Use a valid record from this exercise edition under 2 MB.";
  } finally {
    file.value = "";
  }
};
find("#save").onclick = find("#final-save").onclick = () => {
  if (hasDraft()) { updateDraft(); return; }
  const record = {edition, entries, index, reflection: review.value};
  const blob = new Blob([JSON.stringify(record, null, 2)], {type:"application/json"});
  if (!validate(record) || blob.size > 2_000_000) {
    statusLine.textContent = "Record could not be validated within the 2 MB limit. Keep this page open and save a print copy.";
    return;
  }
  const link = node("a", "");
  link.href = URL.createObjectURL(blob);
  link.download = "judgment-handoff-" + entries.length + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
  statusLine.textContent = "Look in Downloads for " + link.download + ". Send it with this exercise folder.";
  statusLine.scrollIntoView({block: "center"});
};
for (const [id, task] of Object.entries(work)) {
  const row = node("li", "");
  const {owner, test} = responsibilities[id];
  row.append(node("strong", task.name + " · " + owner), node("p", test));
  find("#duties ul").append(row);
}
guidance();
render();
