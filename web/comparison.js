const byId = id => document.getElementById(id);
const scenario = JSON.parse(byId("case").textContent);
const app = byId("app");
const docs = new Map(scenario.documents.map(doc => [doc.id,doc]));
let baseline, assisted, packet, successor, started, ticket;
const node = (tag, text = "", style = "") => {
  const el = document.createElement(tag);
  if (text) el.textContent = text;
  if (style) el.className = style;
  return el;
};
function box(style, ...children) {
  const el = node("div","",style);
  el.append(...children);
  return el;
}
const label = text => node("p",text,"kicker");
const hint = text => node("p",text,"hint");
const title = text => node("h2",text);
const p = text => node("p",text);
const read = id => byId(id).value.trim();
const elapsed = () => Math.max(0,Math.round(performance.now()-started));

function button(id, name, click, style = "solid") {
  const btn = node("button",name,style);
  btn.id = id;
  btn.type = click ? "button" : "submit";
  if (click) btn.onclick = click;
  return btn;
}
function disclose(name,...children) {
  const el = node("details");
  el.append(node("summary",name), ...children);
  return el;
}
function input(id, name, type = "textarea", max = 800) {
  const caption = node("label",name);
  caption.htmlFor = id;
  const el = node(type);
  el.id = id;
  el.maxLength = max;
  el.required = true;
  if (type === "textarea") el.rows = 2;
  return box("item",caption,el);
}
function choice(id, text, options) {
  const caption = node("label",text);
  caption.htmlFor = id;
  const select = node("select");
  select.id = id;
  select.required = true;
  select.add(new Option("Choose one",""));
  for (const [value,name] of Object.entries(options)) select.add(new Option(name,value));
  return box("item",caption,select);
}
function entryForm(id, action) {
  const form = node("form");
  form.id = id;
  form.onsubmit = event => {
    event.preventDefault();
    byId("error").textContent = "";
    if ([...form.elements].some(e => e.required && !e.disabled && !e.value.trim())) {
      byId("error").textContent = "Complete the choices and enter your reasoning before continuing.";
      return;
    }
    action();
  };
  return form;
}
function page(step, heading, intro) {
  const stages = ["Without AI","With AI","Handoff","Next shift","Results"];
  byId("path").replaceChildren(...stages.map((name,i) => {
    const item = node("span",(i+1)+" · "+name,i<step ? "done" : "");
    if (i===step) item.setAttribute("aria-current","step");
    return item;
  }));
  const h = node("h1",heading);
  h.tabIndex = -1;
  app.replaceChildren(h,node("p",intro,"intro"));
  byId("error").textContent = "";
  h.focus();
  window.scrollTo(0,0);
}
function source(doc) {
  return box("record",node("strong",(doc.id ? doc.id + " · " : "") + doc.title),
    node("small",[doc.date,doc.kind,doc.file].join(" · ")),p(doc.text));
}
function reading() {
  const ai = scenario.ai;
  const card = box("ai",label("Saved AI suggestion · Check it yourself"),title(ai.question),p(ai.why),
    node("h3","The model’s reservation"),p(ai.doubt),node("h3","Suggested check"),p(ai.test),
    hint("Cited by the model · " + ai.refs.join(", ")),
    disclose("Where this came from",p("This is the saved transport item from a local model’s review of the same " +
      docs.size + " distinct records. No live model runs during this exercise."),
      hint("Model · " + scenario.model),hint("Model fingerprint · " + scenario.model_hash),
      hint("Source edition · " + scenario.sources)));
  card.id = "ai-reading";
  return card;
}
function startPage() {
  page(-1,"Can the next shift rely on your decision?",
    "The visitor desk at Aster Vale Observatory wants to promise everyone a ride home after the 18 May viewing. You have one case, two readings and a shift change.");
  app.append(box("start-grid",
    box("feature",label("Take the first shift"),title("Read the records twice."),
        p("First, make your own call. Then see what a local AI suggested about the same files. Decide what to keep, correct or question."),
        button("begin","Start without AI →",() => runRead(false))),
    box("panel",label("Taking over?"),title("Pick up a colleague’s handoff."),
        p("Open their comparison file to take the next shift. You can also reopen a completed comparison."),
        button("open","Open a handoff or results ↑",() => byId("import").click(),"secondary"))),
    box("steps",box("",title("What changed?"),p("See your answers and sources side by side. Check the AI’s wording against the files.")),
      box("",title("What carried over?"),p("Someone takes over with only your note and citations, then handles four new records.")),
      box("",title("What was it worth?"),p("Compare elapsed time, evidence and risk. Try your own assumptions for the financial return."))),
    hint("Both readings use the same four prompts and are timed, including pauses. Practice may affect the second reading. Scores appear only after the next shift."));
}
function shelf() {
  const search = input("search","Search the records","input",100);
  const term = search.querySelector("input");
  term.type = "search";
  term.required = false;
  term.placeholder = "Search titles or text";
  const count = hint("");
  const list = box("shelf");
  for (const doc of docs.values()) {
    const cite = node("input");
    cite.type = "checkbox";
    cite.id = "cite-"+doc.id;
    const caption = node("label");
    caption.append(cite,"Cite this");
    const detail = disclose(doc.id + " · " + doc.title,source(doc));
    const row = box("row",caption,detail);
    row.dataset.id = doc.id;
    list.append(row);
  }
  function filter() {
    const q = term.value.trim().toLowerCase();
    let shown = 0;
    for (const row of list.children) {
      const doc = docs.get(row.dataset.id);
      row.hidden = ![doc.id,doc.title,doc.text,doc.date].join(" ").toLowerCase().includes(q);
      if (!row.hidden) shown++;
    }
    count.textContent = shown + " of " + docs.size + " shown · " + list.querySelectorAll(":checked").length + " cited";
  }
  term.oninput = list.onchange = filter;
  filter();
  return box("panel files",title("Office records"),p("Open a title to read it. Cite the records you relied on. One repeated message was counted once."),search,count,list);
}
function refsOf(reading) {
  return reading.refs.length ? reading.refs.join(", ") : "None cited";
}
function runRead(aided) {
  page(aided ? 1 : 0, aided ? "What do you think after reading the AI’s suggestion?" : "Can we promise a ride home?",
    "Review the 18 May Late Light walk. Make a call for the visitor desk using the records on file. The clock includes reading and writing.");
  const form = entryForm("read-form",() => {
    const entry = {actor:aided ? baseline.actor : read("reader"),reason:read("reason"),next:read("next"),
      refs:[...docs.keys()].filter(id => byId("cite-"+id).checked),ms:elapsed()};
    for (const q of checks) entry[q.id] = read(q.id);
    if (aided) entry.influence = read("influence");
    if (!validRead(entry,aided)) return fail("Check your name, answers and notes.");
    if (!aided) {
      baseline = entry;
      runRead(true);
    } else {
      assisted = entry;
      handover();
    }
  });
  const call = box("panel",label(aided ? "Second reading · " + baseline.actor : "First reading · Your judgment"),
    title("What would you tell the desk?"));
  if (!aided) call.append(input("reader","Your fictional name","input",80));
  for (const q of checks) call.append(choice(q.id,q.question,q.choices));
  call.append(input("reason","State your decision and why. Your colleague won’t see the choices you selected."),
    input("next","What should the next person check, and with whom?"));
  if (aided) call.append(input("influence","What did the AI help you see, get wrong or leave unchanged?"));
  call.append(button("lock",aided ? "Choose a handoff →" : "Read with AI →"),
    hint("This saves your reading for the comparison. You can’t change it afterward."));
  form.append(box("columns",box("stack",...(aided ? [reading()] : []),shelf()),call));
  app.append(form);
  started = performance.now();
}

function makeHandoff(from) {
  return {edition:scenario.edition,from,baseline,assisted};
}
function handover() {
  page(2,"Leave one note for the next shift.",
    "Choose which reading to pass on. The next person sees that note and its cited records, without the model, your answer selections or a score.");
  const area = box("panel");
  area.id = "handover";
  const preview = box("preview");
  const pick = choice("pass-on","Which note should they receive?",{baseline:"Without AI",assisted:"With AI"});
  const select = pick.querySelector("select");
  select.remove(0);
  select.value = "assisted";
  function show() {
    const selected = select.value === "assisted" ? assisted : baseline;
    preview.replaceChildren(label("What you’ll leave"),p(selected.reason),p(selected.next),hint("Citations · " + refsOf(selected)));
  }
  select.onchange = show;
  show();
  area.append(pick,preview,box("actions",button("send","Save handoff ↓",() =>
    saveHandoff(makeHandoff(select.value))),
    button("rehearse","Rehearse the next shift →",() => takeOver(makeHandoff(select.value),false),"secondary")),
    hint("For a colleague, save the file. Have them choose Open a handoff or results. To compare both notes, save each one separately and give them to different readers. For a solo rehearsal, continue here."),
    hint("The editable file contains both readings for the final comparison. Use fictional data only. A rehearsal can’t show whether someone else could do the job."));
  app.append(area);
}

function takeOver(data, imported) {
  packet = data;
  const sent = packet[packet.from];
  page(3,"The first operator is away.",
    "You’re taking over the 18 May return trip. Read what they left, then describe the decision you inherited before opening the new files.");
  const left = box("panel",label("Left by " + sent.actor),title("Shift note"),p(sent.reason),
    node("h3","What to check next"),p(sent.next));
  if (sent.refs.length) left.append(...sent.refs.map(id => source(docs.get(id))));
  else left.append(hint("No source records came with this note."));
  const form = entryForm("takeover-form",() => {
    if (!ticket) {
      if (read("successor").toLowerCase() === sent.actor.toLowerCase()) {
        return fail("Use a different fictional name so we can tell the two shifts apart.");
      }
      ticket = {actor:read("successor"),initial:read("initial"),role:imported ? read("role") : "rehearsal"};
      for (const control of form.querySelectorAll("input, select")) control.disabled = true;
      byId("reveal").remove();
      left.replaceChildren(label("New records · In order of arrival"),title("What changed since the handoff?"),
        ...scenario.updates.map(source),disclose("Read the handoff again",p(sent.reason),p(sent.next),
          ...sent.refs.map(id => source(docs.get(id)))));
      const next = box("new-call",title("What would you do now?"));
      for (const q of followUp.slice(1)) next.append(choice(q.id,q.question,q.choices));
      next.append(choice("contacted","Did you need the original operator’s help?",{no:"No",yes:"Yes",unsure:"Unsure"}),
        input("successor-reason","What changed, and what evidence convinced you?"),
        input("successor-next","Who needs to do what next?"),button("finish","See the comparison →"));
      form.append(next);
      left.scrollIntoView({block:"start"});
      return;
    }
    successor = {...ticket,booked:read("booked"),gap:read("gap"),respond:read("respond"),
      reason:read("successor-reason"),next:read("successor-next"),contacted:read("contacted"),ms:elapsed()};
    if (!validSuccessor(successor)) return fail("Complete your assessment.");
    report();
  });
  form.className = "panel";
  form.append(label("Next shift"),title("What carried over?"),input("successor","Your fictional name (different from the first reader)","input",80));
  if (imported) form.append(choice("role","Who is taking over?",{colleague:"I’m a different operator",rehearsal:"I’m rehearsing both roles"}));
  else form.append(hint("Solo rehearsal · You’re practicing both roles."));
  form.append(choice("initial",followUp[0].question,followUp[0].choices),button("reveal","Lock in my reading and open the updates →"));
  ticket = null;
  app.append(box("columns",left,form));
  started = performance.now();
}


function duration(ms) {
  if (ms < 1000) return "<1s";
  return Math.floor(ms/60000) + "m " + Math.floor(ms/1000)%60 + "s";
}
function metric(name,score,caption) {
  return box("metric",label(name),node("strong",score),hint(caption));
}
function account(name,entry) {
  const missing = requiredSources.filter(id => !entry.refs.includes(id));
  return box("account",label(name),p(entry.reason),node("h3","Next check"),p(entry.next),
    hint("Cited · " + refsOf(entry)),hint("Key records left out · " + (missing.join(", ") || "None")));
}
function sideBySide(q,first,second) {
  const result = difference(q,first,second);
  return box("comparison",box("line",node("h3",q.label),
      node("strong",result,second[q.id] === q.answer ? "badge" : "badge caution")),
    node("p",q.question,"check-question"),
    box("answers",...[[first,"Without AI"],[second,"With AI"]].map(([r,name]) =>
      box("",label(name),p(q.choices[r[q.id]]),hint(r[q.id]===q.answer ? "Matches the key" : "Review this answer"))),
      box("",label("AI suggestion · Summary"),p(q.ai))),
    box("key",node("strong","Check " + q.refs.join(" + ")),p(q.why)));
}
function promises(a,b) {
  if (a.promiseRisk && b.promiseRisk) return "Both calls promised a ride without confirmation.";
  if (a.promiseRisk) return "The second call withdrew an unsupported promise.";
  if (b.promiseRisk) return "The second call introduced an unsupported promise.";
  return "Neither call promised an unconfirmed ride.";
}
const helpLabel = person => ({no:"No",yes:"Yes",unsure:"Unsure"})[person.contacted];
function carriedLabel(carried,person) {
  if (!carried) return "Different decisions";
  return person.initial === "unsure" ? "Both marked unclear" : "Same decision";
}
function nextShift(outcome) {
  const {carried,adapted,peer,independent} = outcome;
  const sent = packet[packet.from];
  const whom = packet.from === "baseline" ? "without AI" : "with AI";
  const status = independent ? "A colleague reports taking over without help in this case." :
    peer ? "We can’t yet tell if a colleague can take over unaided. Review the inherited call, the new records and any help needed." :
    "A different operator still needs to try this handoff.";
  const result = box("panel",label("Continuity · " + successor.actor),title(status),
    p("Handoff from the reading " + whom + " · " + sent.actor + " chose “" + checks[3].choices[sent.promise] +
      "”. " + successor.actor + " understood “" + checks[3].choices[successor.initial] + "”."),
    p(carriedLabel(carried,successor) + ". " +
      (sent.promise==="hold" ? "The original decision matched the key." : "The original decision needs review.")),
    hint("Previous operator’s help · " + helpLabel(successor) +
      "   ·   New checks matched · " + adapted + "/3"));
  result.id = "next-shift";
  for (const q of followUp.slice(1)) {
    result.append(box("answer",node("strong",q.label+" · "+q.choices[successor[q.id]]),
      hint((successor[q.id]===q.answer ? "Matches the key. " : "Needs review. ")+q.why)));
  }
  result.append(node("h3","What changed"),p(successor.reason),node("h3","What to do next"),p(successor.next),
    disclose("Reopen the four updates",...scenario.updates.map(source)));
  return result;
}

function worksheet(initial) {
  const form = box("money");
  const totals = box("estimate");
  totals.id = "estimate";
  totals.setAttribute("aria-live","polite");
  for (const [id,name] of Object.entries(moneyFields)) {
    const field = input(id,name,"input");
    const control = field.querySelector("input");
    control.type = "number";
    control.step = id === "volume" ? "1" : "any";
    if (id !== "minutes") control.min = "0";
    if (initial) control.value = String(initial[id]);
    form.append(field);
  }
  const currency = new Intl.NumberFormat("en-US",{style:"currency",currency:"USD"});
  const units = n => n.toLocaleString("en-US",{maximumFractionDigits:2});
  let assumptions;
  function update() {
    const values = Object.fromEntries(Object.keys(moneyFields).map(id => [id,byId(id).valueAsNumber]));
    const model = estimate(values);
    assumptions = model ? values : null;
    if (!model) {
      totals.replaceChildren(p("Enter all four assumptions for an estimate. Use a whole number of cases. Only minutes can be negative."));
      return;
    }
    totals.replaceChildren(label("Estimated monthly value"),
      title(currency.format(model.net) + " net · " + (model.roi === null ?
        "ROI undefined with zero cost" : units(model.roi)+"% modeled ROI")),
      p(units(model.hours)+" staff hours × "+currency.format(values.rate)+" = "+currency.format(model.capacity)+
        " in capacity, less "+currency.format(values.cost)+" in costs."),
      hint("Minutes × cases ÷ 60 gives staff hours. ROI divides net value by monthly cost."),
      hint(values.volume && values.rate && Number.isFinite(values.cost / values.rate / values.volume * 60) ?
        "To cover the cost, each case needs to save about "+units(values.cost / values.rate / values.volume * 60)+" minutes." :
        "Enter a positive case count and hourly value to estimate the time needed to cover costs."));
  }
  form.oninput = update;
  byId("report").append(box("panel",label("Financial return · Optional"),title("What would the time be worth?"),
    p("Use a typical case, including review and corrections. Enter negative minutes if it takes longer. Include tools, training and support in monthly costs."),
    form,totals,hint("Your assumptions stand apart from the timed readings. Staff time may free up without any payroll savings. No dollar value is assigned to avoided mistakes.")));
  update();
  return () => assumptions;
}


function compareTransfers(other) {
  const area = box("panel",label("Optional · Two handoffs"),title("Which note travelled better?"));
  area.id = "transfers";
  const alternateFrom = packet.from === "baseline" ? "assisted" : "baseline";
  const comparison = box("pair");
  function details(from,person) {
    const {carried,adapted,independent,peer} = continuity({...packet,from},person);
    const sent = packet[from];
    return box("account",label(from === "baseline" ? "Without AI" : "With AI"),title(person.actor),
      p("Sent · " + checks[3].choices[sent.promise]),
      p("Understood · " + checks[3].choices[person.initial]),
      hint(carriedLabel(carried,person) +
        (sent.promise === "hold" ? " · Original matched the key" : " · Original needs review")),
      node("h3",adapted+"/3 new checks matched · " + duration(person.ms)),
      ...followUp.slice(1).map(q => p(q.label+" · "+q.choices[person[q.id]])),
      hint((peer ? "Colleague" : "Rehearsal or same name") + " · Needed help · " + helpLabel(person)),
      p(independent ? "Reported taking over successfully without help." : "An unaided handoff remains unproven."),
      p(person.reason),p(person.next));
  }
  const warning = hint("Different readers can bring different experience. Repeating the case gives a reader advance knowledge.");
  const info = hint("");
  info.setAttribute("role","status");
  function show() {
    if (other) {
      const byPass = {[packet.from]:successor,[alternateFrom]:other};
      comparison.replaceChildren(details("baseline",byPass.baseline),details("assisted",byPass.assisted));
    }
    comparison.hidden = warning.hidden = Boolean(!other);
    picker.hidden = Boolean(other);
    info.textContent = other ? "Showing both notes from the same original readings. The totals above use the first file you opened." :
      "Give the other note to a fresh reader. Open their saved results here to compare the two handoffs from this run.";
  }
  const file = node("input");
  file.type = "file";
  file.accept = ".json,application/json";
  file.hidden = true;
  const picker = box("actions",
    button("other-note","Save the other note ↓",() => saveHandoff({...packet,from:alternateFrom}),"secondary"),
    button("other-result","Compare their results ↑",() => file.click(),"secondary"),file);
  file.onchange = async () => {
    const chosen = file.files[0];
    file.value = "";
    if (!chosen) return;
    const data = await readFile(chosen);
    if (!matchesOther(packet,data)) {
      info.textContent = "Choose the results JSON from the other note in this exact run. A handoff file, the same note or another run won’t work.";
      return;
    }
    other = data.successor;
    show();
  };
  show();
  area.append(info,comparison,warning,picker);
  byId("report").append(area);
  return () => other;
}


function reportText({handoff,successor,alternate,assumptions}) {
  const first = handoff.baseline, second = handoff.assisted;
  function note(name,r) {
    const score = readScore(r);
    return [name+" · "+r.actor+" · "+score.correct+"/4 prompted checks · "+duration(r.ms),
      score.sources.length+"/3 key records cited · All citations · "+refsOf(r),r.reason,"Next check · "+r.next].join("\n");
  }
  function transfer(from,person) {
    const shift = continuity({...handoff,from},person);
    return ["Next shift · "+person.actor+" · "+(from==="baseline" ? "Without AI" : "With AI")+" note",
      (shift.peer ? "Colleague" : "Rehearsal or same name")+" · "+duration(person.ms)+" · Needed help · "+helpLabel(person),
      "Original call · "+checks[3].choices[handoff[from].promise],
      "Understood · "+checks[3].choices[person.initial]+" · "+carriedLabel(shift.carried,person),
      shift.adapted+"/3 new checks matched. "+(shift.independent ?
        "Reported taking over without help." : "Unaided coverage remains unproven."),
      ...followUp.slice(1).map(q => q.label+" · "+q.choices[person[q.id]]+" · "+
        (person[q.id] === q.answer ? "Matches the key" : "Needs review")),
      person.reason,"Next check · "+person.next].join("\n");
  }
  const ai = scenario.ai;
  const sections = ["Continuity Atlas · Fictional case · 18 May\n"+promises(readScore(first),readScore(second)),
    note("Without AI",first),note("With AI",second),"What "+first.actor+" said about the AI\n"+second.influence,
    ...checks.map(q => [q.label+" · "+difference(q,first,second),q.question,
      "Without AI · "+q.choices[first[q.id]],"With AI · "+q.choices[second[q.id]],"AI suggestion summarized · "+q.ai,
      "Check "+q.refs.join(" + ")+" · "+q.why].join("\n")),
    transfer(handoff.from,successor)];
  if (alternate) sections.push(transfer(handoff.from==="baseline" ? "assisted" : "baseline",alternate),
    "Readers can bring different experience. A repeat reader already knows how the case unfolds.");
  sections.push("New records · Answer key\n"+followUp.slice(1).map(q => q.why).join("\n"),
    byId("limits").textContent,
    assumptions ? Object.entries(moneyFields).map(([key,name]) => name+" · "+assumptions[key]).join("\n")+
      "\n"+byId("estimate").innerText+"\nThis values staff time. Cash savings and avoided losses are unverified." :
      "Financial return · No complete estimate.",
    ["Original AI excerpt · "+scenario.model,ai.question,ai.why,ai.doubt,ai.test,"AI citations · "+ai.refs.join(", ")].join("\n"),
    "Source records · Key documents, other citations and the four updates",
    ...[...new Set([...requiredSources,...first.refs,...second.refs])].map(id => id+" · "+docs.get(id).file+"\n"+docs.get(id).text),
    ...scenario.updates.map(doc => doc.file+"\n"+doc.text),"Exercise edition · "+scenario.edition);
  return sections.join("\n\n")+"\n";
}

function jump(id,name) {
  return button("go-"+id,name,() => {
    const target = byId(id);
    if (target.tabIndex < 0) target.tabIndex = -1;
    target.focus({preventScroll:true});
    target.scrollIntoView({block:id === "minutes" ? "center" : "start"});
  },"link");
}

function report(initial = null, alternate = null) {
  page(4,"What changed, and what held up?",
    "Compare four prompted checks on each reading and three new checks on the next shift.");
  const area = box("stack");
  area.id = "report";
  app.append(area);
  const first = packet.baseline, second = packet.assisted;
  const a = readScore(first), b = readScore(second), shift = continuity(packet,successor);
  const delta = second.ms - first.ms;
  const limits = hint("The second reading always follows the first, so practice could explain a change. Elapsed time includes pauses and excludes generating the saved suggestion. This single exercise cannot isolate the effect of AI. Names and help are self-reported. Files are editable.");
  limits.id = "limits";
  area.append(box("summary",
    metric("Without AI",a.correct+"/4",a.sources.length+"/3 key records cited"),
    metric("With AI",b.correct+"/4",b.sources.length+"/3 key records cited"),
    metric("Next shift",shift.adapted+"/3",carriedLabel(shift.carried,successor)),
    metric("Handoff",shift.peer ? "Colleague" : "Rehearsal",
      shift.independent ? "Reported no help needed" : shift.peer ? "Review the handoff" : "Needs a second person")),
    box("jumps",jump("next-shift","Next shift"),jump("transfers","Compare handoffs"),jump("minutes","Estimate monthly return"),jump("text","Save this report")),
    box("panel",label("Judgment · " + first.actor),title(promises(a,b)),
      p("What the operator said about the AI"),node("blockquote",second.influence),
      hint(shift.held + " of 4 answers matched the key both times. Read the explanations to judge the reasoning."),
      ...checks.map(q => sideBySide(q,first,second)),
      disclose("Inspect the original AI wording",reading()),
      disclose("Check the source documents",...scenario.documents.map(source))),
    box("panel",label("Evidence · " + first.actor),title("What did the operator leave in writing?"),
      hint("Citing a record tells you where to look. Check whether the words support the decision."),
      box("pair",account("Without AI",first),account("With AI",second))),
    nextShift(shift),
    box("panel",label("Time · Includes pauses"),title("Elapsed time"),
      p("Without AI · "+duration(first.ms)+"   /   With AI · "+duration(second.ms)+"   /   Next shift · "+duration(successor.ms)),
      p(delta === 0 ? "Both readings took the same time." : "The second reading took "+duration(Math.abs(delta))+(delta<0 ? " less." : " longer.")),limits));
  const getAlternate = compareTransfers(alternate);
  const getAssumptions = worksheet(initial);
  const save = () => ({handoff:packet,successor,alternate:getAlternate(),assumptions:getAssumptions()});
  app.append(box("actions",button("text","Download report ↓",() =>
    download("comparison-report.txt",reportText(save()))),
    button("save","Save results ↓",() => download("comparison-results-"+packet.from+(getAlternate() ? "-paired" : "")+".json",JSON.stringify(save(),null,2)),"secondary"),
    button("restart","Start over",startPage,"link")),
    hint("The text report is for reading. Use the JSON results to reopen this comparison. Only complete estimates are saved."));
}

function saveHandoff(data) {
  download("comparison-handoff-"+data.from+".json",JSON.stringify(data,null,2));
}
async function readFile(file) {
  if (file.size > 131072) return null;
  try {
    return JSON.parse(await file.text());
  } catch {
    return null;
  }
}
function download(name,text) {
  const type = name.endsWith(".json") ? "application/json" : "text/plain;charset=utf-8";
  const link = node("a");
  link.download = name;
  link.href = URL.createObjectURL(new Blob([text],{type}));
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href),30000);
}
function fail(message) {
  byId("error").textContent = message;
  byId("error").scrollIntoView({block:"nearest"});
}
byId("import").onchange = async event => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file || !byId("open")) return;
  if (file.size > 131072) return fail("This file is too large for a comparison. Choose the saved JSON file.");
  const open = byId("open");
  open.disabled = byId("begin").disabled = true;
  try {
    const data = await readFile(file);
    if (validateHandoff(data)) return takeOver(data,true);
    if (validResults(data)) {
      packet = data.handoff;
      successor = data.successor;
      return report(data.assumptions,data.alternate);
    }
  } finally {
    if (byId("open")) open.disabled = byId("begin").disabled = false;
  }
  fail("Couldn’t open that file. Choose a complete handoff or results JSON from this edition of the exercise.");
};
startPage();
