"use strict";

// One projection for both the replay and the local folder. Human calls remain separate events.
function followChanges(guide) {
  const live = sample.inbox;
  let log = [], selected = "q1", state, polling = false, loaded = !live;
  const drafts = new Map();
  const originals = runs[0].docs;
  const triggerIndex = guide.arrivals.findIndex(doc => doc.sha256 === sample.office.trigger);
  const isReply = doc => doc.sha256 === sample.office.reply.sha256;
  const progress = () => state.files.filter(file => !file.practice && !isReply(file.doc)).length;
  const formFields = ["operator", "decision", "rationale", "remaining"];
  const canonical = text => text.toLowerCase().replace(/\s+/gu, " ").trim();
  const noise = new Set(("that from have will there only record before after about this with during because them " +
    "their when where should would which more than been could what need please check into also until date " +
    "they each time same these still under were confirm have some other hour aster vale observatory " +
    "fictional training information whether latest confirmed does names team desk office").split(" "));

  function terms(text) {
    return new Set((canonical(text).match(/\b\d{1,2}:\d{2}\b|[\p{L}\d]+(?:-[\p{L}\d]+)*/gu) || [])
      .filter(word => word.length >= 4 && !noise.has(word) && !/^\d+$/.test(word)));
  }

  function match(topic, doc) {
    const tokens = terms(doc.title + " " + doc.text);
    const hits = [...tokens].filter(term => topic.words.has(term));
    // A shared clock time or generic word alone should not create a reminder.
    const anchors = hits.filter(w => /\p{L}/u.test(w) && !w.includes(":"));
    const identifier = anchors.some(w => /\d/.test(w));
    const direct = anchors.filter(w => topic.focus.has(w));
    const relevant = direct.length >= 2 || (hits.length >= 3 && direct.some(w => w.length >= 6));
    if (!identifier && !relevant) return "";
    return "Shared wording or time · " + hits.slice(0, 6).join(", ");
  }

  const office = officeReview(sample.office, {live, originals, append, pick, terms, arrivals:guide.arrivals});

  function project(events) {
    const topics = new Map(), files = [], copies = new Map();
    for (const doc of originals.values()) {
      if (!sample.copies[doc.id]) copies.set(canonical(doc.text), doc.id);
    }
    function topic(key, item, opening) {
      const refs = [...new Set([...item.refs, opening.counter].filter(Boolean))];
      const body = refs.map(id => originals.get(id).text).join(" ");
      const words = terms([item.title, item.question, item.why, item.test, body,
        opening.reason, opening.next].join(" "));
      // Require overlap with the question, a source title or an operator's own words.
      // Two incidental details in the body of an attachment are weak evidence.
      const focus = terms([item.question, item.title, opening.reason, opening.next,
        ...refs.map(id => originals.get(id).title)].join(" "));
      topics.set(key, {key, item, refs, words, focus, opening, calls:[], links:[], last:opening});
    }
    sample.first.items.forEach((item, i) => topic("q" + (i+1), item, guide.opening[i]));
    for (const event of events) {
      const entry = event.type === "note" ? noteRecord(event) : event;
      if (entry.type === "question") {
        topic("w" + entry.id, {title:entry.question, question:entry.question, refs:[], test:entry.test},
          {...entry, call:"Keep open", reason:"Added for follow-up.", next:entry.test});
      }
      if (entry.type === "record") {
        const text = canonical(entry.doc.text);
        const copy = copies.get(text);
        if (!copy) copies.set(text, "#" + entry.id);
        files.push({...entry, copy});
      }
    }
    for (const t of topics.values()) {
      const relevant = events.filter(e => e.key === t.key);
      t.calls = relevant.filter(e => ["judgment", "challenge"].includes(e.type));
      const seen = new Set();
      for (const c of t.calls) {
        if (c.type === "judgment") {
          t.last = c;
          c.refs.forEach(n => seen.add(n));
        }
        const counter = originals.get(c.counter);
        for (const w of terms([c.reason, c.next, counter?.title || ""].join(" "))) {
          t.words.add(w);
          t.focus.add(w);
        }
      }
      for (const file of files) {
        if (file.copy) continue;
        // This reviewed staffing email affects closing only. Keep operator questions and links available.
        let why = t.key.startsWith("q") && isReply(file.doc) ? "" : match(t, file.doc);
        if (relevant.some(e => e.type === "link" && e.record === file.id)) why = "Linked by an operator";
        if (!why && seen.has(file.id)) why = "Cited in an earlier judgment";
        if (why) t.links.push({...file, why});
      }
      t.fresh = t.links.filter(e => !seen.has(e.id));
      t.challenges = t.calls.filter(c => c.type === "challenge" && c.id > (t.last.id || 0));
      t.pending = Boolean(t.fresh.length || t.challenges.length);
    }
    return {topics, files};
  }

  function source(entry) {
    return record({...entry.doc, id:"Log #" + entry.id});
  }

  function assessment(c, label) {
    const box = element("section");
    const time = c.at && "Logged " + new Date(c.at).toLocaleString("en-GB",
      {dateStyle:"medium", timeStyle:"short", timeZone:"UTC"}) + " UTC";
    box.append(element("small", [label, c.actor, time].filter(Boolean).join(" · ")),
      element("h3", c.call), element("p", c.reason));
    if (c.next) box.append(element("p", "Next check · " + c.next));
    if (c.counter) box.append(element("small", "Also cited · " + c.counter));
    if (c.refs?.length) box.append(element("small", "Reviewed log entries · " + c.refs.map(n => "#" + n).join(", ")));
    return box;
  }

  function previewChange(link, prior) {
    const section = element("section");
    section.append(element("h3", "What changed · " + link.doc.title));
    // These guide notes belong only to the staged example. Never apply them to an inbox.
    if (link.doc.change) section.append(element("p", link.doc.change), element("small", "Practice guide · Verify against the file"));
    if (!link.doc.change) {
      // Show excerpts, never infer that a plan has been carried out.
      const parts = link.doc.text.split(/(?<=[.!?])\s+/u);
      const previous = terms(prior);
      const score = part => [...terms(part)].filter(w => previous.has(w)).length;
      const excerpt = parts.slice().sort((a,b) => score(b)-score(a))[0];
      if (parts.length > 1 && score(excerpt)) {
        section.append(element("p", "“" + excerpt + "”"));
        const more = element("details");
        more.append(element("summary", "Read the incoming record"), source(link));
        section.append(more);
      } else section.append(source(link));
    } else section.append(source(link));
    section.append(element("p", link.why, "hint"));
    return section;
  }

  function renderTopic() {
    const t = state.topics.get(selected);
    const last = t.last;
    get("source-question").hidden = !selected.startsWith("q");
    get("watch-question").textContent = t.item.question;
    get("flag").textContent = t.pending ? "Revisit this call" : "On file · " + last.call;
    get("earlier").replaceChildren(assessment(last, last === t.opening ? "Opening judgment" : "Last judgment"));
    get("signals").replaceChildren(...t.fresh.slice().reverse().map(link =>
      previewChange(link,[last.reason,last.next,t.item.question].join(" "))),
      ...t.challenges.map(c => assessment(c,"New challenge")));
    const prompt = t.fresh.at(-1)?.doc.open;
    const fallback = last.next || "No outstanding check recorded.";
    const open = get("unresolved");
    open.replaceChildren(element("h3", t.pending ? "What still needs checking" : "Next check on file"),
      element("p", prompt || (t.pending && !last.next ? "Does this change the basis for closing the question?" : fallback)));
    if (prompt) open.append(element("small","Practice guide · Check this suggestion against the records."));
    else if (t.pending) open.append(element("small","Compare the new evidence with the last call. A match alone settles nothing."));
    const trail = get("entries");
    trail.replaceChildren(assessment(t.opening,"Original judgment"), ...t.refs.map(id => record(originals.get(id))));
    const history = [...t.links, ...t.calls].sort((a,b) => a.id-b.id);
    for (const event of history) {
      if (event.type === "record") {
        trail.append(element("small","Received · " + event.at + " · " + event.why), source(event));
      } else {
        trail.append(assessment(event, event.type === "challenge" ? "Challenge" : "Judgment"));
      }
    }
    get("outgoing").value = [t.item.question, "Previous call · " + last.call + " — " + last.reason,
      ...t.fresh.map(r => "New record · " + r.doc.file + " — " + r.doc.text),
      ...t.challenges.map(c => "Challenge · " + c.reason), "Please check · " + open.querySelector("p").textContent,
      "Please reply with what you verified and what is still uncertain."].join("\n\n");
    get("basis").textContent = t.links.length ? "This call will cite " + t.links.map(e => "#" + e.id).join(", ") +
      ". Check the full history above." : "This call will keep the earlier evidence on file.";
    const draft = drafts.get(selected);
    const changed = draft && draft.revision !== log.length;
    get("review-again").hidden = !changed;
    get("save-judgment").disabled = Boolean(changed) || !loaded || polling;
    if (!draft) get("judge").reset();
    else for (const id of formFields) get(id).value = draft[id];
  }

  function pick(key) {
    selected = key;
    get("saved-call").textContent = "";
    get("trail").open = get("brief").open = false;
    render();
    get("watch-question").focus();
  }

  function render() {
    state = project(log);
    office.render(log, state.files);
    const topics = [...state.topics.values()];
    const pending = topics.filter(t => t.pending).length;
    const files = state.files;
    get("pending").textContent = pending + " to revisit";
    get("follow-button").textContent = "Review new records" + (pending ? " · " + pending + " to revisit" : "") + " →";
    get("follow-list").replaceChildren(...topics.sort((a,b) => Number(b.pending)-Number(a.pending)).map(t => {
      const b = button(t.item.title, () => pick(t.key));
      b.dataset.key = t.key;
      b.classList.toggle("needs", t.pending);
      b.setAttribute("aria-current", String(t.key === selected));
      const label = t.pending ? "Revisit · was “" + t.last.call + "”" : t.last.call;
      b.append(element("small", label));
      return b;
    }));
    const currentTopic = state.topics.get(selected);
    get("file-count").textContent = "All incoming records · " + files.length;
    get("file-list").replaceChildren(...files.slice().reverse().map(file => {
      const box = source(file);
      const links = topics.filter(t => t.links.some(l => l.id === file.id));
      const leads = office.matches(file.id);
      const labels = [
        ...(isReply(file.doc) ? ["Staffing email · Closing cover"] : []),
        ...leads.map(title => "Possible connection · " + title),
        ...links.map(t => t.item.title)
      ];
      const caption = file.copy ? "Same text as " + file.copy + " · Counted once" :
        labels.length ? "Worth checking · " + labels.join(", ") : "No automatic match";
      box.append(element("p", caption));
      if (!file.copy && !links.includes(currentTopic)) {
        const link = button("Link to “" + currentTopic.item.title + "”", () =>
          append({type:"link", key:selected, record:file.id}));
        link.className = "link";
        box.append(link);
      }
      return box;
    }));
    if (!live) {
      const count = progress();
      get("office-jump").hidden = count > 0 || triggerIndex < 0;
      get("inbox-heading").textContent = "Incoming files · " + count + " of " + guide.arrivals.length +
        (files.some(file => isReply(file.doc)) ? " + staffing email" : "") +
        (files.some(file => file.practice) ? " + practice notes" : "");
      get("inbox-info").textContent = count < guide.arrivals.length ?
        "Read one at a time. The next person can pick up where you stop." : "All files received. Review the outstanding calls.";
      get("receive").disabled = count === guide.arrivals.length;
      get("receive").textContent = get("receive").disabled ? "All files received" : "Read the next file →";
    }
    renderTopic();
  }

  function showBoard(open) {
    get("explore").hidden = open;
    get("updates").hidden = !open;
    get("open-updates").hidden = open;
    if (open) {
      render();
      get("watch-title").focus();
    }
    window.scrollTo(0, 0);
  }

  function received(file) {
    if (isReply(file.doc) && !office.matches(file.id).length) return file.doc.title + (get("office").hidden ?
      " · Staffing email received." : " · Check closing cover under Across the office.");
    const matches = [...state.topics.values()].filter(t => t.links.some(r => r.id === file.id));
    if (file.copy) return file.doc.title + " · Same text as " + file.copy + ". Counted once.";
    const leads = office.matches(file.id);
    if (!matches.length && !leads.length) return file.doc.title + " · No automatic match. Check all incoming records if needed.";
    return file.doc.title + (matches.length ? " · Revisit " + matches.map(t => t.item.title).join(", ") : "") +
      (leads.length ? " · Possible connection across the office · " + leads.join(", ") : "") + ".";
  }

  function apply(events, follow = false) {
    const count = state.files.length;
    log = events;
    // Keep in-tab model replies beside the original objections across polls.
    runs[0].questions.forEach((q,i) => {
      const old = new Map(q.challenges.map(c => [c.id,c]));
      q.challenges = events.filter(e => e.type === "challenge" && e.key === "q" + (i+1))
        .map(e => old.get(e.id) || {...e});
    });
    if (active === runs[0]) {
      showTopics();
      showHistory();
    }
    render();
    const incoming = state.files.slice(count);
    if (incoming.length) {
      get("arrival-news").textContent = incoming.map(received).join(" ");
      const end = incoming.at(-1);
      const match = [...state.topics.values()].find(t => t.fresh.some(e => e.id === end.id));
      if (follow && match && !drafts.has(selected) && selected !== match.key) {
        selected = match.key;
        get("saved-call").textContent = "";
        render();
      }
    }
  }

  function notice(message) {
    get("watch-alert").textContent = message;
    if (!get("explore").hidden) get("status").textContent = message;
  }

  async function sync(event, done) {
    if (polling || !token) {
      if (event) notice("Still checking the folder. Try saving again in a moment.");
      return;
    }
    polling = true;
    get("receive").disabled = get("save-judgment").disabled = true;
    let again = false;
    try {
      const data = {action:event ? "append" : "sync", revision:log.length, edition:guide.edition};
      if (event) data.event = event;
      const result = await fetch("/changes", {
        method:"POST", redirect:"error", mode:"same-origin", credentials:"omit",
        headers:{"Content-Type":"application/json", Authorization:"Bearer " + token}, body:JSON.stringify(data)
      });
      const response = await result.json();
      if (!result.ok) {
        again = result.status === 409 && Boolean(event);
        notice(response.error);
        return;
      }
      loaded = true;
      get("issues").textContent = response.issues.join(" ");
      get("inbox-info").textContent = "Last checked " + new Date().toLocaleTimeString() +
        " · Checking every 10 seconds while this page is open.";
      if (event) notice("");
      if (response.events) apply(response.events);
      if (done) done();
    } catch {
      notice("The folder check didn’t finish. Reopen the workspace if the local server has stopped.");
    } finally {
      polling = false;
      get("receive").disabled = false;
      get("save-judgment").disabled = !loaded || !get("review-again").hidden;
      if (again) sync();
    }
  }

  function append(event, done) {
    if (live) return sync(event, done);
    if (log.length >= 2000) return notice("Practice history full. Download the history and start a new exercise.");
    const entry = {...event, id:log.length+1, at:new Date().toISOString()};
    apply([...log, entry], event.type === "record");
    if (done) done();
  }

  function challenge(entry) {
    const q = current();
    const key = "q" + (active.index + 1);
    append({...entry, key, type:"challenge", refs:[], actor:"Discovery operator"}, () => {
      q.draft = {};
      if (q === current()) {
        get("objection").reset();
        counterRecord();
        get("history").lastElementChild?.scrollIntoView({block:"nearest"});
      }
    });
  }

  function remember() {
    const fields = Object.fromEntries(formFields.map(id => [id, get(id).value]));
    drafts.set(selected, {...fields, revision:drafts.get(selected)?.revision ?? log.length});
    get("saved-call").textContent = "";
  }
  get("judge").oninput = remember;
  get("accept-new").onclick = () => {
    drafts.get(selected).revision = log.length;
    renderTopic();
  };
  get("judge").onsubmit = e => {
    e.preventDefault();
    const key = selected;
    remember();
    const draft = drafts.get(key);
    if (draft.revision !== log.length || !loaded) return renderTopic();
    const actor = draft.operator.trim(), reason = draft.rationale.trim(), next = draft.remaining.trim();
    if (!actor || !reason || (!next && draft.decision !== "Resolved")) {
      get("saved-call").textContent = "Enter your role, reasoning and a next check for any unfinished work.";
      return;
    }
    const refs = state.topics.get(key).links.map(r => r.id);
    append({type:"judgment", key, actor, reason, next, call:draft.decision, counter:"", refs}, () => {
      drafts.delete(key);
      if (selected === key) {
        renderTopic();
        get("saved-call").textContent = "Judgment recorded. Earlier calls are still in the history.";
      }
    });
  };

  get("add-topic").onsubmit = e => {
    e.preventDefault();
    const [actor,question,test] = ["own-actor","own-question","own-test"].map(id => get(id).value.trim());
    if (!actor || !question || !test) return notice("Enter your role, question and next check.");
    append({type:"question",actor,question,test}, () => {
      get("new-topic").open = false;
      get("add-topic").reset();
      pick("w" + log.length);
    });
  };

  function notes() {
    const lines = ["","SHIFT HISTORY · Fictional practice", "Source edition · " + guide.edition,
      "Recorded in order of arrival. Matches require review."];
    for (const t of state.topics.values()) {
      lines.push("", t.item.question, t.pending ? "Revisit · " + t.last.call : t.last.call,
        "Original sources · " + (t.refs.join(", ") || "Operator question"));
      for (const c of [t.opening, ...t.calls]) {
        lines.push([c.type || "Opening judgment", c.actor, c.at, c.call].filter(Boolean).join(" · "), c.reason);
        if (c.next) lines.push("Next check · " + c.next);
        if (c.counter) lines.push("Other evidence · " + c.counter);
        if (c.refs?.length) lines.push("Reviewed records · " + c.refs.map(id => "#" + id).join(", "));
      }
      for (const r of t.links) lines.push("#" + r.id + " · " + r.why);
      if (t.fresh.length) lines.push("Awaiting review · " + t.fresh.map(r => "#" + r.id).join(", "));
    }
    lines.push("", "Original records");
    for (const id of new Set([...state.topics.values()].flatMap(t => t.refs))) {
      const doc = originals.get(id);
      lines.push(id + " · " + doc.file + " · " + doc.date, doc.text, doc.sha256);
    }
    const connections = office.notes();
    if (connections) lines.push(connections);
    lines.push("", "Incoming files");
    for (const {id,doc,at,copy} of state.files) {
      lines.push(["#" + id,doc.file,doc.title,doc.date,"Logged " + at].join(" · "), doc.text,
        doc.sha256 || "Unverified practice note · Entered by an operator");
      if (copy) lines.push("Same text as " + copy);
      if (doc.change) lines.push("Practice guide · " + doc.change, doc.open);
    }
    return lines.join("\n");
  }

  function download(name, text, type) {
    const link = element("a");
    link.href = URL.createObjectURL(new Blob([text], {type}));
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  }

  // Packaged records travel by ID. Operator notes travel as editable, unverified text.
  function serialize() {
    return JSON.stringify({edition:guide.edition, events:log.map(e => e.type === "record" ?
      {id:e.id, type:e.type, at:e.at, file:e.doc.file,
        ...(isReply(e.doc) ? {version:sample.office.version} : {})} : e)}, null, 2);
  }

  function restore(data) {
    const fields = (obj, keys) => Object.keys(obj).sort().join(" ") === keys.split(" ").sort().join(" ");
    const valid = condition => { if (!condition) throw Error("Invalid handoff"); };
    const text = (value, max=800) => typeof value === "string" && value.length <= max;
    valid(!live && !log.length && fields(data, "edition events") && data.edition === guide.edition &&
      Array.isArray(data.events) && data.events.length <= 2000);
    let n = 0, trigger = 0, seenReply = false;
    const keys = new Set(state.topics.keys()), docs = new Set(), proposals = new Set();
    return data.events.map((e,i) => {
      valid(e.id === i+1 && text(e.at,35) && new Date(e.at).toISOString() === e.at);
      if (e.type === "record") {
        const extra = e.file === sample.office.reply.file;
        if (extra) valid(trigger > 0 && !seenReply && e.version === sample.office.version);
        const doc = extra ? sample.office.reply : guide.arrivals[n++];
        valid(fields(e,extra ? "id type at file version" : "id type at file") && doc && doc.file === e.file);
        if (doc.sha256 === sample.office.trigger) trigger = e.id;
        if (extra) seenReply = true;
        docs.add(e.id);
        return {id:e.id,type:e.type,at:e.at,doc};
      }
      if (e.type === "note") {
        valid(trigger > 0 && fields(e,"id type at actor text") && watchText(e.actor,80) && watchText(e.text,2000));
        docs.add(e.id);
      } else if (e.type === "outcome") {
        valid(fields(e,"id type at trigger version edge actor when result actual intervention action basis cite next comparisons") &&
          office.valid(e, trigger, docs, proposals, data.events.slice(0,i)));
      } else if (e.type === "proposal" || e.type === "connection") {
        const common = "id type at trigger version actor reason next cite ";
        valid(fields(e,common + (e.type === "proposal" ? "title owner watch" : "edge view")) &&
          office.valid(e, trigger, docs, proposals));
        if (e.type === "proposal") proposals.add("p" + e.id);
      } else if (e.type === "question") {
        valid(fields(e,"id type at actor question test") && text(e.actor,80) && text(e.question,350) && text(e.test));
        keys.add("w"+e.id);
      } else {
        valid(keys.has(e.key));
        if (e.type === "link") valid(fields(e,"id type at key record") && docs.has(e.record));
        else {
          valid(fields(e,"id type at key actor call reason next counter refs") &&
            ["judgment","challenge"].includes(e.type) && text(e.actor,80) && e.actor.trim() &&
            text(e.reason) && e.reason.trim() && text(e.next) &&
            ["Keep open","Narrow the question","Set aside","Resolved"].includes(e.call) &&
            (e.counter === "" || originals.has(e.counter)) && Array.isArray(e.refs) &&
            e.refs.every(id => docs.has(id)) && new Set(e.refs).size === e.refs.length);
          if (e.type === "challenge") valid(!e.refs.length && e.key.startsWith("q") && e.call !== "Resolved");
          else valid(e.next.trim() || e.call === "Resolved");
        }
      }
      return e;
    });
  }

  get("export-log").onclick = () => download("shift-history.txt", notes(), "text/plain;charset=utf-8");
  get("save-shift").onclick = () => download("shift-handoff.json", serialize(), "application/json");
  get("office-handoff").hidden = live;
  get("office-handoff").onclick = () => get("save-shift").click();
  get("resume").onclick = () => get("resume-file").click();
  get("resume-file").onchange = async event => {
    const input = event.target, file = input.files[0];
    if (!file) return;
    try {
      if (file.size > 16000000 || drafts.size || runs[0].questions.some(q => Object.keys(q.draft).length)) throw Error();
      apply(restore(JSON.parse(await file.text())));
      notice("Opened an editable practice handoff. Check who recorded each call before relying on it.");
    } catch {
      notice("Open a matching handoff in a fresh copy of this exercise. Existing history and drafts stay intact.");
    } finally {
      input.value = "";
    }
  };

  get("select-brief").onclick = () => get("outgoing").select();
  get("follow-button").onclick = () => {
    if (active === runs[0]) selected = "q" + (active.index+1);
    showBoard(true);
  };
  get("follow-suggestion").onclick = () => {
    const item = current().item;
    if (!get("own-question").value && !get("own-test").value) {
      get("own-question").value = item.question;
      get("own-test").value = item.test;
    }
    showBoard(true);
    get("new-topic").open = true;
    get("own-actor").focus();
  };
  get("return-review").onclick = () => showBoard(false);
  get("source-question").onclick = () => {
    runs[0].index = Number(selected.slice(1))-1;
    chooseRun(runs[0]);
    showBoard(false);
  };
  get("retention").textContent = live ? (sample.temporary ? "Temporary history. Stop the server to clear it." :
    "Saved on this computer for this folder.") : "Save a handoff before closing. The next operator can open it in a fresh exercise.";
  get("resume-tools").hidden = live;
  get("watch-back").hidden = online;
  get("receive").onclick = () => {
    if (live) return sync();
    const doc = guide.arrivals[progress()];
    if (doc) append({type:"record", doc});
  };
  function jumpToOffice() {
    if (live || progress() || triggerIndex < 0) return;
    for (const doc of guide.arrivals.slice(0,triggerIndex+1)) append({type:"record",doc});
    get("office-title").focus();
    get("office").scrollIntoView();
  }
  get("office-jump").onclick = jumpToOffice;
  render();
  showBoard(live || ["#updates","#office","#gate"].includes(location.hash));
  if (location.hash === "#office") jumpToOffice();
  if (!live && location.hash === "#gate") {
    // Load a real practice handoff through the same checks used for downloaded files.
    const events = restore(sample.gate);
    apply(events);
    office.choose("p" + events.find(e => e.type === "proposal").id);
    get("office-news").textContent = "Fictional handoff · Read the gate report and both views. Choose Record what happened to make your own assessment.";
    get("office-detail").focus({preventScroll:true});
    get("office").scrollIntoView();
  }
  if (live) {
    get("inbox-heading").textContent = "Selected folder · Local files only";
    get("receive").textContent = "Check now";
    get("guidance").textContent = "Compare the original calls with new records from your selected folder. Add your own question or link a missed file. Names and roles are self-reported.";
    if (token) {
      sync();
      setInterval(() => { if (!polling) sync(); }, 10000);
    } else {
      get("receive").disabled = true;
      notice("Reopen Review new records from the workspace to reconnect to the local history.");
    }
  }
  return {challenge, notes, serialize, restore};
}

if (sample.follow) watcher = followChanges(sample.follow);
