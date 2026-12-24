"""Command line interface."""

from __future__ import annotations

import argparse
import json
import locale
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from rich.console import Console, Group
from rich.markup import escape
from rich.padding import Padding
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from repo_herald import __version__, github
from repo_herald.github import HeraldError
from repo_herald.kit import analyze, build_files
from repo_herald.knowledge import knowledge, text

GOLD = "#d9a400"
BLUE = "#5b8def"
POLICY_STYLE = {
    "open": "green",
    "conditions": "yellow",
    "thread": "yellow",
    "ask": "yellow",
    "unclear": "grey54",
    "no": "red",
}
# Text for the author to complete, not a Markdown link.
BLANK = re.compile(r"\[[^\]\n]{15,}\](?!\()")
PROFILE_KEYS = {
    "name": str,
    "tagline": str,
    "short": str,
    "why": str,
    "audience": str,
    "comparison": str,
    "install": str,
    "start": str,
    "highlights": list,
    "exclude": list,
    "faq": list,
    "posts": dict,
    "ai_assisted": bool,
}

UI = {
    "en": {
        "day": "1 day old",
        "days": "{n} days old",
        "none": "none",
        "where": "Where to announce it",
        "fit": "Fit",
        "place": "Place",
        "rules": "Rules",
        "why": "Why",
        "lists": "Awesome lists",
        "channels": "Distribution channels",
        "later": "Not yet",
        "avoid": "Better not",
        "audit": "Pre-launch audit",
        "all_good": "Everything that can be checked is done.",
        "stale": "GitHub is unreachable: using the copy saved on {date}.",
        "cache": "Using the copy saved on {date}. Refresh it with --refresh.",
        "next": "Next: repo-herald kit {repo} --out launch-kit/",
        "written": "{count} files written to {path}",
        "never": "Nothing was published. Review the texts and post them yourself.",
        "blanks": "{count} drafts still have [blanks] for you to complete. Use --profile.",
        "calendar": "Launch calendar (your local time)",
        "polished": "Drafts polished: {count}",
        "size": "Size",
        "live": "Live data from Reddit",
        "sources": "Every rule and size has its source and date in the kit or with --json.",
    },
    "es": {
        "day": "1 día de vida",
        "days": "{n} días de vida",
        "none": "ninguno",
        "where": "Dónde anunciarlo",
        "fit": "Encaje",
        "place": "Sitio",
        "rules": "Normas",
        "why": "Por qué",
        "lists": "Listas awesome",
        "channels": "Canales de distribución",
        "later": "Todavía no",
        "avoid": "Mejor no",
        "audit": "Auditoría previa",
        "all_good": "Todo lo que se puede comprobar está hecho.",
        "stale": "No hay conexión con GitHub: uso la copia guardada el {date}.",
        "cache": "Uso la copia guardada el {date}. Actualízala con --refresh.",
        "next": "Siguiente: repo-herald kit {repo} --out launch-kit/",
        "written": "{count} ficheros escritos en {path}",
        "never": "No se ha publicado nada. Revisa los textos y publícalos tú.",
        "blanks": "{count} borradores tienen [huecos] que debes completar. Usa --profile.",
        "calendar": "Calendario de lanzamiento (tu hora local)",
        "polished": "Borradores pulidos: {count}",
        "size": "Tamaño",
        "live": "Datos en vivo de Reddit",
        "sources": "Cada norma y tamaño lleva su fuente y fecha en el kit o con --json.",
    },
}


def load_profile(path: str | None) -> dict:
    """Read and check the file with the author's own words."""
    if not path:
        return {}
    try:
        data = json.loads(Path(path).read_text("utf-8"))
    except OSError:
        raise HeraldError(f"Cannot read the profile {path}.") from None
    except ValueError as error:
        raise HeraldError(f"{path} is not valid JSON: {error}") from None
    if not isinstance(data, dict):
        raise HeraldError(f"{path} must contain a JSON object.")
    for key, value in data.items():
        if key not in PROFILE_KEYS:
            raise HeraldError(f"Unknown key '{key}' in {path}. Valid: {', '.join(PROFILE_KEYS)}.")
        if not isinstance(value, PROFILE_KEYS[key]):
            raise HeraldError(f"'{key}' in {path} must be a {PROFILE_KEYS[key].__name__}.")
    known = {entry["id"] for entry in knowledge()["communities"]}
    unknown = [i for i in [*data.get("exclude", []), *data.get("posts", {})] if i not in known]
    if unknown:
        raise HeraldError(f"Unknown community '{unknown[0]}' in {path}. See repo-herald list.")
    for item in data.get("faq", []):
        if not isinstance(item, dict) or not {"q", "a"} <= item.keys():
            raise HeraldError(f"Each item of 'faq' in {path} needs 'q' and 'a'.")
    return data


def valid_date(value: str) -> str:
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{value}' is not a date like 2027-01-12") from None


def default_lang() -> str:
    code = os.environ.get("LC_ALL") or os.environ.get("LANG") or locale.getlocale()[0] or ""
    return "es" if code.lower().startswith("es") else "en"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="repo-herald",
        description="Find where and how to announce your open source project. It never posts.",
    )
    parser.add_argument("--version", action="version", version=f"repo-herald {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("repo", metavar="OWNER/REPO", help="public repository or its address")
    common.add_argument("--json", action="store_true", help="print JSON instead of the report")
    common.add_argument("--offline", action="store_true", help="use only the saved copy")
    common.add_argument("--refresh", action="store_true", help="ignore the saved copy")
    common.add_argument("--profile", metavar="FILE", help="JSON file with your own words")
    common.add_argument("--start", type=valid_date, metavar="DATE", help="first launch day")
    common.add_argument(
        "--ai-assisted",
        action="store_true",
        help="the project was made with AI help: skip places that do not accept it",
    )
    common.add_argument("--lang", choices=("en", "es"), help="language of the report")

    analyze_cmd = commands.add_parser(
        "analyze", parents=[common], help="recommend places and audit the repository"
    )
    analyze_cmd.add_argument(
        "--live-reddit", action="store_true", help="add live sizes and rules (needs credentials)"
    )
    commands.add_parser("audit", parents=[common], help="only the pre-launch checklist")
    kit_cmd = commands.add_parser("kit", parents=[common], help="write the launch kit to a folder")
    kit_cmd.add_argument("--out", default="launch-kit", metavar="DIR", help="folder to write")
    kit_cmd.add_argument("--force", action="store_true", help="write over an existing kit")
    kit_cmd.add_argument(
        "--polish", action="store_true", help="edit the drafts with the Claude API (needs a key)"
    )
    list_cmd = commands.add_parser("list", help="show the community database")
    list_cmd.add_argument("--kind", type=str.casefold, help="filter by project kind, e.g. game")
    list_cmd.add_argument(
        "--language", type=str.casefold, help="filter by programming language, e.g. Python"
    )
    list_cmd.add_argument("--json", action="store_true", help="print JSON")
    list_cmd.add_argument("--lang", choices=("en", "es"), help="language of the report")
    return parser


def human_size(size: dict) -> str:
    count = size["count"]
    if count is None:
        return "–"
    if count >= 1_000_000:
        return f"{count / 1_000_000:.1f}M"
    return f"{count / 1000:.0f}k" if count >= 10_000 else str(count)


def bar(score: int) -> Text:
    color = "green" if score >= 70 else GOLD if score >= 50 else "grey54"
    return Text.assemble(("█" * round(score / 20)).ljust(5, "░"), f" {score}", style=color)


def header(result: dict, ui: dict, lang: str) -> Panel:
    facts = result["facts"]
    kinds = ", ".join(text("kinds", k, lang) for k in facts["kinds"]) or ui["none"]
    bits = [facts["language"], facts["license"], f"★ {facts['stars']}"]
    age = facts["age_days"]
    bits.append(ui["day"] if age == 1 else ui["days"].format(n=age))
    body = Group(
        Text(facts["tagline"], style="bold"),
        Text(" · ".join(b for b in bits if b), style="grey54"),
        Text(kinds, style=BLUE),
    )
    return Panel(body, title=f"[bold {GOLD}]{escape(facts['full_name'])}[/]", border_style=GOLD)


def picks_table(hits: list[dict], title: str, ui: dict, lang: str, narrow: bool) -> Table:
    """The recommendations. Narrow terminals get the reasons under each name."""
    entries = {e["id"]: e for e in knowledge()["communities"]}
    table = Table(title=title, title_style=f"bold {GOLD}", title_justify="left", expand=True)
    table.add_column(ui["fit"], width=9, no_wrap=True)
    table.add_column(ui["place"], ratio=3 if narrow else 4, overflow="fold")
    table.add_column(ui["size"], width=6, justify="right")
    table.add_column(ui["rules"], ratio=2 if narrow else 4)
    if not narrow:
        table.add_column(ui["why"], ratio=5, style="grey54")
    for hit in hits:
        entry = entries[hit["id"]]
        policy = entry["promo"]["policy"]
        place = Text(hit["name"], style=f"bold link {hit['url']}")
        reasons = Text(" ".join(hit["reasons"]), style="grey54")
        row = [
            bar(hit["score"]),
            Group(place, reasons) if narrow else place,
            human_size(entry["size"]),
            Text(text("policy", policy, lang), style=POLICY_STYLE[policy]),
        ]
        table.add_row(*row, *([] if narrow else [reasons]))
    return table


def print_audit(console: Console, result: dict, ui: dict, lang: str) -> None:
    audit = result["audit"]
    color = "green" if audit["score"] >= 80 else GOLD if audit["score"] >= 60 else "red"
    console.print(f"\n[bold {GOLD}]{ui['audit']}[/]  [bold {color}]{audit['score']}/100[/]")
    pending = [i for i in audit["items"] if i["state"] != "pass"]
    done = [i["title"] for i in audit["items"] if i["state"] == "pass"]
    if not [i for i in pending if i["state"] == "fail"]:
        console.print(f"  [green]{ui['all_good']}[/]")
    styles = {"high": "bold red", "medium": "yellow", "low": "grey54"}
    for item in pending:
        mark = "?" if item["state"] == "manual" else "✗"
        label = text("kit", item["priority"], lang)
        console.print(
            Text.assemble(
                (f"  {mark} ", styles[item["priority"]]),
                (item["title"], "bold"),
                (f"  {label}", styles[item["priority"]]),
            )
        )
        console.print(Padding(Text(item["fix"], style="grey54"), (0, 0, 0, 4)))
    if done:
        console.print(Text("  ✓ " + " · ".join(done), style="green"))


def print_hits_line(console: Console, title: str, hits: list[dict]) -> None:
    if not hits:
        return
    console.print(f"\n[bold {GOLD}]{title}[/]")
    for hit in hits:
        reason = " ".join(hit["missing"]) or " ".join(hit["reasons"])
        console.print(Text.assemble(("  " + hit["name"], "bold"), ("  " + reason, "grey54")))


def print_report(console: Console, result: dict, ui: dict, lang: str) -> None:
    picks = result["picks"]
    console.print(header(result, ui, lang))
    narrow = console.width < 100
    console.print(picks_table(picks["community"], ui["where"], ui, lang, narrow))
    print_hits_line(console, ui["lists"], picks["list"])
    print_hits_line(console, ui["channels"], picks["channel"])
    print_hits_line(console, ui["later"], picks["later"])
    print_hits_line(console, ui["avoid"], picks["avoid"])
    print_audit(console, result, ui, lang)
    repo = result["facts"]["full_name"]
    console.print(f"\n[grey54]{ui['sources']}[/]")
    console.print(f"[{BLUE}]{ui['next'].format(repo=repo)}[/]")


def print_calendar(console: Console, result: dict, ui: dict) -> None:
    table = Table(title=ui["calendar"], title_style=f"bold {GOLD}", title_justify="left", box=None)
    table.add_column(style=BLUE)
    table.add_column(style="bold")
    for item in result["plan"]:
        moment = datetime.fromisoformat(f"{item['date']}T{item['hour']:02d}:00:00+00:00")
        table.add_row(moment.astimezone().strftime("%Y-%m-%d %H:%M"), item["name"])
    console.print(table)


def write_kit(files: dict[str, str], out: str, force: bool) -> Path:
    """Write the kit, refusing to touch a folder that holds something else."""
    folder = Path(out)
    if folder.exists() and not folder.is_dir():
        raise HeraldError(f"{out} is a file, not a folder.")
    if folder.is_dir() and any(folder.iterdir()):
        if not (folder / "kit.json").is_file():
            raise HeraldError(f"{out} is not empty and is not a launch kit. Choose another --out.")
        if not force:
            raise HeraldError(f"{out} already has a kit. Use --force to write over it.")
        for old in [*folder.glob("posts/*.md"), *folder.glob("awesome/*.md")]:
            old.unlink()
    for path, content in files.items():
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, "utf-8", newline="")
    return folder


def run_list(args: argparse.Namespace, console: Console, lang: str) -> None:
    entries = knowledge()["communities"]
    if args.kind is not None:
        entries = [e for e in entries if args.kind in map(str.casefold, e["kinds"])]
    if args.language is not None:
        entries = [e for e in entries if args.language in map(str.casefold, e["languages"])]
    if args.json:
        print(json.dumps(entries, ensure_ascii=False, indent=2))
        return
    table = Table(title=f"{len(entries)}", title_style=f"bold {GOLD}", expand=True)
    for name in ("id", "name", "size", "rules"):
        table.add_column(name, overflow="fold")
    for entry in entries:
        policy = entry["promo"]["policy"]
        table.add_row(
            entry["id"],
            Text(entry["name"], style=f"link {entry['url']}"),
            human_size(entry["size"]),
            Text(text("policy", policy, lang), style=POLICY_STYLE[policy]),
        )
    console.print(table)


def run(args: argparse.Namespace, console: Console, notes: Console) -> None:
    lang = args.lang or default_lang()
    ui = UI[lang]
    if args.command == "list":
        run_list(args, console, lang)
        return
    profile = load_profile(args.profile)
    if args.start:
        profile["start"] = args.start
    if profile.get("start"):
        try:
            date.fromisoformat(profile["start"])
        except ValueError:
            raise HeraldError(f"'{profile['start']}' is not a date like 2027-01-12.") from None
    if args.ai_assisted:
        profile["ai_assisted"] = True
    full_name = github.parse_repo(args.repo)
    if args.json or not console.is_terminal:
        snapshot, origin = github.load(full_name, args.offline, args.refresh)
    else:
        with console.status(f"[{BLUE}]GitHub: {full_name}[/]"):
            snapshot, origin = github.load(full_name, args.offline, args.refresh)
    if origin != "live":
        key = "stale" if origin == "stale" else "cache"
        notes.print(f"[grey54]{ui[key].format(date=snapshot['fetched_at'][:10])}[/]")
        # A saved copy is still planned from today, not from the day it was saved.
        snapshot = {
            **snapshot,
            "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    result = analyze(snapshot, profile, lang)

    if args.command == "kit":
        if args.polish:
            from repo_herald.polish import polish

            count = polish(result)
            notes.print(f"[{BLUE}]{ui['polished'].format(count=count)}[/]")
        files = build_files(result, lang)
        folder = write_kit(files, args.out, args.force)
        if args.json:
            print(files["kit.json"], end="")
            return
        console.print(header(result, ui, lang))
        print_calendar(console, result, ui)
        console.print(
            f"\n[green]✓[/] {ui['written'].format(count=len(files), path=escape(str(folder)))}"
        )
        blanks = sum(1 for d in result["drafts"].values() if BLANK.search(d["body"]))
        if blanks:
            console.print(f"[{GOLD}]! {escape(ui['blanks'].format(count=blanks))}[/]")
        console.print(f"[grey54]{ui['never']}[/]")
        return

    live = {}
    if getattr(args, "live_reddit", False):
        from repo_herald.reddit import live as fetch_live

        names = [h["name"] for h in result["picks"]["community"] if h["platform"] == "reddit"]
        live = fetch_live(names)
    if args.json:
        output = {k: v for k, v in result.items() if k != "facts"}
        output["repo"] = {k: v for k, v in result["facts"].items() if k != "head"}
        if live:
            output["live_reddit"] = live
        if args.command == "audit":
            output = {"repo": output["repo"], "audit": output["audit"]}
        else:
            entries = {e["id"]: e for e in knowledge()["communities"]}
            for hits in result["picks"].values():
                for hit in hits:
                    entry = entries[hit["id"]]
                    hit["size"], hit["promo"] = entry["size"], entry["promo"]
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return
    if args.command == "audit":
        console.print(header(result, ui, lang))
        print_audit(console, result, ui, lang)
        return
    print_report(console, result, ui, lang)
    if live:
        console.print(f"\n[bold {GOLD}]{ui['live']}[/]")
        for name, data in live.items():
            rules = "; ".join(data["rules"])
            console.print(Text(f"  {name}: {data['subscribers']}. {rules}"))


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    console = Console(highlight=False)
    notes = Console(stderr=True, highlight=False)
    try:
        run(args, console, notes)
    except HeraldError as error:
        notes.print(f"[bold red]✗[/] {escape(str(error))}")
        return 1
    except KeyboardInterrupt:
        return 130
    return 0
