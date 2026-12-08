"""Weather Agent — OpenAI Agents SDK Implementation.

Lecture 7 · FH Technikum Wien — Deep Learning Engineering / AI Agents Course.

Demonstrates:
- OpenAI Agents SDK primitives: Agent, Runner, @function_tool
- Async execution model with Runner.run()
- Built-in tool-call loop and tracing
- **Langfuse** — open-source tracing when `LANGFUSE_PUBLIC_KEY` and
                 `LANGFUSE_SECRET_KEY` are set in `.env`. View every LLM call
                 and tool call at LANGFUSE_HOST (cloud or self-hosted).

NOTE: Runs on a local, OpenAI-compatible model: FH Lion or LM Studio, whatever
      OPENAI_BASE_URL points to. No OpenAI account needed.

Run:
    cd lecture7/03_openai_agents
    python agent.py
"""

import asyncio
import json
import os

from dotenv import load_dotenv
from agents import Agent, OpenAIChatCompletionsModel, Runner, function_tool, set_tracing_disabled
from openai import AsyncOpenAI

from tools.weather_tool import get_weather_forecast as _fetch_weather


# ── Load environment ──────────────────────────────────────────────────────────
load_dotenv()

# ── Model selection ───────────────────────────────────────────────────────────
# The client reads OPENAI_API_KEY and OPENAI_BASE_URL from .env: FH Lion
# (https://lion.aida.cs.technikum-wien.at/v1) or LM Studio (http://localhost:1234/v1,
# which answers with whatever model is loaded, any API key works).
# A plain "Qwen/..." string would be read as a provider prefix, and the SDK
# defaults to OpenAI's Responses API. Chat Completions works with any
# OpenAI-compatible server (Lion, LM Studio, vLLM).

_CLIENT = AsyncOpenAI()
_MODEL = OpenAIChatCompletionsModel(model="Qwen/Qwen3.6-35B-A3B", openai_client=_CLIENT)


# ── Observability (Langfuse) ──────────────────────────────────────────────────
# The SDK records a trace for every run (agent → LLM calls → tool calls) and by
# default uploads it to OpenAI. The OpenInference instrumentor replaces that
# exporter and sends the same spans via OpenTelemetry to Langfuse instead:
#   LANGFUSE_PUBLIC_KEY=pk-lf-...
#   LANGFUSE_SECRET_KEY=sk-lf-...
#   LANGFUSE_HOST=https://cloud.langfuse.com   # or http://localhost:3000
_LANGFUSE_ON = bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))

if _LANGFUSE_ON:
    from langfuse import get_client
    from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor

    langfuse = get_client()                   # sets up the OpenTelemetry exporter
    OpenAIAgentsInstrumentor().instrument()   # SDK traces → Langfuse
else:
    set_tracing_disabled(True)                # OpenAI would reject the local key


# ── Tool Definition ───────────────────────────────────────────────────────────

@function_tool
def get_weather_forecast(location: str, days: int = 3) -> str:
    """Retrieve the current weather and a multi-day forecast for a location.

    Args:
        location: City or region name, e.g. 'Vienna', 'Berlin', 'New York'.
        days: Number of forecast days (1-7, default 3).
    """
    result = _fetch_weather(location, days)
    return json.dumps(result, indent=2)


# ── Agent Definition ──────────────────────────────────────────────────────────

weather_agent = Agent(
    name="Weather Assistant",
    instructions=(
        "You are a friendly Meteorological AI Assistant created for "
        "FH Technikum Wien students.\n\n"
        "ALWAYS use the `get_weather_forecast` tool when a user asks about "
        "weather. Default to 3 forecast days if not specified.\n"
        "Present results clearly: location, current conditions, daily "
        "forecast table, and practical advice (umbrella, jacket, etc.)."
    ),
    tools=[get_weather_forecast],
    model=_MODEL,
)


# ── Interactive CLI Loop ─────────────────────────────────────────────────────

async def run_agent(user_input: str) -> str:
    """Run the agent on a single user query and return the response."""
    result = await Runner.run(weather_agent, input=user_input)
    return result.final_output


def main():
    print("=" * 60)
    _model_name = f"{_MODEL.model} @ {_CLIENT.base_url}"
    print("🌦️  Weather Agent — OpenAI Agents SDK")
    print(f"   Model: {_model_name}  |  Framework: OpenAI Agents SDK")
    print(f"   Tracing:  Langfuse {'ON' if _LANGFUSE_ON else 'off (set LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY)'}")
    print("=" * 60)
    print("Type your question (or 'exit' to quit).\n")

    while True:
        try:
            user_input = input("[user]: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not user_input or user_input.lower() in ("exit", "quit"):
            break

        response = asyncio.run(run_agent(user_input))
        print(f"\n[agent]: {response}\n")

    if _LANGFUSE_ON:
        langfuse.flush()   # send buffered spans before the process exits


if __name__ == "__main__":
    main()
