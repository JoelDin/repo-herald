import copy
import json
from datetime import date
from pathlib import Path

import pytest
from conftest import snapshot

from repo_herald.facts import build_facts, cut, is_install, parse_readme, short_tagline
from repo_herald.kit import analyze, build_files
from repo_herald.schedule import in_quiet_period


def ids(hits):
    return [h["id"] for h in hits]


def test_facts_of_a_real_game(game):
    facts = build_facts(game)
    assert facts["name"] == "Keycap Gambit"
    assert facts["kinds"][:2] == ["game", "tui"]
    assert facts["install"].startswith("pipx install https://github.com/JoelDin/keycap-gambit")
    assert facts["short"] == "Balatro meets monkeytype in your terminal"
    assert facts["image_line"] > 0 and facts["image_animated"]
    assert len(facts["highlights"]) == 5


def test_badges_are_not_screenshots():
    readme = "# X\n![ci](https://github.com/a/b/actions/workflows/ci.yml/badge.svg)\n![](https://img.shields.io/x)"
    assert parse_readme(readme, "x")["images"] == []


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("pipx install keycap-gambit", True),
        ("python -m pip install keycap-gambit", True),
        ("docker compose up -d", True),
        ("curl -fsSL https://x.dev/i.sh | sh", True),
        ("pip install pillow", False),
        ("npm install", False),
        ("docker run -p 27017:27017 mongo", False),
        ("git clone https://github.com/a/keycap-gambit", False),
    ],
)
def test_install_lines(line, expected):
    assert is_install(line, "keycap-gambit") is expected


def test_titles_are_cut_at_natural_pauses():
    assert short_tagline("Short one") == "Short one"
    long = "Fly a jet low and fast through an endless canyon: dodge rocks and thread bridges"
    assert short_tagline(long) == "Fly a jet low and fast through an endless canyon"
    assert cut("one two three for the many people who read it", 18) == "one two three"
    assert "(" not in cut(
        "An isometric game of a small town (Lugo, Galicia) with maps and more", 45
    )


def test_recommendations_follow_the_project():
    game = analyze(snapshot("keycap-gambit"))["picks"]
    assert "r-roguelites" in ids(game["community"])
    assert ids(game["list"])[0] == "list-ttygames"
    everything = sum((ids(game[g]) for g in game), [])
    assert "r-roguelikes" not in everything, "a roguelite is off topic there"
    assert "ch-flathub" not in everything, "Flathub does not take terminal programs"
    board = analyze(snapshot("panel-domotico-esp32"))["picks"]
    assert {"r-homeassistant", "r-esp32"} <= set(ids(board["community"]))
    assert not set(ids(board["community"])) & {"r-roguelites", "r-playmygame"}


def test_young_projects_wait(game):
    later = {h["id"]: h["missing"] for h in analyze(game)["picks"]["later"]}
    assert "180 days" in later["list-tuis"][0]
    assert len(later["list-open-source-games"]) == 2
    old = copy.deepcopy(game)
    old["repo"].update(created_at="2020-01-01T00:00:00Z", stars=60)
    assert "list-tuis" in ids(analyze(old)["picks"]["list"])


def test_ai_assisted_projects_skip_places_that_ban_them(game):
    old = copy.deepcopy(game)
    old["repo"]["created_at"] = "2020-01-01T00:00:00Z"
    old["contributors"] = 5
    assert "r-opensource" in ids(analyze(old)["picks"]["community"])
    assert "r-opensource" in ids(analyze(old, {"ai_assisted": True})["picks"]["avoid"])


def test_audit_scores_and_fixes(game):
    audit = analyze(game)["audit"]
    states = {i["id"]: i["state"] for i in audit["items"]}
    assert states["image_top"] == states["license"] == "pass"
    assert states["release"] == "fail"
    assert states["social_preview"] == "manual"
    fix = next(i["fix"] for i in audit["items"] if i["id"] == "release")
    assert "--repo JoelDin/keycap-gambit" in fix
    empty = copy.deepcopy(game)
    empty.update(readme="", tree=[], releases=[])
    empty["repo"].update(topics=[], description="", license="", homepage="")
    empty["repo"]["pushed_at"] = "2020-01-01T00:00:00Z"
    empty["repo"]["created_at"] = "2020-01-01T00:00:00Z"
    assert analyze(empty)["audit"]["score"] == 0


@pytest.mark.parametrize("path", sorted((Path(__file__).parent / "fixtures").glob("*.json")))
@pytest.mark.parametrize("start", ["2026-12-24", "2027-03-01", "2027-12-30"])
def test_calendar_is_staggered(path, start):
    plan = analyze(json.loads(path.read_text("utf-8")), {"start": start})["plan"]
    days = [date.fromisoformat(i["date"]) for i in plan]
    assert len(days) == len(set(days)), "one place per day"
    assert min(days) >= date.fromisoformat(start)
    assert not any(in_quiet_period(d) for d in days)
    reddit = [d for d, i in zip(days, plan, strict=True) if i["id"].startswith("r-")]
    assert all((b - a).days >= 3 for a, b in zip(reddit, reddit[1:], strict=False))
    webdev = [d for d, i in zip(days, plan, strict=True) if i["id"] == "r-webdev"]
    assert all(d.weekday() == 5 for d in webdev), "Showoff Saturday"


@pytest.mark.parametrize("path", sorted((Path(__file__).parent / "fixtures").glob("*.json")))
def test_every_place_gets_its_own_text(path):
    result = analyze(json.loads(path.read_text("utf-8")))
    bodies = [result["drafts"][h["id"]]["body"] for h in result["picks"]["community"]]
    assert len(set(bodies)) == len(bodies)


def test_drafts_never_ask_for_stars():
    for name in ("keycap-gambit", "lowpass", "hostpilot"):
        result = analyze(snapshot(name))
        for draft in result["drafts"].values():
            body = (draft["title"] + draft["body"]).lower()
            assert "upvote" not in body and "give it a star" not in body
            assert "{" not in body


def test_hacker_news_gets_an_outline_not_a_text(game):
    draft = analyze(game)["drafts"]["show-hn"]
    assert draft["title"].startswith("Show HN: Keycap Gambit")
    assert "Write the first comment yourself" in draft["body"]


def test_profile_fills_the_blanks(game):
    profile = {
        "why": "I wanted a reason to practise.",
        "audience": "People who like score chasing.",
        "comparison": "Monkeytype measures; this is a run.",
        "posts": {"r-commandline": {"title": "Mine", "body": "All mine"}},
        "faq": [{"q": "Vim keys?", "a": "Not yet."}],
        "exclude": ["pycoders"],
    }
    result = analyze(game, profile)
    assert result["drafts"]["r-commandline"] == {"title": "Mine", "body": "All mine"}
    assert "I wanted a reason to practise." in result["drafts"]["r-sideproject"]["body"]
    assert "[Why did you" not in json.dumps(result["drafts"])
    commandline = analyze(game)["drafts"]["r-commandline"]["body"]
    assert "Did you use AI tools?" in commandline, "it asks for disclosure"
    assert result["replies"][0]["q"] == "Vim keys?"
    assert "pycoders" not in ids(result["picks"]["community"])


@pytest.mark.parametrize("lang", ["en", "es"])
def test_kit_files(game, lang):
    result = analyze(game, lang=lang)
    files = build_files(result, lang)
    assert {"README.md", "audit.md", "calendar.md", "launch.ics", "kit.json"} <= files.keys()
    linked = [
        line.split("](")[1].rstrip(")") for line in files["README.md"].split("\n") if "/0" in line
    ]
    assert linked and all(path in files for path in linked)
    assert json.loads(files["kit.json"])["repo"] == "JoelDin/keycap-gambit"
    assert files["launch.ics"].count("BEGIN:VEVENT") == len(result["plan"])
    assert "\n" not in files["launch.ics"].replace("\r\n", "")
