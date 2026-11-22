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

Try *"Plan a 2 day trip to Graz."*, then click **Book** on an activity. The
first answer takes about a minute (weather lookup, activity ideas, then the UI);
a click takes about 20 seconds.

## Folders

| Folder | Contents |
|---|---|
| `solution/` | Reference: catalog + validator (`a2ui.py`), agent (`agent.py`), tests |
| `scaffold/` | Same structure with 4 TODOs; the tests tell you when you are done |
| `chat/` | The A2UI host: FastAPI server (`app.py`) and browser renderer (`index.html`) — shared by both |

Unlike the other sections, the scaffold is not domain-agnostic: the chat client's
buttons send an activity and a date, so it stays a travel planner.

## How it connects to the lecture

| Lecture concept | Where |
|---|---|
| Constrained decoding into a schema | `output_schema=UpdateComponentsMessage` on `ui_composer` |
| Prefix trie / fixed values | `Literal["Text"]`, action names, `surfaceId`, `version` |
| Context-free grammar | list of a 6-way component union, nested `Action` |
| Syntax ≠ semantics | `validate_surface`: root, missing ids, two parents, cycles, button labels |
| "Too many states" | length limits moved from the schema into `validate_surface` |
| Trust boundary / excessive agency | the catalog has no HTML, links or input fields; actions are allowlisted |
| Untrusted input | `/api/action` validates every click; `index.html` never uses `innerHTML` for model text |
