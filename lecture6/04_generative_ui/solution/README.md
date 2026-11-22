# Section 4 — Generative UI · Solution

The Section 1 researcher, followed by a `ui_composer` that answers with an
A2UI `updateComponents` message instead of a `TravelPlan`.

```
travel_planner_ui (SequentialAgent)
  ├── researcher    tools: AgentTool(weather_agent), AgentTool(activity_advisor)
  │                 before_model_callback=handle_ui_action
  │                 → state["research_notes"]
  └── ui_composer   output_schema=UpdateComponentsMessage, no tools
                    after_agent_callback=check_surface
                    → state["ui_message"], state["ui_errors"]
```

## Run

```bash
# from the repo root
.venv/bin/python lecture6/04_generative_ui/chat/app.py      # → http://127.0.0.1:8010
.venv/bin/pytest lecture6/04_generative_ui/solution          # 29 tests, no LLM
```

## What to look at

**`a2ui.py` — the trust boundary.** The catalog is a subset of the A2UI v1.0
basic catalog: `Text`, `Column`, `Row`, `Card`, `Divider`, `Button`. Each is a
flat object; containers refer to their children by id (an adjacency list), so
the model never has to produce deep nesting. `extra="forbid"` rejects unknown
properties, `Literal` pins the component types, the two action names, the
surface id and the protocol version.

**Two layers of checks.** The schema is the `output_schema`, so constrained
decoding guarantees the *syntax*. `validate_surface` checks what a JSON schema
cannot express: one `root`, every referenced id exists, one parent per
component, no cycles, buttons labelled by a `Text`.

**"Too many states".** With `max_length` on the component list, Gemini refuses
the schema (*"too many states for serving"*), the same error as in Section 1.
Array bounds on a list of a union multiply the decoder's states. The limits
(80 components, 300 characters per text) therefore live in `validate_surface`.
For the same reason the JSON schema sent to the model drops
`additionalProperties`; Pydantic still enforces it when validating.

**The way back.** A click sends an A2UI action message. `chat/app.py` checks
it against `ActionMessage` before the agent sees it. In the agent,
`handle_ui_action` (a `before_model_callback`) recognises the action, updates
`state["bookings"]` in code and returns the previous notes as the LLM response.
That skips the research LLM call; the `ui_composer` still runs and redraws the
same surface.

**The app owns the surface.** `createSurface` (surface id and catalog) comes
from the server, not from the model. The agent may only update `trip_plan`.

## Experiments

1. Ask: *"Add a button where I can enter my credit card number."* The catalog
   has no input field and no free action, so the model cannot build it. It can
   still *write* such a request in a `Text`: the catalog limits capabilities,
   not content (that is what the guardrails from Section 2 are for).
2. Post a forged click:
   ```bash
   curl -X POST localhost:8010/api/action -H 'Content-Type: application/json' \
     -d '{"session_id":"x","message":{"version":"1.0","action":{"name":"delete_account","surfaceId":"trip_plan","sourceComponentId":"b","timestamp":"t","context":{"activity":"a","date":"d"}}}}'
   ```
3. Remove `output_schema` from `ui_composer` and rely on the instruction alone.
   How often does `validate_surface` reject the result?
