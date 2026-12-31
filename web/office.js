"use strict";

// Only distinctive words from the reviewed office records can suggest another file.
// No similarity score can change a fact, choose an owner or settle a question.
function officeCandidates(map, arrivals, files, terms) {
  const words = doc => terms(doc.title + " " + doc.text);
  const known = new Set([...arrivals, ...Object.values(map.sources), map.reply].map(doc => doc.sha256));
  const index = new Map();
  const matches = new Map();
  for (const [key,edge] of Object.entries(map.edges)) {
    matches.set(key, []);
    for (const word of words(map.sources[edge.source])) {
      index.set(word, index.has(word) ? null : key);
    }
  }
  for (const file of files) {
    if (file.copy || known.has(file.doc.sha256)) continue;
    const hits = new Map();
    for (const word of words(file.doc)) {
      const key = index.get(word);
      if (!key) continue;
      if (!hits.has(key)) hits.set(key, []);
      hits.get(key).push(word);
    }
    for (const [key, shared] of hits) {
      if (shared.filter(w => /^\p{L}+$/u.test(w)).length >= 2) {
        matches.get(key).push({file, why:"Shared wording · " + shared.slice(0,6).join(", ")});
      }
    }
  }
  return matches;
}

// The receipt identifies one reviewed example. Similar words cannot activate these claims.
function officeReview(map, {live, originals, append, pick, terms, arrivals}) {
  let selected = "notice", log = [], origin, reply;
  const drafts = new Map();
  const fields = ["actor","view","cite","reason","next"];
  const classes = ["Documented","Inferred","Missing"];
  const form = get("office-review");
  const message = get("office-message");
  const group = get("office-branches");
  const panel = get("office-challenge");
  const views = [...get("office-view").options].map(option => option.value);
  const sources = new Map(Object.entries(map.sources).map(([name,doc]) => ["office:" + name, doc]));
  for (const [id,doc] of originals) sources.set("source:" + id, doc);
  let available = new Map(), candidates, edges;
  const added = get("office-proposals");
  const forms = proposalForms({live, append, choose, map});

  const outcomes = outcomeReview({map, append, evidence, logged});

  function valid(e, trigger, ids, proposals, prior) {
    if (!trigger || e.trigger !== trigger || e.version !== map.version) return false;
    const cited = e.cite === "" || sources.has(e.cite) || (typeof e.cite === "string" &&
      /^entry:[1-9]\d*$/.test(e.cite) && ids.has(Number(e.cite.slice(6))));
    if (!cited) return false;
    if (e.type === "proposal") return validProposal(e);
    if (typeof e.edge !== "string" || !(Object.hasOwn(map.edges,e.edge) || proposals.has(e.edge))) return false;
    if (e.type === "outcome") return validOutcome(e,outcomeTimeline(prior,trigger,map.version,e.edge).views);
    return views.includes(e.view) && watchText(e.actor,80) && watchText(e.reason,800) && watchText(e.next,800);
  }

  function readings() {
    return [...edges].map(([key,edge]) => {
      const updated = Boolean(reply && edge.after);
      const current = updated ? {...edge, ...edge.after, kind:"Documented"} : edge;
      const history = log.filter(e => e.type === "connection" && e.edge === key && e.trigger === origin.id);
      const latest = history.filter(e => e.version === map.version).at(-1);
      const timeline = outcomeTimeline(log,origin.id,map.version,key);
      const reviewed = Math.max(latest?.id || 0, timeline.reports.at(-1)?.id || 0);
      const revisit = updated && reply.id > reviewed;
      const leads = candidates.get(key);
      const fresh = leads.some(({file}) => file.id > reviewed);
      return {key, edge, current, history, latest, updated, revisit, leads, fresh, reviewed, timeline};
    });
  }

  function claims(item) {
    const row = element("div", "", "office-claims");
    for (const kind of classes) {
      const col = element("section");
      col.append(element("h3",kind), element("p",item[kind.toLowerCase()]));
      row.append(col);
    }
    return row;
  }

  function evidence(id, doc) {
    return record({...doc, id});
  }

  function logged(at) {
    return "Logged " + new Date(at).toLocaleString("en-GB",
      {dateStyle:"medium", timeStyle:"short", timeZone:"UTC"}) + " UTC";
  }

  function drawProposal(detail, edge) {
    const intro = element("section","","proposal-summary");
    intro.append(element("small", "Proposed by " + edge.actor + " · #" + edge.id + " · " + logged(edge.at)),
      element("h3","Why it might matter"), element("p",edge.reason),
      element("h3","What would settle it?"), element("p",edge.next));
    detail.append(intro);
    const basis = element("details");
    basis.append(element("summary", edge.cite ? "Read the withdrawal and cited record" : "Read the withdrawal · No other record cited"),
      evidence("Log #" + origin.id, origin.doc));
    if (edge.cite && edge.cite !== "entry:" + origin.id) basis.append(evidence(edge.cite, available.get(edge.cite)));
    const watch = element("p", "Watching for · " + edge.watch, "office-terms");
    detail.append(watch, element("p","This connection is unverified. A matching phrase can refer to a different event.","hint"), basis);
  }

  function drawDetail({edge, current, updated, revisit, latest, history, leads, fresh, reviewed, timeline}) {
    const detail = get("office-detail");
    const head = element("div", "", "line");
    const proposed = edge.type === "proposal";
    const owner = proposed ? "Suggested contact · " + (edge.owner || "Unknown") : "Check with · " + current.owner;
    head.append(element("h2",current.title), element("small",owner));
    const jump = button(timeline.reports.length ? "See outcome and comparisons ↓" : "Record what happened ↓", () => {
      if (timeline.reports.length) {
        get("outcomes").focus({preventScroll:true});
        get("outcomes").scrollIntoView({block:"start"});
      } else {
        get("record-outcome").open = true;
        get("out-actor").focus({preventScroll:true});
        get("record-outcome").scrollIntoView({block:"start"});
      }
    });
    jump.className = "link";
    head.append(jump);
    detail.replaceChildren(head);
    if (proposed) drawProposal(detail,edge);
    else drawReviewed(detail,edge,current,updated,revisit);
    if (fresh) {
      detail.append(element("p","A new record may affect this connection. Compare it with the earlier reasoning before making a call.","office-change"));
    }
    for (const {file,why} of leads.slice().reverse()) {
      const possible = element("details");
      const use = button("Cite this record in my view", () => {
        panel.open = true;
        get("office-cite").value = "entry:" + file.id;
        remember();
        get("office-reason").focus();
      });
      use.className = "link";
      const recent = file.id > reviewed;
      possible.open = proposed && recent && file.id === leads.at(-1).file.id;
      possible.append(element("summary",(recent ? "Possible connection · " : "Earlier match · ") + file.doc.title),
        element("p",why,"hint"), element("p","Does this refer to the same event? Check the date and the wording."),
        evidence("Log #" + file.id,file.doc),use);
      detail.append(possible);
    }
    drawHistory(history,latest,revisit || fresh);
  }

  function drawReviewed(detail,edge,current,updated,revisit) {
    if (updated) {
      detail.append(element("p", (revisit ? "New evidence · Revisit this connection. " : "") +
        "The staffing email changes closing cover only. It adds no seats.", "office-change"));
    }
    const check = element("section", "", "proof");
    check.append(element("h3","Suggested check"), element("p",current.check));
    detail.append(claims(current), check);
    if (updated) {
      const prior = element("details");
      prior.append(element("summary","Before the email · " + edge.summary), claims(edge), element("p",edge.check));
      detail.append(prior);
    }
    const proof = element("details");
    proof.append(element("summary","Read the dated records · " + map.sources[edge.source].title),
      evidence("Booking",originals.get("d02")), evidence("Log #" + origin.id,origin.doc),
      evidence("Office",map.sources[edge.source]));
    if (updated) proof.append(evidence("Log #" + reply.id,reply.doc));
    detail.append(proof);
  }

  function drawHistory(history,latest,revisit) {
    const trail = get("office-history");
    trail.replaceChildren();
    for (const e of history.slice().reverse()) {
      const box = element("section");
      const status = e.version !== map.version ? "Earlier edition" :
        e === latest && !revisit ? "Latest operator view" : "Earlier operator view";
      box.append(element("small",status + " · " + e.actor + " · #" + e.id + " · " + logged(e.at)),
        element("h3",e.view), element("p",e.reason), element("p","Next check · " + e.next));
      if (e.cite && available.has(e.cite) && e.version === map.version) {
        const citation = element("details");
        const doc = available.get(e.cite);
        citation.append(element("summary","Cited · " + doc.title), evidence(e.cite,doc));
        box.append(citation);
      } else if (e.cite) box.append(element("small","Cited · " + e.cite));
      trail.append(box);
    }
  }

  function choose(key) {
    if (selected === key) return;
    selected = key;
    message.textContent = "";
    get("office-news").textContent = "";
    panel.open = drafts.has(key);
    draw();
  }

  function draw() {
    const rows = readings();
    const waiting = rows.filter(row => row.fresh || row.revisit);
    get("office-pending").textContent = waiting.length ?
      " · " + waiting.length + (waiting.length === 1 ? " connection needs review" : " connections need review") : "";
    for (const {key,current,latest,revisit,fresh,timeline} of rows) {
      const proposed = current.type === "proposal";
      const target = proposed ? added : group;
      let b = target.querySelector('[data-edge="' + key + '"]');
      if (!b) {
        b = button("", () => choose(key));
        b.dataset.edge = key;
        b.setAttribute("aria-controls","office-detail");
        target.append(b);
      }
      b.setAttribute("aria-pressed",String(selected === key));
      b.replaceChildren(element("small",proposed ? "Proposed · #" + current.id : current.kind,"kicker"),
        element("strong",current.title),element("span",proposed ? "Watching · " + current.watch : current.summary));
      if (revisit) b.append(element("b","New evidence · Revisit"));
      else if (latest) b.append(element("b",latest.view + " · " + latest.actor));
      const lastReport = timeline.reports.at(-1);
      if (lastReport) b.append(element("b","Reported · " + lastReport.result,"out-badge"));
      if (fresh) b.append(element("b","Possible match · Check"));
      if (drafts.has(key)) b.append(element("small","Unsaved view"));
    }
    const row = rows.find(row => row.key === selected);
    drawDetail(row);
    outcomes.render(row,origin,log.length,available);
    const draft = drafts.get(selected);
    form.reset();
    const cite = get("office-cite");
    cite.replaceChildren(new Option("No record cited · My own observation",""));
    for (const [id, doc] of available) cite.add(new Option(doc.title + " · " + doc.file, id));
    if (draft) for (const field of fields) get("office-" + field).value = draft[field];
    const changed = Boolean(draft && draft.revision !== log.length);
    get("office-stale").hidden = !changed;
    get("office-save").disabled = changed;
    get("office-reply").hidden = live || Boolean(reply);
  }

  function render(events, files) {
    log = events;
    origin = files.find(e => e.doc.sha256 === map.trigger);
    get("office").hidden = !origin;
    if (!origin) return;
    reply = files.find(e => e.doc.sha256 === map.reply.sha256);
    const proposals = new Map(log.filter(e => e.type === "proposal" &&
      e.trigger === origin.id && e.version === map.version).map(e => ["p"+e.id,e]));
    added.hidden = !proposals.size;
    edges = new Map([...Object.entries(map.edges), ...proposals]);
    candidates = new Map([...officeCandidates(map, arrivals, files, terms), ...proposalMatches(proposals,files)]);
    available = new Map(sources);
    for (const e of files) available.set("entry:" + e.id, e.doc);
    forms.render(origin, log.length, available);
    get("office-news").textContent = "";
    draw();
  }

  function remember() {
    const draft = {revision:drafts.get(selected)?.revision ?? log.length};
    for (const field of fields) draft[field] = get("office-" + field).value;
    drafts.set(selected, draft);
    message.textContent = "";
    return draft;
  }
  form.oninput = remember;
  get("office-accept").onclick = () => {
    drafts.get(selected).revision = log.length;
    draw();
  };
  form.onsubmit = event => {
    event.preventDefault();
    const edge = selected;
    const submitted = remember();
    const {revision, view, cite, actor, reason, next} = submitted;
    if (!origin || revision !== log.length) return;
    if (!watchText(actor,80) || !watchText(reason,800) || !watchText(next,800)) {
      message.textContent = "Enter your role, your reasoning and a specific next check.";
      return;
    }
    append({type:"connection", edge, trigger:origin.id, version:map.version,
      view, cite, actor:actor.trim(), reason:reason.trim(), next:next.trim()}, () => {
      if (drafts.get(edge) !== submitted) return;
      drafts.delete(edge);
      if (edge === selected) {
        panel.open = false;
        message.textContent = "View saved for " + edges.get(edge).title + ". The transport decision is unchanged.";
      }
      draw();
    });
  };
  get("office-reply").onclick = () => {
    if (!live && origin && !reply) append({type:"record",doc:map.reply}, () => choose("closing"));
  };
  get("office-return").onclick = () => pick("q1");
  get("office-toggle").onclick = event => {
    const body = get("office-body");
    body.hidden = !body.hidden;
    event.currentTarget.setAttribute("aria-expanded",String(!body.hidden));
    event.currentTarget.textContent = body.hidden ? "Show connections" : "Hide connections";
  };

  function notes() {
    if (!origin) return "";
    const lines = ["", "Across the office · Van withdrawn · #" + origin.id + " · Booking d02",
      "Reviewed example · " + map.version, "12 seats for 18 guests at withdrawal. Six needed a ride."];
    function explain(item) {
      lines.push(item.kind + " · " + item.summary);
      for (const kind of classes) lines.push(kind + " · " + item[kind.toLowerCase()]);
      lines.push("Suggested check · " + item.check);
    }
    for (const {edge,current,history,updated,revisit,leads,reviewed,timeline} of readings()) {
      if (edge.type === "proposal") {
        lines.push("", "Unverified connection · " + edge.title, ["#" + edge.id, edge.actor, edge.at].join(" · "),
          "Why it might matter · " + edge.reason, "Suggested contact · " + (edge.owner || "Unknown"),
          "Next check · " + edge.next, "Watching for · " + edge.watch);
        if (edge.cite) {
          lines.push("Cited · " + edge.cite);
          if (edge.cite.startsWith("source:")) {
            const doc = available.get(edge.cite);
            lines.push(doc.file + " · " + doc.date,doc.text,doc.sha256);
          }
        }
      } else {
        const doc = map.sources[edge.source];
        lines.push("",edge.title + " · " + edge.owner, doc.file + " · " + doc.date, doc.text, doc.sha256);
        explain(edge);
      }
      if (updated) {
        lines.push("Staffing email · #" + reply.id + (revisit ? " · Revisit" : ""));
        explain(current);
      }
      for (const {file,why} of leads) {
        const status = file.id > reviewed ? "Awaiting review" : "Earlier match";
        lines.push("Possible connection · #" + file.id + " · " + why + " · " + status);
      }
      for (const e of history) {
        lines.push(["#" + e.id, e.at, e.actor, e.view].join(" · "),e.reason,"Next check · " + e.next);
        if (e.version !== map.version) lines.push("Earlier edition · " + e.version);
        if (e.cite) {
          lines.push("Cited · " + e.cite);
          if (e.cite.startsWith("source:") && e.version === map.version) {
            const source = available.get(e.cite);
            lines.push(source.file + " · " + source.date,source.text,source.sha256);
          }
        }
      }
      lines.push(...outcomeNotes(timeline,available));
    }
    return lines.join("\n");
  }
  function matches(id) {
    if (!origin) return [];
    return [...candidates].filter(([,leads]) => leads.some(({file}) => file.id === id))
      .map(([key]) => edges.get(key).title);
  }
  return {render, valid, notes, matches, choose};
}
