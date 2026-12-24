"""Load the data files and give access to their texts. Mirrored in site/js/engine.js."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from importlib import resources

FILES = ("communities", "rules", "texts", "sources")


@lru_cache(maxsize=1)
def knowledge() -> dict:
    """Everything the engine knows: communities, scoring rules, texts and sources."""
    base = resources.files("repo_herald") / "data"
    return {name: json.loads((base / f"{name}.json").read_text("utf-8")) for name in FILES}


def fill(template: str, values: dict) -> str:
    """Replace {key} with its value and leave unknown keys untouched."""

    def swap(match: re.Match) -> str:
        key = match.group(1)
        return str(values[key]) if key in values else match.group(0)

    return re.sub(r"\{([a-z_]+)\}", swap, template)


def text(section: str, key: str, lang: str, **values) -> str:
    """A text in the chosen language, with its placeholders filled in."""
    return fill(knowledge()["texts"][section][key][lang], values)
