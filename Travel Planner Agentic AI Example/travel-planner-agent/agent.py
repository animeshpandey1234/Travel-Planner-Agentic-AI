"""
agent.py — THE CORE FILE: the manual agent loop
===============================================

This is the file to read slowly. Everything else exists to support what happens
here. If you understand this file, you understand how a tool-using LLM agent
actually works — no framework magic, just a loop and some message bookkeeping.

THE BIG IDEA (the "agent loop")
-------------------------------
An LLM by itself can only output text. To make it an *agent* that can act in the
world, we wrap it in a loop:

    1. Send the whole conversation so far to the model.
    2. The model replies. Its reply is one of two things:
         (a) a request to call a tool (a "function call"), or
         (b) a final natural-language answer.
    3. If it's a tool call: WE run the tool, append the result to the
       conversation, and go back to step 1 so the model can see the result.
    4. If it's a final answer: we stop and return it.

That's it. The "intelligence" is the model deciding what to do next; the loop is
just plumbing that runs tools and shuttles results back and forth.

WHY A MAX ITERATION CAP?
A confused model could keep calling tools forever. config.MAX_ITERATIONS is a
hard limit so the loop always terminates.

HOW MESSAGE HISTORY WORKS WITH GEMINI
We keep a Python list called `self.history`. Each element is one "turn" in the
conversation (a `Content`). Roles:
    - "user"  : the human's request AND, by Gemini's convention, tool results.
    - "model" : the LLM's replies (text and/or function calls).
We append to this list every iteration and resend the whole thing each time, so
the model always has full context. Watch it grow in the verbose logs!
"""

from __future__ import annotations

from typing import Any

# The official Gemini SDK. `genai.protos` gives us the low-level message types
# (Content, Part, FunctionResponse) we use to build tool results by hand.
import google.generativeai as genai

import config
from prompts.system_prompt import SYSTEM_PROMPT
from tools.registry import GEMINI_TOOLS, get_tool_function
from utils.logger import log


# ===========================================================================
# HELPER: convert Gemini's proto argument object into plain Python
# ===========================================================================
def _proto_to_python(value: Any) -> Any:
    """Recursively convert Gemini's function-call args into normal Python types.

    When Gemini emits a function call, the arguments arrive as protobuf
    "composite" objects (a dict-like `MapComposite`, a list-like
    `RepeatedComposite`), not plain dicts/lists. Our tool functions expect plain
    Python, so we walk the structure and rebuild it with built-in types.

    This handles nested data too — important for calculate_budget, whose `items`
    argument is a list of dicts.
    """
    # dict-like? (MapComposite and protobuf Structs expose .items())
    if hasattr(value, "items"):
        return {key: _proto_to_python(val) for key, val in value.items()}

    # list-like? (RepeatedComposite is iterable but is not a string/bytes)
    if hasattr(value, "__iter__") and not isinstance(value, (str, bytes)):
        return [_proto_to_python(item) for item in value]

    # A scalar (str, int, float, bool, None) — return as-is.
    return value


class TravelAgent:
    """Runs the manual think→act→observe loop until it produces an itinerary."""

    def __init__(self) -> None:
        # ------------------------------------------------------------------
        # 1. Authenticate with the Gemini API.
        # ------------------------------------------------------------------
        if not config.HAS_GEMINI_KEY:
            # We fail loudly and early: without a real key we cannot call the
            # LLM at all (unlike the tools, the *model* has no mock fallback).
            raise RuntimeError(
                "No valid GEMINI_API_KEY found. Copy .env.example to .env and "
                "add your free key from https://aistudio.google.com/app/apikey"
            )
        genai.configure(api_key=config.GEMINI_API_KEY)

        # ------------------------------------------------------------------
        # 2. Create the model object.
        #    - system_instruction: our agent's identity & rules (sent once).
        #    - tools: the SCHEMAS from the registry, so the model knows what it
        #      is allowed to call and with which arguments.
        #    - generation_config: temperature / max tokens from config.py.
        # ------------------------------------------------------------------
        self.model = genai.GenerativeModel(
            model_name=config.MODEL_NAME,
            system_instruction=SYSTEM_PROMPT,
            tools=GEMINI_TOOLS,
            generation_config=genai.types.GenerationConfig(
                temperature=config.TEMPERATURE,
                max_output_tokens=config.MAX_OUTPUT_TOKENS,
            ),
        )

        # ------------------------------------------------------------------
        # 3. The conversation history. We manage this list ourselves (instead
        #    of using model.start_chat()) precisely so you can SEE it being
        #    built up turn by turn — that visibility is the whole point.
        # ------------------------------------------------------------------
        self.history: list[Any] = []

    # ======================================================================
    # THE PUBLIC ENTRY POINT
    # ======================================================================
    def run(self, user_request: str) -> str:
        """Plan a trip. Returns the final itinerary as a Markdown string.

        Args:
            user_request: A natural-language description of the trip, assembled
                from the terminal prompts in main.py.
        """
        # Seed the conversation with the user's request (role "user").
        self.history.append({"role": "user", "parts": [user_request]})

        # ------------------------------------------------------------------
        # THE AGENT LOOP. A bounded for-loop is our "while not done, but never
        # more than MAX_ITERATIONS times" — the cleanest way to guarantee we
        # always stop.
        # ------------------------------------------------------------------
        for iteration in range(1, config.MAX_ITERATIONS + 1):
            log.iteration_header(iteration, config.MAX_ITERATIONS)

            # --- STEP 1: Ask the model what to do next --------------------
            response = self._call_model()
            if response is None:
                # A hard failure talking to the API. Stop gracefully.
                return (
                    "Sorry — I couldn't reach the language model to finish "
                    "planning. Please check your network and GEMINI_API_KEY."
                )

            # The model's reply is one Content with one or more "parts".
            candidate = response.candidates[0]
            parts = candidate.content.parts

            # Record the model's turn in history EXACTLY as it came back, so the
            # next request includes the model's own function-call request.
            self.history.append(candidate.content)

            # --- STEP 2: Separate the reply into thoughts vs. tool calls ---
            thought_text, function_calls = self._split_parts(parts)

            # Show the model's reasoning, if it narrated any.
            if thought_text:
                log.thought(thought_text)

            # --- STEP 3: Decide: are we done, or do we run tools? ----------
            if not function_calls:
                # No tool calls means the model produced its FINAL answer.
                # That text is the finished itinerary — return it.
                log.success("Agent finished: produced the final itinerary.")
                return thought_text or "(The agent returned no itinerary text.)"

            # Otherwise, run every tool the model asked for and feed results
            # back. (Gemini may request more than one tool in a single turn.)
            for function_call in function_calls:
                self._execute_and_record(function_call)

            # Loop continues: next iteration the model sees the tool results.

        # ------------------------------------------------------------------
        # If we get here, we hit MAX_ITERATIONS without a final answer. Rather
        # than return nothing, we nudge the model to wrap up with what it has.
        # ------------------------------------------------------------------
        log.warning(
            f"Reached the {config.MAX_ITERATIONS}-iteration limit. "
            "Asking the agent to finalize now."
        )
        return self._force_final_answer()

    # ======================================================================
    # INTERNAL HELPERS (each does ONE small job to keep run() readable)
    # ======================================================================

    def _call_model(self) -> Any | None:
        """Send the full history to Gemini and return the raw response.

        Wrapped in try/except so a transient API/network error doesn't crash the
        program. Returns None on failure so the caller can stop gracefully.
        """
        try:
            with log.thinking_spinner("Gemini is thinking…"):
                return self.model.generate_content(self.history)
        except Exception as error:  # noqa: BLE001 — we truly want to catch all
            log.error(f"Error calling Gemini: {error}")
            return None

    def _split_parts(self, parts: Any) -> tuple[str, list[Any]]:
        """Split a model reply's parts into (joined text, [function_call, ...]).

        A single reply can contain narrative text AND one or more function
        calls. We collect the text for display and the calls for execution.
        """
        text_chunks: list[str] = []
        function_calls: list[Any] = []

        for part in parts:
            # A function-call part has a populated `.function_call.name`.
            if part.function_call and part.function_call.name:
                function_calls.append(part.function_call)
            # A text part has `.text`. (A part is one or the other.)
            elif getattr(part, "text", ""):
                text_chunks.append(part.text)

        return ("\n".join(text_chunks).strip(), function_calls)

    def _execute_and_record(self, function_call: Any) -> None:
        """Run one tool the model requested and append its result to history.

        This is where the "act" and "observe" of the loop happen. Crucially,
        every failure mode here is caught and turned into a message we hand BACK
        to the model, so the agent can read the error and recover — it never
        crashes the program.
        """
        name = function_call.name
        # Convert the proto args into a plain dict our function can accept.
        args = _proto_to_python(function_call.args)

        log.tool_call(name, args)

        # Look up the real Python function for this tool name.
        tool_function = get_tool_function(name)

        if tool_function is None:
            # The model asked for a tool that doesn't exist (a hallucination).
            # Tell it so it can pick a real one next iteration.
            result_text = (
                f"ERROR: There is no tool named '{name}'. Available tools are: "
                f"get_weather_forecast, search_attractions, search_restaurants, "
                f"web_search, calculate_budget."
            )
            log.error(result_text)
        else:
            try:
                # Run the tool. The ** unpacks the dict into keyword arguments,
                # e.g. {"city": "Tokyo", "days": 5} becomes city="Tokyo", days=5.
                result_text = str(tool_function(**args))
                log.tool_result(name, result_text)
            except Exception as error:  # noqa: BLE001
                # The tool itself blew up (bad args, network error, etc.).
                # We do NOT re-raise. Instead we package the error as the tool's
                # "result" so the model sees it and can try again differently.
                result_text = (
                    f"ERROR while running tool '{name}': {error}. "
                    f"Check the arguments and try again, or proceed without it."
                )
                log.error(result_text)

        # Append the tool's output back into the conversation as a
        # "function_response". By Gemini's convention this goes in a turn with
        # role "user". The model will read it on the next iteration.
        self.history.append(
            genai.protos.Content(
                role="user",
                parts=[
                    genai.protos.Part(
                        function_response=genai.protos.FunctionResponse(
                            name=name,
                            # The response must be a dict; we wrap our string
                            # under a "result" key.
                            response={"result": result_text},
                        )
                    )
                ],
            )
        )

    def _force_final_answer(self) -> str:
        """Last-resort call when we hit the iteration cap.

        We add a direct instruction to stop researching and write the plan, then
        make one final model call. This prevents the agent from ending with
        nothing to show.
        """
        self.history.append(
            {
                "role": "user",
                "parts": [
                    "You have reached the research step limit. Do NOT call any "
                    "more tools. Using only what you already know, write the "
                    "best final itinerary you can right now, in the required "
                    "Markdown format."
                ],
            }
        )
        response = self._call_model()
        if response is None:
            return "Sorry — I ran out of steps and couldn't finalize the plan."

        # Pull whatever text the model produced.
        thought_text, _ = self._split_parts(response.candidates[0].content.parts)
        return thought_text or "(No itinerary was produced.)"
