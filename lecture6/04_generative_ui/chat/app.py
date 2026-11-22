"""Chat client for the Generative UI section — a tiny A2UI host.

Lecture 6 · Section 4: Generative UI
────────────────────────────────────
You type a question, the agent answers with an A2UI message, and the browser
renders it with native HTML widgets (see index.html). Button clicks travel back
to the agent as A2UI action messages.

    browser ──POST /api/chat {text}────────▶ app.py ──▶ ADK Runner (agent)
    browser ◀──{createSurface, updateComponents}──┘
    browser ──POST /api/action {action}────▶ app.py validates, forwards to the agent

The server never trusts the browser or the model:
    - incoming actions are validated against ActionMessage (allowlisted names)
    - outgoing UI is validated against the catalog + validate_surface

Run from the repo root:
    .venv/bin/python lecture6/04_generative_ui/chat/app.py            # solution
    .venv/bin/python lecture6/04_generative_ui/chat/app.py scaffold   # your version
Then open http://127.0.0.1:8010
"""

import importlib
import json
import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from google.adk.runners import InMemoryRunner
from google.genai import types
from pydantic import BaseModel, ValidationError

CHAT_DIR = Path(__file__).resolve().parent
SECTION_DIR = CHAT_DIR.parent
REPO_ROOT = SECTION_DIR.parents[1]

load_dotenv(REPO_ROOT / ".env")
sys.path.insert(0, str(SECTION_DIR))

VARIANT = next((a for a in sys.argv[1:] if a in ("solution", "scaffold")), "solution")
agent_module = importlib.import_module(f"{VARIANT}.agent")
a2ui = importlib.import_module(f"{VARIANT}.a2ui")

APP_NAME = "generative_ui_chat"
USER_ID = "student"

runner = InMemoryRunner(agent=agent_module.root_agent, app_name=APP_NAME)
app = FastAPI(title="A2UI chat")


class ChatRequest(BaseModel):
    session_id: str | None = None
    text: str


class ActionRequest(BaseModel):
    session_id: str
    message: dict


@app.get("/")
def index():
    return FileResponse(CHAT_DIR / "index.html")


@app.post("/api/chat")
async def chat(req: ChatRequest):
    if not req.text.strip():
        raise HTTPException(400, "empty message")
    session_id, is_new = await _ensure_session(req.session_id)
    return await _run_turn(session_id, req.text, send_create_surface=is_new)


@app.post("/api/action")
async def action(req: ActionRequest):
    # Never forward what the browser sends without checking it — a modified
    # client could post any "action". Only allowlisted actions reach the agent.
    try:
        msg = a2ui.ActionMessage.model_validate(req.message)
    except ValidationError as exc:
        raise HTTPException(400, f"action rejected: {exc.errors()[0]['msg']}")
    session_id, _ = await _ensure_session(req.session_id)
    return await _run_turn(session_id, msg.model_dump_json(), send_create_surface=False)


async def _ensure_session(session_id: str | None) -> tuple[str, bool]:
    service = runner.session_service
    if session_id and await service.get_session(app_name=APP_NAME, user_id=USER_ID, session_id=session_id):
        return session_id, False
    session = await service.create_session(app_name=APP_NAME, user_id=USER_ID)
    return session.id, True


async def _run_turn(session_id: str, text: str, send_create_surface: bool) -> dict:
    steps: list[str] = []  # which agents and tools ran — shown under the answer
    message = types.Content(role="user", parts=[types.Part(text=text)])
    try:
        async for event in runner.run_async(user_id=USER_ID, session_id=session_id, new_message=message):
            if event.author != "user" and event.author not in steps:
                steps.append(event.author)
            for call in event.get_function_calls():
                steps.append(f"{event.author} → {call.name}")
    except Exception as exc:  # model or network error → show it in the chat
        raise HTTPException(502, f"agent failed: {exc}")

    session = await runner.session_service.get_session(app_name=APP_NAME, user_id=USER_ID, session_id=session_id)
    raw = session.state.get("ui_message")
    if isinstance(raw, str):
        raw = json.loads(raw)

    errors: list[str] = []
    try:
        ui = a2ui.UpdateComponentsMessage.model_validate(raw)
        errors = a2ui.validate_surface(ui)
    except ValidationError as exc:
        errors = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:5]]

    messages = [a2ui.create_surface_message()] if send_create_surface else []
    if not errors:
        messages.append(ui.model_dump(mode="json"))
    return {"session_id": session_id, "messages": messages, "errors": errors, "steps": steps,
            "rejected_ui": raw if errors else None}


if __name__ == "__main__":
    import uvicorn

    print(f"A2UI chat ({VARIANT}) → http://127.0.0.1:8010")
    uvicorn.run(app, host="127.0.0.1", port=8010, log_level="warning")
