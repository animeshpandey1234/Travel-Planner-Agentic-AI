"""
config.py — One place for every setting in the project
========================================================

WHY THIS FILE EXISTS
--------------------
A common beginner mistake is to scatter "magic values" (model names,
temperatures, retry limits, API URLs) across many files. Six months later you
want to change the model and you have to hunt through the whole codebase.

The fix is boring but powerful: put every knob in ONE module and import it
everywhere. When you want to experiment ("what if temperature were higher?",
"what if the agent could take 30 steps instead of 15?") you change it here and
nowhere else.

Nothing in this file does real work. It only declares constants and reads
environment variables. Think of it as the project's control panel.
"""

import os

# python-dotenv reads a file called ".env" in the project root and copies any
# KEY=value lines into the process environment. After this call, os.environ
# behaves as if you had exported those variables in your shell.
from dotenv import load_dotenv

# load_dotenv() is safe to call even if .env does not exist — it just does
# nothing. That is exactly what we want: the project must still run with no
# keys (the tools fall back to mock data).
load_dotenv()


# ============================================================================
# 1. API KEYS  (read from the environment, never hard-coded)
# ============================================================================
# We read keys here ONCE and expose them as constants. Tools import these
# instead of calling os.environ themselves, so there is a single source of
# truth. A value of None means "no key provided" -> the tool uses mock data.

GEMINI_API_KEY: str | None = os.environ.get("GEMINI_API_KEY")
OPENWEATHER_API_KEY: str | None = os.environ.get("OPENWEATHER_API_KEY")
TAVILY_API_KEY: str | None = os.environ.get("TAVILY_API_KEY")


def _looks_like_real_key(value: str | None) -> bool:
    """Return True only if `value` looks like a real key the user filled in.

    The .env.example ships with placeholder text such as
    "your_gemini_api_key_here". If the user copied the example but forgot to
    paste a real key, we must NOT treat the placeholder as a valid key.
    """
    if not value:
        return False
    # Every placeholder in .env.example ends with "_here", so we reject those.
    return not value.strip().endswith("_here")


# Convenience booleans the rest of the code can read to decide mock vs. real.
HAS_GEMINI_KEY: bool = _looks_like_real_key(GEMINI_API_KEY)
HAS_OPENWEATHER_KEY: bool = _looks_like_real_key(OPENWEATHER_API_KEY)
HAS_TAVILY_KEY: bool = _looks_like_real_key(TAVILY_API_KEY)


# ============================================================================
# 2. LLM / MODEL SETTINGS
# ============================================================================

# Which Gemini model to use. "gemini-2.0-flash" is fast, cheap, and supports
# function calling — ideal for a learning project. You could swap in
# "gemini-2.5-pro" for higher quality at higher cost/latency.
MODEL_NAME: str = "gemini-2.0-flash"

# Temperature controls randomness. 0.0 = very deterministic/focused,
# 1.0 = more creative/varied. For an agent that must call tools reliably and
# follow instructions, a low-ish value keeps it on track while still letting
# it write a pleasant itinerary.
TEMPERATURE: float = 0.4

# A hard cap on how long any single model response can be (in tokens).
# Prevents a runaway response and keeps costs predictable.
MAX_OUTPUT_TOKENS: int = 4096


# ============================================================================
# 3. AGENT LOOP SETTINGS
# ============================================================================

# THE most important safety setting in any agent. The agent runs in a loop:
# think -> maybe call a tool -> read result -> think again. Without a cap, a
# confused model could loop forever (and burn money/time). MAX_ITERATIONS is
# the emergency brake: after this many turns we stop and ask the model to wrap
# up with whatever it has. 15 is comfortable for planning a multi-day trip.
MAX_ITERATIONS: int = 15

# How many days of weather forecast to fetch by default when the model does
# not specify. OpenWeather's free 5-day forecast caps around 5 days.
DEFAULT_FORECAST_DAYS: int = 5


# ============================================================================
# 4. EXTERNAL API ENDPOINTS
# ============================================================================
# Keeping URLs here (not buried in the tool files) means you can see every
# external service this project talks to at a glance.

# OpenWeather "5 day / 3 hour" forecast endpoint (works on the free plan).
OPENWEATHER_FORECAST_URL: str = "https://api.openweathermap.org/data/2.5/forecast"

# Tavily search endpoint. Tavily is a search API built for LLMs: you POST a
# query and it returns clean, summarized results instead of raw HTML.
TAVILY_SEARCH_URL: str = "https://api.tavily.com/search"

# A network timeout (in seconds) for every outbound HTTP request. Without this
# a hung server could freeze the whole agent.
REQUEST_TIMEOUT_SECONDS: int = 15


# ============================================================================
# 5. DISPLAY / UX SETTINGS
# ============================================================================

# The name we print in banners and logs. Purely cosmetic.
APP_NAME: str = "Travel Planner AI Agent"

# When True, the agent prints lots of detail about every step (what it is
# thinking, which tool it calls, what came back). This is the whole point of a
# *learning* project, so we default to True. Set False for a quieter demo.
VERBOSE: bool = True
