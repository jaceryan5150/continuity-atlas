"use strict";

const find = selector => document.querySelector(selector);
const model = JSON.parse(find("#case").textContent);
const narrow = window.matchMedia("(max-width: 660px)");
const awaySwitch = find("#away");
let frame;
let selected;
let currentStep;
let view = "work";

function element(tag, text = "", classes = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = classes;
  return node;
}

function button(text, handler, classes = "") {
  const control = element("button", text, classes);
  control.addEventListener("click", handler);
  return control;
}

function stamp(at) {
  return at.slice(11, 16);
}

function selectAction(id, reveal = true) {
  selected = id;
  for (const node of document.querySelectorAll("[data-action]")) {
    node.setAttribute("aria-pressed", String(node.dataset.action === id));
  }
  renderInspector();
  drawLinks();
  if (reveal && window.innerWidth <= 920) {
    find("#inspector").scrollIntoView({block: "start"});
  }
}

function actionLinks(ids) {
  const links = element("div", "", "links");
  for (const id of ids) {
    links.append(button(frame.work[id].name, () => selectAction(id)));
  }
  return links;
}

function evidence(event) {
  const row = element("article", "", "receipt");
  const title = [stamp(event.at), event.source, event.id];
  if (event.result) title.push(event.result);
  if (event.ticket) title.push(event.ticket, event.state);
  row.append(element("div", title.join(" · "), "small"), element("p", event.note));
  if (event.by) row.append(element("div", event.by, "sub"));
  if (event.differences) {
    const delta = element("div", "", "details");
    delta.append(element("strong", event.sizes.join(" → ") + " rows"));
    for (const [type, ids] of Object.entries(event.differences)) {
      if (ids.length) delta.append(element("div", type + " · " + ids.join(", ")));
    }
    if (event.result === "pass") delta.append(element("div", "Every frame matches"));
    row.append(delta);
  }
  if (event.files) {
    const detail = element("details");
    detail.append(element("summary", "Files and their checksums (SHA-256)"));
    for (const file of event.files) {
      detail.append(element("code", file + " · " + model.sources[file]));
    }
    row.append(detail);
  }
  return row;
}

// A task can be available to try again even when its last check failed.
function statusLabel(item) {
  if (item.state === "Verified") return item.state;
  if (item.state === "Waiting") return item.last === "unknown" ? "Waiting · unknown" : item.state;
  if (item.last === "fail") return item.assigned ? "Failed · retry" : "Failed · no cover";
  if (!item.assigned) return "No cover";
  return item.last === "unknown" ? "Unconfirmed · retry" : "Ready to check";
}

function renderDecision() {
  const goal = frame.work[model.goal];
  find("#release").textContent = frame.released ? "Retirement approved" : "Keep old search running";
  find("#authority").textContent = (frame.released ? "Approved by " + goal.verified_by : "Decision owner · " + goal.owner);
  find("#progress").textContent = frame.verified + " of " + Object.keys(frame.work).length + " verified";
  const failed = frame.frontier.find(key => frame.work[key].last === "fail");
  const check = failed && [...frame.events].reverse().find(event => event.action === failed && event.result);
  const reason = find("#reason");
  reason.textContent = check?.differences
    ? Object.entries(check.differences).filter(([, ids]) => ids.length)
        .map(([kind, ids]) => ids.join(", ") + " " + kind).join(" · ")
    : check?.note || "";
  reason.hidden = !reason.textContent;
  const next = find("#next");
  const heading = frame.frontier.length === 1 ? "Next check" : "Next checks";
  next.replaceChildren(element("strong", frame.released ? "Decision record" : heading));
  for (const key of frame.released ? [model.goal] : frame.frontier) {
    const item = frame.work[key];
    const who = item.verified_by || item.assigned || "Needs cover";
    next.append(button(item.name + " · " + who, () => selectAction(key)));
  }
}

// Suggest one question from this checkpoint. Only the replay engine awards proof.
function questionForShift() {
  const goal = frame.work[model.goal];
  const recent = [...frame.events].reverse();
  const day = new Intl.DateTimeFormat("en-GB", {day:"numeric", month:"short", timeZone:"UTC"});
  const cite = event => day.format(new Date(event.at)) + " " + stamp(event.at) + " (" + event.id + ")";
  const evidenceFor = item => recent.find(event => event.action === item.id && event.result);
  const verify = item => (item.assigned || "Needs cover") + " · " + item.test;
  const ready = frame.frontier.map(key => frame.work[key]);
  if (frame.released) {
    const approval = recent.find(event => event.id === goal.proof);
    return {
      title: "What did the team verify before signing off?",
      clue: cite(approval) + " · " + approval.by + " recorded the decision. " + approval.note,
      impact: "A closed ticket alone would not tell you which checks passed.",
      checks: ["Open each supporting task and compare its dated result with the required test."],
      links: [...goal.requires, goal.id]
    };
  }

  const uncovered = ready.find(item => !item.assigned && item.last === "fail");
  if (uncovered) {
    const check = evidenceFor(uncovered);
    return {
      title: "Who can repeat the failed check while the lead is away?",
      clue: cite(check) + " · " + uncovered.name + " failed. No backup has demonstrated this check.",
      impact: "Work that depends on the check must wait, even if a replacement can sign in.",
      checks: ["Ask the " + goal.owner.toLowerCase() + " to arrange a witnessed test by a second person.",
               uncovered.test + " Record who did it and the result."],
      links: [uncovered.id]
    };
  }

  const queues = Object.values(frame.work).filter(item => item.mode === "queue");
  const held = queues.length === 1 && queues[0];
  const comparison = ready.find(item => item.mode === "manifest" && item.last === "fail"
    && held && held.pending.includes(item.id));
  if (comparison && frame.queue.end > 0) {
    const mark = recent.find(event => event.kind === "ticket" && event.state === "closed"
      && event.links.includes(held.id)
      && frame.tickets.some(ticket => ticket.id === event.ticket && ticket.state === "closed"));
    const count = recent.find(event => event.action === held.id && event.kind === "queue");
    if (mark && count && count.at >= mark.at) {
      const waiting = frame.queue.end + (frame.queue.end === 1 ? " image" : " images");
      return {
        title: "Why " + (frame.queue.end === 1 ? "is " : "are ") + waiting + " still waiting after the ticket closed?",
        clue: cite(mark) + " · " + mark.ticket + " closed.\n" + cite(count) + " · The waiting list still shows " + waiting + ".",
        impact: "New images can arrive while older ones still need review. A missing entry could go unnoticed if both lists have the same length.",
        checks: [verify(comparison), verify(held)],
        links: [comparison.id, held.id]
      };
    }
  }

  const uncertain = ready.find(item => item.last === "unknown" && item.backup);
  if (uncertain) {
    const handoff = recent.find(event => event.kind === "handoff" && event.action === uncertain.id);
    const test = evidenceFor(uncertain);
    return {
      title: uncertain.id === "lookup"
        ? "Did the image the deputy found match the original?"
        : "Does the handoff show the whole check was completed?",
      clue: cite(test) + " · " + test.note + "\n" + cite(handoff) + " · " + handoff.note,
      impact: uncertain.id === "lookup"
        ? "A search can return the right image with the wrong value. The access test alone cannot rule that out."
        : "Someone has shown they can cover the task. The required result is still unconfirmed.",
      checks: [verify(uncertain)],
      links: [uncertain.id]
    };
  }

  const next = ready.find(item => item.last === "fail") || ready[0];
  const check = evidenceFor(next);
  return {
    title: next.id === "relay" && next.last === "fail"
      ? "Did the image reach the receiving team, or just leave our system?"
      : "What would show that this check passed?",
    clue: check ? cite(check) + " · " + check.note : "There is no recorded test for “" + next.name + "” yet.",
    impact: next.id === "relay" && next.last === "fail"
      ? "A missing receipt leaves delivery uncertain. It does not prove the image was lost."
      : "The team needs a current result before it can rely on this work.",
    checks: [verify(next)],
    links: [next.id]
  };
}

function renderQuestion() {
  const prompt = questionForShift();
  find("#question-label").textContent = frame.released ? "Decision review" : "Worth asking";
  find("#question-title").textContent = prompt.title;
  find("#clue").textContent = prompt.clue;
  find("#impact").textContent = prompt.impact;
  find("#check").replaceChildren(...prompt.checks.map(text => element("p", text)));
  find("#question-links").replaceChildren(element("strong", "Inspect the records"),
    ...prompt.links.map(id => button(frame.work[id].name, () => {
      selectAction(id, false);
      find("#inspector").focus({preventScroll:true});
      find("#inspector").scrollIntoView({block:"start"});
    })));
}

function renderInspector() {
  const item = frame.work[selected];
  const inspector = find("#inspector");
  const head = element("div", "", "pair");
  head.append(element("div", item.lane, "eyebrow"), element("span", statusLabel(item), "badge " + item.state));
  let assignment = "No trained backup confirmed";
  if (item.proof) assignment = "Verified by " + item.verified_by;
  else if (item.assigned) assignment = "Assigned to " + item.assigned;
  inspector.replaceChildren(head, element("h2", item.name), element("strong", assignment));
  if (item.backup && item.assigned === item.owner && !item.proof) {
    inspector.append(element("div", "Backup confirmed · " + item.backup, "sub"));
  } else if (item.owner !== (item.verified_by || item.assigned)) {
    inspector.append(element("div", "Owner · " + item.owner, "sub"));
  } else if (!item.proof) {
    inspector.append(element("div", "No backup recorded", "sub"));
  }
  const test = element("section");
  test.append(element("h3", item.proof ? "Acceptance test" : "Proof needed"), element("p", item.test));
  if (!item.proof && !item.assigned) {
    test.append(element("div", "The lead is away. Ask a second person to show they can do this check.", "callout"));
  }
  if (item.pending.length) {
    test.append(element("div", "Waiting for", "sub"), actionLinks(item.pending));
  }
  if (item.downstream.length) {
    test.append(element("div", "Work that depends on this · " + item.downstream.length, "sub"),
                actionLinks(item.downstream));
  }
  inspector.append(test);
  const history = element("section");
  const related = frame.events.filter(event => item.receipts.includes(event.id)).reverse();
  history.append(element("h3", "Evidence · " + related.length));
  if (!related.length) history.append(element("p", "No direct observations by this checkpoint.", "sub"));
  const latest = related.find(event => event.result);
  if (latest) history.append(evidence(latest));
  for (const event of related) {
    if (event !== latest) history.append(evidence(event));
  }
  inspector.append(history);
}

function renderNodes() {
  const graph = find("#nodes");
  const items = Object.values(frame.work);
  const ranks = Math.max(...items.map(item => item.depth)) + 1;
  graph.style.gridTemplateColumns = "repeat(" + ranks + ", minmax(0,1fr))";
  graph.replaceChildren();
  for (let depth = 0; depth < ranks; depth++) {
    const column = element("div", "", "rank");
    for (const item of items.filter(node => node.depth === depth)) {
      const node = button("", () => selectAction(item.id), "node " + item.state);
      node.dataset.action = item.id;
      node.append(element("span", statusLabel(item), "state"), element("span", item.name));
      column.append(node);
    }
    graph.append(column);
  }
}

function drawLinks() {
  const canvas = find("#lines");
  const rect = canvas.getBoundingClientRect();
  const scale = window.devicePixelRatio || 1;
  canvas.width = Math.round(rect.width * scale);
  canvas.height = Math.round(rect.height * scale);
  const pen = canvas.getContext("2d");
  pen.scale(scale, scale);
  pen.fillStyle = "#98c2c324";
  for (let x = 12; x < rect.width; x += 18) {
    for (let y = 12; y < rect.height; y += 18) pen.fillRect(x, y, 1.4, 1.4);
  }
  const boxes = new Map(Array.from(document.querySelectorAll(".node"),
    node => [node.dataset.action, node.getBoundingClientRect()]));
  for (const item of Object.values(frame.work)) {
    for (const parent of item.requires) {
      const start = boxes.get(parent);
      const end = boxes.get(item.id);
      const active = item.id === selected || parent === selected;
      const color = active ? "#a9dbcd" : "#61838a";
      const vertical = narrow.matches;
      const x1 = (vertical ? start.left + start.width / 2 : start.right) - rect.left;
      const y1 = (vertical ? start.bottom : start.top + start.height / 2) - rect.top;
      const x2 = (vertical ? end.left + end.width / 2 : end.left) - rect.left;
      const y2 = (vertical ? end.top : end.top + end.height / 2) - rect.top;
      const dx = vertical ? 0 : (x2 - x1) / 2;
      const dy = vertical ? (y2 - y1) / 2 : 0;
      pen.strokeStyle = color;
      pen.lineWidth = active ? 1.8 : 1.2;
      pen.beginPath();
      pen.moveTo(x1, y1);
      pen.bezierCurveTo(x1 + dx, y1 + dy, x2 - dx, y2 - dy, x2, y2);
      pen.stroke();
      pen.save();
      pen.translate(x2, y2);
      if (vertical) pen.rotate(Math.PI / 2);
      pen.fillStyle = color;
      pen.beginPath();
      pen.moveTo(0, 0);
      pen.lineTo(-6, -3);
      pen.lineTo(-6, 3);
      pen.fill();
      pen.restore();
    }
  }
}

function renderDesk() {
  const rows = find("#rows");
  rows.replaceChildren();
  for (const tab of document.querySelectorAll("#tabs button")) {
    tab.setAttribute("aria-pressed", String(tab.dataset.view === view));
  }
  if (view === "history") {
    for (const event of [...frame.events].reverse()) {
      const row = evidence(event);
      row.append(actionLinks(event.links));
      rows.append(row);
    }
  } else if (view === "tickets") {
    for (const ticket of frame.tickets) {
      const row = element("article");
      row.append(element("strong", ticket.id + " · " + ticket.title),
                 element("div", ticket.state, "small"), actionLinks(ticket.actions));
      rows.append(row);
    }
  } else {
    const items = Object.values(frame.work);
    const ordered = [...frame.frontier.map(key => frame.work[key]),
                     ...items.filter(item => item.state === "Waiting"),
                     ...items.filter(item => item.state === "Verified")];
    for (const item of ordered) {
      const row = button("", () => selectAction(item.id), "entry");
      row.dataset.action = item.id;
      row.setAttribute("aria-pressed", String(item.id === selected));
      row.append(element("strong", item.name), element("span", item.lane, "sub"),
        element("span", item.verified_by || item.assigned || "Needs cover", "sub"),
        element("span", statusLabel(item), "badge " + item.state));
      rows.append(row);
    }
  }
  if (!rows.children.length) rows.append(element("p", "No records yet."));
}

function loadCheckpoint(step, away) {
  const resetFocus = step !== currentStep;
  currentStep = step;
  frame = model.steps[step - 1][Number(away)];
  awaySwitch.checked = away;
  for (const [i, tab] of [...find("#steps").children].entries()) {
    tab.setAttribute("aria-current", String(i === step - 1));
  }
  find("#clock").textContent = frame.at.slice(0,10) + " · " + stamp(frame.at) + " UTC";
  find("#story").textContent = frame.brief;
  find("#away-text").textContent = model.operator + " leaves at " + stamp(frame.at);
  renderDecision();
  renderQuestion();
  const q = frame.queue;
  find("#flow-label").textContent = "Images waiting for review";
  find("#balance").textContent = q.end === null ? "Unmeasured" :
    q.start + " waiting + " + q.arrived + " added − " + q.cleared + " cleared = " + q.end + " left";
  renderNodes();
  renderDesk();
  selectAction(resetFocus ? frame.frontier[0] || model.goal : selected, false);
}

function readLocation() {
  const [number, staffing] = location.hash.slice(1).split("/");
  const step = Number(number);
  const valid = Number.isInteger(step) && step >= 1 && step <= model.steps.length;
  loadCheckpoint(valid ? step : model.step, valid ? staffing === "away" : model.away);
}

function go(step, away) {
  location.hash = step + "/" + (away ? "away" : "staffed");
}

find("#name").textContent = model.name;
model.steps.forEach(([checkpoint], i) => {
  const tab = button("", () => go(i + 1, i + 1 === currentStep && awaySwitch.checked));
  tab.append(element("span", stamp(checkpoint.at)), checkpoint.title);
  find("#steps").append(tab);
});
for (const tab of document.querySelectorAll("#tabs button")) {
  tab.addEventListener("click", () => {
    view = tab.dataset.view;
    renderDesk();
  });
}
awaySwitch.addEventListener("change", () => go(currentStep, awaySwitch.checked));
window.addEventListener("hashchange", readLocation);
readLocation();
new ResizeObserver(drawLinks).observe(find(".graph"));
