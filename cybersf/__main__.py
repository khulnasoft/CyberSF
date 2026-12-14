#!/usr/bin/env python3
import argparse
import platform
import sys
from pathlib import Path
from random import choice

from rich.columns import Columns
from rich.text import Text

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
    format_tools,
    module_name,
    set_readline,
)
from cybersf.core.prompt import get_prompt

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
BUILTIN_FUNCTIONS = {
    "catalog": catalog_cli,
    "exit": lambda: exec("raise KeyboardInterrupt"),
}
items = {}


def print_menu_items():
    cols = []
    for value in MENU_ITEMS:
        name = module_name(value)
        tools = format_tools(value.__tools__)
        tools_str = Text()
        tools_str.append("\n")
        tools_str.append(name, style="command")
        tools_str.append(tools)
        cols.append(tools_str)

    console.print(Columns(cols, equal=True, expand=True))

    for key in BUILTIN_FUNCTIONS:
        print()
        console.print(key, style="command")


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
    prompt = get_prompt()
    agreement()
    console.print(choice(BANNERS), style="red", highlight=False)
    print_menu_items()

    selection = prompt.select("Choose an option", options=commands)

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
