"""
tools/restaurants.py — The search_restaurants tool
===================================================

Finds places to EAT, optionally filtered by cuisine. Like attractions.py, this
is a thin wrapper over the shared `tavily_search` helper; the value it adds is
constructing a precise restaurant-focused query.
"""

from __future__ import annotations

from tools.web_search import tavily_search


def search_restaurants(city: str, cuisine: str = "") -> str:
    """Find well-reviewed restaurants in a city, optionally by cuisine.

    Args:
        city: The destination city, e.g. "Lisbon".
        cuisine: Optional cuisine or food style, e.g. "seafood", "vegetarian",
            "local Portuguese". If empty, we search broadly for top-rated spots.

    Returns:
        A human-readable list of restaurant suggestions.
    """
    if cuisine.strip():
        query = f"best {cuisine} restaurants in {city} with good reviews and prices"
    else:
        query = f"best restaurants in {city} for tourists, with prices and reviews"

    return tavily_search(query, max_results=6)
