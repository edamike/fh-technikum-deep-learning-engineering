# Section 4 — Testing & Evaluation · Solution

The structured travel planner from Section 1, tested on the three layers from
the lecture. One addition, found by the negative eval case: when the user does
not ask for a trip, the researcher answers `NO_TRIP` and the formatter is
skipped instead of inventing a `TravelPlan`.

## Quick start

From the repo root:

```bash
# deterministic tests (no LLM, no network)
.venv/bin/pytest lecture6/04_testing_evaluation/solution

# LLM evaluation (agent and judge both run on FH Lion)
RUN_LLM_EVALS=1 .venv/bin/pytest -m llm -s lecture6/04_testing_evaluation/solution

# or chat with the same agent in the browser
.venv/bin/adk web lecture6/04_testing_evaluation/solution
```


| Layer | File | LLM? | What it checks |
|---|---|---|---|
| Deterministic | `tests/test_tools.py` | no | Tool parses the API, clamps input, survives errors (HTTP mocked) |
| Deterministic | `tests/test_schema.py` | no | Output contract: valid plan accepted, every constraint rejects bad data |
| Deterministic | `tests/test_agent_wiring.py` | no | Agent graph: who has which tools, where the schema is enforced |
| Execution | `evals/travel_planner.test.json` | yes | `tool_trajectory_avg_score`: specialists called in the right order |
| Semantic | `evals/test_config.json` | yes | `rubric_based_final_response_quality_v1`: LLM-as-a-judge with rubrics |

ADK also reports `tool_call_count_v1`, `inference_call_count_v1`,
`token_usage_v1` and `invocation_duration_v1` for every case — the
observability metrics from the slides.

## Prerequisites

```bash
# from the repo root
pip install -r requirements.txt    # includes google-adk[eval], pytest, pytest-asyncio
cp .env.example .env
```

## 1. Deterministic tests (fast, free, no API key needed)

```bash
cd lecture6/04_testing_evaluation/solution
../../../.venv/bin/pytest
```

Expected: `20 passed, 1 skipped` (the skipped one is the LLM evaluation).

## 2. LLM evaluation with pytest

```bash
cd lecture6/04_testing_evaluation/solution
RUN_LLM_EVALS=1 ../../../.venv/bin/pytest -m llm -s
```

Runs the four golden-dataset cases. The last one, `negative_off_topic_meaning_of_life`, is not a trip request at all.

**Judge model:** Qwen on FH Lion, the same model as the agent, so only
`OPENAI_API_KEY` is needed. Qwen is a reasoning model, and ADK's judge parser
breaks when the reasoning lands in the answer text. `tests/qwen_judge.py`
therefore turns thinking off and strips any reasoning that comes back anyway.
`test_config.json` selects it with ADK's class-prefix syntax:
`"judge_model": "QwenJudge:openai/Qwen/Qwen3.6-35B-A3B"`.
Override with `JUDGE_MODEL=<model>`, e.g. `JUDGE_MODEL=gemini-3.8-flash`.

Discussion point: a judge that is the same model as the agent tends to grade
its own mistakes too kindly. A different, stronger judge is better practice
when you have one.

## 3. LLM evaluation with the ADK CLI

```bash
# from the repo root: all cases, or only the cases you name
.venv/bin/python lecture6/04_testing_evaluation/solution/run_adk_eval.py
.venv/bin/python lecture6/04_testing_evaluation/solution/run_adk_eval.py negative_off_topic_meaning_of_life
```

`run_adk_eval.py` registers `QwenJudge` and then runs the normal `adk eval`
with `evals/travel_planner.test.json` and `evals/test_config.json`. A plain
`adk eval` call cannot resolve `QwenJudge:…`, because it never imports
`tests/qwen_judge.py`.

Unlike the pytest route, every run is saved to
`travel_planner/.adk/eval_history/`, so it shows up in the **Eval** tab of the
web UI (next section).

## 4. Inspect in the web UI

```bash
.venv/bin/adk web lecture6/04_testing_evaluation/solution
```

Select `travel_planner` to chat with the same agent the tests cover. The
**Eval** tab lists every run saved by `run_adk_eval.py`, case by case.
