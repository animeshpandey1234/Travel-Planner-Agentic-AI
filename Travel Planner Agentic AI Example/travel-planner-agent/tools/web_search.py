"""
tools/web_search.py — The web_search tool + a shared Tavily helper
==================================================================

THREE of our tools (web_search, search_attractions, search_restaurants) all do
the same underlying thing: run a web search. Rather than copy-paste the Tavily
call three times, we write it ONCE here as `tavily_search()` and the other two
tool files import it. This is the "Don't Repeat Yourself" principle in action,
and it is a great habit to learn early.

Why Tavily instead of Google Places/Maps? Tavily is a search API designed for
LLMs: free tier, no billing setup, and it returns clean summarized text instead
of raw HTML or a complex Places response that needs billing enabled.
"""

from __future__ import annotations

import requests

import config


# ===========================================================================
# SHARED HELPER — used by this file AND by attractions.py / restaurants.py
# ===========================================================================
def tavily_search(query: str, max_results: int = 5) -> str:
    """Run one web search and return a tidy text summary.

    This helper hides the mock-vs-real decision so the three search-based tools
    each become a tiny wrapper that just builds a good query string.

    Args:
        query: The search query, e.g. "best ramen restaurants in Tokyo".
        max_results: How many results to summarize.

    Returns:
        A human-readable string of search results (or mock results).
    """
    if config.HAS_TAVILY_KEY:
        return _real_tavily_search(query, max_results)
    return _mock_tavily_search(query, max_results)


# ---------------------------------------------------------------------------
# MOCK IMPLEMENTATION
# ---------------------------------------------------------------------------
def _mock_tavily_search(query: str, max_results: int) -> str:
    """Return plausible fake search results so the agent runs without a key."""
    lines = [f'Web search results for "{query}" (MOCK DATA — no API key set):']
    for i in range(1, max_results + 1):
        lines.append(
            f"  {i}. Result {i}: A relevant page about '{query}'. "
            f"It mentions typical prices, hours, and visitor tips."
        )
    lines.append(
        "Note: Simulated results. Set TAVILY_API_KEY in .env for real web search."
    )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# REAL API IMPLEMENTATION
# ---------------------------------------------------------------------------
def _real_tavily_search(query: str, max_results: int) -> str:
    """Call the real Tavily search API and summarize the JSON response.

    Tavily uses a simple POST with a JSON body. Note the key goes in the body
    (not a header) per Tavily's API. We ask for an "answer" — Tavily's own
    one-paragraph summary — plus a handful of source results.
    """
    payload = {
        "api_key": config.TAVILY_API_KEY,
        "query": query,
        "max_results": max_results,
        # search_depth "basic" is fast and free-tier friendly; "advanced"
        # is more thorough but costs more credits.
        "search_depth": "basic",
        # Ask Tavily to also return a synthesized answer paragraph.
        "include_answer": True,
    }

    response = requests.post(
        config.TAVILY_SEARCH_URL,
        json=payload,
        timeout=config.REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    data = response.json()

    lines = [f'Web search results for "{query}" (live Tavily data):']

    # Tavily's quick synthesized answer, if present, is often the most useful.
    answer = data.get("answer")
    if answer:
        lines.append(f"Summary: {answer}")

    # Then list the individual source results (title + snippet + url).
    for i, result in enumerate(data.get("results", [])[:max_results], 1):
        title = result.get("title", "Untitled")
        snippet = (result.get("content", "") or "")[:200]
        url = result.get("url", "")
        lines.append(f"  {i}. {title}\n     {snippet}\n     {url}")

    return "\n".join(lines)


# ===========================================================================
# PUBLIC TOOL FUNCTION
# ===========================================================================
def web_search(query: str) -> str:
    """General-purpose web search for anything the agent needs to look up.

    Typical uses: "average flight price from Boston to Tokyo in June",
    "well-reviewed mid-range hotels in Shinjuku", "Tokyo subway day pass cost".

    Args:
        query: A natural-language search query.

    Returns:
        A human-readable summary of the top web results.
    """
    return tavily_search(query, max_results=5)
