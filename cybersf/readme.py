"""Regenerate README.md from README_template.md.

The template may contain ``{{toc}}`` and ``{{tools}}`` placeholders that are
filled from a list of tool dictionaries. A tool dict looks like::

    {
        "title": "sqlmap",
        "project_url": "https://github.com/sqlmapproject/sqlmap",
        "tools": [  # optional; when present the entry is treated as a collection
            {"title": "...", "project_url": "..."},
        ],
    }

This module can be used as a library::

    from cybersf.readme import generate_readme
    generate_readme(tools=[...])

or as a module::

    python -m cybersf.readme --template README_template.md --output README.md
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Iterable, Mapping, Optional

# This module lives inside the ``cybersf`` package, so the repository root is
# the parent of the package directory.
REPO_ROOT: Path = Path(__file__).resolve().parent.parent
TEMPLATE_PATH: Path = REPO_ROOT / "README_template.md"
OUTPUT_PATH: Path = REPO_ROOT / "README.md"


def sanitize_anchor(s: str) -> str:
    """Return a markdown-friendly anchor for ``s``."""
    return re.sub(r"\W", "-", s.lower())


def get_toc(tools: Iterable[Mapping], indentation: str = "") -> str:
    """Build a markdown table of contents from tool/collection dicts.

    Only entries that contain a ``tools`` key (collections) are listed; their
    nested tools are recursed into with deeper indentation.
    """
    md = ""
    for tool in tools:
        if "tools" in tool:
            md += (
                indentation
                + "- [{}](#{})\n".format(tool["title"], sanitize_anchor(tool["title"]))
            )
            md += get_toc(tool["tools"], indentation=indentation + "    ")
    return md


def get_tools_toc(tools: Iterable[Mapping], indentation: str = "##") -> str:
    """Build a markdown tools list from tool/collection dicts."""
    md = ""
    for tool in tools:
        if "tools" in tool:
            md += indentation + "# {}\n".format(tool["title"])
            md += get_tools_toc(tool["tools"], indentation=indentation + "#")
        elif tool.get("project_url"):
            md += "- [{}]({})\n".format(tool["title"], tool["project_url"])
        else:
            md += "- {}\n".format(tool["title"])
    return md


def generate_readme(
    *,
    template: Path = TEMPLATE_PATH,
    output: Path = OUTPUT_PATH,
    tools: Optional[Iterable[Mapping]] = None,
) -> None:
    """Render ``template`` into ``output``.

    When ``tools`` is provided, the ``{{toc}}`` and ``{{tools}}`` placeholders
    in the template are replaced with the generated markdown. Templates that
    lack those placeholders are copied through unchanged.
    """
    template_text = template.read_text(encoding="utf-8")
    if tools is not None:
        template_text = template_text.replace("{{toc}}", get_toc(tools))
        template_text = template_text.replace("{{tools}}", get_tools_toc(tools))
    output.write_text(template_text, encoding="utf-8")


def main(argv: Optional[list[str]] = None) -> int:
    """Regenerate README.md from README_template.md. Returns a process exit code."""
    parser = argparse.ArgumentParser(
        description="Regenerate README.md from README_template.md.",
    )
    parser.add_argument(
        "--template",
        default=str(TEMPLATE_PATH),
        help="Path to the README template (default: README_template.md).",
    )
    parser.add_argument(
        "--output",
        default=str(OUTPUT_PATH),
        help="Path to the generated README (default: README.md).",
    )
    args = parser.parse_args(argv)
    generate_readme(template=Path(args.template), output=Path(args.output))
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
