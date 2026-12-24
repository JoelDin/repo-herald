import { analyze, buildFiles, calendarIcs, knowledge, text, useKnowledge } from "./engine.js";
import { load, parseRepo } from "./github.js";
import { UI } from "./i18n.js";
import { zip } from "./zip.js";

const $ = (selector, root = document) => root.querySelector(selector);
const TABS = ["where", "audit", "posts", "calendar", "kit"];
const state = { lang: "en", tab: "where", snapshot: null, result: null, profile: {}, open: new Set(), request: 0 };

// ---------------------------------------------------------------- helpers
const store = {
  get(key) {
    try {
      return JSON.parse(localStorage.getItem(`herald:${key}`));
    } catch {
      return null;
    }
  },
  set(key, value) {
    try {
      localStorage.setItem(`herald:${key}`, typeof value === "string" ? value : JSON.stringify(value));
    } catch {
      // Storage can be blocked or full: the page still works.
    }
  },
};

/** Create an element. Text always goes in as text, never as HTML. */
function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === false || value === null || value === undefined) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "value") node.value = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}
const link = (url, ...children) => h("a", { href: url, target: "_blank", rel: "noopener" }, ...children);
const ui = (key, values = {}) =>
  key
    .split(".")
    .reduce((node, part) => node[part], UI[state.lang])
    .replace(/\{(\w+)\}/g, (all, name) => values[name] ?? all);
const kit = (key) => text("kit", key, state.lang);
const entryOf = (id) => knowledge().communities.find((e) => e.id === id);
const blanks = (post) => `${post.title}\n${post.body}`.match(/\[[^\]\n]{15,}\](?!\()/g)?.length ?? 0;

async function copy(value, button) {
  let done = true;
  try {
    await navigator.clipboard.writeText(value);
  } catch {
    done = false;
  }
  const label = ui("copy");
  button.textContent = done ? ui("copied") : ui("copy_fail");
  $("#status").textContent = button.textContent;
  setTimeout(() => {
    button.textContent = label;
    $("#status").textContent = "";
  }, 1800);
}
const copyButton = (value) =>
  h("button", { type: "button", class: "copy", onclick: (e) => copy(value(), e.currentTarget) }, ui("copy"));

function download(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  h("a", { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// ---------------------------------------------------------------- views
function sourceLine(fact, entry) {
  const source = knowledge().sources[fact.source];
  if (fact.source === "unverified") return kit("unknown");
  return h("span", {}, link(source.url || entry.url, source.title), `, ${ui("checked")} ${source.checked}`);
}
function sizeText(entry) {
  const { count, unit, as_of: asOf } = entry.size;
  if (count === null) return kit("unknown");
  return `${count.toLocaleString(state.lang)} ${unit} (${asOf})`;
}
function row(label, ...value) {
  return [h("dt", {}, label), h("dd", {}, ...value)];
}

function placeCard(hit) {
  const entry = entryOf(hit.id);
  const { policy } = entry.promo;
  const post = state.result.drafts[hit.id];
  return h(
    "li",
    { class: "place" },
    h("div", { class: "pennon", "data-level": hit.score >= 70 ? "high" : hit.score >= 50 ? "mid" : "low" },
      h("span", { "aria-hidden": "true" }, String(hit.score)),
      h("span", { class: "sr" }, `${kit("fit")}: ${ui("fit", { n: hit.score })}`)),
    h("div", { class: "place-body" },
      h("h4", {}, link(hit.url, hit.name)),
      h("p", { class: "about" }, `${entry.about[state.lang]}.`),
      h("p", { class: "why" }, hit.reasons.join(" ")),
      h("p", { class: "policy", "data-policy": policy }, text("policy", policy, state.lang)),
      hit.missing.length ? h("p", { class: "missing" }, hit.missing.join(" ")) : null,
      h("details", {},
        h("summary", {}, ui("details")),
        h("dl", {},
          row(ui("rules"), entry.note[state.lang]),
          row(ui("source_label"), sourceLine(entry.promo, entry)),
          entry.group === "channel" ? [] : [
            row(ui("size"), sizeText(entry)),
            entry.size.count === null ? [] : row(ui("source_label"), sourceLine(entry.size, entry)),
            row(ui("format"), text("formats", entry.format, state.lang)),
            row(ui("tone"), entry.tone[state.lang]),
          ],
          hit.warnings.length ? row("AI", hit.warnings.join(" ")) : [],
        )),
      post ? h("button", { type: "button", class: "text", onclick: () => openDraft(hit.id) }, ui("draft")) : null),
  );
}

function whereView() {
  const { picks } = state.result;
  return [["community", "communities"], ["list", "lists"], ["channel", "channels"], ["later", "later"], ["avoid", "avoid"]].map(
    ([group, title]) => {
      const list = picks[group].length
        ? h("ul", { class: "places" }, picks[group].map(placeCard))
        : h("p", { class: "about" }, ui("empty"));
      return h("section", { class: "group" }, h("h3", {}, kit(title)), list);
    },
  );
}

function auditView() {
  const { audit } = state.result;
  const block = (status, title) => {
    const items = audit.items.filter((i) => i.state === status);
    if (!items.length) return null;
    return h("section", { class: "group" }, h("h3", {}, `${kit(title)} (${items.length})`),
      h("ul", { class: "checks" }, items.map((item) =>
        h("li", { "data-state": status },
          h("h4", {}, item.title, " ", status === "pass" ? null : h("span", { class: "priority", "data-priority": item.priority }, kit(item.priority))),
          status === "pass" ? null : h("p", {}, item.why),
          status === "pass" ? null : h("p", { class: "fix" }, h("strong", {}, `${kit("fix")}: `), item.fix)))));
  };
  return [block("fail", "todo"), block("manual", "manual"), block("pass", "done")];
}

function openDraft(id) {
  state.open.add(id);
  selectTab("posts");
  const target = document.getElementById(`draft-${id}`);
  target.scrollIntoView({ block: "start" });
  $("summary", target).focus({ preventScroll: true });
}

function draftView(item) {
  const entry = entryOf(item.id);
  const post = state.result.drafts[item.id];
  const count = h("span", { class: "count" });
  const showCount = () => {
    const left = blanks(state.result.drafts[item.id]);
    count.textContent = left ? ui("blanks", { n: left }) : ui("ready");
    count.dataset.left = String(left);
  };
  const reset = h("button", {
    type: "button", class: "text", hidden: !state.profile.posts?.[item.id],
    onclick: () => {
      delete state.profile.posts[item.id];
      saveProfile();
      recompute();
      renderPanel();
      $(`#draft-${CSS.escape(item.id)} summary`).focus();
    },
  }, ui("reset"));
  const edit = (field) => (event) => {
    state.profile.posts ??= {};
    state.profile.posts[item.id] = { title: post.title, body: post.body, ...state.profile.posts[item.id], [field]: event.target.value };
    post[field] = event.target.value;
    reset.hidden = false;
    saveProfile();
    recompute();
    showCount();
  };
  const titleId = `title-${item.id}`;
  const bodyId = `body-${item.id}`;
  const node = h("details", { class: "draft", id: `draft-${item.id}`, open: state.open.has(item.id),
    ontoggle: (e) => (e.currentTarget.open ? state.open.add(item.id) : state.open.delete(item.id)) },
  h("summary", {}, h("strong", {}, item.name), h("span", { class: "when" }, localTime(item)), count),
  h("div", { class: "draft-body" },
    h("p", { class: "about" }, h("strong", {}, `${ui("rules")}: `), `${text("policy", entry.promo.policy, state.lang)}. ${entry.note[state.lang]}`),
    entry.ai ? h("p", { class: "missing" }, text("ai", entry.ai, state.lang)) : null,
    post.entry ? h("div", { class: "block" },
      h("div", { class: "block-head" }, h("span", {}, `${ui("line")}: ${post.entry.file}${post.entry.section ? `, ${post.entry.section}` : ""}`), copyButton(() => post.entry.line)),
      h("pre", { tabindex: "0" }, post.entry.line)) : null,
    h("div", { class: "block" },
      h("div", { class: "block-head" }, h("label", { for: titleId }, ui("post_title")), copyButton(() => $(`#${CSS.escape(titleId)}`).value)),
      h("input", { id: titleId, type: "text", lang: "en", value: post.title, oninput: edit("title") })),
    h("div", { class: "block" },
      h("div", { class: "block-head" }, h("label", { for: bodyId }, ui("post_body")), copyButton(() => $(`#${CSS.escape(bodyId)}`).value)),
      h("textarea", { id: bodyId, lang: "en", rows: Math.min(22, post.body.split("\n").length + 3), oninput: edit("body") }, post.body)),
    h("p", { class: "actions" }, link(entry.url, ui("open")), reset)));
  showCount();
  return node;
}

const moment = (item) => new Date(`${item.date}T${String(item.hour).padStart(2, "0")}:00:00Z`);
const localTime = (item) =>
  moment(item).toLocaleString(state.lang, { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

function postsView() {
  const { plan, replies } = state.result;
  const part = (group, title) => {
    const items = plan.filter((i) => i.group === group);
    return items.length ? h("section", { class: "group" }, h("h3", {}, kit(title)), items.map(draftView)) : null;
  };
  return [
    h("p", { class: "help" }, ui("drafts_help")),
    part("community", "communities"),
    part("list", "lists"),
    h("section", { class: "group" }, h("h3", {}, ui("replies")),
      replies.map((r) => h("details", { class: "draft" },
        h("summary", { lang: "en" }, h("strong", {}, r.q)),
        h("div", { class: "draft-body" }, h("p", { lang: "en" }, r.a), copyButton(() => r.a))))),
  ];
}

function calendarView() {
  const { plan, facts } = state.result;
  return [
    h("p", { class: "help" }, ui("calendar_help")),
    h("p", {}, h("button", { type: "button", class: "primary", onclick: () => download(`${facts.slug}-launch.ics`, calendarIcs(state.result), "text/calendar") }, ui("ics"))),
    h("ol", { class: "calendar" }, plan.map((item) => {
      const date = moment(item);
      return h("li", { "data-group": item.group },
        h("time", { datetime: date.toISOString() },
          h("span", { class: "month" }, date.toLocaleString(state.lang, { month: "short" })),
          h("span", { class: "day" }, String(date.getDate())),
          h("span", { class: "hour" }, date.toLocaleString(state.lang, { weekday: "short", hour: "2-digit", minute: "2-digit" }))),
        h("button", { type: "button", class: "text", onclick: () => openDraft(item.id) }, item.name));
    })),
  ];
}

function kitView() {
  const files = buildFiles(state.result, state.lang);
  const { slug } = state.result.facts;
  const names = Object.keys(files);
  return [
    h("p", { class: "help" }, ui("kit_help")),
    h("p", {}, h("button", { type: "button", class: "primary", onclick: () => download(`${slug}-launch-kit.zip`, zip(Object.fromEntries(Object.entries(files).map(([p, c]) => [`${slug}-launch-kit/${p}`, c]))), "application/zip") }, ui("zip"))),
    h("h3", {}, `${ui("files")} (${names.length})`),
    names.map((name) => h("details", { class: "draft" },
      h("summary", {}, h("code", {}, name)),
      h("div", { class: "draft-body" }, h("div", { class: "block" },
        h("div", { class: "block-head" }, h("span", {}, name), copyButton(() => files[name])),
        h("pre", { tabindex: "0" }, files[name]))))),
  ];
}

const VIEWS = { where: whereView, audit: auditView, posts: postsView, calendar: calendarView, kit: kitView };

// ---------------------------------------------------------------- result
function renderPanel() {
  $("#panel").replaceChildren(...VIEWS[state.tab]().flat(Infinity).filter(Boolean));
  $("#panel").setAttribute("aria-labelledby", `tab-${state.tab}`);
  for (const button of document.querySelectorAll("[role=tab]")) {
    const active = button.id === `tab-${state.tab}`;
    button.setAttribute("aria-selected", String(active));
    button.tabIndex = active ? 0 : -1;
  }
}
function selectTab(tab, focus = false) {
  state.tab = tab;
  renderPanel();
  if (focus) $(`#tab-${tab}`).focus();
}
function moveTab(event) {
  const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
  const at = TABS.indexOf(state.tab);
  const next = step ? (at + step + TABS.length) % TABS.length : { Home: 0, End: TABS.length - 1 }[event.key];
  if (next === undefined) return;
  event.preventDefault();
  selectTab(TABS[next], true);
}

const saveProfile = () => store.set(`profile:${state.snapshot.repo.full_name.toLowerCase()}`, state.profile);

function recompute() {
  // A saved snapshot is still planned from today.
  const snapshot = { ...state.snapshot, fetched_at: `${new Date().toISOString().slice(0, 19)}Z` };
  state.result = analyze(snapshot, state.profile, state.lang);
}

function profileForm() {
  let timer;
  const change = (key, read) => (event) => {
    const value = read(event.target);
    if (value) state.profile[key] = value;
    else delete state.profile[key];
    saveProfile();
    clearTimeout(timer);
    timer = setTimeout(() => {
      recompute();
      renderPanel();
    }, 250);
  };
  const area = (key) => h("div", {}, h("label", { for: `p-${key}` }, ui(key)),
    h("textarea", { id: `p-${key}`, rows: 2, oninput: change(key, (t) => t.value.trim()) }, state.profile[key] ?? ""));
  return h("details", { class: "yours" },
    h("summary", {}, ui("yours")),
    h("p", { class: "help" }, ui("yours_help")),
    h("div", { class: "yours-grid" }, area("why"), area("audience"), area("comparison"),
      h("div", {}, h("label", { for: "p-start" }, ui("start")),
        h("input", { id: "p-start", type: "date", value: state.profile.start ?? "", onchange: change("start", (t) => t.value) }))),
    h("label", { class: "check" },
      h("input", { type: "checkbox", checked: Boolean(state.profile.ai_assisted), onchange: change("ai_assisted", (t) => t.checked) }), ui("ai")));
}

function render() {
  const { facts, audit } = state.result;
  const age = facts.age_days === 1 ? ui("one_day") : ui("days", { n: facts.age_days.toLocaleString(state.lang) });
  const meta = [facts.language, facts.license, `★ ${facts.stars.toLocaleString(state.lang)}`, age];
  $("#result").replaceChildren(
    h("section", { class: "summary" },
      h("div", {},
        h("h2", { tabindex: "-1", id: "repo-name" }, link(facts.repo_url, facts.full_name)),
        h("p", { lang: "en" }, `${facts.tagline}.`),
        h("p", { class: "meta" }, meta.filter(Boolean).join(" · ")),
        h("p", { class: "kinds" }, facts.kinds.map((k) => h("span", {}, text("kinds", k, state.lang))))),
      h("button", { type: "button", class: "score", onclick: () => selectTab("audit", true) },
        h("span", { class: "number" }, String(audit.score), h("small", {}, "/100")),
        h("span", {}, ui("audit_score")))),
    profileForm(),
    h("div", { role: "tablist", class: "tabs", "aria-label": facts.full_name, onkeydown: moveTab },
      TABS.map((tab) => h("button", { type: "button", role: "tab", id: `tab-${tab}`, "aria-controls": "panel", onclick: () => selectTab(tab) }, ui(`tabs.${tab}`)))),
    h("div", { role: "tabpanel", id: "panel" }),
  );
  $("#result").hidden = false;
  renderPanel();
}

// ---------------------------------------------------------------- page
let lastError = null;
function showError() {
  $("#error").textContent = lastError ? ui(`errors.${lastError.code}`, lastError.values) : "";
  $("#repo").setAttribute("aria-invalid", String(Boolean(lastError)));
}

async function search(value, updateUrl = true) {
  const request = ++state.request;
  lastError = null;
  showError();
  try {
    const name = parseRepo(value);
    $("#repo").value = name;
    $("#status").textContent = ui("loading");
    $("#go").setAttribute("aria-busy", "true");
    const snapshot = await load(name);
    if (request !== state.request) return;
    state.snapshot = snapshot;
    state.profile = store.get(`profile:${snapshot.repo.full_name.toLowerCase()}`) ?? {};
    state.tab = "where";
    state.open.clear();
    recompute();
    if (updateUrl) history.pushState(null, "", `?repo=${snapshot.repo.full_name}`);
    render();
    $("#repo-name").focus({ preventScroll: true });
    $("#result").scrollIntoView({ block: "start" });
  } catch (error) {
    if (request !== state.request) return;
    if (!error.code) throw error;
    lastError = error;
    showError();
    $("#repo").focus();
  } finally {
    if (request === state.request) {
      $("#status").textContent = "";
      $("#go").removeAttribute("aria-busy");
    }
  }
}

function setLanguage(lang) {
  state.lang = lang;
  document.documentElement.lang = lang;
  document.title = ui("title");
  for (const node of document.querySelectorAll("[data-t]")) node.textContent = ui(node.dataset.t);
  const other = lang === "en" ? "es" : "en";
  $("#lang").textContent = other.toUpperCase();
  $("#lang").lang = other;
  $("#lang").setAttribute("aria-label", ui("language"));
  $("#lang").title = ui("language");
  $("#theme").setAttribute("aria-label", ui("theme"));
  $("#theme").title = ui("theme");
  showError();
  if (state.snapshot) {
    recompute();
    render();
  }
}

function toggleTheme() {
  const root = document.documentElement;
  const system = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  root.dataset.theme = (root.dataset.theme || system) === "dark" ? "light" : "dark";
  store.set("theme", root.dataset.theme);
}

function fromUrl() {
  const repo = new URLSearchParams(location.search).get("repo");
  if (repo) return search(repo, false);
  state.snapshot = null;
  $("#result").hidden = true;
  $("#repo").value = "";
  return null;
}

async function start() {
  $("#form").addEventListener("submit", (event) => {
    event.preventDefault();
    search($("#repo").value);
  });
  for (const chip of document.querySelectorAll(".chip")) chip.addEventListener("click", () => search(chip.textContent));
  $("#theme").addEventListener("click", toggleTheme);
  $("#lang").addEventListener("click", () => {
    const lang = state.lang === "en" ? "es" : "en";
    store.set("lang", JSON.stringify(lang));
    setLanguage(lang);
  });
  addEventListener("popstate", fromUrl);
  const response = await fetch("data/knowledge.json");
  useKnowledge(await response.json());
  const saved = store.get("lang");
  setLanguage(UI[saved] ? saved : navigator.language.startsWith("es") ? "es" : "en");
  document.documentElement.dataset.ready = "true";
  await fromUrl();
}
start();
