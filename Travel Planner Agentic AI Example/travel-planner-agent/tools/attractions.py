"""
tools/attractions.py — The search_attractions tool
===================================================

This tool finds things to DO in a city that match the traveler's interests.
It is a thin wrapper around the shared `tavily_search` helper: its real job is
to turn structured arguments (city + interests) into a GOOD search query.

Lesson: a lot of an agent's quality comes from how well each tool phrases its
underlying request. We build a focused query like
"top tourist attractions in Kyoto for someone interested in temples, food".
"""

from __future__ import annotations

# Reuse the single Tavily implementation instead of duplicating it.
from tools.web_search import tavily_search


def search_attractions(city: str, interests: str = "") -> str:
    """Find attractions/activities in a city, optionally tailored to interests.

    Args:
        city: The destination city, e.g. "Kyoto".
        interests: A comma-separated list or phrase describing what the
            traveler enjoys, e.g. "history, temples, food markets". Optional —
            if empty, we just search for the city's top attractions.

    Returns:
        A human-readable list of suggested attractions.
    """
    # Build a targeted query. Including the interests makes results far more
    # relevant than a generic "things to do" search.
    if interests.strip():
        query = (
            f"top tourist attractions and activities in {city} "
            f"for someone interested in {interests}"
        )
    else:
        query = f"top tourist attractions and must-see activities in {city}"

    # Delegate the actual searching (mock or real) to the shared helper.
    return tavily_search(query, max_results=6)
