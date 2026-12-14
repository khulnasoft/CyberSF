#!/usr/bin/env python3
import argparse
import os
import platform
import subprocess
import sys
import tempfile
from contextlib import suppress
from pathlib import Path
from random import choice
from typing import Optional

import cybersf.core.utilities
import cybersf.information_gathering
import cybersf.networking
import cybersf.obfuscation
import cybersf.passwords
import cybersf.redteam_tools
import cybersf.web_apps
from cybersf.console import console
from cybersf.core.catalog import cli as catalog_cli
from cybersf.core.catalog import run_noninteractive as catalog_run
from cybersf.core.config import CONFIG_FILE, get_config, write_config
from cybersf.core.menu import (
    clear_screen,
    module_name,
    set_readline,
)
from cybersf.core.prompt import get_prompt
from cybersf.ui import MenuItem, show_menu

# Config
config = get_config()

# Menu
TERMS = """
I shall not use cybersf to:
(i) upload or otherwise transmit, display or distribute any
content that infringes any trademark, trade secret, copyright
or other proprietary or intellectual property rights of any
person; (ii) upload or otherwise transmit any material that contains
software viruses or any other computer code, files or programs
designed to interrupt, destroy or limit the functionality of any
computer software or hardware or telecommunications equipment;
"""
BANNER1 = r"""
   ______      __              _____ ______
  / ____/_  __/ /_  ___  _____/ ___// ____/
 / /   / / / / __ \/ _ \/ ___/\__ \/ /_
/ /___/ /_/ / /_/ /  __/ /   ___/ / __/
\____/\__, /_.___/\___/_/   /____/_/
     /____/

"""
BANNER2 = r"""
  _____      _               _____ ______
 / ____|    | |             / ____|  ____|
| |    _   _| |__   ___ _ _| (___ | |__
| |   | | | | '_ \ / _ \ '__\___ \|  __|
| |___| |_| | |_) |  __/ |  ____) | |
 \_____\__, |_.__/ \___|_| |_____/|_|
        __/ |
       |___/

"""
BANNER3 = r"""
 __    .         __..___
/  `  .|_  _ ._.(__ [__
\__.\_|[_)(/,[  .__)|
    ._|

"""
BANNER4 = r"""
    .::            .::                         .:: ::  .::::::::
 .::   .::         .::                       .::    .::.::
.::       .::   .::.::         .::    .: .::: .::      .::
.::        .:: .:: .:: .::   .:   .::  .::      .::    .::::::
.::          .:::  .::   .::.::::: .:: .::         .:: .::
 .::   .::    .::  .::   .::.:         .::   .::    .::.::
   .::::     .::   .:: .::    .::::   .:::     .:: ::  .::
           .::

"""
BANNERS = [BANNER1, BANNER2, BANNER3, BANNER4]
MENU_ITEMS = [
    cybersf.information_gathering,
    cybersf.networking,
    cybersf.web_apps,
    cybersf.passwords,
    cybersf.obfuscation,
    cybersf.core.utilities,
    cybersf.redteam_tools,
]
def run_script_interactive() -> None:
    """Interactive entry point: review and run the demo script with confirmation."""
    from cybersf.ui import ScriptDecision, confirm_script

    class _Args:
        script = None
        explanation = []

    run_script_command(_Args())


BUILTIN_FUNCTIONS = {
    "catalog": catalog_cli,
    "exit": lambda: exec("raise KeyboardInterrupt"),
    "run-script": run_script_interactive,
}
items = {}


def agreement():
    prompt = get_prompt()
    while not config.getboolean("cybersf", "agreement"):
        clear_screen()
        console.print(TERMS, style="bold yellow")
        if prompt.confirm("You must agree to our terms and conditions first", default=True):
            config.set("cybersf", "agreement", "true")


for item in MENU_ITEMS:
    items[module_name(item)] = item

commands = list(items.keys()) + list(BUILTIN_FUNCTIONS.keys())


def mainloop() -> None:
    """
    Main loop for the CLI application. Displays the menu, processes user input,
    and executes the corresponding command.
    """
    agreement()
    console.print(choice(BANNERS), style="red", highlight=False)

    _ICONS = {
        "information_gathering": "🔎",
        "networking": "🌐",
        "web_apps": "🌍",
        "passwords": "🔐",
        "obfuscation": "🥷",
        "utilities": "🛠️",
        "redteam_tools": "🎯",
        "catalog": "📝",
        "run-script": "📜",
    }

    _menu_items = [
        MenuItem(cmd, cmd, icon=_ICONS.get(cmd, ""))
        for cmd in commands
        if cmd != "exit"
    ]

    selection = show_menu(
        "Choose an option",
        _menu_items,
        cancel_label="Cancel",
        cancel_icon="❌",
    )

    if selection is None:
        console.print("Exiting...", style="bold yellow")
        return

    if selection in BUILTIN_FUNCTIONS:
        func = BUILTIN_FUNCTIONS.get(selection)
        if func:
            func()
        return

    try:
        func = items[selection].cli
        func()
    except KeyError:
        console.print(f"Command '{selection}' not found.", style="bold yellow")
    except Exception as error:
        console.print(f"An error occurred: {str(error)}", style="bold red")
        console.print_exception()


def info():
    data = {}
    # Config File
    with open(CONFIG_FILE, encoding="utf-8") as file:
        data["Config File"] = file.read().strip()
    data["Python Version"] = platform.python_version()
    data["Platform"] = platform.platform()
    os = config.get("cybersf", "os")
    if os == "macos":
        data["macOS"] = platform.mac_ver()[0]
    elif os == "windows":
        data["Windows"] = platform.win32_ver()[0]

    for key, value in data.items():
        console.print(f"# {key}")
        console.print(value, end="\n\n")


def interactive():
    try:
        while True:
            set_readline(commands)
            mainloop()
    except KeyboardInterrupt:
        console.print("\nExitting...")
        write_config(config)
        sys.exit(0)


def _demo_script() -> tuple[str, list[str]]:
    """Return the example script and explanation from the interface mockup."""
    return (
        'find . -name "*.log"',
        [
            '1. Searches for all files with the extension ".log" in the current',
            "   directory and any subdirectories.",
        ],
    )


def _run_script_file(path: Path) -> int:
    """Run a script file without a shell and stream its output to the console."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    first = lines[0] if lines else ""
    if path.suffix.lower() == ".py" or first.startswith("#!"):
        cmd = [sys.executable, str(path)]
    else:
        cmd = [str(path)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        console.print(f"[red]Executable not found: {cmd[0]}[/red]")
        return 127
    except OSError as exc:  # noqa: BLE001 - surface execution errors to the user
        console.print(f"[red]Failed to run {cmd[0]}: {exc}[/red]")
        return 1
    if result.stdout:
        console.print(result.stdout, end="")
    if result.stderr:
        console.print(result.stderr, end="", style="bold red")
    return result.returncode


def run_script_command(args) -> int:
    """Review a script with the confirmation panel, then optionally run it."""
    from cybersf.ui import ScriptDecision, confirm_script

    explanation = list(args.explanation) if args.explanation else []

    if args.script:
        path = Path(args.script)
        if not path.is_file():
            console.print(f"[red]Script not found: {path}[/red]")
            return 1
        script = path.read_text(encoding="utf-8")
    else:
        script, explanation = _demo_script()

    def reviser(current: str) -> Optional[str]:
        editor = os.environ.get("EDITOR") or "vi"
        with tempfile.NamedTemporaryFile(
            "w+", suffix=".script", delete=False, encoding="utf-8"
        ) as tf:
            tf.write(current)
            tmp = tf.name
        try:
            subprocess.run([editor, tmp], check=False)
        except (OSError, KeyboardInterrupt):
            with suppress(FileNotFoundError):
                os.unlink(tmp)
            return None
        try:
            with open(tmp, encoding="utf-8") as tf:
                return tf.read()
        finally:
            with suppress(FileNotFoundError):
                os.unlink(tmp)

    decision = confirm_script(script, explanation, reviser=reviser)
    if decision is ScriptDecision.CANCEL:
        console.print("Cancelled.", style="bold yellow")
        return 0
    if decision is ScriptDecision.REVISE:
        console.print("No revision produced; cancelling.", style="bold yellow")
        return 0

    if args.script:
        console.print()  # breathing room before execution output
        return _run_script_file(path)

    console.print(
        "[dim]No script file was provided, so nothing was executed.[/dim]"
    )
    return 0


def main():
    parser = argparse.ArgumentParser(description="A Penetration Testing Framework")
    parser.add_argument("-i", "--info", action="store_true", help="gets cybersf info")
    parser.add_argument("-s", "--suggest", action="store_true", help="suggest a tool")
    parser.add_argument(
        "-g",
        "--generate",
        action="store_true",
        help="scaffold a new cybersf tool wrapper (see also `python -m cybersf.generate`)",
    )
    subparsers = parser.add_subparsers(dest="command")
    catalog_parser = subparsers.add_parser(
        "catalog", help="browse the read-only tool catalog"
    )
    catalog_parser.add_argument(
        "--query", help="filter by name, id, package, category, or notes"
    )
    catalog_parser.add_argument("--category", help="filter by canonical category")
    catalog_parser.add_argument(
        "--status",
        choices=("active", "review", "duplicate", "excluded", "all"),
        help="filter by curation status (default: active)",
    )
    catalog_parser.add_argument(
        "--limit", type=int, help="maximum number of results (default: all)"
    )
    catalog_parser.add_argument(
        "--format",
        choices=("table", "json", "ids", "names"),
        help="output format (default: table)",
    )
    catalog_parser.add_argument("--catalog", help="path to an alternate catalog JSON")

    run_script_parser = subparsers.add_parser(
        "run-script", help="review and run a script with confirmation"
    )
    run_script_parser.add_argument(
        "script", nargs="?", help="script file to review and run"
    )
    run_script_parser.add_argument(
        "--explanation",
        action="append",
        help="explanation line shown under the script (repeatable)",
    )

    args = parser.parse_args()

    if args.info:
        info()
    elif args.suggest:
        cybersf.core.utilities.suggest_tool()
    elif args.generate:
        from cybersf.generate import main as generate_main

        # ``cybersf --generate`` opens the interactive generator. For
        # non-interactive scaffolding use ``python -m cybersf.generate --item ...``.
        return generate_main(argv=[])
    elif args.command == "catalog":
        filters = ("query", "category", "status", "limit", "format", "catalog")
        if any(getattr(args, name) is not None for name in filters):
            return catalog_run(
                query=args.query or "",
                category=args.category,
                status=args.status or "active",
                output_format=args.format or "table",
                limit=args.limit,
                catalog_file=Path(args.catalog) if args.catalog else None,
            )
        catalog_cli()
    elif args.command == "run-script":
        return run_script_command(args)
    else:
        if not sys.stdin.isatty():
            console.print(
                "Interactive mode requires a TTY. Use flags such as --info, "
                "--suggest, --generate, or `catalog ...`, or pipe input.",
                style="bold yellow",
            )
            parser.print_help()
            sys.exit(2)
        interactive()
    return None


if __name__ == "__main__":
    sys.exit(main())
