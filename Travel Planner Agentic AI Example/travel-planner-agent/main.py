"""
main.py — the program's front door
==================================

Responsibilities (kept deliberately small):
  1. Greet the user and explain what's happening.
  2. Collect the trip details from terminal prompts.
  3. Turn those details into one natural-language request for the agent.
  4. Hand that request to the TravelAgent and print the final itinerary.

Notice what main.py does NOT do: it contains no agent logic and no tool logic.
Separating "talking to the human" (here) from "doing the reasoning" (agent.py)
is what keeps the project understandable. This is the same separation you'll see
in real-world agent codebases.

Run it with:
    python main.py
"""

from __future__ import annotations

import config
from agent import TravelAgent
from utils.logger import log
from utils.formatter import render_itinerary, render_plain


def _ask(prompt_text: str, default: str = "") -> str:
    """Ask the user one question and return their (trimmed) answer.

    If the user just presses Enter, we fall back to `default`. We keep this in a
    helper so every prompt behaves consistently.
    """
    suffix = f" [dim](default: {default})[/dim]" if default else ""
    # rich's console.input renders the styling and reads a line from stdin.
    answer = log.console.input(f"[bold cyan]?[/bold cyan] {prompt_text}{suffix}: ")
    answer = answer.strip()
    return answer if answer else default


def collect_trip_details() -> dict[str, str]:
    """Run the interactive Q&A and return the answers as a dict.

    Returning a plain dict (rather than scattering variables) keeps the data
    tidy and makes it trivial to build the agent request afterward.
    """
    log.section("Tell me about your trip")

    details = {
        "source": _ask("Which city are you travelling FROM", "Boston"),
        "destination": _ask("Where do you want to go", "Tokyo"),
        "dates": _ask("What are your travel dates", "June 10-14, 2026"),
        "budget": _ask("What is your total budget (with currency)", "$2500 USD"),
        "interests": _ask(
            "What are you interested in (comma-separated)",
            "food, history, temples",
        ),
    }
    return details


def build_agent_request(details: dict[str, str]) -> str:
    """Compose the natural-language task we send to the agent.

    The agent's system prompt already explains its job, so here we just present
    the facts clearly. Writing this as a readable paragraph (rather than raw
    key=value pairs) tends to produce better agent behavior.
    """
    return (
        "Please plan a trip with these details:\n"
        f"- Travelling from: {details['source']}\n"
        f"- Destination: {details['destination']}\n"
        f"- Dates: {details['dates']}\n"
        f"- Total budget: {details['budget']}\n"
        f"- Interests: {details['interests']}\n\n"
        "Research the weather, attractions, restaurants, and rough costs using "
        "your tools, check the budget, then produce the final day-by-day "
        "itinerary in Markdown."
    )


def main() -> None:
    """Top-level program flow."""
    # --- Welcome banner ---------------------------------------------------
    log.banner(
        config.APP_NAME,
        "A from-scratch, tool-using AI agent (no agent frameworks).",
    )

    # --- Friendly note about mock vs. real mode ---------------------------
    # We tell the user up front which tools are live, so the output makes sense.
    if not (config.HAS_OPENWEATHER_KEY and config.HAS_TAVILY_KEY):
        log.info(
            "Some API keys are missing, so those tools will return realistic "
            "MOCK data. That's fine for learning! Add keys to .env for live data."
        )

    # --- 1) Gather input --------------------------------------------------
    details = collect_trip_details()
    request = build_agent_request(details)

    # --- 2) Run the agent -------------------------------------------------
    log.section("Planning your trip")
    try:
        agent = TravelAgent()
    except RuntimeError as error:
        # This happens when the Gemini key is missing/invalid. Show the helpful
        # message and exit cleanly instead of dumping a stack trace.
        log.error(str(error))
        return

    final_itinerary = agent.run(request)

    # --- 3) Show the result ----------------------------------------------
    log.section("Done")
    try:
        # The agent is asked to return Markdown; render it nicely.
        render_itinerary(final_itinerary)
    except Exception:  # noqa: BLE001 — never let display issues hide the result
        # If Markdown rendering ever fails, at least print the raw text.
        render_plain(final_itinerary)


# The standard Python entry-point guard: this block runs only when the file is
# executed directly (`python main.py`), not when it is imported elsewhere.
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        # Let the user quit with Ctrl-C without an ugly traceback.
        print()  # move to a fresh line
        log.warning("Cancelled by user. Safe travels! 👋")
