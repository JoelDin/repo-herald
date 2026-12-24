"""Write post drafts, pull request texts and prepared replies. Mirrored in site/js/engine.js."""

from __future__ import annotations

import re

from repo_herald.facts import entry_tagline
from repo_herald.knowledge import fill, knowledge

CATEGORIES = (("game", "games"), ("devtool", "programming"), ("devops", "system-monitor"))


def draft_values(facts: dict, profile: dict) -> dict:
    """Values shared by every template."""
    missing = knowledge()["texts"]["missing"]
    browser = any(k in facts["kinds"] for k in ("webapp", "webgame"))
    best_url = facts["demo"] if browser and facts["demo"] else facts["repo_url"]
    tries = []
    plain = []
    if facts["demo"]:
        tries.append(f"Try it without installing: {facts['demo']}")
        plain.append(f"Demo: {facts['demo']}")
    if facts["install"]:
        tries.append(f"Install it:\n\n    {facts['install']}")
        plain.append(f"Install: {facts['install']}")
    tries.append(f"Source code: {facts['repo_url']}")
    plain.append(f"Source code: {facts['repo_url']}")
    license_id = facts["license"]
    return {
        **{k: facts[k] for k in ("name", "tagline", "short", "language", "repo_url")},
        "license": license_id or "no licence yet",
        "best_url": best_url,
        "why": profile.get("why") or missing["why"]["en"],
        "audience": profile.get("audience") or missing["audience"]["en"],
        "comparison": profile.get("comparison") or missing["comparison"]["en"],
        "features": "\n".join(f"- {h}" for h in facts["highlights"]) or missing["features"]["en"],
        "try": "\n\n".join(tries),
        "try_plain": "\n   ".join(plain),
        "license_answer": f"Yes. It is under the {license_id} licence, so you can use, change and "
        "share it as long as you follow its terms."
        if license_id
        else "[There is no licence yet: add one before launching.]",
    }


def tidy(body: str) -> str:
    """Drop the gaps left by empty blocks."""
    return re.sub(r"\n{3,}", "\n\n", body).strip()


def draft(entry: dict, facts: dict, profile: dict, note: str, turn: int = 0) -> dict:
    """Title and body for one community, unless the profile brings its own text.

    Turn counts the drafts already written from the same template, so that two places never get
    the same layout and title one after another.
    """
    texts = knowledge()["texts"]
    own = (profile.get("posts") or {}).get(entry["id"]) or {}
    lead = texts["leads"][entry["lead"]]
    template = texts["drafts"][entry["template"]]
    values = draft_values(facts, profile)
    values["ask"] = texts["asks"].get(entry["id"], lead["ask"])
    values["place"] = entry["name"]
    body = template["body"]
    title = template.get("title") or lead["title"]
    if isinstance(body, list):
        body = body[turn % len(body)]
        title = texts["titles"][turn % len(texts["titles"])] or title
    values["note"] = note
    if entry["ai"] in ("disclose", "reviewed"):
        body += "\n\n" + texts["missing"]["made"]["en"]
    return {
        "title": own.get("title") or fill(title, values),
        "body": tidy(own.get("body") or fill(body, values)),
    }


def list_entry(entry: dict, facts: dict) -> dict:
    """The exact line to add to an awesome list, with its file and section."""
    spec = entry["entry"]
    sections = spec["section"] or {}
    section = next((sections[k] for k in facts["kinds"] if k in sections), "")
    category = next((name for kind, name in CATEGORIES if kind in facts["kinds"]), "utility")
    tagline = entry_tagline(facts["tagline"])
    if spec["file"].endswith(".csv"):
        tagline = '"' + tagline.replace('"', '""') + '."'
    values = {
        "name": facts["name"],
        "url": facts["repo_url"],
        "git": facts["repo_url"],
        "homepage": facts["homepage"],
        "tagline": tagline,
        "category": category,
        "owner": facts["owner"],
        "repo": facts["repo"],
        "license": facts["license"],
        "language": facts["language"],
        "slug": facts["slug"],
    }
    return {
        "file": fill(spec["file"], values),
        "section": section or sections.get("default", ""),
        "line": fill(spec["format"], values),
    }


def replies(facts: dict, profile: dict) -> list[dict]:
    """Answers to the usual questions; the author's own answers come first."""
    values = draft_values(facts, profile)
    own = [{"q": item["q"], "a": item["a"]} for item in profile.get("faq") or []]
    asked = {item["q"] for item in own}
    for item in knowledge()["texts"]["faq"]:
        question = fill(item["q"], values)
        if question in asked or (item["id"] == "language" and not facts["language"]):
            continue
        own.append({"q": question, "a": fill(item["a"], values)})
    return own
