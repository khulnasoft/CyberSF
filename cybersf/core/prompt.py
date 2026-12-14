"""Interactive prompt abstraction for the CyberSF CLI.

This module defines a prompt interface (``PromptBase``) and provides two
implementations:

* :class:`QuestionaryPrompt` — backed by the `questionary` library (clack-style
  arrow-key select, confirm, text prompts with validation, passwords, etc.).
  Used when running interactively on a TTY.
* :class:`InputPrompt` — a minimal fallback using the built-in ``input()``.
  Used when ``questionary`` is unavailable or ``stdin`` is not a TTY (CI,
  pipes, non-interactive shells).

Use :func:`get_prompt` to obtain the active implementation. All user-facing
input in CyberSF should go through this layer so the interface can be swapped
or tested without touching tool modules.
"""

from __future__ import annotations

import getpass
import sys
from abc import ABC, abstractmethod
from contextlib import contextmanager
from typing import Iterable, List, Optional, Protocol

from rich.progress import Progress, SpinnerColumn, TextColumn

from cybersf.console import console


class Validator(Protocol):
    """A callable that validates a user-supplied value.

    Return ``None`` when the value is valid, or a string error message when
    it is not.
    """

    def __call__(self, value: str) -> Optional[str]: ...  # pragma: no cover


class PromptBase(ABC):
    """Abstract interface for interactive prompts."""

    @abstractmethod
    def text(
        self,
        message: str,
        default: str = "",
        validator: Optional[Validator] = None,
        password: bool = False,
    ) -> str:
        """Prompt for free-text input.

        Args:
            message: Prompt text shown to the user.
            default: Value returned if the user submits empty input.
            validator: Optional validator; if it returns a non-None string,
                the error is shown and the user is re-prompted.
            password: When True, hide the typed input.

        Returns:
            The user's input, or ``default`` when input is empty.
        """  # pragma: no cover - interface

    @abstractmethod
    def confirm(self, message: str, default: bool = True) -> bool:
        """Prompt for a yes/no confirmation.

        Args:
            message: Question shown to the user.
            default: Value assumed when the user submits empty input.

        Returns:
            ``True`` for yes, ``False`` for no.
        """  # pragma: no cover - interface

    @abstractmethod
    def select(self, message: str, options: Iterable[str]) -> str:
        """Prompt the user to pick one option from a list.

        Args:
            message: Prompt text shown to the user.
            options: Selectable options.

        Returns:
            The chosen option.
        """  # pragma: no cover - interface

    @abstractmethod
    def multiselect(self, message: str, options: Iterable[str]) -> List[str]:
        """Prompt the user to pick zero or more options from a list.

        Args:
            message: Prompt text shown to the user.
            options: Selectable options.

        Returns:
            The chosen options (possibly empty).
        """  # pragma: no cover - interface

    @abstractmethod
    @contextmanager
    def spinner(self, message: str):
        """Show a spinner while a long-running operation executes.

        Usage::

            with prompt.spinner("Installing nmap ..."):
                tool.install()
        """  # pragma: no cover - interface

    @abstractmethod
    def intro(self, text: str) -> None:
        """Print an introductory banner."""  # pragma: no cover - interface

    @abstractmethod
    def outro(self, text: str) -> None:
        """Print an outro / goodbye message."""  # pragma: no cover - interface

    @abstractmethod
    def note(self, text: str) -> None:
        """Print an informational note."""  # pragma: no cover - interface


class InputPrompt(PromptBase):
    """Fallback prompt implementation using the built-in ``input()``.

    Used when ``questionary`` is not installed or ``sys.stdin`` is not a TTY.
    """

    def text(
        self,
        message: str,
        default: str = "",
        validator: Optional[Validator] = None,
        password: bool = False,
    ) -> str:
        while True:
            try:
                if password:
                    value = getpass.getpass(f"{message}: ")
                else:
                    value = input(f"{message}: ")
            except (EOFError, KeyboardInterrupt):
                print()
                raise
            value = value.strip()
            if not value:
                return default
            if validator is not None:
                error = validator(value)
                if error is not None:
                    print(f"  {error}", file=sys.stderr)
                    continue
            return value

    def confirm(self, message: str, default: bool = True) -> bool:
        suffix = " (Y/n)" if default else " (y/N)"
        while True:
            try:
                value = input(f"{message}{suffix}: ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print()
                raise
            if not value:
                return default
            if value in {"y", "yes"}:
                return True
            if value in {"n", "no"}:
                return False
            print("  Please enter 'y' or 'n'.", file=sys.stderr)

    def select(self, message: str, options: Iterable[str]) -> str:
        options = list(options)
        print(f"\n{message}")
        for idx, option in enumerate(options, start=1):
            print(f"  {idx}. {option}")
        while True:
            try:
                raw = input(f"Choose 1-{len(options)}: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                raise
            if not raw:
                return options[0]
            try:
                index = int(raw) - 1
            except ValueError:
                print("  Please enter a number.", file=sys.stderr)
                continue
            if 0 <= index < len(options):
                return options[index]
            print(f"  Please choose between 1 and {len(options)}.", file=sys.stderr)

    def multiselect(self, message: str, options: Iterable[str]) -> List[str]:
        options = list(options)
        print(f"\n{message}")
        for idx, option in enumerate(options, start=1):
            print(f"  {idx}. {option}")
        print("  Enter numbers separated by commas, or leave blank for none.")
        while True:
            try:
                raw = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                raise
            if not raw:
                return []
            chosen: List[str] = []
            valid = True
            for part in raw.split(","):
                part = part.strip()
                if not part:
                    continue
                try:
                    index = int(part) - 1
                except ValueError:
                    valid = False
                    break
                if 0 <= index < len(options):
                    chosen.append(options[index])
                else:
                    valid = False
                    break
            if valid:
                return chosen
            print("  Please enter valid option numbers.", file=sys.stderr)

    @contextmanager
    def spinner(self, message: str):
        console.print(f"  [bold]{message}[/bold] ...")
        yield

    def intro(self, text: str) -> None:
        console.print(text)

    def outro(self, text: str) -> None:
        console.print(text)

    def note(self, text: str) -> None:
        console.print(f"  {text}")


class QuestionaryPrompt(PromptBase):
    """Prompt implementation backed by the ``questionary`` library.

    Provides clack-style interactive prompts (select, confirm, text with
    validation, password) with arrow-key navigation when running on a TTY.
    Spinners use :mod:`rich.progress` (already a CyberSF dependency).
    """

    def __init__(self) -> None:
        try:
            import questionary
        except ImportError as exc:  # pragma: no cover - environment dependent
            raise ImportError(
                "questionary is required for QuestionaryPrompt. Install it "
                "with `pip install questionary`."
            ) from exc
        self._q = questionary

    def _handle_cancel(self, result) -> None:
        """questionary returns ``None`` when the user presses Ctrl+C."""
        if result is None:
            raise KeyboardInterrupt

    def text(
        self,
        message: str,
        default: str = "",
        validator: Optional[Validator] = None,
        password: bool = False,
    ) -> str:
        if password:
            result = self._q.password(message=message, default=default).ask()
        else:
            result = self._q.text(message=message, default=default).ask()
        self._handle_cancel(result)
        if result == "":
            return default
        return result

    def confirm(self, message: str, default: bool = True) -> bool:
        result = self._q.confirm(message=message, default=default).ask()
        self._handle_cancel(result)
        return result

    def select(self, message: str, options: Iterable[str]) -> str:
        options = list(options)
        result = self._q.select(
            message=message,
            choices=options,
            default=options[0] if options else None,
        ).ask()
        self._handle_cancel(result)
        return result

    def multiselect(self, message: str, options: Iterable[str]) -> List[str]:
        options = list(options)
        result = self._q.checkbox(message=message, choices=options).ask()
        self._handle_cancel(result)
        return list(result or [])

    @contextmanager
    def spinner(self, message: str):
        with Progress(
            SpinnerColumn(),
            TextColumn("{task.description}"),
            console=console,
            transient=True,
        ) as progress:
            progress.add_task(message, total=None)
            yield

    def intro(self, text: str) -> None:
        self._q.print(text)

    def outro(self, text: str) -> None:
        self._q.print(text)

    def note(self, text: str) -> None:
        console.print(f"  {text}")


_prompt: Optional[PromptBase] = None


def get_prompt() -> PromptBase:
    """Return the active prompt implementation.

    Uses :class:`QuestionaryPrompt` when ``questionary`` is installed and
    ``stdin`` is a TTY; otherwise falls back to :class:`InputPrompt`.
    """
    global _prompt
    if _prompt is None:
        if sys.stdin.isatty():
            try:
                _prompt = QuestionaryPrompt()
            except ImportError:
                _prompt = InputPrompt()
        else:
            _prompt = InputPrompt()
    return _prompt


def set_prompt(prompt: PromptBase) -> None:
    """Override the active prompt (primarily for testing)."""
    global _prompt
    _prompt = prompt


def reset_prompt() -> None:
    """Reset the cached prompt so :func:`get_prompt` re-evaluates the environment."""
    global _prompt
    _prompt = None
