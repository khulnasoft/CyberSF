"""Script review and confirmation interface.

Renders a box-drawing panel showing a script, its explanation, and a
run/revise/cancel prompt, then captures the user's decision::

    ◇  Your script:
    │
    │  find . -name "*.log"
    │
    ◇  Explanation:
    │
    │  1. Searches for all files with the extension ".log" in the current
    │     directory and any subdirectories.
    │
    ◆  Run this script?
    └

The choice is captured through the :mod:`cybersf.core.prompt` layer, which
provides a clack-style arrow-key select on a TTY (via :mod:`questionary`) and
a numbered-input fallback otherwise.
"""

from __future__ import annotations

import enum
from typing import Callable, Iterable, Optional, Sequence

from rich.console import Console

from cybersf.console import console as _default_console
from cybersf.core.prompt import PromptBase, get_prompt


class ScriptDecision(enum.Enum):
    """Outcome of a :func:`confirm_script` interaction."""

    RUN = "run"
    REVISE = "revise"
    CANCEL = "cancel"


_YES = "✅ Yes (Lets go!)"
_REVISE = "📝 Revise"
_CANCEL = "❌ Cancel"

_CHOICES = (_YES, _REVISE, _CANCEL)

_OPTION_TO_DECISION = {
    _YES: ScriptDecision.RUN,
    _REVISE: ScriptDecision.REVISE,
    _CANCEL: ScriptDecision.CANCEL,
}


def _box(text: str = "") -> str:
    """Return a ``│``-prefixed panel line (blank when ``text`` is empty)."""
    return f"│  {text}" if text else "│"


def render_script_panel(
    script: str,
    explanation: Sequence[str],
    question: str = "Run this script?",
    *,
    console: Optional[Console] = None,
) -> None:
    """Render the static script review panel (no input is captured).

    The layout matches the reference interface: a ``◇``-headed script section,
    a ``◇``-headed explanation section, and a ``◆``-headed confirmation
    question, all wrapped in a ``│`` box closed by ``└``.
    """
    out = console or _default_console

    def section(title: str, body: Sequence[str]) -> None:
        out.print(f"◇  {title}", style="magenta bold")
        out.print(_box(), style="dim")
        code = title == "Your script"
        for line in body:
            out.print(_box(line), style="dim cyan" if code else "dim")
        out.print(_box(), style="dim")

    out.print()
    section("Your script", script.splitlines() or [""])
    section("Explanation", list(explanation) or ["(no explanation provided)"])
    out.print(f"◆  {question}", style="bold")
    out.print("└", style="dim")


def confirm_script(
    script: str,
    explanation: Sequence[str],
    *,
    question: str = "Run this script?",
    reviser: Optional[Callable[[str], Optional[str]]] = None,
    max_revisions: int = 10,
    console: Optional[Console] = None,
    prompter: Optional[PromptBase] = None,
) -> ScriptDecision:
    """Render the review panel and capture the user's decision.

    Args:
        script: The script text to review.
        explanation: Explanation lines shown under "◇ Explanation:".
        question: Confirmation question shown under "◆".
        reviser: Optional callback invoked when the user chooses "Revise". It
            receives the current script and should return a revised script
            (or ``None`` to keep the current one).
        max_revisions: Maximum number of revise loops before giving up.
        console: Rich console to render on (defaults to the shared one).
        prompter: Prompt implementation (defaults to :func:`get_prompt`).

    Returns:
        The :class:`ScriptDecision` chosen by the user.
    """
    out = console or _default_console
    prompt = prompter or get_prompt()

    current = script
    for _ in range(max_revisions + 1):
        render_script_panel(current, explanation, question=question, console=out)
        choice = prompt.select(question, options=_CHOICES)
        decision = _OPTION_TO_DECISION[choice]

        if decision is not ScriptDecision.REVISE:
            return decision

        if reviser is None:
            out.print("[yellow]No reviser configured; cancelling.[/yellow]")
            return ScriptDecision.CANCEL
        revised = reviser(current)
        if revised is None:
            return ScriptDecision.CANCEL
        current = revised

    out.print("[yellow]Maximum revision limit reached; cancelling.[/yellow]")
    return ScriptDecision.CANCEL
