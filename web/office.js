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
  let available = new Map(), candidates;

  function valid(e, trigger, ids) {
    return trigger > 0 && e.trigger === trigger && e.version === map.version &&
      typeof e.edge === "string" && Object.hasOwn(map.edges, e.edge) && views.includes(e.view) &&
      (e.cite === "" || sources.has(e.cite) || (typeof e.cite === "string" &&
        /^entry:[1-9]\d*$/.test(e.cite) && ids.has(Number(e.cite.slice(6)))));
  }

  function readings() {
    return Object.entries(map.edges).map(([key,edge]) => {
      const updated = Boolean(reply && edge.after);
      const current = updated ? {...edge, ...edge.after, kind:"Documented"} : edge;
      const history = log.filter(e => e.type === "connection" && e.edge === key && e.trigger === origin.id);
      const latest = history.filter(e => e.version === map.version).at(-1);
      const revisit = updated && (!latest || reply.id > latest.id);
      const leads = candidates.get(key);
      const fresh = leads.some(({file}) => file.id > (latest?.id || 0));
      return {key, edge, current, history, latest, updated, revisit, leads, fresh};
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

  function drawDetail({edge, current, updated, revisit, latest, history, leads}) {
    const detail = get("office-detail");
    const head = element("div", "", "line");
    head.append(element("h2",current.title), element("small","Check with · " + current.owner));
    detail.replaceChildren(head);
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
    for (const {file,why} of leads) {
      const possible = element("details");
      const use = button("Cite this record in my view", () => {
        panel.open = true;
        get("office-cite").value = "entry:" + file.id;
        remember();
        get("office-reason").focus();
      });
      use.className = "link";
      possible.append(element("summary","Possible connection · " + file.doc.title),
        element("p",why,"hint"), element("p","Does this refer to the same event? Check the date and the wording."),
        evidence("Log #" + file.id,file.doc),use);
      detail.append(possible);
    }

    const trail = get("office-history");
    trail.replaceChildren();
    for (const e of history.slice().reverse()) {
      const box = element("section");
      const status = e.version !== map.version ? "Earlier edition" :
        e === latest && !revisit ? "Latest operator view" : "Earlier operator view";
      box.append(element("small",status + " · " + e.actor + " · #" + e.id + " · " + e.at),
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
    panel.open = drafts.has(key);
    draw();
  }

  function draw() {
    const rows = readings();
    for (const {key,current,latest,revisit,fresh} of rows) {
      let b = group.querySelector('[data-edge="' + key + '"]');
      if (!b) {
        b = button("", () => choose(key));
        b.dataset.edge = key;
        b.setAttribute("aria-controls","office-detail");
        group.append(b);
      }
      b.setAttribute("aria-pressed",String(selected === key));
      b.replaceChildren(element("small",current.kind,"kicker"), element("strong",current.title),
        element("span",current.summary));
      if (revisit) b.append(element("b","New evidence · Revisit"));
      else if (latest) b.append(element("b",latest.view + " · " + latest.actor));
      if (fresh) b.append(element("b","Possible match · Check"));
      if (drafts.has(key)) b.append(element("small","Unsaved view"));
    }
    drawDetail(rows.find(row => row.key === selected));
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
    candidates = officeCandidates(map, arrivals, files, terms);
    available = new Map(sources);
    for (const e of files) available.set("entry:" + e.id, e.doc);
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
    if (!actor.trim() || !reason.trim() || !next.trim()) {
      message.textContent = "Enter your role, your reasoning and a specific next check.";
      return;
    }
    append({type:"connection", edge, trigger:origin.id, version:map.version,
      view, cite, actor:actor.trim(), reason:reason.trim(), next:next.trim()}, () => {
      if (drafts.get(edge) !== submitted) return;
      drafts.delete(edge);
      if (edge === selected) {
        panel.open = false;
        message.textContent = "View saved for " + map.edges[edge].title + ". The transport decision is unchanged.";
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
    for (const {edge,current,history,updated,revisit,leads} of readings()) {
      const doc = map.sources[edge.source];
      lines.push("",edge.title + " · " + edge.owner, doc.file + " · " + doc.date, doc.text, doc.sha256);
      explain(edge);
      if (updated) {
        lines.push("Staffing email · #" + reply.id + (revisit ? " · Revisit" : ""));
        explain(current);
      }
      for (const {file,why} of leads) lines.push("Possible connection · #" + file.id + " · " + why);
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
    }
    return lines.join("\n");
  }
  function matches(id) {
    if (!origin) return [];
    return [...candidates].filter(([,leads]) => leads.some(({file}) => file.id === id))
      .map(([key]) => map.edges[key].title);
  }
  return {render, valid, notes, matches};
}
