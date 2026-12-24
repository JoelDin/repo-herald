"""Build the web app's data bundle, and the deployable site.

python scripts/build_site.py           # refresh site/data/knowledge.json
python scripts/build_site.py --out _site   # also copy the whole site there
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from repo_herald import __version__
from repo_herald.knowledge import knowledge

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "site" / "data" / "knowledge.json"


def bundle() -> str:
    data = {"version": __version__, **knowledge()}
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="copy the finished site to this folder")
    args = parser.parse_args()
    BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    BUNDLE.write_text(bundle(), "utf-8")
    print(f"Wrote {BUNDLE.relative_to(ROOT)} ({BUNDLE.stat().st_size // 1024} KB)")
    if args.out:
        shutil.rmtree(args.out, ignore_errors=True)
        shutil.copytree(ROOT / "site", args.out)
        print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
