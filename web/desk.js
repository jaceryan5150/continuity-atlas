const key = location.hash.slice(1);
if (key) history.replaceState(null, "", location.pathname + location.search);

const find = selector => document.querySelector(selector);
const form = find("#ask");
const input = find("#question");
const message = find("#message");
const research = find("#research");
const colors = {Supported: "Verified", "Open question": "Ready", "No match": "Waiting"};

function element(tag, text = "", classes = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = classes;
  return node;
}

async function post(path, body) {
  const response = await fetch(path, {
    method: "POST", redirect: "error",
    headers: {"Content-Type": "application/json", Authorization: "Bearer " + key},
    body: JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok || data.error) throw new Error(data.error || "The app could not check the documents.");
  return data;
}

function sourceRows(excerpts) {
  const grouped = new Map();
  for (const excerpt of excerpts) {
    if (!grouped.has(excerpt.hash)) grouped.set(excerpt.hash, []);
    grouped.get(excerpt.hash).push(excerpt);
  }
  return Array.from(grouped.values(), sourceRow);
}

function sourceRow(excerpts, index) {
  const source = excerpts[0];
  const row = element("article");
  const digest = element("details");
  digest.append(element("summary", "File code for checking changes (SHA-256)"), element("code", source.hash));
  const text = element("div");
  text.append(element("h3", source.title));
  for (const passage of excerpts) {
    const meta = [passage.kind, passage.date, passage.locator].join(" · ");
    text.append(element("div", meta, "small"), element("blockquote", passage.quote));
  }
  text.append(digest);
  row.append(element("span", String(index + 1).padStart(2, "0"), "eyebrow"), text);
  return row;
}

function check(entry) {
  const item = element("li");
  const button = element("button");
  const meta = element("span", "", "pair");
  meta.append(element("span", "#" + entry.id + " · Version " + entry.revision, "small"),
    element("span", entry.status, "badge " + colors[entry.status]));
  button.append(meta, element("span", entry.question, "jump"));
  button.addEventListener("click", () => ask(entry.question));
  item.append(button);
  return item;
}

function render(data) {
  find("#status").textContent = data.status;
  find("#status").className = "state " + colors[data.status];
  find("#revision").textContent = "Source list version " + data.revision;
  find("#asked").textContent = data.question;
  find("#answer").textContent = data.answer;
  find("#follow-up").hidden = !data.next;
  find("#next").textContent = data.next;
  const rows = sourceRows(data.sources);
  find("#rows").replaceChildren(...rows);
  find(".desk").hidden = !rows.length;
  find("#import").hidden = !data.can_import;
  find("#received").hidden = data.can_import;
  find("#log").replaceChildren(...data.log.map(check));
  research.hidden = false;
}

async function ask(question, {importReply = false, initial = false} = {}) {
  input.value = question;
  for (const control of form.elements) control.disabled = true;
  research.inert = true;
  message.textContent = importReply ? "Importing the sample reply…" : "Checking documents…";
  let imported = false;
  try {
    if (importReply) {
      const receipt = await post("/reply", {});
      if (!receipt.ok) throw new Error("Could not import the sample reply.");
      imported = true;
    }
    render(await post("/ask", {question}));
    message.textContent = "";
  } catch (error) {
    research.hidden = true;
    message.textContent = (imported ? "Reply imported. Repeat the check. " : "") + error.message;
  } finally {
    for (const control of form.elements) control.disabled = false;
    research.inert = false;
  }
  if (!initial) {
    const target = research.hidden ? input : find("#asked");
    target.focus({preventScroll: true});
    target.scrollIntoView({block: "nearest"});
  }
}

if (!key) {
  message.textContent = "To start or resume, open the original link in the window where you started Continuity Atlas.";
} else {
  form.addEventListener("submit", event => {
    event.preventDefault();
    ask(input.value.trim());
  });
  for (const sample of find("#examples").children) {
    sample.addEventListener("click", () => ask(sample.textContent));
  }
  find("#reply").addEventListener("click", () => ask(find("#asked").textContent, {importReply: true}));
  ask(input.defaultValue, {initial: true});
}
