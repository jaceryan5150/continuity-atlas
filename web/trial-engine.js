"use strict";
// All assignments and results stay with the coordinator. Only taskFor() leaves this page.
const threeDays = 72 * 60 * 60 * 1000;
const roles = ["operator","reviewer","successor"];
const tokenOK = value => typeof value === "string" && /^[a-f0-9]{32}$/.test(value);
function ensure(test,message) {
  if (!test) throw new Error(message);
}
function hasFields(obj,keys) {
  return obj && typeof obj === "object" && !Array.isArray(obj) &&
    Object.keys(obj).length === keys.length && keys.every(key => Object.hasOwn(obj,key));
}
function token() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)),v => v.toString(16).padStart(2,"0")).join("");
}
function shuffle(values) {
  const result = [...values];
  for (let n=result.length; n>1; n--) {
    let draw;
    do { draw = crypto.getRandomValues(new Uint32Array(1))[0]; }
    while (draw >= Math.floor(2**32 / n) * n);
    const i = draw % n;
    [result[n-1],result[i]] = [result[i],result[n-1]];
  }
  return result;
}
const words = (s,max=600) => typeof s === "string" && s.trim().length && s.length <= max;
const indexOfChoice = (i,choices) => Number.isInteger(i) && i>=0 && i<choices.length;
function checkRoster(roster) {
  ensure(hasFields(roster,["operators","reviewer","successors"]) &&
    Array.isArray(roster.operators) && [2,4,8].includes(roster.operators.length) &&
    Array.isArray(roster.successors) && roster.successors.length === 2,"Check the number of people in each role.");
  const names = [...roster.operators,roster.reviewer,...roster.successors];
  ensure(names.every(alias => words(alias,32)) &&
    new Set(names.map(alias => alias.trim().normalize("NFKC").toLowerCase())).size === names.length,
    "Give every person a different alias. Nobody can take two roles.");
}

function newStudy(roster,mode,now=Date.now()) {
  checkRoster(roster);
  const operators = shuffle(roster.operators);
  const half = operators.length / 2;
  const firstReaders = shuffle([0,0,1,1]);
  const jobs = [];
  // Randomize people once. Both arms see every case. A successor never sees its twin.
  for (const assisted of [false,true]) {
    shuffle(bank.cases).forEach((c,i) => {
      const side = firstReaders[bank.cases.indexOf(c)];
      jobs.push({id:c.id,assisted,operator:operators[(assisted ? half : 0) + i%half],
        successor:roster.successors[assisted ? 1-side : side],ticket:token(),
        decision:null,review:null,transfer:null});
    });
  }
  const study = {edition:bank.edition,run:token(),mode,created:now,roster,jobs:shuffle(jobs),
    reviewOrder:shuffle(jobs.map(j => j.ticket))};
  checkStudy(study,now);
  return study;
}
function situation(job) {
  return bank.cases.find(c => c.id === job.id);
}
function due(study,job) {
  return job.decision.at + (study.mode === "delayed" ? threeDays : 0);
}
function currentRole(study) {
  if (study.jobs.some(j => !j.decision)) return "operator";
  if (study.jobs.some(j => !j.review)) return "reviewer";
  if (study.jobs.some(j => !j.transfer)) return "successor";
  return "results";
}
function taskToken(job,role) {
  if (role === "operator") return job.ticket;
  if (role === "reviewer") return job.decision?.ticket;
  if (role === "successor") return job.review?.ticket;
}
function receipt(job,role) {
  return job[{operator:"decision",reviewer:"review",successor:"transfer"}[role]];
}
function roleOwner(study,job,role) {
  return role === "reviewer" ? study.roster.reviewer : job[role];
}
function ensureAvailable(study,job,role,now) {
  ensure(study.jobs.includes(job) && roles.includes(role) && role === currentRole(study) && !receipt(job,role),
    "That assignment has closed or belongs to another phase.");
  if (role === "successor") ensure(now >= due(study,job),"The three-day delay has not elapsed.");
}
function taskFor(study,job,role,now=Date.now()) {
  ensureAvailable(study,job,role,now);
  return participantData(job,role);
}
function participantData(job,role) {
  const c = situation(job);
  const task = {token:taskToken(job,role),role,title:c.title,question:c.question,records:c.records,choices:c.choices};
  if (role === "operator") {
    if (job.assisted) task.ai = c.ai;
  } else {
    const {choice,reason,next,refs} = job.decision.answer;
    task.note = {choice,reason,next,refs};
    if (role === "successor") {
      task.records = c.records.filter(r => refs.includes(r.id));
      task.updates = c.updates;
      task.nextQuestion = c.nextQuestion;
      task.nextChoices = c.nextChoices;
    }
  }
  return task;
}

function checkAnswer(c,role,a) {
  const fields = {operator:["choice","reason","next","refs","ms"],
    reviewer:["support","actionability","risk","reason","compromised"],
    successor:["initial","choice","reason","next","help","ms"]};
  ensure(hasFields(a,fields[role]) && words(a.reason),"Incomplete answer or unexpected fields.");
  if (role === "reviewer") {
    ensure(typeof a.compromised === "boolean" && [a.support,a.actionability,a.risk].every(n => [0,1,2].includes(n)),
      "Review ratings must be whole numbers from zero through two.");
    return;
  }
  ensure(words(a.next) && Number.isSafeInteger(a.ms) && a.ms>=0,"Check the next step and elapsed time.");
  if (role === "operator") {
    const clue = /\b(?:ai|a\.i|artificial\s+intelligence|chatgpt|gpt|claude|copilot|gemini|qwen\d*|llm)\b/i;
    ensure(!clue.test(a.reason) && !clue.test(a.next),"The note names a tool. Ask for an anonymous return.");
    ensure(indexOfChoice(a.choice,c.choices) && Array.isArray(a.refs) && a.refs.length &&
      new Set(a.refs).size === a.refs.length && a.refs.every(id => c.records.some(r => r.id === id)),
      "Check the choice and the cited opening records.");
  } else {
    ensure(indexOfChoice(a.initial,c.choices) && indexOfChoice(a.choice,c.nextChoices) &&
      ["yes","no","unknown"].includes(a.help),"Check both decisions and whether help was needed.");
  }
}
function checkStudy(s,now=Date.now()) {
  const validDate = at => Number.isSafeInteger(at) && at>0 && at<=now;
  ensure(hasFields(s,["edition","run","mode","created","roster","jobs","reviewOrder"]) &&
    s.edition === bank.edition && tokenOK(s.run) && ["delayed","practice"].includes(s.mode) &&
    validDate(s.created) && Array.isArray(s.jobs) && s.jobs.length===8 &&
    Array.isArray(s.reviewOrder) && new Set(s.reviewOrder).size===8 && s.reviewOrder.length===8,
    "Choose a complete coordinator checkpoint from this edition. Check the local date and time.");
  checkRoster(s.roster);
  const seen = new Set([s.run]);
  const unique = key => {
    ensure(tokenOK(key) && !seen.has(key),"Invalid or repeated assignment code.");
    seen.add(key);
  };
  for (const j of s.jobs) {
    ensure(hasFields(j,["id","assisted","operator","successor","ticket","decision","review","transfer"]) &&
      situation(j) && typeof j.assisted==="boolean" && s.roster.operators.includes(j.operator) &&
      s.roster.successors.includes(j.successor) && s.reviewOrder.includes(j.ticket),"Invalid assignment.");
    unique(j.ticket);
  }
  for (const c of bank.cases) {
    const twins = s.jobs.filter(j => j.id===c.id);
    ensure(twins.length===2 && twins[0].assisted!==twins[1].assisted && twins[0].successor!==twins[1].successor,
      "Each case needs both groups and two different successors.");
  }
  for (const person of s.roster.operators) {
    const assigned = s.jobs.filter(j => j.operator===person);
    ensure(assigned.length === 8/s.roster.operators.length && new Set(assigned.map(j => j.assisted)).size===1,
      "Operators must have equal workloads and stay in one group.");
  }
  for (const person of s.roster.successors) {
    ensure(s.jobs.filter(j => j.successor===person && j.assisted).length===2,"Unbalanced handoffs.");
  }
  let earliest = s.created;
  for (const role of roles) {
    let latest = earliest, complete = true;
    for (const j of s.jobs) {
      const saved = receipt(j,role);
      if (saved === null) {complete=false;continue;}
      ensure(hasFields(saved,role==="successor" ? ["answer","at"] : ["answer","at","ticket"]) &&
        validDate(saved.at) && saved.at>=earliest,"Assignments are out of sequence or dated in the future.");
      if (role==="successor") ensure(saved.at>=due(s,j),"Handoff predates its release.");
      else unique(saved.ticket);
      checkAnswer(situation(j),role,saved.answer);
      latest = Math.max(latest,saved.at);
    }
    earliest = complete ? latest : Infinity;
  }
  return s;
}

// Validate the whole batch on a copy so failed imports never consume a valid return.
function recordBatch(study,packets,now=Date.now()) {
  const s = JSON.parse(JSON.stringify(study));
  checkStudy(s,now);
  const role = currentRole(s);
  ensure(roles.includes(role) && packets.length && packets.length<=8,"Choose returns for the current phase.");
  for (const p of packets) {
    ensure(hasFields(p,["token","answer"]) && tokenOK(p.token),"Choose only assignment returns for this phase.");
    const j = s.jobs.find(job => taskToken(job,role)===p.token);
    ensure(j && !receipt(j,role),"A return is duplicated, from another run or for a different phase.");
    ensureAvailable(s,j,role,now);
    checkAnswer(situation(j),role,p.answer);
    const saved = {answer:p.answer,at:now};
    if (role!=="successor") saved.ticket=token();
    if (role==="operator") j.decision=saved;
    if (role==="reviewer") j.review=saved;
    if (role==="successor") j.transfer=saved;
  }
  return checkStudy(s,now);
}

function taskPage(study,job,role,now=Date.now()) {
  return renderAssignment(taskFor(study,job,role,now));
}
function renderAssignment(task) {
  const safe = JSON.stringify(task).replaceAll("<","\\u003c");
  return bank.template.replace("/* TASK */",() => safe);
}

function assess(j) {
  const c = situation(j), a = j.decision.answer, r = j.review.answer, b = j.transfer.answer;
  const original = a.choice === c.answer;
  const initial = b.initial === c.answer;
  const adapted = b.choice === c.nextAnswer;
  const unaided = initial && adapted && b.help==="no";
  return {original,initial,adapted,unaided,held:original && unaided,rescued:!original && unaided,
    coverage:c.keyRefs.every(ref => a.refs.includes(ref)),blind:!r.compromised,
    score:r.support+r.actionability+r.risk,asked:b.help==="yes",unknown:b.help==="unknown"};
}
function compareStudy(s) {
  ensure(currentRole(s)==="results","Collect all three phases before revealing any outcomes.");
  const eligible = bank.cases.filter(c => s.jobs.filter(j => j.id===c.id).every(j => assess(j).blind));
  return [false,true].map(arm => {
    const jobs = s.jobs.filter(j => j.assisted===arm);
    const reviewed = jobs.filter(j => eligible.includes(situation(j)));
    const counts = {};
    for (const name of ["original","coverage","initial","adapted","unaided","held","rescued","asked","unknown"]) {
      counts[name] = jobs.filter(j => assess(j)[name]).length;
    }
    const mean = (items,get) => items.length ? items.reduce((acc,x) => acc+get(x),0)/items.length : null;
    return {...counts,arm,n:jobs.length,people:new Set(jobs.map(j => j.operator)).size,
      paired:reviewed.length,mean:mean(reviewed,j => assess(j).score),
      support:mean(reviewed,j => j.review.answer.support),
      actionability:mean(reviewed,j => j.review.answer.actionability),
      risk:mean(reviewed,j => j.review.answer.risk),
      writing:mean(jobs,j => j.decision.answer.ms),reading:mean(jobs,j => j.transfer.answer.ms)};
  });
}
