"""
tools/weather.py — The get_weather_forecast tool
=================================================

WHAT A "TOOL" IS
----------------
A tool is just a normal Python function that the LLM is allowed to ask us to
run. The model never runs code itself — it outputs "please call
get_weather_forecast with city=Tokyo, days=5", our agent loop runs THIS
function, and we hand the result back to the model.

Every tool file in this project follows the same teaching pattern:
  1. A MOCK version that returns realistic fake data (so the project works with
     zero API keys and you can study the agent loop immediately).
  2. A REAL version that calls the live API (used automatically when a key is
     present). The real code is fully written and commented so you can see
     exactly how a production call would look.
  3. A small public function the registry calls, which picks mock vs. real.

All tools return a STRING. Why a string and not a dict? Because the result is
going back into a text conversation with the LLM. A clean, human-readable
string is the easiest thing for the model to read and reason about.
"""

from __future__ import annotations

import requests  # only actually used by the real API path

import config


# ===========================================================================
# MOCK IMPLEMENTATION
# ===========================================================================
def _mock_weather_forecast(city: str, days: int) -> str:
    """Return believable fake weather so the agent can run without API keys.

    We vary the text a little by day so the output does not look obviously
    copy-pasted, but it is entirely synthetic. The comment below marks where
    real data would replace this.
    """
    # A tiny rotating set of conditions to make the mock feel realistic.
    sample_conditions = [
        ("Sunny", 24, 15),
        ("Partly cloudy", 22, 14),
        ("Light rain", 18, 12),
        ("Clear", 26, 16),
        ("Cloudy", 20, 13),
    ]

    lines = [f"Weather forecast for {city} (MOCK DATA — no API key set):"]
    for day_index in range(min(days, len(sample_conditions))):
        condition, high_c, low_c = sample_conditions[day_index]
        lines.append(
            f"  Day {day_index + 1}: {condition}, "
            f"high {high_c}°C / low {low_c}°C."
        )
    lines.append(
        "Note: This is simulated data. Set OPENWEATHER_API_KEY in .env for real "
        "forecasts."
    )
    return "\n".join(lines)


# ===========================================================================
# REAL API IMPLEMENTATION
# ===========================================================================
def _real_weather_forecast(city: str, days: int) -> str:
    """Call OpenWeather's free 5-day/3-hour forecast API and summarize it.

    This function only runs when config.HAS_OPENWEATHER_KEY is True. It shows a
    complete, realistic example of: building a request, handling HTTP errors,
    and condensing a noisy API response into a tidy string for the LLM.
    """
    # OpenWeather returns forecasts in 3-hour steps. To get a per-DAY summary we
    # fetch the list and pick out roughly midday entries. The API wants these
    # query parameters; `units=metric` gives Celsius.
    params = {
        "q": city,
        "appid": config.OPENWEATHER_API_KEY,
        "units": "metric",
        # 8 entries = 24 hours (3h * 8). We request enough to cover `days`.
        "cnt": min(days, 5) * 8,
    }

    # requests.get can raise (e.g., no network). The caller wraps this in a
    # try/except, but we also check the HTTP status explicitly for clarity.
    response = requests.get(
        config.OPENWEATHER_FORECAST_URL,
        params=params,
        timeout=config.REQUEST_TIMEOUT_SECONDS,
    )

    # raise_for_status() turns a 401/404/500 into a Python exception so the
    # agent loop's error handling can pass a clear message back to the model.
    response.raise_for_status()
    data = response.json()

    # The interesting bits live under data["list"]; each item has a timestamp
    # string like "2026-06-06 12:00:00". We grab one reading per day near noon.
    daily: dict[str, dict] = {}
    for entry in data.get("list", []):
        date_str, time_str = entry["dt_txt"].split(" ")
        # Keep the reading closest to midday for each unique date.
        if date_str not in daily or time_str == "12:00:00":
            daily[date_str] = entry

    lines = [f"Weather forecast for {city} (live OpenWeather data):"]
    for day_index, (date_str, entry) in enumerate(list(daily.items())[:days], 1):
        condition = entry["weather"][0]["description"].capitalize()
        temp = round(entry["main"]["temp"])
        feels = round(entry["main"]["feels_like"])
        lines.append(
            f"  Day {day_index} ({date_str}): {condition}, "
            f"{temp}°C (feels like {feels}°C)."
        )
    return "\n".join(lines)


# ===========================================================================
# PUBLIC TOOL FUNCTION  (this is what the registry registers)
# ===========================================================================
def get_weather_forecast(city: str, days: int = config.DEFAULT_FORECAST_DAYS) -> str:
    """Get a day-by-day weather forecast for a city.

    The agent loop calls this. It decides mock vs. real based on whether an API
    key is configured, so the LLM does not need to know or care which one ran.

    Args:
        city: City name, e.g. "Tokyo" or "Paris".
        days: How many days of forecast to return (free API supports up to 5).

    Returns:
        A human-readable multi-line string describing the forecast.
    """
    # Defensive defaulting: the model might send days=None or 0.
    if not days or days < 1:
        days = config.DEFAULT_FORECAST_DAYS

    if config.HAS_OPENWEATHER_KEY:
        return _real_weather_forecast(city, days)
    return _mock_weather_forecast(city, days)
