"""Weather Agent — CrewAI Implementation.

Lecture 7 · FH Technikum Wien — Deep Learning Engineering / AI Agents Course.

Demonstrates:
- CrewAI's Agent / Task / Crew abstraction
- Custom tool via the `@tool` decorator from `crewai.tools`
- A task template: `{question}` is filled in by `crew.kickoff(inputs=...)`
- FH Lion or Gemini via LiteLLM (the `crewai[litellm]` extra)

A crew does one job and is done: no chat loop, no memory between runs.
That is the difference to the ADK and LangGraph agents, which keep a
conversation in their session or state.

Run (CrewAI needs Python < 3.14, so it has its own venv, see README):
    cd lecture7/02_crewai
    .venv/bin/python agent.py "Weather in Graz for the next 2 days?"
"""

import json
import os
import sys

from dotenv import load_dotenv
from crewai import Agent, Crew, Process, Task
from crewai.tools import tool

from tools.weather_tool import get_weather_forecast as _fetch_weather


# ── Load environment ──────────────────────────────────────────────────────────
load_dotenv()

# ── Model selection ───────────────────────────────────────────────────────────
# With the LiteLLM extra, Gemini and OpenAI-compatible endpoints work via the
# same "<provider>/<model>" string convention.
# Set USE_LOCAL_LLM=true + OPENAI_API_KEY + OPENAI_BASE_URL to use FH Lion.

_USE_LOCAL = os.getenv("USE_LOCAL_LLM", "true").lower() == "true"
_LLM = "openai/Qwen/Qwen3.6-35B-A3B" if _USE_LOCAL else "gemini/gemini-3.8-flash"


# ── Tool Definition ───────────────────────────────────────────────────────────

@tool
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
    role="Meteorological AI Assistant",
    goal=(
        "Provide accurate, well-formatted weather forecasts for any location "
        "worldwide, including practical clothing and activity advice."
    ),
    backstory=(
        "You are a weather expert assistant created for FH Technikum Wien "
        "students. You always use the get_weather_forecast tool to fetch live "
        "data before answering weather questions."
    ),
    tools=[get_weather_forecast],
    llm=_LLM,
    verbose=True,
)


# ── Task Definition ───────────────────────────────────────────────────────────
# {question} is a template variable, filled in by crew.kickoff(inputs=...).

forecast_task = Task(
    description=(
        "Answer the following weather question from a student:\n\n"
        '"{question}"\n\n'
        "Use the get_weather_forecast tool. If no days are specified, "
        "default to 3. Present: location, current conditions, daily "
        "forecast, and practical advice (umbrella, jacket, etc.)."
    ),
    expected_output=(
        "A clear weather report with current conditions, daily forecast "
        "table, and actionable advice."
    ),
    agent=weather_agent,
)


# ── Crew ──────────────────────────────────────────────────────────────────────

weather_crew = Crew(
    agents=[weather_agent],
    tasks=[forecast_task],
    process=Process.sequential,
    verbose=True,
)


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What's the weather in Vienna tomorrow?"
    result = weather_crew.kickoff(inputs={"question": question})
    print(f"\n{result.raw}")
