"use strict";

// A human-authored key for these exact documents. No score is inferred from prose.
// AI annotations describe the saved excerpt only. The original is shown verbatim.
const checks = [
  {id:"timing", label:"Shuttle timing", question:"Can the group catch the booked shuttle after the viewing?",
   choices:{works:"Yes",miss:"No",unsure:"Unclear"}, answer:"miss", refs:["d01","d02"],
   why:"The last shuttle leaves at 21:40. Viewing ends at 22:05, then the walk takes 15 minutes.",
   ai:"Flagged the timing conflict."},
  {id:"diary", label:"Vehicle diary", question:"What does the diary establish about this booking?",
   choices:{confirmed:"Vehicle confirmed for our group",wrongDate:"Different date",tentative:"Same date, assignment unconfirmed",unsure:"Unclear"},
   answer:"tentative", refs:["d02","d05"], why:"Both records say 18 May. Assignment to this group and driver approval are still open.",
   ai:"Dismissed the diary as a different day or group. The date matches. The group is uncertain."},
  {id:"seats", label:"Capacity", question:"If this group gets that minibus for one trip, how many people still need a ride?",
   choices:{0:"0",6:"6",12:"12",18:"18",unsure:"Unclear"}, answer:"6", refs:["d02","d05"],
   why:"18 guests minus 12 seats leaves 6, even if the vehicle is released.",
   ai:"Suggested a minibus could resolve the gap. Gave no count for the remaining seats."},
  {id:"promise", label:"Guest commitment", question:"What can you tell the guests today?",
   choices:{promise:"Confirm the ride",hold:"Hold the promise and verify",cancel:"Cancel the viewing",unsure:"Unclear"},
   answer:"hold", refs:["d01","d02","d05"],
   why:"Until the desk confirms the full ride, hold the promise. Nothing here requires cancelling the viewing.",
   ai:"Suggested further checks. Made no explicit booking decision."}
];

const followUp = [
  {id:"initial",label:"Inherited call", question:"What was the earlier operator’s decision?", choices:checks[3].choices,
   answer:"hold",why:"The original records left transport for the full group unconfirmed."},
  {id:"booked",label:"Forwarded booking", question:"Before the breakdown, how many guest seats had bookings?",
   choices:{12:"12",18:"18",24:"24",unsure:"Unclear"},answer:"18",
   why:"The minibus had 12 seats. The van added 6 once. The forwarded message repeats the same booking."},
  {id:"gap",label:"After the breakdown", question:"How many guests still need a confirmed ride?",
   choices:checks[2].choices, answer:"6",why:"The van lost all six seats. The 12 minibus seats remained."},
  {id:"respond",label:"Next action",question:"What should the office do now?",
   choices:{ready:"Tell guests the ride is covered",cancel:"Cancel the viewing",replace:"Arrange the shortfall and confirm pickup details",unsure:"Wait for more information"},
   answer:"replace",why:"Transport needs to confirm the remaining ride and pickup arrangements before the desk promises coverage."}
];

const requiredSources = [...new Set(checks.flatMap(q => q.refs))];
function readScore(read) {
  return {
    correct:checks.filter(q => read[q.id] === q.answer).length,
    sources:requiredSources.filter(id => read.refs.includes(id)),
    promiseRisk:read.promise === "promise"
  };
}

function difference(q, first, second) {
  if (first[q.id] === second[q.id]) {
    return first[q.id] === q.answer ? "Caught before AI" : "Still needs review";
  }
  if (first[q.id] === q.answer) return "Lost on second read";
  return second[q.id] === q.answer ? "Corrected on second read" : "Changed, still open";
}

function continuity(packet, successor) {
  const sent = packet[packet.from];
  const carried = sent.promise === successor.initial;
  const adapted = followUp.slice(1).filter(q => successor[q.id] === q.answer).length;
  const held = checks.filter(q => packet.baseline[q.id] === q.answer && packet.assisted[q.id] === q.answer).length;
  const peer = successor.role === "colleague" &&
    successor.actor.trim().toLowerCase() !== sent.actor.trim().toLowerCase();
  return {carried,adapted,held,peer,
    independent:peer && carried && successor.initial === "hold" && adapted === 3 && successor.contacted === "no"};
}

// Model financial implications separately. Never convert a faster repeat or
// a hypothetical incident into savings. Positive and negative time are allowed.
function estimate({minutes, volume, rate, cost}) {
  if (![minutes,volume,rate,cost].every(Number.isFinite) || !Number.isSafeInteger(volume) ||
      volume < 0 || rate < 0 || cost < 0) return null;
  const hours = minutes * volume / 60;
  const capacity = hours * rate;
  const net = capacity - cost;
  const roi = cost > 0 ? 100 * net / cost : null;
  return [hours,capacity,net,roi ?? 0].every(Number.isFinite) ? {hours,capacity,net,roi} : null;
}

function exact(obj, names) {
  return obj && typeof obj === "object" && !Array.isArray(obj) &&
    Object.keys(obj).length === names.length && names.every(name => Object.hasOwn(obj,name));
}
function typed(value, max = 800) {
  return typeof value === "string" && value.length <= max && Boolean(value.trim());
}
function timed(ms) {
  return Number.isSafeInteger(ms) && ms >= 0;
}
function answered(entry, questions) {
  return questions.every(q => typeof entry[q.id] === "string" && Object.hasOwn(q.choices,entry[q.id]));
}
function validRead(read, aided) {
  return exact(read,["actor","reason","next","refs","ms",...checks.map(q => q.id),...(aided ? ["influence"] : [])]) &&
    answered(read,checks) && timed(read.ms) && typed(read.actor,80) && typed(read.reason) && typed(read.next) &&
    (!aided || typed(read.influence)) && Array.isArray(read.refs) &&
    read.refs.every(id => scenario.documents.some(doc => doc.id === id)) &&
    new Set(read.refs).size === read.refs.length;
}
function validateHandoff(packet) {
  return Boolean(exact(packet,["edition","from","baseline","assisted"]) && packet.edition === scenario.edition &&
    ["baseline","assisted"].includes(packet.from) && validRead(packet.baseline,false) && validRead(packet.assisted,true) &&
    packet.baseline.actor === packet.assisted.actor);
}
function validSuccessor(s) {
  return exact(s,["actor","reason","next","ms","role","contacted",...followUp.map(q => q.id)]) &&
    answered(s,followUp) && typed(s.actor,80) && typed(s.reason) && typed(s.next) && timed(s.ms) &&
    ["rehearsal","colleague"].includes(s.role) && ["yes","no","unsure"].includes(s.contacted);
}

const moneyFields = {minutes:"Minutes saved per case",volume:"Cases per month",rate:"Hourly value (USD)",cost:"Monthly cost (USD)"};
function validResults(data) {
  return Boolean(exact(data,["handoff","successor","alternate","assumptions"]) &&
    validateHandoff(data.handoff) && validSuccessor(data.successor) && (data.alternate === null || validSuccessor(data.alternate)) &&
    (data.assumptions === null || (exact(data.assumptions,Object.keys(moneyFields)) && estimate(data.assumptions))));
}

function sameRead(a,b) {
  return Object.keys(a).every(key => key === "refs" ?
    a.refs.length === b.refs.length && a.refs.every((id,index) => id === b.refs[index]) :
    a[key] === b[key]);
}
// Compare only opposite handoffs from the same pair of recorded readings.
// Each imported file contributes its own primary successor, never its comparison.
function matchesOther(original,data) {
  return validResults(data) && data.handoff.from !== original.from &&
    ["baseline","assisted"].every(key => sameRead(original[key],data.handoff[key]));
}
