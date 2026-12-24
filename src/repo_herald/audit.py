"""Pre-launch checklist for a repository. Mirrored in site/js/engine.js."""

from __future__ import annotations

from repo_herald.knowledge import fill, knowledge

ORDER = {"high": 0, "medium": 1, "low": 2}


def topic_ideas(facts: dict) -> str:
    """Up to five real topics of its kinds that the repository does not use yet."""
    ideas = []
    if facts["language"]:
        ideas.append(facts["language"].lower().replace("+", "p").replace("#", "sharp"))
    kinds = knowledge()["rules"]["kinds"]
    for kind in facts["kinds"]:
        ideas += kinds[kind]["topics"][:3]
    unique = []
    for idea in ideas:
        if idea not in facts["topics"] and idea not in unique and " " not in idea:
            unique.append(idea)
    return ",".join(unique[:5]) or "open-source"


def audit(facts: dict, lang: str = "en") -> dict:
    """Every check with its state, priority and a concrete fix, most urgent first."""
    browser = any(k in facts["kinds"] for k in ("webapp", "webgame"))
    visual = any(k in facts["kinds"] for k in ("game", "webgame", "tui", "webapp", "desktop"))
    checks = [
        ("image_top", "high", 0 < facts["image_line"] <= 60),
        ("tagline", "high", 20 <= len(facts["description"]) <= 200),
        ("install", "medium" if browser else "high", bool(facts["install"])),
        ("license", "high", bool(facts["license"])),
        ("topics", "high", len(facts["topics"]) >= 5),
        ("homepage", "high" if browser else "medium", bool(facts["homepage"])),
        ("demo", "high" if browser else "low", bool(facts["demo"])),
        ("animated", "medium" if visual else "low", facts["image_animated"]),
        ("release", "medium", bool(facts["release"])),
        ("usage", "medium", facts["has_usage"]),
        ("ci", "medium", facts["has_ci"]),
        ("active", "medium", facts["pushed_days"] <= 90),
        ("contributing", "low", facts["has_contributing"]),
        ("good_first_issue", "low", facts["good_first_issues"] > 0),
        ("issue_templates", "low", facts["has_templates"]),
        ("social_preview", "low", None),
    ]
    weights = knowledge()["rules"]["audit_points"]
    texts = knowledge()["texts"]["audit"]
    values = dict(facts, topic_ideas=topic_ideas(facts))
    items = []
    earned = total = 0
    for check, priority, passed in checks:
        if passed is not None:
            total += weights[priority]
            earned += weights[priority] if passed else 0
        items.append(
            {
                "id": check,
                "priority": priority,
                "state": "manual" if passed is None else ("pass" if passed else "fail"),
                "title": fill(texts[check]["title"][lang], values),
                "why": fill(texts[check]["why"][lang], values),
                "fix": fill(texts[check]["fix"][lang], values),
            }
        )
    states = {"fail": 0, "manual": 1, "pass": 2}
    items.sort(key=lambda item: (states[item["state"]], ORDER[item["priority"]]))
    return {"score": earned * 100 // total, "items": items}
