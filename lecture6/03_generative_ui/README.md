# Section 3 — Generative UI with A2UI

The travel planner answers with a **user interface** instead of text. The agent
emits [A2UI](https://a2ui.org) messages (Agent-to-User Interface, v1.0): JSON
that describes components from a fixed catalog. A small chat client renders
them with native browser widgets. Button clicks travel back to the agent as
A2UI action messages.

```
browser ──"Plan a 2 day trip to Graz"──▶ chat/app.py ──▶ researcher ──▶ ui_composer
        ◀──── createSurface + updateComponents (validated) ─────────────────┘
browser ──{"action": {"name": "book_activity", ...}}──▶ chat/app.py (allowlist check) ──▶ agent
        ◀──── updateComponents: same surface, "✓ Booked" ───────────────────┘
```

## Quick start

From the repo root:

```bash
# chat client with rendered UI → http://127.0.0.1:8010
.venv/bin/python lecture6/03_generative_ui/chat/app.py

# your version (scaffold) in the same client
.venv/bin/python lecture6/03_generative_ui/chat/app.py scaffold

# raw JSON in the ADK web UI (State tab → ui_message, ui_errors)
.venv/bin/adk web lecture6/03_generative_ui

# deterministic tests (no LLM)
.venv/bin/pytest lecture6/03_generative_ui/solution
```

Try *"Plan a 2 day trip to Graz."*, then click **Book** on an activity.

## Folders

| Folder | Contents |
|---|---|
| `solution/` | Reference: catalog + validator (`a2ui.py`), agent (`agent.py`), tests |
| `scaffold/` | Same structure with 4 TODOs; the tests tell you when you are done |
| `chat/` | The A2UI host: FastAPI server (`app.py`) and browser renderer (`index.html`) — shared by both |
| `Dockerfile` | Container for Cloud Run: `chat/` + `solution/` (see below) |

Unlike the other sections, the scaffold is not domain-agnostic: the chat client's
buttons send an activity and a date, so it stays a travel planner.

## Deploy to Cloud Run

Two ways to put an agent on a public URL, plus Agent Engine as a managed
alternative without a URL. All need a Google Cloud project with billing and
the `gcloud` CLI (`gcloud auth login`).

**Model.** FH Lion sits in the FH network (private IP), so Cloud Run cannot
reach it. In the cloud the agents use Gemini on **Vertex AI** with the
service's own identity: no API key in the configuration. Gemini 3.8 Flash is
served from the location `global`, not from `europe-west1`.

```bash
PROJECT=<your-project-id>
gcloud config set project $PROJECT
gcloud services enable run.googleapis.com cloudbuild.googleapis.com \
    artifactregistry.googleapis.com aiplatform.googleapis.com
```

### 1. This chat app: your own container

The A2UI client (`chat/app.py`) is not an ADK UI, so `adk deploy` cannot ship
it. The `Dockerfile` in this folder packs `chat/` and `solution/` into one
image; Cloud Build builds it from source:

```bash
# from the repo root
gcloud run deploy generative-ui --source lecture6/03_generative_ui \
    --region europe-west1 --allow-unauthenticated --max-instances 1 --memory 1Gi \
    --set-env-vars GOOGLE_GENAI_USE_VERTEXAI=true,GOOGLE_CLOUD_PROJECT=$PROJECT,GOOGLE_CLOUD_LOCATION=global
```

`--max-instances 1` is required, not just cheap: `InMemoryRunner` keeps the
sessions in memory, and a button click that lands on a second instance would
not find its session. A real deployment needs a shared session store
(`DatabaseSessionService`, see Lecture 5 · Section 2).

### 2. Any ADK agent: `adk deploy cloud_run`

ADK writes the Dockerfile and the API server for you. `--with_ui` adds the ADK
web UI, which shows events, state and tool calls. Example with the Lecture 5
single agent:

```bash
.venv/bin/adk deploy cloud_run lecture5/01_single_agent/solution \
    --project $PROJECT --region europe-west1 \
    --service_name weather-agent-adk --app_name weather_agent --with_ui \
    --env USE_LOCAL_LLM=false --env GOOGLE_CLOUD_LOCATION=global \
    --provider-args=--allow-unauthenticated --provider-args=--max-instances=1
```

- `--env GOOGLE_CLOUD_LOCATION=global` overrides ADK's default (the region).
- ADK uploads the whole agent folder and only honours a `.gitignore` *inside*
  that folder. A local `.venv` there would end up in the upload; deploy from a
  clean copy if you have one.
- The ADK web UI is a developer tool. On a public URL anyone can see the
  prompts, the state and every session.

### 3. Alternative: Agent Engine (`adk deploy agent_engine`)

The same agent can run on Vertex AI Agent Engine instead of Cloud Run. ADK
builds a container that runs `adk api_server`; Agent Engine hosts it and adds
managed sessions, memory and Cloud Trace. There is no public URL and no web
UI: callers need a Google login, and you chat with the agent in the **Cloud
Console playground** that `adk deploy` links to.

```bash
gcloud auth application-default login     # the Vertex AI SDK needs ADC

# .env in the agent folder (a clean copy without .venv):
#   USE_LOCAL_LLM=false
#   GOOGLE_CLOUD_LOCATION=global
.venv/bin/adk deploy agent_engine <agent folder> \
    --project=$PROJECT --region=europe-west1 --display_name=weather-agent
```

ADK prints "Ignoring GOOGLE_CLOUD_LOCATION in .env" because `--region` decides
where the agent runs, but it still passes the value to the agent at runtime, so
Gemini is called in `global`. Query the agent over REST with the resource URL
that `adk deploy` prints (`${ENGINE}` with braces, so zsh does not read `:s`
as a modifier):

```bash
TOKEN=$(gcloud auth print-access-token)
curl -X POST "${ENGINE}:streamQuery?alt=sse" \
    -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
    -d '{"class_method": "async_stream_query",
         "input": {"user_id": "u1", "message": "Weather in Vienna?"}}'
```

| | Cloud Run (`adk deploy cloud_run`) | Agent Engine (`adk deploy agent_engine`) |
|---|---|---|
| Access | HTTPS URL, public if you allow it | Vertex AI API, Google login required |
| UI | ADK web UI with `--with_ui` | Cloud Console playground |
| Sessions | yours (in memory, or a database) | managed |
| Idle cost | none, scales to zero | billed while it exists |

### Good to know

- **Cold start:** with no traffic the service scales to zero. The first
  request afterwards takes a few seconds longer.
- **429 RESOURCE_EXHAUSTED:** Vertex AI shares Gemini capacity between
  customers. A new project can hit it at peak times; send the request again.
- **Costs:** Cloud Run scales to zero, so it costs nothing while idle;
  an Agent Engine instance is billed as long as it exists. You pay for builds,
  requests and Gemini tokens. Set a budget under *Billing → Budgets & alerts*.
  A budget only sends e-mails; it does not stop anything.
- **Clean up:** `gcloud run services delete <service> --region europe-west1`,
  or delete the whole project.
