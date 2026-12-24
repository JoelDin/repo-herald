# repo-herald

**Find where and how to announce your open source project.** Give it a public GitHub repository and it
tells you which communities fit, what their rules are, what to fix in your README first, and prepares
drafts and a calendar. **It never posts anything: you do.**

![repo-herald in the browser: recommendations, checklist, drafts, calendar and kit](docs/demo-web.gif)

**[Try it in your browser](https://joeldin.github.io/repo-herald/)** (nothing to install), or in the terminal:

```bash
pipx install https://github.com/JoelDin/repo-herald/archive/refs/heads/main.zip
repo-herald analyze OWNER/REPO
```

[![CI](https://github.com/JoelDin/repo-herald/actions/workflows/ci.yml/badge.svg)](https://github.com/JoelDin/repo-herald/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

## What you get

- **Places that fit**, best first, with the reason: 69 communities, 27 awesome lists and 14 distribution channels.
- **Their rules**: whether you may show your own work, on which day, with which flair, and what they say about AI.
- **Sources**: every size and rule carries its source and date, and says "unknown" when there is none.
- **A README check**: 16 points in priority order, each with the exact fix.
- **Drafts for each place**, pull requests for each list, prepared replies and a calendar with one place per day.
- **Places to avoid**: the ones that ban project posts, and the ones where your project is still too young.

## Usage

![repo-herald in the terminal](docs/demo-cli.gif)

```bash
repo-herald analyze OWNER/REPO                  # where to announce it, and what to fix first
repo-herald audit OWNER/REPO                    # only the checklist
repo-herald kit OWNER/REPO --out launch-kit/    # drafts, calendar and replies in a folder
repo-herald list                                # the whole database
repo-herald list --kind game --language Python  # places that list both game and Python
```

| Option | What it does |
|---|---|
| `--json` | Prints JSON, to use it from a script |
| `--offline` | Uses the copy saved by an earlier run |
| `--refresh` | Ignores the saved copy (it lasts six hours) |
| `--profile FILE` | Fills the drafts with your own words (see below) |
| `--start DATE` | First launch day, such as `2027-01-12` |
| `--ai-assisted` | Skips the places that do not accept projects made with AI help |
| `--lang en\|es` | Language of the report. Drafts are always in English |
| `--kind`, `--language` | Filter `list` by project kind or programming language. Matches ignore case and apply to both table and JSON output. |

### Your own words

The drafts leave `[blanks]` where only you know the answer. Fill them once in a JSON file:

```json
{
  "why": "I kept losing my notes between two laptops.",
  "audience": "People who live in the terminal. It is an early version.",
  "comparison": "Syncthing moves files; this merges notes line by line.",
  "highlights": ["Merges without conflicts.", "Works offline."],
  "faq": [{"q": "Does it run on Windows?", "a": "Not yet."}]
}
```

You can also set `name`, `tagline`, `short`, `install`, `start`, `ai_assisted`, `exclude` (a list of ids)
and `posts` (your own `title` and `body` for an id). There are two real examples in [`launch/`](launch/).

### Optional extras

None of these is needed, and all of them take credentials only from environment variables.

| Variable | For |
|---|---|
| `GITHUB_TOKEN` | More GitHub requests per hour (60 without it, 5000 with it) |
| `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET` | `analyze --live-reddit`: current sizes and rules from Reddit's official API |
| `ANTHROPIC_API_KEY` | `kit --polish`: edits the drafts with the Claude API. First run `pipx inject repo-herald anthropic` |

`--polish` leaves alone every place that asks for human-written text, and drops any edit that adds or loses a link.

## How it works

1. It reads the public data of the repository with GitHub's API: README, topics, language, licence, releases and file names.
2. It works out what kind of project it is (game, command line tool, web app, library...).
3. It scores every place in [`communities.json`](src/repo_herald/data/communities.json): kind, language, shared topics,
   how welcome your own work is, and size. Requirements such as age or stars move a place to "Not yet".
4. It writes the kit from templates. The same input always gives the same output.

Sizes and rules are a curated snapshot, not live data. **Rules change: read them again before posting.**
The posting hours are a rule of thumb, except Show HN, which has a [source](src/repo_herald/data/sources.json).

## Privacy

- The web app runs in your browser. It only talks to `api.github.com`, and has no analytics, cookies or accounts.
- What you write stays in your browser's local storage, or in the files you choose in the terminal version.
- The terminal version caches public repository data in `~/.cache/repo-herald`. Tokens are never saved or printed.
- With `--polish`, the drafts and the notes of each community are sent to the API. Without it, nothing is.

## Project structure

```text
src/repo_herald/        the engine and the command line
src/repo_herald/data/   communities, sources, rules and texts (JSON)
site/                   the web app: plain HTML, CSS and JavaScript, no build step
scripts/                builds the data bundle and the golden cases
tests/                  Python and JavaScript tests
launch/                 the launch of this project, prepared with the tool itself
```

The engine exists twice, in Python and in JavaScript, so the web app needs no server. Both read the same data, and
300 golden cases check that they write exactly the same files.

## Development

```bash
git clone https://github.com/JoelDin/repo-herald && cd repo-herald
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest && npm test && ruff check .
python scripts/build_site.py && python -m http.server -d site    # the web app
```

Do you know a community that is missing, or a rule that changed? See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[MIT](LICENSE)
