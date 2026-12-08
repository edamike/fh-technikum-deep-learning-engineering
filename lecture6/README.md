# Lecture 6 — Reliability, Evaluation and Security

**Deep Learning Engineering · FH Technikum Wien**

Builds on the multi-agent system from Lecture 5 · Section 3.

| Section | Concept |
|---------|---------|
| `01_constrained_decoding` | Force the final answer into a Pydantic schema (`output_schema`) |
| `02_security` | Prompt injection attacks, guardrail callbacks, end-to-end attack tests |
| `03_generative_ui` | Agent answers with an A2UI user interface, rendered in a chat client; deploy to Cloud Run |
| `04_testing_evaluation` | Deterministic tests, tool-trajectory evals, LLM-as-a-judge |

Each section has:
- **`scaffold/`** — starter code with `# TODO` markers, domain-agnostic (Section 3: travel planner)
- **`solution/`** — complete reference implementation (travel planner)

Every folder has its own README with exact run commands.

## Setup

```bash
# from the repo root
pip install -r requirements.txt
cp .env.example .env     # OPENAI_API_KEY (FH Lion default); set USE_LOCAL_LLM=false + GEMINI_API_KEY to use Gemini
```

## Quick start

```bash
# Section 1 — structured output in the web UI
.venv/bin/adk web lecture6/01_constrained_decoding

# Section 2 — attack the agent in the browser (scaffold = vulnerable, solution = guarded)
.venv/bin/adk web lecture6/02_security

# Section 3 — chat client that renders the agent's A2UI answer (from the repo root, http://127.0.0.1:8010)
.venv/bin/python lecture6/03_generative_ui/chat/app.py

# Section 4 — deterministic tests (no LLM)
cd lecture6/04_testing_evaluation/solution && ../../../.venv/bin/pytest

# Section 4 — LLM evaluation (agent + judge on FH Lion)
RUN_LLM_EVALS=1 ../../../.venv/bin/pytest -m llm -s
```
