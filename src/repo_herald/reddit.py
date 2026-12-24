"""Optional live data from Reddit's official API, with the user's own credentials.

Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET (a "script" app approved under Reddit's API terms).
Without them the curated database is used. Nothing is scraped and nothing is ever posted.
"""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.request

from repo_herald import __version__
from repo_herald.github import HeraldError

AGENT = f"python:repo-herald:v{__version__} (read-only community sizes and rules)"


def _open(request: urllib.request.Request) -> dict:
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        hint = " Check your credentials." if error.code in (401, 403) else ""
        raise HeraldError(f"Reddit answered with error {error.code}.{hint}") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise HeraldError("Could not reach Reddit.") from None


def live(names: list[str]) -> dict[str, dict]:
    """Current subscribers and rule names for each subreddit."""
    client_id = os.environ.get("REDDIT_CLIENT_ID")
    secret = os.environ.get("REDDIT_CLIENT_SECRET")
    if not client_id or not secret:
        raise HeraldError("--live-reddit needs REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET.")
    basic = base64.b64encode(f"{client_id}:{secret}".encode()).decode()
    token = _open(
        urllib.request.Request(
            "https://www.reddit.com/api/v1/access_token",
            data=b"grant_type=client_credentials",
            headers={"Authorization": f"Basic {basic}", "User-Agent": AGENT},
        )
    ).get("access_token")
    if not token:
        raise HeraldError("Reddit did not accept the credentials.")
    headers = {"Authorization": f"Bearer {token}", "User-Agent": AGENT}
    found = {}
    for name in names:
        base = f"https://oauth.reddit.com/{name}/about"
        about = _open(urllib.request.Request(base, headers=headers)).get("data", {})
        rules = _open(urllib.request.Request(f"{base}/rules", headers=headers)).get("rules", [])
        found[name] = {
            "subscribers": about.get("subscribers"),
            "rules": [rule.get("short_name", "") for rule in rules],
        }
    return found
