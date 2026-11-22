"""Travel Planner with Generative UI (A2UI) — Google ADK.

Lecture 6 · Section 3: Generative UI · SOLUTION
───────────────────────────────────────────────
Same researcher as Section 1, but the final answer is not a TravelPlan — it is
an A2UI message: a user interface the chat client renders with native widgets.

Pipeline (SequentialAgent):

    researcher   ──(free text, calls specialists)──────────▶ state["research_notes"]
    ui_composer  ──(output_schema=UpdateComponentsMessage)──▶ state["ui_message"]

The loop back from the UI (button click → agent):

    client sends   {"version": "1.0", "action": {"name": "book_activity", ...}}
    researcher     before_model_callback recognises the action, updates
                   state["bookings"] and skips the LLM call (no new research)
    ui_composer    redraws the surface with "✓ Booked" for that activity

Try it in the chat client:   .venv/bin/python lecture6/03_generative_ui/chat/app.py
Or inspect the JSON in:      .venv/bin/adk web lecture6/03_generative_ui
"""

import os
from typing import Optional

from google.adk.agents import Agent, SequentialAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.adk.tools.agent_tool import AgentTool
from google.genai import types
from pydantic import ValidationError

from .a2ui import UpdateComponentsMessage, parse_action, validate_surface
from .tools.weather_tool import get_weather_forecast


def _get_model():
    if os.getenv("USE_LOCAL_LLM", "true").lower() == "true":
        from google.adk.models.lite_llm import LiteLlm
        return LiteLlm(model="openai/Qwen/Qwen3.6-35B-A3B")
    return "gemini-3.8-flash"

_MODEL = _get_model()


# ── Specialists (unchanged from Section 1) ────────────────────────────────────

weather_agent = Agent(
    name="weather_agent",
    model=_MODEL,
    description="Fetches the current weather and a daily forecast for a city.",
    instruction="""You are a weather data specialist.
ALWAYS call get_weather_forecast — never guess conditions.
Return the resolved location and, for each day, the ISO date, condition and min/max °C.
""",
    tools=[get_weather_forecast],
)

activity_advisor = Agent(
    name="activity_advisor",
    model=_MODEL,
    description="Suggests activities for a destination given a weather summary.",
    instruction="""You are a local activity advisor for students on a budget.
Given a destination and a per-day weather summary, suggest 2-3 activities per day.
Prefer indoor options on rainy or stormy days. Give a rough cost in EUR for each.
""",
)


# ── UI actions: handled in code, not by the LLM ───────────────────────────────

def apply_action(state, action) -> None:
    """Update the bookings in session state for one validated ActionMessage."""
    bookings = [b for b in state.get("bookings", [])]
    entry = {"activity": action.action.context.activity, "date": action.action.context.date}
    if action.action.name == "book_activity" and entry not in bookings:
        bookings.append(entry)
    if action.action.name == "cancel_booking" and entry in bookings:
        bookings.remove(entry)
    state["bookings"] = bookings
    state["bookings_text"] = "\n".join(f"- {b['activity']} on {b['date']}" for b in bookings) or "none"


def handle_ui_action(callback_context: CallbackContext, llm_request: LlmRequest) -> Optional[LlmResponse]:
    """before_model_callback of the researcher.

    Normal chat message → return None, the researcher runs as usual.
    Button click       → update bookings, return the previous notes unchanged.
                         Returning an LlmResponse skips the LLM call; the
                         ui_composer still runs and redraws the surface.
    """
    content = callback_context.user_content
    text = "".join(p.text or "" for p in (content.parts if content and content.parts else []))
    try:
        action = parse_action(text)
    except ValidationError:
        # Looks like an action but is not on the allowlist → ignore it, keep the old notes.
        return _keep_notes(callback_context)
    if action is None:
        return None  # normal chat message → research as usual

    apply_action(callback_context.state, action)
    return _keep_notes(callback_context)


def _keep_notes(callback_context: CallbackContext) -> LlmResponse:
    notes = callback_context.state.get("research_notes", "No trip planned yet.")
    return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=notes)]))


# ── Step 1: researcher — free text, calls the specialists ─────────────────────

researcher = Agent(
    name="researcher",
    model=_MODEL,
    description="Collects weather data and activity ideas for a trip.",
    instruction="""You collect facts for a trip plan. You do NOT write the final answer.

1. Call weather_agent with the destination and number of days
   (default 3, "tomorrow" means 1 day).
2. Call activity_advisor with the destination, the weather summary you received
   and every preference the user stated (likes, dislikes, budget).
3. Reply with plain notes: the user's preferences, the resolved destination, and
   per day the ISO date, condition, min/max °C and the suggested activities with
   category and cost.
""",
    tools=[AgentTool(agent=weather_agent), AgentTool(agent=activity_advisor)],
    before_model_callback=handle_ui_action,
    output_key="research_notes",
)


# ── Step 2: ui_composer — constrained decoding into the A2UI catalog ──────────

def check_surface(callback_context: CallbackContext) -> None:
    """after_agent_callback: semantic checks the JSON schema cannot express."""
    raw = callback_context.state.get("ui_message")
    try:
        message = UpdateComponentsMessage.model_validate(raw)
        callback_context.state["ui_errors"] = validate_surface(message)
    except ValidationError as exc:
        callback_context.state["ui_errors"] = [str(exc)]


ui_composer = Agent(
    name="ui_composer",
    model=_MODEL,
    description="Turns research notes into an A2UI user interface.",
    instruction="""You build the user interface for a trip plan as ONE A2UI
updateComponents message (version "1.0", surfaceId "trip_plan"). You never
write prose — the client renders your components.

COMPONENT CATALOG (nothing else exists):
- Text: text, variant ("body" or "caption"). **bold** is allowed in text.
- Column: children = list of ids, stacked vertically.
- Row: children = list of ids, side by side.
- Card: child = the id of exactly one component (use a Column).
- Divider: no properties.
- Button: child = id of a Text used as label, variant ("default", "primary",
  "borderless"), action.event.name ("book_activity" or "cancel_booking"),
  action.event.context.activity and action.event.context.date.

RULES (the client rejects the UI otherwise):
- The list is FLAT. Parents refer to children by id; never put a component
  inside another component.
- Exactly one component has id "root"; it is a Column.
- Every id is unique, lowercase snake_case, e.g. day1_card, day1_act2_btn.
- Every id used in children or child exists in the list, and every component
  except root has exactly one parent.

LAYOUT:
- root Column: title, summary, then one Card per day.
- title: Text "**<destination> · <number of days> days**", variant body.
- summary: Text, variant caption, one sentence of practical advice.
- Per day: Card (child = dayN_col). dayN_col is a Column with
  dayN_head ("**<YYYY-MM-DD>** · <condition> · <min>–<max> °C"),
  dayN_div (Divider), then one Row per activity.
- Per activity: Row with a Text "<name> · <category> · ~<cost> €" and a Button.
  Not booked: label "Book", variant "primary", action "book_activity".
  Booked (listed under Bookings): label "✓ Booked · Cancel", variant
  "borderless", action "cancel_booking".
  The action context holds the activity name and the date of that day.

Use only facts from the research notes. If there is no trip yet, show a root
Column with one Text asking the user for a destination.

Research notes:
{research_notes?}

Bookings:
{bookings_text?}
""",
    output_schema=UpdateComponentsMessage,
    output_key="ui_message",
    after_agent_callback=check_surface,
)


root_agent = SequentialAgent(
    name="travel_planner_ui",
    description="Plans trips and answers with an A2UI user interface.",
    sub_agents=[researcher, ui_composer],
)
