"""The curated database must stay complete, sourced and consistent."""

import json
import re
from pathlib import Path

import pytest

from repo_herald.knowledge import knowledge

DATA = knowledge()
ENTRIES = DATA["communities"]
ROOT = Path(__file__).resolve().parents[1]


def test_size_and_unique_ids():
    ids = [e["id"] for e in ENTRIES]
    assert len(ids) == len(set(ids))
    assert sum(e["group"] == "community" for e in ENTRIES) >= 60


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda e: e["id"])
def test_entry_is_complete(entry):
    rules, texts = DATA["rules"], DATA["texts"]
    assert entry["url"].startswith("https://")
    assert entry["group"] in ("community", "list", "channel")
    assert set(entry["kinds"]) <= set(rules["kinds"])
    assert set(entry["needs"]) <= {"kind", "language", "topic", "homepage"}
    assert entry["base"] or entry["needs"], "an entry needs a reason to be recommended"
    if "kind" in entry["needs"]:
        assert entry["kinds"]
    if "language" in entry["needs"]:
        assert entry["languages"]
    if "topic" in entry["needs"]:
        assert entry["keywords"]
    for field in ("about", "tone", "note"):
        assert entry[field]["en"] and entry[field]["es"]
    assert entry["promo"]["policy"] in texts["policy"]
    assert entry["format"] in texts["formats"]
    assert entry["template"] in texts["drafts"]
    assert entry["lead"] in texts["leads"]
    assert entry["ai"] is None or entry["ai"] in texts["ai"]
    assert set(entry["gates"]) <= set(texts["gates"])
    if entry["group"] != "channel":
        assert entry["platform"] in rules["schedule"]["slots"]


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda e: e["id"])
def test_every_fact_has_a_source_and_a_date(entry):
    for fact in (entry["size"], entry["promo"]):
        assert fact["source"] in DATA["sources"]
        assert re.match(r"^20\d\d(-\d\d){0,2}$", fact["as_of"])
    if entry["size"]["count"] is not None:
        assert entry["size"]["source"] != "unverified"
    if entry["best"]:
        assert entry["best"]["source"] in DATA["sources"]


def test_sources_have_a_check_date():
    for source in DATA["sources"].values():
        assert source["title"]
        assert re.match(r"^\d{4}-\d\d-\d\d$", source["checked"])


def test_texts_are_translated():
    def walk(node, path):
        if isinstance(node, dict):
            if isinstance(node.get("en"), str):
                assert node.get("es"), path
            for key, value in node.items():
                walk(value, [*path, key])

    # The blanks inside the drafts are English only, like the drafts.
    walk({k: v for k, v in DATA["texts"].items() if k != "missing"}, [])


def test_questions_belong_to_known_communities():
    assert set(DATA["texts"]["asks"]) <= {e["id"] for e in ENTRIES}


def test_web_bundle_is_up_to_date():
    bundle = json.loads((ROOT / "site" / "data" / "knowledge.json").read_text("utf-8"))
    bundle.pop("version")
    assert bundle == DATA, "run python scripts/build_site.py"
