"""Styled option menu for the CyberSF CLI.

Renders an interactive selection menu with arrow-key support on TTY (via
:mod:`questionary`) and a numbered-input fallback elsewhere::

    ◆  Choose an option
    │  ● 🔎 information_gathering
    │  ○ 🌐 networking
    │  ○ 🌍 web_apps
    │  ○ 🔐 passwords
    │  ○ 🥷 obfuscation
    │  ○ 🛠️ utilities
    │  ○ 🎯 redteam_tools
    │  ○ 📝 catalog
    │  ○ 📜 run-script
    │  ○ ❌ Cancel
    └

On a TTY the choice is captured through :meth:`PromptBase.select` (backed by
:mod:`questionary` when available); off a TTY the static box-drawing panel is
rendered and the user enters a number. Only one interface layer is shown at a
time.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from rich.console import Console

from cybersf.console import console as _default_console
from cybersf.core.prompt import PromptBase, get_prompt


@dataclass(frozen=True)
class MenuItem:
    """A single selectable menu option.

    Args:
        label: Human-readable option text shown next to the icon.
        value: Value returned when this option is selected.
        icon: Emoji or glyph shown before the label.
    """

    label: str
    value: str
    icon: str = ""


def _box(text: str = "") -> str:
    """Return a ``│``-prefixed panel line (blank when ``text`` is empty)."""
    return f"│  {text}" if text else "│"


def _is_tty() -> bool:
    """Return ``True`` when stdin is a terminal (interactive)."""
    import sys

    return sys.stdin.isatty()


def show_menu(
    title: str = "Choose an option",
    items: Iterable[MenuItem] = (),
    *,
    console: Optional[Console] = None,
    prompter: Optional[PromptBase] = None,
    include_cancel: bool = True,
    cancel_label: str = "Cancel",
    cancel_icon: str = "❌",
) -> Optional[str]:
    """Render a menu and capture the user's selection.

    On a TTY, :meth:`PromptBase.select` (backed by :mod:`questionary` when
    available) provides arrow-key navigation. Off a TTY, the static
    box-drawing panel is rendered and the user enters a number. Only one
    interface layer is shown at a time.

    Args:
        title: Menu heading shown after the ``◆`` marker.
        items: Selectable options in display order.
        console: Rich console to render on (defaults to the shared one).
        prompter: Prompt implementation (defaults to :func:`get_prompt`).
        include_cancel: When True, append a cancel option at the end that
            returns ``None``. When False, all ``items`` are treated as
            regular options (useful for explicit Back/Return/Exit items).
        cancel_label: Label for the cancel option.
        cancel_icon: Icon for the cancel option.

    Returns:
        The selected item's ``value``, or ``None`` when the user cancels
        (only when ``include_cancel`` is True).
    """
    out = console or _default_console
    prompt = prompter or get_prompt()

    item_list = list(items)

    choices: list[str] = []
    values: list[Optional[str]] = []

    for item in item_list:
        choices.append(f"{item.icon} {item.label}".strip())
        values.append(item.value)

    if include_cancel:
        choices.append(f"{cancel_icon} {cancel_label}".strip())
        values.append(None)

    if _is_tty() and prompter is None:
        # TTY: questionary-style arrow-key select. Single interface layer —
        # no static panel is printed alongside it to avoid double rendering.
        try:
            selection = prompt.select(title, options=choices)
        except (EOFError, KeyboardInterrupt):
            print()
            raise
        try:
            return values[choices.index(selection)]
        except (ValueError, AttributeError):
            return None

    # Non-TTY (or explicit prompter): static box-drawing panel + numbered input.
    out.print()
    out.print(f"◆  {title}", style="bold")
    for index, item in enumerate(item_list):
        marker = "●" if index == 0 else "○"
        out.print(_box(f"{marker} {item.icon} {item.label}"), style="dim")
    if include_cancel:
        out.print(_box(f"○ {cancel_icon} {cancel_label}"), style="dim")
    out.print("└", style="dim")

    total = len(item_list) + (1 if include_cancel else 0)
    while True:
        try:
            raw = prompt.text(f"Choose 1-{total}", default="1")
        except (EOFError, KeyboardInterrupt):
            print()
            raise
        raw = raw.strip()
        if not raw:
            return item_list[0].value if item_list else None
        try:
            index = int(raw) - 1
        except ValueError:
            out.print("  Please enter a number.", style="bold red")
            continue
        if include_cancel and index == len(item_list):
            return None
        if 0 <= index < len(item_list):
            return item_list[index].value
        out.print(f"  Please choose between 1 and {total}.", style="bold red")
