const key = location.hash.slice(1);
if (key) history.replaceState(null, "", location.pathname);

const find = selector => document.querySelector(selector);
const label = lane => lane[0].toUpperCase() + lane.slice(1);
const board = find("#board");
const destination = find("#destination");
const question = find("#question");
const body = find("#body");
const notice = find("#notice");
const drafts = new Map();
const example = "Who can approve a retry?";
let lane;
let demo = false;
let lanes;
let selected;
let threads = [];
let busy = false;

function element(tag, text = "", classes = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = classes;
  return node;
}

async function post(payload) {
  const response = await fetch("/lane", {
    method: "POST", redirect: "error",
    headers: {"Content-Type": "application/json", Authorization: "Bearer " + key},
    body: JSON.stringify(payload)
  });
  const data = await response.json();
  if (!response.ok || data.error) throw new Error(data.error || "Could not load the workspace.");
  return data;
}

function updateDestination() {
  find("#send").textContent = "Ask " + label(destination.value);
}

function loadExample() {
  destination.value = "investigation";
  question.value = example;
  updateDestination();
}

function initialize({project, lanes: names}) {
  lanes = names;
  demo = project === null;
  lane = demo ? "migration" : lanes[0];
  find("#project").textContent = demo ? "Aster Vale Observatory" : project;
  if (demo) {
    find("#scope").textContent = "One-person demo on this computer · Use fictional details only";
    find("footer").textContent = "Operator = person · Agent = program · Names are examples · Times in UTC";
    find("#desk").href = "/desk#" + key;
    find("#desk").hidden = false;
    find("#example").addEventListener("click", loadExample);
    find("#check").addEventListener("click", () => sync(lane, "check", {thread: selected}));
    find("#admit").addEventListener("click", () => sync(lane, "admit"));
  } else {
    find("#desk").remove();
    find("#example").remove();
    find("#tools").remove();
    document.title = "Continuity Atlas · " + project;
    find(".flow").textContent = "Each tab represents one part of your work. Send a question, then switch to the tab that received it to reply. Return to the first tab to record your decision and choose Resolve.";
  }
  const nav = find("#lanes");
  for (const name of lanes) {
    const button = element("button", label(name));
    button.value = name;
    nav.append(button);
  }
  nav.hidden = false;
}

function configure(changed) {
  for (const button of find("#lanes").children) {
    button.setAttribute("aria-current", String(button.value === lane));
  }
  const previous = changed ? drafts.get(lane) : {to: destination.value, text: question.value};
  destination.replaceChildren(...lanes.filter(name => name !== lane).map(name => new Option(label(name), name)));
  if (demo) find("#example").hidden = lane !== "migration";
  if (previous) {
    destination.value = previous.to;
    question.value = previous.text;
  } else {
    question.value = "";
    if (demo && lane === "migration") loadExample();
  }
  updateDestination();
}

function threadButton(thread) {
  const first = thread.events[0];
  const button = element("button");
  button.setAttribute("aria-current", String(thread.thread === selected));
  const head = element("span", "", "pair");
  const state = thread.status === "open" ? "Ready" : "Verified";
  head.append(element("span", "#" + thread.thread, "small"),
    element("span", thread.status, "badge " + state));
  const path = label(first.sender) + " → " + label(first.destination);
  button.append(head, element("strong", first.body), element("span", path, "sub"));
  button.addEventListener("click", () => {
    selected = thread.thread;
    render();
    find("#title").focus();
  });
  return button;
}

function message(event) {
  const row = element("article", "", event.kind);
  const sender = event.identity;
  const meta = element("div", "", "pair");
  const time = element("time", event.at.slice(0, 19).replace("T", " ") + " UTC");
  time.dateTime = event.at;
  meta.append(element("strong", sender + " → " + label(event.destination)), time);
  const kind = {ask: "Question", reply: "Reply", resolve: "Resolution"}[event.kind];
  row.append(meta, element("div", [kind, ...event.refs].join(" · "), "small"), element("p", event.body));
  return row;
}

function render() {
  const current = threads.find(t => t.thread === selected) || threads[0];
  selected = current?.thread;
  find("#count").textContent = threads.filter(t => t.status === "open").length + " open";
  find("#threads").replaceChildren(...threads.map(threadButton));
  const open = current?.status === "open";
  const first = current?.events[0];
  const origin = first?.sender === lane;
  find("#title").textContent = current ? "Thread #" + selected + " · " + current.status : "No threads in this tab yet";
  find("#rows").replaceChildren(...(current ? current.events.map(message)
    : [element("p", "Send a question above. Both tabs will show the question, replies and final decision together in one thread.", "sub")]));
  const jump = find("#switch");
  jump.hidden = !current;
  if (current) {
    jump.value = origin ? first.destination : first.sender;
    jump.textContent = "Open " + label(jump.value);
  }
  if (demo) find("#tools").hidden = !(open && lane === "investigation" && first.destination === lane);
  find("#respond").hidden = !open;
  find("#resolve").hidden = !origin;
  find("#prompt").textContent = origin ? "Type a reply, or enter your decision and choose Resolve to close this thread." :
    "Reply to " + label(first?.sender || lane) + " · Close this thread in the tab where the question started.";
  body.value = drafts.get(lane + "/" + selected) || "";
}

async function sync(target = lane, action = "history", fields = {}) {
  if (busy || !key) return;
  busy = true;
  board.setAttribute("aria-busy", "true");
  board.inert = action !== "history";
  const changed = board.hidden || target !== lane;
  if (!board.hidden) drafts.set(lane, {to: destination.value, text: question.value});
  let saved = false;
  try {
    if (!lane) {
      initialize(await post({action: "config"}));
      target = lane;
    }
    if (action !== "history") {
      const result = await post({lane: target, action, ...fields});
      saved = true;
      if (action === "ask") {
        selected = result.threads?.[0]?.thread;
        question.value = "";
      }
      if (action === "resolve" || action === "reply") drafts.delete(lane + "/" + selected);
    }
    const data = await post({lane: target, action: "history"});
    lane = target;
    threads = data.threads.reverse();
    find("#identity").textContent = data.identity;
    configure(changed);
    render();
    board.hidden = false;
    notice.textContent = action === "admit" ? "Sample email imported. Choose Run source check again to post the updated answer." : "";
  } catch (error) {
    notice.textContent = (saved ? "Saved. Choose Refresh to see the latest messages. " : "") + error.message;
    notice.scrollIntoView({block: "nearest"});
  } finally {
    board.inert = false;
    board.removeAttribute("aria-busy");
    busy = false;
  }
}

if (!key) {
  notice.textContent = "Open the workspace link in the window where you started Continuity Atlas.";
  find("#refresh").hidden = true;
} else {
  find("#lanes").addEventListener("click", event => {
    if (event.target.value) sync(event.target.value);
  });
  find("#switch").addEventListener("click", event => sync(event.target.value));
  find("#refresh").addEventListener("click", () => sync());
  window.addEventListener("focus", () => sync());
  destination.addEventListener("change", updateDestination);
  find("#ask").addEventListener("submit", event => {
    event.preventDefault();
    sync(lane, "ask", {destination: destination.value, body: question.value.trim()});
  });
  body.addEventListener("input", () => drafts.set(lane + "/" + selected, body.value));
  find("#respond").addEventListener("submit", event => {
    event.preventDefault();
    sync(lane, event.submitter?.value || "reply", {thread: selected, body: body.value.trim()});
  });
  sync();
}
