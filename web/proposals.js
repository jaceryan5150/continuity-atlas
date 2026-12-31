"use strict";

// A proposal is attached to one recorded event. Its author chooses what to watch.
// Match literal words in either the subject or the body, never across that boundary.
function watchWords(value) {
  return (value.normalize("NFKC").toLowerCase().match(/[\p{L}\p{N}]+/gu) || []).join(" ");
}

function watchText(value, max) {
  return typeof value === "string" && value.length <= max && Boolean(value.trim()) &&
    !/[\p{C}\p{Zl}\p{Zp}]/u.test(value.replace(/[\n\r\t]/g," "));
}

function validProposal(event) {
  if (!watchText(event.title,100) || !watchText(event.actor,80) ||
      (event.owner !== "" && !watchText(event.owner,100)) || !watchText(event.reason,800) ||
      !watchText(event.next,800) || !watchText(event.watch,240)) return false;
  const phrases = event.watch.split(",");
  return phrases.length <= 6 && phrases.every(term => /[\p{L}\p{N}]/u.test(term) && watchWords(term));
}

function proposalMatches(proposals, files) {
  const matches = new Map();
  if (!proposals.size) return matches;
  const incoming = files.filter(file => !file.copy).map(file => {
    const parts = file.practice ? [file.doc.text] : [file.doc.title,file.doc.text];
    return {file, parts:parts.map(part => " " + watchWords(part) + " ")};
  });
  for (const [key,proposal] of proposals) {
    const phrases = new Map();
    for (const term of proposal.watch.split(",")) phrases.set(" " + watchWords(term) + " ", term.trim());
    const leads = [];
    for (const {file, parts} of incoming) {
      if (file.id <= proposal.id) continue;
      const hits = [];
      for (const [phrase, label] of phrases) {
        if (parts.some(part => part.includes(phrase))) hits.push(label);
      }
      if (hits.length) leads.push({file, why:"Matched phrase · " + hits.join(", ")});
    }
    matches.set(key, leads);
  }
  return matches;
}

// Practice notes stay user-authored in the saved shift. Build record-shaped display
// data only when reading the log so a note can never pose as a packaged source.
function noteRecord(event) {
  return {type:"record", practice:true, id:event.id, at:event.at, doc:{
    kind:"Unverified practice note", title:"Practice note #" + event.id, date:"No source date",
    file:"Reported by " + event.actor, text:event.text
  }};
}

function proposalForms({live, append, choose, map}) {
  const form = get("add-connection");
  const note = get("add-note");
  const cite = get("add-cite");
  let trigger, revision, started, edits = 0;
  get("practice-note").hidden = live;

  function checkRevision() {
    const stale = started !== undefined && started !== revision;
    get("add-stale").hidden = !stale;
    get("add-start").disabled = stale;
  }

  function render(origin, count, sources) {
    trigger = origin.id;
    revision = count;
    const saved = cite.value;
    cite.replaceChildren(new Option("My own observation",""));
    for (const [id,doc] of sources) cite.add(new Option(doc.title + " · " + doc.file, id));
    cite.value = saved;
    checkRevision();
  }

  form.oninput = () => {
    edits++;
    started ??= revision;
    get("add-error").textContent = "";
  };
  get("add-accept").onclick = () => {
    started = revision;
    checkRevision();
  };
  form.onsubmit = event => {
    event.preventDefault();
    if (!trigger || (started !== undefined && started !== revision)) return;
    const fields = ["actor","title","reason","owner","next","watch","cite"];
    const entry = {type:"proposal", trigger, version:map.version};
    for (const name of fields) entry[name] = get("add-" + name).value.trim();
    if (!validProposal(entry)) {
      get("add-error").textContent = "Enter your role, the connection, why it matters, a next check and one to six phrases with letters or numbers.";
      return;
    }
    const submitted = edits;
    started = revision;
    append(entry, () => {
      if (edits !== submitted) return;
      started = undefined;
      checkRevision();
      form.reset();
      get("add-error").textContent = "";
      get("office-add").open = false;
      choose("p" + revision);
      get("office-news").textContent = "Watching “" + entry.title + "” for later records. " +
        (live ? "Add a new file in your selected folder." : "Try adding a practice note.");
      get("office-detail").focus({preventScroll:true});
      get("office-proposals").scrollIntoView({block:"nearest"});
    });
  };

  note.onsubmit = event => {
    event.preventDefault();
    if (live || !trigger) return;
    const actor = get("note-actor").value.trim(), text = get("note-text").value.trim();
    if (!watchText(actor,80) || !watchText(text,2000)) {
      get("note-error").textContent = "Enter a fictional name or role and a note.";
      return;
    }
    append({type:"note",actor,text}, () => {
      note.reset();
      get("note-error").textContent = "";
      get("practice-note").open = false;
      get("office-news").textContent = get("arrival-news").textContent;
    });
  };
  return {render};
}
