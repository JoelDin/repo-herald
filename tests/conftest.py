import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


def snapshot(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text("utf-8"))


@pytest.fixture
def game() -> dict:
    return snapshot("keycap-gambit")


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    """No test may read the user's cache, tokens or language, or reach the network."""
    monkeypatch.setenv("REPO_HERALD_CACHE", str(tmp_path / "cache"))
    monkeypatch.setenv("LC_ALL", "en_US.UTF-8")
    for name in ("GITHUB_TOKEN", "ANTHROPIC_API_KEY", "REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"):
        monkeypatch.delenv(name, raising=False)

    def blocked(*args, **kwargs):
        raise AssertionError("a test tried to use the network")

    monkeypatch.setattr("urllib.request.urlopen", blocked)
