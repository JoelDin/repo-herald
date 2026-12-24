"""Read a public repository through the GitHub REST API, with a small disk cache.

The optional token is read from GITHUB_TOKEN, sent only to api.github.com, and never
written to the cache, to error messages or to the kit.
"""

from __future__ import annotations

import base64
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from repo_herald import __version__

API = "https://api.github.com"
CACHE_HOURS = 6


class HeraldError(Exception):
    """A problem worth explaining to the user in one line."""


def parse_repo(value: str) -> str:
    """OWNER/REPO from a name, a web address or a git address."""
    value = value.strip()
    match = re.match(r"^(?:https?://|git@|ssh://git@)?(?:www\.)?github\.com[/:](.+)$", value)
    path = (match.group(1) if match else value).split("?")[0].split("#")[0].strip("/")
    parts = path.split("/")
    if len(parts) > 2 and match:
        parts = parts[:2]
    if len(parts) == 2 and parts[1].endswith(".git"):
        parts[1] = parts[1][:-4]
    valid = len(parts) == 2 and all(re.fullmatch(r"[A-Za-z0-9._-]+", p) for p in parts)
    if not valid or any(set(p) == {"."} for p in parts):
        raise HeraldError(f"'{value}' is not a repository. Use OWNER/REPO or its GitHub address.")
    return "/".join(parts)


def cache_dir() -> Path:
    custom = os.environ.get("REPO_HERALD_CACHE")
    if custom:
        return Path(custom)
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "repo-herald"


def _cache_file(full_name: str) -> Path:
    return cache_dir() / (full_name.lower().replace("/", "__") + ".json")


def _get(path: str, missing_ok: bool = False):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": f"repo-herald/{__version__}",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(API + path, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code in (404, 409, 451) and missing_ok:
            return None
        if error.code in (403, 429) and error.headers.get("X-RateLimit-Remaining") == "0":
            reset = int(error.headers.get("X-RateLimit-Reset") or 0)
            minutes = max(1, round((reset - time.time()) / 60))
            raise HeraldError(
                f"GitHub's hourly limit is used up. Try again in {minutes} min, "
                "or set GITHUB_TOKEN to raise it."
            ) from None
        if error.code == 401:
            raise HeraldError("GitHub rejected GITHUB_TOKEN. Check it or unset it.") from None
        if error.code == 404:
            raise HeraldError("That repository does not exist or is private.") from None
        raise HeraldError(f"GitHub answered with error {error.code}.") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise HeraldError("Could not reach GitHub. Check your connection.") from None


def download(full_name: str) -> dict:
    """A snapshot with only the public fields the engine uses."""
    repo = _get(f"/repos/{full_name}")
    if repo.get("private"):
        raise HeraldError("repo-herald only works with public repositories.")
    full_name = repo["full_name"]
    label = urllib.parse.quote("good first issue")
    paths = {
        "readme": f"/repos/{full_name}/readme",
        "releases": f"/repos/{full_name}/releases?per_page=5",
        "tree": f"/repos/{full_name}/git/trees/HEAD?recursive=1",
        "issues": f"/repos/{full_name}/issues?labels={label}&state=open&per_page=5",
        "contributors": f"/repos/{full_name}/contributors?per_page=10",
    }
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = {key: pool.submit(_get, path, True) for key, path in paths.items()}
        got = {key: job.result() for key, job in jobs.items()}
    readme = ""
    if got["readme"] and got["readme"].get("content"):
        readme = base64.b64decode(got["readme"]["content"]).decode("utf-8", "replace")
    return make_snapshot(repo, readme, got, datetime.now(timezone.utc))


def make_snapshot(repo: dict, readme: str, got: dict, now: datetime) -> dict:
    """Keep the fields the engine needs and nothing else."""
    tree = [item["path"] for item in (got.get("tree") or {}).get("tree", [])]
    useful = [p for p in tree if "/" not in p or p.startswith((".github/", "docs/"))]
    return {
        "fetched_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo": {
            "full_name": repo["full_name"],
            "description": repo.get("description") or "",
            "homepage": repo.get("homepage") or "",
            "language": repo.get("language") or "",
            "topics": repo.get("topics") or [],
            "license": (repo.get("license") or {}).get("spdx_id") or "",
            "stars": repo.get("stargazers_count") or 0,
            "created_at": repo["created_at"],
            "pushed_at": repo["pushed_at"],
        },
        "readme": readme,
        "releases": [
            r["tag_name"]
            for r in got.get("releases") or []
            if not r.get("draft") and not r.get("prerelease")
        ],
        "tree": useful[:400],
        "good_first_issues": len([i for i in got.get("issues") or [] if "pull_request" not in i]),
        "contributors": len(
            [c for c in got.get("contributors") or [] if not c["login"].endswith("[bot]")]
        ),
    }


def load(full_name: str, offline: bool = False, refresh: bool = False) -> tuple[dict, str]:
    """A snapshot and where it came from: "live", "cache" or "stale"."""
    path = _cache_file(full_name)
    cached = None
    if path.exists():
        try:
            cached = json.loads(path.read_text("utf-8"))
        except (OSError, ValueError):
            cached = None
    if offline:
        if cached is None:
            raise HeraldError(f"{full_name} is not in the cache. Run it once without --offline.")
        return cached, "cache"
    if cached and not refresh and time.time() - path.stat().st_mtime < CACHE_HOURS * 3600:
        return cached, "cache"
    try:
        snapshot = download(full_name)
    except HeraldError as error:
        if cached and "reach GitHub" in str(error):
            return cached, "stale"
        raise
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snapshot, ensure_ascii=False), "utf-8")
    return snapshot, "live"
