"""Generate tests/golden.json: what the Python engine answers for many repositories.

Every case is a small patch over one of the snapshots in tests/fixtures. The JavaScript tests
apply the same patches and must build exactly the same launch kit, byte for byte.

    python scripts/make_golden.py              # 300 cases, fixed seed
    python scripts/make_golden.py --fetch      # download the fixtures again first
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
from pathlib import Path

from repo_herald import github
from repo_herald.kit import analyze, build_files
from repo_herald.knowledge import knowledge

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
GOLDEN = ROOT / "tests" / "golden.json"
REPOS = [
    "keycap-gambit",
    "lowpass",
    "hostpilot",
    "panel-domotico-esp32",
    "grub-theme-kit",
    "monte-galicia",
    "perfboard-planner",
    "php-mongodb-photo-gallery",
    "usc-invaders",
    "padel-racket-recommender",
]
DESCRIPTIONS = [
    "",
    "🚀 A tool. It does things. Really.",
    "An SDK for the terminal: parse, lint and test (fast) your developer notes, with a web app",
    "Aplicación para jugar al pádel — estadísticas; vídeo, análisis y más cosas que no caben aquí",
    "The self-hosted photo library with Docker Compose that you always wanted, but smaller and",
    "Roguelike 'deckbuilder' with \"quotes\", commas, and an unclosed (parenthesis that goes on",
    "👨‍👩‍👧‍👦 Emoji first then a rather long sentence about a Linux desktop systemd service",
]


def digest(value) -> str:
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def apply_patch(snapshot: dict, patch: dict) -> dict:
    """Shallow merge, with "repo" merged one level deeper."""
    result = copy.deepcopy(snapshot)
    for key, value in patch.items():
        if key == "repo":
            result["repo"].update(value)
        else:
            result[key] = value
    return result


def random_case(rng: random.Random, topics: list[str], languages: list[str]) -> dict:
    repo = {}
    if rng.random() < 0.7:
        repo["topics"] = rng.sample(topics, rng.randint(0, 9))
    if rng.random() < 0.6:
        repo["language"] = rng.choice(languages)
    if rng.random() < 0.6:
        repo["description"] = rng.choice(DESCRIPTIONS)
    if rng.random() < 0.4:
        repo["homepage"] = rng.choice(["", "https://example.org/", "https://github.com/JoelDin"])
    if rng.random() < 0.4:
        repo["license"] = rng.choice(["", "MIT", "NOASSERTION", "GPL-3.0"])
    if rng.random() < 0.6:
        repo["stars"] = rng.choice([0, 9, 40, 51, 100, 5000])
    if rng.random() < 0.6:
        repo["created_at"] = f"{rng.randint(2019, 2026)}-0{rng.randint(1, 9)}-11T08:00:00Z"
    patch = {"repo": repo}
    if rng.random() < 0.5:
        patch["releases"] = rng.choice([[], ["v1.0.0", "v0.9.0"]])
    if rng.random() < 0.5:
        patch["contributors"] = rng.randint(0, 10)
    if rng.random() < 0.5:
        month, day = rng.randint(1, 12), rng.randint(1, 28)
        patch["fetched_at"] = f"2027-{month:02d}-{day:02d}T23:30:00Z"
    if rng.random() < 0.3:
        patch["tree"] = rng.choice(
            [[], ["CONTRIBUTING.md", "compose.yaml", ".github/ISSUE_TEMPLATE/a.yml"]]
        )
    if rng.random() < 0.2:
        patch["readme"] = rng.choice(
            ["", "# Hi\r\n\r\n## Features\r\n\r\n- **One**: a [link](http://a.b).\r\n  more\r\n"]
        )
    profile = {}
    if rng.random() < 0.3:
        profile["ai_assisted"] = rng.random() < 0.5
    if rng.random() < 0.3:
        profile.update(why="Because. {name} was missing.", comparison="Nothing else does it.")
    if rng.random() < 0.3:
        profile["start"] = f"2026-12-{rng.randint(1, 31):02d}"
    if rng.random() < 0.2:
        profile["exclude"] = ["show-hn", "r-python"]
    if rng.random() < 0.2:
        profile["posts"] = {"r-sideproject": {"title": "My own title", "body": "Mine: {name}"}}
        profile["faq"] = [{"q": "Why did you make it?", "a": "For fun."}]
    return {"fixture": rng.choice(REPOS), "patch": patch, "profile": profile}


def answer(case: dict, fixtures: dict) -> dict:
    snapshot = apply_patch(fixtures[case["fixture"]], case["patch"])
    result = analyze(snapshot, case["profile"], case["lang"])
    files = build_files(result, case["lang"])
    return {
        "facts": digest(result["facts"]),
        "picks": {
            group: [f"{hit['id']}:{hit['score']}" for hit in hits]
            for group, hits in result["picks"].items()
        },
        "audit": result["audit"]["score"],
        "files": {path: digest(content) for path, content in files.items()}
        if not case["patch"]
        else digest(files),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cases", type=int, default=300)
    parser.add_argument("--fetch", action="store_true", help="download the fixtures again")
    args = parser.parse_args()
    if args.fetch:
        FIXTURES.mkdir(parents=True, exist_ok=True)
        for repo in REPOS:
            data = json.dumps(github.download(f"JoelDin/{repo}"), ensure_ascii=False, indent=1)
            (FIXTURES / f"{repo}.json").write_text(data + "\n", "utf-8")
    fixtures = {r: json.loads((FIXTURES / f"{r}.json").read_text("utf-8")) for r in REPOS}

    data = knowledge()
    kinds = data["rules"]["kinds"].values()
    keywords = {k for e in data["communities"] for k in e["keywords"]}
    topics = sorted(keywords | {t for kind in kinds for t in kind["topics"]})
    languages = sorted({lang for e in data["communities"] for lang in e["languages"]} | {"", "Zig"})
    rng = random.Random(2026)
    cases = [
        {"fixture": repo, "patch": {}, "profile": {}, "lang": lang}
        for repo in REPOS
        for lang in ("en", "es")
    ]
    while len(cases) < args.cases:
        case = random_case(rng, topics, languages)
        cases.append({**case, "lang": rng.choice(["en", "es"])})
    for case in cases:
        case["expect"] = answer(case, fixtures)
    lines = ",\n".join(json.dumps(c, ensure_ascii=False, separators=(",", ":")) for c in cases)
    GOLDEN.write_text(f"[\n{lines}\n]\n", "utf-8")
    print(f"Wrote {GOLDEN.relative_to(ROOT)}: {len(cases)} cases")


if __name__ == "__main__":
    main()
