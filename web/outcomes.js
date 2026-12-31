"use strict";

// Only the earlier entries on this exact connection can be compared. A correction
// cannot turn a reaction to the first outcome into a prediction.
function outcomeTimeline(events, trigger, version, key) {
  const views = [], reports = [];
  for (const e of events) {
    if (e.trigger !== trigger || e.version !== version) continue;
    if (e.type === "outcome" && e.edge === key) reports.push(e);
    if (reports.length) continue;
    if ((e.type === "proposal" && key === "p" + e.id) ||
        (e.type === "connection" && e.edge === key)) views.push(e);
  }
  return {views, reports};
}

const results = ["Succeeded","Partly succeeded","Failed","Unknown"];
const interventions = ["Made the difference","Helped","No effect","No intervention","Unclear"];
const assessments = ["Supported","Mixed","Challenged","Unclear","Not a prediction","After the event"];

function validOutcome(e, views) {
  if (!results.includes(e.result) || !interventions.includes(e.intervention) ||
      !watchText(e.actor,80) || !watchText(e.when,100) || !watchText(e.actual,800) ||
      !watchText(e.basis,800) || !watchText(e.next,800)) return false;
  if (e.intervention === "Made the difference" && e.result !== "Succeeded") return false;
  if (e.result === "Unknown" && !["No intervention","Unclear"].includes(e.intervention)) return false;
  if (e.intervention === "No intervention") {
    if (e.action !== "") return false;
  } else if (!(e.intervention === "Unclear" && e.action === "") && !watchText(e.action,800)) return false;
  return Array.isArray(e.comparisons) && views.length === e.comparisons.length &&
    e.comparisons.every((c,i) => c && Object.keys(c).sort().join(" ") === "assessment explanation ref" &&
      c.ref === views[i].id && assessments.includes(c.assessment) && watchText(c.explanation,400));
}

function outcomeNotes({views, reports}, available) {
  const lines = [];
  for (const report of reports) {
    lines.push("", "Reported outcome · #" + report.id + " · " + report.actor + " · Logged " + report.at,
      report.when + " · " + report.result, report.actual,
      "Intervention · " + report.intervention, ...(report.action ? [report.action] : []),
      "Reasoning · " + report.basis, report.cite ? "Cited · " + report.cite : "Operator account · No record cited");
    if (report.cite.startsWith("source:")) {
      const doc = available.get(report.cite);
      lines.push(doc.file + " · " + doc.date, doc.text, doc.sha256);
    }
    lines.push("Compared by " + report.actor + " · Earlier views through entry #" + (reports[0].id-1));
    if (!views.length) lines.push("No prior operator view recorded on this connection.");
    report.comparisons.forEach((c,i) => {
      const v = views[i];
      lines.push("#" + v.id + " · " + v.actor + " · " + (v.view || "Proposed"), v.reason,
        "Original check · " + v.next, c.assessment + " · " + c.explanation);
    });
    lines.push("Next shift · " + report.next);
  }
  return lines;
}

function outcomeReview({map, append, evidence, logged}) {
  const drafts = new Map();
  const fields = ["actor","when","result","actual","cite","intervention","action","basis","next"];
  const form = get("outcome-form"), panel = get("record-outcome"), history = get("outcomes");
  const field = name => get("out-" + name);
  let row, trigger, revision, available;

  function choices(select, prompt, options) {
    select.replaceChildren(new Option(prompt,""), ...options.map(s => new Option(s,s)));
  }
  choices(field("result"),"Choose a result",results);
  choices(field("intervention"),"Choose the best description",interventions);

  function viewCard(v) {
    const card = element("section","","out-before");
    card.append(element("small", "#" + v.id + " · " + logged(v.at)),
      element("h3",v.actor + " · " + (v.view || "Proposed")),
      element("p",v.reason), element("p","Original check · " + v.next,"hint"));
    if (v.cite) {
      const cited = element("details");
      cited.append(element("summary","Source at the time · " + available.get(v.cite).title),
        evidence(v.cite,available.get(v.cite)));
      card.append(cited);
    }
    return card;
  }

  function compare(views, report) {
    const box = element("div","","out-comparisons");
    if (!views.length) box.append(element("p","No earlier operator view was recorded on this connection.","hint"));
    views.forEach((v,i) => {
      const pair = element("div","","out-pair");
      const after = element("section","","out-after");
      if (report) {
        const c = report.comparisons[i];
        after.append(element("small","Assessment by " + report.actor),
          element("h3",c.assessment), element("p",c.explanation));
      } else {
        const label = element("label","How does this view hold up?");
        const select = element("select");
        select.id = label.htmlFor = "assessment-" + v.id;
        choices(select,"Choose an assessment",assessments);
        const why = element("label","What leads you to that judgment?");
        const explanation = element("textarea");
        explanation.id = why.htmlFor = "explanation-" + v.id;
        explanation.maxLength = 400;
        explanation.rows = 2;
        explanation.required = select.required = true;
        after.append(label, select, why, explanation);
      }
      pair.append(viewCard(v), after);
      box.append(pair);
    });
    return box;
  }

  function showReport(report, timeline) {
    const card = element("section","","out-report");
    const header = element("div","","line");
    header.append(element("p", row.edge.title + " · Reported outcome #" + report.id,"kicker"),
      element("small",report.actor + " · " + logged(report.at)));
    card.append(header, element("h2",report.result + " · " + report.when), element("p",report.actual));
    const assessment = element("div","","out-attribution");
    assessment.append(element("h3","Intervention · " + report.intervention));
    if (report.action) assessment.append(element("p",report.action));
    assessment.append(element("p","Why this assessment · " + report.basis));
    if (report.cite) {
      const source = element("details"), doc = available.get(report.cite);
      source.append(element("summary","Cited · " + doc.title), evidence(report.cite,doc));
      assessment.append(source);
    } else assessment.append(element("small","Operator account · No record cited"));
    card.append(assessment, element("h3","Earlier views and how they held up"),
      element("p","Views logged before the first outcome (#" + timeline.reports[0].id + "). Later comments stay in the history.","hint"),
      compare(timeline.views, report), element("h3","For the next shift"), element("p",report.next));
    return card;
  }

  function showSource() {
    const id = field("cite").value;
    field("source").replaceChildren(...(id ? [evidence(id,available.get(id))] : []));
  }

  function interventionFields() {
    const choice = field("intervention").value;
    field("action-field").hidden = choice === "No intervention";
    field("action").required = Boolean(choice) && !["Unclear","No intervention"].includes(choice);
  }
  field("cite").onchange = showSource;
  field("intervention").onchange = interventionFields;

  function render(current, origin, count, sources) {
    const switched = row?.key !== current.key;
    row = current;
    trigger = origin.id;
    revision = count;
    available = sources;
    const {views, reports} = row.timeline;
    const draft = drafts.get(row.key);
    if (switched) panel.open = Boolean(draft);
    history.replaceChildren();
    if (reports.length) history.append(showReport(reports.at(-1),row.timeline));
    for (const prior of reports.slice(0,-1).reverse()) {
      const earlier = element("details");
      earlier.append(element("summary","Earlier outcome · #" + prior.id + " · " + prior.actor + " · " + prior.result),
        showReport(prior,row.timeline));
      history.append(earlier);
    }
    panel.querySelector("summary").textContent = reports.length ? "Add an outcome update" : "Record what happened";
    field("scope").textContent = "For “" + row.edge.title + "” only. " +
      (reports.length ? "Your update will keep the previous account and the original comparison list." :
        "Compare the views on file now. Comments added later will stay separate.");
    form.reset();
    field("views").replaceChildren(compare(views));
    field("cite").replaceChildren(new Option("My account · No record cited",""));
    for (const [id,doc] of available) field("cite").add(new Option(doc.title + " · " + doc.file, id));
    if (draft) {
      for (const name of fields) field(name).value = draft[name];
      for (const c of draft.comparisons) {
        if (!get("assessment-" + c.ref)) continue;
        get("assessment-" + c.ref).value = c.assessment;
        get("explanation-" + c.ref).value = c.explanation;
      }
    }
    showSource();
    interventionFields();
    const stale = Boolean(draft && draft.revision !== revision);
    field("stale").hidden = !stale;
    field("save").disabled = stale;
    field("error").textContent = "";
  }

  function remember() {
    const draft = {revision:drafts.get(row.key)?.revision ?? revision};
    for (const name of fields) draft[name] = field(name).value;
    draft.comparisons = row.timeline.views.map(({id}) => ({ref:id,
      assessment:get("assessment-" + id).value, explanation:get("explanation-" + id).value}));
    drafts.set(row.key,draft);
    field("error").textContent = "";
    return draft;
  }
  form.oninput = remember;
  field("accept").onclick = () => {
    drafts.get(row.key).revision = revision;
    field("stale").hidden = true;
    field("save").disabled = false;
  };
  form.onsubmit = event => {
    event.preventDefault();
    const draft = remember();
    if (draft.revision !== revision) return;
    const key = row.key;
    const entry = {type:"outcome",version:map.version,trigger,edge:key};
    for (const name of fields) entry[name] = draft[name].trim();
    if (entry.intervention === "No intervention") entry.action = "";
    entry.comparisons = draft.comparisons.map(c => ({...c, explanation:c.explanation.trim()}));
    if (!validOutcome(entry,row.timeline.views)) {
      field("error").textContent = entry.intervention === "Made the difference" && entry.result !== "Succeeded" ?
        "Reserve “Made the difference” for a successful result." : entry.result === "Unknown" ?
        "For an unknown result, choose “Unclear” or “No intervention”." :
        "Complete the account, any action taken and every comparison with a reason.";
      return;
    }
    append(entry, () => {
      if (drafts.get(key) !== draft) return;
      drafts.delete(key);
      if (row.key === key) {
        panel.open = false;
        render(row,{id:trigger},revision,available);
        history.focus({preventScroll:true});
        history.scrollIntoView({block:"start"});
      }
    });
  };
  return {render};
}
