"""
utils/formatter.py — Turn the agent's final Markdown into a pretty panel
========================================================================

The agent's last message is a Markdown itinerary (we asked for that in the
system prompt). Markdown in a raw terminal looks like "## Day 1" with literal
hash signs. `rich` can RENDER Markdown — headings become bold, lists get
bullets, tables draw borders — so the final plan looks polished.

This module is intentionally tiny: one function. Keeping presentation logic
here (instead of inside agent.py) means the agent's core loop stays focused on
*reasoning*, not on *formatting*.
"""

from __future__ import annotations

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

_console = Console()


def render_itinerary(markdown_text: str) -> None:
    """Pretty-print the final itinerary Markdown inside a bordered panel.

    Args:
        markdown_text: The agent's final reply, expected to be Markdown.
    """
    # `Markdown` parses the string and tells rich how to style each element.
    rendered = Markdown(markdown_text)

    # Wrap it in a panel so it stands out from the agent's step-by-step logs.
    _console.print(
        Panel(
            rendered,
            title="[bold green]🗺  Your Travel Itinerary[/bold green]",
            border_style="green",
            padding=(1, 2),
        )
    )


def render_plain(text: str) -> None:
    """Fallback printer for non-Markdown text (used if rendering ever fails)."""
    _console.print(text)
