const get = id => document.getElementById(id);
const bank = JSON.parse(get("sample-data").textContent);
const view = get("view");

// No fabricated tickets, names, clocks or study checkpoint. Feed the fictional
// answers through the same validation and comparison functions as team runs.
function exampleStudy() {
  const jobs = bank.script.map(row => {
    const c = situation(row);
    checkAnswer(c,"operator",row.decision);
    checkAnswer(c,"reviewer",row.review);
    checkAnswer(c,"successor",row.transfer);
    return {id:c.id,assisted:row.assisted,operator:row.assisted ? "B" : "A",highlight:row.highlight,
      decision:{answer:row.decision},review:{answer:row.review},transfer:{answer:row.transfer}};
  });
  ensure(jobs.length===8 && bank.cases.every(c => [false,true].every(arm =>
    jobs.filter(j => j.id===c.id && j.assisted===arm).length===1)),"Check the study pairs.");
  return {mode:"scripted",jobs};
}
const sample = exampleStudy();
const [without,withAI] = compareStudy(sample);
const minutes = ms => ms / 60000;
const firstGain = minutes(without.writing-withAI.writing);
const laterCost = minutes(withAI.reading-without.reading);
const saved = firstGain-laterCost;
const offices = {
  mail:["Mailing","The right order for the wrong reason"],
  invoice:["Invoice","Which bill should accounts pay?"],
  rota:["Schedule","A colleague catches an impossible drive"],
  pickup:["Collection","When is it safe to release an order?"]
};
let active = "mail";
function node(tag,text,style) {
  const el = document.createElement(tag);
  if (style) el.className = style;
  if (text !== undefined) el.textContent = text;
  return el;
}
function box(style,...children) {
  const n = node("div",undefined,style);
  n.append(...children);
  return n;
}
const p = text => node("p",text);
const h2 = text => node("h2",text);
const hint = text => node("p",text,"hint");
const cap = text => node("p",text,"kicker");
const strong = text => node("strong",text);
function button(id,name,fn,style="solid") {
  const n = node("button",name,style);
  n.id = id;
  n.type = "button";
  n.onclick = fn;
  return n;
}
function disclose(name,...items) {
  const d = node("details");
  d.append(node("summary",name),...items);
  return d;
}
function show(id,heading,intro) {
  for (const b of get("nav").children) {
    if (id===b.id) b.setAttribute("aria-current","step");
    else b.removeAttribute("aria-current");
  }
  const h = node("h1",heading);
  h.tabIndex = -1;
  view.replaceChildren(box("heading",h,node("p",intro,"intro")));
  h.focus({preventScroll:true});
  window.scrollTo(0,0);
}
const armName = j => j.assisted ? "With AI" : "Without AI";
function timeBar(group) {
  const first = minutes(group.writing), later = minutes(group.reading);
  const width = Math.max(...[without,withAI].map(g => minutes(g.writing+g.reading)));
  const bar = box("track");
  for (const [n,style] of [[first,"first"],[later,"later"]]) {
    const part = node("span",n+" min",style);
    part.style.width = 100*n/width+"%";
    bar.append(part);
  }
  bar.setAttribute("aria-label",first+" minutes for the first decision and "+later+" for the next shift");
  bar.setAttribute("role","img");
  return box("time-row",strong(group.arm ? "With AI" : "Without AI"),bar,strong((first+later)+" min"));
}
function summaryRow(metric,description,format) {
  const row = node("tr");
  const heading = node("th");
  heading.scope = "row";
  heading.append(strong(metric),hint(description));
  row.append(heading,node("td",format(without)),node("td",format(withAI)));
  return row;
}
function overview() {
  show("overview","Where did the three minutes go?",
    "Two fictional writers handled the same four cases. One saw a saved AI suggestion. Three days later, colleagues took over. All decisions, scores and times below are scripted.");
  const table = node("table");
  table.id = "scores";
  const headings = table.createTHead().insertRow();
  for (const t of ["What the team checked","Without AI","With AI"]) headings.append(node("th",t));
  const count = field => group => group[field]+" / "+group.n;
  const score = field => group => group[field].toFixed(2)+" / 2";
  const primary = [
    summaryRow("Original decision","The action matched the records.",count("original")),
    summaryRow("Blind review","Mean score for "+without.paired+" eligible pairs. Higher is better.",g => g.mean.toFixed(2)+" / 6"),
    summaryRow("Held up without help","A sound decision carried through the update.",count("held")),
    summaryRow("Corrected on the next shift","A colleague fixed an earlier error unaided.",count("rescued")),
    summaryRow("Needed the writer","The next person asked for help.",count("asked"))];
  table.createTBody().append(...primary);
  const more = node("table");
  more.createTHead().append(headings.cloneNode(true));
  more.createTBody().append(
    summaryRow("Evidence","Did the records support the note?",score("support")),
    summaryRow("Next step","Could a colleague act on it?",score("actionability")),
    summaryRow("Risk","Did the writer handle uncertainty safely?",score("risk")),
    summaryRow("Key records","Every key source was cited.",count("coverage")),
    summaryRow("Before the change","The successor’s first call was correct.",count("initial")),
    summaryRow("After the change","The successor responded correctly, including with help.",count("adapted")));
  view.append(
    box("chart",
      box("bars",cap("Average staff time per case"),
        box("legend",node("span","First decision","swatch"),node("span","Next shift","swatch second")),
        timeBar(without),timeBar(withAI)),
      box("takeaway",cap("Across both shifts"),node("strong",saved+" min saved per case"),
        p("The first shift saved "+firstGain+" minutes with AI. The next person needed "+laterCost+" extra minutes."))),
    box("split",
      box("panel",h2("What held up?"),table,
        disclose("Break down the review and handoff",more,
          hint("The reviewer recognized the wording of one collection note. Both collection scores are excluded from the blind averages. All four pairs still count for the other measures."))),
      box("panel story",cap("One order · Two explanations"),h2("Both ordered one pack. Only one counted households."),
        p("One note repeated a mix-up in the AI suggestion. The order happened to be right, but the next person had to call back."),
        button("trace","Follow the mailing decision →",() => showCase("mail")),
        box("divider",cap("What would it be worth?"),p("Try the one-minute difference against the cost of tools and the time it takes to check the work."),
          button("model","Test the return →",finance,"link")))),
    hint("This example illustrates how to evaluate a workflow. Four scripted cases cannot establish the effect of AI on a real team."));
}

function notePanel(j,c,eligible) {
  const a = j.decision.answer, r = j.review.answer, t = j.transfer.answer, result = assess(j);
  const label = result.held ? "Held up without help" : result.rescued ? "Corrected without help" :
    result.asked ? "Needed the writer" : "Unresolved";
  return box("panel note",
    box("line",h2(armName(j)),node("strong",label,"pill"+(result.held ? "" : " caution"))),
    p(j.highlight),hint("Both shifts · "+minutes(a.ms+t.ms)+" minutes total"),
    box("divider",cap("First shift · "+minutes(a.ms)+" min"),
      strong(c.choices[a.choice]),p(a.reason),hint("Next step · "+a.next),
      hint("Cited "+a.refs.join(", ")+" · "+(result.original ? "Action matched the key" : "Action needs correction"))),
    box("divider",cap("Review · "+result.score+"/6"+(eligible ? "" : " · Excluded")),p(r.reason),
      hint("Evidence "+r.support+"/2 · Next step "+r.actionability+"/2 · Safety "+r.risk+"/2")),
    box("divider",cap("Three days later · "+minutes(t.ms)+" min"),
      hint("Before the update · "+c.choices[t.initial]),
      strong("After the update · "+c.nextChoices[t.choice]),p(t.reason),
      hint("Next step · "+t.next),hint("Needed the writer · "+({yes:"Yes",no:"No",unknown:"Unsure"})[t.help])));
}
function record(r) {
  return box("record",strong(r.id+" · "+r.title),node("small",r.date),p(r.text));
}
function showCase(id) {
  active = id;
  const c = bank.cases.find(c => c.id===id);
  const jobs = sample.jobs.filter(j => j.id===id).sort((a,b) => Number(a.assisted)-Number(b.assisted));
  const eligible = jobs.every(j => assess(j).blind);
  const index = bank.cases.indexOf(c);
  show("cases",offices[id][1],c.title+" · "+c.question);
  const choices = box("selector");
  for (const item of bank.cases) {
    const pick = button("case-"+item.id,offices[item.id][0],() => showCase(item.id),"secondary");
    pick.setAttribute("aria-pressed",String(item===c));
    choices.append(pick);
  }
  const evidence = disclose("Read the four opening records",...c.records.map(record));
  evidence.id = "sources";
  view.append(choices,box("proof-grid",
    box("context",cap("Saved AI suggestion · Original wording"),p(c.ai.text),hint(c.ai.model+" · Cited "+c.ai.refs.join(", ")),
      evidence),
    box("context",cap("What the records establish"),p(c.why),hint("Key records · "+c.keyRefs.join(", ")),hint("Next question · "+c.nextQuestion))),
    box("change",strong("Three days later"),...c.updates.map(r => box("",p(r.text),hint(r.title+" · "+r.date)))),
    ...(eligible ? [] : [box("warning",p("The reviewer recognized one writer. Both scores are shown here and excluded from the blind averages."))]),
    box("pair",...jobs.map(j => notePanel(j,c,eligible))),
    box("resolution",strong(c.nextQuestion),p(c.nextWhy)),
    box("actions",button("back","← Results",overview,"link"),
      ...(index<bank.cases.length-1 ? [button("next-case","Next case · "+offices[bank.cases[index+1].id][0]+" →",
        () => showCase(bank.cases[index+1].id),"secondary")] : []),
      button("costs","Test the return →",finance)));
}


const defaults = {volume:240,rate:36,cost:90,seconds:0};
const inputs = {...defaults};
const money = new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",maximumFractionDigits:2,minimumFractionDigits:0});
const decimal = n => n.toLocaleString("en-US",{maximumFractionDigits:2});
function finance() {
  show("value","What would one minute be worth?",
    "These are illustrative costs. Use the sample time difference or add extra checking time. The decisions and ratings stay the same.");
  const controls = box("panel inputs",cap("Change the assumptions"),h2("Your monthly workload"));
  const output = box("model");
  output.id = "estimate";
  output.setAttribute("aria-live","polite");
  const fields = {volume:"Cases per month",rate:"Value of a staff hour (USD)",cost:"Monthly tools and support (USD)",seconds:"Extra checking per assisted case (seconds)"};
  for (const [id,text] of Object.entries(fields)) {
    const label = node("label",text);
    label.htmlFor = id;
    const input = node("input");
    Object.assign(input,{type:"number",id,min:"0",step:id==="volume" ? "1" : "any",value:inputs[id]});
    input.oninput = update;
    controls.append(label,input);
  }
  function apply(values) {
    for (const [id,v] of Object.entries(values)) get(id).value = v;
    update();
  }
  controls.append(box("actions",button("verify","Try 30 seconds",()=>apply({seconds:30}),"secondary"),
    button("reset","Reset example",()=>apply(defaults),"link")),
    hint("Include rollout and training in monthly costs. Count only extra checking time beyond the two shifts. The scripted times omit the reviewer and model generation."));
  function line(label,amount) {return box("ledger",p(label),strong(amount));}
  function update() {
    for (const id of Object.keys(fields)) inputs[id] = get(id).value;
    const {volume,rate,cost,seconds} = Object.fromEntries(Object.keys(fields).map(id => [id,get(id).valueAsNumber]));
    const netSeconds = saved*60-seconds;
    const calc = m => estimate({minutes:m,volume,rate,cost:0});
    const result = estimate({minutes:netSeconds/60,volume,rate,cost});
    const writing = calc(firstGain), transfer = calc(-laterCost), review = calc(-seconds/60);
    if (!result || !writing || !transfer || !review || !(seconds>=0)) {
      output.replaceChildren(p("Fill in all four fields. Use a whole number of cases and nonnegative values."));
      return;
    }
    const threshold = cost/rate/volume*3600;
    const explanation = cost===0 ? "There is no monthly cost to recover. Percentage ROI is undefined." :
      rate===0 || volume===0 ? "With no cases or no hourly value, staff time cannot cover this cost." :
      Number.isFinite(threshold) ? "To cover costs, save "+decimal(threshold)+" seconds per case after all checks." :
      "Use a smaller cost or a larger workload to see the break-even point.";
    output.replaceChildren(cap("Modeled monthly return"),
      node("strong",money.format(result.net)+" net","total"),
      p((result.roi===null ? "ROI undefined" : decimal(result.roi)+"% ROI")+" · "+decimal(Math.abs(result.hours))+" staff hours "+(result.hours<0 ? "added" : "freed")+" · "+decimal(Math.abs(netSeconds))+" seconds "+(netSeconds<0 ? "added" : "saved")+" per case"),
      line("First shift · "+firstGain+" min saved",money.format(writing.capacity)),
      line("Next shift · "+laterCost+" min added",money.format(transfer.capacity || 0)),
      line("Extra checks",money.format(review.capacity || 0)),
      line("Value of staff time",money.format(result.capacity || 0)),
      line("Tools and support",money.format(-cost || 0)),p(explanation));
  }
  view.append(box("pair",controls,output),
    box("context",h2("What a dollar figure leaves out"),
      p("Freeing up an hour creates capacity. Payroll can stay the same. A colleague’s correction might prevent a double payment or a missed appointment, but this example gives those possibilities no dollar value."),
      disclose("See the calculation",p("Hours = (first-shift minutes saved − extra next-shift minutes − extra check seconds ÷ 60) × monthly cases ÷ 60."),
        p("Net value = hours × hourly value − monthly cost. Percentage ROI = net value ÷ monthly cost × 100."))),
    box("actions",button("review","← Read the handoffs",()=>showCase(active),"secondary"),
      button("restart","Back to the results",overview,"link")));
  update();
}
get("overview").onclick = overview;
get("cases").onclick = () => showCase(active);
get("value").onclick = finance;
overview();
