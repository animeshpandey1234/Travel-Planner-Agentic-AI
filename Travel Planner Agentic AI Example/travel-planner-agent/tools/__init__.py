"""
tools/ — the agent's "hands": functions it can ask us to run.

This file makes `tools` a Python package. We re-export the registry's key
objects so the agent can simply write:

    from tools import GEMINI_TOOLS, get_tool_function

Each individual tool lives in its own module (weather.py, attractions.py, …)
to keep things tidy and easy to study one at a time. registry.py ties them all
together with their Gemini schemas.
"""

from tools.registry import (  # noqa: F401  (re-exported for convenience)
    GEMINI_TOOLS,
    TOOL_FUNCTIONS,
    get_tool_function,
)
