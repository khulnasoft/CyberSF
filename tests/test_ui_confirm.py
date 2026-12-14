"""Tests for the script review/confirmation UI (``cybersf.ui``)."""

from cybersf.ui import MenuItem, ScriptDecision, confirm_script, render_script_panel, show_menu


class _FakePrompt:
    """Stand-in for :class:`cybersf.core.prompt.PromptBase` returning preset answers."""

    def __init__(self, answers):
        self.answers = list(answers)

    def select(self, message, options):
        return self.answers.pop(0)

    def text(self, message, default="", validator=None, password=False):
        if self.answers:
            return self.answers.pop(0)
        return default

    def confirm(self, message, default=True):
        return default

    def multiselect(self, message, options):
        return []

    def spinner(self, message):
        from contextlib import contextmanager

        @contextmanager
        def _spinner():
            yield

        return _spinner()

    def intro(self, text):
        pass

    def outro(self, text):
        pass

    def note(self, text):
        pass


def test_render_script_panel_runs():
    render_script_panel(
        'find . -name "*.log"',
        [
            '1. Searches for all files with the extension ".log" in the current',
            "   directory and any subdirectories.",
        ],
    )


def test_confirm_script_run():
    decision = confirm_script(
        "echo hi", ["1. dummy"], prompter=_FakePrompt(["✅ Yes (Lets go!)"])
    )
    assert decision is ScriptDecision.RUN


def test_confirm_script_cancel():
    decision = confirm_script("echo hi", [], prompter=_FakePrompt(["❌ Cancel"]))
    assert decision is ScriptDecision.CANCEL


def test_confirm_script_revise_then_run():
    revised = []

    def reviser(current):
        revised.append(current)
        return "echo revised"

    decision = confirm_script(
        "echo hi",
        [],
        reviser=reviser,
        prompter=_FakePrompt(["📝 Revise", "✅ Yes (Lets go!)"]),
    )
    assert decision is ScriptDecision.RUN
    assert revised == ["echo hi"]


def test_confirm_script_revise_no_reviser_cancels():
    decision = confirm_script("echo hi", [], prompter=_FakePrompt(["📝 Revise"]))
    assert decision is ScriptDecision.CANCEL


def test_confirm_script_max_revisions_cancels():
    calls = []

    def reviser(current):
        calls.append(current)
        return current + "\n"

    decision = confirm_script(
        "echo hi",
        [],
        reviser=reviser,
        prompter=_FakePrompt(["📝 Revise"] * 12),
        max_revisions=3,
    )
    assert decision is ScriptDecision.CANCEL
    assert len(calls) <= 4  # initial + max_revisions


def _menu_items():
    return [
        MenuItem("information_gathering", "information_gathering", "🔎"),
        MenuItem("networking", "networking", "🌐"),
        MenuItem("web_apps", "web_apps", "🌍"),
        MenuItem("passwords", "passwords", "🔐"),
        MenuItem("obfuscation", "obfuscation", "🥷"),
        MenuItem("utilities", "utilities", "🛠️"),
        MenuItem("redteam_tools", "redteam_tools", "🎯"),
        MenuItem("catalog", "catalog", "📝"),
        MenuItem("run-script", "run-script", "📜"),
    ]


def test_show_menu_render():
    show_menu(
        "Choose an option",
        _menu_items(),
        prompter=_FakePrompt(["10"]),  # cancel
    )


def test_show_menu_select_first():
    result = show_menu(
        "Choose an option",
        _menu_items(),
        prompter=_FakePrompt(["1"]),
    )
    assert result == "information_gathering"


def test_show_menu_select_middle():
    result = show_menu(
        "Choose an option",
        _menu_items(),
        prompter=_FakePrompt(["4"]),
    )
    assert result == "passwords"


def test_show_menu_select_catalog():
    result = show_menu(
        "Choose an option",
        _menu_items(),
        prompter=_FakePrompt(["8"]),
    )
    assert result == "catalog"


def test_show_menu_cancel_returns_none():
    result = show_menu(
        "Choose an option",
        _menu_items(),
        prompter=_FakePrompt(["10"]),  # cancel (9 items + cancel)
    )
    assert result is None


def test_show_menu_default_empty_input():
    result = show_menu(
        "Choose an option",
        _menu_items(),
        prompter=_FakePrompt([""]),
    )
    assert result == "information_gathering"
