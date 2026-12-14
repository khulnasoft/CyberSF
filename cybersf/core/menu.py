"""Menu and tool-selection utilities for the CyberSF CLI.

This module provides shared helpers for rendering tool tables, resolving
module/tool names, and driving interactive selection through the
:mod:`cybersf.core.prompt` layer (clack-style prompts on TTY, built-in
``input()`` fallback otherwise).

Legacy readline tab-completion helpers are retained for backwards
compatibility (``cybersf.core.utilities`` and the catalog browser still
reference them), but interactive flows now route through the prompt
abstraction.
"""

from __future__ import annotations

import os
import shutil
from contextlib import suppress
from typing import Iterable, Optional

from cybersf.console import console
from cybersf.core.config import INSTALL_DIR
from cybersf.core.prompt import get_prompt

BACK_COMMANDS = ["back", "return"]


class CommandCompleter:
    """Legacy readline tab completer (retained for backwards compatibility)."""

    def __init__(self, options: Iterable[str]):
        self.options = sorted(options)

    def complete(self, text: str, state: int):
        response = None
        matches = []
        if state == 0:
            if text:
                matches = [s for s in self.options if s and s.startswith(text.lower())]
            else:
                matches = self.options[:]
        try:
            response = matches[state]
        except IndexError:
            pass
        return response


def set_readline(items: Iterable[str]):
    """Attach a readline tab completer (legacy; questionary handles its own nav)."""
    try:
        import readline
    except ImportError:
        pass
    else:
        import rlcompleter  # noqa: F401

        if isinstance(items, list):
            readline.set_completer(CommandCompleter(items).complete)
        elif isinstance(items, dict):
            readline.set_completer(CommandCompleter(items.keys()).complete)
        else:
            readline.set_completer(CommandCompleter(list(items)).complete)
        readline.parse_and_bind("tab: complete")


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def format_tools(tools):
    """Format a tool list for display (truncated with ellipsis if long)."""
    cutoff = 5
    etc = False
    if len(tools) > cutoff:
        tools = tools[:cutoff]
        etc = True
    res = "".join([f"\n{str(tool)}" for tool in tools])
    if etc:
        res += "\n..."
    return res


def module_name(module):
    return module.__name__.split(".")[-1]


def prompt_prefix(category: str) -> str:
    """Return the interactive prompt prefix for a given category."""
    return f"\ncybersf ~/{category}# "


def prompt(path="", base_path="~"):
    """Legacy prompt prefix (deprecated; use :func:`prompt_prefix`)."""
    encoded_path = os.path.join(base_path, path, "")
    return f"\ncybersf {encoded_path}# "


def _prompt() -> object:
    """Return the active prompt implementation."""
    return get_prompt()


# Icon map for tools (lowercase tool name -> emoji)
_TOOL_ICONS: dict[str, str] = {
    "sqlmap": "💉",
    "striker": "🎯",
    "sublist3r": "🌐",
    "sherlock": "🕵️",
    "s3scanner": "☁️",
    "gitgraber": "🐙",
    "hydrarecon": "🐉",
    "reconspider": "🕷️",
    "secretfinder": "🔑",
    "rang3r": "🔍",
    "cmsmap": "🧩",
    "nmap": "🗺️",
    "bettercap": "📡",
    "xsstrike": "❌",
    "photon": "⚡",
    "crawlbox": "🕸️",
    "cupp": "🔐",
    "cr3dov3r": "🕵️‍♂️",
    "hash_buster": "🔓",
    "changeme": "💥",
    "traitor": "🐀",
    "cuteit": "✂️",
    "nuclei": "☢️",
    "Host2IP": "🌐",
    "Base64Decode": "🔤",
    "SpawnShell": "🐚",
    "SuggestTool": "💡",
    "PrintContributors": "👥",
}


def _tool_icon(tool) -> str:
    """Return an emoji icon for a tool, falling back to a generic one."""
    name = str(tool).lower()
    return _TOOL_ICONS.get(name, "🛠️")


def tools_cli(name, tools, links=True):
    """Render a box-drawing tool menu and let the user select one to run.

    Replaces the old Rich table + questionary select with a single
    box-drawing panel rendered through :mod:`cybersf.ui`. On a TTY this uses
    questionary arrow-key navigation; off a TTY it falls back to numbered
    input.
    """
    from cybersf.ui import MenuItem, show_menu

    prompt = get_prompt()

    category = name.split(".")[-2]

    items = [MenuItem(str(tool), str(tool), icon=_tool_icon(tool)) for tool in tools]
    items += [
        MenuItem("◀️ Back", "__back__"),
        MenuItem("↩️ Return", "__return__"),
        MenuItem("❌ Exit", "__exit__"),
    ]

    choice = show_menu(
        f"Select a {category} tool",
        items,
        include_cancel=False,
    )

    if choice is None:
        return
    if choice == "__exit__":
        raise KeyboardInterrupt
    if choice in ("__back__", "__return__"):
        return

    tool = next((t for t in tools if str(t) == choice), None)
    if tool is None:
        # Defensive: should not happen with a select prompt.
        console.print(f"Command '{choice}' not found.", style="bold yellow")
        return

    if hasattr(tool, "install") and not tool.installed():
        if prompt.confirm(f"{choice} is not installed. Install now?", default=True):
            with prompt.spinner(f"Installing {choice} ..."):
                tool.install()

    try:
        response = tool.run()
        if response and response > 0 and response != 256:
            console.print(
                f"{choice} returned a non-zero exit code {response}", style="bold red"
            )
            if hasattr(tool, "install") and prompt.confirm(
                f"Do you want to reinstall {choice}?", default=False
            ):
                os.chdir(INSTALL_DIR)
                shutil.rmtree(tool.full_path)
                with prompt.spinner(f"Reinstalling {choice} ..."):
                    tool.install()
    except KeyboardInterrupt:
        return

    prompt.text("Press [ENTER] to continue...", default="")


def confirm(message: str = "Do you want to?", default: bool = True) -> bool:
    """Prompt the user with a yes/no question via the prompt layer.

    Args:
        message: Question shown to the user.
        default: Value assumed when the user submits empty input.

    Returns:
        ``True`` for yes, ``False`` for no.
    """
    return _prompt().confirm(message, default=default)


def input_wait():
    """Wait for the user to press ENTER (falls back gracefully)."""
    _prompt().text("Press [ENTER] to continue...", default="")


__all__ = [
    "BACK_COMMANDS",
    "CommandCompleter",
    "confirm",
    "format_tools",
    "input_wait",
    "module_name",
    "prompt",
    "prompt_prefix",
    "set_readline",
    "tools_cli",
]
