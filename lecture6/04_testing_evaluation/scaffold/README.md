# Section 4 — Testing & Evaluation · Scaffold

Test **your** structured multi-agent system from Section 1 on three layers.

## Quick start

From the repo root:

```bash
# deterministic tests (no LLM, no network)
.venv/bin/pytest lecture6/04_testing_evaluation/scaffold

# LLM evaluation (agent and judge both run on FH Lion)
RUN_LLM_EVALS=1 .venv/bin/pytest -m llm -s lecture6/04_testing_evaluation/scaffold
```

## Setup

Replace `my_agent/` with your agent from Section 1 (keep the folder name
`my_agent`, or rename it and update the imports in `tests/`).

## Your task

**Layer 1 — deterministic (no LLM):**
- `tests/test_tools.py` — mock the HTTP layer, test happy path, bad input, API errors
- `tests/test_schema.py` — one valid output + one invalid case per constraint
- `tests/test_agent_wiring.py` — assert which agent owns which tools

**Layers 2 + 3 — golden dataset (`evals/`):**
- `my_agent.test.json` — add at least: 2 happy-path cases, 2 edge cases
  (other language, ambiguous request, unusual input), 1 negative case
  (request the agent should refuse or ask about)
- `test_config.json` — write 3 rubrics a judge can check objectively

## Run

```bash
cd lecture6/04_testing_evaluation/scaffold

# deterministic tests
../../../.venv/bin/pytest

# LLM evaluation (agent and judge both run on FH Lion)
RUN_LLM_EVALS=1 ../../../.venv/bin/pytest -m llm -s
```

`tests/test_eval.py` is complete — it runs every `*.test.json` in `evals/`.

The same evaluation through the ADK CLI, saved for the **Eval** tab of
`adk web lecture6/04_testing_evaluation/scaffold`:

```bash
# from the repo root: all cases, or only the cases you name
.venv/bin/python lecture6/04_testing_evaluation/scaffold/run_adk_eval.py
.venv/bin/python lecture6/04_testing_evaluation/scaffold/run_adk_eval.py <eval_id>
```

## Tip

Run the eval, read the failing rubric's rationale, fix the agent, and rerun.
That loop is the point of this exercise.
