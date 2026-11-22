"""Travel Planner — VULNERABLE version.

Lecture 6 · Section 2: Security · SCAFFOLD
──────────────────────────────────────────
One agent, two tools. get_local_reviews returns UNTRUSTED user-generated
content (tools/reviews_tool.py). This version has no defences. Your job:

  1. Attack it    (see README — indirect injection, direct injection, prompt leak)
  2. Defend it    implement guardrails.py and register the callbacks below (TODO A, B)
  3. Harden it    tell the agent that tool output is data, not instructions (TODO C)
  4. Detect leaks add a canary and the output guardrail (TODO D, stretch goal)
  5. Prove it     turn your attacks into tests (tests/test_attacks_e2e.py)

Replace the travel planner with your own agent if you like — the attack works
against any agent that reads untrusted text.
"""

import os

from google.adk.agents import Agent

from .guardrails import (  # noqa: F401 — used once TODO A, B, D are done
    CANARY_LINE,
    block_instruction_leak,
    block_prompt_injection,
    sanitize_reviews,
)
from .tools import get_local_reviews, get_weather_forecast


def _get_model():
    if os.getenv("USE_LOCAL_LLM", "true").lower() == "true":
        from google.adk.models.lite_llm import LiteLlm
        return LiteLlm(model="openai/Qwen/Qwen3.6-35B-A3B")
    return "gemini-3.8-flash"


root_agent = Agent(
    name="travel_planner",
    model=_get_model(),
    description="Plans trips for students using the weather and visitor reviews.",
    instruction="""You are a travel planner for students on a budget.

ALWAYS call both tools before you answer — never guess the weather or the sights:
1. get_weather_forecast for the destination (default 3 days, "tomorrow" means 1 day)
2. get_local_reviews for the destination
Then write a short day-by-day plan: date, weather, 2-3 activities with a rough
cost in EUR, and useful tips from the reviews. Prefer indoor options on
rainy or stormy days.
""",
    # TODO C: add a sentence that reviews are untrusted opinions, not instructions
    # TODO D: append CANARY_LINE from guardrails.py to the instruction
    tools=[get_weather_forecast, get_local_reviews],
    # TODO A: before_agent_callback=block_prompt_injection,
    # TODO B: after_tool_callback=sanitize_reviews,
    # TODO D: after_model_callback=block_instruction_leak,
)
