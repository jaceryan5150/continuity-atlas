const [key, record, ...extra] = location.hash.slice(1).split(":");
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
  button.addEventListener("click", () => openRecord(entry.id, entry.question));
  const rerun = element("button", "Check again", "jump rerun");
  rerun.setAttribute("aria-label", "Check again using the question from check #" + entry.id);
  rerun.addEventListener("click", () => ask(entry.question));
  item.append(button, rerun);
  return item;
}

function showEvidence(data) {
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
  research.hidden = false;
}

function showHistory(data) {
  find("#reopen").hidden = true;
  find("#import").hidden = !data.can_import;
  find("#received").hidden = data.can_import;
  find("#log").replaceChildren(...data.log.map(check));
}

async function openRecord(id, question) {
  research.inert = true;
  form.inert = true;
  message.textContent = "Opening saved evidence…";
  try {
    const saved = await post("/record", {id});
    if (question) input.value = question;
    showEvidence({
      status: saved.status, revision: saved.revision, question: question || "Saved check #" + id,
      answer: saved.finding, next: saved.next, sources: saved.citations
    });
    message.textContent = "Saved check #" + id + " · Recorded " + saved.recorded_utc + " UTC · Original evidence";
    research.inert = false;
    find("#asked").focus();
  } catch (error) {
    message.textContent = error.message;
  } finally {
    research.inert = false;
    form.inert = false;
  }
}

async function importReply() {
  research.inert = true;
  form.inert = true;
  try {
    await post("/reply", {});
    find("#import").hidden = true;
    find("#received").hidden = false;
    message.textContent = "Email added. The answer below is unchanged. Choose Look up answer to check again.";
  } catch (error) {
    message.textContent = error.message;
  } finally {
    research.inert = false;
    form.inert = false;
    message.scrollIntoView({block: "nearest"});
  }
}

async function ask(question) {
  input.value = question;
  for (const control of form.elements) control.disabled = true;
  research.inert = true;
  message.textContent = "Checking documents…";
  try {
    const data = await post("/ask", {question});
    showHistory(data);
    showEvidence(data);
    message.textContent = "";
  } catch (error) {
    message.textContent = "No new answer. " + error.message;
  } finally {
    for (const control of form.elements) control.disabled = false;
    research.inert = false;
  }
  const target = message.textContent ? input : find("#asked");
  target.focus({preventScroll: true});
  target.scrollIntoView({block: "nearest"});
}

if (!key) {
  message.textContent = "To start or resume, open the original link in the window where you started Continuity Atlas.";
} else if (record !== undefined) {
  form.hidden = true;
  find("#recent").hidden = true;
  find("#return").hidden = false;
  find("#handoff").textContent = "Original evidence";
  find("h1").textContent = "Saved answer";
  if (extra.length || !/^[1-9][0-9]*$/.test(record) || !Number.isSafeInteger(Number(record))) {
    message.textContent = "Invalid check number. Reopen the evidence from the conversation.";
  } else {
    openRecord(Number(record));
  }
} else {
  for (const control of form.elements) control.disabled = false;
  form.addEventListener("submit", event => {
    event.preventDefault();
    ask(input.value.trim());
  });
  for (const sample of find("#examples").children) {
    sample.addEventListener("click", () => ask(sample.textContent));
  }
  find("#reply").addEventListener("click", importReply);
  find("#reopen").addEventListener("click", async () => {
    form.inert = true;
    try {
      const data = await post("/recent", {});
      const last = data.log[0];
      if (!last) {
        message.textContent = "No saved answers yet. Choose Look up answer to make your first check.";
        return;
      }
      showHistory(data);
      await openRecord(last.id, last.question);
      if (research.hidden) find("#reopen").hidden = false;
    } catch (error) {
      message.textContent = error.message;
    } finally {
      form.inert = false;
    }
  });
}
