"""Spread a launch over several weeks, one place per day. Mirrored in site/js/engine.js."""

from __future__ import annotations

from datetime import date, timedelta

from repo_herald.knowledge import knowledge


def in_quiet_period(day: date) -> bool:
    """Holiday weeks when few people are around to read or answer."""
    mark = day.isoformat()[5:]
    for start, end in knowledge()["rules"]["schedule"]["quiet"]:
        inside = start <= mark <= end if start <= end else (mark >= start or mark <= end)
        if inside:
            return True
    return False


def slot_for(entry: dict) -> dict:
    """Weekdays and UTC hour for a community, with the source of the advice if there is one."""
    slot = knowledge()["rules"]["schedule"]["slots"][entry["platform"]]
    best = entry["best"]
    if best:
        return {"days": best["days"], "hour": best["hour"], "source": best["source"]}
    return {"days": entry["days"] or slot["days"], "hour": slot["hour"], "source": ""}


def schedule(facts: dict, picks: dict, profile: dict | None = None) -> list[dict]:
    """A date for every ready community and list, keeping a gap between similar places."""
    profile = profile or {}
    data = knowledge()
    rules = data["rules"]["schedule"]
    entries = {e["id"]: e for e in data["communities"]}
    if profile.get("start"):
        start = date.fromisoformat(profile["start"])
    else:
        start = date.fromisoformat(facts["today"]) + timedelta(days=rules["default_lead_days"])
    while in_quiet_period(start):
        start += timedelta(days=1)

    used: set[date] = set()
    earliest: dict[str, date] = {}
    gaps = {"reddit": rules["reddit_gap_days"], "awesome": rules["list_gap_days"]}
    plan = []
    for hit in picks["community"] + picks["list"]:
        entry = entries[hit["id"]]
        slot = slot_for(entry)
        platform = entry["platform"]
        first = start + timedelta(days=7) if platform == "awesome" else start
        day = max(first, earliest.get(platform, first))
        while day in used or day.weekday() not in slot["days"] or in_quiet_period(day):
            day += timedelta(days=1)
        used.add(day)
        earliest[platform] = day + timedelta(days=gaps.get(platform, 1))
        plan.append(
            {
                "id": hit["id"],
                "name": hit["name"],
                "group": hit["group"],
                "date": day.isoformat(),
                "hour": slot["hour"],
                "weekday": day.weekday(),
                "source": slot["source"],
            }
        )
    plan.sort(key=lambda item: item["date"])
    return plan
