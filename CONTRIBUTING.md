# Contributing

The most useful contribution is keeping the community data right. You do not need to know Python for that.

## Add or correct a community

1. Edit `src/repo_herald/data/communities.json`. Copy a similar entry and change it.
2. Every size and rule needs a `source` (a key of `sources.json`) and an `as_of` date. Without a source, use
   `"unverified"` and `null`: the tool then says "unknown" instead of guessing.
3. Read the rules in the community itself. Do not scrape sites that forbid it.
4. Regenerate the derived files and run the tests:

```bash
pip install -e ".[dev]"
python scripts/build_site.py && python scripts/make_golden.py
pytest && npm test && ruff check . && ruff format --check .
```

Only add places where project authors are part of the public. No link farms, vote exchanges or paid listings.

## Change the engine

`src/repo_herald/{facts,match,audit,schedule,drafts,kit}.py` and `site/js/engine.js` must give the same output.
Change both, run `make_golden.py`, and `npm test` tells you if they differ.

## What will not be accepted

Anything that posts, votes, comments or follows automatically.
