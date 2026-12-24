"""Score every community against a repository. Mirrored in site/js/engine.js."""

from __future__ import annotations

from repo_herald.facts import has_phrase
from repo_herald.knowledge import knowledge, text

GROUPS = ("community", "list", "channel")


def reach_points(count: int | None) -> int:
    rules = knowledge()["rules"]
    if count is None:
        return rules["reach_unknown"]
    return next(points for size, points in rules["reach_steps"] if count >= size)


def gate_problems(entry: dict, facts: dict, profile: dict, lang: str) -> tuple[str, list[str]]:
    """Status of a community for this repository and what is missing."""
    gates = entry["gates"]
    if entry["promo"]["policy"] == "no":
        return "avoid", [text("gates", "policy_no", lang)]
    if gates.get("no_ai") and profile.get("ai_assisted"):
        return "avoid", [text("gates", "no_ai", lang)]
    missing = []
    for gate, have in (
        ("min_age_days", facts["age_days"]),
        ("min_stars", facts["stars"]),
        ("min_contributors", facts["contributors"]),
    ):
        need = gates.get(gate)
        if need and have < need:
            missing.append(text("gates", gate, lang, need=need, have=have))
    if gates.get("needs_release") and not facts["release"]:
        missing.append(text("gates", "needs_release", lang))
    if gates.get("needs_license") and not facts["license"]:
        missing.append(text("gates", "needs_license", lang))
    return ("later" if missing else "ready"), missing


def score_entry(entry: dict, facts: dict, profile: dict, lang: str) -> dict | None:
    """Fit from 0 to 100 with its reasons, or None when it is not relevant."""
    rules = knowledge()["rules"]
    points = rules["points"]
    if any(t in facts["topics"] for t in entry["avoid_topics"]):
        return None
    kinds = [k for k in facts["kinds"] if k in entry["kinds"]]
    language = facts["language"] in entry["languages"]
    in_topics = [k for k in entry["keywords"] if k in facts["topics"]]
    in_text = [
        k
        for k in entry["keywords"]
        if k not in facts["topics"] and has_phrase(facts["head"], k.replace("-", " "))
    ]
    met = {
        "kind": bool(kinds),
        "language": language,
        "topic": bool(in_topics or in_text),
        "homepage": bool(facts["homepage"]),
    }
    if not all(met[need] for need in entry["needs"]):
        return None

    relevance = entry["base"]
    if kinds:
        relevance += points["base_kind"]
        relevance += min(points["extra_kind_max"], points["extra_kind"] * (len(kinds) - 1))
    if language:
        relevance += points["language"]
    generic = rules["generic_keywords"]
    shared = sum(points["generic_topic"] if k in generic else points["topic"] for k in in_topics)
    relevance += min(points["keywords_max"], shared + points["text"] * len(in_text))
    if "topic" in entry["needs"] and in_topics:
        relevance += points["focus"]
    policy = entry["promo"]["policy"]
    score = min(points["relevance_max"], relevance)
    score += rules["policy_points"][policy] + reach_points(entry["size"]["count"])
    if score < rules["min_score"]:
        return None

    reasons = []
    if kinds:
        names = ", ".join(text("kinds", k, lang) for k in kinds[:3])
        reasons.append(text("reasons", "kind", lang, items=names))
    if language:
        reasons.append(text("reasons", "language", lang, items=facts["language"]))
    if in_topics or in_text:
        reasons.append(text("reasons", "topics", lang, items=", ".join((in_topics + in_text)[:5])))
    if not reasons:
        reasons.append(text("reasons", "general", lang))
    if policy == "open" and entry["group"] == "community":
        reasons.append(text("reasons", "open", lang))
    status, missing = gate_problems(entry, facts, profile, lang)
    return {
        "id": entry["id"],
        "name": entry["name"],
        "group": entry["group"],
        "platform": entry["platform"],
        "url": entry["url"],
        "status": status,
        "score": score,
        "reasons": reasons,
        "missing": missing,
        "warnings": [text("ai", entry["ai"], lang)] if entry["ai"] else [],
    }


def recommend(facts: dict, profile: dict | None = None, lang: str = "en") -> dict:
    """Ranked places per group, plus the ones to leave for later or skip."""
    profile = profile or {}
    data = knowledge()
    skip = profile.get("exclude") or []
    found = [
        hit
        for entry in data["communities"]
        if entry["id"] not in skip and (hit := score_entry(entry, facts, profile, lang))
    ]
    found.sort(key=lambda hit: (-hit["score"], hit["id"]))
    result = {
        group: [h for h in found if h["group"] == group and h["status"] == "ready"][
            : data["rules"]["limits"][group]
        ]
        for group in GROUPS
    }
    result["later"] = [h for h in found if h["status"] == "later"]
    result["avoid"] = [h for h in found if h["status"] == "avoid"]
    return result
