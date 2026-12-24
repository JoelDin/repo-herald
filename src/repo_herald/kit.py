"""Build the launch kit: a set of text files in memory. Mirrored in site/js/engine.js."""

from __future__ import annotations

import json

from repo_herald.audit import audit
from repo_herald.drafts import draft, list_entry, replies
from repo_herald.facts import build_facts
from repo_herald.knowledge import knowledge, text
from repo_herald.match import recommend
from repo_herald.schedule import schedule


def analyze(snapshot: dict, profile: dict | None = None, lang: str = "en") -> dict:
    """Facts, audit, recommendations, calendar, drafts and replies for one repository."""
    profile = profile or {}
    facts = build_facts(snapshot, profile)
    picks = recommend(facts, profile, lang)
    plan = schedule(facts, picks, profile)
    entries = {e["id"]: e for e in knowledge()["communities"]}
    drafts = {}
    turns = {}
    for hit in picks["community"] + picks["list"]:
        entry = entries[hit["id"]]
        turn = turns.get(entry["template"], 0)
        turns[entry["template"]] = turn + 1
        drafts[hit["id"]] = draft(entry, facts, profile, entry["note"][lang], turn)
        if entry["group"] == "list":
            drafts[hit["id"]]["entry"] = list_entry(entry, facts)
    return {
        "facts": facts,
        "audit": audit(facts, lang),
        "picks": picks,
        "plan": plan,
        "drafts": drafts,
        "replies": replies(facts, profile),
    }


def size_label(entry: dict, lang: str) -> str:
    size = entry["size"]
    if size["count"] is None:
        return text("kit", "unknown", lang)
    return f"{size['count']} {size['unit']} ({size['as_of']})"


def source_link(key: str, entry: dict, lang: str) -> str:
    source = knowledge()["sources"][key]
    if key == "unverified":
        return text("kit", "unknown", lang)
    return f"[{source['title']}]({source['url'] or entry['url']}), {source['checked']}"


def when(item: dict, lang: str) -> str:
    weekday = knowledge()["texts"]["weekdays"][lang][item["weekday"]]
    return f"{weekday} {item['date']}, {item['hour']:02d}:00 UTC"


def _audit_md(result: dict, lang: str) -> str:
    out = ["# " + text("kit", "audit_title", lang, score=result["audit"]["score"]), ""]
    for state, title in (("fail", "todo"), ("manual", "manual"), ("pass", "done")):
        items = [i for i in result["audit"]["items"] if i["state"] == state]
        if not items:
            continue
        out += ["## " + text("kit", title, lang), ""]
        for item in items:
            box = "x" if state == "pass" else " "
            out.append(f"- [{box}] **{item['title']}** ({text('kit', item['priority'], lang)})")
            if state != "pass":
                out += [f"  - {item['why']}", f"  - {text('kit', 'fix', lang)}: {item['fix']}"]
        out.append("")
    return "\n".join(out)


def _hit_md(hit: dict, entry: dict, lang: str) -> list[str]:
    label = lambda key: text("kit", key, lang)  # noqa: E731
    policy = text("policy", entry["promo"]["policy"], lang)
    out = [
        f"### [{hit['name']}]({hit['url']}) · {hit['score']}% {label('fit')}",
        "",
        f"{entry['about'][lang]}. {' '.join(hit['reasons'])}",
        "",
        f"- **{label('rules_label')}:** {policy}. {entry['note'][lang]}",
    ]
    if hit["missing"]:
        out.append(f"- **{label('todo')}:** {' '.join(hit['missing'])}")
    if hit["warnings"]:
        out.append(f"- **AI:** {' '.join(hit['warnings'])}")
    if entry["group"] != "channel":
        out += [
            f"- **{label('size')}:** {size_label(entry, lang)}. "
            f"{label('source')}: {source_link(entry['size']['source'], entry, lang)}",
            f"- **{label('format')}:** {text('formats', entry['format'], lang)}",
            f"- **{label('tone')}:** {entry['tone'][lang]}",
        ]
    promo_source = source_link(entry["promo"]["source"], entry, lang)
    out += [f"- **{label('rules_label')}, {label('source').lower()}:** {promo_source}", ""]
    return out


def _reco_md(result: dict, lang: str) -> str:
    entries = {e["id"]: e for e in knowledge()["communities"]}
    out = ["# " + text("kit", "reco_title", lang, name=result["facts"]["name"]), ""]
    for group, title in (
        ("community", "communities"),
        ("list", "lists"),
        ("channel", "channels"),
        ("later", "later"),
        ("avoid", "avoid"),
    ):
        hits = result["picks"][group]
        out += ["## " + text("kit", title, lang), ""]
        if not hits:
            out += [text("kit", "none", lang), ""]
        for hit in hits:
            out += _hit_md(hit, entries[hit["id"]], lang)
    return "\n".join(out)


def _calendar_md(result: dict, lang: str) -> str:
    out = ["# " + text("kit", "calendar_title", lang), "", text("kit", "calendar_note", lang), ""]
    urgent = [
        i["title"]
        for i in result["audit"]["items"]
        if i["state"] == "fail" and i["priority"] == "high"
    ]
    if urgent:
        out += [text("kit", "blocked_note", lang, items="; ".join(urgent)), ""]
    out += [
        f"| {text('kit', 'post_when', lang)} | {text('kit', 'post_where', lang)} |",
        "|---|---|",
    ]
    out += [f"| {when(item, lang)} | {item['name']} |" for item in result["plan"]]
    return "\n".join(out) + "\n"


def _calendar_ics(result: dict) -> str:
    facts = result["facts"]
    entries = {e["id"]: e for e in knowledge()["communities"]}
    stamp = facts["today"].replace("-", "") + "T000000Z"
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//repo-herald//EN"]
    for item in result["plan"]:
        day = item["date"].replace("-", "")
        out += [
            "BEGIN:VEVENT",
            f"UID:{facts['slug']}-{item['id']}@repo-herald",
            f"DTSTAMP:{stamp}",
            f"DTSTART:{day}T{item['hour']:02d}0000Z",
            f"DTEND:{day}T{item['hour']:02d}3000Z",
            f"SUMMARY:{facts['name']}: {item['name']}",
            f"URL:{entries[item['id']]['url']}",
            "END:VEVENT",
        ]
    return "\r\n".join([*out, "END:VCALENDAR", ""])


def _post_md(item: dict, result: dict, lang: str) -> str:
    entry = next(e for e in knowledge()["communities"] if e["id"] == item["id"])
    text_draft = result["drafts"][item["id"]]
    label = lambda key: text("kit", key, lang)  # noqa: E731
    out = [
        f"# {item['name']}",
        "",
        f"- **{label('post_where')}:** {entry['url']}",
        f"- **{label('post_when')}:** {when(item, lang)}",
        f"- **{label('rules_label')}:** {text('policy', entry['promo']['policy'], lang)}. "
        f"{entry['note'][lang]}",
        f"- **{label('format')}:** {text('formats', entry['format'], lang)}",
        f"- **{label('tone')}:** {entry['tone'][lang]}",
    ]
    if entry["flair"]:
        out.append(f"- **{label('flair')}:** {entry['flair']}")
    if entry["ai"]:
        out.append(f"- **AI:** {text('ai', entry['ai'], lang)}")
    if "entry" in text_draft:
        line = text_draft["entry"]
        out.append(f"- **{label('file')}:** {line['file']}")
        if line["section"]:
            out.append(f"- **{label('section')}:** {line['section']}")
        out += ["", f"## {label('entry')}", "", "```", line["line"], "```"]
    out += ["", f"## {label('post_title')}", "", text_draft["title"], ""]
    out += [f"## {label('post_body')}", "", text_draft["body"], ""]
    return "\n".join(out)


def build_files(result: dict, lang: str = "en") -> dict[str, str]:
    """Path to content for every file of the kit, in a fixed order."""
    facts = result["facts"]
    label = lambda key, **values: text("kit", key, lang, **values)  # noqa: E731
    posts = {}
    order = []
    numbers = {"community": 0, "list": 0}
    for item in result["plan"]:
        numbers[item["group"]] += 1
        folder = "posts" if item["group"] == "community" else "awesome"
        name = item["id"].removeprefix("list-")
        path = f"{folder}/{numbers[item['group']]:02d}-{name}.md"
        posts[path] = _post_md(item, result, lang)
        order.append(f"1. {when(item, lang)}: [{item['name']}]({path})")
    readme = [
        "# " + label("readme_title", name=facts["name"]),
        "",
        label("intro", date=facts["today"]),
        "",
        label("placeholders"),
        "",
        "## " + label("files"),
        "",
        f"- [audit.md](audit.md): {label('f_audit')}",
        f"- [recommendations.md](recommendations.md): {label('f_reco')}",
        f"- [calendar.md](calendar.md): {label('f_calendar')}",
        f"- [launch.ics](launch.ics): {label('f_ics')}",
        f"- [replies.md](replies.md): {label('f_faq')}",
        f"- `posts/`: {label('f_posts')}",
        f"- `awesome/`: {label('f_lists')}",
        "",
        "## " + label("order"),
        "",
        *order,
        "",
        "## " + label("rules_title"),
        "",
        label("rules"),
        "",
    ]
    faq = ["# " + label("faq_title"), "", label("faq_note"), ""]
    for item in result["replies"]:
        faq += [f"## {item['q']}", "", item["a"], ""]
    data = {k: result[k] for k in ("audit", "picks", "plan", "drafts", "replies")}
    data = {"repo": facts["full_name"], "date": facts["today"], **data}
    return {
        "README.md": "\n".join(readme),
        "audit.md": _audit_md(result, lang),
        "recommendations.md": _reco_md(result, lang),
        "calendar.md": _calendar_md(result, lang),
        "launch.ics": _calendar_ics(result),
        "replies.md": "\n".join(faq),
        **posts,
        "kit.json": json.dumps(data, ensure_ascii=False, indent=2) + "\n",
    }
