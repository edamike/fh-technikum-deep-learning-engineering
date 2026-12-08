# Lecture 7 — Multi-Framework Comparison

**Deep Learning Engineering · FH Technikum Wien**

The *same* weather forecast agent built in three frameworks, so students can
compare how each one handles tool registration, agent configuration, and the
execution loop.

| Section | Framework | Model | Key API |
|---------|-----------|-------|---------|
| `01_langchain` | LangChain · LangGraph · LangSmith · LangFlow | FH Lion / Gemini | `@tool`, `create_react_agent`, LangSmith tracing, LangFlow UI |
| `02_crewai` | CrewAI | FH Lion / Gemini (via LiteLLM) | `Agent` + `Task` + `Crew.kickoff()` |
| `03_openai_agents` | OpenAI Agents SDK · Langfuse | FH Lion / OpenAI | `@function_tool`, `Runner.run()`, Langfuse tracing |

All three share the same tool logic (`tools/weather_tool.py`) calling the
Open-Meteo public API.

---

## Quick start

From the repo root, after installing the framework you want (see Setup below):

```bash
# LangChain + LangGraph + LangSmith + LangFlow
(cd lecture7/01_langchain && ../../.venv/bin/python agent.py)

# CrewAI
(cd lecture7/02_crewai && ../../.venv/bin/python agent.py)

# OpenAI Agents SDK + Langfuse
(cd lecture7/03_openai_agents && ../../.venv/bin/python agent.py)

# LangFlow visual builder (requires langflow installed)
.venv/bin/langflow run       # then open http://127.0.0.1:7860
```

Each CLI opens an interactive prompt — type a weather question, `exit` to quit.

---

## Setup

```bash
# from the repo root — install the framework you want to try
pip install -r lecture7/01_langchain/requirements.txt
pip install -r lecture7/02_crewai/requirements.txt
pip install -r lecture7/03_openai_agents/requirements.txt
```

Create a `.env` file in each section you want to run (defaults to FH Lion):

```bash
# lecture7/01_langchain/.env and lecture7/02_crewai/.env
OPENAI_API_KEY=your_lion_api_key_here
OPENAI_BASE_URL=https://lion.aida.cs.technikum-wien.at/v1

# Optional: enable LangSmith tracing for Section 1
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=lsv2_pt_...
LANGSMITH_PROJECT=fh-lecture7-langchain

# lecture7/03_openai_agents/.env
OPENAI_API_KEY=your_lion_api_key_here
OPENAI_BASE_URL=https://lion.aida.cs.technikum-wien.at/v1
# or USE_LOCAL_LLM=false with a real OpenAI key for gpt-4o

# Optional: enable Langfuse tracing for Section 3
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com   # or your self-hosted instance
```

---

## Run

```bash
# Section 1 — LangChain ecosystem (CLI)
cd lecture7/01_langchain && python agent.py

# Section 1b — LangFlow visual builder (requires langflow installed)
langflow run                 # then open http://localhost:7860

# Section 2 — CrewAI
cd lecture7/02_crewai && python agent.py

# Section 3 — OpenAI Agents SDK
cd lecture7/03_openai_agents && python agent.py
```

### LangChain ecosystem (Section 1)

The LangChain example exercises four pieces of the ecosystem in one file:

- **LangChain** — `@tool` decorator, `ChatOpenAI` / `ChatGoogleGenerativeAI`.
- **LangGraph** — `create_react_agent` compiles a graph (agent + tools nodes,
  conditional edges). The agent prints its graph on startup via
  `get_graph().draw_mermaid()`.
- **LangSmith** — set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` in `.env`
  to send every LLM call and tool call to https://smith.langchain.com. No code
  change needed; LangChain auto-instruments.
- **LangFlow** — standalone drag-and-drop UI. After `pip install langflow`,
  run `langflow run` and build the same agent visually at
  http://localhost:7860 (see below).

### The weather agent in Langflow (Section 1b)

`01_langchain/langflow/` holds the same agent as a Langflow flow:

| File | What it is |
|---|---|
| `weather_agent_flow.json` | Chat Input → Agent → Chat Output, with the weather tool connected to the agent |
| `weather_component.py` | The `get_weather_forecast` tool as a custom component (same Open-Meteo calls as `tools/weather_tool.py`) |

1. Start Langflow (`langflow run`) and import `weather_agent_flow.json`
   (*New Flow → Import*, or drag the file onto the start page).
2. Point the OpenAI provider at an OpenAI-compatible server: global variables
   `OPENAI_API_KEY` and `OPENAI_BASE_URL` (FH Lion or LM Studio,
   `http://localhost:1234/v1`), then pick the model in the **Agent** node.
3. Open the **Playground** and ask *"Weather in Vienna tomorrow?"*. The agent
   steps show the `get_weather_forecast` call and its JSON result.

Each node is a line of `01_langchain/agent.py`:

| Langflow | LangChain code |
|---|---|
| Chat Input / Chat Output | the `input()` / `print()` loop |
| Agent | `create_react_agent(llm, tools, prompt)` |
| Agent Instructions | `prompt=` |
| Weather Forecast in Tool Mode | `@tool get_weather_forecast`: inputs with `tool_mode=True` become its parameters, the description its docstring |

### Langfuse tracing (Section 3)

The OpenAI Agents SDK records a trace for every run (agent → LLM calls → tool
calls) and normally uploads it to OpenAI. With `LANGFUSE_PUBLIC_KEY` and
`LANGFUSE_SECRET_KEY` set, the OpenInference instrumentor sends the same spans
via OpenTelemetry to **Langfuse** instead: an open-source alternative to
LangSmith that you can also self-host
(https://langfuse.com/self-hosting). Every question in the CLI becomes one
trace with the LLM generations (prompt, answer, token count) and the
`get_weather_forecast` call (arguments and result). Without the keys, tracing is
switched off when running on Lion, since OpenAI would reject the Lion key.

**Where Langfuse runs.** The agent only needs three values in the repo's `.env`;
where they come from depends on how you run Langfuse:

| Option | Setup | Good for |
|---|---|---|
| **Langfuse Cloud** | Sign up at https://cloud.langfuse.com (EU) or https://us.cloud.langfuse.com (US), create a project, copy its keys. Free tier available. | The quickest start, nothing to install |
| **Self-hosted with Docker Compose** | `git clone https://github.com/langfuse/langfuse.git && cd langfuse && docker compose up -d`, then open http://localhost:3000, sign up, create a project, copy its keys | Traces stay on your machine; needs Docker and a few GB of images |
| **Self-hosted on Kubernetes or a cloud** | Helm chart and cloud templates, see https://langfuse.com/self-hosting | A shared instance for a team or a course |

```bash
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com   # or http://localhost:3000
```

For the Docker Compose option: Langfuse's compose file publishes Postgres on
port 5432, the same port as the Lecture 5 persistence database. Stop that one
first, or remove the Postgres `ports:` entry in Langfuse's `docker-compose.yml`.
Its default secrets (marked `CHANGEME`) are fine on a laptop, never on a shared
server.

**Datasets and experiments.** `run_experiment.py` creates the dataset
`lecture7-weather` (six questions: four cities, a city that does not exist, and an
off-topic question), runs the agent on every item and scores each answer with
two code checks, `called_weather_tool` and `mentions_city`:

```bash
cd lecture7/03_openai_agents
python run_experiment.py               # run name = experiment name + timestamp
python run_experiment.py short-prompt  # name the run after what you changed
```

In Langfuse, open **Datasets → lecture7-weather → Runs** and select several runs
to compare scores, latency and tokens per item; each item links to its trace.

---

## Framework comparison

| Aspect | LangChain + LangGraph | CrewAI | OpenAI Agents SDK |
|--------|----------------------|--------|-------------------|
| Tool decorator | `@tool` | `@tool` | `@function_tool` |
| Agent class | `create_react_agent()` | `Agent(role, goal, …)` | `Agent(name, instructions, …)` |
| Execution | `agent.invoke({"messages": …})` | `Crew.kickoff()` | `await Runner.run(agent, input)` |
| Async | Optional | No | Yes (native) |
| Model provider | Pluggable (Gemini, OpenAI, …) | Pluggable via LiteLLM | OpenAI-native, any OpenAI-compatible server via `OpenAIChatCompletionsModel` |
| Tracing | LangSmith (auto) | — | Built in; Langfuse via OpenTelemetry |
| Multi-agent | LangGraph workflows | Crew + Process orchestration | Agent handoffs |
| Abstraction | Low-level, composable | High-level, role-based | Minimal, opinionated |
| Schema source | Docstring + type hints | Docstring + type hints | Docstring + type hints |

### Takeaways

1. **Tool registration is nearly identical** across all three — Python type hints and docstrings are the universal schema language.
2. **CrewAI is the most opinionated**: you think in *roles*, *goals*, and *tasks* rather than raw prompts.
3. **LangChain is the most flexible**: the LangGraph layer lets you build arbitrary state machines, not just ReAct loops.
4. **OpenAI Agents SDK is the simplest**: minimal API surface, OpenAI-first (other servers need `OpenAIChatCompletionsModel`).
5. **The underlying pattern is always the same**: prompt → LLM decides to call tool → tool runs → LLM synthesises response.

---

## Student exercises

1. Add structured output (like Lecture 6 · Section 1) to each framework — compare how each handles JSON response schemas.
2. Add a second tool (e.g. air quality) and observe how each framework handles multi-tool selection.
3. Benchmark: run the same query on all three and compare latency, token usage, and response quality. For Section 3, change the instructions or the model and compare two `run_experiment.py` runs in Langfuse.
