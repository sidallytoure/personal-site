// Renders the profile and runs the chat. All text goes in with textContent, never innerHTML.
const safeHref = (url) => (/^(https?:\/\/|\/)/.test(url) ? url : "#");
const el = (tag, props = {}, ...children) => {
  const node = document.createElement(tag);
  Object.assign(node, props);
  for (const c of children) node.append(c);
  return node;
};

async function renderProfile() {
  const p = await (await fetch("/api/profile")).json();
  document.getElementById("name").textContent = p.person.name;
  document.title = p.person.name;
  document.getElementById("headline").textContent = p.person.headline;
  document.getElementById("pitch").textContent = p.person.one_line_pitch;
  const contact = document.getElementById("contact");
  contact.append(el("a", { href: safeHref(p.person.contact.github), textContent: "GitHub" }), " · " + p.person.contact.how_to_reach);

  const questions = [["what_is_this", "What is this?"], ["why_this_choice", "Why this choice?"],
                     ["what_breaks", "What breaks?"], ["what_i_learned", "What did I learn?"]];
  const list = document.getElementById("project-list");
  for (const pr of p.projects) {
    const meta = el("div", { className: "meta" },
      el("span", { className: "badge " + pr.status, textContent: pr.status.replace("_", " ") }),
      el("span", { className: "badge", textContent: pr.team && pr.team.length ? "team project" : "solo" }),
      ...(pr.coding_agent ? [el("span", { className: "badge", textContent: "built with a coding agent" })] : []),
      el("span", { className: "badge", textContent: pr.when }));
    const card = el("div", { className: "card" }, el("h3", { textContent: pr.name }), meta,
      el("p", { className: "small", textContent: "My part: " + pr.my_part }),
      el("p", { className: "small", textContent: "How it was built: " + pr.how_it_was_built }));
    for (const [key, label] of questions) {
      card.append(el("details", {}, el("summary", { textContent: label }), el("p", { textContent: pr[key] })));
    }
    for (const link of pr.links || []) card.append(el("a", { href: safeHref(link), textContent: link, className: "small" }), " ");
    list.append(card);
  }
  for (const s of p.skills) {
    const target = document.getElementById(s.status === "shipped" ? "skills-shipped" : "skills-learning");
    const detail = s.status === "shipped" ? " (" + s.evidence.join(", ") + ")" : s.note ? " — " + s.note : "";
    target.append(el("li", {}, el("span", { textContent: s.name }), el("span", { className: "small", textContent: detail })));
  }
  const add = (id, text) => document.getElementById(id).append(el("li", { textContent: text }));
  const b = p.background || {};
  if (b.from) add("about-background", b.from);
  for (const e of b.education || []) add("about-background", e);
  if (b.languages) add("about-background", "Speaks " + b.languages.join(" and ") + (b.studying_languages ? "; studying " + b.studying_languages.join(", ") : "") + ".");
  if (b.outside_class) add("about-background", "Outside class: " + b.outside_class);
  for (const x of p.experience || []) add("about-experience", x.role + (x.tools ? " (" + x.tools.join(", ") + ")" : "") + (x.status ? ", " + x.status : ""));
  for (const c of p.campus || []) add("about-experience", c);
  const a = p.aspirations || {};
  if (a.near_term_fields) add("about-aspirations", "Next: " + a.near_term_fields.join(", ") + ".");
  for (const l of a.long_term || []) add("about-aspirations", "Longer term: " + l);
  for (const c of p.coursework || []) {
    const ul = el("ul", { className: "plain" });
    for (const t of c.covered) ul.append(el("li", { textContent: t }));
    const names = (c.projects_from_this_course || []).map((id) => (p.projects.find((x) => x.id === id) || {}).name || id);
    document.getElementById("coursework-list").append(el("div", { className: "card" }, el("h3", { textContent: c.course }),
      el("p", { className: "small", textContent: c.method }), el("p", { className: "small", textContent: "Covered:" }), ul,
      el("p", { className: "small", textContent: "Projects from this course: " + names.join(", ") })));
  }
  for (const g of p.learning_goals) document.getElementById("goals").append(el("li", { textContent: g }));
  for (const n of p.not_yet) {
    document.getElementById("not-yet-list").append(el("tr", {}, el("th", { textContent: n.skill }), el("td", { textContent: n.why })));
  }
}

const history = [];
const log = document.getElementById("log");
const input = document.getElementById("question");
const send = document.getElementById("send");

function bubble(text, cls) {
  const b = el("div", { className: "msg " + cls, textContent: text });
  log.append(b);
  log.scrollTop = log.scrollHeight;
  return b;
}

async function ask(question) {
  window.speechSynthesis && window.speechSynthesis.cancel();
  question = question.trim();
  if (!question || send.disabled) return;
  bubble(question, "user");
  input.value = "";
  send.disabled = true;
  const pending = bubble("Thinking…", "bot pending");
  const attempt = [...history, { role: "user", content: question }];
  try {
    const res = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" },
                                           body: JSON.stringify({ messages: attempt }) });
    const data = await res.json();
    pending.remove();
    if (data.reply) {
      bubble(data.reply, "bot");
      speak(data.reply);
      if (data.sig) history.push({ role: "user", content: question }, { role: "assistant", content: data.reply, sig: data.sig });
    } else {
      bubble(data.error || "Something went wrong.", "error");
    }
  } catch {
    pending.remove();
    bubble("Couldn't reach the server. Check your connection and try again.", "error");
  } finally {
    send.disabled = false;
    input.focus();
  }
}

document.getElementById("ask").addEventListener("submit", (e) => { e.preventDefault(); ask(input.value); });
for (const chip of document.querySelectorAll("#chips button")) chip.addEventListener("click", () => ask(chip.textContent));
// Voice (intent 09): the browser's own speech APIs. Hidden where the browser has no speech recognition.
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const mic = document.getElementById("mic");
function speak(text) {
  if (!document.getElementById("speak").checked || !window.speechSynthesis) return;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(new SpeechSynthesisUtterance(text));
}
if (window.speechSynthesis) {
  document.getElementById("voice-row").hidden = false;
  document.getElementById("speak").addEventListener("change", () => window.speechSynthesis.cancel());
}
if (Recognition) {
  mic.hidden = false;
  const rec = new Recognition();
  rec.lang = "en-US";
  rec.interimResults = false;
  rec.onresult = (e) => { const said = e.results[0][0].transcript; input.value = said; ask(said); };
  rec.onend = () => mic.classList.remove("listening");
  rec.onerror = (e) => {
    mic.classList.remove("listening");
    bubble(e.error === "not-allowed" ? "The microphone is blocked. Allow it in the browser, or type your question." : "Couldn't hear that. Try again or type your question.", "error");
  };
  mic.addEventListener("click", () => {
    if (mic.classList.contains("listening")) { rec.stop(); return; }
    window.speechSynthesis && window.speechSynthesis.cancel();
    mic.classList.add("listening");
    try { rec.start(); } catch { mic.classList.remove("listening"); }
  });
}

renderProfile();
