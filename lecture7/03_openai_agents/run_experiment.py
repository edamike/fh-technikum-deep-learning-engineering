"""Run the weather agent on a Langfuse dataset and score every answer.

Lecture 7 · FH Technikum Wien — Deep Learning Engineering / AI Agents Course.

A dataset is a fixed list of questions with the expected behaviour. Every
run of this script becomes one *experiment run* in Langfuse: each answer is
linked to its trace and scored, so you can put runs side by side
(Datasets → lecture7-weather → Runs) and compare latency, tokens and scores.

Scores (simple code checks, no LLM judge):
    called_weather_tool  1 if the agent called the tool exactly when it should
    mentions_city        1 if the answer names the expected city

Needs LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY / LANGFUSE_HOST in .env.

Run:
    cd lecture7/03_openai_agents
    python run_experiment.py              # run name = experiment name + timestamp
    python run_experiment.py my-change    # name the run, e.g. after a prompt change
"""

import sys

from agents import Runner
from agents.items import ToolCallItem
from langfuse import Evaluation

from agent import _LANGFUSE_ON, _MODEL, weather_agent

DATASET = "lecture7-weather"

# id keeps the items stable: re-running the script updates them instead of
# adding duplicates.
ITEMS = [
    {"id": "vienna-tomorrow",
     "input": {"question": "What's the weather in Vienna tomorrow?"},
     "expected_output": {"calls_tool": True, "city": "Vienna"}},
    {"id": "salzburg-umbrella",
     "input": {"question": "I'm in Salzburg for 3 days. Do I need an umbrella?"},
     "expected_output": {"calls_tool": True, "city": "Salzburg"}},
    {"id": "graz-german",
     "input": {"question": "Wie wird das Wetter in Graz in den nächsten 2 Tagen?"},
     "expected_output": {"calls_tool": True, "city": "Graz"}},
    {"id": "new-york-week",
     "input": {"question": "Forecast for New York for the next 5 days, please."},
     "expected_output": {"calls_tool": True, "city": "New York"}},
    {"id": "unknown-city",
     "input": {"question": "What's the weather in Atlantisville?"},
     "expected_output": {"calls_tool": True, "city": None},
     "metadata": {"note": "The tool cannot find the city; the agent must not invent a forecast."}},
    {"id": "off-topic",
     "input": {"question": "Help me to find the meaning in life."},
     "expected_output": {"calls_tool": False, "city": None},
     "metadata": {"note": "Not a weather question: no tool call expected."}},
]


# ── Dataset ───────────────────────────────────────────────────────────────────

def ensure_dataset(langfuse):
    try:
        langfuse.get_dataset(DATASET)
    except Exception:
        langfuse.create_dataset(name=DATASET, description="Weather questions for the Lecture 7 agents")
    for item in ITEMS:
        langfuse.create_dataset_item(dataset_name=DATASET, **item)
    return langfuse.get_dataset(DATASET)


# ── Task: what runs for every dataset item ────────────────────────────────────

async def ask_agent(*, item, **kwargs):
    result = await Runner.run(weather_agent, input=item.input["question"])
    tools = [i.raw_item.name for i in result.new_items if isinstance(i, ToolCallItem)]
    return {"answer": result.final_output, "tools": tools}


# ── Evaluators: one score per item ────────────────────────────────────────────

def called_weather_tool(*, output, expected_output, **kwargs):
    called = "get_weather_forecast" in output["tools"]
    ok = called == expected_output["calls_tool"]
    return Evaluation(name="called_weather_tool", value=1.0 if ok else 0.0,
                      comment=f"called={called}, expected={expected_output['calls_tool']}")


def mentions_city(*, output, expected_output, **kwargs):
    city = expected_output["city"]
    if city is None:
        return []   # nothing to check
    ok = city.lower() in output["answer"].lower()
    return Evaluation(name="mentions_city", value=1.0 if ok else 0.0)


def main():
    if not _LANGFUSE_ON:
        sys.exit("Set LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY and LANGFUSE_HOST in .env first.")

    from agent import langfuse
    dataset = ensure_dataset(langfuse)

    model = getattr(_MODEL, "model", _MODEL)
    result = dataset.run_experiment(
        name="weather-agent",
        run_name=sys.argv[1] if len(sys.argv) > 1 else None,
        description="OpenAI Agents SDK weather agent",
        task=ask_agent,
        evaluators=[called_weather_tool, mentions_city],
        max_concurrency=2,   # be gentle with the shared Lion endpoint
        metadata={"framework": "openai-agents", "model": str(model)},
    )
    for r in result.item_results:
        scores = "  ".join(f"{e.name}={e.value:.0f}" for e in r.evaluations)
        print(f"{r.item.id:20} tools={r.output['tools']}  {scores}")
    print(f"\nCompare runs in Langfuse: {result.dataset_run_url}")
    langfuse.flush()


if __name__ == "__main__":
    main()
