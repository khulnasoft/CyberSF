"""Read-only browser for the normalized tool catalog.

The catalog is data-only: this module never clones, installs, or runs tools.
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from rich.table import Table

from cybersf.console import console
from cybersf.core.config import INSTALL_DIR
from cybersf.core.menu import BACK_COMMANDS, set_readline
from cybersf.core.prompt import get_prompt

CATALOG_FILENAME = "tools_catalog.curated.json"
DEFAULT_STATUS = "active"
DEFAULT_LIMIT = 30
STATUSES = ("active", "review", "duplicate", "excluded")


def catalog_path() -> Optional[Path]:
    """Return the first existing catalog path, or None."""
    here = Path(__file__).resolve()
    candidates = [
        Path(os.environ.get("CYBERSF_CATALOG", "")),
        here.parents[1] / "data" / CATALOG_FILENAME,
        here.parents[2] / "data" / CATALOG_FILENAME,
        Path(INSTALL_DIR) / CATALOG_FILENAME,
    ]
    for candidate in candidates:
        if str(candidate) and candidate.is_file():
            return candidate
    return None


def load_catalog(path: Optional[Path] = None) -> Dict[str, dict]:
    """Load the curated catalog from disk."""
    catalog_file = path or catalog_path()
    if catalog_file is None:
        raise FileNotFoundError(
            f"Catalog not found; set CYBERSF_CATALOG or place {CATALOG_FILENAME} "
            f"in the package data/ directory or {INSTALL_DIR}"
        )
    with open(catalog_file, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("Catalog must be a JSON object keyed by tool id")
    return data


def matches(entry: dict, query: str, category: Optional[str]) -> bool:
    """Check whether an entry matches the query and category filters."""
    if category and category not in entry.get("categories", []):
        return False
    if not query:
        return True
    haystack = " ".join(
        str(entry.get(field) or "")
        for field in ("id", "name", "package_name", "notes", "duplicate_of")
    )
    haystack += " " + " ".join(entry.get("categories", []))
    return query.lower() in haystack.lower()


def filtered(
    catalog: Dict[str, dict],
    query: str = "",
    category: Optional[str] = None,
    status: str = DEFAULT_STATUS,
) -> List[dict]:
    """Return matching entries sorted by id, respecting the status filter."""
    wanted = None if status == "all" else status
    return sorted(
        (
            entry
            for entry in catalog.values()
            if (wanted is None or entry.get("status") == wanted)
            and matches(entry, query, category)
        ),
        key=lambda entry: str(entry.get("id", "")).lower(),
    )


def categories(catalog: Dict[str, dict]) -> List[str]:
    """Return all canonical categories present in the catalog."""
    found = set()
    for entry in catalog.values():
        found.update(entry.get("categories", []))
    return sorted(found)


def render_table(entries: Iterable[dict], limit: Optional[int] = DEFAULT_LIMIT) -> int:
    """Print a table of entries and return the number printed."""
    table = Table(box=None)
    table.add_column("Name", style="red", no_wrap=True)
    table.add_column("Categories", style="magenta")
    table.add_column("Kind", no_wrap=True)
    table.add_column("Install", no_wrap=True)
    table.add_column("Version")
    table.add_column("Status", no_wrap=True)

    shown = 0
    for entry in list(entries)[:limit]:
        table.add_row(
            str(entry.get("name") or entry.get("id")),
            ", ".join(entry.get("categories", [])),
            str(entry.get("kind") or ""),
            str((entry.get("install") or {}).get("type") or ""),
            str(entry.get("version") or "unknown"),
            str(entry.get("status") or ""),
        )
        shown += 1

    if shown:
        console.print(table)
    else:
        console.print("No tools match the current filters.", style="bold yellow")
    return shown


def parse_command(raw: str) -> Optional[tuple]:
    """Parse a slash command into (action, value), or None for a search query."""
    if not raw.startswith("/"):
        return None
    parts = raw[1:].strip().split(maxsplit=1)
    if not parts:
        return ("help", "")
    action = parts[0].lower()
    value = parts[1].strip() if len(parts) > 1 else ""
    if action in ("q", "query", "search"):
        return ("query", value)
    if action in ("c", "category"):
        return ("category", value)
    if action == "status":
        return ("status", value)
    if action in ("reset", "clear"):
        return ("reset", "")
    if action in ("help", "?"):
        return ("help", "")
    return ("unknown", action)


def run_noninteractive(
    query: str = "",
    category: Optional[str] = None,
    status: str = DEFAULT_STATUS,
    output_format: str = "table",
    limit: Optional[int] = None,
    catalog_file: Optional[Path] = None,
) -> int:
    """Print filtered catalog entries in a script-friendly format.

    Returns a process exit code: 0 on success, 1 for catalog errors, 2 for
    invalid arguments. This function never installs or runs tools.
    """
    if status != "all" and status not in STATUSES:
        print(f"Invalid status: {status}", file=sys.stderr)
        return 2
    if limit is not None and limit < 0:
        print("Limit must be zero or greater", file=sys.stderr)
        return 2
    if output_format not in ("table", "json", "ids", "names"):
        print(f"Invalid output format: {output_format}", file=sys.stderr)
        return 2

    try:
        catalog = load_catalog(catalog_file)
    except (OSError, ValueError) as error:
        print(f"Catalog unavailable: {error}", file=sys.stderr)
        return 1

    entries = filtered(catalog, query=query, category=category, status=status)
    if limit is not None:
        entries = entries[:limit]

    if output_format == "json":
        print(json.dumps(entries, indent=2, ensure_ascii=False))
    elif output_format == "ids":
        for entry in entries:
            print(entry.get("id"))
    elif output_format == "names":
        for entry in entries:
            print(entry.get("name") or entry.get("id"))
    else:
        render_table(entries, limit=None)
    return 0


def cli() -> None:
    """Interactive, read-only catalog browser."""
    try:
        catalog = load_catalog()
    except (OSError, ValueError) as error:
        console.print(f"Catalog unavailable: {error}", style="bold red")
        return

    query = ""
    category = None
    status = DEFAULT_STATUS
    all_categories = categories(catalog)
    commands = (
        list(BACK_COMMANDS)
        + ["exit", "all", "/query", "/category", "/status", "/reset", "/help"]
        + list(STATUSES)
        + all_categories
    )

    while True:
        set_readline(commands)
        entries = filtered(catalog, query=query, category=category, status=status)
        shown = render_table(entries)
        console.print(
            f"status={status} category={category or 'any'} query={query or '(none)'} "
            f"matches={len(entries)} shown={shown}"
        )
        console.print(
            "Commands: /query <text>, /category <name>, /status <name|all>, /reset, back, exit"
        )

        p = get_prompt()
        raw = p.text("Search or command", default="").strip()
        if raw in BACK_COMMANDS:
            return
        if raw == "exit":
            raise KeyboardInterrupt
        if raw == "all":
            status = "all"
            continue

        parsed = parse_command(raw)
        if parsed is None:
            query = raw
            continue

        action, value = parsed
        if action == "query":
            query = value
        elif action == "category":
            category = value or None
        elif action == "status":
            wanted = value.lower()
            status = wanted if wanted in STATUSES or wanted == "all" else status
            if wanted not in STATUSES and wanted != "all":
                console.print(f"Unknown status: {value}", style="bold yellow")
        elif action == "reset":
            query, category, status = "", None, DEFAULT_STATUS
        elif action == "help":
            console.print(
                "Search by typing text. Slash commands filter the catalog.\n"
                "  /query <text>        filter by name/id/package/category\n"
                "  /category <name>     filter by canonical category\n"
                "  /status <name|all>   active, review, duplicate, excluded, or all\n"
                "  /reset               clear all filters\n"
                "  all                  shortcut for /status all\n"
                "  back / exit          return / quit"
            )
        else:
            console.print(f"Unknown command: /{value}", style="bold yellow")
