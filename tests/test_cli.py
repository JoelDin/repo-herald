import io
import json
import os
import urllib.error
from datetime import datetime
from pathlib import Path

import pytest

from repo_herald import cli, github, polish, reddit
from repo_herald.github import HeraldError, parse_repo


@pytest.fixture
def cached(game):
    path = github.cache_dir() / "joeldin__keycap-gambit.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(game), "utf-8")
    return "JoelDin/keycap-gambit"


@pytest.mark.parametrize(
    "value",
    [
        "a/b",
        "https://github.com/a/b",
        "https://github.com/a/b.git",
        "github.com/a/b/tree/main/docs?x=1#top",
        "git@github.com:a/b.git",
        " a/b/ ",
    ],
)
def test_parse_repo(value):
    assert parse_repo(value) == "a/b"


@pytest.mark.parametrize("value", ["", "a", "a/b/c", "https://example.com/a/b", "a/..", "a b/c"])
def test_parse_repo_rejects(value):
    with pytest.raises(HeraldError):
        parse_repo(value)


def test_analyze_report_and_json(cached, capsys):
    assert cli.main(["analyze", cached, "--offline"]) == 0
    out = capsys.readouterr().out
    assert "r/commandline" in out and "Pre-launch audit" in out
    assert cli.main(["analyze", cached, "--offline", "--json", "--lang", "es"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["picks"]["community"][0]["promo"]["source"]
    assert cli.main(["audit", cached, "--offline", "--json"]) == 0
    assert set(json.loads(capsys.readouterr().out)) == {"repo", "audit"}


def test_offline_without_a_copy(capsys):
    assert cli.main(["analyze", "a/b", "--offline"]) == 1
    assert "not in the cache" in capsys.readouterr().err


def test_kit_never_overwrites_by_accident(cached, tmp_path, capsys):
    out = tmp_path / "kit"
    args = ["kit", cached, "--offline", "--out", str(out)]
    assert cli.main(args) == 0
    assert (out / "posts").is_dir() and (out / "launch.ics").read_bytes().count(b"\r\n") > 10
    assert cli.main(args) == 1
    assert "--force" in capsys.readouterr().err
    assert cli.main([*args, "--force"]) == 0
    other = tmp_path / "docs"
    other.mkdir()
    (other / "thesis.md").write_text("mine")
    assert cli.main(["kit", cached, "--offline", "--out", str(other), "--force"]) == 1
    assert (other / "thesis.md").read_text() == "mine"


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("{", "not valid JSON"),
        ("[]", "JSON object"),
        ('{"whi": "x"}', "Unknown key 'whi'"),
        ('{"highlights": "x"}', "must be a list"),
        ('{"exclude": ["nope"]}', "Unknown community 'nope'"),
        ('{"faq": [{"q": "x"}]}', "needs 'q' and 'a'"),
        ('{"start": "soon"}', "is not a date"),
    ],
)
def test_bad_profiles_are_explained(cached, tmp_path, capsys, content, message):
    path = tmp_path / "me.json"
    path.write_text(content)
    assert cli.main(["analyze", cached, "--offline", "--profile", str(path)]) == 1
    assert message in " ".join(capsys.readouterr().err.split())


def test_list(capsys):
    assert cli.main(["list", "--json"]) == 0
    assert len(json.loads(capsys.readouterr().out)) >= 100


def test_list_filters_by_kind_and_programming_language(capsys):
    def listed(*args):
        assert cli.main(["list", "--json", *args]) == 0
        return json.loads(capsys.readouterr().out)

    entries = listed()
    games = [e for e in entries if "game" in e["kinds"]]
    python = [e for e in entries if "Python" in e["languages"]]
    assert listed("--kind", "game") == games
    assert listed("--language", "python") == python
    assert listed("--kind", "Game", "--language", "Python") == [e for e in games if e in python]
    assert listed("--language", "nonexistent") == []
    assert listed() == entries


def test_list_filters_the_table_without_changing_the_report_language(capsys):
    assert cli.main(["list", "--language", "Python", "--lang", "es"]) == 0
    out = capsys.readouterr().out
    assert "r/Python" in out and "Solo en un hilo" in out
    assert "r/indiegames" not in out


def http_error(code, **headers):
    return urllib.error.HTTPError("https://api.github.com/x", code, "", headers, io.BytesIO())


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (http_error(404), "does not exist or is private"),
        (http_error(401), "rejected GITHUB_TOKEN"),
        (http_error(403, **{"X-RateLimit-Remaining": "0"}), "hourly limit"),
        (http_error(500), "error 500"),
        (urllib.error.URLError("down"), "Could not reach GitHub"),
    ],
)
def test_github_errors_never_show_the_token(monkeypatch, capsys, error, message):
    monkeypatch.setenv("GITHUB_TOKEN", "ghp_secret")

    def fail(request, timeout):
        assert request.get_header("Authorization") == "Bearer ghp_secret"
        raise error

    monkeypatch.setattr("urllib.request.urlopen", fail)
    assert cli.main(["analyze", "a/b"]) == 1
    shown = capsys.readouterr()
    assert message in shown.err
    assert "ghp_secret" not in shown.err + shown.out


def test_download_keeps_only_public_fields_and_no_token(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "ghp_secret")
    repo = {
        "full_name": "a/b",
        "description": None,
        "license": None,
        "stargazers_count": 2,
        "created_at": "2026-01-01T00:00:00Z",
        "pushed_at": "2026-02-01T00:00:00Z",
        "permissions": {"admin": True},
    }
    answers = {
        "/repos/a/b": repo,
        "/repos/a/b/readme": {"content": "IyBIaQ=="},
        "/repos/a/b/releases": [{"tag_name": "v2", "prerelease": True}, {"tag_name": "v1"}],
        "/repos/a/b/git/trees/HEAD": {"tree": [{"path": "src/x.py"}, {"path": "LICENSE"}]},
        "/repos/a/b/issues": [{"id": 1}, {"id": 2, "pull_request": {}}],
        "/repos/a/b/contributors": [{"login": "a"}, {"login": "dependabot[bot]"}],
    }

    def answer(request, timeout):
        path = request.full_url.removeprefix("https://api.github.com").split("?")[0]
        return io.BytesIO(json.dumps(answers[path]).encode())

    monkeypatch.setattr("urllib.request.urlopen", answer)
    snapshot, origin = github.load("a/b")
    assert origin == "live"
    assert snapshot["readme"] == "# Hi"
    assert snapshot["releases"] == ["v1"]
    assert snapshot["tree"] == ["LICENSE"]
    assert snapshot["good_first_issues"] == snapshot["contributors"] == 1
    assert github.load("a/b")[1] == "cache"
    saved = "".join(p.read_text() for p in github.cache_dir().iterdir())
    assert "ghp_secret" not in saved and "permissions" not in saved


def test_stale_copy_when_offline_by_accident(cached, monkeypatch):
    path = github.cache_dir() / "joeldin__keycap-gambit.json"
    os.utime(path, (0, 0))

    def down(request, timeout):
        raise urllib.error.URLError("down")

    monkeypatch.setattr("urllib.request.urlopen", down)
    assert github.load(cached)[1] == "stale"


def test_reddit_needs_credentials():
    with pytest.raises(HeraldError, match="REDDIT_CLIENT_ID"):
        reddit.live(["r/Python"])


def test_reddit_uses_the_official_api(monkeypatch):
    monkeypatch.setenv("REDDIT_CLIENT_ID", "id")
    monkeypatch.setenv("REDDIT_CLIENT_SECRET", "secret")
    seen = []

    def answer(request, timeout):
        seen.append(request.full_url)
        if "access_token" in request.full_url:
            return io.BytesIO(b'{"access_token": "t"}')
        if request.full_url.endswith("rules"):
            return io.BytesIO(b'{"rules": [{"short_name": "Be nice"}]}')
        return io.BytesIO(b'{"data": {"subscribers": 5}}')

    monkeypatch.setattr("urllib.request.urlopen", answer)
    assert reddit.live(["r/Python"]) == {"r/Python": {"subscribers": 5, "rules": ["Be nice"]}}
    assert all(
        u.startswith(("https://www.reddit.com/api/", "https://oauth.reddit.com/")) for u in seen
    )


class FakeClient:
    """Stands in for the API client and returns edited posts."""

    def __init__(self, edit, stop="end_turn"):
        self.edit, self.stop, self.messages = edit, stop, self

    def parse(self, **request):
        self.request = request
        posts = [self.edit(job) for job in json.loads(request["messages"][0]["content"])]
        wrapped = request["output_format"].model_validate({"posts": posts})
        return type("Response", (), {"stop_reason": self.stop, "parsed_output": wrapped})()


def test_polish_respects_places_that_want_human_words(game):
    pytest.importorskip("anthropic")
    from repo_herald.kit import analyze

    result = analyze(game)
    before = json.loads(json.dumps(result["drafts"]))
    client = FakeClient(lambda j: {**j, "title": "Edited", "body": "New intro.\n\n" + j["body"]})
    assert polish.polish(result, client) > 3
    assert result["drafts"]["r-sideproject"]["title"] == "Edited"
    assert result["drafts"]["show-hn"] == before["show-hn"]
    assert "show-hn" not in client.request["messages"][0]["content"]


def test_polish_drops_edits_that_lose_or_invent_links(game):
    pytest.importorskip("anthropic")
    from repo_herald.kit import analyze

    result = analyze(game)
    before = json.loads(json.dumps(result["drafts"]))
    lost = FakeClient(lambda j: {**j, "body": "Short."})
    invented = FakeClient(lambda j: {**j, "body": j["body"] + " https://evil.example"})
    assert polish.polish(result, lost) == polish.polish(result, invented) == 0
    with pytest.raises(HeraldError):
        polish.polish(result, FakeClient(lambda j: j, stop="max_tokens"))
    assert result["drafts"] == before


def test_polish_needs_a_key(game):
    pytest.importorskip("anthropic")
    from repo_herald.kit import analyze

    with pytest.raises(HeraldError, match="ANTHROPIC_API_KEY"):
        polish.polish(analyze(game))


def test_snapshot_matches_the_web_version():
    raw = json.loads((Path(__file__).parent / "raw.json").read_text("utf-8"))
    now = datetime.fromisoformat(raw["now"].replace("Z", "+00:00"))
    assert github.make_snapshot(raw["repo"], raw["readme"], raw["got"], now) == raw["expect"]
