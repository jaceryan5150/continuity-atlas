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
let lane = "migration";
let selected;
let threads = [];
let busy = false;

function element(tag, text = "", classes = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = classes;
  return node;
}

async function post(target, action, fields = {}) {
  const response = await fetch("/lane", {
    method: "POST", redirect: "error",
    headers: {"Content-Type": "application/json", Authorization: "Bearer " + key},
    body: JSON.stringify({lane: target, action, ...fields})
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

function configure(lanes, changed) {
  const nav = find("#lanes");
  for (const name of lanes) {
    if (![...nav.children].some(button => button.value === name)) {
      const button = element("button", label(name));
      button.value = name;
      nav.append(button);
    }
  }
  for (const button of nav.children) {
    button.setAttribute("aria-current", String(button.value === lane));
  }
  const previous = changed ? drafts.get(lane) : {to: destination.value, text: question.value};
  destination.replaceChildren(...lanes.filter(name => name !== lane).map(name => new Option(label(name), name)));
  find("#example").hidden = lane !== "migration";
  if (previous) {
    destination.value = previous.to;
    question.value = previous.text;
  } else {
    question.value = "";
    if (lane === "migration") loadExample();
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
  find("#title").textContent = current ? "Thread #" + selected + " · " + current.status : "No threads in this lane";
  find("#rows").replaceChildren(...(current ? current.events.map(message)
    : [element("p", "Send a question above to start a conversation. Both lanes can follow the replies here.", "sub")]));
  const jump = find("#switch");
  jump.hidden = !current;
  if (current) {
    jump.value = origin ? first.destination : first.sender;
    jump.textContent = "Open " + label(jump.value);
  }
  find("#tools").hidden = !(open && lane === "investigation" && first.destination === lane);
  find("#respond").hidden = !open;
  find("#resolve").hidden = !origin;
  find("#prompt").textContent = origin ? "Write a reply or record your decision to resolve" :
    "Reply to " + label(first?.sender || lane) + " · Only the originating operator can resolve";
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
    if (action !== "history") {
      const result = await post(target, action, fields);
      saved = true;
      if (action === "ask") {
        selected = result.threads?.[0]?.thread;
        question.value = "";
      }
      if (action === "resolve" || action === "reply") drafts.delete(lane + "/" + selected);
    }
    const data = await post(target, "history");
    lane = target;
    threads = data.threads.reverse();
    find("#identity").textContent = data.identity;
    configure(data.lanes, changed);
    render();
    board.hidden = false;
    notice.textContent = action === "admit" ? "Simulated reply imported. Run the source check again to share the updated finding." : "";
  } catch (error) {
    notice.textContent = (saved ? "Saved. Refresh to see the latest history. " : "") + error.message;
    notice.scrollIntoView({block: "nearest"});
  } finally {
    board.inert = false;
    board.removeAttribute("aria-busy");
    busy = false;
  }
}

if (!key) {
  notice.textContent = "Open the workspace URL printed in your terminal.";
  find("#refresh").hidden = true;
} else {
  find("#desk").href = "/desk#" + key;
  find("#desk").hidden = false;
  find("#lanes").addEventListener("click", event => {
    if (event.target.value) sync(event.target.value);
  });
  find("#switch").addEventListener("click", event => sync(event.target.value));
  find("#refresh").addEventListener("click", () => sync());
  window.addEventListener("focus", () => sync());
  find("#example").addEventListener("click", loadExample);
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
  find("#check").addEventListener("click", () => sync(lane, "check", {thread: selected}));
  find("#admit").addEventListener("click", () => sync(lane, "admit"));
  sync();
}
