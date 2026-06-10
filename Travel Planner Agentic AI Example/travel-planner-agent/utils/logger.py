"""
utils/logger.py — Pretty, colorful terminal output
===================================================

WHY A LOGGER MODULE
-------------------
The whole point of this learning project is to SEE what the agent is doing.
A plain `print()` works, but a wall of monochrome text is hard to follow. The
`rich` library lets us add color, panels, and spinners so each step of the
agent loop is visually distinct:

    - cyan      = the agent's internal thoughts
    - yellow    = a tool is being called
    - green     = a tool returned successfully
    - red       = an error happened
    - magenta   = a new iteration / phase header

We wrap all of this in one tiny `log` object so the rest of the codebase never
imports `rich` directly. If we later wanted plain logging (or to write to a
file), we would only change THIS file.
"""

from __future__ import annotations

import json
from typing import Any

# `Console` is rich's main entry point for printing styled text.
from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule

import config

# A single shared Console instance for the whole program.
_console = Console()


class Logger:
    """A thin, friendly wrapper around rich.Console.

    Each method corresponds to one *kind* of event in the agent loop, so the
    code that calls it reads almost like English:
        log.thought("I should check the weather first")
        log.tool_call("get_weather_forecast", {"city": "Tokyo"})
    """

    def __init__(self, verbose: bool = True) -> None:
        # When verbose is False we suppress the chatty step-by-step messages
        # but still show banners, the final result, and errors.
        self.verbose = verbose
        self.console = _console

    # -- High-level structural messages -------------------------------------

    def banner(self, title: str, subtitle: str = "") -> None:
        """A big title panel, used once at program start."""
        text = f"[bold white]{title}[/bold white]"
        if subtitle:
            text += f"\n[dim]{subtitle}[/dim]"
        self.console.print(Panel(text, border_style="bright_blue", expand=False))

    def iteration_header(self, current: int, maximum: int) -> None:
        """A horizontal rule marking the start of each loop iteration."""
        if not self.verbose:
            return
        self.console.print(
            Rule(f"[bold magenta]Iteration {current}/{maximum}[/bold magenta]")
        )

    def section(self, title: str) -> None:
        """A simple labeled divider (e.g., 'Collecting your trip details')."""
        self.console.print(Rule(f"[bold]{title}[/bold]", style="bright_blue"))

    # -- Agent-loop step messages -------------------------------------------

    def thought(self, text: str) -> None:
        """The model's natural-language reasoning between tool calls."""
        if not self.verbose or not text:
            return
        self.console.print(f"[cyan]🧠 Thinking:[/cyan] {text}")

    def tool_call(self, name: str, args: dict[str, Any]) -> None:
        """Announce that the agent decided to call a tool, and with what."""
        if not self.verbose:
            return
        pretty_args = json.dumps(args, ensure_ascii=False)
        self.console.print(
            f"[yellow]🔧 Calling tool[/yellow] [bold]{name}[/bold] "
            f"[dim]with[/dim] {pretty_args}"
        )

    def tool_result(self, name: str, result: str) -> None:
        """Show what a tool returned. Long results are trimmed for readability."""
        if not self.verbose:
            return
        preview = result if len(result) <= 600 else result[:600] + " …(truncated)"
        self.console.print(
            Panel(
                preview,
                title=f"[green]✅ {name} returned[/green]",
                border_style="green",
                expand=False,
            )
        )

    # -- Generic level-based messages ---------------------------------------

    def info(self, text: str) -> None:
        self.console.print(f"[blue]ℹ[/blue]  {text}")

    def success(self, text: str) -> None:
        self.console.print(f"[green]✔[/green]  {text}")

    def warning(self, text: str) -> None:
        self.console.print(f"[yellow]⚠[/yellow]  {text}")

    def error(self, text: str) -> None:
        # Errors are always shown, even when verbose is False — you should
        # never silently swallow a problem.
        self.console.print(f"[bold red]✖[/bold red] [red]{text}[/red]")

    # -- Spinner context manager --------------------------------------------

    def thinking_spinner(self, message: str = "Contacting Gemini…"):
        """Return a context manager that shows an animated spinner.

        Usage:
            with log.thinking_spinner():
                response = model.generate(...)

        The spinner makes the (sometimes multi-second) wait for the LLM feel
        responsive instead of frozen.
        """
        return self.console.status(f"[dim]{message}[/dim]", spinner="dots")


# A single ready-to-use instance, configured from config.VERBOSE. Everything
# else in the project imports THIS object: `from utils.logger import log`.
log = Logger(verbose=config.VERBOSE)
