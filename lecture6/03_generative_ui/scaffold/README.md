# Section 3 — Generative UI · Scaffold

Make the travel planner answer with an A2UI user interface. The researcher,
the chat client and most of the catalog are given; four TODOs are left.

## Your task

| TODO | File | What |
|---|---|---|
| 1 | `a2ui.py` | Add the fields of `Card` and `Button` (A2UI v1.0 names: `child`, `variant`, `action`) |
| 2 | `a2ui.py` | `validate_surface`: missing `root`, missing child ids, button labels that are not `Text` |
| 3 | `agent.py` | `apply_action`: book / cancel an activity in session state |
| 4 | `agent.py` | `ui_composer`: describe the layout, set `output_schema` and `output_key` |

## Check your work

```bash
# from the repo root — all tests pass when you are done (no LLM needed)
.venv/bin/pytest lecture6/03_generative_ui/scaffold
```

## Run

```bash
.venv/bin/python lecture6/03_generative_ui/chat/app.py scaffold   # → http://127.0.0.1:8010
```

Ask for a trip, then click **Book**. If the UI is rejected, the chat shows the
errors from `validate_surface` and the rejected JSON.

## Questions to think about

- Why does `Card` take exactly one `child` instead of `children`?
- Why does the app, not the agent, send `createSurface`?
- Which attacks does the catalog prevent, and which can it not prevent?

Compare with `solution/` after the lecture.
