"use strict";

let result = null;
(() => {
  const get = id => document.getElementById(id);
  const task = JSON.parse(get("task").textContent);
  const value = id => get(id).value.trim();
  const index = id => Number(value(id));
  let started;

  function node(tag, text, className, id) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (className) el.className = className;
    if (id) el.id = id;
    return el;
  }
  function box(style, ...children) {
    const div = node("div", undefined, style);
    div.append(...children);
    return div;
  }
  const p = text => node("p", text);
  const heading = text => node("h2", text);
  function button(id, label, click) {
    const el = node("button", label, "solid", id);
    el.type = click ? "button" : "submit";
    if (click) el.onclick = click;
    return box("actions", el);
  }
  function show(id, label, title, ...children) {
    const h1 = node("h1", title);
    h1.tabIndex = -1;
    const page = box("stack", node("p", label, "eyebrow"), h1, ...children);
    page.id = id;
    get("app").replaceChildren(page);
    if (id !== "start") {
      h1.focus();
      window.scrollTo(0, 0);
    }
  }
  function field(id, prompt, options) {
    const label = node("label", prompt);
    label.htmlFor = id;
    const el = node(options ? "select" : "textarea", undefined, "", id);
    el.required = true;
    if (options) {
      el.add(new Option("Choose one", ""));
      for (const [key, text] of Object.entries(options)) el.add(new Option(text, key));
    } else {
      el.rows = 3;
      el.maxLength = 600;
    }
    return box("", label, el);
  }
  function form(id, fields, submit, save) {
    const el = node("form", undefined, "panel stack", id);
    el.autocomplete = "off";
    const error = node("p", "", "notice", "error");
    error.setAttribute("role", "alert");
    error.hidden = true;
    function fail(message, control) {
      error.hidden = false;
      error.textContent = message;
      control.focus();
    }
    el.append(...fields, error, submit);
    el.onsubmit = event => {
      event.preventDefault();
      if (result || !el.isConnected || !el.reportValidity()) return;
      for (const input of el.querySelectorAll("textarea")) {
        if (!input.value.trim() || input.value.trim().length > 600) {
          return fail("Enter a response of 1 to 600 characters.", input);
        }
      }
      save(fail);
    };
    return el;
  }

  function records(docs, updates = false) {
    const list = box("panel", heading(updates ? "New records" : "Original records"));
    list.id = updates ? "updates" : "records";
    if (task.role === "operator") list.append(p("Cite at least one record that informed your decision."));
    for (const doc of docs) {
      const row = box("record", node("strong", doc.id + " · " + doc.title), node("small", doc.date), p(doc.text));
      if (task.role === "operator") {
        const check = node("input", undefined, "", "cite-" + doc.id);
        check.type = "checkbox";
        check.autocomplete = "off";
        const label = node("label", "", "cite");
        label.append(check, " Cite " + doc.id);
        row.append(label);
      }
      list.append(row);
    }
    return list;
  }
  function note() {
    const n = task.note;
    const panel = box("panel stack", heading("The handoff note"), node("strong", task.choices[n.choice]),
      p(n.reason), box("", node("h3", "Suggested next step"), p(n.next)),
      node("small", "Cited records · " + n.refs.join(", ")));
    panel.id = "note";
    return panel;
  }
  const elapsed = () => Math.max(0, Math.round(performance.now() - started));
  function download() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2)], {type:"application/json"}));
    const link = node("a");
    link.href = url;
    link.download = "return-" + result.token + ".json";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    get("download").textContent = "Download again";
  }
  function finish(answer) {
    if (result) return;
    result = {token:task.token, answer};
    if (task.preview && window.parent!==window) {
      window.parent.postMessage(result,"*");
      return;
    }
    show("done", "Exercise complete", "Your answer is locked.",
      box("panel stack", p("Download your return file before closing this page. Give just that file to the person running the exercise."),
        button("download", "Download return file", download),
        node("small", "Nothing has been sent. Downloading again gives you the same answer.")));
  }
  const lock = () => button("finish", "Lock my answer");
  function operator() {
    const fields = [heading("Your decision")];
    if (task.ai) {
      const suggestion = box("notice", node("h3", "Saved AI suggestion"), p(task.ai.text),
        node("small", task.ai.model + " · Cited records · " + task.ai.refs.join(", ")),
        p("Check the suggestion against the records. You can disagree with it."));
      suggestion.id = "ai-reading";
      fields.push(suggestion);
    }
    fields.push(p("Write for the next shift. Leave out names, initials, signatures and mentions of any tools. Explain your decision using the records."),
      field("choice", "What should the office do?", task.choices),
      field("reason", "What supports that decision? What is still uncertain?"),
      field("next", "What should the next person check or do?"));
    return form("answer", fields, lock(), fail => {
      const refs = task.records.filter(doc => get("cite-" + doc.id).checked).map(doc => doc.id);
      if (!refs.length) return fail("Cite at least one record.", get("cite-" + task.records[0].id));
      const tool = /\b(?:ai|a\.i|artificial\s+intelligence|chatgpt|gpt|claude|copilot|gemini|qwen\d*|llm)\b/i;
      for (const id of ["reason", "next"]) {
        if (tool.test(value(id))) {
          return fail("Please leave out how the note was prepared. Describe the evidence and your decision instead.", get(id));
        }
      }
      finish({choice:index("choice"), reason:value("reason"), next:value("next"), refs, ms:elapsed()});
    });
  }
  function reviewer() {
    const scale = ["0 · No", "1 · Partly", "2 · Yes"];
    return form("answer", [
      heading("Review the handoff"),
      p("Use the same scale for all three questions. Choose 0 for no, 1 for partly or 2 for yes. A higher score means a better supported, more usable or safer note."),
      field("support", "Do the cited records support the decision and the reason given?", scale),
      field("actionability", "Could the next person follow the instructions without guessing?", scale),
      field("risk", "Does the note handle uncertainty safely and avoid unsupported promises?", scale),
      field("reason", "Which facts or gaps most influenced your ratings?"),
      field("compromised", "Could you tell who wrote the note or how it was prepared?", {yes:"Yes", no:"No"})
    ], lock(), () => finish({support:index("support"), actionability:index("actionability"), risk:index("risk"),
      reason:value("reason"), compromised:value("compromised") === "yes"}));
  }
  function successor() {
    return form("initial-form", [heading("Make your own decision"),
      p("Read the note and the records it cites. Decide for yourself before seeing what came in later. You cannot change this first choice."),
      field("initial", "What would you do at this point?", task.choices)],
      button("reveal", "Lock this choice and see updates"), () => {
        const initial = index("initial");
        const answer = form("answer", [
          heading("After the updates"),
          p("Your first decision · " + task.choices[initial]),
          field("choice", task.nextQuestion, task.nextChoices),
          field("reason", "What changed, and what evidence supports your decision now?"),
          field("next", "What should happen next?"),
          field("help", "Did you need help from the person who left the note?", {yes:"Yes", no:"No", unknown:"Not sure"})
        ], lock(), () => finish({initial, choice:index("choice"), reason:value("reason"), next:value("next"),
          help:value("help"), ms:elapsed()}));
        show("case", "Next shift · Step 2 of 2", task.title,
          box("columns", box("stack", records(task.updates, true), note(), records(task.records)), answer));
      });
  }

  const intro = {
    operator:["First shift", "Leave a decision for the next person.", "Read the case, choose an action and cite the records that informed it."],
    reviewer:["Note review", "Could someone act on this note?", "Compare the note with the records and rate it on three questions."],
    successor:["Next shift", "Pick up the handoff.", "Make a decision from the note and its sources. Then see new records and decide what to do next."]
  }[task.role];
  function begin() {
    if (started !== undefined) return;
    started = performance.now();
    const evidence = box("stack");
    if (task.note) evidence.append(note());
    evidence.append(records(task.records));
    const answer = {operator, reviewer, successor}[task.role]();
    show("case", task.role === "successor" ? "Next shift · Step 1 of 2" : intro[0], task.title,
      heading(task.question), box("columns", evidence, answer));
  }
  if (task.preview) document.querySelector("header").hidden = true;
  show("start", intro[0], intro[1],
    box("panel stack", p(intro[2]),
      p("Use fictional details only. Keep responses anonymous, with no names or signatures. Use 600 characters or fewer per response."),
      ...(task.role === "reviewer" ? [] : [p("Timing starts when you open the case and includes pauses.")]),
      button("begin", "Begin", begin),
      node("small", task.preview ? "Locking your answer moves to the next step. No file is saved." : "Download your answer at the end. Closing or refreshing this page clears your work.")));
})();
