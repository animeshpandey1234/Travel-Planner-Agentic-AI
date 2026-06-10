# 🗺️ Travel Planner AI Agent

A **from-scratch, tool-using AI agent** built to teach you how agentic AI
actually works under the hood. You give it a trip (where from, where to, dates,
budget, interests) in the terminal; it researches using several tools and prints
a day-by-day itinerary in Markdown.

The whole point: **no agent frameworks.** No LangChain, no LangGraph, no CrewAI.
The agent loop is written by hand in plain Python so you can see every moving
part — how function calling works, how the loop is structured, how tool results
flow back into the conversation.

> **Beginner-friendly:** every file is heavily commented like a tutorial. Read
> the code top-to-bottom and you'll learn how agents are built.

---

## What this project teaches

By reading and running this code you will understand:

- ✅ How **function calling** works with the Google Gemini SDK
- ✅ How the **agent loop** is structured (think → act → observe → repeat)
- ✅ How **tool schemas** are defined and passed to the LLM
- ✅ How **tool results flow back** into the conversation history
- ✅ How to **handle errors** gracefully (pass them back to the LLM, don't crash)
- ✅ How to **organize an agent project** so it stays maintainable
- ✅ The role of the **system prompt** in shaping agent behavior

---

## Architecture

```
                 ┌──────────────────────────────────────────────┐
                 │                  main.py                       │
                 │  Greets user, collects trip details via CLI,   │
                 │  builds a request, prints the final itinerary  │
                 └───────────────────────┬──────────────────────┘
                                         │  user_request (text)
                                         ▼
                 ┌──────────────────────────────────────────────┐
                 │                  agent.py                      │
                 │           THE MANUAL AGENT LOOP                │
                 │                                                │
                 │   history = [ user request ]                   │
                 │   repeat up to MAX_ITERATIONS:                 │
                 │     1. send history → Gemini                   │
                 │     2. reply has tool calls? ──► run tools     │
                 │            └─ append results to history        │
                 │     3. reply is final text? ──► return it      │
                 └───────┬───────────────────────────┬──────────┘
                         │ schemas (tells)           │ runs functions
                         ▼                            ▼
            ┌────────────────────────┐   ┌───────────────────────────┐
            │   prompts/             │   │   tools/registry.py        │
            │   system_prompt.py     │   │  name → function + schema  │
            │  (agent's identity)    │   └───────────┬───────────────┘
            └────────────────────────┘               │
                                                      ▼
                       ┌──────────────────────────────────────────────┐
                       │  tools/  (the agent's "hands")                 │
                       │  weather · attractions · restaurants ·         │
                       │  web_search · budget                           │
                       │  (each: MOCK version + REAL API version)       │
                       └──────────────────────────────────────────────┘

        config.py  → every setting (model, temperature, max_iterations, URLs)
        utils/     → logger.py (pretty colored output) · formatter.py (Markdown)
```

### The agent loop, in one picture

```
  ┌─────────────┐   send history    ┌─────────────┐
  │             │ ────────────────► │             │
  │  Your loop  │                   │   Gemini    │
  │  (agent.py) │ ◄──────────────── │   (LLM)     │
  └─────┬───────┘   reply           └─────────────┘
        │
        │ reply = function call?  ──yes──►  run the Python tool,
        │                                   append result to history,
        │                                   loop again
        │
        └ reply = final text?     ──yes──►  print itinerary, STOP
```

---

## Setup

### 1. Prerequisites
- Python **3.10 or newer** (we use modern type hints like `str | None`).

### 2. Install dependencies

```bash
# (recommended) create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# install the four dependencies
pip install -r requirements.txt
```

### 3. Add your API keys

```bash
cp .env.example .env
# then open .env in an editor and paste your keys
```

You can run the project **with zero keys** — the tools fall back to realistic
mock data, which is perfect for studying the agent loop. The **only** key needed
to talk to the actual model is `GEMINI_API_KEY`.

### How to get the (free) API keys

| Service | What it powers | Where to get a free key |
|---|---|---|
| **Google Gemini** | The LLM / brain (required) | https://aistudio.google.com/app/apikey — sign in, click *Create API key*. Free. |
| **OpenWeather** | `get_weather_forecast` | https://home.openweathermap.org/api_keys — free tier. *New keys can take ~1 hour to activate.* |
| **Tavily** | `search_attractions`, `search_restaurants`, `web_search` | https://app.tavily.com/ — free tier gives 1,000 searches/month. |

### 4. Run it

```bash
python main.py
```

---

## Example terminal session

```
╭────────────────────────────────────────────────────────────╮
│ Travel Planner AI Agent                                     │
│ A from-scratch, tool-using AI agent (no agent frameworks).  │
╰────────────────────────────────────────────────────────────╯
ℹ  Some API keys are missing, so those tools will return realistic
   MOCK data. That's fine for learning! Add keys to .env for live data.

──────────────────────── Tell me about your trip ───────────────────────
? Which city are you travelling FROM (default: Boston): Boston
? Where do you want to go (default: Tokyo): Kyoto
? What are your travel dates (default: June 10-14, 2026): Oct 3-6, 2026
? What is your total budget (with currency) (default: $2500 USD): $2200 USD
? What are you interested in (comma-separated): temples, food, gardens

──────────────────────────── Planning your trip ────────────────────────
──────────────────────────── Iteration 1/15 ────────────────────────────
🧠 Thinking: I'll start by checking the weather in Kyoto for the trip dates.
🔧 Calling tool get_weather_forecast with {"city": "Kyoto", "days": 4}
╭─ ✅ get_weather_forecast returned ──────────────────────────────────────╮
│ Weather forecast for Kyoto (MOCK DATA — no API key set):                 │
│   Day 1: Sunny, high 24°C / low 15°C.                                    │
│   Day 2: Partly cloudy, high 22°C / low 14°C.                            │
│   Day 3: Light rain, high 18°C / low 12°C.                               │
│   Day 4: Clear, high 26°C / low 16°C.                                    │
╰─────────────────────────────────────────────────────────────────────────╯
──────────────────────────── Iteration 2/15 ────────────────────────────
🔧 Calling tool search_attractions with {"city": "Kyoto", "interests": "temples, gardens"}
╭─ ✅ search_attractions returned ────────────────────────────────────────╮
│ Web search results for "top tourist attractions ... in Kyoto ..."       │
│   1. Result 1: A relevant page about ... temples, gardens ...            │
│   ...                                                                    │
╰─────────────────────────────────────────────────────────────────────────╯
──────────────────────────── Iteration 3/15 ────────────────────────────
🔧 Calling tool search_restaurants with {"city": "Kyoto", "cuisine": "local Japanese"}
   ...
──────────────────────────── Iteration 4/15 ────────────────────────────
🔧 Calling tool web_search with {"query": "round-trip flight price Boston to Kyoto October 2026"}
   ...
──────────────────────────── Iteration 5/15 ────────────────────────────
🔧 Calling tool calculate_budget with {"items": [...], "total_budget": 2200}
╭─ ✅ calculate_budget returned ──────────────────────────────────────────╮
│ Budget breakdown:                                                       │
│   - Flights: 1,150.00                                                    │
│   - Hotel (3 nights): 360.00                                            │
│   - Food: 240.00                                                         │
│   - Activities: 160.00                                                   │
│ TOTAL: 1,910.00                                                          │
│ BUDGET: 2,200.00                                                         │
│ STATUS: UNDER budget by 290.00 ✅                                        │
╰─────────────────────────────────────────────────────────────────────────╯
──────────────────────────── Iteration 6/15 ────────────────────────────
✔  Agent finished: produced the final itinerary.
──────────────────────────────────── Done ──────────────────────────────
╭─ 🗺  Your Travel Itinerary ─────────────────────────────────────────────╮
│                                                                         │
│  Trip to Kyoto                                                          │
│  A relaxed 4-day temple-and-food trip. Mostly sunny with one rainy day  │
│  (great for indoor sights). Estimated total ~$1,910 — under your        │
│  $2,200 budget.                                                         │
│                                                                         │
│  Quick Facts                                                            │
│   • Dates: Oct 3-6, 2026 · Interests: temples, food, gardens            │
│   • Estimated total: $1,910 (under budget by ~$290)                     │
│                                                                         │
│  Budget Breakdown                                                       │
│   • Flights: $1,150 · Hotel: $360 · Food: $240 · Activities: $160       │
│                                                                         │
│  Day-by-Day Plan                                                        │
│   Day 1 — Eastern Kyoto temples ...                                     │
│   Day 2 — Arashiyama & gardens ...                                      │
│   Day 3 — Rainy day: museums & covered markets ...                      │
│   Day 4 — Southern shrines & departure ...                              │
│                                                                         │
│  Tips                                                                   │
│   • Buy a day bus pass; book popular temples' tea ceremonies ahead ...  │
│                                                                         │
╰─────────────────────────────────────────────────────────────────────────╯
```

*(With real API keys, the mock lines are replaced by live weather and web
results — the agent loop is identical either way.)*

---

## File-by-file explanation

| File | What it does | Why it matters |
|---|---|---|
| **`main.py`** | Entry point. Collects trip details from the terminal, builds the request, runs the agent, prints the result. | Keeps human-interaction separate from agent logic. |
| **`agent.py`** | ⭐ **The core.** The hand-written agent loop: send history → get reply → run tools or finish. | This is *the* file to study to understand agents. |
| **`config.py`** | Every setting in one place: model name, temperature, `MAX_ITERATIONS`, API URLs, keys. | One control panel; no magic numbers scattered around. |
| **`prompts/system_prompt.py`** | The agent's identity, rules, ReAct reasoning guidance, and output format — as a commented string. | The prompt shapes behavior more than the code does. |
| **`tools/registry.py`** | Maps tool names → Python functions, and holds the Gemini **schemas**. | The bridge between "what we tell the model" and "what we run". |
| **`tools/weather.py`** | `get_weather_forecast` (OpenWeather). Mock + real versions. | Shows a tool that calls a real REST API. |
| **`tools/attractions.py`** | `search_attractions` (Tavily web search). | Shows turning structured args into a good query. |
| **`tools/restaurants.py`** | `search_restaurants` (Tavily). | Same pattern, reusing shared search helper. |
| **`tools/web_search.py`** | `web_search` (Tavily) + the shared `tavily_search()` helper. | Demonstrates DRY: write the API call once, reuse it. |
| **`tools/budget.py`** | `calculate_budget` — pure Python math, no API. | Shows offloading exact arithmetic to real code. |
| **`utils/logger.py`** | Pretty colored terminal output via `rich`. | Lets you *see* each step of the loop. |
| **`utils/formatter.py`** | Renders the final Markdown itinerary in a panel. | Turns raw Markdown into a polished result. |
| **`requirements.txt`** | The 4 dependencies. | Proof you don't need a giant framework. |
| **`.env.example`** | Template for API keys. | Copy to `.env` and fill in. |
| **`.gitignore`** | Keeps `.env` and Python junk out of Git. | Protects your secret keys. |

---

## How the agent loop works (step by step)

This is the flow inside `agent.py`'s `run()` method:

1. **Seed the conversation.** We start `history` with one entry: the user's
   trip request (role `"user"`).

2. **Enter a bounded loop** (`for iteration in range(1, MAX_ITERATIONS+1)`).
   The cap guarantees the program always terminates.

3. **Call the model.** We send the *entire* `history` to Gemini, along with the
   tool schemas (registered once when the model is created). Gemini replies with
   one "turn" made of "parts".

4. **Record the reply.** We append Gemini's turn to `history` verbatim — this is
   what lets the model remember its own previous tool calls.

5. **Inspect the parts.** A part is either **text** (reasoning / final answer) or
   a **function call** (a request to run a tool, with arguments).

6. **Branch:**
   - **No function calls?** The text is the *final itinerary*. Print it and
     return. ✅ Done.
   - **Function calls present?** For each one: look up the real Python function
     in the registry, run it (converting Gemini's proto args to plain Python),
     and append the result back into `history` as a `function_response`.

7. **Repeat.** On the next iteration the model sees the tool results in `history`
   and reasons about what to do next.

8. **Safety net.** If we hit `MAX_ITERATIONS` without a final answer, we send one
   last "stop researching, write the plan now" nudge so the user always gets an
   itinerary.

**Error handling philosophy:** when a tool throws (bad args, network error) or
the model hallucinates a non-existent tool, we *catch* it and feed a clear error
message back to the model as the tool's "result." The agent reads the error and
adapts — it never crashes the program. This is one of the most important habits
in agent building.

---

## Mock mode vs. real mode

Each tool has **two** implementations:

- **Mock** — returns realistic fake data instantly, no key needed. Marked
  clearly in the output (`MOCK DATA — no API key set`).
- **Real** — calls the live API (OpenWeather / Tavily). Fully written and
  commented so you can read exactly how a production call looks.

A tool automatically picks *real* if its key is present in `.env`, otherwise
*mock*. The agent loop is **identical** in both modes — which is exactly the
point: you can learn the mechanics first, then plug in live data.

---

## Known limitations & ideas to improve

This is a teaching codebase, so it favors clarity over completeness. Things you
could add as exercises:

- **No persistent memory.** Each run starts fresh. *Try:* save itineraries to a
  file, or let the user refine the plan in a follow-up turn.
- **No streaming.** We wait for each full model reply. *Try:* stream tokens for a
  more live feel.
- **Single-shot tools.** Tools don't paginate or deep-search. *Try:* add
  `search_depth="advanced"` for Tavily, or multi-page results.
- **No automatic retries/back-off** on transient API errors. *Try:* wrap API
  calls with a small retry loop.
- **No tests.** *Try:* unit-test `calculate_budget` and the proto→python
  conversion with mock inputs.
- **Mock data is generic.** *Try:* make mocks vary by city for nicer demos.
- **No cost/token tracking.** *Try:* print token usage from the API response.
- **Trusting tool args.** The model could send odd arguments. *Try:* add
  validation per tool.

---

## How to run this project (quick reference)

```bash
# 1. Install dependencies (ideally in a virtualenv)
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Set up keys (optional — runs in mock mode without them,
#    but GEMINI_API_KEY is required to call the model)
cp .env.example .env        # then edit .env and paste your keys

# 3. Run
python main.py
```

Happy planning — and happy learning! 🧳
