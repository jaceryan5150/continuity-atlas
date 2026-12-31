"use strict";
const el = selector => document.querySelector(selector);
const {at, items} = JSON.parse(el("#morning").textContent);
const masks = items.map(() => 0);
const notes = items.map(() => "");
let current = 0;
function node(tag, text, style = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  element.className = style;
  return element;
}
function dateLabel(at) {
  const options = {timeZone:"UTC", year:"numeric", month:"short", day:"numeric"};
  if (at.includes("T")) Object.assign(options, {hour:"2-digit", minute:"2-digit"});
  return new Intl.DateTimeFormat("en-GB", options).format(new Date(at));
}
function citation(r) {
  return [r.id, dateLabel(r.at), r.source].join(" · ");
}
function displayRecords(selector, records) {
  const rows = records.map(record => {
    const box = node("div", "", "record");
    box.append(node("small", citation(record)), node("p", record.text));
    return box;
  });
  el(selector).replaceChildren(...rows);
}
function opened(index) {
  return items[index].options.filter((option, bit) => masks[index] & (1 << bit));
}
function chosenRecords(index) {
  return opened(index).flatMap(option => option.records).sort((a,b) => a.at.localeCompare(b.at));
}
function progress() {
  const seen = masks.filter(Boolean).length;
  el("#progress").textContent = seen + " of " + items.length + " explored";
  for (const [i, button] of [...el("#topics").children].entries()) {
    button.setAttribute("aria-current", String(current === i));
    button.dataset.tried = String(Boolean(masks[i]));
    button.querySelector("small").textContent = masks[i] ? items[i].results[masks[i]].label : items[i].brief;
  }
}
function results() {
  const mask = masks[current];
  const item = items[current];
  for (const [bit, button] of [...el("#options").children].entries()) {
    const active = Boolean(mask & (1 << bit));
    button.setAttribute("aria-pressed", String(active));
    button.querySelector("small").textContent = active ? "Included below · Select to remove" : item.options[bit].hint;
  }
  const result = item.results[mask];
  el("#result").hidden = !mask;
  displayRecords("#more", chosenRecords(current));
  el("#label").textContent = result.label;
  el("#finding").textContent = result.finding;
  el("#next").textContent = result.next;
  progress();
}
function show(index, focus = true) {
  current = index;
  const item = items[index];
  el("#topic").textContent = item.title + " · Question " + (index + 1) + " of " + items.length;
  for (const id of ["question","caught","why","proof"]) el("#"+id).textContent = item[id];
  el("#owner").textContent = "Suggested contact · " + item.owner;
  el("#initial").open = false;
  el("#original").textContent = "Read the " + item.records.length + " original records";
  displayRecords("#records", item.records);
  el("#options").replaceChildren(...item.options.map((option, bit) => {
    const button = node("button", "");
    button.append(node("strong", option.label), node("small", option.hint));
    button.setAttribute("aria-controls", "result");
    button.onclick = () => {
      masks[current] ^= 1 << bit;
      results();
      el("#news").textContent = masks[current] ? el("#label").textContent + ". " + el("#finding").textContent
        : "Back to the original records.";
      if (masks[current]) el("#result").scrollIntoView({block:"nearest"});
    };
    return button;
  }));
  el("#opinion").open = Boolean(notes[current]);
  el("#note").value = notes[current];
  el("#next-question").textContent = index + 1 < items.length ? "Next question →" : "Back to the first question ↑";
  results();
  if (focus) {
    el("#question").focus({preventScroll:true});
    el("article").scrollIntoView({block:"nearest"});
    if (el("article").getBoundingClientRect().top < 0) el("article").scrollIntoView({block:"start"});
  }
}
function shiftNotes() {
  const lines = ["Continuity Atlas · Morning review · Fictional exercise", dateLabel(at) + " UTC",
    "Only the sample checks shown when this file was downloaded are included. These are sample records and proposed steps. Nothing has been authorized."];
  for (const [i,item] of items.entries()) {
    const result = item.results[masks[i]];
    lines.push("", "— " + item.question, item.caught, item.why);
    for (const row of item.records) lines.push(citation(row), row.text);
    lines.push("Suggested owner · " + item.owner, "How to verify · " + item.proof);
    if (masks[i]) {
      lines.push("Checks shown · " + opened(i).map(option => option.label).join(" / "));
      for (const row of chosenRecords(i)) lines.push(citation(row), row.text);
    } else {
      lines.push("No follow-up viewed.");
    }
    lines.push(result.label + " · " + result.finding, "Suggested next step · " + result.next);
    if (notes[i].trim()) lines.push("Participant’s view (unverified)", notes[i].trim(), "End of participant’s view");
  }
  return lines.join("\n") + "\n";
}
el("#date").textContent = "Aster Vale Observatory · " + dateLabel(at) + " UTC";
for (const [index,item] of items.entries()) {
  const button = node("button", "");
  button.append(node("b", String(index+1).padStart(2,"0")), node("span", item.title), node("small",""));
  button.onclick = () => show(index);
  el("#topics").append(button);
}
el("#rewind").onclick = () => {
  masks[current] = 0;
  results();
  el("#options button").focus();
  el("#news").textContent = "Back to the original records. Your notes are unchanged.";
};
el("#note").oninput = event => { notes[current] = event.target.value; };
el("#next-question").onclick = () => show((current+1)%items.length);
el("#download").onclick = () => {
  const file = node("a","");
  file.href = URL.createObjectURL(new Blob([shiftNotes()], {type:"text/plain;charset=utf-8"}));
  file.download = "morning-review-" + at.slice(0,10) + ".txt";
  file.click();
  setTimeout(() => URL.revokeObjectURL(file.href), 5000);
  el("#save-status").textContent = "Look in Downloads for " + file.download + ". Download again after any changes.";
};
if (items.length) {
  el("#review").hidden = false;
  show(0, false);
} else {
  el(".intro").textContent = "None of these five checks raised a question in the available records. Other risks may still exist.";
}
