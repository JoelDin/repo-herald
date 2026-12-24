// The recommendation engine, ported from src/repo_herald (facts, match, audit, schedule,
// drafts and kit). tests/engine.test.mjs checks that both give exactly the same files.

let K = null;

/** Set the data bundle built by scripts/build_site.py. */
export function useKnowledge(data) {
  K = data;
}
export const knowledge = () => K;

export function fill(template, values) {
  return template.replace(/\{([a-z_]+)\}/g, (all, key) => (Object.hasOwn(values, key) ? String(values[key]) : all));
}
export function text(section, key, lang, values = {}) {
  return fill(K.texts[section][key][lang], values);
}

// ---------------------------------------------------------------- strings
// Python counts code points, JavaScript UTF-16 units: these helpers count like Python.
const chars = (s) => Array.from(s);
const size = (s) => chars(s).length;
const compare = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

const DAY = 86400000;
const toDay = (iso) => Math.round(Date.parse(`${iso.slice(0, 10)}T00:00:00Z`) / DAY);
const toIso = (day) => new Date(day * DAY).toISOString().slice(0, 10);
const weekday = (day) => (new Date(day * DAY).getUTCDay() + 6) % 7;

export const normalize = (value) => ` ${value.toLowerCase().replace(/[^a-z0-9+#]+/g, " ").trim()} `;
const hasPhrase = (haystack, phrase) => haystack.includes(normalize(phrase));

function cleanInline(value) {
  return value
    .replace(/<[^>]*>/g, "")
    .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/\*\*|__|`|\*/g, "")
    .replace(/[ \t]+/g, " ")
    .trim();
}
const dropLeadingSymbols = (value) => value.replace(/^[^A-Za-z0-9(¿¡À-ÿ]+/, "");

function closeParenthesis(value) {
  const at = value.lastIndexOf(" (");
  return at > 0 && !value.slice(at).includes(")") ? value.slice(0, at) : value;
}
function cut(value, limit) {
  const all = chars(value);
  if (all.length <= limit) return value;
  const head = all.slice(0, limit).join("");
  for (const mark of [". ", ": ", "; ", ", "]) {
    const at = head.lastIndexOf(mark);
    if (at >= 0 && size(head.slice(0, at)) >= Math.floor(limit / 3)) return closeParenthesis(head.slice(0, at));
  }
  let words = head.split(" ").slice(0, -1);
  if (!words.length) words = [head];
  while (words.length > 1 && K.rules.dangling.includes(words.at(-1).toLowerCase())) words.pop();
  return closeParenthesis(words.join(" "));
}
function firstSentence(value) {
  const at = value.indexOf(". ");
  return (at < 0 ? value : value.slice(0, at)).replace(/[. ]+$/, "");
}
function shortTagline(value) {
  if (size(value) <= 60) return value;
  for (const mark of [": ", " — ", "; "]) {
    const at = value.indexOf(mark);
    const length = at < 0 ? -1 : size(value.slice(0, at));
    if (length >= 15 && length <= 72) return value.slice(0, at);
  }
  return cut(value, 72);
}
function entryTagline(value) {
  const all = chars(value.replace(/^(A|An|The) /, ""));
  return (all[0] ?? "").toUpperCase() + all.slice(1).join("");
}

// ---------------------------------------------------------------- facts
const BADGE = /shields\.io|badge|\/workflows\/|codecov|star-history/i;
const IMAGE = /!\[[^\]]*\]\(([^) ]+)[^)]*\)|<img[^>]*src=["']([^"']+)["']/gi;
const VIDEO = /^https:\/\/github\.com\/user-attachments\/assets\/[A-Za-z0-9-]+$/;
const LINK = /\[([^\]]*)\]\((https?:\/\/[^) ]+)\)/g;
const INSTALL =
  /^(?:python3? -m )?(pipx install|pip3? install|uv tool install|uvx|npx|npm i|npm install|pnpm add|yarn add|brew install|cargo install|go install|docker run|docker compose up|composer require|gem install|flatpak install|sudo dnf install|sudo apt install|yay -S|scoop install|winget install|curl [^|]*\| *(sudo )?(ba)?sh|bash <\(curl)\b/;
const DEMO_WORDS = /demo|try it|play|live|website|open the app|web app/i;
const FEATURE_HEADING = /feature|highlight|what you get|what it does/i;
const USAGE_HEADING =
  /usage|quick start|getting started|how to|example|use it|commands|first steps|play in/i;
const EXAMPLES = {
  Python: "pipx install {repo}",
  JavaScript: "npx {repo}",
  TypeScript: "npx {repo}",
  Rust: "cargo install {repo}",
  Go: "go install github.com/{owner}/{repo}@latest",
};

function isInstall(line, repo) {
  if (!INSTALL.test(line)) return false;
  if (/^(curl|bash|docker compose)/.test(line)) return true;
  const low = line.toLowerCase();
  return repo
    .toLowerCase()
    .split(/[-_.]+/)
    .some((w) => w.length >= 3 && low.includes(w));
}

function parseReadme(readme, repo) {
  const headings = [];
  const prose = [];
  const code = [];
  const images = [];
  const links = [];
  const features = [];
  let fenced = false;
  let inFeatures = false;
  readme
    .replaceAll("\r\n", "\n")
    .split("\n")
    .forEach((line, index) => {
      const number = index + 1;
      if (/^[ \t]*(```|~~~)/.test(line)) {
        fenced = !fenced;
        return;
      }
      if (fenced) {
        code.push(line.trim().replace(/^\$ /, ""));
        return;
      }
      for (const match of line.matchAll(IMAGE)) {
        const url = match[1] || match[2];
        if (!BADGE.test(url)) images.push([number, url]);
      }
      if (VIDEO.test(line.trim())) images.push([number, `${line.trim()}.mp4`]);
      for (const match of line.matchAll(LINK)) links.push([match[1], match[2]]);
      const heading = line.match(/^#{1,4} +(.*)$/);
      if (heading) {
        const title = cleanInline(heading[1]);
        headings.push(title);
        inFeatures = FEATURE_HEADING.test(title);
        return;
      }
      const plain = cleanInline(line);
      if (plain) prose.push(plain);
      if (inFeatures) {
        const bullet = line.match(/^[-*+] +(.*)$/);
        if (bullet) features.push(cleanInline(bullet[1]));
        else if (features.length && /^[ \t]+[^ \t]/.test(line)) features[features.length - 1] += ` ${plain}`;
      }
    });
  return {
    headings,
    prose: prose.join(" "),
    images,
    links,
    install: code.find((c) => isInstall(c, repo)) ?? "",
    features: features.map(dropLeadingSymbols).filter(Boolean),
  };
}
const tidyFeature = (value) => `${cut(firstSentence(value), 130).replace(/[.,:; ]+$/, "")}.`;

function detectKinds(topics, head, body, tree, homepage) {
  const count = (list, test) => list.filter(test).length;
  const scores = {};
  for (const [kind, spec] of Object.entries(K.rules.kinds)) {
    scores[kind] =
      4 * count(spec.topics, (t) => topics.includes(t)) +
      3 * count(spec.words, (w) => hasPhrase(head, w)) +
      Math.min(3, count(spec.words, (w) => hasPhrase(body, w))) +
      3 * count(spec.files ?? [], (f) => tree.includes(f));
  }
  const limit = K.rules.kind_threshold;
  if (scores.game >= limit && homepage) scores.webgame += limit;
  // Array.prototype.sort is stable, so ties keep the order of the rules file.
  return Object.keys(scores)
    .filter((k) => scores[k] >= limit)
    .sort((a, b) => scores[b] - scores[a]);
}
function displayName(repo, kinds) {
  if (["game", "webapp", "desktop", "mobile"].some((k) => kinds.includes(k)) && repo === repo.toLowerCase()) {
    return repo
      .split(/[-_]+/)
      .filter(Boolean)
      .map((w) => w[0].toUpperCase() + w.slice(1))
      .join(" ");
  }
  return repo;
}

export function buildFacts(snapshot, profile = {}) {
  const { repo } = snapshot;
  const [owner, name] = repo.full_name.split("/");
  const readme = parseReadme(snapshot.readme || "", name);
  const now = toDay(snapshot.fetched_at);
  const topics = [...(repo.topics ?? [])];
  const tree = snapshot.tree ?? [];
  const lowerTree = tree.map((p) => p.toLowerCase());
  const description = dropLeadingSymbols(cleanInline(repo.description || ""));
  const repoUrl = `https://github.com/${repo.full_name}`;
  let homepage = (repo.homepage || "").trim();
  if (homepage.toLowerCase().includes(repoUrl.toLowerCase())) homepage = "";
  const demoLink = readme.links.find(
    ([label, url]) => DEMO_WORDS.test(label) && !url.includes("github.com") && !BADGE.test(url),
  );
  const demo = homepage || demoLink?.[1] || "";
  const head = normalize(`${name} ${description}`);
  const body = normalize(chars(readme.prose).slice(0, 4000).join(""));
  const kinds = detectKinds(topics, head, body, tree, homepage);
  const tagline =
    (profile.tagline || firstSentence(description)).replace(/[. ]+$/, "") || "[Describe it in one sentence]";
  const releases = snapshot.releases ?? [];
  const animated = /\.(gif|mp4|webm)(\?.*)?$/i;
  let license = repo.license || "";
  if (license === "NOASSERTION") license = "see LICENSE";
  const language = repo.language || "";
  const example = EXAMPLES[language] ?? `git clone ${repoUrl} && cd ${name} && ./run.sh`;
  return {
    full_name: repo.full_name,
    owner,
    repo: name,
    slug: name
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, ""),
    name: profile.name || displayName(name, kinds),
    description,
    tagline,
    short: profile.short || shortTagline(tagline),
    topics,
    language,
    license,
    homepage,
    demo,
    repo_url: repoUrl,
    stars: repo.stars || 0,
    contributors: snapshot.contributors || 0,
    age_days: now - toDay(repo.created_at),
    pushed_days: Math.max(0, now - toDay(repo.pushed_at)),
    release: releases[0] ?? "",
    kinds,
    head,
    install: profile.install || readme.install,
    install_example: example.replaceAll("{repo}", name).replaceAll("{owner}", owner),
    highlights: profile.highlights?.length ? profile.highlights : readme.features.slice(0, 5).map(tidyFeature),
    image_line: readme.images[0]?.[0] ?? 0,
    image_animated: readme.images.some(([line, url]) => line <= 60 && animated.test(url)),
    has_usage: readme.headings.some((h) => USAGE_HEADING.test(h)),
    has_ci: lowerTree.some((p) => p.startsWith(".github/workflows/")),
    has_contributing: lowerTree.some((p) =>
      ["contributing.md", ".github/contributing.md", "docs/contributing.md"].includes(p),
    ),
    has_templates: lowerTree.some((p) => p.startsWith(".github/issue_template")),
    good_first_issues: snapshot.good_first_issues || 0,
    today: snapshot.fetched_at.slice(0, 10),
  };
}

// ---------------------------------------------------------------- match
function reachPoints(count) {
  if (count === null) return K.rules.reach_unknown;
  return K.rules.reach_steps.find(([limit]) => count >= limit)[1];
}
function gateProblems(entry, facts, profile, lang) {
  const { gates } = entry;
  if (entry.promo.policy === "no") return ["avoid", [text("gates", "policy_no", lang)]];
  if (gates.no_ai && profile.ai_assisted) return ["avoid", [text("gates", "no_ai", lang)]];
  const missing = [];
  for (const [gate, have] of [
    ["min_age_days", facts.age_days],
    ["min_stars", facts.stars],
    ["min_contributors", facts.contributors],
  ]) {
    if (gates[gate] && have < gates[gate]) missing.push(text("gates", gate, lang, { need: gates[gate], have }));
  }
  if (gates.needs_release && !facts.release) missing.push(text("gates", "needs_release", lang));
  if (gates.needs_license && !facts.license) missing.push(text("gates", "needs_license", lang));
  return [missing.length ? "later" : "ready", missing];
}
function scoreEntry(entry, facts, profile, lang) {
  const { points } = K.rules;
  if (entry.avoid_topics.some((t) => facts.topics.includes(t))) return null;
  const kinds = facts.kinds.filter((k) => entry.kinds.includes(k));
  const language = entry.languages.includes(facts.language);
  const inTopics = entry.keywords.filter((k) => facts.topics.includes(k));
  const inText = entry.keywords.filter(
    (k) => !facts.topics.includes(k) && hasPhrase(facts.head, k.replaceAll("-", " ")),
  );
  const met = {
    kind: kinds.length > 0,
    language,
    topic: inTopics.length + inText.length > 0,
    homepage: Boolean(facts.homepage),
  };
  if (!entry.needs.every((need) => met[need])) return null;

  let relevance = entry.base;
  if (kinds.length) {
    relevance += points.base_kind + Math.min(points.extra_kind_max, points.extra_kind * (kinds.length - 1));
  }
  if (language) relevance += points.language;
  const shared = inTopics.reduce(
    (sum, k) => sum + (K.rules.generic_keywords.includes(k) ? points.generic_topic : points.topic),
    0,
  );
  relevance += Math.min(points.keywords_max, shared + points.text * inText.length);
  if (entry.needs.includes("topic") && inTopics.length) relevance += points.focus;
  const { policy } = entry.promo;
  const score =
    Math.min(points.relevance_max, relevance) + K.rules.policy_points[policy] + reachPoints(entry.size.count);
  if (score < K.rules.min_score) return null;

  const reasons = [];
  if (kinds.length) {
    const items = kinds.slice(0, 3).map((k) => text("kinds", k, lang));
    reasons.push(text("reasons", "kind", lang, { items: items.join(", ") }));
  }
  if (language) reasons.push(text("reasons", "language", lang, { items: facts.language }));
  if (met.topic) {
    reasons.push(text("reasons", "topics", lang, { items: [...inTopics, ...inText].slice(0, 5).join(", ") }));
  }
  if (!reasons.length) reasons.push(text("reasons", "general", lang));
  if (policy === "open" && entry.group === "community") reasons.push(text("reasons", "open", lang));
  const [status, missing] = gateProblems(entry, facts, profile, lang);
  return {
    id: entry.id,
    name: entry.name,
    group: entry.group,
    platform: entry.platform,
    url: entry.url,
    status,
    score,
    reasons,
    missing,
    warnings: entry.ai ? [text("ai", entry.ai, lang)] : [],
  };
}
export function recommend(facts, profile = {}, lang = "en") {
  const skip = profile.exclude ?? [];
  const found = K.communities
    .filter((entry) => !skip.includes(entry.id))
    .map((entry) => scoreEntry(entry, facts, profile, lang))
    .filter(Boolean)
    .sort((a, b) => b.score - a.score || compare(a.id, b.id));
  const result = {};
  for (const group of ["community", "list", "channel"]) {
    result[group] = found
      .filter((h) => h.group === group && h.status === "ready")
      .slice(0, K.rules.limits[group]);
  }
  result.later = found.filter((h) => h.status === "later");
  result.avoid = found.filter((h) => h.status === "avoid");
  return result;
}

// ---------------------------------------------------------------- audit
function topicIdeas(facts) {
  const ideas = [];
  if (facts.language) ideas.push(facts.language.toLowerCase().replaceAll("+", "p").replaceAll("#", "sharp"));
  for (const kind of facts.kinds) ideas.push(...K.rules.kinds[kind].topics.slice(0, 3));
  const unique = [...new Set(ideas)].filter((i) => !facts.topics.includes(i) && !i.includes(" "));
  return unique.slice(0, 5).join(",") || "open-source";
}
export function audit(facts, lang = "en") {
  const is = (...kinds) => kinds.some((k) => facts.kinds.includes(k));
  const browser = is("webapp", "webgame");
  const visual = is("game", "webgame", "tui", "webapp", "desktop");
  const length = size(facts.description);
  const checks = [
    ["image_top", "high", facts.image_line > 0 && facts.image_line <= 60],
    ["tagline", "high", length >= 20 && length <= 200],
    ["install", browser ? "medium" : "high", Boolean(facts.install)],
    ["license", "high", Boolean(facts.license)],
    ["topics", "high", facts.topics.length >= 5],
    ["homepage", browser ? "high" : "medium", Boolean(facts.homepage)],
    ["demo", browser ? "high" : "low", Boolean(facts.demo)],
    ["animated", visual ? "medium" : "low", facts.image_animated],
    ["release", "medium", Boolean(facts.release)],
    ["usage", "medium", facts.has_usage],
    ["ci", "medium", facts.has_ci],
    ["active", "medium", facts.pushed_days <= 90],
    ["contributing", "low", facts.has_contributing],
    ["good_first_issue", "low", facts.good_first_issues > 0],
    ["issue_templates", "low", facts.has_templates],
    ["social_preview", "low", null],
  ];
  const values = { ...facts, topic_ideas: topicIdeas(facts) };
  let earned = 0;
  let total = 0;
  const items = checks.map(([id, priority, passed]) => {
    if (passed !== null) {
      total += K.rules.audit_points[priority];
      if (passed) earned += K.rules.audit_points[priority];
    }
    const texts = K.texts.audit[id];
    return {
      id,
      priority,
      state: passed === null ? "manual" : passed ? "pass" : "fail",
      title: fill(texts.title[lang], values),
      why: fill(texts.why[lang], values),
      fix: fill(texts.fix[lang], values),
    };
  });
  const states = { fail: 0, manual: 1, pass: 2 };
  const order = { high: 0, medium: 1, low: 2 };
  items.sort((a, b) => states[a.state] - states[b.state] || order[a.priority] - order[b.priority]);
  return { score: Math.floor((earned * 100) / total), items };
}

// ---------------------------------------------------------------- schedule
function inQuietPeriod(day) {
  const mark = toIso(day).slice(5);
  return K.rules.schedule.quiet.some(([start, end]) =>
    start <= end ? start <= mark && mark <= end : mark >= start || mark <= end,
  );
}
function slotFor(entry) {
  const slot = K.rules.schedule.slots[entry.platform];
  if (entry.best) return entry.best;
  return { days: entry.days ?? slot.days, hour: slot.hour, source: "" };
}
export function schedule(facts, picks, profile = {}) {
  const rules = K.rules.schedule;
  const entries = byId();
  let start = profile.start ? toDay(profile.start) : toDay(facts.today) + rules.default_lead_days;
  while (inQuietPeriod(start)) start += 1;
  const used = new Set();
  const earliest = {};
  const gaps = { reddit: rules.reddit_gap_days, awesome: rules.list_gap_days };
  const plan = [...picks.community, ...picks.list].map((hit) => {
    const entry = entries[hit.id];
    const slot = slotFor(entry);
    const first = entry.platform === "awesome" ? start + 7 : start;
    let day = Math.max(first, earliest[entry.platform] ?? first);
    while (used.has(day) || !slot.days.includes(weekday(day)) || inQuietPeriod(day)) day += 1;
    used.add(day);
    earliest[entry.platform] = day + (gaps[entry.platform] ?? 1);
    return {
      id: hit.id,
      name: hit.name,
      group: hit.group,
      date: toIso(day),
      hour: slot.hour,
      weekday: weekday(day),
      source: slot.source,
    };
  });
  return plan.sort((a, b) => compare(a.date, b.date));
}
const byId = () => Object.fromEntries(K.communities.map((e) => [e.id, e]));

// ---------------------------------------------------------------- drafts
const CATEGORIES = [
  ["game", "games"],
  ["devtool", "programming"],
  ["devops", "system-monitor"],
];

function draftValues(facts, profile) {
  const { missing } = K.texts;
  const browser = facts.kinds.includes("webapp") || facts.kinds.includes("webgame");
  const tries = [];
  const plain = [];
  if (facts.demo) {
    tries.push(`Try it without installing: ${facts.demo}`);
    plain.push(`Demo: ${facts.demo}`);
  }
  if (facts.install) {
    tries.push(`Install it:\n\n    ${facts.install}`);
    plain.push(`Install: ${facts.install}`);
  }
  tries.push(`Source code: ${facts.repo_url}`);
  plain.push(`Source code: ${facts.repo_url}`);
  return {
    name: facts.name,
    tagline: facts.tagline,
    short: facts.short,
    language: facts.language,
    repo_url: facts.repo_url,
    license: facts.license || "no licence yet",
    best_url: browser && facts.demo ? facts.demo : facts.repo_url,
    why: profile.why || missing.why.en,
    audience: profile.audience || missing.audience.en,
    comparison: profile.comparison || missing.comparison.en,
    features: facts.highlights.map((h) => `- ${h}`).join("\n") || missing.features.en,
    try: tries.join("\n\n"),
    try_plain: plain.join("\n   "),
    license_answer: facts.license
      ? `Yes. It is under the ${facts.license} licence, so you can use, change and share it as long as you follow its terms.`
      : "[There is no licence yet: add one before launching.]",
  };
}
const tidy = (body) => body.replace(/\n{3,}/g, "\n\n").trim();

function draft(entry, facts, profile, note, turn) {
  const own = profile.posts?.[entry.id] ?? {};
  const lead = K.texts.leads[entry.lead];
  const template = K.texts.drafts[entry.template];
  const ask = K.texts.asks[entry.id] ?? lead.ask;
  const values = { ...draftValues(facts, profile), ask, place: entry.name, note };
  let { body } = template;
  let title = template.title || lead.title;
  if (Array.isArray(body)) {
    body = body[turn % body.length];
    title = K.texts.titles[turn % K.texts.titles.length] || title;
  }
  if (["disclose", "reviewed"].includes(entry.ai)) body += `\n\n${K.texts.missing.made.en}`;
  return {
    title: own.title || fill(title, values),
    body: tidy(own.body || fill(body, values)),
  };
}
function listEntry(entry, facts) {
  const spec = entry.entry;
  const sections = spec.section ?? {};
  const kind = facts.kinds.find((k) => Object.hasOwn(sections, k));
  const category = CATEGORIES.find(([k]) => facts.kinds.includes(k))?.[1] ?? "utility";
  let tagline = entryTagline(facts.tagline);
  if (spec.file.endsWith(".csv")) tagline = `"${tagline.replaceAll('"', '""')}."`;
  const values = {
    name: facts.name,
    url: facts.repo_url,
    git: facts.repo_url,
    homepage: facts.homepage,
    tagline,
    category,
    owner: facts.owner,
    repo: facts.repo,
    license: facts.license,
    language: facts.language,
    slug: facts.slug,
  };
  return {
    file: fill(spec.file, values),
    section: sections[kind] ?? sections.default ?? "",
    line: fill(spec.format, values),
  };
}
function replies(facts, profile) {
  const values = draftValues(facts, profile);
  const own = (profile.faq ?? []).map(({ q, a }) => ({ q, a }));
  const asked = new Set(own.map((item) => item.q));
  for (const item of K.texts.faq) {
    const q = fill(item.q, values);
    if (asked.has(q) || (item.id === "language" && !facts.language)) continue;
    own.push({ q, a: fill(item.a, values) });
  }
  return own;
}

// ---------------------------------------------------------------- kit
export function analyze(snapshot, profile = {}, lang = "en") {
  const facts = buildFacts(snapshot, profile);
  const picks = recommend(facts, profile, lang);
  const plan = schedule(facts, picks, profile);
  const entries = byId();
  const drafts = {};
  const turns = {};
  for (const hit of [...picks.community, ...picks.list]) {
    const entry = entries[hit.id];
    const turn = turns[entry.template] ?? 0;
    turns[entry.template] = turn + 1;
    drafts[hit.id] = draft(entry, facts, profile, entry.note[lang], turn);
    if (entry.group === "list") drafts[hit.id].entry = listEntry(entry, facts);
  }
  return { facts, audit: audit(facts, lang), picks, plan, drafts, replies: replies(facts, profile) };
}

function sizeLabel(entry, lang) {
  const { count, unit, as_of: asOf } = entry.size;
  return count === null ? text("kit", "unknown", lang) : `${count} ${unit} (${asOf})`;
}
function sourceLink(key, entry, lang) {
  if (key === "unverified") return text("kit", "unknown", lang);
  const source = K.sources[key];
  return `[${source.title}](${source.url || entry.url}), ${source.checked}`;
}
const hourText = (hour) => String(hour).padStart(2, "0");
const when = (item, lang) =>
  `${K.texts.weekdays[lang][item.weekday]} ${item.date}, ${hourText(item.hour)}:00 UTC`;

function auditMd(result, lang) {
  const out = [`# ${text("kit", "audit_title", lang, { score: result.audit.score })}`, ""];
  for (const [state, title] of [
    ["fail", "todo"],
    ["manual", "manual"],
    ["pass", "done"],
  ]) {
    const items = result.audit.items.filter((i) => i.state === state);
    if (!items.length) continue;
    out.push(`## ${text("kit", title, lang)}`, "");
    for (const item of items) {
      const box = state === "pass" ? "x" : " ";
      out.push(`- [${box}] **${item.title}** (${text("kit", item.priority, lang)})`);
      if (state !== "pass") out.push(`  - ${item.why}`, `  - ${text("kit", "fix", lang)}: ${item.fix}`);
    }
    out.push("");
  }
  return out.join("\n");
}
function hitMd(hit, entry, lang) {
  const label = (key) => text("kit", key, lang);
  const out = [
    `### [${hit.name}](${hit.url}) · ${hit.score}% ${label("fit")}`,
    "",
    `${entry.about[lang]}. ${hit.reasons.join(" ")}`,
    "",
    `- **${label("rules_label")}:** ${text("policy", entry.promo.policy, lang)}. ${entry.note[lang]}`,
  ];
  if (hit.missing.length) out.push(`- **${label("todo")}:** ${hit.missing.join(" ")}`);
  if (hit.warnings.length) out.push(`- **AI:** ${hit.warnings.join(" ")}`);
  if (entry.group !== "channel") {
    out.push(
      `- **${label("size")}:** ${sizeLabel(entry, lang)}. ${label("source")}: ${sourceLink(entry.size.source, entry, lang)}`,
      `- **${label("format")}:** ${text("formats", entry.format, lang)}`,
      `- **${label("tone")}:** ${entry.tone[lang]}`,
    );
  }
  const promoSource = sourceLink(entry.promo.source, entry, lang);
  out.push(`- **${label("rules_label")}, ${label("source").toLowerCase()}:** ${promoSource}`, "");
  return out;
}
function recoMd(result, lang) {
  const entries = byId();
  const out = [`# ${text("kit", "reco_title", lang, { name: result.facts.name })}`, ""];
  for (const [group, title] of [
    ["community", "communities"],
    ["list", "lists"],
    ["channel", "channels"],
    ["later", "later"],
    ["avoid", "avoid"],
  ]) {
    const hits = result.picks[group];
    out.push(`## ${text("kit", title, lang)}`, "");
    if (!hits.length) out.push(text("kit", "none", lang), "");
    for (const hit of hits) out.push(...hitMd(hit, entries[hit.id], lang));
  }
  return out.join("\n");
}
function calendarMd(result, lang) {
  const out = [`# ${text("kit", "calendar_title", lang)}`, "", text("kit", "calendar_note", lang), ""];
  const urgent = result.audit.items.filter((i) => i.state === "fail" && i.priority === "high");
  if (urgent.length) {
    out.push(text("kit", "blocked_note", lang, { items: urgent.map((i) => i.title).join("; ") }), "");
  }
  out.push(`| ${text("kit", "post_when", lang)} | ${text("kit", "post_where", lang)} |`, "|---|---|");
  for (const item of result.plan) out.push(`| ${when(item, lang)} | ${item.name} |`);
  return `${out.join("\n")}\n`;
}
export function calendarIcs(result) {
  const { facts } = result;
  const entries = byId();
  const compact = (iso) => iso.replaceAll("-", "");
  const out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//repo-herald//EN"];
  for (const item of result.plan) {
    const start = `${compact(item.date)}T${hourText(item.hour)}`;
    out.push(
      "BEGIN:VEVENT",
      `UID:${facts.slug}-${item.id}@repo-herald`,
      `DTSTAMP:${compact(facts.today)}T000000Z`,
      `DTSTART:${start}0000Z`,
      `DTEND:${start}3000Z`,
      `SUMMARY:${facts.name}: ${item.name}`,
      `URL:${entries[item.id].url}`,
      "END:VEVENT",
    );
  }
  return [...out, "END:VCALENDAR", ""].join("\r\n");
}
function postMd(item, result, lang) {
  const entry = byId()[item.id];
  const post = result.drafts[item.id];
  const label = (key) => text("kit", key, lang);
  const out = [
    `# ${item.name}`,
    "",
    `- **${label("post_where")}:** ${entry.url}`,
    `- **${label("post_when")}:** ${when(item, lang)}`,
    `- **${label("rules_label")}:** ${text("policy", entry.promo.policy, lang)}. ${entry.note[lang]}`,
    `- **${label("format")}:** ${text("formats", entry.format, lang)}`,
    `- **${label("tone")}:** ${entry.tone[lang]}`,
  ];
  if (entry.flair) out.push(`- **${label("flair")}:** ${entry.flair}`);
  if (entry.ai) out.push(`- **AI:** ${text("ai", entry.ai, lang)}`);
  if (post.entry) {
    out.push(`- **${label("file")}:** ${post.entry.file}`);
    if (post.entry.section) out.push(`- **${label("section")}:** ${post.entry.section}`);
    out.push("", `## ${label("entry")}`, "", "```", post.entry.line, "```");
  }
  out.push("", `## ${label("post_title")}`, "", post.title, "");
  out.push(`## ${label("post_body")}`, "", post.body, "");
  return out.join("\n");
}

/** Path to content for every file of the kit, in a fixed order. */
export function buildFiles(result, lang = "en") {
  const { facts } = result;
  const label = (key, values) => text("kit", key, lang, values);
  const posts = {};
  const order = [];
  const numbers = { community: 0, list: 0 };
  for (const item of result.plan) {
    numbers[item.group] += 1;
    const folder = item.group === "community" ? "posts" : "awesome";
    const path = `${folder}/${hourText(numbers[item.group])}-${item.id.replace(/^list-/, "")}.md`;
    posts[path] = postMd(item, result, lang);
    order.push(`1. ${when(item, lang)}: [${item.name}](${path})`);
  }
  const readme = [
    `# ${label("readme_title", { name: facts.name })}`,
    "",
    label("intro", { date: facts.today }),
    "",
    label("placeholders"),
    "",
    `## ${label("files")}`,
    "",
    `- [audit.md](audit.md): ${label("f_audit")}`,
    `- [recommendations.md](recommendations.md): ${label("f_reco")}`,
    `- [calendar.md](calendar.md): ${label("f_calendar")}`,
    `- [launch.ics](launch.ics): ${label("f_ics")}`,
    `- [replies.md](replies.md): ${label("f_faq")}`,
    `- \`posts/\`: ${label("f_posts")}`,
    `- \`awesome/\`: ${label("f_lists")}`,
    "",
    `## ${label("order")}`,
    "",
    ...order,
    "",
    `## ${label("rules_title")}`,
    "",
    label("rules"),
    "",
  ];
  const faq = [`# ${label("faq_title")}`, "", label("faq_note"), ""];
  for (const item of result.replies) faq.push(`## ${item.q}`, "", item.a, "");
  const data = {
    repo: facts.full_name,
    date: facts.today,
    audit: result.audit,
    picks: result.picks,
    plan: result.plan,
    drafts: result.drafts,
    replies: result.replies,
  };
  return {
    "README.md": readme.join("\n"),
    "audit.md": auditMd(result, lang),
    "recommendations.md": recoMd(result, lang),
    "calendar.md": calendarMd(result, lang),
    "launch.ics": calendarIcs(result),
    "replies.md": faq.join("\n"),
    ...posts,
    "kit.json": `${JSON.stringify(data, null, 2)}\n`,
  };
}
