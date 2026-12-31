const el = id => document.getElementById(id);
const bank = JSON.parse(el("bank").textContent);
const app = el("app");
let study, dirty = false, alarm;
const names = {operator:"First decisions",reviewer:"Blind review",successor:"Next shift",results:"Results"};
const count = (s,role) => s.jobs.filter(j => receipt(j,role)).length;
const dateLabel = at => new Date(at).toLocaleString("en-US",{month:"short",day:"numeric",year:"numeric",
  hour:"numeric",minute:"2-digit",second:"2-digit",timeZoneName:"short"});
const duration = ms => ms<1000 ? "<1 s" : Math.floor(ms/60000)+"m "+Math.floor(ms/1000)%60+"s";
function element(tag,text,style) {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (style) n.className = style;
  return n;
}
function block(style,...children) {
  const div = element("div",undefined,style);
  div.append(...children);
  return div;
}
const p = text => element("p",text);
const eyebrow = text => element("p",text,"eyebrow");
const h2 = text => element("h2",text);
const hint = text => element("p",text,"hint");
function action(id,text,click,style="solid") {
  const b = element("button",text,style);
  b.id = id;
  b.type = "button";
  b.onclick = () => {
    el("alert").textContent = "";
    try { click(); }
    catch (error) { failure(error); }
  };
  return b;
}
function failure(error) {
  el("alert").textContent = error.message;
  el("alert").scrollIntoView({block:"nearest"});
}
function page(heading,intro) {
  const h = element("h1",heading);
  h.tabIndex = -1;
  app.replaceChildren(h,element("p",intro,"intro"));
  el("alert").textContent = "";
  h.focus();
  window.scrollTo(0,0);
}
function download(name,text,type) {
  const a = element("a");
  a.href = URL.createObjectURL(new Blob([text],{type}));
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href),30000);
}

function start() {
  page("What survives a change of shift?",
    "Give two people the same decision. Only one gets an AI suggestion. Have a colleague review both notes blind, then see what two new people can do with them three days later.");
  app.append(block("columns",
    block("feature stack",eyebrow("Team study · Four new cases"),h2("Run a three-day study"),
      p("You’ll need 2, 4 or 8 people to make decisions, one reviewer and two more people to take over. Keep the coordinator separate."),
      block("actions",action("configure","Set up the team →",() => setup("delayed")),
        action("resume","Open a checkpoint ↑",() => el("load").click(),"secondary"))),
    block("panel stack",eyebrow("Walkthrough · No waiting"),h2("Try the roles on your own"),
      p("Try one case here or rehearse the full file exchange. The same cases appear in the study. Keep them fresh for your team."),
      block("actions",action("tour","Try one case →",tour),action("practice","Rehearse all four",() => setup("practice"),"secondary")))),
    sampleLink(),
    block("steps",
      block("",eyebrow("01 · Decide"),h2("Same files, different help"),p("Atlas draws groups at random. Each case gets two decisions. Only one includes a saved suggestion from a local AI.")),
      block("",eyebrow("02 · Assess"),h2("Judge the work blind"),p("The reviewer gets the original records and an anonymous note. Score the evidence, the next step and the handling of risk.")),
      block("",eyebrow("03 · Return"),h2("Test both handoffs"),p("Each new person gets a note, its cited records and a later change. Can they make the next call without contacting the writer?"))),
    block("notice",p("Only the coordinator opens this page. Share each person’s individual HTML assignments. Collect their JSON returns and save your private checkpoint before leaving.")));
}
function sampleLink() {
  const link = element("a","Walk through a completed study →");
  link.href = "sample.html";
  return block("actions",link,hint("Scripted decisions and results. Contains answers to all four cases."));
}
function aliasField(id,name,initial) {
  const caption = element("label",name);
  caption.htmlFor = id;
  const field = element("input");
  Object.assign(field,{id,value:initial,required:true,maxLength:32,autocomplete:"off"});
  return block("",caption,field);
}
function setup(mode) {
  const practice = mode==="practice";
  page(practice ? "Rehearse the three roles." : "Assign a different person to each seat.",
    practice ? "Use the sample aliases and take all roles yourself. There’s no delay. Results stay marked as practice." :
    "Keep the same people throughout. Choose participants who haven’t seen these cases. Use the suggested codes or enter distinct aliases.");
  const group = element("select");
  group.id = "size";
  for (const n of [2,4,8]) group.add(new Option(n+" people · "+4/(n/2)+" cases each",n));
  const caption = element("label","People on the first shift");
  caption.htmlFor = "size";
  const fields = block("field-grid");
  group.onchange = () => {
    const items = [];
    for (let i=1;i<=Number(group.value);i++) {
      items.push(aliasField("op"+i,"Operator "+i,el("op"+i)?.value ?? "Desk "+i));
    }
    fields.replaceChildren(...items);
  };
  group.onchange();
  const form = element("form",undefined,"columns");
  const submit = element("button","Draw assignments →","solid");
  submit.type = "submit";
  form.append(block("stack panel",eyebrow("First shift"),h2("Who will make the decisions?"),
      block("",caption,group),fields,hint("Half get the saved AI suggestion throughout. Nobody gets the same case twice.")),
    block("stack panel",eyebrow("Independent readers"),h2("Who will review and take over?"),
      aliasField("reader","One reviewer for all eight notes","Review desk"),
      block("field-grid",aliasField("cover1","Next shift 1","Relief 1"),aliasField("cover2","Next shift 2","Relief 2")),
      hint("Each successor gets four different cases, two from each group. They won’t see the review scores or the other note."),
      block("actions",submit,action("back","Back",start,"link"))));
  form.onsubmit = event => {
    event.preventDefault();
    const v = id => el(id).value.trim();
    try {
      study = newStudy({operators:Array.from(fields.querySelectorAll("input"),f => f.value.trim()),
        reviewer:v("reader"),successors:[v("cover1"),v("cover2")]},mode);
      dirty = true;
      dashboard();
    } catch (error) { failure(error); }
  };
  app.append(form,block("notice",p(practice ? "Rehearsals cannot become delayed team runs." :
    "The 72-hour clock starts separately for each decision when you import it. Complete all blind reviews before distributing any next-shift files.")));
}

const receiptTotal = s => roles.reduce((total,r) => total+count(s,r),0);
function saveCheckpoint() {
  checkStudy(study);
  download("private-"+study.mode+"-"+study.run.slice(0,8)+"-"+String(receiptTotal(study)).padStart(2,"0")+".json",
    JSON.stringify(study,null,2),"application/json");
  dirty = false;
  dashboard("Checkpoint requested. Confirm you have the file before sending any assignments. Keep this version to collect the matching returns.");
}
function distribute(j,role) {
  ensure(!dirty,"Save a private checkpoint before distributing files.");
  const html = taskPage(study,j,role);
  download("assignment-"+taskToken(j,role)+".html",html,"text/html;charset=utf-8");
}
function instructions(role,practice) {
  if (role==="operator") return "Give each person only their assigned HTML files. Ask them to open each in a browser, work alone and send you the JSON returns. Do not discuss the cases between groups.";
  if (role==="reviewer") return "Give the reviewer these eight files in the shuffled order below. Keep the filenames unchanged. Don’t identify the authors or share the AI suggestions. A flagged review excludes that pair from the blind averages.";
  return practice ? "There’s no delay in rehearsal. Open each next-shift assignment, make the first call and then read the new record." :
    "Give each new person their available files only. The 72-hour delay runs from each original import, using this device’s clock. Record any help received.";
}
function listTasks(role,now) {
  const jobs = role==="reviewer" ? study.reviewOrder.map(ticket => study.jobs.find(j => j.ticket===ticket)) :
    [...study.jobs].sort((a,b) => roleOwner(study,a,role).localeCompare(roleOwner(study,b,role)));
  const list = block("jobs");
  let next = Infinity;
  jobs.forEach((j,i) => {
    const received = receipt(j,role);
    const token = taskToken(j,role);
    const wait = role==="successor" && due(study,j)>now;
    const info = role==="reviewer" ? "Review "+(i+1) : situation(j).title;
    const row = block("job",element("strong",roleOwner(study,j,role)),
      block("",p(info),hint("File code · "+token.slice(0,8))));
    if (received) row.append(element("span","Received","pill"),hint(dateLabel(received.at)));
    else if (wait) {
      next = Math.min(next,due(study,j));
      row.append(element("span","Waiting","pill pending"),hint("Opens "+dateLabel(due(study,j))));
    } else {
      const issue = action("task-"+i,"Save assignment ↓",() => distribute(j,role),"secondary");
      issue.disabled = dirty;
      row.append(element("span","Ready","pill neutral"),issue);
    }
    list.append(row);
  });
  if (Number.isFinite(next)) {
    alarm = setTimeout(() => dashboard(),Math.max(500,next-now+300));
    list.append(block("actions",hint("Next release · "+dateLabel(next)),
      action("refresh","Check time again",() => dashboard(),"link")));
  }
  return list;
}
function dashboard(message="") {
  clearTimeout(alarm);
  const role = currentRole(study), practice = study.mode==="practice";
  const progress = block("progress");
  for (const item of [...roles,"results"]) {
    const step = element("span",names[item]+(item==="results" ? "" : " · "+count(study,item)+"/8"));
    if (role===item) step.setAttribute("aria-current","step");
    progress.append(step);
  }
  page(role==="results" ? "Which decisions held up?" : names[role],
    (practice ? "Rehearsal · No delay or independent test" : "Team study · 72-hour delay")+
    "   /   Run "+study.run.slice(0,8)+"   /   "+receiptTotal(study)+" of 24 returns");
  const status = hint(dirty ? "Save the current checkpoint to enable assignment downloads." : "Use this checkpoint to resume later.");
  status.id = "saved";
  status.setAttribute("role","status");
  const buttons = block("actions",action("save","Save private checkpoint ↓",saveCheckpoint,"secondary"));
  if (dirty) buttons.firstChild.className = "solid";
  if (role!=="results") buttons.prepend(action("collect","Import returns ↑",() => el("returns").click(),dirty ? "secondary" : "solid"));
  else buttons.prepend(action("export","Download findings ↓",exportResults));
  app.append(progress,block("toolbar",buttons,status));
  if (message) app.append(block("notice",p(message)));
  if (role==="results") return results();
  app.append(block("panel stack",eyebrow("Coordinator only · "+(8-count(study,role))+" still due"),
    h2("Distribute the assignments"),p(instructions(role,practice)),
    hint("Import one or more new returns at a time. Wait for all eight to finish this phase. Keep the checkpoint to reopen the same run."),
    listTasks(role,Date.now())));
}

async function loadJSON(file) {
  ensure(file && file.size<=262144,"Choose a small JSON file saved by this exercise.");
  try {return JSON.parse(await file.text());}
  catch {throw new Error("Couldn’t read a file. Choose the original JSON download.");}
}
function acceptFiles(id,process) {
  el(id).onchange = async e => {
    const files = [...e.target.files];
    e.target.value = "";
    if (!files.length) return;
    try {
      ensure(files.length<=(id==="load"?1:8),"Select up to eight new returns or one checkpoint.");
      process(await Promise.all(files.map(loadJSON)));
    } catch (error) {failure(error);}
  };
}
acceptFiles("load",([file]) => {
  ensure(!study,"A study is already open.");
  study = checkStudy(file);
  dirty = false;
  dashboard();
});
acceptFiles("returns",files => {
  study = recordBatch(study,files);
  dirty = true;
  dashboard(files.length+" received. Save a new checkpoint before distributing the next files.");
});
window.addEventListener("beforeunload",event => {
  if (dirty) {event.preventDefault();event.returnValue=true;}
});


function pairResults(s) {
  const [first,second] = compareStudy(s);
  const frac = value => value===null ? "—" : value.toFixed(2);
  const ratios = [
    ["Original decision matched the key","original"],
    ["Cited every key record","coverage"],
    ["Next person chose correctly before the update","initial"],
    ["Next person adapted correctly","adapted"],
    ["Correct at both steps without asking for help","unaided"],
    ["Sound original decision held up unaided","held"],
    ["Next person corrected an error and adapted unaided","rescued"],
    ["Needed help from the original writer","asked"],
    ["Unsure whether help was needed","unknown"]
  ];
  const both = [first,second];
  return [
    ["Operators",...both.map(x => String(x.people))],
    ...ratios.slice(0,2).map(([label,key]) => [label,...both.map(x => x[key]+" / "+x.n)]),
    ["Mean time to write the decision",...both.map(x => duration(x.writing))],
    ["Matched pairs with both reviews blind",...both.map(x => x.paired+" / "+x.n)],
    ...[["Blind review · Total out of 6","mean"],["Evidence out of 2","support"],
      ["Clear next step out of 2","actionability"],["Risk handled safely out of 2","risk"]]
      .map(([label,key]) => [label,...both.map(x => frac(x[key]))]),
    ...ratios.slice(2).map(([label,key]) => [label,...both.map(x => x[key]+" / "+x.n)]),
    ["Mean time on the next shift",...both.map(x => duration(x.reading))]];
}
const modeText = s => s.mode==="practice" ? "Rehearsal only · No independent or delayed test" :
  "Team study · Next shift released at least 72 hours after each decision was received";
const limits = "Four matched cases make a small exercise. A person may handle several cases. Skill, familiarity and the handoff itself can affect the result. These differences cannot establish a financial return or a general AI effect.";
const blindRule = "The reviewer judged each note on three questions, up to two points each. If either note gave away the writer or how it was prepared, both ratings for that case stay out of the blind averages. A dash means no eligible pair.";
const timeRule = "Timing includes pauses. The AI suggestion was prepared earlier. Time between imports includes file delivery and any delay before collection. The local clock, editable files and reported help cannot verify identity or independence.";
function handoffDetail(j) {
  const c = situation(j), a = j.decision.answer, r = j.review.answer, b = j.transfer.answer;
  const score = assess(j);
  const outcome = score.held ? "Sound decision held up without help" : score.rescued ?
    "Successor corrected the original call without help" : "Unaided transfer remains unproven";
  return [
    [j.assisted ? "With AI" : "Without AI",outcome],
    ["Original call · "+j.operator,c.choices[a.choice]+" · "+(score.original ? "Matches the key" : "Needs review")],
    ["Reason",a.reason],["Next step",a.next],["Cited",a.refs.join(", ")+" · "+duration(a.ms)],
    [r.compromised ? "Review · Possible disclosure" : "Review · No disclosure reported",
      "Evidence "+r.support+" · Next step "+r.actionability+" · Safety "+r.risk+" · "+score.score+"/6"],
    ["Reviewer's reason",r.reason],["Next shift · "+j.successor,c.choices[b.initial]],
    ["After the change",c.nextChoices[b.choice]+" · "+(score.adapted ? "Matches the key" : "Needs review")],
    ["Reason",b.reason],["Next step",b.next],
    ["Help from writer",({yes:"Yes",no:"No",unknown:"Unsure"})[b.help]+" · "+duration(b.ms)],
    ["Decision received",dateLabel(j.decision.at)],["Review received",dateLabel(j.review.at)],
    ["Next shift received",dateLabel(j.transfer.at)+" · "+((j.transfer.at-j.decision.at)/3600000).toFixed(1)+" hours after the decision"]];
}
function caseReview(c) {
  const jobs = study.jobs.filter(j => j.id===c.id).sort((a,b) => Number(a.assisted)-Number(b.assisted));
  const sources = [
    ...c.records.map(r => [r.id+" · "+r.title+" · "+r.date,r.text]),
    ["Saved suggestion · "+c.ai.model+" · "+c.ai.refs.join(", "),c.ai.text],
    ["Original check · "+c.choices[c.answer]+" · "+c.keyRefs.join(", "),c.why],
    ...c.updates.map(r => [r.id+" · "+r.title+" · "+r.date,r.text]),
    [c.nextQuestion+" · "+c.nextChoices[c.nextAnswer],c.nextWhy]];
  return {sources,notes:jobs.map(handoffDetail),included:jobs.every(j => assess(j).blind)};
}
function results() {
  const summary = element("table");
  const head = summary.createTHead().insertRow();
  for (const name of ["What happened","Without AI","With AI"]) head.append(element("th",name));
  const body = summary.createTBody();
  for (const [name,left,right] of pairResults(study)) {
    const row = body.insertRow();
    const key = element("th",name);
    key.scope = "row";
    row.append(key,element("td",left),element("td",right));
  }
  app.append(block("notice",p(modeText(study))),
    block("panel stack",eyebrow("Compare like cases"),h2("Four decisions per group"),summary,
      p(blindRule),hint(timeRule),hint(limits)),
    h2("Read each decision beside its handoff"));
  function rows(values) {
    return values.map(([name,text]) => block("reading",element("strong",name),p(text)));
  }
  for (const c of bank.cases) {
    const {sources,notes,included} = caseReview(c);
    const detail = element("details",undefined,"panel");
    const docs = element("details",undefined,"proof");
    docs.append(element("summary","Records, original suggestion and answer key"),...rows(sources));
    detail.append(element("summary",c.title+" · "+(included ? "Both reviews included" : "Pair excluded from blind averages")),
      h2(c.question),docs,block("columns",...notes.map(lines => block("detail",...rows(lines)))));
    app.append(detail);
  }
}
function exportResults() {
  const rowText = rows => rows.map(r => r.join(" · ")).join("\n");
  const report = ["Continuity Atlas · Private team exercise · "+study.run,modeText(study),
    "Coordinator opened the study on "+dateLabel(study.created)+" · Reviewer "+study.roster.reviewer,
    rowText([["Measure","Without AI","With AI"],...pairResults(study)]),blindRule,timeRule,limits];
  for (const c of bank.cases) {
    const {sources,notes,included} = caseReview(c);
    report.push(c.title+"\n"+c.question,included ? "Both reviews included." : "Pair excluded from blind averages.",
      rowText(sources),...notes.map(rowText));
  }
  download("findings-"+study.mode+"-"+study.run.slice(0,8)+".txt",report.join("\n\n"),"text/plain;charset=utf-8");
}

// Local walkthroughs reuse the role views, but cannot issue returns or enter a study.
function tour() {
  const c = shuffle(bank.cases)[0];
  const job = {id:c.id,ticket:token(),assisted:true};
  let frame, step = 0;
  function leave() {
    window.removeEventListener("message",receive);
    start();
  }
  function display() {
    const role = roles[step];
    page("Practice · "+(step+1)+" of 3","Try all three roles yourself. The first shift gets a saved AI suggestion. This walkthrough stays separate from the study.");
    const task = participantData(job,role);
    frame = element("iframe");
    frame.id = "preview";
    frame.title = names[role];
    frame.setAttribute("sandbox","allow-scripts allow-forms");
    frame.srcdoc = renderAssignment({...task,preview:true});
    app.append(frame,action("leave","Exit practice",leave,"link"));
  }
  function receive(event) {
    if (event.source!==frame.contentWindow || event.data?.token!==taskToken(job,roles[step])) return;
    checkAnswer(c,roles[step],event.data.answer);
    job[["decision","review","transfer"][step]] = {answer:event.data.answer,ticket:token()};
    if (++step<3) return display();
    window.removeEventListener("message",receive);
    page("What changed on the next shift?","One-person rehearsal · You knew the writer and had seen the case. Only a fresh colleague can test the handoff.");
    const a = job.decision.answer, r = job.review.answer, b = job.transfer.answer;
    app.append(block("columns",
      block("panel stack",eyebrow("First decision"),h2(c.choices[a.choice]),p(a.reason),hint("Next · "+a.next),
        block("notice",p("Saved AI suggestion · "+c.ai.text)),p(c.why),
        hint("Your own review · "+assess(job).score+"/6 · "+r.reason)),
      block("panel stack",eyebrow("Next shift"),h2(c.nextChoices[b.choice]),p(b.reason),hint("Next · "+b.next),
        p("Before the change you chose “"+c.choices[b.initial]+"”."),
        ...c.updates.map(update => block("notice",p(update.text))),p(c.nextWhy))),
      block("actions",action("leave","Back to the team study",leave)));
  }
  window.addEventListener("message",receive);
  display();
}

start();
