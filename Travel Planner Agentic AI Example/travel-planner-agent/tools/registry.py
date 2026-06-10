"""
tools/registry.py — The bridge between the LLM and our Python functions
=======================================================================

This is one of the most important files to understand. Function calling has
TWO halves, and this registry holds both:

  1. SCHEMAS (what we TELL the model):
     A machine-readable description of each tool — its name, what it does, and
     what arguments it takes. Gemini reads these schemas and, when it decides a
     tool would help, it emits a structured "function call" naming the tool and
     filling in the arguments. The model can ONLY call tools it has schemas for.

  2. IMPLEMENTATIONS (what we actually RUN):
     A plain dict mapping each tool name to the real Python function. When the
     model asks for "get_weather_forecast", we look it up here and run it.

Keeping these two halves side-by-side in one file makes it impossible for them
to drift apart: if you add a tool, you add it in both places right here.

ABOUT THE SCHEMA FORMAT
-----------------------
Gemini accepts tool definitions as plain Python dicts shaped like a small
subset of the OpenAPI/JSON-Schema spec. We use the dict form (rather than the
`genai.protos.*` classes) because it is far easier for a beginner to read and
because it keeps the "shape" of each tool visible at a glance.

WRITING GOOD DESCRIPTIONS
-------------------------
The model chooses tools based almost entirely on the `description` fields.
Good descriptions are detailed, say WHEN to use the tool, and give example
arguments. Vague descriptions ("searches stuff") lead to a confused agent.
Study the descriptions below — they are deliberately rich.
"""

from __future__ import annotations

from typing import Any, Callable

# Import the actual tool functions we will run.
from tools.weather import get_weather_forecast
from tools.attractions import search_attractions
from tools.restaurants import search_restaurants
from tools.web_search import web_search
from tools.budget import calculate_budget


# ===========================================================================
# PART 1: THE SCHEMAS WE SEND TO GEMINI
# ===========================================================================
# Each entry is a "function declaration". Gemini groups them under a single
# tool object (see GEMINI_TOOLS at the bottom).
#
# Schema field reference:
#   "type": "object"        -> arguments are a set of named fields
#   "properties": {...}      -> the fields, each with its own type + description
#   "required": [...]        -> fields the model MUST provide
# ---------------------------------------------------------------------------

_WEATHER_SCHEMA: dict[str, Any] = {
    "name": "get_weather_forecast",
    "description": (
        "Get a day-by-day weather forecast for a destination city. Use this "
        "EARLY in planning so you can recommend indoor activities on rainy days "
        "and outdoor activities on clear days. "
        "Example call: city='Tokyo', days=5."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "description": "The destination city name, e.g. 'Tokyo' or 'Paris'.",
            },
            "days": {
                "type": "integer",
                "description": (
                    "Number of days of forecast to retrieve (1-5). Choose a "
                    "value that covers the length of the trip, capped at 5."
                ),
            },
        },
        "required": ["city"],
    },
}

_ATTRACTIONS_SCHEMA: dict[str, Any] = {
    "name": "search_attractions",
    "description": (
        "Search the web for tourist attractions and activities in a city, "
        "tailored to the traveler's interests. Use this to fill the days of the "
        "itinerary with things to do. "
        "Example call: city='Kyoto', interests='history, temples, food markets'."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "description": "The city to find attractions in, e.g. 'Kyoto'.",
            },
            "interests": {
                "type": "string",
                "description": (
                    "Comma-separated interests to tailor results, e.g. "
                    "'art, nightlife, hiking'. Pass the traveler's interests "
                    "here. Optional but strongly recommended."
                ),
            },
        },
        "required": ["city"],
    },
}

_RESTAURANTS_SCHEMA: dict[str, Any] = {
    "name": "search_restaurants",
    "description": (
        "Search the web for well-reviewed restaurants in a city, optionally "
        "filtered by cuisine. Use this to suggest places to eat in the "
        "itinerary. "
        "Example call: city='Lisbon', cuisine='seafood'."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "description": "The city to find restaurants in, e.g. 'Lisbon'.",
            },
            "cuisine": {
                "type": "string",
                "description": (
                    "Optional cuisine or food style to filter by, e.g. "
                    "'vegetarian', 'local Portuguese', 'street food'."
                ),
            },
        },
        "required": ["city"],
    },
}

_WEB_SEARCH_SCHEMA: dict[str, Any] = {
    "name": "web_search",
    "description": (
        "A general-purpose web search for anything not covered by the other "
        "tools. Use it to research flight prices between the source and "
        "destination, hotel options and nightly rates, local transit passes, "
        "or current events during the trip. "
        "Example call: query='average round-trip flight price Boston to Tokyo "
        "in June 2026'."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": (
                    "A specific, well-phrased natural-language search query. "
                    "Be specific (include cities, dates, and what you want) for "
                    "the best results."
                ),
            },
        },
        "required": ["query"],
    },
}

_BUDGET_SCHEMA: dict[str, Any] = {
    "name": "calculate_budget",
    "description": (
        "Add up a list of trip costs and compare the total against the "
        "traveler's budget. ALWAYS call this before writing the final "
        "itinerary, after you have gathered rough costs for flights, lodging, "
        "food, and activities, to confirm the plan is affordable. "
        "Example call: items=[{'name':'Flights','cost':650}, "
        "{'name':'Hotel','cost':480}], total_budget=2000."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "description": "The list of cost line-items to sum.",
                # Note the nested schema: each array element is itself an object
                # with a name and a cost. Gemini supports this nesting.
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "What this cost is for, e.g. 'Flights'.",
                        },
                        "cost": {
                            "type": "number",
                            "description": "The amount for this item, e.g. 650.",
                        },
                    },
                    "required": ["name", "cost"],
                },
            },
            "total_budget": {
                "type": "number",
                "description": "The traveler's total budget to compare against.",
            },
        },
        "required": ["items", "total_budget"],
    },
}


# A list of all schemas. The agent passes this to Gemini when creating the model.
_ALL_SCHEMAS: list[dict[str, Any]] = [
    _WEATHER_SCHEMA,
    _ATTRACTIONS_SCHEMA,
    _RESTAURANTS_SCHEMA,
    _WEB_SEARCH_SCHEMA,
    _BUDGET_SCHEMA,
]

# Gemini wants the schemas wrapped in a "tool" object under the key
# "function_declarations". This is the exact value we pass to
# genai.GenerativeModel(tools=GEMINI_TOOLS).
GEMINI_TOOLS: list[dict[str, Any]] = [{"function_declarations": _ALL_SCHEMAS}]


# ===========================================================================
# PART 2: NAME -> REAL PYTHON FUNCTION
# ===========================================================================
# When Gemini says "call get_weather_forecast", the agent loop looks the name
# up in this dict and runs the matching function. The names here MUST match the
# "name" fields in the schemas above exactly.
# ---------------------------------------------------------------------------

TOOL_FUNCTIONS: dict[str, Callable[..., str]] = {
    "get_weather_forecast": get_weather_forecast,
    "search_attractions": search_attractions,
    "search_restaurants": search_restaurants,
    "web_search": web_search,
    "calculate_budget": calculate_budget,
}


def get_tool_function(name: str) -> Callable[..., str] | None:
    """Look up a tool's Python function by name.

    Returns None if the model hallucinated a tool name we do not have — the
    agent loop checks for this and feeds a helpful error back to the model.
    """
    return TOOL_FUNCTIONS.get(name)
