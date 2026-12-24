// Read a public repository with GitHub's REST API, straight from the browser and without a token.
// makeSnapshot mirrors make_snapshot in src/repo_herald/github.py.

const API = "https://api.github.com";
const CACHE_MS = 6 * 3600 * 1000;

/** An error with a code the interface can translate. */
export class HeraldError extends Error {
  constructor(code, values = {}) {
    super(code);
    this.code = code;
    this.values = values;
  }
}

export function parseRepo(input) {
  const value = input.trim();
  const match = value.match(/^(?:https?:\/\/|git@|ssh:\/\/git@)?(?:www\.)?github\.com[/:](.+)$/);
  const path = (match ? match[1] : value).split("?")[0].split("#")[0].replace(/^\/+|\/+$/g, "");
  let parts = path.split("/");
  if (match) parts = parts.slice(0, 2);
  if (parts.length === 2 && parts[1].endsWith(".git")) parts[1] = parts[1].slice(0, -4);
  const valid = parts.length === 2 && parts.every((p) => /^[A-Za-z0-9._-]+$/.test(p) && !/^\.+$/.test(p));
  if (!valid) throw new HeraldError("bad_repo", { value });
  return parts.join("/");
}

async function get(path, missingOk = false) {
  let response;
  try {
    response = await fetch(API + path, { headers: { Accept: "application/vnd.github+json" } });
  } catch {
    throw new HeraldError("network");
  }
  if (response.ok) return response.status === 204 ? null : response.json();
  if (missingOk && [404, 409, 451].includes(response.status)) return null;
  if ([403, 429].includes(response.status) && response.headers.get("X-RateLimit-Remaining") === "0") {
    const reset = Number(response.headers.get("X-RateLimit-Reset")) * 1000;
    throw new HeraldError("rate", { minutes: Math.max(1, Math.round((reset - Date.now()) / 60000)) });
  }
  throw new HeraldError(response.status === 404 ? "not_found" : "http", { status: response.status });
}

const decode = (content) =>
  new TextDecoder().decode(Uint8Array.from(atob(content.replace(/\s/g, "")), (c) => c.charCodeAt(0)));

export function makeSnapshot(repo, readme, got, now) {
  const tree = (got.tree?.tree ?? []).map((item) => item.path);
  return {
    fetched_at: `${now.toISOString().slice(0, 19)}Z`,
    repo: {
      full_name: repo.full_name,
      description: repo.description || "",
      homepage: repo.homepage || "",
      language: repo.language || "",
      topics: repo.topics ?? [],
      license: repo.license?.spdx_id || "",
      stars: repo.stargazers_count || 0,
      created_at: repo.created_at,
      pushed_at: repo.pushed_at,
    },
    readme,
    releases: (got.releases ?? []).filter((r) => !r.draft && !r.prerelease).map((r) => r.tag_name),
    tree: tree.filter((p) => !p.includes("/") || /^(\.github|docs)\//.test(p)).slice(0, 400),
    good_first_issues: (got.issues ?? []).filter((i) => !("pull_request" in i)).length,
    contributors: (got.contributors ?? []).filter((c) => !c.login.endsWith("[bot]")).length,
  };
}

async function download(name) {
  const repo = await get(`/repos/${name}`);
  const base = `/repos/${repo.full_name}`;
  const [readme, releases, tree, issues, contributors] = await Promise.all([
    get(`${base}/readme`, true),
    get(`${base}/releases?per_page=5`, true),
    get(`${base}/git/trees/HEAD?recursive=1`, true),
    get(`${base}/issues?labels=good%20first%20issue&state=open&per_page=5`, true),
    get(`${base}/contributors?per_page=10`, true),
  ]);
  const text = readme?.content ? decode(readme.content) : "";
  return makeSnapshot(repo, text, { releases, tree, issues, contributors }, new Date());
}

/** A snapshot, kept for six hours in this browser tab to save GitHub requests. */
export async function load(name) {
  const key = `herald:${name.toLowerCase()}`;
  try {
    const saved = JSON.parse(sessionStorage.getItem(key));
    if (saved && Date.now() - Date.parse(saved.fetched_at) < CACHE_MS) return saved;
  } catch {
    // Storage can be blocked: go on without it.
  }
  const snapshot = await download(name);
  try {
    sessionStorage.setItem(key, JSON.stringify(snapshot));
  } catch {
    // Full or blocked.
  }
  return snapshot;
}
