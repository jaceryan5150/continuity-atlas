"use strict";

const get = id => document.getElementById(id);
const sample = JSON.parse(get("library").textContent);
const online = location.protocol === "http:" && location.hostname === "127.0.0.1" && location.pathname === "/discovery";
const token = online && /^#[a-zA-Z0-9_-]{43}$/.test(location.hash) ? location.hash.slice(1) : "";
if (token) history.replaceState(null, "", location.pathname);

const modelAvailable = token && sample.modelEnabled;
let watcher;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function button(label, action) {
  const node = element("button", label);
  node.type = "button";
  node.addEventListener("click", action);
  return node;
}

const runs = [];
let active;
let busy = false;
const fields = ["counter", "reason", "call", "next"];

function newReading(name, {first, reviews = [], note = ""}, saved) {
  const docs = new Map(sample.documents.map(doc => [doc.id, doc]));
  if (note) docs.set("note", {id:"note", kind:"Note", title:"Operator’s note · unverified",
                            date:"Undated", file:"Additional note", text:note});
  const questions = first.items.map((item, i) => ({
    item, second:reviews[i], challenges:[], draft:{}, expanded:true, showSecond:false
  }));
  const index = questions.findIndex(q => q.item.refs.includes("note"));
  runs.push({name, saved, first, docs, note, questions, index:Math.max(0,index)});
}

function current() {
  return active.questions[active.index];
}

function record(doc) {
  const box = element("div", "", "record");
  const original = sample.copies[doc.id];
  const info = [doc.kind, doc.date, doc.file];
  if (original) info.push("Same text as " + original + " · counted once");
  box.append(element("strong", doc.id + " · " + doc.title), element("small", info.join(" · ")), element("p", doc.text));
  return box;
}

function records(refs) {
  return refs.map(id => record(active.docs.get(id)));
}

function reply(answer) {
  const box = element("div", "", "reading");
  box.append(element("h3", "Another AI reading · Check the claims"),
    element("p", answer.reading), element("h3", "Suggested check"), element("p", answer.test),
    ...records(answer.refs));
  return box;
}

function showRuns() {
  get("runs").replaceChildren(...runs.map(run => {
    const tab = button(run.name, () => chooseRun(run));
    tab.setAttribute("aria-pressed", String(run === active));
    return tab;
  }));
}

function showTopics() {
  get("topics").replaceChildren(...active.questions.map(({item, challenges}, i) => {
    const tab = button("", () => {
      active.index = i;
      showQuestion();
      get("question").focus();
    });
    const count = challenges.length ? " · " + challenges.at(-1).call : "";
    const extra = item.refs.includes("note") ? " · New note" : "";
    tab.append(element("b", String(i + 1).padStart(2, "0")), element("span", item.title),
      element("small", item.refs.length + " records" + extra + count));
    tab.setAttribute("aria-current", String(i === active.index));
    return tab;
  }));
}

function preview() {
  const doc = active.docs.get(get("source").value);
  get("preview").replaceChildren(...(doc ? [record(doc)] : []));
}

function searchRecords() {
  const query = get("search").value.trim().toLowerCase();
  const choices = get("source");
  choices.replaceChildren();
  for (const doc of active.docs.values()) {
    if ([doc.id, doc.title, doc.date, doc.text].join(" ").toLowerCase().includes(query)) {
      choices.add(new Option(doc.id + " · " + doc.title, doc.id));
    }
  }
  choices.disabled = !choices.length;
  get("found").textContent = choices.length ? "Read a record (" + choices.length + " found)" : "No matches. Try another word.";
  preview();
}

// A literal cross-check independent of the model. A match is only a lead.
function otherMentions(run, item) {
  const terms = text => new Set(text.toLowerCase().match(/\b(?:[a-z]{6,}|\d{1,2}:\d{2})\b/g) || []);
  const words = terms([item.question, item.why, item.doubt, item.test].join(" "));
  const matches = new Map();
  for (const doc of run.docs.values()) {
    if (sample.copies[doc.id]) continue;
    for (const term of terms(doc.text)) {
      if (!words.has(term)) continue;
      if (!matches.has(term)) matches.set(term, []);
      matches.get(term).push(doc.id);
    }
  }
  const groups = new Map();
  for (const [term, ids] of matches) {
    if (ids.length !== 1 || item.refs.includes(ids[0])) continue;
    if (!groups.has(ids[0])) groups.set(ids[0], []);
    groups.get(ids[0]).push(term);
  }
  return [...groups].filter(([, hits]) => hits.length >= 2 || hits.some(t => t.includes(":")));
}

function showLeads(item) {
  const leads = otherMentions(active, item);
  get("leads").hidden = !leads.length;
  get("leads").replaceChildren(...leads.map(([id, terms]) => {
    const box = element("details");
    const use = button("Use this record in my challenge", () => {
      get("counter").value = id;
      current().draft.counter = id;
      counterRecord();
      get("reason").focus();
    });
    use.className = "link";
    box.append(element("summary", "The AI left out a possible source · " + id),
      element("p", "Only this record also mentions " + terms.join(", ") + ". Does it change your view?"),
      ...records([id]), use);
    return box;
  }));
}

function counterRecord() {
  get("evidence").replaceChildren(...(get("counter").value ? records([get("counter").value]) : []));
}

function chooseRun(run) {
  active = run;
  showRuns();
  get("change").hidden = !run.note;
  get("added").textContent = run.note;
  get("count").textContent = run.saved ? "Saved reading" : "New reading";
  get("search").value = "";
  get("counter").replaceChildren(new Option("No extra record", ""));
  for (const doc of run.docs.values()) {
    const caption = doc.id + " · " + doc.title;
    if (!sample.copies[doc.id]) get("counter").add(new Option(caption, doc.id));
  }
  searchRecords();
  get("provenance").textContent = [run.first.model, "Source version " + run.first.sources.slice(0,12),
    "Instructions " + run.first.prompt.slice(0,12)].join(" · ");
  showQuestion();
}

function showQuestion() {
  showTopics();
  const q = current();
  get("empty").hidden = Boolean(q);
  get("review").hidden = !q;
  if (!q) return;
  const {item, second} = q;
  get("follow-suggestion").hidden = !sample.follow || active === runs[0];
  get("who").textContent = (active.saved ? "Saved AI suggestion" : "Local AI suggestion") + " · Unverified";
  for (const key of ["question","why","doubt","test"]) get(key).textContent = item[key];
  showLeads(item);
  get("citations").textContent = "Check the " + item.refs.length + " records the AI cited";
  get("records").replaceChildren(...records(item.refs));
  get("original").open = q.expanded;
  get("second").hidden = !second;
  get("second").open = q.showSecond;
  get("reply").replaceChildren(...(second ? [reply(second)] : []));
  get("objection").reset();
  get("reason").setCustomValidity("");
  for (const key of fields) if (key in q.draft) get(key).value = q.draft[key];
  counterRecord();
  showHistory();
}

function showHistory() {
  const entries = current().challenges.map((entry, i) => {
    const box = element("section");
    box.append(element("h3", "Your challenge " + (i + 1) + " · " + entry.call), element("p", entry.reason));
    if (entry.counter) box.append(...records([entry.counter]));
    if (entry.next) box.append(element("p", "Next check — " + entry.next));
    if (entry.response) {
      box.append(element("p", entry.counter ? "Compared your objection with the cited records and your selection." :
        "Reread the whole collection.", "hint"), reply(entry.response));
    } else if (modelAvailable) {
      const ask = button("Ask the local AI to reconsider", () => reconsider(entry));
      ask.className = "link ask";
      ask.disabled = busy;
      if (entry.message) box.append(element("p", entry.message, "pending"));
      box.append(element("p", entry.counter ? "Compare your objection with the cited records and your selection." :
        "Review this question and objection against the whole collection.", "hint"), ask);
    }
    return box;
  });
  get("history").replaceChildren(...entries);
}

get("objection").addEventListener("input", event => {
  const field = event.target;
  if (fields.includes(field.id)) current().draft[field.id] = field.value;
  get("reason").setCustomValidity("");
});
get("counter").onchange = counterRecord;
get("objection").onsubmit = event => {
  event.preventDefault();
  const entry = Object.fromEntries(fields.map(id => [id, get(id).value.trim()]));
  if (!entry.reason) {
    get("reason").setCustomValidity("Write what you would question.");
    get("reason").reportValidity();
    return;
  }
  if (watcher && active === runs[0]) {
    watcher.challenge(entry);
    return;
  }
  current().challenges.push(entry);
  current().draft = {};
  get("objection").reset();
  counterRecord();
  showHistory();
  showTopics();
  get("history").lastElementChild.scrollIntoView({block:"nearest"});
};

get("original").ontoggle = () => { if (current()) current().expanded = get("original").open; };
get("second").ontoggle = () => { if (current()) current().showSecond = get("second").open; };
get("search").oninput = searchRecords;
get("source").onchange = preview;
get("browse").onclick = () => {
  get("shelf").hidden = !get("shelf").hidden;
  get("browse").setAttribute("aria-expanded", String(!get("shelf").hidden));
  get("browse").textContent = get("shelf").hidden ? "Browse all records" : "Close records";
  if (!get("shelf").hidden) get("search").focus();
};

// Each request is independent. Retain the original even when a later reading fails.
async function request(path, data, apply, onStatus) {
  if (!modelAvailable || busy) return;
  busy = true;
  for (const node of document.querySelectorAll("#scan,.ask,#note")) node.disabled = true;
  get("status").textContent = "Reading the fictional files locally. This can take a few minutes.";
  if (onStatus) onStatus(get("status").textContent);
  try {
    const response = await fetch(path, {
      method:"POST", redirect:"error", mode:"same-origin", credentials:"omit",
      headers:{"Content-Type":"application/json", Authorization:"Bearer " + token}, body:JSON.stringify(data)
    });
    const answer = await response.json();
    if (!response.ok) get("status").textContent = answer.error;
    else get("status").textContent = apply(answer);
  } catch {
    get("status").textContent = "Couldn’t get a reading. Check the workspace and local model. Your earlier notes are still here.";
  } finally {
    busy = false;
    for (const node of document.querySelectorAll("#scan,.ask,#note")) node.disabled = false;
    if (onStatus) onStatus(get("status").textContent);
  }
}

function reconsider(entry) {
  const q = current();
  request("/challenge", {
    question:q.item.question, refs:q.item.refs, note:active.note, sources:active.first.sources,
    challenge:entry.reason.replace(/\s+/gu, " "), counter:entry.counter
  }, answer => {
    entry.response = answer;
    return "Another reading is beside your challenge on “" + q.item.title + "”. Your call stays as written.";
  }, message => {
    entry.message = message;
    if (current() === q) {
      showHistory();
      const box = get("history").children[q.challenges.indexOf(entry)];
      (box.querySelector(".reading,.pending") || box).scrollIntoView({block:"nearest"});
    }
  });
}

get("scan").onclick = () => {
  const note = get("note").value.trim().replace(/\s+/gu, " ");
  request("/discover", {note, sources:sample.first.sources}, first => {
    newReading("Local run " + (runs.filter(r => !r.saved).length + 1), {first, note}, false);
    get("note").value = "";
    chooseRun(runs.at(-1));
    return (first.items.length ? "New questions are ready to check." : "No questions came back.") +
      " Your earlier readings are still available.";
  });
};

function handoff() {
  const lines = ["Continuity Atlas · Fictional review", "AI suggestions and operator opinions. No approvals."];
  for (const run of runs) {
    const {first} = run;
    lines.push("", "=== " + run.name + (run.saved ? " · Saved" : " · Local") + " ===",
      first.model + " · " + first.model_hash, "Sources · " + first.sources, "Instructions · " + first.prompt);
    const cited = new Set();
    const cite = refs => {
      refs.forEach(id => cited.add(id));
      lines.push("Records · " + refs.join(", "));
    };
    function response(answer) {
      lines.push("Second AI reading · " + answer.model_hash, answer.reading, "Check · " + answer.test);
      cite(answer.refs);
    }
    if (run.note) lines.push("Unverified note · " + run.note);
    if (!run.questions.length) lines.push("No questions returned. Review the records.");
    for (const {item, second, challenges} of run.questions) {
      lines.push("", "AI suggestion · " + item.question, item.why, "Uncertainty · " + item.doubt, "Check · " + item.test);
      cite(item.refs);
      for (const [id, terms] of otherMentions(run, item)) {
        lines.push("Possible uncited record · " + id + " shares " + terms.join(", "));
        cited.add(id);
      }
      if (second) {
        lines.push("Saved prompt · " + sample.challenge);
        response(second);
      }
      for (const entry of challenges) {
        lines.push("Operator · " + entry.call, entry.reason);
        if (entry.counter) cite([entry.counter]);
        if (entry.next) lines.push("Next check · " + entry.next);
        if (entry.response) {
          lines.push(entry.counter ? "Compared cited and selected records" : "Reread the whole collection");
          response(entry.response);
        }
      }
    }
    lines.push("", "Records cited in this reading");
    for (const id of cited) {
      const doc = run.docs.get(id);
      lines.push("", [doc.id, doc.kind, doc.title, doc.date, doc.file].join(" · "), doc.text);
      if (doc.sha256) lines.push("SHA-256 · " + doc.sha256);
    }
  }
  if (watcher) lines.push(watcher.notes());
  return lines.join("\n") + "\n";
}

get("download").onclick = () => {
  const link = element("a");
  link.href = URL.createObjectURL(new Blob([handoff()], {type:"text/plain;charset=utf-8"}));
  link.download = "document-review.txt";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  get("saved").textContent = "Look for document-review.txt in Downloads. Only recorded challenges are included.";
};

const counts = new Map();
for (const doc of sample.documents) counts.set(doc.kind, (counts.get(doc.kind) || 0) + 1);
if (sample.inbox) {
  get("saved").textContent = "Download before you close the page to keep separate model readings. The follow-up history saves with the workspace.";
}
get("inventory").textContent = "Fictional files · " + Array.from(counts, ([kind, n]) => n + " " + kind + (n === 1 ? "" : "s")).join(" · ");
get("copies").textContent = sample.documents.length + " original files · " +
  (sample.documents.length - Object.keys(sample.copies).length) + " distinct texts · Copies count once";
get("skeptic").textContent = sample.challenge;
if (modelAvailable) {
  get("live").hidden = false;
  get("mode").textContent = "Saved readings · Local AI available";
  get("help").textContent += " After recording a challenge, you can ask the local AI to reconsider it.";
} else {
  get("help").textContent += " This saved exercise records your response without sending it to the AI.";
}
newReading("Original files", sample, true);
if (sample.extra) newReading("With one new note", sample.extra, true);
if (!sample.extra) {
  document.querySelector(".intro").textContent = "An AI read these fictional office files together. Check each suggestion against the records and challenge any assumptions. You can leave a different view for the next person.";
}
get("back").hidden = online || !sample.extra;
chooseRun(runs[0]);
get("app").hidden = false;
