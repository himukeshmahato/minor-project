const app = document.querySelector("#app");
const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => Array.from(root.querySelectorAll(s));
const esc = (s = "") =>
  String(s).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const uid = () =>
  crypto.randomUUID?.() ||
  Date.now().toString(36) + Math.random().toString(36).slice(2);
// Boot from Django's escaped JSON. Practice history and game defaults use local storage.
const initial = JSON.parse($("#quiz-data").textContent);
const signedIn = initial.authenticated === true;
const session = $("#session");
const demoKey = "quizfall-demo-v3-" + initial.account;
function practiceHistory() {
  if (!signedIn) return [];
  try {
    return JSON.parse(localStorage.getItem(demoKey) || "[]").filter(
      (a) => a.deckId === "demo",
    );
  } catch {
    return [];
  }
}
const data = {
  decks: initial.decks,
  attempts: [...initial.attempts, ...practiceHistory()].sort(
    (a, b) => b.created - a.created,
  ),
};
let activeDeck = null,
  pending = null,
  game = null,
  frame = 0,
  loadController = null,
  currentPage = "home",
  settings = { count: 10, lives: 3, speed: 1 },
  lastResult = null;

async function post(action, body, signal) {
  if (!signedIn) throw Error("Sign in to continue.");
  const headers = { "X-CSRFToken": session.elements.csrfmiddlewaretoken.value };
  if (!(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  const response = await fetch(session.dataset[action], {
    method: "POST",
    body,
    headers,
    signal,
    mode: "same-origin",
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok)
    throw Error(
      payload.error || "Request failed. Reload this page and try again.",
    );
  return payload;
}
async function loadDeck(deck, signal) {
  if (deck.questions) return deck;
  if (!signedIn) throw Error("Sign in to open your notes.");
  const response = await fetch(deck.url + "?limit=50", {
    cache: "no-store",
    signal,
    mode: "same-origin",
  });
  if (!response.ok)
    throw Error("This quiz is no longer available in your session.");
  const { questions } = await response.json();
  const rows = questions
    .map((q) => ({
      id: q.id,
      question: q.question,
      options: Array.from("ABCD", (k) => q.options[k]),
      correct: Array.from("ABCD").indexOf(
        q.correct_answer.trim().toUpperCase(),
      ),
      explanation: q.explanation || "",
    }))
    .filter((q) => q.correct >= 0 && q.options.every(Boolean));
  if (!rows.length) throw Error("This note has no playable questions yet.");
  deck.questions = rows;
  return deck;
}
async function replay(deck) {
  if (!signedIn) {
    startDemo();
    return;
  }
  if (!deck) {
    toast("This note is no longer available.");
    return;
  }
  const page = currentPage;
  try {
    await loadDeck(deck);
    if (page !== currentPage) return;
    activeDeck = deck;
    pending = null;
    settings = {
      ...defaultGame,
      count: Math.min(defaultGame.count, deck.questions.length),
    };
    go("config");
  } catch (e) {
    toast(e.message);
  }
}
function toast(s) {
  const el = $("#toast");
  el.textContent = s;
  el.style.display = "block";
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (el.style.display = "none"), 3500);
}
const providers = ["gemini", "groq", "mistral"].map((id) => ({
  id,
  name: id[0].toUpperCase() + id.slice(1),
  models: initial.models
    .filter((m) => m.provider === id)
    .map((m) => [m.id, m.name]),
}));
const demoQ = [
  [
    "Which model provides virtual machines, storage and networking as a service?",
    ["SaaS", "IaaS", "DNS", "HTTP"],
    1,
    "Infrastructure as a Service supplies fundamental computing resources such as virtual machines, storage and networks.",
  ],
  [
    "In a distributed system, what does replication primarily improve?",
    ["Availability", "Screen resolution", "File compression", "Keyboard speed"],
    0,
    "Keeping copies of data across nodes improves resilience and availability when an individual node fails.",
  ],
  [
    "Which protocol converts domain names into IP addresses?",
    ["FTP", "SMTP", "DNS", "SSH"],
    2,
    "The Domain Name System resolves human-friendly domain names to IP addresses.",
  ],
  [
    "What is the main purpose of a load balancer?",
    [
      "Encrypt disks",
      "Compile programs",
      "Create backups",
      "Distribute requests",
    ],
    3,
    "A load balancer distributes incoming traffic across healthy servers to improve reliability and capacity.",
  ],
  [
    "Which property means independent nodes continue despite a node failure?",
    ["Fault tolerance", "Polymorphism", "Compression", "Indexing"],
    0,
    "Fault tolerance helps a system remain operational even when some components fail.",
  ],
  [
    "A virtual machine is most directly managed by a _____.",
    ["Router", "Hypervisor", "Browser", "Text editor"],
    1,
    "A hypervisor allocates physical resources to virtual machines and manages their isolation.",
  ],
  [
    "Which deployment model combines private and public cloud resources?",
    ["Public", "Community", "Hybrid", "Local-only"],
    2,
    "A hybrid cloud connects private and public cloud environments so workloads and data can use both.",
  ],
  [
    "Which of these is an example of horizontal scaling?",
    [
      "Add more servers",
      "Increase CPU per server",
      "Upgrade one SSD",
      "Reduce network speed",
    ],
    0,
    "Horizontal scaling increases capacity by adding more instances rather than upgrading an existing instance.",
  ],
  [
    "What does eventual consistency mean?",
    [
      "No updates are allowed",
      "Every read must be instant",
      "All devices share RAM",
      "Replicas converge over time",
    ],
    3,
    "If updates stop, replicas in an eventually consistent system are expected to converge to the same value.",
  ],
  [
    "What is the primary role of a container image?",
    [
      "Share passwords",
      "Package an app and dependencies",
      "Assign IP addresses",
      "Measure latency",
    ],
    1,
    "A container image packages an application and its runtime dependencies into a portable filesystem and configuration.",
  ],
].map(([question, options, correct, explanation]) => ({
  question,
  options,
  correct,
  explanation,
}));
const demoDeck = {
  id: "demo",
  title: "Distributed & Cloud Computing",
  questions: demoQ,
  provider: "Demo",
  created: 0,
};
function go(page, replace = false) {
  if (!signedIn && !["home", "game", "result"].includes(page)) {
    page = "home";
    replace = false;
  }
  if (loadController) {
    loadController.abort();
    loadController = null;
  }
  cancelAnimationFrame(frame);
  if (game) {
    game = null;
  }
  currentPage = page;
  document.body.classList.toggle("playing", page === "game");
  $$("[data-page]").forEach((b) =>
    b.classList.toggle(
      "active",
      b.dataset.page === page ||
        (b.dataset.page === "home" &&
          ["config", "game", "result", "loading"].includes(page)),
    ),
  );
  if (!replace && ["home", "library", "progress"].includes(page)) {
    history.replaceState(null, "", "#" + page);
  }
  if (page === "home") {
    pending = null;
    home();
  } else if (page === "library") library();
  else if (page === "progress") progress();
  else if (page === "config") config();
  else if (page === "game") gameScreen();
  else if (page === "result") result();
  window.scrollTo(0, 0);
}
function confirmDialog(title, message, yes, action) {
  const dialog = $("#dialog");
  $("#dialog-content").innerHTML =
    "<h2>" +
    esc(title) +
    "</h2><p>" +
    esc(message) +
    '</p><div class="dialog-actions"><button class="btn secondary" id="dialog-no">Cancel</button><button class="btn primary" id="dialog-yes">' +
    esc(yes) +
    "</button></div>";
  $("#dialog-no").onclick = () => dialog.close();
  $("#dialog-yes").onclick = () => {
    dialog.close();
    action();
  };
  dialog.showModal();
}
function nav(page) {
  if (page === "game") return;
  if (currentPage === "game") {
    pauseGame(true);
    confirmDialog(
      "Leave this game?",
      "Your unfinished attempt will not be saved.",
      "Leave game",
      () => go(page),
    );
    return;
  }
  pending = null;
  go(page);
}
$$("[data-page]").forEach((b) => (b.onclick = () => nav(b.dataset.page)));
$(".brand").onclick = (e) => {
  e.preventDefault();
  nav("home");
};
// Profile settings. Keep provider credentials in this page's memory only.
const profileButton = $("#profile");
if (signedIn && profileButton) {
  profileButton.setAttribute("aria-label", "Profile and settings");
  profileButton.setAttribute("aria-haspopup", "dialog");
  profileButton.title = "Profile and settings";
}
const prefsKey = "quizfall-preferences-" + initial.account;
const demoSettings = Object.freeze({ count: 10, lives: 3, speed: 1 });
const defaultGame = { ...demoSettings };
if (signedIn)
  try {
    const saved = JSON.parse(localStorage.getItem(prefsKey) || "{}");
    if ([10, 20, 30, 50].includes(saved.count)) defaultGame.count = saved.count;
    if ([3, 5, 7].includes(saved.lives)) defaultGame.lives = saved.lives;
    if (
      Number.isFinite(saved.speed) &&
      saved.speed >= 0.005 &&
      saved.speed <= 2
    )
      defaultGame.speed = saved.speed;
  } catch {}
let credentials = {},
  selectedModel = "auto";
const preferences = document.createElement("dialog");
preferences.id = "preferences";
preferences.setAttribute("aria-labelledby", "prefs-title");
if (signedIn) document.body.append(preferences);
const style = document.createElement("style");
style.textContent = `
#preferences{box-sizing:border-box;width:min(460px,94vw);max-height:90dvh;overflow:auto;background:#10251c;color:#f3faf6;border:1px solid #355944;border-radius:20px;padding:clamp(16px,4vw,26px);margin:auto;overscroll-behavior:contain}
#preferences::backdrop{background:#030d09bb;backdrop-filter:blur(4px)}
#preferences .pref-row{display:flex;align-items:center;justify-content:space-between;gap:10px}
#preferences h2{font-size:1.3rem;margin:0;overflow-wrap:anywhere}
#preferences .pref-menu{display:grid;gap:10px;margin-top:20px}
#preferences .pref-menu>*{display:flex;justify-content:space-between;text-decoration:none;align-items:center;text-align:left;gap:12px;padding:14px;background:#183629;color:inherit;border:1px solid #355944;border-radius:12px;font:inherit;cursor:pointer}
#preferences .pref-menu>*:hover{border-color:#67df98}
#preferences small{display:block;font-size:.8rem;color:#b0c5b9;margin-top:5px}
#preferences .pref-close{background:transparent;color:inherit;border:0;font-size:1.6rem;cursor:pointer;padding:5px 10px}
#preferences .keys{margin:14px 0;min-width:0}
#preferences .field{margin:15px 0}
#preferences .keybox input{min-width:0}
#preferences .pref-actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:16px}
#preferences .pref-actions>*{flex:1}
#preferences .pref-menu strong{font-size:.96rem}
#preferences select{max-width:100%}
#ai-shortcut{display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%;padding:12px 0;background:none;border:0;color:inherit;font:inherit;cursor:pointer;text-align:left}
#ai-shortcut span:last-child{color:#7ce1a0;font-weight:600}
#profile .avatar{display:inline-flex;align-items:center;justify-content:center}
`;
if (signedIn) document.head.append(style);
const configuredNames = () =>
  providers
    .filter((p) => credentials[p.id])
    .map((p) => p.name)
    .join(", ");
function updateSummary() {
  const summary = $("#ai-summary");
  if (summary)
    summary.textContent = configuredNames() || "AI provider required";
}
function prefHeader(title) {
  return (
    '<div class="pref-row"><h2 id="prefs-title">' +
    esc(title) +
    '</h2><button class="pref-close" aria-label="Close settings">×</button></div>'
  );
}
function showPreferences(markup) {
  if (!signedIn) return;
  preferences.innerHTML = markup;
  $(".pref-close", preferences).onclick = () => preferences.close();
  if (!preferences.open) preferences.showModal();
  preferences.scrollTop = 0;
  $(".pref-close", preferences).focus();
}
preferences.onclose = () => {
  if (!preferences.open) preferences.replaceChildren();
};
function openProfile() {
  if (!signedIn || !profileButton) return;
  showPreferences(
    prefHeader(profileButton.lastElementChild.textContent) +
      '<div class="pref-menu"><button id="ai-prefs"><span><strong>AI settings</strong><small>' +
      esc(configuredNames() || "API keys and model") +
      "</small></span>›</button>" +
      '<button id="game-prefs"><span><strong>Game defaults</strong><small>' +
      defaultGame.count +
      " questions · " +
      defaultGame.lives +
      " lives · " +
      defaultGame.speed +
      "×</small></span>›</button>" +
      '<button id="my-decks">My notes <span>›</span></button><button id="my-progress">Progress <span>›</span></button>' +
      '<button id="account-logout">Sign out</button></div>',
  );
  $("#ai-prefs").onclick = openAI;
  $("#game-prefs").onclick = openGameDefaults;
  $("#my-decks").onclick = () => {
    preferences.close();
    nav("library");
  };
  $("#my-progress").onclick = () => {
    preferences.close();
    nav("progress");
  };
  $("#account-logout").onclick = () => {
    preferences.close();
    confirmDialog(
      "Sign out of QuizFall?",
      "Your saved quizzes and scores will stay with your account.",
      "Sign out",
      () => session.submit(),
    );
  };
}
if (signedIn && profileButton) profileButton.onclick = openProfile;
function openGameDefaults() {
  if (!signedIn) return;
  showPreferences(
    prefHeader("Game defaults") +
      '<p class="muted small">Saved on this device for future rounds.</p>' +
      '<div class="field"><label for="pref-count">Question count</label><select id="pref-count">' +
      [10, 20, 30, 50].map((n) => "<option>" + n + "</option>").join("") +
      "</select></div>" +
      '<div class="field"><label for="pref-lives">Lives</label><select id="pref-lives"><option>3</option><option>5</option><option>7</option></select></div>' +
      '<div class="field"><label for="pref-speed">Game speed · <output id="pref-rate"></output></label><input class="slider" type="range" id="pref-speed" min="0.005" max="2" step="0.005"></div>' +
      '<div class="pref-actions"><button class="btn outline" id="prefs-back">Back</button><button class="btn primary" id="prefs-save">Save defaults</button></div>',
  );
  $("#pref-count").value = defaultGame.count;
  $("#pref-lives").value = defaultGame.lives;
  const speed = $("#pref-speed");
  speed.value = defaultGame.speed;
  speed.oninput = () => ($("#pref-rate").textContent = speed.value + "×");
  speed.oninput();
  $("#prefs-back").onclick = openProfile;
  $("#prefs-save").onclick = () => {
    defaultGame.count = Number($("#pref-count").value);
    defaultGame.lives = Number($("#pref-lives").value);
    defaultGame.speed = Number(speed.value);
    preferences.close();
    try {
      localStorage.setItem(prefsKey, JSON.stringify(defaultGame));
      toast("Game defaults saved for future rounds.");
    } catch {
      toast("Defaults applied for this page only.");
    }
  };
}
function openAI() {
  if (!signedIn) return;
  showPreferences(
    prefHeader("AI settings") +
      '<fieldset class="keys"><legend>Your AI API keys</legend><p>Only the providers you configure can receive your note. Their API charges may apply. Keys stay in memory until you clear them or reload. They are sent to QuizFall for generation only.</p>' +
      providers
        .map(
          (p) =>
            '<div class="keyrow"><label class="label" for="key-' +
            p.id +
            '">' +
            p.name +
            ' API key</label><div class="keybox"><input id="key-' +
            p.id +
            '" type="password" placeholder="Your ' +
            p.name +
            ' key" autocomplete="new-password" spellcheck="false" maxlength="512"><button type="button" data-show="' +
            p.id +
            '" aria-label="Show ' +
            p.name +
            ' key">Show</button></div></div>',
        )
        .join("") +
      '</fieldset><div class="field"><label for="model">AI model</label><select id="model"><option value="auto">Auto (best available)</option>' +
      providers
        .map(
          (p) =>
            '<optgroup label="' +
            p.name +
            '">' +
            p.models
              .map(
                ([id, label]) =>
                  '<option value="' +
                  p.id +
                  ":" +
                  id +
                  '" disabled>' +
                  label +
                  "</option>",
              )
              .join("") +
            "</optgroup>",
        )
        .join("") +
      '</select><span class="small muted">Models unlock when you enter their provider key.</span></div>' +
      '<div class="pref-actions"><button class="btn outline" id="clear-api">Clear keys</button><button class="btn primary" id="use-api">Apply settings</button></div>',
  );
  for (const p of providers) $("#key-" + p.id).value = credentials[p.id] || "";
  providers.forEach((p) => {
    $("#key-" + p.id).oninput = updateModels;
  });
  function updateModels() {
    const select = $("#model");
    for (const opt of select.options) {
      if (opt.value === "auto") continue;
      const pid = opt.value.split(":")[0];
      opt.disabled = !$("#key-" + pid).value.trim();
    }
    if (select.selectedOptions[0]?.disabled) select.value = "auto";
  }
  $$("[data-show]").forEach(
    (b) =>
      (b.onclick = () => {
        const el = $("#key-" + b.dataset.show);
        el.type = el.type === "password" ? "text" : "password";
        b.textContent = el.type === "password" ? "Show" : "Hide";
        b.setAttribute(
          "aria-label",
          b.textContent + " " + b.dataset.show + " key",
        );
      }),
  );
  $("#model").value = selectedModel;
  updateModels();
  function applyKeys(keys, model) {
    credentials = keys;
    selectedModel = model;
    updateSummary();
    preferences.close();
    toast(
      configuredNames()
        ? "AI settings applied for this page."
        : "API keys cleared.",
    );
  }
  $("#clear-api").onclick = () => applyKeys({}, "auto");
  $("#use-api").onclick = () => {
    updateModels();
    applyKeys(
      Object.fromEntries(
        providers.map((p) => [p.id, $("#key-" + p.id).value.trim()]),
      ),
      $("#model").value,
    );
  };
}
window.addEventListener("pagehide", () => {
  credentials = {};
  selectedModel = "auto";
  if (preferences.open) preferences.close();
  preferences.replaceChildren();
  updateSummary();
});
window.addEventListener("hashchange", () => {
  const p = location.hash.slice(1);
  if (["home", "library", "progress"].includes(p) && p !== currentPage) nav(p);
});
// Upload and configuration
function startDemo() {
  pending = null;
  activeDeck = demoDeck;
  settings = signedIn ? { ...defaultGame } : { ...demoSettings };
  go(signedIn ? "config" : "game");
}
function guestHome() {
  app.innerHTML = `
    <div class="wrap">
      <section class="hero">
        <h1>Learn by <span class="gold">playing.</span></h1>
        <p>Try QuizFall's falling-answer game. Sign in to create games from your own study notes.</p>
      </section>
      <div class="config" style="margin-inline:auto">
        <section class="panel demo">
          <div class="demo-art" aria-hidden="true">
            <div class="demo-art-header"><span>SCORE 40</span><span class="gold">♥ ♥ ♥</span></div>
            <div class="demo-question">Which service resolves domain names?</div>
            <span class="floating" style="left:6%;top:44%">A. FTP</span>
            <span class="floating" style="left:31%;top:60%">B. DNS</span>
            <span class="floating" style="left:60%;top:37%">C. SSH</span>
            <span class="floating" style="right:4%;top:64%">D. HTTP</span>
            <div class="demo-basket"></div>
          </div>
          <div class="demo-content">
            <h2>Demo test</h2>
            <p>10 sample questions · 3 lives · No API key required.</p>
            <button class="btn primary wide" id="demo-play">Play demo</button>
          </div>
        </section>
        <div class="how">
          <div class="how-item"><span class="how-icon">↔</span><div><strong>Catch the correct answers</strong>Move the basket using the arrow keys or on-screen controls.</div></div>
        </div>
      </div>
    </div>`;
  $("#demo-play").onclick = startDemo;
}
function home() {
  activeDeck = null;
  if (!signedIn) {
    guestHome();
    return;
  }
  app.innerHTML =
    '<div class="wrap"><section class="hero"><h1>Turn your notes into a <span class="gold">game.</span></h1><p>Upload a PDF or image, generate questions with your AI provider, and catch the right answers to learn as you play.</p></section><div class="layout"><section class="panel"><div class="section-title"><h2>Create a new game</h2></div><form id="upload-form"><div class="field"><label for="title">Document title</label><input id="title" placeholder="e.g. Chapter 1 — Distributed Systems" maxlength="120" required></div><div class="field"><label for="file">Study note</label><label class="upload" id="drop"><span class="upload-icon">PDF</span><span class="filename" id="filename">Choose a PDF or image</span><span class="muted small">PDF, PNG, JPEG or WebP · up to 8 MB</span><input id="file" type="file" accept=".pdf,application/pdf,image/png,image/jpeg,image/webp" required aria-label="Choose a PDF or image"></label></div><button type="button" id="ai-shortcut"><span id="ai-summary"></span><span>AI settings ›</span></button><div id="error" aria-live="polite"></div><button type="submit" class="btn primary wide">Configure &amp; Play</button></form></section><aside><section class="panel demo"><div class="demo-art" aria-hidden="true"><div class="demo-art-header"><span>SCORE  40</span><span class="gold">♥ ♥ ♥</span></div><div class="demo-question">Which service resolves domain names?</div><span class="floating" style="left:6%;top:44%">A. FTP</span><span class="floating" style="left:31%;top:60%">B. DNS</span><span class="floating" style="left:60%;top:37%">C. SSH</span><span class="floating" style="right:4%;top:64%">D. HTTP</span><div class="demo-basket"></div></div><div class="demo-content"><h2>Try a practice round</h2><p>10 sample questions about distributed and cloud computing. No PDF or API key required.</p><button class="btn outline wide" id="demo-play">Play demo</button></div></section><div class="how"><div class="how-item"><span class="how-icon">↔</span><div><strong>Catch the right answer</strong>Move the basket with arrow keys or touch controls.</div></div><div class="how-item"><span class="how-icon">♥</span><div><strong>Make every life count</strong>Wrong answers and missed blocks cost a life.</div></div><div class="how-item"><span class="how-icon">✓</span><div><strong>Learn from your mistakes</strong>Review explanations and track revision progress.</div></div></div></aside></div></div>';
  $("#ai-shortcut").onclick = openAI;
  updateSummary();
  let file = null;
  const assign = (f) => {
    if (!f) return;
    file = f;
    $("#filename").textContent = f.name;
    if (!$("#title").value)
      $("#title").value = f.name
        .replace(/\.[^.]+$/, "")
        .replace(/[_-]+/g, " ")
        .slice(0, 120);
  };
  $("#file").onchange = (e) => assign(e.target.files[0]);
  $("#drop").ondragover = (e) => {
    e.preventDefault();
    $("#drop").classList.add("drag");
  };
  $("#drop").ondragleave = () => $("#drop").classList.remove("drag");
  $("#drop").ondrop = (e) => {
    e.preventDefault();
    $("#drop").classList.remove("drag");
    const f = e.dataTransfer.files[0];
    if (f) {
      assign(f);
      try {
        $("#file").files = e.dataTransfer.files;
      } catch {
        $("#file").required = false;
      }
    }
  };
  $("#upload-form").onsubmit = (e) => {
    e.preventDefault();
    const keys = credentials;
    const error = (s) => {
      $("#error").innerHTML = '<div class="notice error">' + esc(s) + "</div>";
    };
    if (!$("#title").value.trim()) {
      error("Enter a document title.");
      return;
    }
    if (!file) {
      error("Choose a PDF or image first.");
      return;
    }
    if (file.size > 8 * 1024 * 1024) {
      error("The file is too large. Select a file under 8 MB.");
      return;
    }
    if (
      !/\.(pdf|png|jpe?g|webp)$/i.test(file.name) &&
      !["application/pdf", "image/png", "image/jpeg", "image/webp"].includes(
        file.type,
      )
    ) {
      error("Select a PDF, PNG, JPEG or WebP image.");
      return;
    }
    if (!Object.values(keys).some(Boolean)) {
      openAI();
      return;
    }
    pending = {
      title: $("#title").value.trim(),
      file,
    };
    activeDeck = null;
    settings = { ...defaultGame };
    go("config");
  };
  $("#demo-play").onclick = startDemo;
}
function config() {
  if (!signedIn) {
    go("home");
    return;
  }
  const title = activeDeck?.title || pending?.title || "Practice";
  const available = activeDeck?.questions.length;
  if (!pending && !activeDeck) {
    go("home");
    return;
  }
  if (available) settings.count = Math.min(settings.count, available);
  app.innerHTML =
    '<div class="wrap config"><div class="heading-row"><div><h1>Ready for <span class="gold">launch?</span></h1><p class="muted">' +
    esc(title) +
    '</p></div><button class="btn outline" id="back">Back</button></div><section class="panel"><h2 style="margin-bottom:22px">Game settings</h2><p class="choice-label">Question count</p><div class="choice-row">' +
    (available
      ? [
          ...new Set(
            [10, 20, 30, 50].filter((n) => n <= available).concat(available),
          ),
        ]
      : [10, 20, 30, 50]
    )
      .map(
        (n) =>
          '<button type="button" class="choice ' +
          (settings.count === n ? "active" : "") +
          '" data-count="' +
          n +
          '" ' +
          (available && n > available ? "disabled" : "") +
          ">" +
          n +
          " MCQs</button>",
      )
      .join("") +
    "</div>" +
    (available
      ? '<p class="small muted" style="margin:-14px 0 20px">' +
        available +
        " questions available" +
        (available < 10 ? " — all will be used." : ".") +
        "</p>"
      : "") +
    '<p class="choice-label">Lives (attempt limit)</p><div class="choice-row lives">' +
    [3, 5, 7]
      .map(
        (n) =>
          '<button type="button" class="choice ' +
          (settings.lives === n ? "active" : "") +
          '" data-lives="' +
          n +
          '">' +
          n +
          ' <span class="gold">♥</span></button>',
      )
      .join("") +
    '</div><div class="range-line"><label class="choice-label" for="speed">Game speed multiplier</label><output id="speed-value">' +
    settings.speed.toFixed(2) +
    'x</output></div><input class="slider" id="speed" type="range" min="0.005" max="2" step="0.005" value="' +
    settings.speed +
    '"><div class="range-labels"><span>Slow &amp; steady</span><span>Lightning</span></div><div id="config-error" aria-live="polite"></div><button class="btn primary wide" id="launch">' +
    (pending ? "Generate questions &amp; start" : "Start game") +
    "</button></section></div>";
  $("#back").onclick = () => {
    pending = null;
    go(activeDeck && activeDeck.id !== "demo" ? "library" : "home");
  };
  $$("[data-count]").forEach(
    (b) =>
      (b.onclick = () => {
        settings.count = Number(b.dataset.count);
        $$("[data-count]").forEach((x) =>
          x.classList.toggle("active", x === b),
        );
      }),
  );
  $$("[data-lives]").forEach(
    (b) =>
      (b.onclick = () => {
        settings.lives = Number(b.dataset.lives);
        $$("[data-lives]").forEach((x) =>
          x.classList.toggle("active", x === b),
        );
      }),
  );
  $("#speed").oninput = (e) => {
    settings.speed = Number(e.target.value);
    $("#speed-value").textContent = settings.speed.toFixed(2) + "x";
  };
  $("#launch").onclick = () => (pending ? generate() : go("game"));
}
async function generate() {
  if (!signedIn) return go("home");
  if (!pending) return;
  if (!configuredNames()) return openAI();
  const job = pending;
  currentPage = "loading";
  const controller = new AbortController();
  loadController = controller;
  app.innerHTML =
    '<div class="wrap config"><section class="panel loading"><div class="spinner"></div><h2>Preparing your game</h2><p class="muted">Generating questions from your study note…</p><button class="btn outline" id="cancel-generation">Cancel</button></section></div>';
  $("#cancel-generation").onclick = () => {
    controller.abort();
    loadController = null;
    go("config");
  };
  const body = new FormData();
  body.set("file", job.file);
  body.set("title", job.title);
  body.set("count", String(settings.count));
  body.set("llm_model", selectedModel.split(":").pop());
  for (const [provider, key] of Object.entries(credentials)) {
    if (key) body.set(provider + "_api_key", key);
  }
  try {
    const { deck, model } = await post("create", body, controller.signal);
    if (controller.signal.aborted) return;
    pending = null;
    data.decks.unshift(deck);
    activeDeck = await loadDeck(deck, controller.signal);
    if (controller.signal.aborted) return;
    loadController = null;
    const count = activeDeck.questions.length;
    toast(
      model +
        " generated " +
        count +
        " of " +
        settings.count +
        " requested questions.",
    );
    settings.count = Math.min(settings.count, count);
    go("game");
  } catch (e) {
    if (controller.signal.aborted) return;
    loadController = null;
    if (!pending) {
      go("library");
      toast(e.message);
      return;
    }
    go("config");
    $("#config-error").innerHTML =
      '<div class="notice error">' + esc(e.message) + "</div>";
  }
}
function library() {
  if (!signedIn) return go("home");
  app.innerHTML =
    '<div class="wrap"><div class="heading-row"><div><h1>My <span class="gold">notes</span></h1><p class="muted">Replay your saved questions without using another API key.</p></div><button class="btn primary" id="new-note">New note</button></div><div id="decks">' +
    (data.decks.length
      ? '<div class="deck-grid">' +
        data.decks
          .map(
            (d) =>
              '<section class="panel deck"><div class="icon">PDF</div><div><h3>' +
              esc(d.title) +
              '</h3><p class="muted small">' +
              d.count +
              " questions · " +
              new Date(d.created).toLocaleDateString() +
              '</p></div><div class="actions"><button class="btn primary" data-deck="' +
              esc(d.id) +
              '">Play</button><button class="btn outline" data-delete="' +
              esc(d.id) +
              '" aria-label="Delete ' +
              esc(d.title) +
              '">Delete</button></div></section>',
          )
          .join("") +
        "</div>"
      : '<section class="panel empty"><h2>No notes yet</h2><p class="muted">Upload a document to create your first quiz.</p><button class="btn outline" id="empty-upload">Create game</button></section>') +
    "</div></div>";
  $("#new-note").onclick = () => go("home");
  if ($("#empty-upload")) $("#empty-upload").onclick = () => go("home");
  $$("[data-deck]").forEach(
    (b) =>
      (b.onclick = () =>
        replay(data.decks.find((d) => d.id === b.dataset.deck))),
  );
  $$("[data-delete]").forEach(
    (b) =>
      (b.onclick = () => {
        const deck = data.decks.find((d) => d.id === b.dataset.delete);
        confirmDialog(
          "Delete this note?",
          "Remove “" +
            deck.title +
            "”, its saved questions, original upload if present and associated scores permanently?",
          "Delete note",
          async () => {
            const form = new FormData();
            form.set("id", deck.id);
            try {
              await post("remove", form);
              data.decks = data.decks.filter((d) => d.id !== deck.id);
              data.attempts = data.attempts.filter((a) => a.deckId !== deck.id);
              if (currentPage === "library") library();
            } catch (e) {
              toast(e.message);
            }
          },
        );
      }),
  );
}
// Game loop and input controls
function shuffle(items) {
  const a = [...items];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
function gameScreen() {
  if (!signedIn && activeDeck !== demoDeck) return go("home");
  if (!activeDeck?.questions?.length) {
    go("home");
    return;
  }
  game = {
    questions: shuffle(activeDeck.questions).slice(0, settings.count),
    index: 0,
    lives: settings.lives,
    score: 0,
    logs: [],
    answers: [],
    speed: settings.speed,
    x: 0.5,
    held: 0,
    blocks: [],
    phase: "fall",
    paused: false,
    lastTime: performance.now(),
    delay: 0,
    arena: null,
    feedback: null,
    finish: false,
  };
  app.innerHTML =
    '<div class="game-wrap"><div class="game-head"><button class="btn outline" id="quit">Exit</button><h2>' +
    esc(activeDeck.title) +
    '</h2><span class="pill">QuizFall</span></div><div class="hud"><div><span class="hud-label">SCORE</span><strong id="score">0</strong></div><div><span class="hud-label">QUESTION</span><strong id="progress-number">1 / ' +
    game.questions.length +
    '</strong></div><div><span class="hud-label">LIVES</span><span class="hearts" id="hearts">' +
    "♥".repeat(game.lives) +
    '</span></div></div><div class="question-panel" id="question"></div><div class="arena" id="arena" aria-label="Falling answer game"><div class="lane" style="left:0"></div><div class="lane" style="left:25%"></div><div class="lane" style="left:50%"></div><div class="lane" style="left:75%"></div><div class="floor"></div><div class="basket" id="basket" role="img" aria-label="Player basket"></div><div class="feedback hidden" id="feedback" aria-live="polite"></div></div><div class="game-controls"><button class="btn secondary" id="left" aria-label="Move left">◀ &nbsp; Left</button><button class="btn secondary pause" id="pause">Ⅱ &nbsp; Pause</button><button class="btn secondary" id="right" aria-label="Move right">Right &nbsp; ▶</button></div>' +
    (signedIn
      ? '<div class="live-speed"><label for="live-speed">Game speed</label><input class="slider" id="live-speed" type="range" min="0.005" max="2" step="0.005" value="' +
        game.speed +
        '"><output id="live-speed-value">' +
        game.speed.toFixed(2) +
        "x</output></div>"
      : "") +
    '<p class="game-hint">Use ← → or A / D to move. Press Space or P to pause. Tap a lane to position the basket.</p></div>';
  game.arena = $("#arena");
  game.feedback = $("#feedback");
  $("#quit").onclick = () => {
    pauseGame(true);
    confirmDialog(
      "End this round?",
      "Your unfinished attempt will not be saved.",
      "End round",
      () => go("home"),
    );
  };
  $("#pause").onclick = () => pauseGame(!game.paused);
  if (signedIn)
    $("#live-speed").oninput = (e) => {
      if (game) {
        game.speed = Number(e.target.value);
        settings.speed = game.speed;
        $("#live-speed-value").textContent = game.speed.toFixed(2) + "x";
      }
    };
  function control(id, dir) {
    const el = $(id);
    el.onpointerdown = (e) => {
      e.preventDefault();
      if (!game || game.paused) return;
      game.held = dir;
      game.x = clamp(game.x + dir * 0.06, 0.09, 0.91);
      el.setPointerCapture(e.pointerId);
    };
    el.onpointerup =
      el.onpointercancel =
      el.onlostpointercapture =
        () => {
          if (game?.held === dir) game.held = 0;
        };
    el.onclick = (e) => {
      if (e.detail === 0 && game && !game.paused)
        game.x = clamp(game.x + dir * 0.1, 0.09, 0.91);
    };
  }
  control("#left", -1);
  control("#right", 1);
  const steer = (e) => {
    if (!game || game.paused || game.phase !== "fall") return;
    const r = game.arena.getBoundingClientRect();
    game.x = clamp((e.clientX - r.left) / r.width, 0.09, 0.91);
  };
  game.arena.onpointerdown = (e) => {
    if (e.target.closest(".feedback")) return;
    steer(e);
    game.arena.setPointerCapture(e.pointerId);
  };
  game.arena.onpointermove = (e) => {
    if (e.buttons === 1) steer(e);
  };
  nextQuestion();
  frame = requestAnimationFrame(tick);
}
const clamp = (x, min, max) => Math.max(min, Math.min(max, x));
document.addEventListener("keydown", (e) => {
  if (
    !game ||
    currentPage !== "game" ||
    $("#dialog").open ||
    e.target.closest("input,select,dialog")
  )
    return;
  let key = e.key.toLowerCase();
  if (["arrowleft", "arrowright", "a", "d", " ", "p"].includes(key)) {
    e.preventDefault();
    if (key === " " || key === "p") {
      if (!e.repeat) pauseGame(!game.paused);
    } else if (!game.paused) {
      game.held = ["arrowleft", "a"].includes(key) ? -1 : 1;
      if (!e.repeat) game.x = clamp(game.x + game.held * 0.04, 0.09, 0.91);
    }
  }
});
document.addEventListener("keyup", (e) => {
  if (!game) return;
  const k = e.key.toLowerCase();
  if (
    (["arrowleft", "a"].includes(k) && game.held === -1) ||
    (["arrowright", "d"].includes(k) && game.held === 1)
  )
    game.held = 0;
});
window.addEventListener("blur", () => {
  if (game) {
    game.held = 0;
    if (!game.paused && game.phase === "fall") pauseGame(true);
  }
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden && game && !game.paused) pauseGame(true);
});
function updateHud() {
  if (!game) return;
  $("#score").textContent = game.score;
  $("#hearts").textContent =
    "♥".repeat(Math.max(0, game.lives)) +
    "♡".repeat(Math.max(0, settings.lives - game.lives));
  $("#progress-number").textContent =
    Math.min(game.index + 1, game.questions.length) +
    " / " +
    game.questions.length;
}
function nextQuestion() {
  if (!game) return;
  if (game.lives <= 0 || game.index >= game.questions.length) {
    finishGame();
    return;
  }
  $$(".fall", game.arena).forEach((n) => n.remove());
  game.feedback.classList.add("hidden");
  game.phase = "fall";
  game.blocks = [];
  game.held = 0;
  game.lastTime = performance.now();
  const q = game.questions[game.index];
  $("#question").textContent = "Q" + (game.index + 1) + ". " + q.question;
  updateHud();
  const opts = shuffle(q.options.map((answer, i) => ({ answer, i })));
  opts.forEach((o, lane) => {
    const el = document.createElement("div");
    el.className = "fall";
    el.style.left = lane * 25 + 1 + "%";
    el.innerHTML =
      "<strong>" +
      ["A", "B", "C", "D"][lane] +
      "</strong><span>" +
      esc(o.answer) +
      "</span>";
    game.arena.append(el);
    game.blocks.push({
      el,
      lane,
      index: o.i,
      y: -el.offsetHeight - 8 - lane * 10,
      rate: 1 + Math.random() * 0.09,
    });
    el.style.transform =
      "translateY(" + (-el.offsetHeight - 8 - lane * 10) + "px)";
  });
}
function drawBasket() {
  const arena = game.arena;
  $("#basket").style.transform =
    "translateX(" + (game.x - 0.09) * arena.clientWidth + "px)";
}
function tick(t) {
  if (!game || currentPage !== "game") return;
  const g = game;
  const dt = Math.min(0.05, Math.max(0, (t - g.lastTime) / 1000));
  g.lastTime = t;
  if (!g.paused) {
    if (g.phase === "fall") {
      g.x = clamp(g.x + g.held * 0.67 * dt, 0.09, 0.91);
      const h = g.arena.clientHeight;
      let caught = null,
        alive = 0;
      for (const b of g.blocks) {
        b.y += Math.max(0.005, g.speed) * Math.max(27, h / 10.5) * b.rate * dt;
        b.el.style.transform = "translateY(" + b.y + "px)";
        const bottom = b.y + b.el.offsetHeight;
        const center = (b.lane + 0.5) / 4;
        const horizontal = Math.abs(center - g.x) < 0.12;
        if (horizontal && bottom >= h - 41 && b.y < h - 18 && caught === null)
          caught = b;
        if (b.y < h + 5) alive++;
      }
      if (caught !== null) resolveAnswer(caught.index);
      else if (alive === 0) resolveAnswer(null);
    } else if (g.phase === "feedback") {
      g.delay -= dt;
      if (g.delay <= 0) {
        g.index++;
        nextQuestion();
      }
    }
  }
  if (game) {
    drawBasket();
    frame = requestAnimationFrame(tick);
  }
}
function resolveAnswer(selected) {
  if (!game || game.phase !== "fall") return;
  const g = game;
  const q = g.questions[g.index];
  const correct = selected === q.correct;
  g.phase = "feedback";
  g.held = 0;
  g.delay = 3;
  if (correct) g.score += 10;
  else g.lives--;
  g.answers.push({ id: q.id, selected });
  g.logs.push({
    question: q.question,
    selected: selected === null ? null : q.options[selected],
    correct: q.options[q.correct],
    status: correct ? "Correct" : selected === null ? "Missed" : "Wrong",
    explanation: q.explanation,
  });
  updateHud();
  g.feedback.innerHTML =
    '<strong style="color:' +
    (correct ? "var(--lime)" : "var(--danger)") +
    '">' +
    (correct ? "Correct! +10" : selected === null ? "Missed!" : "Incorrect!") +
    '</strong><p><strong style="font-size:1.05rem">' +
    esc(q.options[q.correct]) +
    '</strong></p><p class="small">' +
    esc((q.explanation || "").slice(0, 140)) +
    '</p><button id="next-question" class="btn secondary">' +
    (g.index === g.questions.length - 1 || g.lives <= 0
      ? "See results"
      : "Next question") +
    "</button>";
  g.feedback.classList.remove("hidden");
  $("#next-question").onclick = () => {
    if (game && game.phase === "feedback") game.delay = 0;
  };
}
function pauseGame(value) {
  if (!game || game.paused === value) return;
  game.paused = value;
  game.held = 0;
  $("#pause").textContent = value ? "▶ Resume" : "Ⅱ Pause";
  if (value) {
    game.priorFeedback = game.feedback.innerHTML;
    game.priorHidden = game.feedback.classList.contains("hidden");
    game.feedback.innerHTML =
      '<strong class="gold">Game paused</strong><p>Take your time. Your round will continue when you resume.</p><button class="btn primary" id="resume-game">Resume game</button>';
    game.feedback.classList.remove("hidden");
    $("#resume-game").onclick = () => pauseGame(false);
  } else if (game.priorFeedback !== undefined) {
    game.feedback.innerHTML = game.priorFeedback;
    game.feedback.classList.toggle("hidden", game.priorHidden);
    game.priorFeedback = undefined;
    if ($("#next-question"))
      $("#next-question").onclick = () => {
        if (game) game.delay = 0;
      };
    game.lastTime = performance.now();
  }
}
function finishGame() {
  if (!game || game.finish) return;
  game.finish = true;
  const g = game;
  const correct = g.logs.filter((x) => x.status === "Correct").length;
  const attempted = g.logs.length;
  const accuracy = attempted ? Math.round((correct / attempted) * 100) : 0;
  lastResult = {
    id: uid(),
    deckId: activeDeck.id,
    title: activeDeck.title,
    score: g.score,
    correct,
    wrong: g.logs.filter((x) => x.status === "Wrong").length,
    missed: g.logs.filter((x) => x.status === "Missed").length,
    attempted,
    total: g.questions.length,
    accuracy,
    logs: g.logs,
    created: Date.now(),
    lives: g.lives,
  };
  if (!signedIn) {
    go("result");
    return;
  }
  const attempt = lastResult;
  data.attempts.unshift(attempt);
  if (activeDeck.id === "demo") {
    try {
      localStorage.setItem(
        demoKey,
        JSON.stringify(
          data.attempts.filter((a) => a.deckId === "demo").slice(0, 50),
        ),
      );
    } catch {
      toast("Practice history is available in this tab only.");
    }
  } else {
    post("score", {
      pdf_id: Number(activeDeck.id),
      total: g.questions.length,
      lives: settings.lives,
      answers: g.answers,
    })
      .then((saved) => Object.assign(attempt, saved))
      .catch(() =>
        toast(
          "This score could not be saved. It is available until you reload.",
        ),
      );
  }
  go("result");
}
// Results, answer review and revision dashboard
function result() {
  if (!lastResult) {
    go("home");
    return;
  }
  const r = lastResult;
  app.innerHTML =
    '<div class="wrap result"><div class="heading-row"><div><h1>Game <span class="gold">over!</span></h1><p class="muted">' +
    esc(r.title) +
    '</p></div></div><section class="panel result-card"><span class="pill">' +
    (r.lives > 0 ? "Round complete" : "Out of lives") +
    '</span><div class="score-num" style="margin-top:23px">' +
    r.score +
    '</div><p class="muted">Final score</p><div class="stats"><div><strong class="gold">' +
    r.accuracy +
    '%</strong><span class="muted small">Accuracy</span></div><div><strong class="green">' +
    r.correct +
    '</strong><span class="muted small">Correct</span></div><div><strong style="color:var(--danger)">' +
    (r.wrong + r.missed) +
    '</strong><span class="muted small">Wrong / missed</span></div></div><p class="muted small" style="margin-bottom:24px">' +
    r.attempted +
    " of " +
    r.total +
    " questions attempted" +
    (r.attempted < r.total
      ? " · " + (r.total - r.attempted) + " not reached"
      : "") +
    '</p><div class="result-actions"><button class="btn primary" id="retest">Re-test</button><button class="btn secondary" id="review">Review answers</button><button class="btn outline" id="new-doc">' +
    (signedIn ? "New document" : "Back to demo") +
    '</button></div></section><section class="review hidden" id="review-section"><h2>Test review</h2>' +
    r.logs
      .map(
        (l, i) =>
          '<article class="panel"><h3><span style="color:' +
          (l.status === "Correct" ? "var(--lime)" : "var(--danger)") +
          '">' +
          (l.status === "Correct" ? "✓" : "×") +
          "</span> " +
          (i + 1) +
          ". " +
          esc(l.question) +
          "</h3><p>Your answer: <strong>" +
          esc(l.selected ?? "Missed") +
          '</strong></p><p>Correct answer: <strong class="green">' +
          esc(l.correct) +
          '</strong></p><p class="explanation">' +
          esc(l.explanation) +
          "</p></article>",
      )
      .join("") +
    "</section></div>";
  $("#retest").onclick = () => {
    const deck =
      r.deckId === "demo"
        ? demoDeck
        : data.decks.find((d) => d.id === r.deckId);
    if (!deck) {
      toast("This question deck was deleted.");
      return;
    }
    replay(deck);
  };
  $("#review").onclick = () => {
    const sec = $("#review-section");
    const hidden = sec.classList.toggle("hidden");
    $("#review").textContent = hidden ? "Review answers" : "Hide review";
    if (!hidden) sec.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  $("#new-doc").onclick = () => go("home");
}
const dayKey = (t) => {
  const d = new Date(t);
  return d.getFullYear() + "-" + (d.getMonth() + 1) + "-" + d.getDate();
};
function progress() {
  if (!signedIn) return go("home");
  const attempts = data.attempts;
  if (!attempts.length) {
    app.innerHTML =
      '<div class="wrap"><div class="heading-row"><div><h1>Progress <span class="gold">dashboard</span></h1><p class="muted">Track your learning and chapter revision.</p></div></div><section class="panel empty"><h2>No activity recorded yet</h2><p class="muted">Complete a round to see your accuracy and revision advice.</p><button class="btn primary" id="play-now">Play now</button></section></div>';
    $("#play-now").onclick = () => go("home");
    return;
  }
  const total = attempts.reduce((a, x) => a + x.attempted, 0),
    correct = attempts.reduce((a, x) => a + x.correct, 0),
    avg = total ? Math.round((100 * correct) / total) : 0;
  const activeDays = new Set(attempts.map((a) => dayKey(a.created))).size;
  const last = attempts[0]?.accuracy ?? 0,
    prev = attempts[1]?.accuracy,
    trend =
      prev === undefined
        ? "—"
        : (last - prev > 0 ? "+" : "") + (last - prev) + " pp";
  const days = Array.from({ length: 7 }, (_, i) => {
    const d = new Date();
    d.setDate(d.getDate() - 6 + i);
    const a = attempts.filter((x) => dayKey(x.created) === dayKey(d));
    const n = a.reduce((acc, x) => acc + x.attempted, 0);
    return {
      label: d.toLocaleDateString(undefined, { weekday: "short" }),
      value: n
        ? Math.round((100 * a.reduce((acc, x) => acc + x.correct, 0)) / n)
        : null,
    };
  });
  const by = Object.values(
    attempts.reduce((acc, a) => {
      if (!acc[a.deckId])
        acc[a.deckId] = {
          deckId: a.deckId,
          title: a.title,
          correct: 0,
          attempted: 0,
        };
      acc[a.deckId].correct += a.correct;
      acc[a.deckId].attempted += a.attempted;
      return acc;
    }, {}),
  )
    .map((x) => ({
      ...x,
      accuracy: x.attempted ? Math.round((x.correct / x.attempted) * 100) : 0,
    }))
    .sort((a, b) => a.accuracy - b.accuracy);
  app.innerHTML =
    '<div class="wrap"><div class="heading-row"><div><h1>Progress <span class="gold">dashboard</span></h1><p class="muted">Track your learning and chapter revision.</p></div><button class="btn primary" id="play-now">Play again</button></div><div class="progress-grid"><section class="panel"><h2>Active record</h2><div class="metrics"><div class="metric"><span class="muted small">Accuracy</span><strong>' +
    avg +
    '%</strong></div><div class="metric"><span class="muted small">Active days</span><strong>' +
    activeDays +
    '</strong></div><div class="metric"><span class="muted small">Last trend</span><strong>' +
    esc(trend) +
    '</strong></div></div><h3>Past 7 days</h3><div class="days">' +
    days
      .map(
        (d) =>
          '<div class="day"><div class="bar-track"><div class="bar" style="height:' +
          Math.max(0, d.value ?? 0) +
          '%"></div></div><strong>' +
          (d.value === null ? "—" : d.value + "%") +
          "</strong><span>" +
          esc(d.label) +
          "</span></div>",
      )
      .join("") +
    '</div><p class="muted small">Accuracy across attempted questions by day.</p></section><section class="panel"><h2>Revision advisory</h2>' +
    by
      .map(
        (d) =>
          '<div class="advice" style="border-color:' +
          (d.accuracy < 60
            ? "var(--danger)"
            : d.accuracy < 80
              ? "var(--gold)"
              : "var(--green)") +
          '"><h3>' +
          esc(d.title) +
          ' <span class="gold">' +
          d.accuracy +
          "%</span></h3><p>" +
          (d.accuracy < 60
            ? "Prioritize revision and retry the quiz at a slower speed."
            : d.accuracy < 80
              ? "Review your incorrect answers and practice again."
              : "Strong performance! Try a faster round.") +
          "</p>" +
          (d.deckId === "demo" || data.decks.some((x) => x.id === d.deckId)
            ? '<button class="btn outline" data-revise="' +
              esc(d.deckId) +
              '">Review area</button>'
            : "") +
          "</div>",
      )
      .join("") +
    '</section></div><section class="panel history"><h2>Recent attempts</h2>' +
    attempts
      .slice(0, 15)
      .map(
        (a) =>
          '<div class="history-row"><div><strong>' +
          esc(a.title) +
          '</strong><p class="muted small">' +
          new Date(a.created).toLocaleDateString() +
          " · " +
          a.attempted +
          ' questions</p></div><span class="green">' +
          a.accuracy +
          '%</span><button class="btn secondary" data-result="' +
          esc(a.id) +
          '">Review</button></div>',
      )
      .join("") +
    "</section></div>";
  $("#play-now").onclick = () => go("home");
  $$("[data-revise]").forEach(
    (b) =>
      (b.onclick = () => {
        activeDeck =
          b.dataset.revise === "demo"
            ? demoDeck
            : data.decks.find((d) => d.id === b.dataset.revise);
        replay(activeDeck);
      }),
  );
  $$("[data-result]").forEach(
    (b) =>
      (b.onclick = () => {
        lastResult = attempts.find((a) => a.id === b.dataset.result);
        go("result");
      }),
  );
}
go(
  ["home", "library", "progress"].includes(location.hash.slice(1))
    ? location.hash.slice(1)
    : "home",
  true,
);
