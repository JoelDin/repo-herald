"""Turn a GitHub snapshot into the facts the rest of the engine works with.

No network and no clock here: "now" is the moment the snapshot was taken, so the same
snapshot always gives the same result. Mirrored in site/js/engine.js.
"""

from __future__ import annotations

import re
from datetime import date

from repo_herald.knowledge import knowledge

BADGE = re.compile(r"shields\.io|badge|/workflows/|codecov|star-history", re.I)
IMAGE = re.compile(r"!\[[^\]]*\]\(([^) ]+)[^)]*\)|<img[^>]*src=[\"']([^\"']+)[\"']", re.I)
VIDEO = re.compile(r"^https://github\.com/user-attachments/assets/[A-Za-z0-9-]+$")
LINK = re.compile(r"\[([^\]]*)\]\((https?://[^) ]+)\)")
INSTALL = re.compile(
    r"^(?:python3? -m )?(pipx install|pip3? install|uv tool install|uvx|npx|npm i|npm install"
    r"|pnpm add|yarn add|brew install|cargo install|go install|docker run|docker compose up"
    r"|composer require|gem install|flatpak install|sudo dnf install|sudo apt install"
    r"|yay -S|scoop install|winget install|curl [^|]*\| *(sudo )?(ba)?sh|bash <\(curl)\b"
)
DEMO_WORDS = re.compile(r"demo|try it|play|live|website|open the app|web app", re.I)
FEATURE_HEADING = re.compile(r"feature|highlight|what you get|what it does", re.I)
USAGE_HEADING = re.compile(
    r"usage|quick start|getting started|how to|example|use it|commands|first steps|play in", re.I
)
EXAMPLES = {
    "Python": "pipx install {repo}",
    "JavaScript": "npx {repo}",
    "TypeScript": "npx {repo}",
    "Rust": "cargo install {repo}",
    "Go": "go install github.com/{owner}/{repo}@latest",
}


def day_number(iso: str) -> int:
    """Days since year 1 for an ISO date or timestamp."""
    return date.fromisoformat(iso[:10]).toordinal()


def normalize(value: str) -> str:
    """Lowercase words separated by single spaces, with a space at both ends."""
    return " " + re.sub(r"[^a-z0-9+#]+", " ", value.lower()).strip() + " "


def has_phrase(haystack: str, phrase: str) -> bool:
    return normalize(phrase) in haystack


def clean_inline(value: str) -> str:
    """Markdown or HTML line to plain text."""
    value = re.sub(r"<[^>]*>", "", value)
    value = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", value)
    value = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", value)
    value = re.sub(r"\*\*|__|`|\*", "", value)
    return re.sub(r"[ \t]+", " ", value).strip()


def drop_leading_symbols(value: str) -> str:
    """Remove emoji and bullets before the first letter or digit."""
    return re.sub(r"^[^A-Za-z0-9(¿¡À-ÿ]+", "", value)


def close_parenthesis(value: str) -> str:
    """Drop a parenthesis that was opened but not closed."""
    at = value.rfind(" (")
    return value[:at] if at > 0 and ")" not in value[at:] else value


def cut(value: str, limit: int) -> str:
    """Shorten at the last natural pause before the limit."""
    if len(value) <= limit:
        return value
    head = value[:limit]
    for mark in (". ", ": ", "; ", ", "):
        at = head.rfind(mark)
        if at >= limit // 3:
            return close_parenthesis(head[:at])
    words = head.split(" ")[:-1] or [head]
    while len(words) > 1 and words[-1].lower() in knowledge()["rules"]["dangling"]:
        words.pop()
    return close_parenthesis(" ".join(words))


def first_sentence(value: str) -> str:
    at = value.find(". ")
    value = value if at < 0 else value[:at]
    return re.sub(r"[. ]+$", "", value)


def short_tagline(value: str) -> str:
    """The part before the first pause when it stands on its own, for titles."""
    if len(value) <= 60:
        return value
    for mark in (": ", " — ", "; "):
        at = value.find(mark)
        if 15 <= at <= 72:
            return value[:at]
    return cut(value, 72)


def entry_tagline(value: str) -> str:
    """Awesome lists ask for a capital letter and no leading article."""
    value = re.sub(r"^(A|An|The) ", "", value)
    return value[:1].upper() + value[1:]


def is_install(line: str, repo: str) -> bool:
    """A command that installs this project, not one of its dependencies."""
    if not INSTALL.match(line):
        return False
    if re.match(r"^(curl|bash|docker compose)", line):
        return True
    low = line.lower()
    return any(len(w) >= 3 and w in low for w in re.split(r"[-_.]+", repo.lower()))


def parse_readme(readme: str, repo: str) -> dict:
    """Headings, first image, features and install line of a README."""
    lines = readme.replace("\r\n", "\n").split("\n")
    headings: list[str] = []
    prose: list[str] = []
    code: list[str] = []
    images: list[list] = []
    links: list[list[str]] = []
    features: list[str] = []
    fenced = False
    in_features = False
    for number, line in enumerate(lines, 1):
        if re.match(r"^[ \t]*(```|~~~)", line):
            fenced = not fenced
            continue
        if fenced:
            code.append(re.sub(r"^\$ ", "", line.strip()))
            continue
        for match in IMAGE.finditer(line):
            url = match.group(1) or match.group(2)
            if not BADGE.search(url):
                images.append([number, url])
        if VIDEO.match(line.strip()):
            images.append([number, line.strip() + ".mp4"])
        for match in LINK.finditer(line):
            links.append([match.group(1), match.group(2)])
        heading = re.match(r"^#{1,4} +(.*)$", line)
        if heading:
            title = clean_inline(heading.group(1))
            headings.append(title)
            in_features = bool(FEATURE_HEADING.search(title))
            continue
        plain = clean_inline(line)
        if plain:
            prose.append(plain)
        if in_features:
            bullet = re.match(r"^[-*+] +(.*)$", line)
            if bullet:
                features.append(clean_inline(bullet.group(1)))
            elif features and re.match(r"^[ \t]+[^ \t]", line):
                features[-1] += " " + plain
    install = next((c for c in code if is_install(c, repo)), "")
    return {
        "headings": headings,
        "prose": " ".join(prose),
        "images": images,
        "links": links,
        "install": install,
        "features": [f for f in (drop_leading_symbols(x) for x in features) if f],
    }


def tidy_feature(value: str) -> str:
    return re.sub(r"[.,:; ]+$", "", cut(first_sentence(value), 130)) + "."


def detect_kinds(topics: list[str], head: str, body: str, tree: list[str], homepage: str):
    """Kinds of project with enough evidence, strongest first."""
    rules = knowledge()["rules"]
    scores: dict[str, int] = {}
    for kind, spec in rules["kinds"].items():
        score = 4 * sum(1 for t in spec["topics"] if t in topics)
        score += 3 * sum(1 for w in spec["words"] if has_phrase(head, w))
        score += min(3, sum(1 for w in spec["words"] if has_phrase(body, w)))
        score += 3 * sum(1 for f in spec.get("files", []) if f in tree)
        scores[kind] = score
    limit = rules["kind_threshold"]
    if scores["game"] >= limit and homepage:
        scores["webgame"] += limit
    kinds = [k for k in scores if scores[k] >= limit]
    order = list(scores)
    return sorted(kinds, key=lambda k: (-scores[k], order.index(k)))


def display_name(repo: str, kinds: list[str]) -> str:
    """Title Case for things people play or open, the bare name for tools."""
    if any(k in kinds for k in ("game", "webapp", "desktop", "mobile")) and repo == repo.lower():
        words = [w for w in re.split(r"[-_]+", repo) if w]
        return " ".join(w[:1].upper() + w[1:] for w in words)
    return repo


def build_facts(snapshot: dict, profile: dict | None = None) -> dict:
    """Everything the engine needs to know about one repository."""
    profile = profile or {}
    repo = snapshot["repo"]
    owner, name = repo["full_name"].split("/")
    readme = parse_readme(snapshot.get("readme") or "", name)
    now = day_number(snapshot["fetched_at"])
    topics = list(repo.get("topics") or [])
    tree = snapshot.get("tree") or []
    lower_tree = [p.lower() for p in tree]
    description = drop_leading_symbols(clean_inline(repo.get("description") or ""))
    repo_url = f"https://github.com/{repo['full_name']}"
    homepage = (repo.get("homepage") or "").strip()
    if repo_url.lower() in homepage.lower():
        homepage = ""
    demo = homepage
    if not demo:
        for label, url in readme["links"]:
            if DEMO_WORDS.search(label) and "github.com" not in url and not BADGE.search(url):
                demo = url
                break
    head = normalize(f"{name} {description}")
    body = normalize(readme["prose"][:4000])
    kinds = detect_kinds(topics, head, body, tree, homepage)
    tagline = re.sub(r"[. ]+$", "", profile.get("tagline") or first_sentence(description))
    if not tagline:
        tagline = "[Describe it in one sentence]"
    releases = snapshot.get("releases") or []
    images = readme["images"]
    animated = re.compile(r"\.(gif|mp4|webm)(\?.*)?$", re.I)
    license_id = repo.get("license") or ""
    if license_id == "NOASSERTION":
        license_id = "see LICENSE"
    example = EXAMPLES.get(repo.get("language") or "", "npx {repo}")
    if (repo.get("language") or "") not in EXAMPLES:
        example = f"git clone {repo_url} && cd {name} && ./run.sh"
    highlights = profile.get("highlights") or [tidy_feature(f) for f in readme["features"][:5]]
    return {
        "full_name": repo["full_name"],
        "owner": owner,
        "repo": name,
        "slug": re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"),
        "name": profile.get("name") or display_name(name, kinds),
        "description": description,
        "tagline": tagline,
        "short": profile.get("short") or short_tagline(tagline),
        "topics": topics,
        "language": repo.get("language") or "",
        "license": license_id,
        "homepage": homepage,
        "demo": demo,
        "repo_url": repo_url,
        "stars": repo.get("stars") or 0,
        "contributors": snapshot.get("contributors") or 0,
        "age_days": now - day_number(repo["created_at"]),
        "pushed_days": max(0, now - day_number(repo["pushed_at"])),
        "release": releases[0] if releases else "",
        "kinds": kinds,
        "head": head,
        "install": profile.get("install") or readme["install"],
        "install_example": example.replace("{repo}", name).replace("{owner}", owner),
        "highlights": highlights,
        "image_line": images[0][0] if images else 0,
        "image_animated": any(line <= 60 and animated.search(url) for line, url in images),
        "has_usage": any(USAGE_HEADING.search(h) for h in readme["headings"]),
        "has_ci": any(p.startswith(".github/workflows/") for p in lower_tree),
        "has_contributing": any(
            p in ("contributing.md", ".github/contributing.md", "docs/contributing.md")
            for p in lower_tree
        ),
        "has_templates": any(p.startswith(".github/issue_template") for p in lower_tree),
        "good_first_issues": snapshot.get("good_first_issues") or 0,
        "today": snapshot["fetched_at"][:10],
    }
